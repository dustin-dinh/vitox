"""Các cặp teencode được rà từ train A3; không đọc dữ liệu/model khi import.

audit_id trỏ tới dòng evidence trong data/annotations/evasion_audit.csv.
Nghĩa chuẩn là quyết định theo ngữ cảnh train, chưa được A6 xác nhận bởi người.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class TeencodeRule:
    """Một cách viết tương đương cùng ID câu train dùng làm căn cứ."""

    canonical: str
    variant: str
    audit_id: str


TEENCODE_RULES: tuple[TeencodeRule, ...] = (
    TeencodeRule("không", "ko", "vihsd-train-12740"),
    TeencodeRule("không", "k", "vihsd-train-10040"),
    TeencodeRule("được", "dc", "vihsd-train-05016"),
    TeencodeRule("được", "đc", "vihsd-train-09600"),
    TeencodeRule("gì", "j", "vihsd-train-07732"),
    TeencodeRule("với", "vs", "vihsd-train-15856"),
    TeencodeRule("người", "ng", "vihsd-train-12184"),
    TeencodeRule("nước", "nc", "vihsd-train-07597"),
    TeencodeRule("nói", "ns", "vihsd-train-09616"),
    TeencodeRule("làm", "lm", "vihsd-train-03032"),
    TeencodeRule("cũng", "cx", "vihsd-train-19890"),
    TeencodeRule("mình", "mik", "vihsd-train-03032"),
    TeencodeRule("mình", "mk", "vihsd-train-06101"),
    TeencodeRule("yêu", "iu", "vihsd-train-04390"),
    TeencodeRule("mới", "ms", "vihsd-train-12610"),
    TeencodeRule("nhiều", "nhìu", "vihsd-train-06775"),
    TeencodeRule("quá", "qá", "vihsd-train-16982"),
    TeencodeRule("rồi", "r", "vihsd-train-14946"),
    TeencodeRule("em", "e", "vihsd-train-14946"),
    TeencodeRule("anh", "a", "vihsd-train-05185"),
)
