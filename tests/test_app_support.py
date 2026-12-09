"""A11 comparison uses one decoder; original highlights are escaped and exact."""

from html.parser import HTMLParser

import pytest

from vitox.app_support import compare_defense, highlight_html
from vitox.contracts import Decoded, Span


class HighlightReader(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text = []
        self.marked = []
        self.tags = []
        self.in_mark = False

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        if tag == "mark":
            self.in_mark = True

    def handle_endtag(self, tag):
        if tag == "mark":
            self.in_mark = False

    def handle_data(self, data):
        self.text.append(data)
        if self.in_mark:
            self.marked.append(data)


def test_raw_and_defended_paths_share_classifier_and_tagger_but_not_decoder():
    calls = []

    def decoder(text):
        calls.append(("decode", text))
        return Decoded("không tốt", [(0, 1)] * 5 + [(1, 2), (2, 3), (3, 4), (4, 5)])

    def classifier(texts):
        calls.append(("classify", texts))
        return [
            {
                "CLEAN": 0.8 if texts == ["không tốt"] else 0.1,
                "OFFENSIVE": 0.1,
                "HATE": 0.1 if texts == ["không tốt"] else 0.8,
            }
        ]

    def tagger(text):
        calls.append(("tag", text))
        return [Span(6, 9)] if text == "không tốt" else [Span(0, 1)]

    result = compare_defense("k tốt", decoder=decoder, classifier=classifier, tagger=tagger)
    assert calls == [
        ("classify", ["k tốt"]),
        ("tag", "k tốt"),
        ("decode", "k tốt"),
        ("classify", ["không tốt"]),
        ("tag", "không tốt"),
    ]
    assert result["without_defense"]["label"] == "HATE"
    assert result["with_defense"]["label"] == "CLEAN"
    assert result["without_defense"]["input_spans"] == [{"start": 0, "end": 1, "text": "k"}]
    assert result["with_defense"]["input_spans"] == [{"start": 2, "end": 5, "text": "tốt"}]


def test_default_comparison_is_honest_about_stubs_and_keeps_whitespace():
    result = compare_defense("  e\u0301 👩🏽‍💻 \n")
    for branch in result.values():
        assert branch["decoded_text"] == "  e\u0301 👩🏽‍💻 \n"
        assert branch["input_spans"] == []
        assert branch["label"] == "CLEAN"
    assert result["with_defense"]["stub_components"] == ["decode", "predict_proba", "tag_spans"]
    assert result["without_defense"]["stub_components"] == ["predict_proba", "tag_spans"]


def test_highlighting_escapes_user_html_and_ignores_supplied_span_text():
    text = '<script>alert("x")</script> & **text**\n👩🏽‍💻'
    html = highlight_html(text, [{"start": 0, "end": 8, "text": "<img src=x onerror=bad>"}])
    reader = HighlightReader()
    reader.feed(html)
    assert "".join(reader.text) == text
    assert "".join(reader.marked) == text[:8]
    assert set(reader.tags) == {"div", "mark"}
    assert "<script>" not in html and "<img" not in html


def test_highlight_merges_overlaps_but_does_not_bridge_unmarked_gaps():
    reader = HighlightReader()
    reader.feed(
        highlight_html(
            "abcdef", [{"start": 3, "end": 5}, {"start": 0, "end": 2}, {"start": 1, "end": 3}]
        )
    )
    assert reader.marked == ["abcde"]
    reader = HighlightReader()
    reader.feed(highlight_html("abcdef", [{"start": 0, "end": 1}, {"start": 3, "end": 4}]))
    assert reader.marked == ["a", "d"]
    assert "".join(reader.text) == "abcdef"


def test_highlight_uses_python_codepoints_and_preserves_unicode_sequences():
    text = "A👩🏽‍💻e\u0301B"
    reader = HighlightReader()
    reader.feed(highlight_html(text, [{"start": 1, "end": 7}]))
    assert "".join(reader.text) == text
    assert reader.marked == ["👩🏽‍💻e\u0301"]


@pytest.mark.parametrize("start,end", [(-1, 1), (0, 4), (1, 1), (True, 2)])
def test_invalid_highlight_offsets_are_rejected(start, end):
    with pytest.raises(ValueError, match="interval"):
        highlight_html("abc", [{"start": start, "end": end}])


def test_comparison_does_not_turn_component_failure_into_partial_success():
    def broken(_):
        raise RuntimeError("decoder offline")

    with pytest.raises(RuntimeError, match="decoder offline"):
        compare_defense("text", decoder=broken)
