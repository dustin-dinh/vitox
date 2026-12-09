"""A10 integration: component wiring, JSON and offset composition."""

import json
import subprocess
import sys

import pytest

from vitox import stubs
from vitox.contracts import Decoded, Span
from vitox.pipeline import analyze


@pytest.mark.parametrize("text", ["", "  \t\n", "Đồ án tiếng Việt", "👩🏽‍💻 Xin chào!", "e\u0301"])
def test_defaults_run_without_models_and_preserve_input_codepoints(text):
    result = analyze(text)
    assert result["input_text"] == result["decoded_text"] == text
    assert result["to_input"] == [[i, i + 1] for i in range(len(text))]
    assert result["label"] == "CLEAN"
    assert result["probabilities"] == {"CLEAN": 1.0, "OFFENSIVE": 0.0, "HATE": 0.0}
    assert result["decoded_spans"] == result["input_spans"] == []
    assert result["stub_components"] == ["decode", "predict_proba", "tag_spans"]
    assert json.loads(json.dumps(result, ensure_ascii=False, allow_nan=False)) == result


def test_components_receive_decoded_text_once_and_in_required_order():
    events = []

    def decode(text):
        events.append(("decode", text))
        return Decoded("ngu!", [(0, 1), (2, 3), (4, 5), (5, 6)])

    def classify(texts):
        events.append(("predict_proba", texts))
        return [{"CLEAN": 0.1, "OFFENSIVE": 0.2, "HATE": 0.7}]

    def tag(text):
        events.append(("tag_spans", text))
        return [Span(0, 3)]

    result = analyze("n g u!", decoder=decode, classifier=classify, tagger=tag)
    assert events == [("decode", "n g u!"), ("predict_proba", ["ngu!"]), ("tag_spans", "ngu!")]
    assert result["label"] == "HATE"
    assert result["decoded_spans"] == [{"start": 0, "end": 3, "text": "ngu"}]
    assert result["input_spans"] == [
        {"start": 0, "end": 1, "text": "n"},
        {"start": 2, "end": 3, "text": "g"},
        {"start": 4, "end": 5, "text": "u"},
    ]
    assert result["stub_components"] == []


def test_expansion_and_many_to_one_mapping_project_without_duplicate_highlights():
    result = analyze(
        "k",
        decoder=lambda _: Decoded("không", [(0, 1)] * 5),
        tagger=lambda _: [Span(0, 3), Span(2, 5)],
    )
    assert result["input_spans"] == [{"start": 0, "end": 1, "text": "k"}]
    assert result["decoded_spans"][1]["text"] == "ông"


def test_nonmonotonic_mapping_and_adjacent_intervals_are_merged_by_coverage():
    result = analyze(
        "abc",
        decoder=lambda _: Decoded("bac", [(1, 2), (0, 1), (2, 3)]),
        tagger=lambda _: [Span(0, 3)],
    )
    assert result["input_spans"] == [{"start": 0, "end": 3, "text": "abc"}]


def test_decoder_may_delete_all_text_without_invalid_offsets():
    result = analyze("abc", decoder=lambda _: Decoded("", []))
    assert result["decoded_text"] == "" and result["to_input"] == []


def test_default_components_are_resolved_at_call_time(monkeypatch):
    monkeypatch.setattr(stubs, "decode", lambda _: Decoded("abc", [(0, 1)] * 3))
    assert analyze("x")["decoded_text"] == "abc"


@pytest.mark.parametrize("text", [None, 12, b"text", ["text"]])
def test_non_string_input_fails_before_any_component(text):
    def must_not_run(_):
        raise AssertionError("Component called before input validation")

    with pytest.raises(TypeError, match="string"):
        analyze(text, decoder=must_not_run)


@pytest.mark.parametrize(
    "decoded",
    [
        "text",
        Decoded(1, []),
        Decoded("abc", [(0, 1)]),
        Decoded("a", [[0, 1]]),
        Decoded("a", [(-1, 1)]),
        Decoded("a", [(0, 2)]),
        Decoded("a", [(0, 0)]),
        Decoded("a", [(False, 1)]),
    ],
)
def test_malformed_decoder_output_is_rejected_before_classification(decoded):
    def must_not_run(_):
        raise AssertionError("Classifier called after invalid decoder output")

    with pytest.raises(ValueError, match="decode"):
        analyze("x", decoder=lambda _: decoded, classifier=must_not_run)


@pytest.mark.parametrize(
    "predictions",
    [
        [],
        [{}, {}],
        [{"CLEAN": 1.0}],
        [{"CLEAN": float("nan"), "OFFENSIVE": 0.0, "HATE": 0.0}],
        [{"CLEAN": float("inf"), "OFFENSIVE": 0.0, "HATE": 0.0}],
        [{"CLEAN": -0.1, "OFFENSIVE": 1.0, "HATE": 0.1}],
        [{"CLEAN": 0.5, "OFFENSIVE": 0.0, "HATE": 0.0}],
        [{"CLEAN": True, "OFFENSIVE": 0.0, "HATE": 0.0}],
        [{"CLEAN": "1.0", "OFFENSIVE": 0.0, "HATE": 0.0}],
    ],
)
def test_malformed_probabilities_are_rejected_before_tagging(predictions):
    def must_not_run(_):
        raise AssertionError("Tagger called after invalid classifier output")

    with pytest.raises(ValueError):
        analyze("x", classifier=lambda _: predictions, tagger=must_not_run)


@pytest.mark.parametrize(
    "spans",
    [None, [Span(0, 2)], [Span(-1, 1)], [Span(0, 0)], [Span(True, 1)], [{"start": 0, "end": 1}]],
)
def test_tag_spans_must_use_decoded_not_original_coordinates(spans):
    with pytest.raises(ValueError, match="tag_spans"):
        analyze("long original", decoder=lambda _: Decoded("x", [(0, 4)]), tagger=lambda _: spans)


def test_model_errors_propagate_instead_of_becoming_clean():
    def broken_classifier(_):
        raise RuntimeError("model unavailable")

    with pytest.raises(RuntimeError, match="model unavailable"):
        analyze("text", classifier=broken_classifier)


def test_probability_ties_are_stable_and_output_does_not_mutate_model_state():
    stored = {"HATE": 0.5, "OFFENSIVE": 0.5, "CLEAN": 0.0}
    result = analyze("text", classifier=lambda _: [stored])
    assert result["label"] == "OFFENSIVE"
    result["probabilities"]["HATE"] = 0.0
    assert stored["HATE"] == 0.5


def test_pipeline_imports_and_runs_from_installed_package_outside_repo(tmp_path):
    completed = subprocess.run(
        [
            sys.executable,
            "-I",
            "-c",
            "import json; from vitox.pipeline import analyze; print(json.dumps(analyze(''), allow_nan=False))",
        ],
        cwd=tmp_path,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert json.loads(completed.stdout)["stub_components"] == [
        "decode",
        "predict_proba",
        "tag_spans",
    ]
