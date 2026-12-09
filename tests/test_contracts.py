"""Kiểm tra bộ nối ghép tuân thủ giao diện và offset Unicode chung."""

import inspect
import math
import random
import unicodedata
from collections.abc import Callable
from dataclasses import asdict
from typing import get_type_hints

import pytest

from vitox.contracts import (
    EVASION_KINDS,
    LABELS,
    Classifier,
    Decoded,
    Decoder,
    Perturbed,
    Perturber,
    Span,
    SpanTagger,
)
from vitox.stubs import decode, perturb, predict_proba, tag_spans

SAMPLE_TEXTS = ["Đồ án tiếng Việt", "👩🏽‍💻 Xin chào 😀!", "", "e\u0301", "  \t\n"]


@pytest.mark.parametrize("text", SAMPLE_TEXTS)
def test_decode_contract(text: str) -> None:
    """Kiểu trả về, số offset và từng đoạn phải khớp code point đầu vào."""
    result = decode(text)
    assert isinstance(result, Decoded)
    assert result.text == text
    assert isinstance(result.to_input, list)
    assert len(result.to_input) == len(result.text)
    for character, interval in zip(result.text, result.to_input, strict=True):
        assert isinstance(interval, tuple)
        start, end = interval
        assert isinstance(start, int) and isinstance(end, int)
        assert 0 <= start < end <= len(text)
        assert text[start:end] == character


@pytest.mark.parametrize("text", SAMPLE_TEXTS)
@pytest.mark.parametrize("kind", EVASION_KINDS)
def test_perturb_contract(text: str, kind: str) -> None:
    """Mỗi ký tự biến thể có offset hợp lệ và truy được ký tự gốc tương ứng."""
    result = perturb(text, kind=kind, rate=1.0, seed=42)
    assert isinstance(result, Perturbed)
    assert isinstance(result.text, str)
    assert result.kind == kind
    assert isinstance(result.to_orig, list)
    assert len(result.to_orig) == len(result.text)
    for character, index in zip(result.text, result.to_orig, strict=True):
        assert isinstance(index, int)
        assert 0 <= index < len(text)
        if kind == "strip_diacritic":
            source = unicodedata.normalize("NFD", text[index].replace("đ", "d"))
            source = source.replace("Đ", "D")
            assert character in source
        elif kind == "repeat":
            assert character == text[index]
        elif kind in {"insert_char", "split_join"}:
            assert character == text[index] or character in {" ", ".", "_"}
        elif kind == "leet":
            assert character == text[index] or character in {"*", "!"}


@pytest.mark.parametrize("text", SAMPLE_TEXTS)
def test_classifier_and_tagger_contracts(text: str) -> None:
    """Phân loại có đủ nhãn/xác suất; span chỉ được nằm trong câu đầu vào."""
    probabilities = predict_proba([text])
    assert isinstance(probabilities, list)
    assert len(probabilities) == 1
    assert isinstance(probabilities[0], dict)
    assert set(probabilities[0]) == set(LABELS)
    for value in probabilities[0].values():
        assert isinstance(value, float)
        assert math.isfinite(value) and 0.0 <= value <= 1.0
    assert sum(probabilities[0].values()) == pytest.approx(1.0)

    spans = tag_spans(text)
    assert isinstance(spans, list)
    for span in spans:
        assert isinstance(span, Span)
        assert 0 <= span.start < span.end <= len(text)


def test_strip_diacritic_preserves_offsets() -> None:
    """Bỏ dấu cả đ/Đ và giữ nguyên emoji, dấu câu, khoảng trắng."""
    text = "Đồ án 👩🏽‍💻, tiếng Việt!"
    result = perturb(text, "strip_diacritic", 1.0, 42)
    assert result.text == "Do an 👩🏽‍💻, tieng Viet!"
    assert result.to_orig == list(range(len(text)))
    assert text == "Đồ án 👩🏽‍💻, tiếng Việt!"


@pytest.mark.parametrize("kind", EVASION_KINDS)
def test_zero_rate_is_identity(kind: str) -> None:
    """rate=0 giữ nguyên văn bản gốc và ánh xạ vị trí."""
    text = "Đồ án 😀"
    assert perturb(text, kind, 0.0, 42) == Perturbed(text, kind, list(range(len(text))))


def test_seed_is_reproducible_without_global_random_changes() -> None:
    """Kết quả lặp lại theo seed và không tác động RNG của thành viên khác."""
    state = random.getstate()
    first = perturb("Đồ án tiếng Việt " * 10, "strip_diacritic", 0.5, 42)
    assert first == perturb("Đồ án tiếng Việt " * 10, "strip_diacritic", 0.5, 42)
    assert random.getstate() == state


@pytest.mark.parametrize("rate", [-0.1, 1.1, float("nan"), float("inf")])
def test_invalid_rate_is_rejected(rate: float) -> None:
    """Không âm thầm nhận tỷ lệ biến đổi ngoài hợp đồng."""
    with pytest.raises(ValueError, match="rate"):
        perturb("Xin chào", "strip_diacritic", rate, 42)


def test_unknown_kind_is_rejected() -> None:
    """Phát hiện tên kiểu né bị gõ sai ngay khi ghép."""
    with pytest.raises(ValueError, match="kind"):
        perturb("Xin chào", "unknown", 1.0, 42)


def test_empty_batch_and_independent_predictions() -> None:
    """Batch rỗng hợp lệ, kết quả từng câu không dùng chung dict có thể sửa."""
    assert predict_proba([]) == []
    predictions = predict_proba(SAMPLE_TEXTS)
    assert len(predictions) == len(SAMPLE_TEXTS)
    predictions[0]["CLEAN"] = 0.0
    assert predictions[1]["CLEAN"] == 1.0
    assert predict_proba([SAMPLE_TEXTS[0]])[0]["CLEAN"] == 1.0


def test_span_serializes_to_original_text_offsets() -> None:
    """Dataclass Span dùng được với JSON và lát cắt trên văn bản gốc."""
    text = "😀 tiếng Việt"
    span = Span(2, len(text))
    assert text[span.start : span.end] == "tiếng Việt"
    assert asdict(span) == {"start": 2, "end": len(text)}


@pytest.mark.parametrize(
    ("implementation", "protocol"),
    [(perturb, Perturber), (decode, Decoder), (predict_proba, Classifier), (tag_spans, SpanTagger)],
)
def test_function_signatures_match_contracts(
    implementation: Callable[..., object], protocol: type
) -> None:
    """Chữ ký và type hint của bản giả khớp giao diện dùng chung."""
    expected = inspect.signature(protocol.__call__)
    expected = expected.replace(parameters=list(expected.parameters.values())[1:])
    assert inspect.signature(implementation) == expected
    assert get_type_hints(implementation) == get_type_hints(protocol.__call__)
