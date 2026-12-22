#!/usr/bin/env python3
"""Check TSV headers only against fields.tsv. Does not validate rows, checksums or scientific results."""
import argparse
import csv
import gzip
import json
import sys
from pathlib import Path

def check_path(path):
    if path.is_symlink() or any(d.is_symlink() for d in path.parents):
        raise ValueError(f"Symlink not allowed: {path}")
    return path

def dictionary():
    fields = {}
    with check_path(Path(__file__).with_name("fields.tsv")).open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            path, field = r["path"], r["field"]
            if Path(path).is_absolute() or ".." in Path(path).parts:
                raise ValueError(f"Invalid dictionary path: {path}")
            values = fields.setdefault(path, [])
            if not field or field in values or int(r["ordinal"]) != len(values) + 1:
                raise ValueError(f"Empty, duplicate or misordered field in dictionary: {path} {field}")
            values.append(field)
    return fields

def report_shards(root):
    qc = check_path(root / "QC.json")
    meta = json.loads(qc.read_text(encoding="utf-8")) if qc.is_file() else {}
    links = check_path(root / "read_links")
    found = sorted(p.name for p in links.glob("shard_*"))
    n = meta.get("shards", len(found))
    if type(n) is not int or not 1 <= n <= 512:
        raise ValueError(f"Missing or invalid shard count: {root}")
    names = [f"shard_{i:03d}" for i in range(n)]
    full = check_path(root / "measurements")
    if (meta.get("output_mode") == "full" or full.exists()) and sorted(p.name for p in full.glob("shard_*")) != names:
        raise ValueError(f"Missing or unexpected shard under {full}, expected 000 to {n-1:03d}")
    if found != names:
        raise ValueError(f"Missing or unexpected shard under {links}, expected 000 to {n-1:03d}")
    return names, full.is_dir()

def header(path, expected):
    if not check_path(path).is_file():
        raise ValueError(f"Missing file: {path}")
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt", encoding="utf-8-sig", newline="") as f:
        got = next(csv.reader(f, delimiter="\t"), [])
    if got != expected:
        duplicate = sorted({x for x in got if got.count(x) > 1})
        missing = sorted(set(expected) - set(got))
        extra = sorted(set(got) - set(expected))
        first = next((i for i, (a, b) in enumerate(zip(got, expected), 1) if a != b), min(len(got), len(expected)) + 1)
        raise ValueError(f"{path}: header mismatch at column {first}, {duplicate=}, {missing=}, {extra=}")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("report", "final", "splice"):
        parser.add_argument("--" + key, type=Path, help=f"Path to the {key} directory")
    args = vars(parser.parse_args())
    if not any(args.values()):
        parser.error("Specify --report, --final and/or --splice")
    fields = dictionary()
    for kind, root in args.items():
        if root is None:
            continue
        root = check_path(root.expanduser().absolute())
        shards, full = report_shards(root) if kind == "report" else ([], False)
        if kind == "report":
            qc = check_path(root / "QC.json")
            manifest = json.loads(qc.read_text(encoding="utf-8")) if qc.is_file() else {}
        checked = 0
        for name, cols in fields.items():
            group, rel = name.split("/", 1)
            if group != kind or (rel.startswith("measurements/") and not full):
                continue
            if (kind == "report" and rel.endswith(("repeat_measurements.tsv.gz",
                                                     "repeat_measurements_LOCAL_ONLY.tsv.gz"))):
                if manifest.get("version") in {"0.6.1.dev4", "0.6.1.dev5", "0.6.1.dev6"}:
                    cols = cols[:58]
                elif manifest.get("version") == "0.6.1.dev7":
                    cols = cols[:70]
                elif manifest.get("version") == "0.6.1.dev8":
                    cols = cols[:76]
            if kind == "report" and rel.endswith("/flanks_LOCAL_ONLY.tsv.gz") and manifest.get(
                    "version") in {f"0.6.1.dev{i}" for i in range(1, 9)} | {"0.6.0"}:
                cols = cols[:204]
            if kind == "report" and rel in ("raw_repeats.tsv.gz", "additional_repeats.tsv.gz"):
                cols = [c for c in cols if c != "shard"]
                if len(shards) > 1:
                    cols.insert(cols.index("observation") + 1, "shard")
            for shard in (shards if "shard_NNN" in rel else [""]):
                path = root / rel.replace("shard_NNN", shard)
                paths = [path]
                if kind == "final":
                    plain = Path(str(path).removesuffix(".gz"))
                    paths = [p for p in (plain, Path(str(plain) + ".gz")) if check_path(p).exists()] or [plain]
                for p in paths:
                    header(p, cols)
                    checked += 1
        if kind == "report":
            path = check_path(root / "repeat_count_review20.tsv.gz")
            if "structure" in manifest or manifest.get("version") == "0.6.1.dev2":
                folder = check_path(root / "structure")
                schema = check_path(Path(__file__).with_name("structure_headers.tsv"))
                columns = {}
                with schema.open(encoding="utf-8", newline="") as f:
                    for r in csv.DictReader(f, delimiter="\t"):
                        filename = r["file"]
                        if Path(filename).name != filename:
                            raise ValueError("Invalid structure table name")
                        columns.setdefault(filename, []).append(r["field"])
                # The dev6 structure annotations follow the original 39 columns.
                if manifest.get("version") in {"0.6.1.dev2", "0.6.1.dev3", "0.6.1.dev4", "0.6.1.dev5"}:
                    fields6 = columns["read_structure.tsv"]
                    columns["read_structure.tsv"] = fields6[:fields6.index("tx_strand")]
                elif manifest.get("version") in {"0.6.1.dev6", "0.6.1.dev7"}:
                    columns["read_structure.tsv"] = columns["read_structure.tsv"][:49]
                elif manifest.get("version") == "0.6.1.dev8":
                    columns["read_structure.tsv"] = columns["read_structure.tsv"][:55]
                for filename, names in columns.items():
                    header(folder / filename, names)
                    checked += 1
            if path.exists() or path.name in manifest.get("files", {}) or "review20" in manifest:
                header(path, ("run_id sample_id read_id evidence_id primary_id gene strand "
                              "specified_motif specified_read_unit prior_decision prior_count_once "
                              "prior_n prior_runs result candidate_pairs possible_starts possible_ends "
                              "start end units runs action review_count_once").split())
                checked += 1
        if not checked:
            raise ValueError(f"Missing dictionary entries for {kind}")
        print(f"PASS {kind}: {checked} TSV headers only")

if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, EOFError, csv.Error) as e:
        sys.exit(f"FAIL: {e}")
