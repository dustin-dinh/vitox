"""A10: decode -> classify -> tag, with explicit decoded/input coordinates.

Default components are integration stubs, not trained models. The result is a
JSON-serializable dictionary; this module does not normalize input or load data.
"""

import math
from numbers import Real

from vitox import stubs
from vitox.contracts import LABELS, Classifier, Decoded, Decoder, Span, SpanTagger


def _validate_decoded(decoded: Decoded, input_length: int) -> None:
    if not isinstance(decoded, Decoded) or not isinstance(decoded.text, str):
        raise ValueError("decode must return Decoded with a string text")
    if not isinstance(decoded.to_input, list) or len(decoded.to_input) != len(decoded.text):
        raise ValueError("decode.to_input must have one interval per decoded code point")
    for interval in decoded.to_input:
        if not isinstance(interval, tuple) or len(interval) != 2:
            raise ValueError("decode.to_input intervals must be (start, end) tuples")
        start, end = interval
        if type(start) is not int or type(end) is not int or not 0 <= start < end <= input_length:
            raise ValueError("decode.to_input interval is outside the original input")


def _probabilities(batch: list[dict[str, float]]) -> dict[str, float]:
    if not isinstance(batch, list) or len(batch) != 1:
        raise ValueError("predict_proba must return exactly one result for one input")
    values = batch[0]
    if not isinstance(values, dict) or set(values) != set(LABELS):
        raise ValueError("predict_proba must return CLEAN, OFFENSIVE and HATE")
    result = {}
    for label in LABELS:
        value = values[label]
        if isinstance(value, bool) or not isinstance(value, Real):
            raise ValueError("Classifier probabilities must be real numbers")
        number = float(value)
        if not math.isfinite(number) or not 0 <= number <= 1:
            raise ValueError("Classifier probabilities must be finite and in [0, 1]")
        result[label] = number
    if not math.isclose(math.fsum(result.values()), 1.0, rel_tol=0, abs_tol=1e-6):
        raise ValueError("Classifier probabilities must sum to one")
    return result


def _validate_spans(spans: list[Span], decoded_length: int) -> None:
    if not isinstance(spans, list):
        raise ValueError("tag_spans must return a list of Span")
    for span in spans:
        if (
            not isinstance(span, Span)
            or type(span.start) is not int
            or type(span.end) is not int
            or not 0 <= span.start < span.end <= decoded_length
        ):
            raise ValueError("tag_spans returned an invalid span in decoded coordinates")


def _project_to_input(spans: list[Span], mapping: list[tuple[int, int]]) -> list[Span]:
    intervals = sorted({interval for span in spans for interval in mapping[span.start : span.end]})
    merged = []
    for start, end in intervals:
        if merged and start <= merged[-1].end:
            merged[-1].end = max(merged[-1].end, end)
        else:
            merged.append(Span(start, end))
    return merged


def _span_json(spans: list[Span], text: str) -> list[dict]:
    return [
        {"start": span.start, "end": span.end, "text": text[span.start : span.end]}
        for span in spans
    ]


def analyze(
    text: str,
    *,
    decoder: Decoder | None = None,
    classifier: Classifier | None = None,
    tagger: SpanTagger | None = None,
) -> dict:
    """Return one JSON-ready analysis, using stubs unless components are supplied.

    Each component is called once, in order. Classifier/tagger both receive the
    decoded text. Spans use Python code points and half-open intervals. Input
    highlights are the union of source intervals, without filling unmapped gaps.
    Equal probabilities use LABELS order (CLEAN, OFFENSIVE, HATE) as a stable tie.
    Component failures propagate; they are never converted to a CLEAN verdict.
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    decode = stubs.decode if decoder is None else decoder
    predict_proba = stubs.predict_proba if classifier is None else classifier
    tag_spans = stubs.tag_spans if tagger is None else tagger

    decoded = decode(text)
    _validate_decoded(decoded, len(text))
    probabilities = _probabilities(predict_proba([decoded.text]))
    decoded_spans = tag_spans(decoded.text)
    _validate_spans(decoded_spans, len(decoded.text))
    input_spans = _project_to_input(decoded_spans, decoded.to_input)

    return {
        "input_text": text,
        "decoded_text": decoded.text,
        "to_input": [[start, end] for start, end in decoded.to_input],
        "label": max(LABELS, key=probabilities.__getitem__),
        "probabilities": probabilities,
        "decoded_spans": _span_json(decoded_spans, decoded.text),
        "input_spans": _span_json(input_spans, text),
        "offset_unit": "python_codepoint",
        "span_convention": "half_open",
        "stub_components": [
            name
            for name, function in (
                ("decode", decode),
                ("predict_proba", predict_proba),
                ("tag_spans", tag_spans),
            )
            if getattr(function, "__module__", None) == stubs.__name__
        ],
    }
