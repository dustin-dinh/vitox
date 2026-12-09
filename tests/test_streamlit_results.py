"""A13 page navigation and rendering using Streamlit's app runner."""

import json
from pathlib import Path

from streamlit.testing.v1 import AppTest

from vitox import app_support, reporting, results_view

ENTRY = Path(__file__).resolve().parents[1] / "app/main.py"


def results_app():
    app = AppTest.from_file(ENTRY, default_timeout=15).run()
    return app.switch_page("views/results.py").run()


def demo_app():
    return results_app().selectbox(key="results_mode").select("demo").run()


def test_results_default_real_is_empty_and_does_not_invoke_models(monkeypatch):
    def must_not_run(*args, **kwargs):
        raise AssertionError("Results page invoked a model or generator")

    monkeypatch.setattr(app_support, "compare_defense", must_not_run)
    monkeypatch.setattr(reporting, "generate", must_not_run)
    app = results_app()
    assert not app.exception
    assert app.title[0].value == "ViTox · Kết quả"
    assert app.selectbox(key="results_mode").value == "real"
    assert "Chưa có bản ghi phù hợp" in app.info[0].value
    assert not app.dataframe and not app.warning
    assert len(app.get("image")) == 2


def test_demo_shows_exact_a12_table_plots_and_downloads():
    app = demo_app()
    assert not app.exception and "JSON giả" in app.warning[0].value
    assert len(app.dataframe) == 1 and len(app.get("image")) == 2
    frame = app.dataframe[0].value
    strip = frame[frame["Kiểu né"] == "Bỏ dấu"].iloc[0]
    assert strip["Hồi phục (%)"] == "66.67" and strip["Tụt (điểm %)"] == "30.00"
    assert len(frame) == 7 and (frame["Bị né (%)"] == "N/A").sum() == 6
    assert len(app.get("download_button")) == 3
    assert any("tất cả nhóm" in caption.value for caption in app.caption)
    app = app.selectbox(key="results_cohort_demo_macro_f1").select("62e99ef45fbe").run()
    assert not app.exception and len(app.dataframe[0].value) == 7


def test_mode_switch_does_not_keep_demo_table_in_real():
    app = demo_app().selectbox(key="results_mode").select("real").run()
    assert not app.exception and not app.dataframe and not app.warning
    assert "Chưa có bản ghi phù hợp" in app.info[0].value


def test_missing_metric_clears_previous_table_and_images():
    app = demo_app().selectbox(key="results_metric").select("char_f1").run()
    assert not app.exception and not app.dataframe and not app.get("image")
    assert "--demo --metric char_f1" in app.code[0].value
    assert any("Chưa có đủ" in warning.value for warning in app.warning)


def test_corrupt_report_shows_rebuild_command_without_stale_results(monkeypatch):
    app = demo_app()

    def broken(*args, **kwargs):
        raise results_view.ReportUnavailable("SHA-256 không khớp.")

    monkeypatch.setattr(results_view, "load_report", broken)
    app.run()
    assert not app.exception and not app.dataframe and not app.get("image")
    assert any("SHA-256 không khớp" in warning.value for warning in app.warning)
    assert "--demo --metric macro_f1" in app.code[0].value


def test_navigation_back_preserves_submitted_analysis():
    app = AppTest.from_file(ENTRY, default_timeout=15).run()
    app.text_area(key="analysis_text").set_value("Xin chào")
    app.button(key="analyze_submit").click().run()
    app.switch_page("views/results.py").run()
    app.switch_page("views/analysis.py").run()
    assert not app.exception
    assert [metric.value for metric in app.metric] == ["CLEAN", "CLEAN"]
    assert app.text_area(key="analysis_text").value == "Xin chào"


def test_table_filter_keeps_seeds_separate_and_explains_plot_scope(tmp_path, monkeypatch):
    # Two synthetic cohorts exercise the UI only; not measured model performance.
    results = tmp_path / "results"
    results.mkdir()
    for seed in (42, 43):
        for path in (ENTRY.parents[1] / "results").glob("X1__*.json"):
            data = json.loads(path.read_bytes())
            data["seed"] = seed
            (results / f"s{seed}_{path.name}").write_text(json.dumps(data), encoding="utf-8")
    code = tmp_path / "src/vitox/reporting.py"
    code.parent.mkdir(parents=True)
    code.write_bytes(Path(reporting.__file__).read_bytes())
    reporting.generate(tmp_path, demo=True)
    monkeypatch.setattr(results_view, "REPO_ROOT", tmp_path)
    app = demo_app()
    assert not app.exception and len(app.dataframe[0].value) == 14
    selector = app.selectbox(key="results_cohort_demo_macro_f1")
    selected = selector.options[1]
    # Formatted option text includes seed and unique cohort ID.
    group_id = selected.split(" · ")[-1]
    selector.select(group_id).run()
    assert not app.exception and len(app.dataframe[0].value) == 7
    assert app.dataframe[0].value["Nhóm"].unique().tolist() == [group_id]
    assert len(app.get("image")) == 2
    assert any("bộ lọc nhóm chỉ áp dụng cho bảng" in c.value for c in app.caption)
