"""A11's comparison and escaped highlighting, independent of Streamlit widgets."""

from html import escape

from vitox import stubs
from vitox.contracts import Classifier, Decoded, Decoder, SpanTagger
from vitox.pipeline import analyze


def _identity_decode(text: str) -> Decoded:
    return Decoded(text, [(i, i + 1) for i in range(len(text))])


def compare_defense(
    text: str,
    *,
    decoder: Decoder | None = None,
    classifier: Classifier | None = None,
    tagger: SpanTagger | None = None,
) -> dict:
    """Compare the same original input using identical classifier/tagger callables.

    Only the defended branch calls the supplied decoder. Original text is not
    stripped or normalized; both branches return highlights in its coordinates.
    Errors propagate so the UI cannot present a partial/stale result as success.
    """
    classify = stubs.predict_proba if classifier is None else classifier
    tag = stubs.tag_spans if tagger is None else tagger
    unprotected = analyze(text, decoder=_identity_decode, classifier=classify, tagger=tag)
    protected = analyze(text, decoder=decoder, classifier=classify, tagger=tag)
    return {"without_defense": unprotected, "with_defense": protected}


def highlight_html(text: str, spans: list[dict]) -> str:
    """Render only literal user text and fixed markup, preserving code point offsets.

    Do not trust span['text'] or treat input as Markdown/HTML. Overlapping/adjacent
    ranges are merged; uncovered gaps and Unicode sequences are kept unchanged.
    """
    intervals = []
    for span in spans:
        start, end = span["start"], span["end"]
        if type(start) is not int or type(end) is not int or not 0 <= start < end <= len(text):
            raise ValueError("Invalid original-text highlight interval")
        intervals.append((start, end))
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    pieces = []
    cursor = 0
    for start, end in merged:
        pieces.extend(
            [
                escape(text[cursor:start]),
                '<mark style="background:#ffe0a3;color:#24150a;border-radius:3px;padding:1px 0">',
                escape(text[start:end]),
                "</mark>",
            ]
        )
        cursor = end
    pieces.append(escape(text[cursor:]))
    return (
        '<div class="vitox-highlight" role="region" aria-label="Câu gốc được đánh dấu" '
        'style="white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.8;'
        'padding:12px;border:1px solid #aeb7c2;border-radius:8px">' + "".join(pieces) + "</div>"
    )
