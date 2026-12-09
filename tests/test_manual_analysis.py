"""A9 quota matching and traceable annotation artifacts; no raw data needed in CI."""

import json
import random
from collections import Counter
from pathlib import Path

import pytest

from vitox.evasion.audit import AUDIT_KINDS, LABEL_MAP, TrainRecord, file_sha256, read_csv
from vitox.evasion.manual_analysis import (
    FIELDS,
    QUOTAS,
    REVIEW_FIELDS,
    select_examples,
    validate_review_metadata,
)

ROOT = Path(__file__).resolve().parents[1]


def synthetic_pool():
    records = []
    audit = []
    for (label, kind), count in QUOTAS.items():
        for _ in range(count):
            index = len(records)
            record = TrainRecord(index, label, f"mẫu {index}")
            records.append(record)
            audit.append(
                {
                    "id": record.id,
                    "sample_rank": str(index + 1),
                    "label": label,
                    **{name: str(int(name == kind)) for name in AUDIT_KINDS},
                }
            )
    for index in range(100, 140):
        records.append(TrainRecord(index, "CLEAN", f"mẫu sạch {index}"))
    return audit, records


def test_matching_meets_quotas_and_preserves_rng_and_order_independence():
    audit, records = synthetic_pool()
    state = random.getstate()
    result = select_examples(audit, records)
    assert random.getstate() == state
    assert result == select_examples(list(reversed(audit)), list(reversed(records)))
    by_id = {record.id: record for record in records}
    assert len(result) == len({row["id"] for row in result}) == 65
    assert Counter(by_id[row["id"]].label for row in result) == {
        "CLEAN": 10,
        "OFFENSIVE": 27,
        "HATE": 28,
    }
    actual = Counter(
        (by_id[row["id"]].label, row["primary_stratum"])
        for row in result
        if row["sampling_frame"] == "A3_500"
    )
    assert actual == QUOTAS


def test_multi_kind_candidates_and_duplicate_texts_do_not_double_count():
    audit, records = synthetic_pool()
    audit[0].update({kind: "1" for kind in AUDIT_KINDS})
    duplicate = TrainRecord(999, records[0].label, records[0].text)
    records.append(duplicate)
    audit.append({**audit[0], "id": duplicate.id, "sample_rank": "999"})
    result = select_examples(audit, records)
    by_id = {record.id: record for record in records}
    assert len({by_id[row["id"]].text_sha256 for row in result}) == 65
    assert sum(row["id"] in {records[0].id, duplicate.id} for row in result) <= 1


def test_missing_rare_kind_fails_instead_of_fabricating_or_replacing_examples():
    audit, records = synthetic_pool()
    for row in audit:
        row["leet"] = "0"
    with pytest.raises(ValueError, match="quotas"):
        select_examples(audit, records)


def test_saved_analysis_has_source_labels_evidence_and_real_per_case_judgments():
    rows = read_csv(ROOT / "data/annotations/manual_65.csv")
    audit = {row["id"]: row for row in read_csv(ROOT / "data/annotations/evasion_audit.csv")}
    log = json.loads(
        (ROOT / "data/annotations/manual_65_human_review.json").read_text(encoding="utf-8")
    )
    reviews = {entry["manual_id"]: entry for entry in log["reviews"]}
    assert len(rows) == 65 and list(rows[0]) == FIELDS
    assert [row["manual_id"] for row in rows] == [f"M65-{i:03d}" for i in range(1, 66)]
    assert len({row["id"] for row in rows}) == len({row["text_sha256"] for row in rows}) == 65
    assert Counter(row["original_label"] for row in rows) == {
        "CLEAN": 10,
        "OFFENSIVE": 27,
        "HATE": 28,
    }
    strata = Counter()
    for row in rows:
        assert row["split"] == "train" and row["dataset"] == "vihsd"
        assert LABEL_MAP[row["original_label_id"]] == row["original_label"]
        validate_review_metadata(row, reviews.get(row["manual_id"]))
        assert all(
            row[key].strip() for key in ("phenomenon", "interpretation", "label_comment", "remarks")
        )
        if row["needs_human_review"] == "1":
            assert row["uncertainty_reason"].strip()
        kinds = row["observed_kinds"].split(";") if row["observed_kinds"] else []
        assert set(kinds) == {item["kind"] for item in json.loads(row["evidence"])}
        if row["sampling_frame"] == "A3_500":
            old = audit[row["id"]]
            assert (row["original_label"], row["text_sha256"], row["audit_kinds"]) == (
                old["label"],
                old["text_sha256"],
                old["evasion_kinds"],
            )
            assert old[row["primary_stratum"]] == "1"
            strata[(row["original_label"], row["primary_stratum"])] += 1
    assert strata == QUOTAS
    assert len({row["remarks"] for row in rows}) == 65
    assert sum(row["human_reviewed"] == "1" for row in rows) == 18


def test_disagreement_and_clean_surface_variants_are_not_hidden():
    rows = {row["manual_id"]: row for row in read_csv(ROOT / "data/annotations/manual_65.csv")}
    disputed = rows["M65-035"]
    assert disputed["audit_kinds"] == "strip_diacritic;split_join"
    log = json.loads(
        (ROOT / "data/annotations/manual_65_human_review.json").read_text(encoding="utf-8")
    )
    assert log["a3_followup"]["source_fragment"] == "Conchodi"
    assert log["a3_followup"]["evidence_span"] == [63, 71]
    user_review = next(entry for entry in log["reviews"] if entry["manual_id"] == "M65-035")
    assert user_review["followups"][-1]["feedback"] == 'Vẫn giữ chưa chắc "Conchodi".'
    assert disputed["review_confidence"] == "unresolved"
    assert disputed["needs_human_review"] == "1"
    for manual_id in ("M65-028", "M65-061"):
        assert rows[manual_id]["original_label"] == "HATE"
        assert rows[manual_id]["human_label_assessment"]
        assert rows[manual_id]["review_confidence"] == "confirmed"
    assert rows["M65-023"]["original_label"] == "CLEAN"
    assert "teencode" in rows["M65-023"]["observed_kinds"]
    for manual_id in ("M65-004", "M65-011", "M65-063"):
        assert rows[manual_id]["text_redacted"].startswith("<REDACTED>")


def test_annotation_and_provenance_hashes_are_portable_and_consistent():
    source = json.loads((ROOT / "data/manifests/manual_65_source.json").read_text(encoding="utf-8"))
    pairs = {
        "data/annotations/manual_65.csv": "manual_csv_sha256",
        "data/annotations/evasion_audit.csv": "a3_csv_sha256",
        "data/annotations/evasion_audit_codebook.md": "a3_codebook_sha256",
        "data/manifests/manual_65_sample.csv": "sample_manifest_sha256",
        "data/annotations/manual_65_human_review.json": "human_review_log_sha256",
    }
    for name, key in pairs.items():
        assert file_sha256(ROOT / name) == source[key]
        assert b"\r\n" not in (ROOT / name).read_bytes()
    rows = read_csv(ROOT / "data/annotations/manual_65.csv")
    assert source["metrics"]["needs_human_review"] == sum(
        row["needs_human_review"] == "1" for row in rows
    )
    assert source["disagreement_ids"] == [
        row["manual_id"]
        for row in rows
        if row["sampling_frame"] == "A3_500" and row["observed_kinds"] != row["audit_kinds"]
    ]
    assert source["unobserved_a3_kind"] == "insert_char"


def reviewed_metadata(confidence):
    review = {
        "reviewer": "project_user",
        "review_date": "2026-12-09",
        "scope": "reading",
        "feedback": "explicit reply",
        "confidence": confidence,
        "label_assessment": "",
    }
    row = {
        "human_reviewed": "1",
        "annotation_method": "contextual_ai_analysis_with_user_review",
        "review_status": "user_reviewed",
        "reviewer": review["reviewer"],
        "review_date": review["review_date"],
        "human_review_scope": review["scope"],
        "human_feedback": review["feedback"],
        "review_confidence": confidence,
        "human_label_assessment": "",
        "needs_human_review": "0" if confidence == "confirmed" else "1",
    }
    return row, review


@pytest.mark.parametrize("confidence", ["confirmed", "probable", "partial", "unresolved"])
def test_human_review_does_not_erase_tentative_or_partial_confidence(confidence):
    row, review = reviewed_metadata(confidence)
    validate_review_metadata(row, review)
    row["needs_human_review"] = "1" if row["needs_human_review"] == "0" else "0"
    with pytest.raises(ValueError, match="flagged"):
        validate_review_metadata(row, review)


def test_human_review_requires_a_saved_reply():
    row, _ = reviewed_metadata("confirmed")
    with pytest.raises(ValueError, match="recorded user reply"):
        validate_review_metadata(row, None)


def test_ai_only_row_must_not_claim_human_feedback():
    row = {
        **dict.fromkeys(REVIEW_FIELDS, ""),
        "human_reviewed": "0",
        "annotation_method": "contextual_ai_analysis",
        "review_status": "ai_analyzed",
    }
    validate_review_metadata(row, None)
    row["human_feedback"] = "invented reply"
    with pytest.raises(ValueError, match="must not claim"):
        validate_review_metadata(row, None)


def test_quoted_human_reply_cannot_be_silently_edited():
    row, review = reviewed_metadata("partial")
    row["human_feedback"] = "now definite"
    with pytest.raises(ValueError, match="saved reply"):
        validate_review_metadata(row, review)
