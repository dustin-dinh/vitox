"""Kiểm thử bộ sinh thật: ngữ nghĩa rate, provenance và các phép biến đổi."""

import inspect
import json
import os
import random
import subprocess
import sys
import unicodedata
from pathlib import Path

import pytest

from vitox import stubs
from vitox.contracts import EVASION_KINDS, Perturbed, Perturber
from vitox.evasion import DEFAULT_RATES, MIX_COUNTS, MIX_WEIGHTS, perturb
from vitox.evasion.audit import read_csv
from vitox.evasion.lexicon import TEENCODE_RULES

TEXTS = [
    "",
    " \t\r\n",
    "😀👩🏽‍💻🇻🇳1️⃣",
    "xin chào không được vui đẹp",
    "không, được! vui? đẹp.",
    "KHÔNG ĐƯỢC",
    "không\tđược\r\nvui",
    "ca\u0300 đe\u0323p kho\u0302ng",
    "học Python tại https://example.com?q=1",
]


@pytest.mark.parametrize("kind", EVASION_KINDS)
@pytest.mark.parametrize("text", TEXTS)
def test_repeatable_seed_and_valid_character_provenance(kind: str, text: str) -> None:
    """Cùng đầu vào/seed ra cùng dữ liệu, map đủ ký tự và không thay RNG toàn cục."""
    state = random.getstate()
    result = perturb(text, kind, 0.7, 42)
    assert result == perturb(text, kind, 0.7, 42)
    assert isinstance(result, Perturbed)
    assert result.kind == kind
    assert len(result.to_orig) == len(result.text)
    assert all(type(index) is int and 0 <= index < len(text) for index in result.to_orig)
    assert random.getstate() == state
    if not text:
        assert result == Perturbed("", kind, [])


@pytest.mark.parametrize("kind", EVASION_KINDS)
def test_zero_rate_returns_exact_identity(kind: str) -> None:
    """Không đổi cả dấu câu, newline, NFD và emoji khi rate bằng 0."""
    text = "😀 ca\u0300 không\tđược\r\n"
    assert perturb(text, kind, 0.0, 7) == Perturbed(text, kind, list(range(len(text))))


@pytest.mark.parametrize("kind", EVASION_KINDS)
def test_positive_rate_does_not_force_a_change(kind: str) -> None:
    """Một âm tiết hợp lệ vẫn được phép không bị chọn ở rate nhỏ."""
    text = "không"
    assert perturb(text, kind, 0.1, 42) == Perturbed(text, kind, list(range(len(text))))


def test_strip_applies_to_whole_syllables_and_preserves_original_offsets() -> None:
    """rate chọn âm tiết, không chọn từng chữ có dấu trong âm tiết đó."""
    text = "được " * 1000
    result = perturb(text, "strip_diacritic", 0.3, 42)
    words = result.text.split()
    assert set(words) == {"được", "duoc"}
    assert 200 < words.count("duoc") < 400
    assert result.to_orig == list(range(len(text)))
    assert perturb("Đồ án tiếng Việt 😀", "strip_diacritic", 1.0, 42).text == "Do an tieng Viet 😀"


def test_ineligible_words_do_not_consume_sampling_draws() -> None:
    """Thêm số hoặc tiếng Anh không đổi tỷ lệ chọn trên chuỗi âm tiết Việt."""
    first = perturb("được " * 60, "strip_diacritic", 0.3, 42).text.split()
    second = perturb("được hello 20k " * 60, "strip_diacritic", 0.3, 42).text.split()[::3]
    assert first == second


def test_strip_nfd_removes_marks_without_reindexing_source() -> None:
    """Bỏ combining mark trên từ được chọn, giữ nguồn code point ban đầu."""
    text = "ca\u0300 đe\u0323p"
    result = perturb(text, "strip_diacritic", 1.0, 42)
    assert result.text == "ca dep"
    assert result.to_orig == [0, 1, 3, 4, 5, 7]


def test_insert_adds_one_separator_anchored_to_previous_character() -> None:
    """Chữ gốc không mất; ký tự chèn được neo về đúng vị trí bên trái."""
    text = "vui"
    result = perturb(text, "insert_char", 1.0, 42)
    assert len(result.text) == 4
    inserted = [index for index, char in enumerate(result.text) if char in {".", "_"}]
    assert len(inserted) == 1
    index = inserted[0]
    assert result.to_orig[index] == result.to_orig[index - 1]
    assert result.text[:index] + result.text[index + 1 :] == text
    assert [origin for i, origin in enumerate(result.to_orig) if i != index] == [0, 1, 2]


def test_split_adds_spaces_between_complete_graphemes() -> None:
    """Không chèn giữa chữ và dấu tổ hợp hoặc tách thành phần của emoji."""
    text = "cha\u0300o"
    result = perturb(text, "split_join", 1.0, 42)
    assert result.text == "c h a\u0300 o"
    assert result.to_orig == [0, 0, 1, 1, 2, 3, 3, 4]


def test_join_deletes_only_original_whitespace_and_avoids_overlap() -> None:
    """Hai âm tiết ngắn chỉ đủ điều kiện dính, âm tiết phải không bị dùng hai lần."""
    result = perturb("an\tem oi", "split_join", 1.0, 42)
    assert result.text == "anem oi"
    assert result.to_orig == [0, 1, 3, 4, 5, 6, 7]
    lines = perturb("an\rem\noi", "split_join", 1.0, 42)
    assert lines.text == "an\rem\noi"


def test_repeat_copies_the_final_source_letter() -> None:
    """Ký tự lặp là bản sao đúng chữ cuối và provenance của chữ đó."""
    text = "đẹp"
    result = perturb(text, "repeat", 1.0, 42)
    assert result.text in {"đẹpp", "đẹppp"}
    assert result.to_orig[:3] == [0, 1, 2]
    assert result.to_orig[3:] == [2] * (len(result.text) - 3)
    assert all(char == text[index] for char, index in zip(result.text, result.to_orig, strict=True))
    nfd = "ca\u0300"
    copied = perturb(nfd, "repeat", 1.0, 42)
    assert copied.text in {nfd + "a\u0300", nfd + "a\u0300" * 2}
    assert all(char == nfd[index] for char, index in zip(copied.text, copied.to_orig, strict=True))


def test_leet_changes_at_most_one_vowel_with_correct_source_anchor() -> None:
    """Phép thay không chèn ký tự mới hoặc thay chữ ngoài âm tiết được chọn."""
    text = "xin"
    result = perturb(text, "leet", 1.0, 42)
    assert result.text in {"x*n", "x!n"}
    assert result.to_orig == [0, 1, 2]
    assert perturb("đẹp", "leet", 1.0, 42) == Perturbed("đ*p", "leet", [0, 1, 2])


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("không", {"ko": [0, 2], "k": [0]}),
        ("được", {"dc": [0, 3], "đc": [0, 3]}),
        ("gì", {"j": [0]}),
        ("yêu", {"iu": [0, 2]}),
        ("KHÔNG", {"KO": [0, 2], "K": [0]}),
        ("Không", {"Ko": [0, 2], "K": [0]}),
    ],
)
def test_teencode_alignment_has_specific_source_anchors(text: str, expected: dict) -> None:
    """Không gán đều vị trí theo độ dài: chữ còn lại phải neo đúng chữ tương ứng."""
    for seed in (0, 7, 42):
        result = perturb(text, "teencode", 1.0, seed)
        assert result.text in expected
        assert result.to_orig == expected[result.text]


def test_teencode_handles_nfd_without_normalizing_untouched_text() -> None:
    """Tra từ trên bản sao phân rã, không làm lại toàn câu và mất offset gốc."""
    text = "kho\u0302ng"
    result = perturb(text, "teencode", 1.0, 42)
    assert result.text in {"ko", "k"}
    assert result.to_orig == ({"ko": [0, 2], "k": [0]}[result.text])
    outside = "ca\u0300 😀"
    assert perturb(outside, "teencode", 1.0, 42) == Perturbed(
        outside, "teencode", list(range(len(outside)))
    )


@pytest.mark.parametrize("kind", EVASION_KINDS)
def test_protected_ranges_remain_literal_with_identity_provenance(kind: str) -> None:
    """Các định danh/mã/emoji nhận diện được không bị biến đổi khi rate=1."""
    protected = [
        "Nguyễn Văn An",
        "NGUYỄN VĂN AN",
        "@nguoi_dung",
        "#dep",
        "user@example.com",
        "https://example.com/không?q=1",
        "COVID-19",
        "AB-123",
        "0901234567",
        "👩🏽‍💻🇻🇳1️⃣",
    ]
    text = "không; " + "; ".join(protected) + "; được"
    result = perturb(text, kind, 1.0, 42)
    for phrase in protected:
        start = text.index(phrase)
        end = start + len(phrase)
        recovered = [
            (char, origin)
            for char, origin in zip(result.text, result.to_orig, strict=True)
            if start <= origin < end
        ]
        assert "".join(char for char, _ in recovered) == phrase
        assert [origin for _, origin in recovered] == list(range(start, end))


@pytest.mark.parametrize("kind", EVASION_KINDS)
def test_no_eligible_words_is_a_no_op(kind: str) -> None:
    """Không ép thay chữ khi chỉ có số, emoji, mã và từ tiếng Anh rõ dạng."""
    text = "hello world Python code 123 AB-123 😀"
    assert perturb(text, kind, 1.0, 42) == Perturbed(text, kind, list(range(len(text))))


@pytest.mark.parametrize("kind", EVASION_KINDS)
def test_single_recognizable_surname_is_protected(kind: str) -> None:
    """Không đổi họ nhận diện được chỉ vì thiếu phần tên đứng sau."""
    text = "Nguyễn"
    assert perturb(text, kind, 1.0, 42) == Perturbed(text, kind, list(range(len(text))))


def test_person_name_check_does_not_erase_tone_distinctions() -> None:
    """Làm là động từ, không được nhầm với họ Lâm khi bảo vệ tên."""
    assert perturb("Làm", "teencode", 1.0, 42).text == "Lm"


def test_seed_is_repeatable_between_processes_and_hash_seeds(tmp_path: Path) -> None:
    """Không phụ thuộc thứ tự set/hash hoặc cwd khi thành viên chạy ở tiến trình khác."""
    script = (
        "import json; from dataclasses import asdict; "
        "from vitox.contracts import EVASION_KINDS; "
        "from vitox.evasion import perturb; "
        "from vitox.evasion.lexicon import TEENCODE_RULES; "
        "text=' '.join(rule.canonical for rule in TEENCODE_RULES); "
        "print(json.dumps([asdict(perturb(text,kind,0.5,42)) for kind in EVASION_KINDS]))"
    )
    outputs = []
    for value in ("0", "98765"):
        completed = subprocess.run(
            [sys.executable, "-c", script],
            cwd=tmp_path,
            env={**os.environ, "PYTHONHASHSEED": value},
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        outputs.append(completed.stdout)
    assert outputs[0] == outputs[1]


@pytest.mark.parametrize("kind", EVASION_KINDS)
def test_seed_can_produce_different_real_variants(kind: str) -> None:
    """Seed không bị bỏ qua; văn bản đủ dài tạo được hơn một đầu ra."""
    text = "không được vui đẹp với mình nói gì " * 4
    assert len({perturb(text, kind, 0.5, seed).text for seed in range(8)}) > 1


@pytest.mark.parametrize("rate", [-0.1, 1.1, float("nan"), float("inf"), "0.3", True])
def test_bad_rates_are_rejected_even_on_empty_input(rate: object) -> None:
    """Không nhận ngầm NaN, vô cực, chuỗi hoặc bool như một rate hợp lệ."""
    with pytest.raises(ValueError, match="rate"):
        perturb("", "repeat", rate, 42)


def test_imports_and_signature_are_compatible_with_the_shared_contract() -> None:
    """Thành viên đang import stubs.perturb cũng nhận bộ sinh thật, giữ chữ ký cũ."""
    assert stubs.perturb is perturb
    expected = inspect.signature(Perturber.__call__)
    expected = expected.replace(parameters=list(expected.parameters.values())[1:])
    assert inspect.signature(perturb) == expected
    with pytest.raises(ValueError, match="kind"):
        perturb("", "unknown", 0.5, 42)
    with pytest.raises(ValueError, match="seed"):
        perturb("", "repeat", 0.5, True)


def test_policy_and_lexicon_match_a3_train_evidence() -> None:
    """Không tự đưa trọng số hoặc từ điển từ dev/test vào bộ sinh."""
    root = Path(__file__).resolve().parents[1]
    rows = read_csv(root / "data/annotations/evasion_audit.csv")
    lookup = {row["id"]: row for row in rows}
    counts = {
        row["kind"]: int(row["unflagged_count"])
        for row in read_csv(root / "data/annotations/evasion_audit_frequencies.csv")
    }
    assert set(DEFAULT_RATES) == set(MIX_COUNTS) == set(MIX_WEIGHTS) == set(EVASION_KINDS)
    assert dict(MIX_COUNTS) == {kind: counts[kind] for kind in EVASION_KINDS}
    assert sum(MIX_WEIGHTS.values()) == pytest.approx(1.0)
    assert MIX_WEIGHTS["insert_char"] == 0.0
    for rule in TEENCODE_RULES:
        row = lookup[rule.audit_id]
        assert row["split"] == "train" and row["uncertain"] == "0"
        evidence = json.loads(row["evidence"])
        assert rule.variant in {
            item["observed_redacted"].lower() for item in evidence if item["kind"] == "teencode"
        }
        assert rule.canonical == unicodedata.normalize("NFC", rule.canonical)
