"""Bốn bản giả để ghép hệ thống; không dùng làm mô hình hoặc kết quả thực nghiệm.

Import trực tiếp từ vitox.stubs. Không cần dữ liệu, model hoặc thư viện NLP.
"""

import random
import unicodedata

from vitox.contracts import EVASION_KINDS, Decoded, Perturbed, Span


def perturb(text: str, kind: str, rate: float, seed: int) -> Perturbed:
    """Bỏ dấu theo rate/seed; năm kiểu khác tạm giữ nguyên, có ánh xạ ký tự.

    Đây chỉ là bản tạm của A2. Bộ sinh đủ sáu kiểu sẽ được cài ở A5.
    rate phải thuộc [0, 1]; seed chỉ tác động bộ sinh ngẫu nhiên cục bộ.
    """
    if kind not in EVASION_KINDS:
        raise ValueError(f"Unknown evasion kind: {kind!r}")
    if not 0.0 <= rate <= 1.0:
        raise ValueError("rate must be between 0 and 1")

    rng = random.Random(seed)
    characters: list[str] = []
    to_orig: list[int] = []
    for index, character in enumerate(text):
        replacement = character
        if kind == "strip_diacritic":
            replacement = "".join(
                part
                for part in unicodedata.normalize("NFD", character)
                if not unicodedata.combining(part)
            ).translate(str.maketrans({"đ": "d", "Đ": "D"}))
            if replacement != character and rng.random() >= rate:
                replacement = character
        characters.extend(replacement)
        to_orig.extend([index] * len(replacement))

    return Perturbed(text="".join(characters), kind=kind, to_orig=to_orig)


def decode(text: str) -> Decoded:
    """Giữ nguyên câu, ánh xạ từng ký tự về đúng đoạn trong đầu vào."""
    return Decoded(text=text, to_input=[(index, index + 1) for index in range(len(text))])


def predict_proba(texts: list[str]) -> list[dict[str, float]]:
    """Trả CLEAN=1.0 cho mọi câu, chỉ để thử luồng xử lý và định dạng đầu ra."""
    return [{"CLEAN": 1.0, "OFFENSIVE": 0.0, "HATE": 0.0} for _ in texts]


def tag_spans(text: str) -> list[Span]:
    """Trả danh sách rỗng; bản giả chưa phát hiện đoạn độc hại."""
    return []
