"""Merge disjoint one-sample measurements from the isolated measurement adapter.

The caller verifies that *all* FASTQ identifiers form a partition. This module
checks shard identities, measurement manifests, locus metadata and screen hits.
It never joins on the shard-local read number alone.
"""
from __future__ import annotations

from collections import Counter
import csv
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

RAW = "raw_repeats_LOCAL_ONLY.tsv.gz"
RAW_FIELDS = "read_number read_id a b period family raw_unit units extra bp q_mean observation".split()
DETAIL_COUNTS = {"general_ends": "supported_source", "general_rescue": "unresolved",
                 "candidate_check": "candidate_check", "changed_ends": "changed_ends"}
TABLES = {"base.json", "native_loci_LOCAL_ONLY.tsv", "disease_loci_LOCAL_ONLY.tsv",
          "long_repeats.tsv", "impact.tsv", "disease_trials_LOCAL_ONLY.tsv.gz",
          "support_changes_LOCAL_ONLY.tsv.gz",
          *(name + "_LOCAL_ONLY.tsv.gz" for name in DETAIL_COUNTS)}


def _check(condition, message):
    if not condition:
        raise ValueError("measurement merge: " + message)


def _engine(shards, full):
    # catalog-rc6 imports other measurement modules by their unqualified names.
    # Keep these imports out of the application interpreter.
    sys.path.insert(0, str(Path(__file__).resolve().parent / "_measure"))
    import combine11
    import discovery12
    import merge11
    csv.field_size_limit(1 << 28)
    for name in DETAIL_COUNTS:
        with gzip.open(shards[0] / (name + "_LOCAL_ONLY.tsv.gz"), "rt", encoding="utf-8", newline="") as f:
            _check(next(csv.reader(f, delimiter="\t"), None) == merge11.NAMES[name],
                   "wrong detail schema " + name)
    reconciled = combine11.combine(shards, full)
    return dict(reconciled=reconciled, **discovery12.combine(shards, full))


def _merge_measured(shards, full):
    process = subprocess.run(
        [sys.executable, "-I", "-B", str(Path(__file__).resolve())],
        input=json.dumps([list(map(str, shards)), str(full)]), text=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if process.returncode:
        message = process.stderr.strip().splitlines()
        raise ValueError("measurement merge failed: " + (message[-1] if message else str(process.returncode)))
    return json.loads(process.stdout)


def _reports(shards):
    from .finalize import digest

    reports = []
    profile = None
    fastqs = set()
    for shard in shards:
        info = json.loads((shard / "measurement.json").read_bytes())
        _check(info["schema"] == "rnatr-single-shard-1" and info["measurement_engine"] == "catalog-rc6"
               and info["thresholds"] == [30, 90], "incompatible measurement contract")
        h = info["input_sha256"]
        signature = (info["code_sha256"], h["fasta"], h["fai"])
        if profile is None:
            profile = signature
        _check(profile == signature, "engine or reference mismatch")
        _check(h["fastq"] not in fastqs, "repeated input FASTQ")
        fastqs.add(h["fastq"])
        _check(TABLES <= info["files"].keys(), "incomplete manifest")
        for name in TABLES:
            _check(digest(shard / name) == info["files"][name], "modified " + name)
        data = info["result"]
        _check(json.loads((shard / "base.json").read_bytes()) == data["measurement"],
               "incompatible measurement counts")
        reports.append(data)
    return reports


def _screen(shards, reports, raw):
    """Preserve local FASTQ read order, qualifying each read number by shard."""
    from .rawjoin import _writer

    n = 0
    seen = set()
    columns = RAW_FIELDS + (["shard"] if len(shards) > 1 else [])
    with _writer(raw, columns) as writer:
        for i, (shard, report) in enumerate(zip(shards, reports, strict=True)):
            bins = Counter()
            previous, last_id = 0, None
            nreads = report["measurement"]["reads"]
            with gzip.open(shard / RAW, "rt", encoding="utf-8", newline="") as f:
                rows = csv.DictReader(f, delimiter="\t", strict=True)
                _check(rows.fieldnames == RAW_FIELDS, "wrong independent screen schema")
                for row in rows:
                    _check(None not in row and None not in row.values() and
                           row["observation"] == "SCREEN_ONLY", "unexpected screen record")
                    current, read = int(row["read_number"]), row["read_id"]
                    _check(1 <= current <= nreads and current >= previous and read not in ("", "."),
                           "invalid screen read order")
                    if current != previous:
                        _check(read not in seen, "repeated screen read")
                        seen.add(read)
                        previous, last_id = current, read
                    _check(last_id == read, "two IDs for one read number")
                    if len(shards) > 1:
                        row["shard"] = i
                    writer.writerow(row)
                    length = "180_PLUS" if int(row["bp"]) >= 180 else "90_TO_179"
                    bins[(row["period"], length)] += 1
                    n += 1
            # The direct screen counts every tract before any catalog comparison.
            # Truncation involving unlisted tracts can otherwise escape rawjoin.
            with (shard / "screen_summary.tsv").open(encoding="utf-8", newline="") as f:
                summary = csv.reader(f, delimiter="\t")
                _check(next(summary, None) == ["period", "length", "rows"], "screen summary schema")
                _check(list(summary) == [[*key, str(value)] for key, value in sorted(bins.items())],
                       "independent screen total disagreement")
    return dict(raw_tracts=n, raw_reads=len(seen))


def _sum(reports, section):
    total = Counter()
    for report in reports:
        total.update(report[section])
    return total


def _balance(reports, merged):
    recon = merged["reconciled"]
    summed = _sum(reports, "reconciled")
    for key, value in recon.items():
        if not key.endswith("_loci"):
            _check(value == summed[key], "locus count disagreement " + key)
    for section in ("discovery", "impact"):
        _check(Counter(merged[section]) == _sum(reports, section), section + " counts disagree")
    base = [v["measurement"] for v in reports]
    views = dict(reads=sum(v["reads"] for v in base), upstream=sum(v["n_calls"] for v in base),
                 eligible=sum(v["n_eligible"] for v in base),
                 supported=sum(v["views"]["supported_rows"] for v in base),
                 long=merged["discovery"]["long_rows"], disease=recon["disease_candidate_rows"],
                 disease_counted=recon["disease_supported"])
    _check(views["eligible"] == recon["native_candidate_rows"] == merged["impact"]["rows"] and
           views["supported"] == recon["native_supported"] and
           views["disease"] == merged["impact"]["disease_rows"] and
           views["disease_counted"] == merged["impact"]["disease_counted"], "denominator mismatch")
    keys = ("native_loci", "native_supported", "disease_loci", "disease_supported", "disease_confirmed")
    return dict(views=views, loci={k: recon[k] for k in keys})


def _absent(path):
    if path.exists() or path.is_symlink():
        raise FileExistsError(path)


def combine(shards: list[Path], full: Path, raw: Path) -> dict:
    """Create new full tables and a gzip screen. Return finalize.assemble's expected counts.

    Input order must match the shard indices used by the caller. Read numbers
    stay local to each shard. The raw join adds NOT_ASSESSED to unplaced hits.
    """
    from .finalize import _merge_gzip

    roots = [Path(s).resolve(strict=True) for s in shards]
    full, raw = Path(full).absolute(), Path(raw).absolute()
    _check(roots and len(roots) == len(set(roots)), "empty or duplicated input")
    _check(raw.suffix == ".gz" and raw != full and full not in raw.parents, "invalid output paths")
    _absent(full)
    _absent(raw)
    reports = _reports(roots)
    with TemporaryDirectory(dir=full.parent) as tmp, TemporaryDirectory(dir=raw.parent) as screen:
        stage = Path(tmp) / "full"
        stage.mkdir(mode=0o700)
        merged = _merge_measured(roots, stage)
        expected = _balance(reports, merged)
        tmp_raw = Path(screen) / RAW
        expected["raw"] = _screen(roots, reports, tmp_raw)
        counts = _sum(reports, "counts")
        for stem, field in DETAIL_COUNTS.items():
            name = stem + "_LOCAL_ONLY.tsv.gz"
            _merge_gzip([p / name for p in roots], stage / name, counts[field])
        _absent(full)
        os.link(tmp_raw, raw)
        try:
            _absent(full)
            stage.rename(full)
        except BaseException:
            if raw.samefile(tmp_raw):
                raw.unlink()
            raise
        return expected


if __name__ == "__main__":
    sources, dest = json.load(sys.stdin)
    print(json.dumps(_engine([Path(x) for x in sources], Path(dest)), allow_nan=False))
