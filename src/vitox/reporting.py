"""A12: summarize paired result JSONs without running models or mixing mock data."""

import argparse
import csv
import hashlib
import html
import json
import math
import re
from pathlib import Path

from vitox.contracts import EVASION_KINDS

KINDS = (*EVASION_KINDS, "mix")
TITLES = {
    "insert_char": "Chèn ký tự",
    "strip_diacritic": "Bỏ dấu",
    "teencode": "Teencode",
    "split_join": "Tách/dính",
    "repeat": "Lặp chữ",
    "leet": "Leet/che chữ",
    "mix": "Trộn",
}
METRICS = ("macro_f1", "char_f1", "span_f1", "f1_clean", "f1_offensive", "f1_hate")
EPSILON = 1e-12


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _canonical(value: object) -> str:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _nonfinite(value):
    raise ValueError(f"Nonfinite JSON number: {value}")


def _condition(name: str) -> tuple[str | None, str]:
    if name == "clean":
        return None, "clean"
    if not isinstance(name, str) or not name.startswith("evaded_"):
        raise ValueError(f"Unsupported comparison condition: {name!r}")
    kind = name.removeprefix("evaded_")
    stage = "evaded"
    if kind.endswith("_decoded"):
        kind, stage = kind.removesuffix("_decoded"), "defended"
    if kind not in KINDS:
        raise ValueError(f"Unsupported evasion kind: {kind!r}")
    return kind, stage


def _cohort(record: dict, mock: bool) -> dict:
    for key in ("exp", "model", "dataset", "split", "git_commit"):
        if not isinstance(record.get(key), str) or not record[key].strip():
            raise ValueError(f"Missing/non-string field: {key}")
    if record["split"] not in {"train", "dev", "test"}:
        raise ValueError("Experiment split must be train/dev/test")
    if type(record.get("seed")) is not int or not isinstance(record.get("params"), dict):
        raise ValueError("Experiment needs an integer seed and a params object")
    provenance = record.get("data_manifest_sha256")
    evaluation = record.get("evaluation_manifest_sha256", provenance)
    if not mock:
        if "stub" in record["model"].lower() or record["git_commit"] == "mock":
            raise ValueError("Stub/mock provenance cannot be reported as a real experiment")
        if not re.fullmatch(r"[0-9a-fA-F]{7,64}", record["git_commit"]):
            raise ValueError("Real experiments require a git commit hash")
        if not all(
            isinstance(value, str) and re.fullmatch(r"[0-9a-fA-F]{64}", value)
            for value in (provenance, evaluation)
        ):
            raise ValueError("Real experiments require data/evaluation manifest SHA-256")
    return {
        **{
            key: record[key]
            for key in ("exp", "model", "dataset", "split", "seed", "git_commit", "params")
        },
        "evaluation_manifest_sha256": evaluation,
        "model_sha256": record.get("model_sha256"),
        "code_sha256": record.get("code_sha256"),
        "working_tree_dirty": record.get("working_tree_dirty"),
        "is_mock": mock,
    }


def collect(
    results: Path, metric: str = "macro_f1", demo: bool = False
) -> tuple[list[dict], list[dict]]:
    """Strictly parse all files; select one mode/metric and group comparable runs.

    No means over seeds/checkpoints, no picking the newest duplicate. A null score
    remains unavailable. Malformed data in the selected cohort fails explicitly.
    """
    if metric not in METRICS:
        raise ValueError("Unsupported F1 metric")
    if not results.is_dir():
        raise FileNotFoundError(results)
    groups = {}
    inventory = []
    for path in sorted(results.glob("*.json")):
        try:
            source_bytes = path.read_bytes()
            raw = json.loads(
                source_bytes.decode("utf-8-sig"),
                object_pairs_hook=_unique_object,
                parse_constant=_nonfinite,
            )
            if not isinstance(raw, dict):
                raise ValueError("Result JSON must be an object")
            item = {"file": path.name, "sha256": hashlib.sha256(source_bytes).hexdigest()}
            inventory.append(item)
            if not isinstance(raw.get("exp"), str) or not re.fullmatch(r"X[1-9]\d*", raw["exp"]):
                item["status"] = "skipped_non_experiment"
                continue
            mock = raw.get("is_mock", False)
            if type(mock) is not bool:
                raise ValueError("is_mock must be boolean")
            if mock != demo:
                item["status"] = "skipped_other_mode"
                continue
            if not isinstance(raw.get("metrics"), dict) or metric not in raw["metrics"]:
                item["status"] = "skipped_other_metric"
                continue
            score = raw["metrics"][metric]
            if score is not None and (
                type(score) not in {int, float} or not math.isfinite(score) or not 0 <= score <= 1
            ):
                raise ValueError(f"{metric} must be null or a finite fraction in [0,1]")
            cohort = _cohort(raw, mock)
            kind, stage = _condition(raw.get("condition"))
            key = _canonical(cohort)
            group = groups.setdefault(
                key,
                {
                    "cohort": cohort,
                    "id": hashlib.sha256(key.encode()).hexdigest()[:12],
                    "records": {},
                },
            )
            slot = "clean" if stage == "clean" else f"{kind}:{stage}"
            if slot in group["records"]:
                raise ValueError(
                    f"Duplicate comparable condition: {group['records'][slot]['file']} and {path.name}"
                )
            group["records"][slot] = {
                "score": float(score) if score is not None else None,
                "file": path.name,
                "sha256": item["sha256"],
                "data_manifest_sha256": raw.get("data_manifest_sha256"),
            }
            item["status"] = "accepted"
            item["cohort_id"] = group["id"]
        except (ValueError, TypeError, KeyError) as error:
            raise ValueError(f"{path.name}: {error}") from error
    return [groups[key] for key in sorted(groups)], inventory


def compare(groups: list[dict]) -> list[dict]:
    rows = []
    for group in groups:
        records = group["records"]
        for kind in KINDS:
            slots = {"clean": "clean", "evaded": f"{kind}:evaded", "defended": f"{kind}:defended"}
            scores = {name: records.get(slot, {}).get("score") for name, slot in slots.items()}
            clean, evaded, defended = (scores[name] for name in ("clean", "evaded", "defended"))
            drop = clean - evaded if clean is not None and evaded is not None else None
            gain = defended - evaded if defended is not None and evaded is not None else None
            recovery = (
                gain / drop
                if gain is not None and drop is not None and abs(drop) > EPSILON
                else None
            )
            issues = [
                f"{name}:missing_record" if slot not in records else f"{name}:null_score"
                for name, slot in slots.items()
                if scores[name] is None
            ]
            if drop is not None and abs(drop) <= EPSILON:
                issues.append("near_zero_drop")
            elif drop is not None and drop < 0:
                issues.append("negative_drop")
            rows.append(
                {
                    "cohort_id": group["id"],
                    **{
                        key: group["cohort"][key]
                        for key in ("exp", "model", "dataset", "split", "seed")
                    },
                    "kind": kind,
                    **scores,
                    "drop": drop,
                    "gain": gain,
                    "recovery": recovery,
                    "status": ";".join(issues) or "complete",
                    **{
                        f"{name}_file": records.get(slot, {}).get("file")
                        for name, slot in slots.items()
                    },
                }
            )
    return rows


def _md(value: object) -> str:
    return html.escape(str(value)).replace("|", "&#124;").replace("\n", " ").replace("\r", " ")


def _percent(value: float | None, digits: int = 2) -> str:
    return "N/A" if value is None else f"{100 * value:.{digits}f}"


def make_figures(
    rows: list[dict], groups: list[dict], directory: Path, stem: str, demo: bool, metric: str
) -> list[Path]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "text.parse_math": False,
            "svg.hashsalt": "vitox-A12",
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )
    directory.mkdir(parents=True, exist_ok=True)
    paths = []
    for measure, heading, xlabel in (
        ("drop", "Mức tụt theo kiểu né", f"{metric}: sạch − bị né (điểm phần trăm)"),
        ("recovery", "Mức hồi phục sau giải mã", "(phòng thủ − bị né) / (sạch − bị né) (%)"),
    ):
        columns = 2 if len(groups) > 1 else 1
        height = 4.8 * max(1, math.ceil(len(groups) / columns))
        fig, axes = plt.subplots(
            max(1, math.ceil(len(groups) / columns)),
            columns,
            figsize=(14 if columns == 2 else 10, height),
            squeeze=False,
        )
        for ax in axes.flat:
            ax.set_visible(False)
        if not groups:
            ax = axes.flat[0]
            ax.set_visible(True)
            ax.set_axis_off()
            ax.text(
                0.5,
                0.5,
                "Chưa có kết quả phù hợp\nKhông có điểm số để vẽ",
                ha="center",
                va="center",
                transform=ax.transAxes,
            )
        for ax, group in zip(axes.flat, groups, strict=False):
            ax.set_visible(True)
            subset = [row for row in rows if row["cohort_id"] == group["id"]]
            available = [
                (index, 100 * row[measure])
                for index, row in enumerate(subset)
                if row[measure] is not None
            ]
            values = [value for _, value in available]
            low, high = min([0.0, *values]), max([0.0, *values])
            span = max(high - low, 1.0)
            for index, value in available:
                ax.barh(index, value, color="#2364AA" if value >= 0 else "#B83B3B", height=0.6)
                suffix = " †" if measure == "recovery" and subset[index]["drop"] < -EPSILON else ""
                ax.annotate(
                    f"{value:.2f}{suffix}",
                    (value, index),
                    xytext=(4 if value >= 0 else -4, 0),
                    textcoords="offset points",
                    ha="left" if value >= 0 else "right",
                    va="center",
                )
            for index, row in enumerate(subset):
                if row[measure] is None:
                    ax.text(
                        0.02,
                        index,
                        "N/A",
                        transform=ax.get_yaxis_transform(),
                        va="center",
                        color="#666666",
                    )
            ax.set(
                yticks=range(len(subset)),
                yticklabels=[TITLES[row["kind"]] for row in subset],
                xlabel=xlabel,
                xlim=(low - 0.17 * span, high + 0.24 * span),
            )
            ax.set_ylim(len(subset) - 0.5, -0.5)
            ax.axvline(0, color="#888888", linewidth=0.8)
            if measure == "recovery":
                ax.axvline(100, color="#888888", linewidth=0.7, linestyle="--")
                if high < 100:
                    ax.set_xlim(low - 0.17 * span, max(high + 0.24 * span, 110))
            cohort = group["cohort"]
            ax.set_title(
                f"{cohort['model']} · {cohort['dataset']}/{cohort['split']} · seed {cohort['seed']}\n{group['id']}",
                fontsize=10,
            )
            ax.grid(axis="x", alpha=0.15)
        prefix = (
            "MINH HỌA A2 — KHÔNG PHẢI KẾT QUẢ MÔ HÌNH" if demo else "Kết quả thực nghiệm từ JSON"
        )
        fig.suptitle(f"{prefix}\n{heading}", fontsize=12)
        fig.text(
            0.01,
            0.015,
            "N/A: thiếu dữ liệu hoặc |mức tụt| ≤ 1e−12. Giữ nguyên số âm và vượt 100%.\n"
            "† Mức tụt âm: không diễn giải tỷ lệ là phục hồi một mức suy giảm dương.",
            fontsize=8,
        )
        fig.tight_layout(rect=(0, 0.09, 1, 1))
        for extension in ("png", "svg"):
            path = directory / f"{stem}__{measure}.{extension}"
            fig.savefig(
                path,
                dpi=220,
                metadata={"Date": None} if extension == "svg" else {"Software": "vitox A12"},
            )
            paths.append(path)
        plt.close(fig)
    return paths


def generate(root: Path, demo: bool = False, metric: str = "macro_f1") -> dict:
    """Read results, derive comparisons, and replace only this mode/metric's outputs."""
    groups, inventory = collect(root / "results", metric, demo)
    rows = compare(groups)
    mode = "demo" if demo else "real"
    stem = f"A12__{mode}__{metric}"
    tables = root / "report/tables"
    tables.mkdir(parents=True, exist_ok=True)
    plots = make_figures(rows, groups, root / "report/figures", stem, demo, metric)
    summary = {
        "task": "A12",
        "schema_version": 1,
        "mode": mode,
        "metric": metric,
        "is_mock": demo,
        "epsilon": EPSILON,
        "cohorts": groups,
        "comparisons": rows,
        "input_inventory": inventory,
        "formulas": {
            "drop": "clean - evaded",
            "gain": "defended - evaded",
            "recovery": "gain / drop; null when |drop| <= epsilon or required score missing",
        },
        "score_units": "F1 fractions [0,1]; rendered F1/changes multiplied by 100",
        "seed_policy": "No averaging across seeds, params, checkpoints, split or evaluation manifests",
        "figures": [path.relative_to(root).as_posix() for path in plots],
    }
    json_path = tables / f"{stem}.json"
    json_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    csv_path = tables / f"{stem}.csv"
    fields = [
        "cohort_id",
        "exp",
        "model",
        "dataset",
        "split",
        "seed",
        "kind",
        "clean",
        "evaded",
        "defended",
        "drop",
        "gain",
        "recovery",
        "status",
        "clean_file",
        "evaded_file",
        "defended_file",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    title = (
        "A12 — MINH HỌA A2, KHÔNG DÙNG LÀM KẾT QUẢ THỰC NGHIỆM"
        if demo
        else "A12 — Kết quả thực nghiệm"
    )
    lines = [
        f"# {title}",
        "",
        f"Metric: `{metric}`. Các F1 hiển thị theo %, chênh lệch theo điểm phần trăm; tỷ lệ hồi phục theo %.",
        "Không trộn JSON giả với JSON thật; không tự lấy lần chạy mới nhất hoặc trung bình các seed/cấu hình.",
        "",
    ]
    if not groups:
        lines += ["**Chưa có bản ghi phù hợp. Không có kết quả thực nghiệm để kết luận.**", ""]
    for group in groups:
        c = group["cohort"]
        lines += [
            f"## {_md(c['exp'])} / {_md(c['model'])} — {_md(c['dataset'])}, {_md(c['split'])}, seed {c['seed']}",
            "",
            f"Nhóm `{group['id']}`; commit `{_md(c['git_commit'])}`; cùng params và evaluation manifest.",
            f"Params: `{_md(_canonical(c['params']))}`.",
            "",
            "| Kiểu né | Sạch (%) | Bị né (%) | Phòng thủ (%) | Tụt (điểm %) | Tăng sau giải mã (điểm %) | Hồi phục (%) | Trạng thái |",
            "|---|---:|---:|---:|---:|---:|---:|---|",
        ]
        for row in (row for row in rows if row["cohort_id"] == group["id"]):
            values = [
                _percent(row[key])
                for key in ("clean", "evaded", "defended", "drop", "gain", "recovery")
            ]
            lines.append(
                f"| {TITLES[row['kind']]} | " + " | ".join(values) + f" | {_md(row['status'])} |"
            )
        lines.append("")
    lines += [
        "## Cách đọc và nguồn",
        "",
        "- Mức tụt = F1 sạch − F1 bị né; tăng sau giải mã = F1 phòng thủ − F1 bị né.",
        "- Hồi phục = tăng / mức tụt. Mẫu số gần 0 trả null/N/A; không chia cho 0. Không cắt số âm hoặc tỷ lệ vượt 100%.",
        "- Nếu mức tụt âm, F1 bị né cao hơn sạch; tỷ lệ theo công thức không được diễn giải như đã phục hồi một mức suy giảm dương.",
        "- N/A không phải 0: thiếu điều kiện/null score đều được giữ cùng trạng thái và tên file nguồn trong CSV/JSON.",
        "- Tầng/trọng số né chưa có JSON không được bịa kết quả. Khác model/dataset/split/seed/params/commit/fingerprint/manifest tạo nhóm riêng.",
        "",
        "| File JSON đã đọc | Trạng thái | SHA-256 |",
        "|---|---|---|",
    ]
    lines += [
        f"| {_md(item['file'])} | {item['status']} | `{item['sha256']}` |" for item in inventory
    ]
    for measure in ("drop", "recovery"):
        lines += ["", f"![{measure}](../figures/{stem}__{measure}.svg)"]
    markdown = tables / f"{stem}.md"
    markdown.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    outputs = [markdown, csv_path, json_path, *plots]
    manifest = {
        "task": "A12",
        "mode": mode,
        "metric": metric,
        "is_mock": demo,
        "input_inventory": inventory,
        "code_sha256": {"src/vitox/reporting.py": sha256(Path(__file__).resolve())},
        "files": {path.relative_to(root).as_posix(): sha256(path) for path in outputs},
    }
    manifest_path = tables / f"{stem}.manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    (tables / f"{stem}.manifest.sha256").write_text(
        f"{sha256(manifest_path)}  {manifest_path.name}\n", encoding="ascii", newline="\n"
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument(
        "--demo", action="store_true", help="Only mock JSON, marked as illustrations"
    )
    parser.add_argument("--metric", choices=METRICS, default="macro_f1")
    args = parser.parse_args()
    result = generate(args.root.resolve(), args.demo, args.metric)
    print(
        _canonical(
            {
                "mode": result["mode"],
                "metric": result["metric"],
                "cohorts": len(result["cohorts"]),
                "accepted_files": sum(
                    item["status"] == "accepted" for item in result["input_inventory"]
                ),
                "complete_comparisons": sum(
                    row["status"] == "complete" for row in result["comparisons"]
                ),
            }
        )
    )


if __name__ == "__main__":
    main()
