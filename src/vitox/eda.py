"""Aggregate EDA without fitting on test or exposing individual comments.

The original ViHSD mode is explicitly preliminary until C1 finalizes splits.
OOV vocabulary is the set of all lowercase Unicode-letter runs in train only.
"""

import argparse
import csv
import hashlib
import io
import json
import math
import platform
import statistics
import subprocess
import unicodedata
import zipfile
from collections import Counter
from pathlib import Path
from string import ascii_lowercase

from vitox.contracts import LABELS
from vitox.evasion.audit import ARCHIVE_SHA256, LABEL_MAP, SOURCE_REVISION, TRAIN_SHA256

VIETNAMESE_MARKED = frozenset("àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ")
LATIN_ELIGIBLE = frozenset(ascii_lowercase) | VIETNAMESE_MARKED
SCOPE = "ViHSD original splits; preliminary before C1 deduplication"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def letter_tokens(text: str) -> list[str]:
    """Maximal alphabetic runs after NFC/lowercase; punctuation/digits are boundaries.

    These are surface units, often Vietnamese syllables, not segmented words.
    URLs/names are not specially removed. Exactly the same rule applies to splits.
    """
    tokens = []
    current = []
    for character in unicodedata.normalize("NFC", text).lower():
        if character.isalpha():
            current.append(character)
        elif current:
            tokens.append("".join(current))
            current = []
    if current:
        tokens.append("".join(current))
    return tokens


def accent_category(text: str) -> str:
    lowered = unicodedata.normalize("NFC", text).lower()
    if any(character in VIETNAMESE_MARKED for character in lowered):
        return "has_vietnamese_marked_character"
    if any(character in LATIN_ELIGIBLE for character in lowered):
        return "latin_without_vietnamese_marked_character"
    return "no_eligible_latin_letter"


def ratio(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def length_summary(values: list[int]) -> dict:
    if not values:
        return {"min": None, "mean": None, "median": None, "p95": None, "max": None}
    ordered = sorted(values)
    return {
        "min": ordered[0],
        "mean": statistics.mean(values),
        "median": statistics.median(values),
        "p95": ordered[math.ceil(0.95 * len(ordered)) - 1],
        "max": ordered[-1],
    }


def summarize(train: list[dict], test: list[dict]) -> tuple[dict, dict]:
    """Return safe aggregate statistics and private plotting arrays.

    Train OOV is zero by construction (in-sample), not an estimate of generalization.
    Empty denominators are null, never silently a zero rate.
    """
    tokenized = {
        "train": [letter_tokens(row["text"]) for row in train],
        "test": [letter_tokens(row["text"]) for row in test],
    }
    vocabulary = {token for tokens in tokenized["train"] for token in tokens}
    stats = {}
    arrays = {}
    canonical = {}
    for split, rows in (("train", train), ("test", test)):
        if any(row["label"] not in LABELS for row in rows):
            raise ValueError("Unknown label")
        texts = [unicodedata.normalize("NFC", row["text"]) for row in rows]
        counts = Counter(token for tokens in tokenized[split] for token in tokens)
        unseen = set(counts) - vocabulary
        occurrences = sum(counts.values())
        oov_occurrences = sum(counts[token] for token in unseen)
        labels = Counter(row["label"] for row in rows)
        accents = Counter(accent_category(text) for text in texts)
        eligible_tokens = [
            token
            for tokens in tokenized[split]
            for token in tokens
            if all(character in LATIN_ELIGIBLE for character in token)
        ]
        unmarked_tokens = sum(
            not any(c in VIETNAMESE_MARKED for c in token) for token in eligible_tokens
        )
        unmarked_rows = accents["latin_without_vietnamese_marked_character"]
        eligible_rows = len(rows) - accents["no_eligible_latin_letter"]
        characters = [len(text) for text in texts]
        units = [len(tokens) for tokens in tokenized[split]]
        canonical[split] = [
            hashlib.sha256(" ".join(text.lower().split()).encode()).hexdigest() for text in texts
        ]
        canonical_counts = Counter(canonical[split])
        stats[split] = {
            "rows": len(rows),
            "empty_text_rows": sum(not text.strip() for text in texts),
            "label_counts": {label: labels[label] for label in LABELS},
            "label_rates": {label: ratio(labels[label], len(rows)) for label in LABELS},
            "length_codepoints": length_summary(characters),
            "length_letter_tokens": length_summary(units),
            "accent_category_counts": {
                key: accents[key]
                for key in (
                    "has_vietnamese_marked_character",
                    "latin_without_vietnamese_marked_character",
                    "no_eligible_latin_letter",
                )
            },
            "unmarked_comment_rate_all_rows": ratio(unmarked_rows, len(rows)),
            "unmarked_comment_rate_eligible_rows": ratio(unmarked_rows, eligible_rows),
            "eligible_latin_comment_count": eligible_rows,
            "unmarked_latin_token_count": unmarked_tokens,
            "eligible_latin_token_count": len(eligible_tokens),
            "unmarked_latin_token_rate": ratio(unmarked_tokens, len(eligible_tokens)),
            "letter_token_count": occurrences,
            "letter_type_count": len(counts),
            "oov_token_count": oov_occurrences,
            "oov_type_count": len(unseen),
            "oov_token_rate": ratio(oov_occurrences, occurrences),
            "oov_type_rate": ratio(len(unseen), len(counts)),
            "comments_with_oov": sum(
                any(token not in vocabulary for token in tokens) for tokens in tokenized[split]
            ),
            "within_split_duplicate_groups": sum(count > 1 for count in canonical_counts.values()),
            "within_split_duplicate_excess_rows": len(rows) - len(canonical_counts),
        }
        arrays[split] = {"codepoints": characters, "letter_tokens": units}
    overlap = set(canonical["train"]) & set(canonical["test"])
    return {
        "train_vocabulary_types": len(vocabulary),
        "splits": stats,
        "overlap_diagnostic": {
            "normalization": "NFC + lowercase + collapsed whitespace",
            "shared_text_groups_train_test": len(overlap),
            "train_rows_in_shared_groups": sum(key in overlap for key in canonical["train"]),
            "test_rows_in_shared_groups": sum(key in overlap for key in canonical["test"]),
            "deduplication_applied": False,
        },
    }, arrays


def read_original_splits(root: Path) -> tuple[dict, list[dict], list[dict]]:
    """Read only pinned train/test members; no download or tuning in EDA."""
    archive = root / "data/raw/vihsd/vihsd.zip"
    if digest(archive) != ARCHIVE_SHA256:
        raise ValueError("Original archive SHA-256 mismatch")
    members = {}
    records = {}
    with zipfile.ZipFile(archive) as bundle:
        for split in ("train", "test"):
            member = f"vihsd/{split}.csv"
            raw = bundle.read(member)
            actual_hash = hashlib.sha256(raw).hexdigest()
            if split == "train" and actual_hash != TRAIN_SHA256:
                raise ValueError("Train SHA-256 mismatch")
            reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
            if reader.fieldnames != ["free_text", "label_id"]:
                raise ValueError("Unexpected source schema")
            rows = []
            for index, row in enumerate(reader):
                if row["label_id"] not in LABEL_MAP or row["free_text"] is None:
                    raise ValueError("Invalid original record")
                rows.append(
                    {
                        "id": f"vihsd-{split}-{index:05d}",
                        "text": unicodedata.normalize("NFC", row["free_text"]),
                        "label": LABEL_MAP[row["label_id"]],
                    }
                )
            members[split] = {"archive_member": member, "sha256": actual_hash, "rows": len(rows)}
            records[split] = rows
    source = {
        "dataset": "vihsd",
        "scope": SCOPE,
        "c1_finalized": False,
        "source_revision": SOURCE_REVISION,
        "source_url": f"https://raw.githubusercontent.com/sonlam1102/vihsd/{SOURCE_REVISION}/data/vihsd.zip",
        "archive_sha256": ARCHIVE_SHA256,
        "members": members,
        "normalization": "NFC on read; original member hashes use unmodified bytes",
        "split_policy": "Original author splits unchanged; no deduplication or repartitioning",
    }
    return source, records["train"], records["test"]


def make_plots(summary: dict, arrays: dict, directory: Path) -> list[Path]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "svg.hashsalt": "vitox-A8-original-vihsd",
            "savefig.dpi": 220,
        }
    )
    directory.mkdir(parents=True, exist_ok=True)
    saved = []
    colors = {"train": "#2364AA", "test": "#E38D2C"}
    splits = summary["splits"]

    def save(fig, stem):
        fig.text(
            0.01,
            0.015,
            "ViHSD gốc • Chưa lọc trùng C1 • EDA mô tả, không chỉnh mô hình trên test",
            fontsize=8,
            color="#555555",
        )
        fig.tight_layout(rect=(0, 0.055, 1, 0.98))
        for suffix in ("png", "svg"):
            path = directory / f"{stem}.{suffix}"
            metadata = {"Date": None} if suffix == "svg" else {"Software": "vitox EDA"}
            fig.savefig(path, metadata=metadata)
            saved.append(path)
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 5))
    positions = list(range(len(LABELS)))
    for offset, split in ((-0.19, "train"), (0.19, "test")):
        values = [100 * splits[split]["label_rates"][label] for label in LABELS]
        bars = ax.bar(
            [position + offset for position in positions],
            values,
            width=0.36,
            color=colors[split],
            label=f"{split} (n={splits[split]['rows']:,})",
        )
        ax.bar_label(
            bars,
            labels=[
                f"{value:.1f}%\nn={splits[split]['label_counts'][label]:,}"
                for label, value in zip(LABELS, values, strict=True)
            ],
            fontsize=9,
        )
    ax.set(
        xticks=positions,
        xticklabels=LABELS,
        ylabel="Tỷ lệ trong từng split (%)",
        title="Phân bố nhãn — train và test ViHSD gốc",
        ylim=(0, 104),
    )
    ax.legend(loc="upper right")
    save(fig, "A8__vihsd_original__labels")

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    for ax, metric, title in zip(
        axes,
        ("codepoints", "letter_tokens"),
        ("Độ dài theo Unicode code point", "Độ dài theo chuỗi chữ cái"),
        strict=True,
    ):
        for split in ("train", "test"):
            values = sorted(arrays[split][metric])
            ax.step(
                values,
                [(i + 1) / len(values) for i in range(len(values))],
                where="post",
                color=colors[split],
                label=split,
            )
        ax.set(
            xlabel="Độ dài (symlog; không cắt câu dài)",
            ylabel="Tỷ lệ câu có độ dài ≤ x",
            title=title,
        )
        ax.set_xscale("symlog", linthresh=1)
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.grid(alpha=0.2)
        ax.legend()
    save(fig, "A8__vihsd_original__lengths")

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.4))
    categories = [
        "has_vietnamese_marked_character",
        "latin_without_vietnamese_marked_character",
        "no_eligible_latin_letter",
    ]
    labels = [
        "Có ký tự dấu Việt",
        "Có chữ Latin, không dấu Việt",
        "Không có chữ Latin đủ điều kiện",
    ]
    bottom = [0.0, 0.0]
    for category, label, color in zip(
        categories, labels, ("#2364AA", "#E38D2C", "#B9BFC7"), strict=True
    ):
        values = [
            100 * splits[split]["accent_category_counts"][category] / splits[split]["rows"]
            for split in ("train", "test")
        ]
        axes[0].bar([0, 1], values, bottom=bottom, color=color, label=label, width=0.55)
        if category == categories[1]:
            for index, value in enumerate(values):
                axes[0].text(
                    index, bottom[index] + value / 2, f"{value:.1f}%", ha="center", va="center"
                )
        bottom = [a + b for a, b in zip(bottom, values, strict=True)]
    axes[0].set(
        xticks=[0, 1],
        xticklabels=["train", "test"],
        ylim=(0, 102),
        ylabel="Tỷ lệ trên toàn bộ câu (%)",
        title="Dấu theo mặt chữ ở cấp câu",
    )
    axes[0].legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), fontsize=8)
    values = [100 * splits[split]["unmarked_latin_token_rate"] for split in ("train", "test")]
    bars = axes[1].bar([0, 1], values, color=list(colors.values()), width=0.55)
    axes[1].bar_label(bars, labels=[f"{value:.1f}%" for value in values])
    axes[1].set(
        xticks=[0, 1],
        xticklabels=["train", "test"],
        ylim=(0, 100),
        ylabel="Tỷ lệ token Latin đủ điều kiện (%)",
        title="Token không chứa ký tự dấu Việt",
    )
    fig.suptitle("Không dấu theo mặt chữ ≠ bằng chứng cố ý bỏ dấu", fontsize=13)
    fig.subplots_adjust(bottom=0.2)
    save(fig, "A8__vihsd_original__unmarked")

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.8))
    for ax, metric, title in zip(
        axes,
        ("oov_token_rate", "oov_type_rate"),
        ("OOV theo lượt token", "OOV theo loại token"),
        strict=True,
    ):
        values = [100 * splits[split][metric] for split in ("train", "test")]
        bars = ax.bar([0, 1], values, color=list(colors.values()), width=0.55)
        ax.bar_label(bars, labels=[f"{value:.2f}%" for value in values])
        ax.set(
            xticks=[0, 1],
            xticklabels=["train¹", "test"],
            ylabel="OOV (%)",
            title=title,
            ylim=(0, max(5, max(values) * 1.35)),
        )
    fig.suptitle("Từ vựng chỉ lập từ train; token chữ cái NFC + lowercase", fontsize=12)
    fig.text(
        0.02,
        0.075,
        "¹ OOV train = 0 theo định nghĩa từ vựng; không phải kết quả tổng quát hóa.",
        fontsize=8,
    )
    save(fig, "A8__vihsd_original__oov")
    return saved


def run(root: Path) -> dict:
    source, train, test = read_original_splits(root)
    summary, arrays = summarize(train, test)
    source_path = root / "data/manifests/vihsd_eda_source.json"
    source_path.parent.mkdir(parents=True, exist_ok=True)
    source_path.write_text(
        json.dumps(source, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    plots = make_plots(summary, arrays, root / "report/figures")
    import matplotlib

    result = {
        "exp": "A8",
        "model": "descriptive_eda",
        "condition": "vihsd_original",
        "dataset": "vihsd",
        "split": "train_test",
        "seed": None,
        "scope": SCOPE,
        "c1_finalized": False,
        "is_mock": False,
        "metrics": summary,
        "data_manifest_sha256": digest(source_path),
        "params": {
            "tokenization": "NFC + lowercase; maximal Unicode isalpha runs; no minimum frequency; names/URLs not specially removed",
            "length_units": ["Unicode code points after NFC", "letter tokens"],
            "p95_method": "nearest rank ceil(0.95*n)",
            "oov_vocabulary_fit_split": "train_only",
            "unmarked_definition": "Latin eligible surface without Vietnamese marked characters, not linguistic evasion annotation",
        },
        "versions": {"python": platform.python_version(), "matplotlib": matplotlib.__version__},
        "code_sha256": {"src/vitox/eda.py": digest(root / "src/vitox/eda.py")},
        "git_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=root, text=True
        ).strip(),
        "working_tree_dirty": bool(
            subprocess.check_output(["git", "status", "--porcelain"], cwd=root, text=True)
        ),
        "limitations": [
            "C1 unavailable; no cross-dataset deduplication, no final split claim.",
            "ViHOS is not available and is not represented by these plots.",
            "Surface letter runs are not Vietnamese word segmentation; digits and punctuation delimit tokens.",
            "Unmarked Latin includes valid unaccented Vietnamese and foreign words; it does not measure omitted accents.",
            "Only descriptive test statistics are computed; no parameter or model selection.",
        ],
    }
    output = root / "results/A8__eda__vihsd_original.json"
    output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    tables = write_tables(result, root / "report/tables")
    files = [source_path, output, *plots, *tables]
    manifest = {
        "task": "A8",
        "scope": SCOPE,
        "files": {path.relative_to(root).as_posix(): digest(path) for path in files},
        "code_sha256": result["code_sha256"],
    }
    (root / "data/manifests/vihsd_eda_artifacts.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return result


def write_tables(result: dict, directory: Path) -> list[Path]:
    """Export only aggregates; no original comments, usernames, or OOV word lists."""
    directory.mkdir(parents=True, exist_ok=True)
    splits = result["metrics"]["splits"]
    labels_path = directory / "A8__vihsd_original__labels.csv"
    with labels_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["split", "label", "count", "proportion"])
        for split in ("train", "test"):
            for label in LABELS:
                writer.writerow(
                    [
                        split,
                        label,
                        splits[split]["label_counts"][label],
                        splits[split]["label_rates"][label],
                    ]
                )
    metric_path = directory / "A8__vihsd_original__metrics.csv"
    numeric = [key for key, value in splits["train"].items() if not isinstance(value, dict)]
    with metric_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["metric", "train", "test"])
        for key in numeric:
            writer.writerow([key, splits["train"][key], splits["test"][key]])
        for unit in ("codepoints", "letter_tokens"):
            for metric in ("min", "mean", "median", "p95", "max"):
                writer.writerow(
                    [
                        f"length_{unit}_{metric}",
                        splits["train"][f"length_{unit}"][metric],
                        splits["test"][f"length_{unit}"][metric],
                    ]
                )

    def percentage(value):
        return "N/A" if value is None else f"{100 * value:.2f}%"

    lines = [
        "# A8 — EDA ViHSD gốc (tạm trước C1)",
        "",
        "Đây là mô tả train/test gốc tác giả, **chưa lọc trùng C1**, chưa có ViHOS.",
        "Không dùng thống kê test này để chọn rate, luật, từ điển hoặc mô hình.",
        "",
        "## Phân bố nhãn",
        "",
        "| Nhãn | Train: số câu (tỷ lệ) | Test: số câu (tỷ lệ) |",
        "|---|---:|---:|",
    ]
    for label in LABELS:
        values = [
            f"{splits[split]['label_counts'][label]:,} ({percentage(splits[split]['label_rates'][label])})"
            for split in ("train", "test")
        ]
        lines.append(f"| {label} | {values[0]} | {values[1]} |")
    lines += ["", "## Độ dài, không dấu và OOV", "", "| Chỉ số | Train | Test |", "|---|---:|---:|"]
    rows = [
        ("Số câu", lambda stats: f"{stats['rows']:,}"),
        (
            "Code point: trung bình / trung vị / p95",
            lambda stats: " / ".join(
                f"{stats['length_codepoints'][key]:.2f}" for key in ("mean", "median", "p95")
            ),
        ),
        (
            "Token chữ cái: trung bình / trung vị / p95",
            lambda stats: " / ".join(
                f"{stats['length_letter_tokens'][key]:.2f}" for key in ("mean", "median", "p95")
            ),
        ),
        (
            "Câu có chữ Latin nhưng không có ký tự dấu Việt / toàn bộ câu",
            lambda stats: percentage(stats["unmarked_comment_rate_all_rows"]),
        ),
        (
            "Token không dấu / token Latin đủ điều kiện",
            lambda stats: percentage(stats["unmarked_latin_token_rate"]),
        ),
        (
            "OOV: lượt token / tổng lượt token",
            lambda stats: f"{stats['oov_token_count']:,}/{stats['letter_token_count']:,} ({percentage(stats['oov_token_rate'])})",
        ),
        (
            "OOV: loại token / tổng loại token",
            lambda stats: f"{stats['oov_type_count']:,}/{stats['letter_type_count']:,} ({percentage(stats['oov_type_rate'])})",
        ),
    ]
    for title, formatter in rows:
        lines.append(f"| {title} | {formatter(splits['train'])} | {formatter(splits['test'])} |")
    overlap = result["metrics"]["overlap_diagnostic"]
    lines += [
        "",
        "## Quy ước và giới hạn",
        "",
        "- Token là chuỗi chữ cái Unicode liên tiếp, NFC + lowercase, giữ dấu; không phải từ tiếng Việt đã tách từ. Số, dấu câu và emoji tạo ranh giới; không lọc riêng URL hoặc tên người.",
        f"- Từ vựng gồm toàn bộ {result['metrics']['train_vocabulary_types']:,} loại token train, không ngưỡng tần suất và không thêm token test. OOV train bằng 0 theo định nghĩa, không là phép đo tổng quát hóa.",
        "- Không dấu là mặt chữ: có chữ Latin nhưng không chứa ký tự dấu Việt (kể cả đ/Đ). Câu đúng vốn không cần dấu và từ ngoại ngữ cũng được tính; không suy ra tỷ lệ cố ý bỏ dấu. Câu không có chữ Latin đủ điều kiện được tách riêng.",
        "- Độ dài tính trên câu NFC, theo code point và token chữ cái; không loại câu rỗng/ngoại lệ. p95 theo nearest rank. Biểu đồ ECDF giữ toàn bộ độ dài, trục x symlog.",
        f"- Chẩn đoán trùng train/test sau NFC + lowercase + gộp khoảng trắng: {overlap['shared_text_groups_train_test']:,} nhóm, liên quan {overlap['train_rows_in_shared_groups']:,} hàng train và {overlap['test_rows_in_shared_groups']:,} hàng test. Đây là chẩn đoán, chưa xóa hoặc chuyển split; chưa kiểm tra ViHOS.",
        "- Raw giữ riêng; bảng và hình chỉ chứa số tổng hợp. Khi C1 chốt, phải chạy lại trên split của nhóm và giữ kết quả gốc làm đối chiếu.",
        "",
        "## Bốn biểu đồ",
        "",
    ]
    for suffix in ("labels", "lengths", "unmarked", "oov"):
        lines.append(f"![EDA {suffix}](../figures/A8__vihsd_original__{suffix}.svg)")
        lines.append("")
    markdown = directory / "A8__vihsd_original.md"
    markdown.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return [labels_path, metric_path, markdown]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    result = run(args.root.resolve())
    print(json.dumps(result["metrics"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
