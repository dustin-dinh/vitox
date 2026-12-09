"""A11 widget-level tests, using Streamlit's simulated app runner."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from vitox import app_support, stubs
from vitox.contracts import Decoded, Span

ENTRY = Path(__file__).resolve().parents[1] / "app/main.py"


def new_app():
    # Cold dataframe/PyArrow imports can exceed AppTest's default three seconds.
    return AppTest.from_file(ENTRY, default_timeout=15).run()


def submit(app, text):
    app.text_area(key="analysis_text").set_value(text)
    return app.button(key="analyze_submit").click().run()


def test_initial_screen_waits_for_submit_without_running_models(monkeypatch):
    def must_not_run(_):
        raise AssertionError("Model ran before submit")

    monkeypatch.setattr(app_support, "compare_defense", must_not_run)
    app = new_app()
    assert not app.exception
    assert app.title[0].value == "ViTox · Phân tích"
    assert len(app.text_area) == 1 and not app.metric


def test_submit_shows_two_labels_decoded_text_probabilities_and_stub_notice():
    app = submit(new_app(), "Xin chào 👩🏽‍💻")
    assert not app.exception
    assert [metric.value for metric in app.metric] == ["CLEAN", "CLEAN"]
    assert app.text[0].value == "Xin chào 👩🏽‍💻"
    assert len(app.dataframe) == 2
    assert "bản giả" in app.warning[0].value
    assert any("CLEAN = 100%" in caption.value for caption in app.caption)
    assert len(app.get("html")) == 2


def test_updated_models_change_defended_result_and_highlight_original(monkeypatch):
    monkeypatch.setattr(
        stubs,
        "decode",
        lambda _: Decoded("không tốt", [(0, 1)] * 5 + [(1, 2), (2, 3), (3, 4), (4, 5)]),
    )
    monkeypatch.setattr(
        stubs,
        "predict_proba",
        lambda texts: [
            {
                "CLEAN": 0.8 if texts == ["không tốt"] else 0.1,
                "OFFENSIVE": 0.1,
                "HATE": 0.1 if texts == ["không tốt"] else 0.8,
            }
        ],
    )
    monkeypatch.setattr(
        stubs, "tag_spans", lambda text: [Span(6, 9)] if text == "không tốt" else [Span(0, 1)]
    )
    app = submit(new_app(), "k tốt")
    assert not app.exception
    assert [metric.value for metric in app.metric] == ["HATE", "CLEAN"]
    assert app.text[0].value == "không tốt"
    highlights = app.get("html")
    assert ">k</mark>" in highlights[0].proto.body
    assert ">tốt</mark>" in highlights[1].proto.body
    assert "không tốt" not in highlights[1].proto.body


def test_blank_submit_clears_stale_results_and_does_not_invoke_models(monkeypatch):
    app = submit(new_app(), "Câu đầu")

    def must_not_run(_):
        raise AssertionError("Model ran for blank input")

    monkeypatch.setattr(app_support, "compare_defense", must_not_run)
    app = submit(app, " \n\t ")
    assert not app.exception and not app.metric
    assert "Nhập một câu" in app.warning[0].value


def test_component_failure_clears_previous_result_and_displays_error(monkeypatch):
    app = submit(new_app(), "Câu đầu")

    def broken(_):
        raise RuntimeError("model offline")

    monkeypatch.setattr(app_support, "compare_defense", broken)
    app = submit(app, "Câu sau")
    assert not app.exception and not app.metric
    assert "Chưa thể phân tích" in app.error[0].value


def test_sessions_do_not_share_submitted_text_or_results():
    first = submit(new_app(), "Riêng phiên một")
    second = new_app()
    assert first.text[0].value == "Riêng phiên một"
    assert second.text_area[0].value == "" and not second.metric
