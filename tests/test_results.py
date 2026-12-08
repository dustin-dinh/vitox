"""Đảm bảo dữ liệu minh họa đọc được và không bị nhầm là kết quả thực nghiệm."""

import json
from datetime import datetime
from pathlib import Path

import pytest

CONDITIONS = ["clean", "evaded_strip_diacritic", "evaded_strip_diacritic_decoded"]


@pytest.mark.parametrize("condition", CONDITIONS)
def test_mock_result_schema(condition: str) -> None:
    """JSON minh họa có provenance rõ ràng và đủ trường cho bảng kết quả."""
    path = (
        Path(__file__).resolve().parents[1] / "results" / f"X1__stub_classifier__{condition}.json"
    )
    result = json.loads(path.read_text(encoding="utf-8"))
    assert result["is_mock"] is True
    assert result["exp"] == "X1"
    assert result["model"] == "stub_classifier"
    assert result["condition"] == condition
    assert result["dataset"] == "vihsd"
    assert result["split"] == "dev"
    assert result["seed"] == 42
    assert isinstance(result["params"], dict)
    assert result["git_commit"] == "mock"
    assert result["data_manifest_sha256"] is None
    assert datetime.fromisoformat(result["created_at"]).tzinfo is not None
    assert result["notes"]
    metrics = result["metrics"]
    assert set(metrics) == {"macro_f1", "f1_clean", "f1_offensive", "f1_hate"}
    assert all(isinstance(value, float) and 0.0 <= value <= 1.0 for value in metrics.values())
    assert metrics["macro_f1"] == pytest.approx(
        sum(metrics[key] for key in ("f1_clean", "f1_offensive", "f1_hate")) / 3
    )
