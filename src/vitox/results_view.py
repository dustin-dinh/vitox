"""A13: read verified A12 artifacts without generating reports or running models."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from vitox import reporting

REPO_ROOT = Path(__file__).resolve().parents[2]


class ReportUnavailable(ValueError):
    """Missing, stale or inconsistent report; the caller should offer regeneration."""


@dataclass(frozen=True)
class Report:
    summary: dict
    assets: dict[str, bytes]
    stem: str


def report_command(mode: str, metric: str) -> str:
    if mode not in {"real", "demo"} or metric not in reporting.METRICS:
        raise ValueError("Unsupported report selection")
    return f"python -m vitox.reporting{' --demo' if mode == 'demo' else ''} --metric {metric}"


def _read(root: Path, relative: str) -> bytes:
    path = (root / relative).resolve()
    if not path.is_relative_to(root):
        raise ReportUnavailable("Đường dẫn báo cáo nằm ngoài repo.")
    return path.read_bytes()


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("Duplicate JSON key")
        value[key] = item
    return value


def _nonfinite(value):
    raise ValueError(f"Nonfinite JSON number: {value}")


def _json(data: bytes) -> dict:
    value = json.loads(data, object_pairs_hook=_object, parse_constant=_nonfinite)
    if not isinstance(value, dict):
        raise ValueError("Expected JSON object")
    return value


def load_report(mode: str, metric: str, *, root: Path | None = None) -> Report:
    """Verify fixed output paths, hashes and current inputs; never write to disk.

    Reuse A12's collector/comparator to check schema, provenance and grouping.
    They only read JSON; plotting and report generation are never invoked here.
    No caching means the next rerun notices changed/new/deleted result files.
    """
    report_command(mode, metric)
    root = (REPO_ROOT if root is None else root).resolve()
    stem = f"A12__{mode}__{metric}"
    base = f"report/tables/{stem}"
    figures = [
        f"report/figures/{stem}__{measure}.{extension}"
        for measure in ("drop", "recovery")
        for extension in ("png", "svg")
    ]
    expected = {f"{base}.{extension}" for extension in ("md", "csv", "json")} | set(figures)
    try:
        manifest_bytes = _read(root, f"{base}.manifest.json")
        sidecar = _read(root, f"{base}.manifest.sha256").decode("ascii").strip()
        if sidecar != f"{_digest(manifest_bytes)}  {stem}.manifest.json":
            raise ReportUnavailable("SHA-256 của manifest không khớp.")
        manifest = _json(manifest_bytes)
        identity = {"task": "A12", "mode": mode, "metric": metric, "is_mock": mode == "demo"}
        if any(manifest.get(key) != value for key, value in identity.items()):
            raise ReportUnavailable("Manifest không đúng chế độ hoặc metric đã chọn.")
        if set(manifest["files"]) != expected:
            raise ReportUnavailable("Danh sách đầu ra trong manifest không đúng A12.")
        assets = {path: _read(root, path) for path in sorted(expected)}
        if any(_digest(data) != manifest["files"][path] for path, data in assets.items()):
            raise ReportUnavailable("SHA-256 của bảng hoặc biểu đồ không khớp.")
        code_path = "src/vitox/reporting.py"
        if manifest["code_sha256"] != {code_path: _digest(_read(root, code_path))}:
            raise ReportUnavailable("Mã gom kết quả đã thay đổi sau khi xuất báo cáo.")
        summary = _json(assets[f"{base}.json"])
        if (
            any(summary.get(key) != value for key, value in identity.items())
            or summary.get("schema_version") != 1
            or summary.get("figures") != figures
        ):
            raise ReportUnavailable("JSON tổng hợp không đúng định dạng A12.")
        results = root / "results"
        if not results.resolve().is_relative_to(root) or any(
            not path.resolve().is_relative_to(root) for path in results.glob("*.json")
        ):
            raise ReportUnavailable("Đường dẫn kết quả nằm ngoài repo.")
        groups, inventory = reporting.collect(results, metric=metric, demo=mode == "demo")
        if (
            inventory != manifest["input_inventory"]
            or inventory != summary["input_inventory"]
            or groups != summary["cohorts"]
            or reporting.compare(groups) != summary["comparisons"]
        ):
            raise ReportUnavailable("JSON nguồn đã thay đổi hoặc báo cáo không còn khớp nguồn.")
        return Report(summary, assets, stem)
    except ReportUnavailable:
        raise
    except FileNotFoundError as exc:
        raise ReportUnavailable("Chưa có đủ tệp báo cáo A12 cho lựa chọn này.") from exc
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise ReportUnavailable("Không đọc được báo cáo A12 hoặc JSON nguồn không hợp lệ.") from exc


def table_rows(summary: dict, cohort_id: str | None = None) -> list[dict]:
    """Keep exact A12 values/NA; percentages are only a display conversion."""
    return [
        {
            "Nhóm": row["cohort_id"],
            "Kiểu né": reporting.TITLES[row["kind"]],
            **{
                title: "N/A" if row[key] is None else f"{100 * row[key]:.2f}"
                for key, title in (
                    ("clean", "Sạch (%)"),
                    ("evaded", "Bị né (%)"),
                    ("defended", "Phòng thủ (%)"),
                    ("drop", "Tụt (điểm %)"),
                    ("gain", "Tăng (điểm %)"),
                    ("recovery", "Hồi phục (%)"),
                )
            },
            "Trạng thái": row["status"],
        }
        for row in summary["comparisons"]
        if cohort_id is None or row["cohort_id"] == cohort_id
    ]
