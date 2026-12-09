"""Sinh sáu kiểu biến thể với rate theo âm tiết và ánh xạ code point về câu gốc.

Ký tự mới được neo về ký tự nguồn đã thay hoặc ký tự liền trước nơi chèn.
to_orig là provenance, không yêu cầu ký tự sau thay thế bằng ký tự nguồn.
Không chuẩn hóa NFC toàn văn bản, không dùng RNG toàn cục hoặc tải dữ liệu.
"""

import random
import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from vitox.contracts import EVASION_KINDS, Perturbed
from vitox.evasion.lexicon import TEENCODE_RULES

DEFAULT_RATES: Mapping[str, float] = MappingProxyType(
    {kind: 0.30 if kind in {"teencode", "strip_diacritic"} else 0.10 for kind in EVASION_KINDS}
)
MIX_COUNTS: Mapping[str, int] = MappingProxyType(
    {
        "insert_char": 0,
        "strip_diacritic": 70,
        "teencode": 245,
        "split_join": 14,
        "repeat": 8,
        "leet": 8,
    }
)
MIX_WEIGHTS: Mapping[str, float] = MappingProxyType(
    {kind: MIX_COUNTS[kind] / sum(MIX_COUNTS.values()) for kind in EVASION_KINDS}
)

_BASE_LETTERS = frozenset("abcdeghiklmnopqrstuvxy")
_VOWELS = frozenset("aeiouy")
_VN_MARKS = frozenset("\u0300\u0301\u0303\u0309\u0323\u0306\u0302\u031b")
_SYLLABLE = re.compile(
    r"(?:ngh|ng|gh|kh|ph|th|tr|ch|nh|qu|[bcdghklmnpqrstvxy])?"
    r"[aeiouy]{1,3}(?:ch|ng|nh|[cmnpt])?\Z"
)
_SURNAMES = frozenset(
    {
        "nguyen",
        "tran",
        "le",
        "pham",
        "hoang",
        "huynh",
        "phan",
        "vu",
        "vo",
        "dang",
        "bui",
        "do",
        "ho",
        "ngo",
        "duong",
        "ly",
        "dinh",
        "ta",
        "lam",
        "mai",
        "doan",
        "trinh",
        "to",
    }
)
_ACRONYMS = frozenset({"AI", "IT", "UI", "VN", "TP", "HCM", "SG", "HN"})
_SURNAME_KEYS = _SURNAMES | frozenset(
    unicodedata.normalize("NFD", name)
    for name in (
        "nguyễn",
        "trần",
        "lê",
        "phạm",
        "hoàng",
        "huỳnh",
        "phan",
        "vũ",
        "võ",
        "đặng",
        "bùi",
        "đỗ",
        "hồ",
        "ngô",
        "dương",
        "lý",
        "đinh",
        "tạ",
        "lâm",
        "mai",
        "đoàn",
        "trịnh",
        "tô",
    )
)


@dataclass(frozen=True)
class _Token:
    start: int
    end: int
    letters: tuple[tuple[int, int], ...]


@dataclass(frozen=True)
class _Edit:
    start: int
    end: int
    text: str
    origins: tuple[int, ...]


def _fold(text: str) -> str:
    return "".join(
        char for char in unicodedata.normalize("NFD", text) if not unicodedata.combining(char)
    ).translate(str.maketrans("đĐ", "dD"))


def _tokens(text: str) -> list[_Token]:
    result = []
    index = 0
    while index < len(text):
        if not text[index].isalpha():
            index += 1
            continue
        start = index
        letters = []
        while index < len(text) and text[index].isalpha():
            left = index
            index += 1
            while index < len(text) and unicodedata.category(text[index]).startswith("M"):
                index += 1
            letters.append((left, index))
        result.append(_Token(start, index, tuple(letters)))
    return result


def _is_vietnamese(text: str, token: _Token) -> bool:
    for left, right in token.letters:
        decomposed = unicodedata.normalize("NFD", text[left:right]).lower().replace("đ", "d")
        if decomposed[0] not in _BASE_LETTERS:
            return False
        if any(mark not in _VN_MARKS for mark in decomposed[1:]):
            return False
        if len(decomposed) > 1 and decomposed[0] not in _VOWELS:
            return False
    return _SYLLABLE.fullmatch(_fold(text[token.start : token.end]).lower()) is not None


def _name_case(word: str) -> bool:
    return word[0].isupper() and word[1:].islower()


def _protected(text: str, tokens: list[_Token]) -> list[tuple[int, int]]:
    intervals = []
    for pattern in (
        r"https?://\S+|www\.\S+",
        r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}",
        r"(?<!\w)@[^\s@]+",
    ):
        intervals.extend((match.start(), match.end()) for match in re.finditer(pattern, text, re.I))
    for match in re.finditer(r"\S+", text):
        value = match.group()
        if any(char.isdigit() for char in value) or "_" in value or value.startswith("#"):
            intervals.append((match.start(), match.end()))
    index = 0
    while index < len(tokens):
        token = tokens[index]
        word = text[token.start : token.end]
        if word in _ACRONYMS:
            intervals.append((token.start, token.end))
        surname = unicodedata.normalize("NFD", word.lower()) in _SURNAME_KEYS and word[0].isupper()
        if surname:
            intervals.append((token.start, token.end))
        if not _name_case(word) and not (surname and word.isupper()):
            index += 1
            continue
        end_index = index + 1
        while end_index < len(tokens):
            following = tokens[end_index]
            gap = text[tokens[end_index - 1].end : following.start]
            value = text[following.start : following.end]
            if not gap.isspace() or "\n" in gap or "\r" in gap:
                break
            if not _name_case(value) and not (surname and value.isupper()):
                break
            end_index += 1
        if end_index - index >= 2:
            intervals.append((token.start, tokens[end_index - 1].end))
            index = end_index
        else:
            index += 1
    return intervals


def _strip(text: str, token: _Token) -> _Edit:
    characters, origins = [], []
    for index in range(token.start, token.end):
        value = _fold(text[index])
        characters.extend(value)
        origins.extend([index] * len(value))
    return _Edit(token.start, token.end, "".join(characters), tuple(origins))


def _teencode(text: str, token: _Token, variant: str) -> _Edit:
    # Levenshtein tự cài trên chữ đã bỏ dấu để neo chữ đầu ra vào chữ nguồn.
    source = [_fold(text[left:right]).lower() for left, right in token.letters]
    target = [_fold(char).lower() for char in variant]
    n, m = len(source), len(target)
    costs = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        costs[i][0] = i
    for j in range(m + 1):
        costs[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            costs[i][j] = min(
                costs[i - 1][j] + 1,
                costs[i][j - 1] + 1,
                costs[i - 1][j - 1] + (source[i - 1] != target[j - 1]),
            )
    aligned = [0] * m
    i, j = n, m
    while j:
        # Khi bằng chi phí, xóa hậu tố trước để neo thay thế về chữ nguồn sớm nhất.
        if i and costs[i][j] == costs[i - 1][j] + 1:
            i -= 1
        elif i and costs[i][j] == costs[i - 1][j - 1] + (source[i - 1] != target[j - 1]):
            aligned[j - 1] = token.letters[i - 1][0]
            i, j = i - 1, j - 1
        else:
            aligned[j - 1] = token.letters[max(i - 1, 0)][0]
            j -= 1
    rendered = "".join(
        char.upper() if text[origin].isupper() else char
        for char, origin in zip(variant, aligned, strict=True)
    )
    return _Edit(token.start, token.end, rendered, tuple(aligned))


def _split(text: str, token: _Token) -> _Edit:
    characters, origins = [], []
    for index, (left, right) in enumerate(token.letters):
        characters.extend(text[left:right])
        origins.extend(range(left, right))
        if index < len(token.letters) - 1:
            characters.append(" ")
            origins.append(right - 1)
    return _Edit(token.start, token.end, "".join(characters), tuple(origins))


def _render(text: str, kind: str, edits: list[_Edit]) -> Perturbed:
    fragments, origins = [], []
    cursor = 0
    for edit in edits:
        if not cursor <= edit.start <= edit.end <= len(text) or len(edit.text) != len(edit.origins):
            raise RuntimeError("Invalid or overlapping perturbation edits")
        fragments.extend((text[cursor : edit.start], edit.text))
        origins.extend(range(cursor, edit.start))
        origins.extend(edit.origins)
        cursor = edit.end
    fragments.append(text[cursor:])
    origins.extend(range(cursor, len(text)))
    return Perturbed("".join(fragments), kind, origins)


def perturb(text: str, kind: str, rate: float, seed: int) -> Perturbed:
    """Sinh biến thể trên âm tiết hợp lệ, dùng seed cục bộ và trả provenance từng ký tự.

    Chèn dấu/khoảng trắng neo vào code point liền trước. Lặp giữ nguồn từng ký tự;
    thay teencode dùng căn chỉnh Levenshtein cố định. Không ép câu phải thay đổi.
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if kind not in EVASION_KINDS:
        raise ValueError(f"Unknown evasion kind: {kind!r}")
    if isinstance(rate, bool) or not isinstance(rate, (int, float)) or not 0 <= rate <= 1:
        raise ValueError("rate must be a finite number between 0 and 1")
    if type(seed) is not int:
        raise ValueError("seed must be an integer")
    if not text or rate == 0:
        return Perturbed(text, kind, list(range(len(text))))

    rng = random.Random(seed)
    tokens = _tokens(text)
    protected = _protected(text, tokens)
    usable = [
        _is_vietnamese(text, token)
        and not any(token.start < end and start < token.end for start, end in protected)
        for token in tokens
    ]
    edits = []
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if not usable[index]:
            index += 1
            continue
        word = text[token.start : token.end]
        # Chỉ so sánh dạng phân rã trên bản sao để tra từ, không NFC lại câu gốc.
        lookup = unicodedata.normalize("NFD", word.lower())
        variants = tuple(
            rule.variant
            for rule in TEENCODE_RULES
            if unicodedata.normalize("NFD", rule.canonical) == lookup
        )
        can_split = len(token.letters) >= 3
        can_join = False
        if index + 1 < len(tokens) and usable[index + 1]:
            gap = text[token.end : tokens[index + 1].start]
            can_join = bool(gap) and gap.isspace() and "\n" not in gap and "\r" not in gap
        vowel_positions = [
            left for left, _ in token.letters if _fold(text[left]).lower() in _VOWELS
        ]
        eligible = {
            "strip_diacritic": _fold(word) != word,
            "teencode": bool(variants),
            "insert_char": can_split,
            "repeat": len(token.letters) >= 2,
            "leet": bool(vowel_positions) and len(token.letters) >= 2,
            "split_join": can_split or can_join,
        }[kind]
        if not eligible or rng.random() >= rate:
            index += 1
            continue

        if kind == "strip_diacritic":
            edits.append(_strip(text, token))
        elif kind == "teencode":
            edits.append(_teencode(text, token, rng.choice(variants)))
        elif kind == "insert_char":
            position = rng.choice(token.letters[:-1])[1]
            edits.append(_Edit(position, position, rng.choice((".", "_")), (position - 1,)))
        elif kind == "repeat":
            left, right = token.letters[-1]
            count = rng.randint(1, 2)
            edits.append(
                _Edit(right, right, text[left:right] * count, tuple(range(left, right)) * count)
            )
        elif kind == "leet":
            left = rng.choice(vowel_positions)
            right = next(end for start, end in token.letters if start == left)
            choices = ("*", "!") if _fold(text[left]).lower() == "i" else ("*",)
            edits.append(_Edit(left, right, rng.choice(choices), (left,)))
        elif can_join and (not can_split or rng.randrange(7) != 0):
            edits.append(_Edit(token.end, tokens[index + 1].start, "", ()))
            index += 1  # Tiêu thụ cả âm tiết bên phải, không tạo cặp chồng nhau.
        else:
            edits.append(_split(text, token))
        index += 1
    return _render(text, kind, edits)
