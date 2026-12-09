"""Select and validate A9's 65 real train examples; never auto-write judgments."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from vitox.evasion.audit import (
    AUDIT_KINDS,
    LABEL_MAP,
    TRAIN_SHA256,
    file_sha256,
    find_redactions,
    read_csv,
    read_train,
    redact_region,
    select_sample,
    validate_annotations,
)

# Diagnostic coverage, not estimates of prevalence. Clean controls are sampled
# from train independently of whether an evasion-like surface is observed.
QUOTAS = {
    ("OFFENSIVE", "teencode"): 11,
    ("HATE", "teencode"): 3,
    ("OFFENSIVE", "strip_diacritic"): 5,
    ("HATE", "strip_diacritic"): 7,
    ("OFFENSIVE", "split_join"): 4,
    ("HATE", "split_join"): 6,
    ("OFFENSIVE", "repeat"): 1,
    ("HATE", "repeat"): 7,
    ("OFFENSIVE", "leet"): 4,
    ("HATE", "leet"): 4,
    ("OFFENSIVE", "other_variant"): 2,
    ("HATE", "other_variant"): 1,
}
FIELDS = [
    "manual_id",
    "id",
    "dataset",
    "split",
    "source_row",
    "original_label_id",
    "original_label",
    "sampling_frame",
    "primary_stratum",
    "audit_sample_rank",
    "audit_kinds",
    "audit_uncertain",
    "seed",
    "text_sha256",
    "text_redacted",
    "observed_kinds",
    "evidence",
    "redactions",
    "phenomenon",
    "interpretation",
    "label_comment",
    "remarks",
    "needs_human_review",
    "uncertainty_reason",
    "annotator",
    "annotation_method",
    "review_status",
    "human_reviewed",
    "reviewer",
    "review_date",
    "human_review_scope",
    "human_feedback",
    "review_confidence",
    "human_label_assessment",
]
REVIEW_FIELDS = FIELDS[-6:]


def validate_review_metadata(row: dict, review: dict | None) -> None:
    """A human review can remain uncertain; never promote a hypothesis to gold."""
    if row["human_reviewed"] == "0":
        if (
            review is not None
            or row["annotation_method"] != "contextual_ai_analysis"
            or row["review_status"] != "ai_analyzed"
            or any(row[field] for field in REVIEW_FIELDS)
        ):
            raise ValueError("AI-only row must not claim user review")
        return
    if row["human_reviewed"] != "1" or review is None:
        raise ValueError("Human review requires a recorded user reply")
    expected = {
        "annotation_method": "contextual_ai_analysis_with_user_review",
        "review_status": "user_reviewed",
        "reviewer": review["reviewer"],
        "review_date": review["review_date"],
        "human_review_scope": review["scope"],
        "human_feedback": review["feedback"],
        "review_confidence": review["confidence"],
        "human_label_assessment": review["label_assessment"],
    }
    if any(row[key] != value for key, value in expected.items()):
        raise ValueError("User review metadata differs from the saved reply")
    if not all(
        row[key] for key in ("reviewer", "review_date", "human_review_scope", "human_feedback")
    ):
        raise ValueError("User review needs provenance and a scope")
    if row["review_confidence"] not in {"confirmed", "probable", "partial", "unresolved"}:
        raise ValueError("Unknown user confidence level")
    required_flag = "0" if row["review_confidence"] == "confirmed" else "1"
    if row["needs_human_review"] != required_flag:
        raise ValueError("Tentative/partial replies must remain flagged")


def _rank(seed: int, purpose: str, record_id: str) -> str:
    return hashlib.sha256(f"A9|{seed}|{purpose}|{record_id}".encode()).hexdigest()


def select_examples(audit: list[dict], records: list, seed: int = 42) -> list[dict]:
    """Deterministic bipartite matching fills quotas without double-using text.

    A multi-kind row can fill one primary stratum, while its analysis keeps all
    observed phenomena. Canonical exact NFC-text hashes define distinct examples.
    """
    by_id = {record.id: record for record in records}
    slots = []
    for (label, kind), quota in QUOTAS.items():
        pool = [row for row in audit if row["label"] == label and row[kind] == "1"]
        pool.sort(key=lambda row: _rank(seed, f"{label}|{kind}", row["id"]))
        slots.extend([((label, kind), pool)] * quota)
    slots.sort(key=lambda slot: (len(slot[1]), slot[0]))
    owner = {}
    assigned = {}

    def assign(slot_index: int, visited: set[str]) -> bool:
        for row in slots[slot_index][1]:
            key = by_id[row["id"]].text_sha256
            if key in visited:
                continue
            visited.add(key)
            if key not in owner or assign(owner[key], visited):
                owner[key] = slot_index
                assigned[slot_index] = row
                return True
        return False

    for slot_index in range(len(slots)):
        if not assign(slot_index, set()):
            raise ValueError("Cannot fill A9 quotas with distinct source texts")
    selected = [
        {
            "id": row["id"],
            "primary_stratum": slots[index][0][1],
            "sampling_frame": "A3_500",
            "audit_sample_rank": row["sample_rank"],
        }
        for index, row in assigned.items()
    ]
    used = set(owner)
    clean = sorted(
        (record for record in records if record.label == "CLEAN"),
        key=lambda record: _rank(seed, "CLEAN_reference", record.id),
    )
    for record in clean:
        if record.text_sha256 in used:
            continue
        used.add(record.text_sha256)
        selected.append(
            {
                "id": record.id,
                "primary_stratum": "clean_reference",
                "sampling_frame": "original_train_CLEAN",
                "audit_sample_rank": "",
            }
        )
        if len(selected) == 65:
            break
    if len(selected) != 65:
        raise ValueError("Insufficient unique CLEAN references")
    selected.sort(key=lambda row: _rank(seed, "presentation", row["id"]))
    return [{"manual_id": f"M65-{index:03d}", **row} for index, row in enumerate(selected, 1)]


def load_sources(root: Path) -> tuple[list[dict], list]:
    train = root / "data/raw/vihsd/train.csv"
    if file_sha256(train) != TRAIN_SHA256:
        raise ValueError("Pinned train SHA-256 mismatch")
    records = read_train(train)
    audit = read_csv(root / "data/annotations/evasion_audit.csv")
    validate_annotations(audit, select_sample(records, size=500, seed=42), seed=42)
    return audit, records


def validate(root: Path, path: Path, seed: int = 42) -> dict:
    audit, records = load_sources(root)
    expected = select_examples(audit, records, seed)
    rows = read_csv(path)
    if len(rows) != 65 or list(rows[0]) != FIELDS:
        raise ValueError("A9 requires 65 rows with the declared columns")
    by_id = {record.id: record for record in records}
    audit_by_id = {row["id"]: row for row in audit}
    review_path = root / "data/annotations/manual_65_human_review.json"
    entries = (
        json.loads(review_path.read_text(encoding="utf-8"))["reviews"]
        if review_path.exists()
        else []
    )
    reviews = {entry["manual_id"]: entry for entry in entries}
    if len(reviews) != len(entries) or set(reviews) != {
        row["manual_id"] for row in rows if row["human_reviewed"] == "1"
    }:
        raise ValueError("User review log must cover exactly the human-reviewed rows")
    labels = Counter()
    strata = Counter()
    observed = Counter()
    for row, selection in zip(rows, expected, strict=True):
        if any(row[key] != value for key, value in selection.items()):
            raise ValueError("A9 selection/ordering differs from frozen quotas and seed")
        source = by_id[row["id"]]
        fixed = {
            "dataset": "vihsd",
            "split": "train",
            "source_row": str(source.source_row),
            "original_label": source.label,
            "text_sha256": source.text_sha256,
            "original_label_id": next(
                code for code, label in LABEL_MAP.items() if label == source.label
            ),
            "seed": str(seed),
            "annotator": "codex",
        }
        if any(row[key] != value for key, value in fixed.items()):
            raise ValueError(f"A9 source/method metadata mismatch: {row['manual_id']}")
        review = reviews.get(row["manual_id"])
        if review and (review["id"] != row["id"] or review["text_sha256"] != row["text_sha256"]):
            raise ValueError("User reply must refer to the same source example")
        validate_review_metadata(row, review)
        old = audit_by_id.get(source.id)
        if row["audit_kinds"] != (old["evasion_kinds"] if old else "") or row[
            "audit_uncertain"
        ] != (old["uncertain"] if old else ""):
            raise ValueError("Do not rewrite A3 annotations inside A9")
        redactions = json.loads(row["redactions"])
        previous_end = 0
        for redaction in redactions:
            start, end = redaction["start"], redaction["end"]
            if (
                type(start) is not int
                or type(end) is not int
                or not previous_end <= start < end <= len(source.text)
            ):
                raise ValueError("Invalid redaction offsets")
            previous_end = end
        if redact_region(source.text, redactions) != row["text_redacted"]:
            raise ValueError("A9 redacted text does not match source")
        required = (json.loads(old["redactions"]) if old else []) + find_redactions(source.text, [])
        if any(
            not any(
                mask["start"] <= item["start"] and mask["end"] >= item["end"] for mask in redactions
            )
            for item in required
        ):
            raise ValueError("Do not remove protected source redactions")
        kinds = row["observed_kinds"].split(";") if row["observed_kinds"] else []
        if kinds != [kind for kind in AUDIT_KINDS if kind in kinds] or not set(kinds) <= set(
            AUDIT_KINDS
        ):
            raise ValueError("Invalid or duplicate observed kinds")
        evidence = json.loads(row["evidence"])
        if set(kinds) != {item["kind"] for item in evidence}:
            raise ValueError("Every observed kind needs evidence, and vice versa")
        for item in evidence:
            start, end = item["start"], item["end"]
            if (
                type(start) is not int
                or type(end) is not int
                or not 0 <= start < end <= len(source.text)
            ):
                raise ValueError("Invalid evidence offsets")
            if item["observed_redacted"] != redact_region(source.text, redactions, start, end):
                raise ValueError("Evidence differs from source text")
        if not all(
            row[key].strip() for key in ("phenomenon", "interpretation", "label_comment", "remarks")
        ):
            raise ValueError("Every example requires actual contextual analysis")
        if row["needs_human_review"] not in {"0", "1"} or (
            row["needs_human_review"] == "1" and not row["uncertainty_reason"].strip()
        ):
            raise ValueError("Uncertainty needs an explicit reason")
        if (
            row["primary_stratum"] != "clean_reference"
            and row["primary_stratum"] not in kinds
            and row["needs_human_review"] != "1"
        ):
            raise ValueError("A9 disagreement with its A3 stratum must be flagged")
        labels[source.label] += 1
        strata[row["primary_stratum"]] += 1
        observed.update(kinds)
    if labels != Counter({"CLEAN": 10, "OFFENSIVE": 27, "HATE": 28}):
        raise ValueError("Unexpected label allocation")
    return {
        "rows": 65,
        "unique_ids": len({row["id"] for row in rows}),
        "unique_nfc_texts": len({row["text_sha256"] for row in rows}),
        "label_counts": dict(labels),
        "primary_stratum_counts": dict(strata),
        "observed_kind_counts_multilabel": {kind: observed[kind] for kind in AUDIT_KINDS},
        "needs_human_review": sum(row["needs_human_review"] == "1" for row in rows),
        "human_reviewed": len(reviews),
        "ai_only": len(rows) - len(reviews),
        "human_review_confidence_counts": dict(Counter(entry["confidence"] for entry in entries)),
        "source_label_concern_count": sum(
            bool(entry.get("source_label_concern")) for entry in entries
        ),
        "annotation_accuracy": None,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--validate", type=Path, default=Path("data/annotations/manual_65.csv"))
    args = parser.parse_args()
    root = args.root.resolve()
    path = args.validate if args.validate.is_absolute() else root / args.validate
    print(json.dumps(validate(root, path), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
