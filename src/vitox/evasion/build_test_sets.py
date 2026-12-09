"""Build A7 variants from hash-verified, normalized C1 test splits.

No downloads, splitting, fitting, parameter tuning, or forced changes occur here.
Run ``python -m vitox.evasion.build_test_sets --help`` for the C1 input contract.
"""

import argparse
import csv
import hashlib
import json
import os
import random
import tempfile
import unicodedata
from collections import Counter
from pathlib import Path

from vitox.contracts import EVASION_KINDS, LABELS, Span
from vitox.evasion.perturb import DEFAULT_RATES, MIX_COUNTS, perturb
from vitox.evasion.span_mapping import remap_spans

DATASETS = ("vihsd", "vihos")
CONDITIONS = tuple(f"evaded_{kind}" for kind in EVASION_KINDS) + ("evaded_mix",)
SEED_SCHEME = "SHA256('A7|<master_seed>|<dataset>|test|<id>|<purpose>')[:8], big-endian"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def child_seed(master: int, dataset: str, record_id: str, purpose: str) -> int:
    payload = f"A7|{master}|{dataset}|test|{record_id}|{purpose}".encode()
    return int.from_bytes(hashlib.sha256(payload).digest()[:8], "big")


def mixed_kind(master: int, dataset: str, record_id: str) -> str:
    """Sample one kind per row with A4's integer weights, independently of gold."""
    draw = random.Random(child_seed(master, dataset, record_id, "mix_selection")).randrange(
        sum(MIX_COUNTS.values())
    )
    for kind in EVASION_KINDS:
        if draw < MIX_COUNTS[kind]:
            return kind
        draw -= MIX_COUNTS[kind]
    raise RuntimeError("Invalid mixture weights")


def _load_test(root: Path, source: dict, dataset: str) -> list[dict]:
    path = root / source["path"]
    if sha256(path) != source["sha256"]:
        raise ValueError(f"C1 source SHA-256 mismatch: {dataset}")
    rows = []
    ids = set()
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if not isinstance(row.get("id"), str) or not row["id"] or row["id"] in ids:
                raise ValueError(f"Missing or duplicate source ID: {dataset}")
            ids.add(row["id"])
            text = row["text"]
            if not isinstance(text, str) or unicodedata.normalize("NFC", text) != text:
                raise ValueError("C1 text must already be NFC; A7 never renormalizes offsets")
            if dataset == "vihsd":
                if row.get("label") not in LABELS:
                    raise ValueError("Invalid ViHSD label")
            else:
                spans = row.get("spans")
                if not isinstance(spans, list) or any(
                    not isinstance(pair, list) or len(pair) != 2 for pair in spans
                ):
                    raise ValueError("ViHOS requires half-open span pairs")
                remap_spans([Span(*pair) for pair in spans], range(len(text)), len(text))
            rows.append(row)
    if len(rows) != source["rows"] or not rows:
        raise ValueError(f"C1 row count mismatch or empty test split: {dataset}")
    return sorted(rows, key=lambda row: row["id"])


def variant(row: dict, dataset: str, kind: str, master_seed: int, condition: str) -> dict:
    seed = child_seed(master_seed, dataset, row["id"], kind)
    output = perturb(row["text"], kind, DEFAULT_RATES[kind], seed)
    if len(output.text) != len(output.to_orig) or any(
        type(origin) is not int or not 0 <= origin < len(row["text"]) for origin in output.to_orig
    ):
        raise ValueError("Invalid perturbation provenance")
    result = {
        "id": row["id"],
        "dataset": dataset,
        "split": "test",
        "condition": condition,
        "kind": kind,
        "rate": DEFAULT_RATES[kind],
        "seed_hex": f"0x{seed:016x}",
        "text": output.text,
        "original_text": row["text"],
        "original_text_sha256": hashlib.sha256(row["text"].encode()).hexdigest(),
        "to_orig": output.to_orig,
        "changed": output.text != row["text"],
    }
    if dataset == "vihsd":
        result["label"] = row["label"]
    else:
        result["original_spans"] = row["spans"]
        spans = [Span(*pair) for pair in row["spans"]]
        result["spans"] = [
            [span.start, span.end] for span in remap_spans(spans, output.to_orig, len(row["text"]))
        ]
        original_gold = {position for span in spans for position in range(span.start, span.end)}
        result["gold_source_codepoints_deleted"] = len(original_gold - set(output.to_orig))
    return result


def build(root: Path, c1_manifest: Path, output: Path, master_seed: int = 42) -> dict:
    """Publish all fourteen JSONL files atomically; refuse to replace prior work."""
    if type(master_seed) is not int:
        raise ValueError("master_seed must be an integer")
    if output.exists():
        raise FileExistsError(f"Output exists; use a new directory: {output}")
    manifest = json.loads(c1_manifest.read_text(encoding="utf-8"))
    if manifest.get("task") != "C1" or manifest.get("status") != "complete":
        raise ValueError("A7 requires a completed C1 manifest")
    if manifest.get("span_convention") != "python_codepoint_half_open":
        raise ValueError("C1 must declare code point half-open offsets after NFC")
    if manifest.get("cross_split_duplicate_groups_remaining") != 0:
        raise ValueError("C1 must have zero duplicate groups across final splits")
    sources = {dataset: manifest["normalized"][dataset]["test"] for dataset in DATASETS}
    records = {dataset: _load_test(root, source, dataset) for dataset, source in sources.items()}
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".a7-", dir=output.parent) as temporary:
        stage = Path(temporary) / "bundle"
        stage.mkdir()
        entries = []
        for dataset in DATASETS:
            (stage / dataset).mkdir()
            for condition in CONDITIONS:
                relative = f"{dataset}/{condition}.jsonl"
                path = stage / relative
                counts = Counter()
                labels = Counter()
                csv_path = path.with_suffix(".manifest.csv")
                with (
                    path.open("w", encoding="utf-8", newline="\n") as stream,
                    csv_path.open("w", encoding="utf-8", newline="") as index_stream,
                ):
                    writer = csv.DictWriter(
                        index_stream,
                        fieldnames=["id", "kind", "seed_hex", "rate", "changed", "row_sha256"],
                        lineterminator="\n",
                    )
                    writer.writeheader()
                    for row in records[dataset]:
                        kind = (
                            mixed_kind(master_seed, dataset, row["id"])
                            if condition == "evaded_mix"
                            else condition.removeprefix("evaded_")
                        )
                        result = variant(row, dataset, kind, master_seed, condition)
                        encoded = _json(result) + "\n"
                        stream.write(encoded)
                        writer.writerow(
                            {
                                **{key: result[key] for key in ("id", "kind", "seed_hex", "rate")},
                                "changed": str(result["changed"]).lower(),
                                "row_sha256": hashlib.sha256(encoded.encode()).hexdigest(),
                            }
                        )
                        counts["rows"] += 1
                        counts["changed"] += result["changed"]
                        counts["unchanged"] += not result["changed"]
                        counts[f"kind_{kind}"] += 1
                        if dataset == "vihsd":
                            labels[result["label"]] += 1
                        else:
                            counts["gold_source_codepoints_deleted"] += result[
                                "gold_source_codepoints_deleted"
                            ]
                            counts["rows_gold_disappeared"] += (
                                bool(result["original_spans"]) and not result["spans"]
                            )
                entries.append(
                    {
                        "path": relative,
                        "sha256": sha256(path),
                        "row_manifest_path": str(csv_path.relative_to(stage)).replace("\\", "/"),
                        "row_manifest_sha256": sha256(csv_path),
                        "counts": dict(counts),
                        "changed_rate": counts["changed"] / counts["rows"],
                        "label_counts": dict(labels),
                    }
                )
        code_paths = (
            "src/vitox/evasion/perturb.py",
            "src/vitox/evasion/lexicon.py",
            "src/vitox/evasion/span_mapping.py",
            "src/vitox/evasion/build_test_sets.py",
        )
        result_manifest = {
            "task": "A7",
            "schema_version": 1,
            "status": "generated",
            "split": "test",
            "master_seed": master_seed,
            "seed_derivation": SEED_SCHEME,
            "default_rates": dict(DEFAULT_RATES),
            "mixture_counts": dict(MIX_COUNTS),
            "mixture_semantics": "One kind per source ID; uses the same child seed as its single-kind file; no rejection of unchanged outputs.",
            "span_convention": "python_codepoint_half_open",
            "span_projection": "Output character inherits gold membership of to_orig; maximal contiguous covered runs. Inserted anchors inherit left-source membership; deleted source characters have no output position.",
            "source_c1_manifest_sha256": sha256(c1_manifest),
            "sources": sources,
            "code_sha256": {name: sha256(root / name) for name in code_paths},
            "files": entries,
            "eligible_unit_counts": None,
            "eligible_unit_counts_note": "Frozen A5 contract does not expose selection traces; report actual changed/unchanged rows rather than inventing unit counts.",
            "evaluation_status": "Data generation only; not model evaluation or proof of semantic preservation. A6 adjudication remains separate.",
        }
        manifest_path = stage / "manifest.json"
        manifest_path.write_text(_json(result_manifest) + "\n", encoding="utf-8", newline="\n")
        (stage / "manifest.sha256").write_text(
            f"{sha256(manifest_path)}  manifest.json\n", encoding="ascii", newline="\n"
        )
        os.rename(stage, output)
    return result_manifest


def verify(root: Path, c1_manifest: Path, output: Path) -> dict:
    """Check hashes, source identity, all seeds, transformed text and gold projection."""
    manifest_path = output / "manifest.json"
    if (output / "manifest.sha256").read_text(encoding="ascii") != (
        f"{sha256(manifest_path)}  manifest.json\n"
    ):
        raise ValueError("A7 manifest SHA-256 mismatch")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["source_c1_manifest_sha256"] != sha256(c1_manifest):
        raise ValueError("C1 manifest differs from generation")
    for name, expected in manifest["code_sha256"].items():
        if sha256(root / name) != expected:
            raise ValueError(f"Generator code changed since generation: {name}")
    c1 = json.loads(c1_manifest.read_text(encoding="utf-8"))
    if c1.get("status") != "complete" or c1.get("cross_split_duplicate_groups_remaining") != 0:
        raise ValueError("C1 no longer complete")
    if manifest["default_rates"] != dict(DEFAULT_RATES) or manifest["mixture_counts"] != dict(
        MIX_COUNTS
    ):
        raise ValueError("A4 configuration differs from generation")
    expected_paths = {
        f"{dataset}/{condition}.jsonl" for dataset in DATASETS for condition in CONDITIONS
    }
    paths = [entry["path"] for entry in manifest["files"]]
    if len(paths) != len(expected_paths) or set(paths) != expected_paths:
        raise ValueError("Expected exactly fourteen distinct A7 files")
    sources = {
        dataset: _load_test(root, c1["normalized"][dataset]["test"], dataset)
        for dataset in DATASETS
    }
    checked = 0
    for entry in manifest["files"]:
        relative = Path(entry["path"])
        dataset, condition = relative.parts[0], relative.stem
        path = output / relative
        index_path = path.with_suffix(".manifest.csv")
        if entry["row_manifest_path"] != index_path.relative_to(output).as_posix():
            raise ValueError("Incorrect row manifest path")
        if sha256(path) != entry["sha256"] or sha256(index_path) != entry["row_manifest_sha256"]:
            raise ValueError(f"A7 data SHA-256 mismatch: {relative}")
        with index_path.open(encoding="utf-8", newline="") as index_stream:
            metadata = list(csv.DictReader(index_stream))
        raw_lines = path.read_bytes().splitlines(keepends=True)
        if not len(raw_lines) == len(metadata) == len(sources[dataset]) == entry["counts"]["rows"]:
            raise ValueError("A7 source/output row count mismatch")
        changed = 0
        for raw_line, row, index in zip(raw_lines, sources[dataset], metadata, strict=True):
            actual = json.loads(raw_line)
            kind = (
                mixed_kind(manifest["master_seed"], dataset, row["id"])
                if condition == "evaded_mix"
                else condition.removeprefix("evaded_")
            )
            expected = variant(row, dataset, kind, manifest["master_seed"], condition)
            expected_index = {
                **{key: str(expected[key]) for key in ("id", "kind", "seed_hex", "rate")},
                "changed": str(expected["changed"]).lower(),
                "row_sha256": hashlib.sha256(raw_line).hexdigest(),
            }
            if actual != expected or index != expected_index:
                raise ValueError(f"A7 replay/row metadata mismatch: {relative}, {row['id']}")
            changed += actual["changed"]
            checked += 1
        if (
            changed != entry["counts"]["changed"]
            or (len(raw_lines) - changed) != entry["counts"]["unchanged"]
        ):
            raise ValueError("A7 changed/unchanged counts differ")
    return {
        "task": "A7",
        "verified_files": len(paths),
        "verified_rows": checked,
        "manifest_sha256": sha256(manifest_path),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--c1-manifest", type=Path, default=Path("data/manifests/c1_manifest.json"))
    parser.add_argument("--output", type=Path, default=Path("data/derived/a7"))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--verify", action="store_true", help="Verify an existing bundle without writing"
    )
    args = parser.parse_args()
    root = args.root.resolve()
    source = args.c1_manifest if args.c1_manifest.is_absolute() else root / args.c1_manifest
    output = args.output if args.output.is_absolute() else root / args.output
    if not source.is_file():
        parser.error(
            "C1 manifest not found; complete C1 or pass its finalized manifest with --c1-manifest"
        )
    if args.verify:
        print(_json(verify(root, source, output)))
    else:
        result = build(root, source, output, args.seed)
        print(
            _json(
                {
                    "task": "A7",
                    "files": len(result["files"]),
                    "manifest_sha256": sha256(output / "manifest.json"),
                }
            )
        )


if __name__ == "__main__":
    main()
