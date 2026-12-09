"""EDA definitions use synthetic comments; raw train/test are not CI fixtures."""

import csv
import hashlib
import io
import zipfile

import pytest

from vitox import eda


def row(text, label="CLEAN"):
    return {"text": text, "label": label}


def test_tokenization_normalizes_accents_and_keeps_surface_boundaries():
    assert eda.letter_tokens("ĐẸP a\u0301😀xấu 123abc_def") == ["đẹp", "á", "xấu", "abc", "def"]
    assert eda.letter_tokens("東京 https://a.vn") == ["東京", "https", "a", "vn"]
    assert eda.letter_tokens("😀123") == []


@pytest.mark.parametrize(
    "text,expected",
    [
        ("mai em qua", "latin_without_vietnamese_marked_character"),
        ("ĐI", "has_vietnamese_marked_character"),
        ("a\u0301", "has_vietnamese_marked_character"),
        ("東京 😀123", "no_eligible_latin_letter"),
        ("", "no_eligible_latin_letter"),
    ],
)
def test_unmarked_is_a_surface_measure_not_an_omitted_accent_detector(text, expected):
    assert eda.accent_category(text) == expected


def test_oov_denominators_and_train_only_vocabulary():
    result, _ = eda.summarize([row("ta ta bạn")], [row("ta moi moi")])
    assert result["train_vocabulary_types"] == 2
    train, test = result["splits"]["train"], result["splits"]["test"]
    assert train["oov_token_rate"] == 0
    assert test["oov_token_count"] == 2
    assert test["oov_type_count"] == 1
    assert test["oov_token_rate"] == pytest.approx(2 / 3)
    assert test["oov_type_rate"] == pytest.approx(1 / 2)
    assert test["comments_with_oov"] == 1


def test_empty_denominators_are_unknown_not_zero_and_rows_still_count():
    result, _ = eda.summarize([row("😀123", "HATE")], [row("", "OFFENSIVE")])
    assert result["splits"]["train"]["oov_token_rate"] is None
    assert result["splits"]["test"]["unmarked_comment_rate_eligible_rows"] is None
    assert result["splits"]["test"]["oov_type_rate"] is None
    assert result["splits"]["test"]["rows"] == 1
    assert result["splits"]["test"]["empty_text_rows"] == 1
    assert result["splits"]["train"]["label_rates"]["HATE"] == 1


def test_unaccented_comment_and_token_denominators_are_distinct():
    result, _ = eda.summarize([row("mai đẹp"), row("mai"), row("😀")], [])
    stats = result["splits"]["train"]
    assert stats["unmarked_comment_rate_all_rows"] == pytest.approx(1 / 3)
    assert stats["unmarked_comment_rate_eligible_rows"] == pytest.approx(1 / 2)
    assert stats["unmarked_latin_token_rate"] == pytest.approx(2 / 3)


def test_lengths_use_nfc_codepoints_and_nearest_rank_percentile():
    result, arrays = eda.summarize([row("a\u0301 😀")], [row("a b")])
    assert arrays["train"]["codepoints"] == [3]
    assert arrays["train"]["letter_tokens"] == [1]
    assert eda.length_summary(list(range(1, 21)))["p95"] == 19
    assert eda.length_summary([])["p95"] is None


def test_overlap_is_diagnosed_without_dropping_or_resplitting_rows():
    result, _ = eda.summarize([row("  ĐẸP  quá"), row("đẹp quá")], [row("đẹp\tquá")])
    diagnostic = result["overlap_diagnostic"]
    assert diagnostic["shared_text_groups_train_test"] == 1
    assert diagnostic["train_rows_in_shared_groups"] == 2
    assert diagnostic["test_rows_in_shared_groups"] == 1
    assert result["splits"]["train"]["within_split_duplicate_excess_rows"] == 1
    assert result["splits"]["train"]["rows"] == 2
    assert diagnostic["deduplication_applied"] is False


def test_invalid_label_is_rejected():
    with pytest.raises(ValueError, match="label"):
        eda.summarize([row("test", "UNKNOWN")], [])


def test_source_reader_checks_pinned_bytes_and_nfc_without_touching_dev(tmp_path, monkeypatch):
    directory = tmp_path / "data/raw/vihsd"
    directory.mkdir(parents=True)
    archive = directory / "vihsd.zip"
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["free_text", "label_id"])
    writer.writerow(["a\u0301", "0"])
    content = stream.getvalue().encode("utf-8")
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("vihsd/train.csv", content)
        bundle.writestr("vihsd/test.csv", content)
        bundle.writestr("vihsd/dev.csv", b"invalid;must-not-be-parsed")
    monkeypatch.setattr(eda, "ARCHIVE_SHA256", eda.digest(archive))
    monkeypatch.setattr(eda, "TRAIN_SHA256", hashlib.sha256(content).hexdigest())
    source, train, test = eda.read_original_splits(tmp_path)
    assert train[0]["text"] == test[0]["text"] == "á"
    assert source["members"]["test"]["sha256"] == hashlib.sha256(content).hexdigest()
    assert source["c1_finalized"] is False
    monkeypatch.setattr(eda, "ARCHIVE_SHA256", "0" * 64)
    with pytest.raises(ValueError, match="SHA-256"):
        eda.read_original_splits(tmp_path)
