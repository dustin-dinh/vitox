"""Project character-level gold coverage through perturbation provenance."""

from collections.abc import Sequence

from vitox.contracts import Span


def remap_spans(spans: Sequence[Span], to_orig: Sequence[int], original_length: int) -> list[Span]:
    """Return maximal covered runs in output coordinates, using half-open spans.

    Each output character inherits gold membership from its source code point.
    This also labels inserted characters anchored to gold, includes copies, and
    handles nonmonotonic provenance without filling gaps between distinct runs.
    Deleted source characters have no output position and are not hallucinated.
    """
    if type(original_length) is not int or original_length < 0:
        raise ValueError("original_length must be a nonnegative integer")
    covered = bytearray(original_length)
    for span in spans:
        if (
            not isinstance(span, Span)
            or type(span.start) is not int
            or type(span.end) is not int
            or not 0 <= span.start < span.end <= original_length
        ):
            raise ValueError("Invalid original span")
        covered[span.start : span.end] = b"\x01" * (span.end - span.start)
    output = []
    start = None
    for position, origin in enumerate(to_orig):
        if type(origin) is not int or not 0 <= origin < original_length:
            raise ValueError("to_orig must contain valid original code point indices")
        if covered[origin]:
            if start is None:
                start = position
        elif start is not None:
            output.append(Span(start, position))
            start = None
    if start is not None:
        output.append(Span(start, len(to_orig)))
    return output
