"""A13 checks against actual A12 artifacts, including stale/corrupt reports."""

import hashlib
import json
import shutil
from pathlib import Path

import pytest

from vitox import reporting, results_view

ROOT = Path(__file__).resolve().parents[1]
STEM = "A12__demo__macro_f1"


@pytest.fixture
def report_root(tmp_path):
    for directory in ("report/tables", "report/figures"):
        target = tmp_path / directory
        target.mkdir(parents=True)
        for path in (ROOT / directory).glob("A12__*"):
            shutil.copyfile(path, target / path.name)
    shutil.copytree(ROOT / "results", tmp_path / "results")
    (tmp_path / "src/vitox").mkdir(parents=True)
    shutil.copyfile(ROOT / "src/vitox/reporting.py", tmp_path / "src/vitox/reporting.py")
    return tmp_path


def rewrite_manifest(root, edit):
    path = root / f"report/tables/{STEM}.manifest.json"
    manifest = json.loads(path.read_bytes())
    edit(manifest)
    data = json.dumps(manifest).encode("utf-8")
    path.write_bytes(data)
    path.with_suffix(".sha256").write_bytes(
        f"{hashlib.sha256(data).hexdigest()}  {path.name}\n".encode("ascii")
    )


def test_actual_demo_and_empty_real_are_read_only_and_never_generate(report_root, monkeypatch):
    def must_not_run(*args, **kwargs):
        raise AssertionError("Page must only read A12 artifacts")

    monkeypatch.setattr(reporting, "generate", must_not_run)
    monkeypatch.setattr(reporting, "make_figures", must_not_run)
    before = {p: p.read_bytes() for p in report_root.rglob("*") if p.is_file()}
    demo = results_view.load_report("demo", "macro_f1", root=report_root)
    real = results_view.load_report("real", "macro_f1", root=report_root)
    assert len(demo.summary["cohorts"]) == 1 and demo.summary["is_mock"] is True
    assert not real.summary["cohorts"] and real.summary["is_mock"] is False
    assert demo.assets[f"report/figures/{STEM}__drop.png"].startswith(b"\x89PNG")
    assert before == {p: p.read_bytes() for p in report_root.rglob("*") if p.is_file()}


def test_table_preserves_percent_units_missing_values_and_cohort_filter():
    report = results_view.load_report("demo", "macro_f1")
    rows = results_view.table_rows(report.summary)
    strip = next(row for row in rows if row["Kiểu né"] == "Bỏ dấu")
    assert list(strip.values())[2:8] == ["80.00", "50.00", "70.00", "30.00", "20.00", "66.67"]
    assert sum(row["Bị né (%)"] == "N/A" for row in rows) == 6
    assert len(results_view.table_rows(report.summary, "62e99ef45fbe")) == 7
    assert results_view.table_rows(report.summary, "absent") == []


def test_table_does_not_clip_negative_or_over_100_percent():
    summary = results_view.load_report("demo", "macro_f1").summary
    summary["comparisons"][0].update(drop=-0.1, gain=0.2, recovery=2.0)
    row = results_view.table_rows(summary)[0]
    assert row["Tụt (điểm %)"] == "-10.00" and row["Hồi phục (%)"] == "200.00"


@pytest.mark.parametrize("mode,metric", [("../demo", "macro_f1"), ("demo", "../../secret")])
def test_selection_is_whitelisted(mode, metric):
    with pytest.raises(ValueError, match="Unsupported"):
        results_view.load_report(mode, metric)


def test_missing_metric_has_actionable_command(report_root):
    with pytest.raises(results_view.ReportUnavailable, match="Chưa có đủ"):
        results_view.load_report("demo", "char_f1", root=report_root)
    assert results_view.report_command("demo", "char_f1").endswith("--demo --metric char_f1")


@pytest.mark.parametrize(
    "relative",
    [
        f"report/tables/{STEM}.manifest.json",
        f"report/tables/{STEM}.json",
        f"report/figures/{STEM}__drop.png",
        f"report/figures/{STEM}__recovery.svg",
        "src/vitox/reporting.py",
    ],
)
def test_hash_mismatch_prevents_display(report_root, relative):
    path = report_root / relative
    path.write_bytes(path.read_bytes() + b"changed")
    with pytest.raises(results_view.ReportUnavailable):
        results_view.load_report("demo", "macro_f1", root=report_root)


@pytest.mark.parametrize("change", ["edit", "add", "delete", "invalid"])
def test_current_inventory_must_match_even_on_next_load(report_root, change):
    results_view.load_report("demo", "macro_f1", root=report_root)
    path = report_root / "results/X1__stub_classifier__clean.json"
    if change == "edit":
        data = json.loads(path.read_bytes())
        data["metrics"]["macro_f1"] = 0.6
        path.write_text(json.dumps(data), encoding="utf-8")
    elif change == "add":
        (path.parent / "A99__new.json").write_text('{"exp":"A99"}', encoding="utf-8")
    elif change == "delete":
        path.unlink()
    else:
        path.write_text("{broken", encoding="utf-8")
    with pytest.raises(results_view.ReportUnavailable):
        results_view.load_report("demo", "macro_f1", root=report_root)


@pytest.mark.parametrize("change", ["path", "mode", "missing_hash"])
def test_manifest_cannot_redirect_paths_or_mix_modes(report_root, change):
    def edit(manifest):
        if change == "path":
            manifest["files"]["../../secret"] = "0" * 64
        elif change == "mode":
            manifest["mode"] = "real"
        else:
            manifest["files"].pop(f"report/tables/{STEM}.csv")

    rewrite_manifest(report_root, edit)
    with pytest.raises(results_view.ReportUnavailable):
        results_view.load_report("demo", "macro_f1", root=report_root)


def test_summary_cannot_claim_different_scores_even_if_rehashed(report_root):
    path = report_root / f"report/tables/{STEM}.json"
    summary = json.loads(path.read_bytes())
    summary["comparisons"][1]["recovery"] = 1.0
    path.write_bytes(json.dumps(summary).encode("utf-8"))
    rewrite_manifest(
        report_root,
        lambda manifest: manifest["files"].update(
            {f"report/tables/{STEM}.json": hashlib.sha256(path.read_bytes()).hexdigest()}
        ),
    )
    with pytest.raises(results_view.ReportUnavailable, match="không còn khớp"):
        results_view.load_report("demo", "macro_f1", root=report_root)
