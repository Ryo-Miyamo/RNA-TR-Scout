"""Assemble one sample from measured shards. Preserve all existing calls and labels."""
from __future__ import annotations

import csv
import gzip
import hashlib
import heapq
import json
import os
import shutil
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path

from . import __version__, flagjoin as fj, rawjoin, locusview


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for buf in iter(lambda: f.read(1 << 20), b""):
            h.update(buf)
    return h.hexdigest()


def write_json(path, value):
    with path.open("x", encoding="utf-8") as f:
        json.dump(value, f, sort_keys=True, indent=2, allow_nan=False)
        f.write("\n")


def _compare(before, after, appended=0):
    """Verify every original TSV field, including review copies. Returns original row count."""
    with gzip.open(before, "rb") as a, gzip.open(after, "rb") as b:
        n = 0
        for old in a:
            new = b.readline().rstrip(b"\r\n").rsplit(b"\t", len(fj.EXTRA))
            require(len(new) == 1 + len(fj.EXTRA) and old.rstrip(b"\r\n") == new[0],
                    "Original fields changed: " + before.name)
            n += 1
        require(n and sum(1 for _ in b) == appended, "Row count changed: " + before.name)
        return n - 1


def _one(args):
    shard, multi, part = args
    csv.field_size_limit(1 << 28)
    numbers = fj.build(shard, multi, part)
    for name, key in [(fj.SUPPORT, "supported"), (fj.REVIEW, "review_original"),
                      (fj.DISEASE, "disease")]:
        n = _compare(shard / name, part / name, numbers["review_added"] if name == fj.REVIEW else 0)
        require(n == numbers[key], "Unexpected source rows: " + name)
    facts = json.loads((shard / "base.json").read_bytes())
    v = facts["views"]
    for key, field in [("supported", "supported_rows"), ("review_original", "review_rows"),
                       ("review_copies_initial", "review_copies")]:
        require(numbers[key] == v[field], "View mismatch: " + key)
    numbers["suppressed"] = v["suppressed_rows"]
    numbers["eligible"] = facts["n_eligible"]
    numbers["reads"] = facts["reads"]
    numbers["upstream"] = facts["n_calls"]
    require(numbers["supported"] + numbers["review"] - numbers["review_copies"] +
            numbers["suppressed"] == numbers["eligible"], "Review copy imbalance")
    return numbers


def _merge_gzip(paths, dest, expected):
    """One header and one gzip member, with zero mtime for reproducibility."""
    header = None
    count = 0
    with dest.open("xb") as fw, gzip.GzipFile(filename="", fileobj=fw, mode="wb",
                                             mtime=0, compresslevel=3) as out:
        for path in paths:
            with gzip.open(path, "rb") as f:
                line = f.readline()
                if header is None:
                    header = line
                    out.write(line)
                require(header == line and line.endswith(b"\n"), "Incompatible header: " + path.name)
                for buf in iter(lambda: f.read(1 << 20), b""):
                    count += buf.count(b"\n")
                    out.write(buf)
    require(count == expected, "Output row count: " + dest.name)


def _merge_long(parts, previous, dest, expected):
    # Preserve discovery order and compare *all* original columns against the full table.
    with ExitStack() as stack, previous.open("rb") as ref, dest.open("xb") as out:
        hdr = ref.readline().rstrip(b"\r\n")
        ext = hdr + b"\t" + "\t".join(fj.EXTRA).encode()
        out.write(ext + b"\n")
        cols = hdr.decode().split("\t")
        idx = [cols.index(k) for k in ("flag_bp", "flag_n", "target_source", "target_region_id",
                                      "sample_id", "read_id", "evidence_id")]

        def sortkey(row):
            fields = row.split(b"\t")
            bp, n, *keys = (fields[i] for i in idx)
            return -int(bp), -int(n), *keys

        readers = []
        for part in parts:
            f = stack.enter_context((part / fj.LONG).open("rb"))
            require(f.readline().rstrip(b"\r\n") == ext, "Incompatible discovery header")
            readers.append(f)
        count = 0
        for row in heapq.merge(*readers, key=sortkey):
            original = row.rsplit(b"\t", len(fj.EXTRA))[0]
            require(original and original == ref.readline().rstrip(b"\r\n"), "Discovery mismatch")
            out.write(row)
            count += 1
        require(not ref.read(1) and count == expected, "Discovery rows changed")


def _annotate_summary(stage, metrics):
    # Count each supported evidence once. A disease row shares an evidence ID with
    # a native row but does not inherit its risk assessment as a disease decision.
    counts = Counter()
    seen = set()
    with gzip.open(stage / fj.MULTI, "rt", encoding="utf-8", newline="") as f, \
            (stage / "priority_review.tsv").open("x", encoding="utf-8", newline="") as out:
        rd = csv.DictReader(f, delimiter="\t")
        keys = "sample_id run_id target_source target_region_id motif_ref_forward".split()
        fields = keys + (" read_id evidence_id multi_cohort raw_unit run_units native_bp native_link "
            "native_end decision count_once long_list flag_n flag_bp display_link "
            "review_reasons_added").split()
        w = csv.DictWriter(out, fields, delimiter="\t", lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        for row in rd:
            require(row["evidence_id"] not in seen, "Repeated multi-segment key across shards")
            seen.add(row["evidence_id"])
            if row["review_general_support"] == "1":
                require(row["strand"] in ("+", "-") and row["raw_unit"] and set(row["raw_unit"]) <= set("ACGT"), "Unsupported native motif")
                motif = row["raw_unit"]
                row["motif_ref_forward"] = motif if row["strand"] == "+" else motif.translate(str.maketrans("ACGT", "TGCA"))[::-1]
                counts[tuple(row[k] for k in keys)] += 1
                w.writerow(row)
    require(len(seen) == metrics["multi"] and sum(counts.values()) == metrics["review_general_support"],
            "Priority rows disagree")
    src = stage / "locus_summary.tsv"
    tmp = stage / ".locus.tmp"
    with src.open(encoding="utf-8-sig", newline="") as f, tmp.open("x", encoding="utf-8", newline="") as g:
        rows = csv.reader(f, delimiter="\t")
        w = csv.writer(g, delimiter="\t", lineterminator="\n")
        names = next(rows)
        index = [names.index(k) for k in keys]
        i, j = names.index("metric"), names.index("supported")
        w.writerow(names + ["native_support_to_review"])
        for row in rows:
            value = "."
            if row[i] == "LONGEST_EXACT_IN_GAP":
                value = counts.pop(tuple(row[k] for k in index), 0)
                require(value <= int(row[j]), "More flagged rows than supported")
            w.writerow(row + [value])
        require(not counts, "Review not assigned to its native locus")
    tmp.replace(src)


def _check_expected(stats, criteria):
    for area, items in criteria.items():
        for key, value in items.items():
            require(stats[area][key] == value, f"Unexpected result for {area}.{key}")


def assemble(root, raw, split, dest, jobs=1, *, expected=None, provenance=None,
             progress=None, extra_files=None):
    """Read one measured sample and matching raw screen + per-shard multi files.

    Callers verify input identity and completeness prior to assembly. Nothing is
    published until all per-row, denominator and optional reference checks pass.
    """
    csv.field_size_limit(1 << 28)
    root, raw, split, dest = (Path(x).expanduser().absolute() for x in (root, raw, split, dest))
    require(1 <= jobs <= 64, "jobs must be 1..64")
    if dest.exists() or dest.is_symlink():
        raise FileExistsError("Choose a new output directory")
    dest.parent.mkdir(parents=True, exist_ok=True)
    def log(message):
        if progress:
            progress(message)

    full = root / "full"
    shards = sorted((root / "shards").glob("shard_*"))
    require(0 < len(shards) <= 512 and all(s.name == f"shard_{i:03d}" and s.is_dir()
            for i, s in enumerate(shards)), "Invalid shard set")
    require({x.name for x in split.glob("shard_*.tsv.gz")} ==
            {s.name + ".tsv.gz" for s in shards}, "Multi-segment shard count mismatch")
    with tempfile.TemporaryDirectory(dir=dest.parent) as d:
        base = Path(d)
        stage = base / "final"
        stage.mkdir(mode=0o700)
        parts = [base / s.name for s in shards]
        args = [(s, split / (s.name + ".tsv.gz"), p) for s, p in zip(shards, parts)]
        totals = Counter()
        with ExitStack() as stack:
            if jobs > 1 and len(parts) > 1:
                pool = stack.enter_context(ProcessPoolExecutor(max_workers=min(jobs, len(parts))))
                results = pool.map(_one, args)
            else:
                results = map(_one, args)
            for i, values in enumerate(results, 1):
                totals.update(values)
                if i % 8 == 0 or i == len(parts) or i == 1:
                    log(f"Verified measurements, decisions and additional flags  {i}/{len(parts)}")
        log("Merging shards and checking every column against the original long-repeat tables")
        with ThreadPoolExecutor(max_workers=min(4, jobs)) as pool:
            merges = []
            for src, target, key in [(fj.SUPPORT, fj.SUPPORT, "supported"),
                    (fj.REVIEW, fj.REVIEW, "review"), (fj.DISEASE, "disease_measurements.tsv.gz", "disease"),
                    (fj.MULTI, fj.MULTI, "multi")]:
                merges.append(pool.submit(_merge_gzip, [p / src for p in parts], stage / target, totals[key]))
            _merge_long(parts, full / fj.LONG, stage / fj.LONG, totals["long"])
            log("Comparing with the direct FASTQ screen")
            screen = rawjoin.build(raw, full / fj.LONG, stage)
            log("Checking general and specified-motif summaries, point estimates and lower bounds")
            folder = base / "loci"
            folder.mkdir()
            loci = locusview.build(full, folder)
            for file in folder.iterdir():
                require(file.is_file() and not (stage / file.name).exists(), "Unexpected summary output")
                file.rename(stage / file.name)
            for future in merges:
                future.result()
        require(totals["long"] == screen["long_rows"] and totals["supported"] == loci["native_supported"]
                and totals["disease_counted"] == loci["disease_supported"], "Totals disagree")
        _annotate_summary(stage, totals)
        stats = dict(version=__version__, shards=len(parts), views=dict(totals), raw=screen, loci=loci,
                     source=provenance or {}, complete=True, original_fields_verified=True,
                     support_changed=False, counted_extra_screen=0)
        _check_expected(stats, expected or {})
        for name, source in (extra_files or {}).items():
            require(name == Path(name).name and not (stage / name).exists(), "Extra file collision")
            shutil.copyfile(source, stage / name)
        stats["files"] = {p.name: dict(bytes=p.stat().st_size, sha256=digest(p)) for p in sorted(stage.iterdir())}
        write_json(stage / "QC.json", stats)
        if dest.exists() or dest.is_symlink():
            raise FileExistsError("Output created by another process")
        stage.rename(dest)
    return stats
