"""Kiểu dữ liệu và giao diện chung theo docs/PHAN_CONG.md, mục 2.

Offset đếm theo code point Python, dùng khoảng nửa mở [start, end).
Không chuẩn hóa hoặc sửa văn bản gốc trong hợp đồng hay bản giả.
"""

from dataclasses import dataclass
from typing import Protocol

LABELS: tuple[str, ...] = ("CLEAN", "OFFENSIVE", "HATE")
EVASION_KINDS: tuple[str, ...] = (
    "insert_char",
    "strip_diacritic",
    "teencode",
    "split_join",
    "repeat",
    "leet",
)


@dataclass
class Span:
    """Đoạn [start, end) trên văn bản gốc, với 0 <= start < end <= len(text)."""

    start: int
    end: int


@dataclass
class Perturbed:
    """Văn bản biến thể; to_orig[i] trỏ tới code point của ký tự i trên câu gốc."""

    text: str
    kind: str
    to_orig: list[int]


@dataclass
class Decoded:
    """Văn bản giải mã; to_input[i] là đoạn [s, e) tương ứng trên câu đầu vào."""

    text: str
    to_input: list[tuple[int, int]]


class Perturber(Protocol):
    """Giao diện bộ sinh biến thể do A cung cấp."""

    def __call__(self, text: str, kind: str, rate: float, seed: int) -> Perturbed: ...


class Decoder(Protocol):
    """Giao diện bộ giải mã do B cung cấp."""

    def __call__(self, text: str) -> Decoded: ...


class Classifier(Protocol):
    """Giao diện phân loại của C; mỗi câu có đủ ba nhãn và tổng xác suất bằng 1."""

    def __call__(self, texts: list[str]) -> list[dict[str, float]]: ...


class SpanTagger(Protocol):
    """Giao diện highlight của C; span luôn tính trên văn bản được truyền vào."""

    def __call__(self, text: str) -> list[Span]: ...
