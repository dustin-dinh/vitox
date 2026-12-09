"""Bộ nối ghép: perturb thật của A5 và ba bản giả còn lại.

Import trực tiếp từ vitox.stubs. Không cần dữ liệu, model hoặc thư viện NLP.
"""

from vitox.contracts import Decoded, Span
from vitox.evasion import perturb as perturb


def decode(text: str) -> Decoded:
    """Giữ nguyên câu, ánh xạ từng ký tự về đúng đoạn trong đầu vào."""
    return Decoded(text=text, to_input=[(index, index + 1) for index in range(len(text))])


def predict_proba(texts: list[str]) -> list[dict[str, float]]:
    """Trả CLEAN=1.0 cho mọi câu, chỉ để thử luồng xử lý và định dạng đầu ra."""
    return [{"CLEAN": 1.0, "OFFENSIVE": 0.0, "HATE": 0.0} for _ in texts]


def tag_spans(text: str) -> list[Span]:
    """Trả danh sách rỗng; bản giả chưa phát hiện đoạn độc hại."""
    return []
