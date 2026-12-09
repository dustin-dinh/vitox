"""Synthetic A7 checks: provenance, deterministic artifacts and prerequisite gates."""

import csv
import hashlib
import json
from pathlib import Path

import pytest

from vitox.contracts import EVASION_KINDS, Span
from vitox.evasion import perturb
from vitox.evasion.build_test_sets import CONDITIONS, build, mixed_kind, sha256, variant, verify
from vitox.evasion.span_mapping import remap_spans

ROOT = Path(__file__).resolve().parents[1]


def make_source(tmp_path: Path) -> Path:
    normalized = {}
    for dataset in ("vihsd", "vihos"):
        rows = (
            [
                {"id": "sample-1", "text": "đẹp không quá", "label": "HATE"},
                {"id": "sample-2", "text": "", "label": "CLEAN"},
            ]
            if dataset == "vihsd"
            else [
                {"id": "sample-1", "text": "đẹp xấu 👩🏽‍💻", "spans": [[4, 7]]},
                {"id": "sample-2", "text": "", "spans": []},
            ]
        )
        path = tmp_path / f"{dataset}.jsonl"
        path.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
            newline="\n",
        )
        normalized[dataset] = {
            "test": {"path": str(path), "sha256": sha256(path), "rows": len(rows)}
        }
    manifest = {
        "task": "C1",
        "status": "complete",
        "span_convention": "python_codepoint_half_open",
        "cross_split_duplicate_groups_remaining": 0,
        "normalized": normalized,
    }
    path = tmp_path / "c1.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    return path


def test_mapping_does_not_fill_uncovered_gaps_or_assume_monotonicity():
    assert remap_spans([Span(0, 1)], [0, 0, 1, 0], 2) == [Span(0, 2), Span(3, 4)]
    assert remap_spans([Span(0, 1), Span(2, 3)], [2, 0, 2, 1, 3], 4) == [Span(0, 3)]


def test_mapping_merges_coverage_and_handles_deleted_gold():
    assert remap_spans([Span(0, 2), Span(1, 3)], [0, 1, 2], 3) == [Span(0, 3)]
    assert remap_spans([Span(1, 2)], [0, 2], 3) == []
    assert remap_spans([], [], 0) == []
    assert remap_spans([], [0, 1], 2) == []


@pytest.mark.parametrize("kind", EVASION_KINDS)
@pytest.mark.parametrize("seed", [0, 42, 2026])
def test_span_projection_matches_independent_character_membership(kind, seed):
    text = "đẹp không quá xấu 😀 không đẹp"
    original_spans = [Span(0, 3), Span(8, 16), Span(18, len(text))]
    original_gold = {i for span in original_spans for i in range(span.start, span.end)}
    result = perturb(text, kind, 1.0, seed)
    mapped = remap_spans(original_spans, result.to_orig, len(text))
    actual = {i for span in mapped for i in range(span.start, span.end)}
    expected = {i for i, origin in enumerate(result.to_orig) if origin in original_gold}
    assert actual == expected
    assert all(0 <= span.start < span.end <= len(result.text) for span in mapped)


@pytest.mark.parametrize(
    ("spans", "mapping", "length"),
    [
        ([Span(-1, 1)], [0], 2),
        ([Span(1, 1)], [0], 2),
        ([Span(0, 3)], [0], 2),
        ([Span(True, 2)], [0], 2),
        ([], [2], 2),
        ([], [-1], 2),
        ([], [True], 2),
        ([], [], -1),
        ([], [], True),
    ],
)
def test_invalid_offsets_are_rejected(spans, mapping, length):
    with pytest.raises(ValueError):
        remap_spans(spans, mapping, length)


def test_mixture_is_label_independent_and_excludes_zero_weight_kind():
    for index in range(1000):
        record_id = str(index)
        kind = mixed_kind(42, "vihsd", record_id)
        assert kind != "insert_char"
        first = variant(
            {"id": record_id, "text": "không đẹp", "label": "CLEAN"},
            "vihsd",
            kind,
            42,
            "evaded_mix",
        )
        second = variant(
            {"id": record_id, "text": "không đẹp", "label": "HATE"}, "vihsd", kind, 42, "evaded_mix"
        )
        assert first["text"] == second["text"]
        assert first["to_orig"] == second["to_orig"]
        assert first["seed_hex"] == second["seed_hex"]


def test_all_files_reproduce_and_mixed_rows_match_single_kind(tmp_path):
    c1 = make_source(tmp_path)
    left, right = tmp_path / "left", tmp_path / "right"
    result = build(ROOT, c1, left)
    build(ROOT, c1, right)
    verified = verify(ROOT, c1, left)
    assert verified["verified_files"] == 14
    assert verified["verified_rows"] == 28
    assert len(result["files"]) == 14
    assert sha256(left / "manifest.json") == sha256(right / "manifest.json")
    assert (left / "manifest.sha256").read_text().split()[0] == sha256(left / "manifest.json")
    for entry in result["files"]:
        path = left / entry["path"]
        assert sha256(path) == sha256(right / entry["path"]) == entry["sha256"]
        index = left / entry["row_manifest_path"]
        assert sha256(index) == entry["row_manifest_sha256"]
        with index.open(encoding="utf-8", newline="") as stream:
            metadata = list(csv.DictReader(stream))
        raw_lines = path.read_bytes().splitlines(keepends=True)
        assert [hashlib.sha256(line).hexdigest() for line in raw_lines] == [
            r["row_sha256"] for r in metadata
        ]
        assert entry["counts"]["rows"] == 2
        assert entry["counts"]["unchanged"] >= 1  # Empty text is retained, never retried away.
    for dataset in ("vihsd", "vihos"):
        data = {
            condition: {
                r["id"]: r
                for r in map(
                    json.loads,
                    (left / dataset / f"{condition}.jsonl")
                    .read_text(encoding="utf-8")
                    .splitlines(),
                )
            }
            for condition in CONDITIONS
        }
        for row in data["evaded_mix"].values():
            single = dict(data[f"evaded_{row['kind']}"][row["id"]])
            single["condition"] = "evaded_mix"
            assert row == single
    with pytest.raises(FileExistsError):
        build(ROOT, c1, left)


@pytest.mark.parametrize(
    "field,value",
    [
        ("status", "awaiting_review"),
        ("span_convention", "inclusive"),
        ("cross_split_duplicate_groups_remaining", 1),
    ],
)
def test_incomplete_c1_is_rejected_before_output(tmp_path, field, value):
    c1 = make_source(tmp_path)
    manifest = json.loads(c1.read_text())
    manifest[field] = value
    c1.write_text(json.dumps(manifest), encoding="utf-8")
    output = tmp_path / "output"
    with pytest.raises(ValueError):
        build(ROOT, c1, output)
    assert not output.exists()


def test_tampered_source_is_rejected(tmp_path):
    c1 = make_source(tmp_path)
    (tmp_path / "vihsd.jsonl").write_text("{}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="SHA-256"):
        build(ROOT, c1, tmp_path / "output")


def test_verify_rejects_modified_artifact(tmp_path):
    c1 = make_source(tmp_path)
    output = tmp_path / "bundle"
    build(ROOT, c1, output)
    path = output / "vihos/evaded_mix.jsonl"
    path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="SHA-256"):
        verify(ROOT, c1, output)


@pytest.mark.parametrize("problem", ["duplicate_id", "non_nfc", "invalid_span", "invalid_label"])
def test_invalid_c1_content_is_rejected_even_when_file_hash_matches(tmp_path, problem):
    c1 = make_source(tmp_path)
    dataset = "vihos" if problem == "invalid_span" else "vihsd"
    path = tmp_path / f"{dataset}.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    if problem == "duplicate_id":
        rows[1]["id"] = rows[0]["id"]
    elif problem == "non_nfc":
        rows[0]["text"] = "a\u0301"
    elif problem == "invalid_span":
        rows[0]["spans"] = [[0, 999]]
    else:
        rows[0]["label"] = "UNKNOWN"
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    manifest = json.loads(c1.read_text())
    manifest["normalized"][dataset]["test"]["sha256"] = sha256(path)
    c1.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError):
        build(ROOT, c1, tmp_path / "bundle")
