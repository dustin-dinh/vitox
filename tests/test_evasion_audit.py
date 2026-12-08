"""Kiểm tra lấy mẫu, truy vết evidence, che định danh và thống kê nhiều nhãn."""

import copy
import json
import random
from collections import Counter
from pathlib import Path

import pytest

from vitox.evasion.audit import (
    AUDIT_FIELDS,
    AUDIT_KINDS,
    CODEBOOK_VERSION,
    MANIFEST_FIELDS,
    TRAIN_SHA256,
    TrainRecord,
    build_annotations,
    file_sha256,
    find_redactions,
    frequencies,
    read_csv,
    read_train,
    redact_region,
    select_sample,
    validate_annotations,
    write_csv,
)


def as_csv_rows(rows: list[dict]) -> list[dict[str, str]]:
    """Mô phỏng kiểu chuỗi khi đọc lại CSV để kiểm tra nghiệp vụ xác thực."""
    return [{key: str(value) for key, value in row.items()} for row in rows]


def test_sampling_is_train_label_filtered_reproducible_without_replacement() -> None:
    """Không chọn CLEAN, không lấy lặp dòng, không đổi RNG toàn cục hay xóa câu trùng."""
    records = [
        TrainRecord(index, "CLEAN" if index < 3 else "HATE", "Cùng văn bản") for index in range(10)
    ]
    state = random.getstate()
    sample = select_sample(records, size=5, seed=42)
    assert sample == select_sample(records, size=5, seed=42)
    assert all(row.label == "HATE" for row in sample)
    assert len({row.source_row for row in sample}) == 5
    assert len({row.text for row in sample}) == 1
    assert random.getstate() == state
    assert records[0].label == "CLEAN"


@pytest.mark.parametrize("size", [0, -1, 2])
def test_sample_size_outside_population_is_rejected(size: int) -> None:
    """Từ chối yêu cầu không thể tạo mẫu đúng kích thước."""
    with pytest.raises(ValueError, match="size"):
        select_sample([TrainRecord(0, "OFFENSIVE", "Ví dụ")], size=size)


def test_reader_maps_original_labels_and_normalizes_nfc_only(tmp_path: Path) -> None:
    """Giữ nguyên chữ hoa/khoảng trắng/emoji và số bản ghi nguồn sau NFC."""
    path = tmp_path / "train.csv"
    write_csv(
        path,
        ["free_text", "label_id"],
        [
            {"free_text": "  E\u0301 😀\nDòng hai  ", "label_id": "1"},
            {"free_text": "Sạch", "label_id": "0"},
            {"free_text": "Nhãn còn lại", "label_id": "2"},
        ],
    )
    rows = read_train(path)
    assert rows[0] == TrainRecord(0, "OFFENSIVE", "  É 😀\nDòng hai  ")
    assert [row.label for row in rows] == ["OFFENSIVE", "CLEAN", "HATE"]
    assert rows[1].id == "vihsd-train-00001"


def test_unknown_original_label_is_rejected(tmp_path: Path) -> None:
    """Không âm thầm đổi mã nhãn lạ thành nhãn độc hại."""
    path = tmp_path / "train.csv"
    write_csv(path, ["free_text", "label_id"], [{"free_text": "abc", "label_id": "9"}])
    with pytest.raises(ValueError, match="schema/label"):
        read_train(path)


def test_redaction_masks_identifiers_preserving_evidence_offsets() -> None:
    """Tên/handle, email, URL, số điện thoại bị che nhưng không làm hỏng từ chứa tên ngắn."""
    text = "An Bình hello L làng @nick nick@example.com https://example.com/u/1 0901234567 NKYN_có"
    redactions = find_redactions(text, ["An Bình", "L", "NKYN"])
    masked = redact_region(text, redactions)
    for secret in ["An Bình", "@nick", "nick@example.com", "example.com", "0901234567", "NKYN"]:
        assert secret not in masked
    assert "làng" in masked and "_có" in masked
    assert redact_region(text, redactions, 0, 2) == "<REDACTED>"
    assert all(
        left["end"] <= right["start"]
        for left, right in zip(redactions, redactions[1:], strict=False)
    )


def test_evidence_uses_full_token_before_substring_and_handles_multiple_kinds() -> None:
    """Không nhầm k trong 20k là chữ viết tắt; một chuỗi được phép có nhiều kiểu."""
    sample = [TrainRecord(4, "OFFENSIVE", "😀 20k k abc"), TrainRecord(8, "HATE", "abc def")]
    rows = build_annotations(
        sample,
        [
            [1, {"teencode": ["k"]}],
            [2, {"split_join": ["abc"], "strip_diacritic": ["abc"]}],
        ],
    )
    evidence = json.loads(rows[0]["evidence"])
    assert evidence[0]["start"] == 6
    assert evidence[0]["observed_redacted"] == "k"
    assert rows[1]["has_observed_variant"] == 1
    validate_annotations(as_csv_rows(rows), sample)


def test_every_sample_requires_explicit_review() -> None:
    """Không coi câu chưa được đọc là câu âm tính mặc định."""
    sample = [TrainRecord(1, "HATE", "abc"), TrainRecord(2, "OFFENSIVE", "def")]
    for reviews in ([[1, {}]], [[1, {}], [1, {}]]):
        with pytest.raises(ValueError, match="every sample"):
            build_annotations(sample, reviews)


@pytest.mark.parametrize("field", ["source_row", "label", "text_sha256", "split", "seed"])
def test_validation_rejects_source_or_sampling_changes(field: str) -> None:
    """Membership không còn đúng phải dừng thay vì tạo bảng từ nguồn khác."""
    sample = [TrainRecord(1, "OFFENSIVE", "Đẹp quá")]
    rows = as_csv_rows(build_annotations(sample, [[1, {}]]))
    rows[0][field] = "tampered"
    with pytest.raises(ValueError, match="provenance"):
        validate_annotations(rows, sample)


def test_validation_rejects_missing_or_incorrect_evidence() -> None:
    """Nhãn dương cần evidence thật, offset không được vượt độ dài code point."""
    sample = [TrainRecord(1, "HATE", "😀 abc")]
    original = as_csv_rows(build_annotations(sample, [[1, {"teencode": ["abc"]}]]))
    missing = copy.deepcopy(original)
    missing[0]["evidence"] = "[]"
    with pytest.raises(ValueError, match="Missing evidence"):
        validate_annotations(missing, sample)
    invalid = copy.deepcopy(original)
    evidence = json.loads(invalid[0]["evidence"])
    evidence[0]["end"] = 999
    invalid[0]["evidence"] = json.dumps(evidence)
    with pytest.raises(ValueError, match="offsets"):
        validate_annotations(invalid, sample)


def test_frequency_uses_sentence_counts_and_full_sample_denominator() -> None:
    """Một câu nhiều kiểu không tăng mẫu số; tách đúng hai nhãn và cờ chưa chắc."""
    sample = [
        TrainRecord(0, "OFFENSIVE", "abc"),
        TrainRecord(1, "HATE", "abc"),
        TrainRecord(2, "HATE", "def"),
    ]
    rows = build_annotations(
        sample,
        [
            [1, {"teencode": ["abc"], "repeat": ["abc"]}],
            [2, {"teencode": ["abc"]}, [], "Cần rà lại", True],
            [3, {}],
        ],
    )
    table = {row["kind"]: row for row in frequencies(as_csv_rows(rows))}
    assert table["teencode"]["count"] == 2
    assert table["teencode"]["percent"] == 66.67
    assert table["teencode"]["offensive_count"] == 1
    assert table["teencode"]["hate_count"] == 1
    assert table["teencode"]["unflagged_count"] == 1
    assert table["teencode"]["uncertain_count"] == 1
    assert table["teencode"]["unflagged_percent"] == 33.33
    assert table["repeat"]["percent"] == 33.33
    assert table["any_variant"]["count"] == 2
    assert table["no_variant"]["count"] == 1
    assert table["needs_human_review"]["count"] == 1


def test_committed_audit_matches_manifest_and_result_without_raw_download() -> None:
    """CI xác minh đủ 500 nhãn thật và bảng thống kê mà không tải raw/test."""
    root = Path(__file__).resolve().parents[1]
    path = root / "data/annotations/evasion_audit.csv"
    rows = read_csv(path)
    manifest_path = root / "data/manifests/evasion_audit_sample.csv"
    assert len(rows) == len({row["id"] for row in rows}) == 500
    assert set(rows[0]) == set(AUDIT_FIELDS)
    assert {row["split"] for row in rows} == {"train"}
    assert {row["seed"] for row in rows} == {"42"}
    assert Counter(row["label"] for row in rows) == {"OFFENSIVE": 186, "HATE": 314}
    assert read_csv(manifest_path) == [{key: row[key] for key in MANIFEST_FIELDS} for row in rows]
    signatures = {}
    for row in rows:
        signature = tuple(row[kind] for kind in AUDIT_KINDS)
        assert signatures.setdefault(row["text_sha256"], signature) == signature
        kinds = [kind for kind in AUDIT_KINDS if row[kind] == "1"]
        assert row["evasion_kinds"] == ";".join(kinds)
        assert bool(kinds) == bool(int(row["has_observed_variant"]))
        assert {item["kind"] for item in json.loads(row["evidence"])} == set(kinds)
        expected_status = "ai_double_reviewed" if int(row["review_round"]) > 1 else "ai_reviewed"
        if row["human_reviewed"] == "1":
            expected_status = "human_reviewed"
        assert row["review_status"] == expected_status
        assert row["codebook_version"] == CODEBOOK_VERSION
        assert not find_redactions(row["text_redacted"], [])
    result = json.loads(
        (root / "results/A3__contextual_ai_review__observed_train.json").read_text(encoding="utf-8")
    )
    assert result["is_mock"] is False
    assert result["train_sha256"] == TRAIN_SHA256
    assert result["annotation_sha256"] == file_sha256(path)
    assert result["data_manifest_sha256"] == file_sha256(manifest_path)
    assert result["frequency_table"] == frequencies(rows)
    table = read_csv(root / "data/annotations/evasion_audit_frequencies.csv")
    assert table == as_csv_rows(result["frequency_table"])


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("review_status", "human_reviewed"),
        ("human_reviewed", "1"),
        ("annotator", "  "),
        ("annotation_method", "human_annotation"),
        ("review_round", "0"),
        ("review_round", "two"),
        ("codebook_version", "unknown"),
    ],
)
def test_validation_rejects_inconsistent_review_provenance(field: str, value: str) -> None:
    """Không cho dữ liệu chưa qua người được gắn trạng thái người rà hoặc mất nguồn gán nhãn."""
    sample = [TrainRecord(1, "OFFENSIVE", "Ví dụ")]
    rows = as_csv_rows(build_annotations(sample, [[1, {}]]))
    rows[0][field] = value
    with pytest.raises(ValueError, match="review|provenance"):
        validate_annotations(rows, sample)


@pytest.mark.parametrize("field", ["evidence", "redactions"])
@pytest.mark.parametrize("payload", ["null", "{}", "bad json"])
def test_validation_rejects_non_list_annotation_json(field: str, payload: str) -> None:
    """JSON hợp cú pháp nhưng sai kiểu cũng phải bị từ chối rõ ràng."""
    sample = [TrainRecord(1, "HATE", "abc")]
    rows = as_csv_rows(build_annotations(sample, [[1, {"teencode": ["abc"]}]]))
    rows[0][field] = payload
    with pytest.raises(ValueError, match="JSON|lists"):
        validate_annotations(rows, sample)


@pytest.mark.parametrize("offset", [True, 0.0, "0"])
@pytest.mark.parametrize("field", ["evidence", "redactions"])
def test_offsets_must_be_python_integers_not_bool_float_or_string(
    offset: object, field: str
) -> None:
    """Python coi bool là int, nhưng bool không phải offset ký tự hợp lệ trong CSV audit."""
    sample = [TrainRecord(1, "HATE", "abc")]
    rows = as_csv_rows(build_annotations(sample, [[1, {"teencode": ["abc"]}]]))
    item = (
        {"kind": "teencode", "start": offset, "end": 3, "observed_redacted": "abc"}
        if field == "evidence"
        else {"kind": "person_or_handle", "start": offset, "end": 3}
    )
    rows[0][field] = json.dumps([item])
    with pytest.raises(ValueError, match="offsets"):
        validate_annotations(rows, sample)


def test_single_letter_evidence_cannot_be_taken_from_price_unit() -> None:
    """Không chấp nhận k nằm trong giá 20k khi câu không có token k viết tắt."""
    with pytest.raises(ValueError, match="full token"):
        build_annotations([TrainRecord(1, "HATE", "20k")], [[1, {"teencode": ["k"]}]])


def test_misspelled_manual_redaction_target_fails() -> None:
    """Tên che bị gõ sai phải báo lỗi để không lặng lẽ xuất nguyên định danh."""
    with pytest.raises(ValueError, match="redaction target"):
        find_redactions("Một tên giả An Bình", ["An Bính"])


def test_duplicate_csv_headers_are_rejected(tmp_path: Path) -> None:
    """DictReader có thể ghi đè cột trùng; không chấp nhận CSV như vậy."""
    path = tmp_path / "duplicate.csv"
    path.write_text("label,label\n0,1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate CSV headers"):
        read_csv(path)


def test_review_log_and_priority_queue_cover_the_actual_annotations() -> None:
    """Có dấu vết rà đủ 500 câu, hàng đợi ưu tiên không bỏ sót hoặc thêm câu khác."""
    directory = Path(__file__).resolve().parents[1] / "data/annotations"
    rows = read_csv(directory / "evasion_audit.csv")
    log = read_csv(directory / "evasion_audit_review_log.csv")
    queue = read_csv(directory / "evasion_audit_review_queue.csv")
    assert [row["id"] for row in log] == [row["id"] for row in rows]
    assert queue == [row for row in rows if row["uncertain"] == "1"]
    for review, row in zip(log, rows, strict=True):
        assert review["after_kinds"] == row["evasion_kinds"]
        assert review["after_uncertain"] == row["uncertain"]
        assert review["independent_review"] == "0"
        assert review["reason"].strip()
    by_rank = {int(row["sample_rank"]): row for row in rows}
    # Các lỗi cụ thể đã được rà ngữ cảnh, không lấy cấu hình code làm đáp án.
    assert by_rank[76]["insert_char"] == "0"  # Lối gõ ASCII kiểu VIQR.
    assert by_rank[157]["insert_char"] == "0"  # Dấu chấm ở ranh giới từ.
    assert by_rank[251]["split_join"] == "0"  # Dính với viết tắt địa danh VN.
    assert by_rank[381]["strip_diacritic"] == "0"  # Tên địa danh bị thiếu dấu.
    assert by_rank[470]["leet"] == "0"  # + thay cả từ, không thay chữ cái.
    assert by_rank[470]["other_variant"] == "1"


@pytest.mark.parametrize(
    "relative",
    [
        "data/annotations/evasion_audit.csv",
        "data/manifests/evasion_audit_sample.csv",
        "data/manifests/vihsd_audit_source.json",
        "results/A3__contextual_ai_review__observed_train.json",
        "report/tables/evasion_audit.md",
    ],
)
def test_generated_artifacts_use_lf_for_portable_checksums(relative: str) -> None:
    """Ghi JSON/Markdown trên Windows cũng phải giữ LF như CSV và checkout Git."""
    path = Path(__file__).resolve().parents[1] / relative
    assert b"\r\n" not in path.read_bytes()
