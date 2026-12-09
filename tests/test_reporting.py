"""A12: correct differences, provenance pairing, missing data and report artifacts."""

import copy
import json
from pathlib import Path

import pytest

from vitox.reporting import EPSILON, KINDS, collect, compare, generate, sha256

ROOT = Path(__file__).resolve().parents[1]


def record(condition="clean", score=0.8, *, demo=True, **changes):
    result = {
        "exp": "X1",
        "model": "stub_classifier" if demo else "lr_word",
        "dataset": "vihsd",
        "split": "dev",
        "seed": 42,
        "condition": condition,
        "metrics": {"macro_f1": score},
        "params": {},
        "is_mock": demo,
        "git_commit": "mock" if demo else "a" * 40,
        "data_manifest_sha256": None if demo else "1" * 64,
    }
    result.update(changes)
    return result


def save(tmp_path, name, value):
    directory = tmp_path / "results"
    directory.mkdir(exist_ok=True)
    path = directory / f"{name}.json"
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    return path


def triple(tmp_path, *, demo=True):
    for condition, score in (
        ("clean", 0.8),
        ("evaded_strip_diacritic", 0.5),
        ("evaded_strip_diacritic_decoded", 0.7),
    ):
        save(tmp_path, condition, record(condition, score, demo=demo))


def strip_row(groups):
    return next(row for row in compare(groups) if row["kind"] == "strip_diacritic")


def test_actual_a2_demo_has_one_real_comparison_and_no_fabricated_kinds():
    groups, inventory = collect(ROOT / "results", demo=True)
    assert len(groups) == 1
    row = strip_row(groups)
    assert (row["clean"], row["evaded"], row["defended"]) == (0.8, 0.5, 0.7)
    assert row["drop"] == pytest.approx(0.3)
    assert row["gain"] == pytest.approx(0.2)
    assert row["recovery"] == pytest.approx(2 / 3)
    assert sum(item["status"] == "accepted" for item in inventory) == 3
    missing = [row for row in compare(groups) if row["kind"] != "strip_diacritic"]
    assert len(missing) == 6 and all(row["drop"] is None for row in missing)


@pytest.mark.parametrize(
    "clean,evaded,defended,expected",
    [
        (0.8, 0.8, 0.9, None),
        (0.8, 0.8 + EPSILON / 2, 0.7, None),
        (0.8, 0.5, 0.9, 4 / 3),
        (0.8, 0.5, 0.4, -1 / 3),
        (0.7, 0.8, 0.75, 0.5),
    ],
)
def test_zero_negative_and_over_recovery_are_not_clipped(
    tmp_path, clean, evaded, defended, expected
):
    for condition, score in (
        ("clean", clean),
        ("evaded_leet", evaded),
        ("evaded_leet_decoded", defended),
    ):
        save(tmp_path, condition, record(condition, score))
    groups, _ = collect(tmp_path / "results", demo=True)
    row = next(row for row in compare(groups) if row["kind"] == "leet")
    assert (
        row["recovery"] is None if expected is None else row["recovery"] == pytest.approx(expected)
    )
    if clean < evaded - EPSILON:
        assert "negative_drop" in row["status"]


def test_missing_and_null_are_not_reported_as_zero(tmp_path):
    save(tmp_path, "clean", record())
    save(tmp_path, "evaded", record("evaded_strip_diacritic", 0.5))
    groups, _ = collect(tmp_path / "results", demo=True)
    assert strip_row(groups)["drop"] == pytest.approx(0.3)
    assert strip_row(groups)["recovery"] is None
    assert "defended:missing_record" in strip_row(groups)["status"]
    save(tmp_path, "decoded", record("evaded_strip_diacritic_decoded", None))
    groups, _ = collect(tmp_path / "results", demo=True)
    assert "defended:null_score" in strip_row(groups)["status"]


@pytest.mark.parametrize(
    "key,value",
    [
        ("model", "lr_other"),
        ("dataset", "vihos"),
        ("split", "test"),
        ("seed", 43),
        ("params", {"C": 2}),
        ("git_commit", "b" * 40),
        ("data_manifest_sha256", "2" * 64),
        ("model_sha256", "3" * 64),
        ("code_sha256", {"classifier.py": "4" * 64}),
        ("working_tree_dirty", True),
    ],
)
def test_incomparable_provenance_never_joins_a_triplet(tmp_path, key, value):
    triple(tmp_path, demo=False)
    path = tmp_path / "results/evaded_strip_diacritic_decoded.json"
    changed = json.loads(path.read_text())
    changed[key] = value
    path.write_text(json.dumps(changed), encoding="utf-8")
    groups, _ = collect(tmp_path / "results")
    assert len(groups) == 2
    assert all(row["recovery"] is None for row in compare(groups))


def test_explicit_base_evaluation_manifest_allows_distinct_condition_sources(tmp_path):
    for index, (condition, score) in enumerate(
        (("clean", 0.8), ("evaded_leet", 0.5), ("evaded_leet_decoded", 0.7))
    ):
        save(
            tmp_path,
            condition,
            record(
                condition,
                score,
                demo=False,
                data_manifest_sha256=str(index + 1) * 64,
                evaluation_manifest_sha256="f" * 64,
            ),
        )
    groups, _ = collect(tmp_path / "results")
    assert len(groups) == 1
    assert next(row for row in compare(groups) if row["kind"] == "leet")[
        "recovery"
    ] == pytest.approx(2 / 3)


def test_modes_are_separate_and_non_experiments_do_not_become_model_scores(tmp_path):
    save(tmp_path, "mock", record())
    save(tmp_path, "real", record(demo=False))
    save(tmp_path, "annotation", {"exp": "A9", "metrics": {"macro_f1": 1.0}})
    for demo in (True, False):
        groups, inventory = collect(tmp_path / "results", demo=demo)
        assert len(groups) == 1 and groups[0]["cohort"]["is_mock"] == demo
        assert sum(item["status"] == "skipped_other_mode" for item in inventory) == 1
        assert sum(item["status"] == "skipped_non_experiment" for item in inventory) == 1


def test_duplicate_runs_fail_instead_of_taking_the_newest(tmp_path):
    save(tmp_path, "first", record())
    save(tmp_path, "second", record(score=0.9))
    with pytest.raises(ValueError, match="Duplicate comparable condition"):
        collect(tmp_path / "results", demo=True)


@pytest.mark.parametrize("value", [-0.01, 1.01, True, "0.8"])
def test_invalid_f1_values_are_rejected(tmp_path, value):
    save(tmp_path, "bad", record(score=value))
    with pytest.raises(ValueError, match="finite fraction"):
        collect(tmp_path / "results", demo=True)


@pytest.mark.parametrize(
    "raw", ['{"exp":"X1","exp":"X2"}', '{"bad":NaN}', '{"bad":Infinity}', "[]"]
)
def test_invalid_json_is_not_silently_ignored(tmp_path, raw):
    directory = tmp_path / "results"
    directory.mkdir()
    (directory / "bad.json").write_text(raw, encoding="utf-8")
    with pytest.raises(ValueError, match="bad.json"):
        collect(directory, demo=True)


@pytest.mark.parametrize(
    "changes",
    [{"is_mock": "false"}, {"seed": True}, {"params": []}, {"condition": "evaded_unknown"}],
)
def test_schema_mistakes_fail_explicitly(tmp_path, changes):
    save(tmp_path, "bad", record(**changes))
    with pytest.raises(ValueError):
        collect(tmp_path / "results", demo=True)


def test_real_mode_rejects_disguised_mock_provenance(tmp_path):
    disguised = record()
    disguised["is_mock"] = False
    save(tmp_path, "bad", disguised)
    with pytest.raises(ValueError, match="Stub/mock provenance"):
        collect(tmp_path / "results")


def test_other_f1_metrics_use_same_formula_and_stay_separate(tmp_path):
    for condition, score in (("clean", 0.9), ("evaded_mix", 0.6), ("evaded_mix_decoded", 0.75)):
        item = record(condition)
        item["metrics"] = {"char_f1": score}
        save(tmp_path, condition, item)
    groups, _ = collect(tmp_path / "results", metric="char_f1", demo=True)
    row = next(row for row in compare(groups) if row["kind"] == "mix")
    assert row["recovery"] == pytest.approx(0.5)
    assert collect(tmp_path / "results", demo=True)[0] == []


def test_rendered_demo_and_empty_real_reports_are_separate_reproducible_and_traced(tmp_path):
    triple(tmp_path)
    inputs = {path.name: sha256(path) for path in (tmp_path / "results").glob("*.json")}
    demo = generate(tmp_path, demo=True)
    assert len(demo["comparisons"]) == len(KINDS)
    manifest_path = tmp_path / "report/tables/A12__demo__macro_f1.manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for name, expected in manifest["files"].items():
        assert sha256(tmp_path / name) == expected
    first = copy.deepcopy(manifest)
    generate(tmp_path, demo=True)
    assert json.loads(manifest_path.read_text(encoding="utf-8")) == first
    real = generate(tmp_path, demo=False)
    assert real["cohorts"] == [] and real["comparisons"] == []
    assert "Chưa có bản ghi" in (tmp_path / "report/tables/A12__real__macro_f1.md").read_text(
        encoding="utf-8"
    )
    assert "MINH HỌA" in (tmp_path / "report/tables/A12__demo__macro_f1.md").read_text(
        encoding="utf-8"
    )
    assert manifest["is_mock"] is True
    assert {path.name: sha256(path) for path in (tmp_path / "results").glob("*.json")} == inputs
