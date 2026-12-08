"""Lấy mẫu train ViHSD và thống kê nhãn khảo sát đã được rà soát.

Chạy ``python -m vitox.evasion.audit --help``. Chỉ dùng thư viện chuẩn;
module này không tự gán nhãn hoặc suy đoán ý định né kiểm duyệt.
"""

import argparse
import csv
import hashlib
import io
import json
import random
import re
import subprocess
import unicodedata
import urllib.request
import zipfile
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from vitox.contracts import EVASION_KINDS

SOURCE_REVISION = "826ef5efdda8f397e8b76b1ac26e05edda20ded6"
SOURCE_BASE = f"https://raw.githubusercontent.com/sonlam1102/vihsd/{SOURCE_REVISION}"
ARCHIVE_SHA256 = "1d823c4c86a8aede83555c64da4e1be24146967aac6b30cdaf8603d4910f328d"
TRAIN_SHA256 = "516a4ac12bcfd64720a6de352b3c30d019377f90a5907eff80e91d0ae2526360"
HF_REVISION = "88e81b36ca376867640dad9df295e0f7d499ab80"
TRAIN_GIT_BLOB = "e5a75a047e8c27a28f5d5893947d998dec57fb7c"
LABEL_MAP = {"0": "CLEAN", "1": "OFFENSIVE", "2": "HATE"}
AUDIT_KINDS = (*EVASION_KINDS, "other_variant")
CODEBOOK_VERSION = "1.1"
KIND_TITLES = {
    "insert_char": "Chèn ký tự",
    "strip_diacritic": "Thiếu/bỏ dấu",
    "teencode": "Teencode/viết tắt chat",
    "split_join": "Tách/dính chữ",
    "repeat": "Kéo dài ký tự",
    "leet": "Thay số/ký hiệu",
    "other_variant": "Khác: biến âm/nói lái/uyển ngữ/emoji",
    "any_variant": "Có ít nhất một biểu hiện",
    "no_variant": "Chưa thấy biểu hiện theo bảng mã",
    "needs_human_review": "Cần người rà lại (có thể giao các nhóm trên)",
}
MANIFEST_FIELDS = [
    "sample_rank",
    "id",
    "dataset",
    "split",
    "source_row",
    "label",
    "seed",
    "text_sha256",
]
AUDIT_FIELDS = [
    *MANIFEST_FIELDS,
    "text_redacted",
    *AUDIT_KINDS,
    "evasion_kinds",
    "has_observed_variant",
    "uncertain",
    "evidence",
    "redactions",
    "notes",
    "annotator",
    "annotation_method",
    "review_status",
    "human_reviewed",
    "review_round",
    "codebook_version",
]


@dataclass(frozen=True)
class TrainRecord:
    """Một dòng train gốc, văn bản chỉ được chuẩn hóa NFC lúc đọc."""

    source_row: int
    label: str
    text: str

    @property
    def id(self) -> str:
        """ID tạm dựa trên chỉ số dòng dữ liệu (0-based, không tính header)."""
        return f"vihsd-train-{self.source_row:05d}"

    @property
    def text_sha256(self) -> str:
        """Hash UTF-8 của văn bản NFC, chưa che định danh."""
        return hashlib.sha256(self.text.encode("utf-8")).hexdigest()


def file_sha256(path: Path) -> str:
    """Tính SHA-256 cho dữ liệu hoặc artifact cần truy vết."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    """Ghi CSV UTF-8, newline LF, giữ JSON evidence trong một ô."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path: Path) -> list[dict[str, str]]:
    """Đọc một artifact CSV mà không đổi nội dung ô."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError("Missing or duplicate CSV headers")
        return list(reader)


def download_train(root: Path) -> Path:
    """Tải ZIP chính tác giả phát hành, kiểm hash và chỉ đọc thành viên train.csv."""
    directory = root / "data/raw/vihsd"
    path = directory / "train.csv"
    if path.exists():
        if file_sha256(path) != TRAIN_SHA256:
            raise ValueError("Existing train.csv differs from the pinned source")
        return path
    request = urllib.request.Request(
        f"{SOURCE_BASE}/data/vihsd.zip", headers={"User-Agent": "vitox-research-audit/0.1"}
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        archive = response.read()
    if hashlib.sha256(archive).hexdigest() != ARCHIVE_SHA256:
        raise ValueError("Source archive checksum mismatch")
    with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
        content = zipped.read("vihsd/train.csv")
    if hashlib.sha256(content).hexdigest() != TRAIN_SHA256:
        raise ValueError("train.csv checksum mismatch")
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "vihsd.zip").write_bytes(archive)
    path.write_bytes(content)
    return path


def read_train(path: Path) -> list[TrainRecord]:
    """Đọc mã nhãn gốc, giữ số dòng và chuẩn hóa Unicode đúng một lần."""
    rows = read_csv(path)
    records = []
    for index, row in enumerate(rows):
        if (
            set(row) != {"free_text", "label_id"}
            or row["label_id"] not in LABEL_MAP
            or not isinstance(row["free_text"], str)
        ):
            raise ValueError(f"Unexpected ViHSD schema/label at source row {index}")
        records.append(
            TrainRecord(
                index, LABEL_MAP[row["label_id"]], unicodedata.normalize("NFC", row["free_text"])
            )
        )
    return records


def select_sample(records: list[TrainRecord], size: int = 500, seed: int = 42) -> list[TrainRecord]:
    """Lấy mẫu đều, không hoàn lại trên các dòng OFFENSIVE/HATE, giữ câu trùng gốc."""
    eligible = [record for record in records if record.label in {"OFFENSIVE", "HATE"}]
    if not 0 < size <= len(eligible):
        raise ValueError("Sample size must be positive and no larger than the eligible pool")
    return random.Random(seed).sample(eligible, size)


def sample_manifest(sample: list[TrainRecord], seed: int = 42) -> list[dict]:
    """Lập manifest nhận diện mẫu mà không ghi lại văn bản gốc."""
    return [
        {
            "sample_rank": rank,
            "id": record.id,
            "dataset": "vihsd",
            "split": "train",
            "source_row": record.source_row,
            "label": record.label,
            "seed": seed,
            "text_sha256": record.text_sha256,
        }
        for rank, record in enumerate(sample, 1)
    ]


def prepare(
    root: Path, size: int = 500, seed: int = 42, download: bool = False
) -> list[TrainRecord]:
    """Sinh mẫu để rà soát và manifest; không ghi đè nhãn đã làm trong annotations/."""
    path = download_train(root) if download else root / "data/raw/vihsd/train.csv"
    if file_sha256(path) != TRAIN_SHA256:
        raise ValueError("train.csv checksum mismatch")
    records = read_train(path)
    sample = select_sample(records, size, seed)
    manifest = sample_manifest(sample, seed)
    write_csv(root / "data/manifests/evasion_audit_sample.csv", MANIFEST_FIELDS, manifest)
    source = {
        "dataset": "vihsd",
        "split": "train",
        "repository": "sonlam1102/vihsd",
        "source_revision": SOURCE_REVISION,
        "source_url": f"{SOURCE_BASE}/data/vihsd.zip",
        "archive_sha256": ARCHIVE_SHA256,
        "archive_entry_read": "vihsd/train.csv",
        "train_sha256": TRAIN_SHA256,
        "train_git_blob_sha1": TRAIN_GIT_BLOB,
        "matching_hf_repository": "uitnlp/vihsd",
        "matching_hf_revision": HF_REVISION,
        "access_note": "Official HF download gated; public archive hosted by the authors used.",
        "license_metadata_hf": "mit",
        "authors_usage_note": "Research purposes only",
        "authors_readme_url": f"{SOURCE_BASE}/README.md",
        "label_map": LABEL_MAP,
        "label_map_reference": "https://arxiv.org/html/2103.11528#S3.SS5",
        "train_rows": len(records),
        "train_label_counts": dict(sorted(Counter(record.label for record in records).items())),
        "eligible_rows": sum(record.label != "CLEAN" for record in records),
        "sampling": "Python random.Random(seed).sample over original ordered eligible rows",
        "seed": seed,
        "sample_size": size,
        "normalization": "NFC at read time only",
        "source_row_index": "0-based data record, excludes CSV header",
        "deduplication": "Not applied: uniform sampling unit is the original row",
        "split_scope": "A3 train-only bootstrap; not the final C1 cross-dataset split manifest",
    }
    source_path = root / "data/manifests/vihsd_audit_source.json"
    source_path.write_text(
        json.dumps(source, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    sample_path = root / "data/derived/evasion_audit/sample.jsonl"
    sample_path.parent.mkdir(parents=True, exist_ok=True)
    sample_path.write_text(
        "".join(
            json.dumps({**item, "text": record.text}, ensure_ascii=False) + "\n"
            for item, record in zip(manifest, sample, strict=True)
        ),
        encoding="utf-8",
        newline="\n",
    )
    return sample


def find_redactions(text: str, names: list[str]) -> list[dict]:
    """Che định danh chỉ rõ lúc rà soát, URL/email/mention và số điện thoại rõ dạng."""
    matches = []
    patterns = [
        (r"https?://\S+|www\.\S+", "url"),
        (r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "email"),
        (r"(?<!\w)@[^\s@]+", "mention"),
        (r"(?<!\w)(?:\+84|0)\d(?:[ .-]?\d){8,9}(?!\w)", "phone"),
    ]
    patterns.extend(
        (r"(?<![^\W_])" + re.escape(name) + r"(?![^\W_])", "person_or_handle") for name in names
    )
    for pattern, kind in patterns:
        found = list(re.finditer(pattern, text, flags=re.IGNORECASE))
        if kind == "person_or_handle" and not found:
            raise ValueError("A manual redaction target does not occur in the source text")
        for match in found:
            matches.append({"start": match.start(), "end": match.end(), "kind": kind})
    merged = []
    for item in sorted(matches, key=lambda item: (item["start"], -item["end"])):
        if merged and item["start"] < merged[-1]["end"]:
            merged[-1]["end"] = max(merged[-1]["end"], item["end"])
        else:
            merged.append(item.copy())
    return merged


def redact_region(text: str, redactions: list[dict], start: int = 0, end: int | None = None) -> str:
    """Che các đoạn giao với khoảng được chọn; offset vẫn tham chiếu câu NFC gốc."""
    end = len(text) if end is None else end
    result = text[start:end]
    for item in reversed(redactions):
        left, right = max(start, item["start"]), min(end, item["end"])
        if left < right:
            result = result[: left - start] + "<REDACTED>" + result[right - start :]
    return result


def build_annotations(
    sample: list[TrainRecord], reviews: list[list], seed: int = 42, review_round: int = 1
) -> list[dict]:
    """Gắn kết quả rà soát tường minh vào mẫu; không tự suy ra nhãn bằng regex."""
    if len(reviews) != len(sample) or sorted(review[0] for review in reviews) != list(
        range(1, len(sample) + 1)
    ):
        raise ValueError("Reviews must cover every sample rank exactly once")
    by_rank = {review[0]: review for review in reviews}
    rows = []
    for rank, (record, manifest) in enumerate(
        zip(sample, sample_manifest(sample, seed), strict=True), 1
    ):
        _, observed, *extras = by_rank[rank]
        names = extras[0] if extras and extras[0] else []
        notes = extras[1] if len(extras) > 1 and extras[1] else ""
        uncertain = bool(extras[2]) if len(extras) > 2 else False
        if not set(observed) <= set(AUDIT_KINDS) or any(not tokens for tokens in observed.values()):
            raise ValueError(f"Invalid review kinds at rank {rank}")
        redactions = find_redactions(record.text, names)
        evidence = []
        for kind in AUDIT_KINDS:
            for token in observed.get(kind, []):
                match = re.search(r"(?<!\w)" + re.escape(token) + r"(?!\w)", record.text)
                if len(token) == 1 and token.isalpha() and not match:
                    raise ValueError(
                        f"Single-letter evidence must match a full token at rank {rank}"
                    )
                start = match.start() if match else record.text.find(token)
                if start < 0:
                    raise ValueError(f"Evidence not found at rank {rank}: {kind}")
                end = start + len(token)
                evidence.append(
                    {
                        "kind": kind,
                        "start": start,
                        "end": end,
                        "observed_redacted": redact_region(record.text, redactions, start, end),
                    }
                )
        kinds = [kind for kind in AUDIT_KINDS if kind in observed]
        if uncertain and not notes:
            raise ValueError(f"Uncertain review requires notes at rank {rank}")
        if not notes:
            notes = (
                "Ghi nhận cách viết bề mặt; không suy đoán ý định né kiểm duyệt."
                if kinds
                else "Chưa thấy biểu hiện theo bảng mã; giữ nguyên nhãn ViHSD."
            )
        rows.append(
            {
                **manifest,
                "text_redacted": redact_region(record.text, redactions),
                **{kind: int(kind in kinds) for kind in AUDIT_KINDS},
                "evasion_kinds": ";".join(kinds),
                "has_observed_variant": int(bool(kinds)),
                "uncertain": int(uncertain),
                "evidence": json.dumps(evidence, ensure_ascii=False),
                "redactions": json.dumps(redactions, ensure_ascii=False),
                "notes": notes,
                "annotator": "codex",
                "annotation_method": "contextual_ai_review",
                "review_status": "ai_double_reviewed" if review_round > 1 else "ai_reviewed",
                "human_reviewed": 0,
                "review_round": review_round,
                "codebook_version": CODEBOOK_VERSION,
            }
        )
    return rows


def validate_annotations(
    rows: list[dict[str, str]], sample: list[TrainRecord], seed: int = 42
) -> None:
    """Đối chiếu mọi dòng và bằng chứng với mẫu train thật trước khi thống kê."""
    if len(rows) != len(sample):
        raise ValueError("Annotation row count differs from sample")
    for row, record, manifest in zip(rows, sample, sample_manifest(sample, seed), strict=True):
        if set(row) != set(AUDIT_FIELDS) or not all(
            isinstance(value, str) for value in row.values()
        ):
            raise ValueError(f"Invalid annotation schema: {record.id}")
        if any(str(row.get(key)) != str(value) for key, value in manifest.items()):
            raise ValueError(f"Sample membership/provenance mismatch: {record.id}")
        flags = [*AUDIT_KINDS, "has_observed_variant", "uncertain", "human_reviewed"]
        if any(row.get(key) not in {"0", "1"} for key in flags):
            raise ValueError(f"Invalid binary flags: {record.id}")
        if (
            not row["review_round"].isascii()
            or not row["review_round"].isdigit()
            or int(row["review_round"]) < 1
        ):
            raise ValueError(f"Invalid review round: {record.id}")
        expected_status = "ai_double_reviewed" if int(row["review_round"]) > 1 else "ai_reviewed"
        if row["human_reviewed"] == "1":
            expected_status = "human_reviewed"
        if (
            row["review_status"] != expected_status
            or row["annotation_method"] != "contextual_ai_review"
            or not row["annotator"].strip()
            or row["codebook_version"] != CODEBOOK_VERSION
        ):
            raise ValueError(f"Inconsistent review provenance: {record.id}")
        kinds = [kind for kind in AUDIT_KINDS if row[kind] == "1"]
        if row["evasion_kinds"] != ";".join(kinds) or int(row["has_observed_variant"]) != bool(
            kinds
        ):
            raise ValueError(f"Inconsistent kinds: {record.id}")
        try:
            redactions, evidence = json.loads(row["redactions"]), json.loads(row["evidence"])
        except (json.JSONDecodeError, TypeError) as exc:
            raise ValueError(f"Invalid annotation JSON: {record.id}") from exc
        if not isinstance(redactions, list) or not isinstance(evidence, list):
            raise ValueError(f"Annotation JSON must contain lists: {record.id}")
        previous_end = 0
        for item in redactions:
            if (
                not isinstance(item, dict)
                or set(item) != {"start", "end", "kind"}
                or type(item["start"]) is not int
                or type(item["end"]) is not int
                or not isinstance(item["kind"], str)
                or item["kind"] not in {"url", "email", "mention", "phone", "person_or_handle"}
                or not previous_end <= item["start"] < item["end"] <= len(record.text)
            ):
                raise ValueError(f"Invalid redaction offsets: {record.id}")
            previous_end = item["end"]
        if row["text_redacted"] != redact_region(record.text, redactions):
            raise ValueError(f"Redacted text differs from source: {record.id}")
        for item in evidence:
            if (
                not isinstance(item, dict)
                or set(item) != {"kind", "start", "end", "observed_redacted"}
                or type(item["start"]) is not int
                or type(item["end"]) is not int
                or not isinstance(item["observed_redacted"], str)
                or not isinstance(item["kind"], str)
            ):
                raise ValueError(f"Invalid evidence schema/offsets: {record.id}")
        if set(kinds) != {item["kind"] for item in evidence}:
            raise ValueError(f"Missing evidence: {record.id}")
        for item in evidence:
            start, end = item["start"], item["end"]
            if not 0 <= start < end <= len(record.text):
                raise ValueError(f"Invalid evidence offsets: {record.id}")
            if item["observed_redacted"] != redact_region(record.text, redactions, start, end):
                raise ValueError(f"Evidence differs from source: {record.id}")
        if not row["notes"] or (row["uncertain"] == "1" and not row["notes"].strip()):
            raise ValueError(f"Missing review notes: {record.id}")


def frequencies(rows: list[dict[str, str]]) -> list[dict]:
    """Đếm số câu có từng kiểu, mẫu số là toàn bộ mẫu; một câu có thể nhiều nhãn."""
    if not rows:
        raise ValueError("Cannot summarize an empty audit")
    result = []
    for kind in (*AUDIT_KINDS, "any_variant", "no_variant", "needs_human_review"):
        field = {
            "any_variant": "has_observed_variant",
            "no_variant": "has_observed_variant",
            "needs_human_review": "uncertain",
        }.get(kind, kind)
        expected = "0" if kind == "no_variant" else "1"
        matches = [row for row in rows if row[field] == expected]
        unflagged = sum(row["uncertain"] == "0" for row in matches)
        result.append(
            {
                "kind": kind,
                "count": len(matches),
                "total": len(rows),
                "percent": round(100 * len(matches) / len(rows), 2),
                "offensive_count": sum(row["label"] == "OFFENSIVE" for row in matches),
                "hate_count": sum(row["label"] == "HATE" for row in matches),
                "unflagged_count": unflagged,
                "uncertain_count": len(matches) - unflagged,
                "unflagged_percent": round(100 * unflagged / len(rows), 2),
            }
        )
    return result


def summarize(root: Path, size: int = 500, seed: int = 42) -> dict:
    """Xác thực nhãn với train gốc, sinh bảng CSV/Markdown và kết quả JSON thật."""
    raw = root / "data/raw/vihsd/train.csv"
    if file_sha256(raw) != TRAIN_SHA256:
        raise ValueError("train.csv checksum mismatch")
    sample = select_sample(read_train(raw), size, seed)
    audit_path = root / "data/annotations/evasion_audit.csv"
    rows = read_csv(audit_path)
    validate_annotations(rows, sample, seed)
    manifest_path = root / "data/manifests/evasion_audit_sample.csv"
    if read_csv(manifest_path) != [{key: row[key] for key in MANIFEST_FIELDS} for row in rows]:
        raise ValueError("Sample manifest does not match the reviewed annotations")
    table = frequencies(rows)
    write_csv(root / "data/annotations/evasion_audit_frequencies.csv", list(table[0]), table)
    write_csv(
        root / "data/annotations/evasion_audit_review_queue.csv",
        AUDIT_FIELDS,
        [row for row in rows if row["uncertain"] == "1"],
    )
    counts = dict(sorted(Counter(row["label"] for row in rows).items()))
    uncertain = sum(row["uncertain"] == "1" for row in rows)
    review_round = min(int(row["review_round"]) for row in rows)
    human_count = sum(row["human_reviewed"] == "1" for row in rows)
    text = [
        "# A3 — Thống kê biểu hiện kiểu né trên train ViHSD",
        "",
        f"Mẫu ngẫu nhiên không hoàn lại: **{len(rows)} câu**, seed **{seed}**; "
        f"OFFENSIVE **{counts.get('OFFENSIVE', 0)}**, HATE **{counts.get('HATE', 0)}**.",
        "",
        f"Nhãn do **AI (Codex) rà soát từng câu, {review_round} lượt**, "
        f"bảng mã **{CODEBOOK_VERSION}**. Số câu đã ghi nhận người rà: **{human_count}/{len(rows)}**. "
        f"Có **{uncertain}** câu gắn cờ cần người rà lại; các câu này vẫn nằm trong mẫu và các số đếm.",
        "Hai lượt của cùng AI không phải hai người gán nhãn độc lập và không đo được độ chính xác nhãn. "
        "Cột chưa gắn cờ chỉ là phân tích độ nhạy, không phải số câu đã được xác nhận đúng.",
        "",
        "Đếm **câu có biểu hiện**, không đếm số lần xuất hiện. Mẫu số mọi tỷ lệ là toàn bộ mẫu. "
        "Nhãn nhiều lựa chọn, nên tổng tỷ lệ các kiểu có thể vượt 100%.",
        "",
        "| Kiểu biểu hiện | Số câu | % mẫu | Chưa gắn cờ | Gắn cờ | OFFENSIVE | HATE |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in table:
        text.append(
            f"| {KIND_TITLES[row['kind']]} | {row['count']} | {row['percent']:.2f}% | "
            f"{row['unflagged_count']} | {row['uncertain_count']} | "
            f"{row['offensive_count']} | {row['hate_count']} |"
        )
    text.extend(
        [
            "",
            "Một mẫu chỉ gồm OFFENSIVE/HATE không đại diện cho toàn bộ ViHSD. "
            "Các nhóm mô tả cách viết bề mặt, không chứng minh người viết cố tình né kiểm duyệt.",
            "Không tính tên tổ chức/địa danh viết tắt, số lượng/giá tiền, mã sản phẩm, "
            "tiếng cười quy ước hoặc lỗi chính tả không rõ. Nhóm khác là phát hiện thăm dò, "
            "chưa thay đổi sáu kiểu trong contracts.py.",
            "",
            "Quy tắc gán nhãn và giới hạn: [bảng mã](../../data/annotations/evasion_audit_codebook.md).",
            "Nguồn gốc và tải dữ liệu: [data/README.md](../../data/README.md).",
            "",
            "Tái lập: `python -m vitox.evasion.audit prepare --download`, sau đó "
            "`python -m vitox.evasion.audit summarize` bằng Python của môi trường dự án.",
        ]
    )
    report_path = root / "report/tables/evasion_audit.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
    result = {
        "exp": "A3",
        "model": "contextual_ai_review",
        "condition": "observed_train",
        "dataset": "vihsd",
        "split": "train",
        "seed": seed,
        "metrics": {
            "sample_size": len(rows),
            **{f"count_{row['kind']}": row["count"] for row in table},
        },
        "params": {
            "sampling": "simple_random_without_replacement",
            "size": size,
            "multilabel": True,
        },
        "git_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=root, text=True
        ).strip(),
        "working_tree_dirty": bool(
            subprocess.check_output(["git", "status", "--porcelain"], cwd=root)
        ),
        "data_manifest_sha256": file_sha256(manifest_path),
        "annotation_sha256": file_sha256(audit_path),
        "train_sha256": TRAIN_SHA256,
        "created_at": datetime.now(timezone(timedelta(hours=7))).isoformat(timespec="seconds"),
        "is_mock": False,
        "label_counts": counts,
        "unique_texts": len({row["text_sha256"] for row in rows}),
        "annotation_method": "contextual_ai_review",
        "human_reviewed_rows": human_count,
        "review_round": review_round,
        "codebook_version": CODEBOOK_VERSION,
        "review_independence": "Same AI second pass; no independent annotator validation",
        "uncertain_rows": uncertain,
        "frequency_table": table,
        "notes": "Observed writing patterns, not proven evasion intent. Unflagged counts are sensitivity analysis, not measured annotation accuracy.",
    }
    result_path = root / "results/A3__contextual_ai_review__observed_train.json"
    result_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return result


def main() -> None:
    """Chạy riêng bước lấy mẫu hoặc thống kê nhãn đã lưu; không đọc dev/test."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["prepare", "summarize"])
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Repository root")
    parser.add_argument("--size", type=int, default=500)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--download", action="store_true", help="Download pinned authors' train archive"
    )
    args = parser.parse_args()
    if args.command == "prepare":
        sample = prepare(args.root, args.size, args.seed, args.download)
        print(
            json.dumps(
                {"sample_size": len(sample), "labels": dict(Counter(row.label for row in sample))}
            )
        )
    else:
        if args.download:
            parser.error("--download applies only to prepare")
        print(json.dumps(summarize(args.root, args.size, args.seed)["metrics"]))


if __name__ == "__main__":
    main()
