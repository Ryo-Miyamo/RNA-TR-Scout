"""Join the merged specified-motif table to its primary intervals and original reads."""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
from collections import defaultdict
from typing import Iterator


MEASUREMENTS = "specified_motif_measurements.tsv.gz"
FLANKS = "flanks_LOCAL_ONLY.tsv.gz"
KEY = ("run_id", "sample_id", "read_id", "evidence_id")
META = (*KEY, "primary_id", "gene", "strand", "specified_motif", "specified_read_unit",
        "specified_repeat_count", "specified_runs", "specified_decision",
        "specified_count_once", "measurement_class")
GAP = ("gap_start", "gap_end", "gap_bp")
LINK = (*KEY, "target_source", "target_region_id", "strand", "measurement_class", *GAP)


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _verify(path, digest, size=None):
    if size is not None:
        _require(path.stat().st_size == size, f"File size mismatch: {path.name}")
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    _require(h.hexdigest() == digest, f"SHA256 mismatch: {path}")


def _manifest(path, digest):
    data = path.read_bytes()
    _require(hashlib.sha256(data).hexdigest() == digest, f"Manifest SHA256 mismatch: {path}")
    manifest = json.loads(data)
    _require(manifest["schema"] == "rnatr-read-links-1" and
             manifest["joins"]["measurement_key"] == list(KEY), "Invalid read link schema")
    return manifest


def _check_inputs(report, fastqs):
    """Check every required file before yielding data, including later shards."""
    try:
        qc = json.loads((report / "QC.json").read_bytes())
        _require(qc["complete"] is True and (qc["version"], qc["report_schema"]) in {
                     ("0.6.1.dev1", "specified-motif-1"), ("0.6.1.dev2", "specified-motif-1"),
                     ("0.6.1.dev3", "specified-motif-2"), ("0.6.1.dev4", "specified-motif-3"),
                     ("0.6.1.dev5", "specified-motif-3"), ("0.6.1.dev6", "specified-motif-3"),
                     ("0.6.1.dev7", "specified-motif-3"), ("0.6.1.dev8", "specified-motif-3"),
                     ("0.6.1.dev9", "specified-motif-3"), ("0.6.1.dev10", "specified-motif-3")} and
                 qc["output_mode"] in ("compact", "full"), "Unsupported or incomplete report")
        sources = qc["source"]["inputs"]
        n = qc["shards"]
        _require(type(n) is int and n > 0 and isinstance(sources, list) and
                 len(fastqs) == len(sources) == n, "Expected one original FASTQ per report shard")
        info = qc["files"][MEASUREMENTS]
        _verify(report / MEASUREMENTS, info["sha256"], info["bytes"])
        links = report / "read_links"
        index = _manifest(links / "manifest.json", qc["read_links_sha256"])
        names = [f"shard_{i:03d}" for i in range(n)]
        _require(set(index["shards"]) == set(names), "Inconsistent read link shards")
        flanks = []
        for i, name in enumerate(names):
            folder = links / name
            shard = _manifest(folder / "manifest.json", index["shards"][name])
            _require(shard["index"] == i and shard["binding"] == "MEASUREMENT_SHA256",
                     f"Unbound or misordered read links: {name}")
            info = shard["files"][FLANKS]
            path = folder / FLANKS
            _verify(path, info["sha256"], info["bytes"])
            with gzip.open(path, "rb") as f:
                _require(hashlib.sha256(f.readline()).hexdigest() == info["header_sha256"],
                         f"Flank header mismatch: {name}")
            _verify(fastqs[i], sources[i]["fastq"])
            flanks.append(path)
        return flanks, qc["views"]["specified"]
    except (KeyError, TypeError) as exc:
        raise ValueError("Incomplete QC or read link manifest") from exc


def _rows(path, fields):
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as f:
        rows = csv.reader(f, delimiter="\t", strict=True)
        header = next(rows, [])
        _require(len(header) == len(set(header)) and set(fields) <= set(header),
                 f"Missing or duplicate fields: {path.name}")
        cols = [header.index(k) for k in fields]
        for line, row in enumerate(rows, 2):
            _require(len(row) == len(header), f"Malformed row {line} in {path.name}")
            yield {k: row[i] or "." for k, i in zip(fields, cols)}


def _key(row):
    key = tuple(row[k] for k in KEY)
    _require("." not in key, "Missing measurement key")
    return key


def _measurements(path, locus, expected):
    selected, pairs = {}, set()
    total = 0
    for row in _rows(path, META):
        total += 1
        if locus is not None and locus not in (row["primary_id"], row["gene"]):
            continue
        key = _key(row)
        pair = (*key[:3], row["primary_id"])
        _require(row["primary_id"] != "." and key not in selected and pair not in pairs,
                 "Missing locus or duplicate measurement")
        pairs.add(pair)
        strand, motif = row["strand"], row["specified_motif"]
        _require(strand in ("+", "-") and motif != ".", "Missing motif or invalid strand")
        unit = motif if strand == "+" else motif.translate(str.maketrans("ACGT", "TGCA"))[::-1]
        if not re.fullmatch("[ACGT]+", motif):
            unit = "."
        _require(row["specified_read_unit"] == unit, "Inconsistent specified motif orientation")
        status = row["specified_decision"]
        passed = status in ("PASS_STANDARD", "PASS_SHORT")
        _require((passed or status in ("REVIEW", "UNRESOLVED")) and
                 row["specified_count_once"] == str(int(passed)), "Inconsistent quality decision")
        count = row["specified_repeat_count"]
        _require(count == "." or (count.isdecimal() and unit != "."), "Invalid repeat count")
        _require(not passed or (count != "." and int(count) >= 2), "Invalid passing count")
        _require((row["specified_runs"] == ".") == (count in (".", "0")),
                 "Inconsistent repeat positions")
        selected[key] = row
    _require(total == expected, "Measurement row count differs from QC.json")
    return selected


def _attach(meta, link):
    _require(link["target_source"] == "STRchive" and
             link["target_region_id"] == meta["primary_id"] and
             link["strand"] == meta["strand"] and
             link["measurement_class"] == meta["measurement_class"], "Primary interval join mismatch")
    meta.update({k: link[k] for k in GAP})
    coords = tuple(meta[k] for k in GAP)
    if coords == (".", ".", "."):
        _require(meta["specified_repeat_count"] == ".", "Count without a primary interval")
        return
    _require(all(v.isdecimal() for v in coords), "Incomplete primary interval")
    a, b, bp = map(int, coords)
    _require(a < b and b - a == bp, "Invalid primary interval length")
    unit = meta["specified_read_unit"]
    if unit != ".":
        _require(meta["specified_repeat_count"] != ".", "Missing count for a measured interval")
    if meta["specified_runs"] != ".":
        size = int(meta["specified_repeat_count"]) * len(unit)
        for part in meta["specified_runs"].split(";"):
            _require(re.fullmatch(r"[0-9]+-[0-9]+", part), "Malformed run position")
            x, y = map(int, part.split("-"))
            _require(a <= x < y <= b and y - x == size, "Run conflicts with primary interval")


def _read_gaps(path, wanted):
    # A FASTQ may contain many off-panel reads. Retain only selected metadata.
    seen = set()
    with (gzip.open if path.suffix.lower() == ".gz" else open)(path, "rb") as f:
        for line in f:
            ids = line[1:].split(None, 1)
            _require(line.startswith(b"@") and ids, "Invalid FASTQ identifier")
            seq = f.readline().rstrip(b"\r\n")
            _require(seq and f.readline().startswith(b"+") and
                     len(f.readline().rstrip(b"\r\n")) == len(seq), "Invalid FASTQ record")
            rid = ids[0].decode("utf-8")
            if rid not in wanted:
                continue
            _require(rid not in seen, "Duplicate selected FASTQ read")
            seen.add(rid)
            for meta in wanted[rid]:
                raw = None
                if meta["gap_start"] != ".":
                    a, b = int(meta["gap_start"]), int(meta["gap_end"])
                    _require(b <= len(seq), "Primary interval outside original read")
                    raw = seq[a:b].decode("ascii").upper()
                yield meta, raw
    _require(len(seen) == len(wanted), "Missing selected read in original FASTQ shard")


def _attach_review(report, selected):
    """Restore the original diagnostic only from a verified all-locus table."""
    qc = json.loads((report / "QC.json").read_bytes())
    if qc["version"] not in ("0.6.1.dev8", "0.6.1.dev9", "0.6.1.dev10"):
        return
    from ..boundary_review import FIELDS
    name = "repeat_measurements.tsv.gz"
    info = qc["files"][name]
    _verify(report / name, info["sha256"], info["bytes"])
    keys = (*KEY, "target_region_id", "motif_source", "tx_strand", *FIELDS)
    if qc["version"] in ("0.6.1.dev9", "0.6.1.dev10"):
        keys += ("caller_purity",)
    for item in _rows(report / name, keys):
        if item["motif_source"] != "SPECIFIED":
            continue
        meta = selected.get(_key(item))
        if meta is not None:
            _require(item["target_region_id"] == meta["primary_id"] and "_review" not in meta,
                     "Duplicate or mismatched boundary diagnostic")
            meta["_review"] = {k: item[k] for k in FIELDS}
            meta["caller_purity"] = item.get("caller_purity", ".")
            if item["tx_strand"] in ("+", "-"):
                meta["_tx_strand"] = item["tx_strand"]
    _require(all("_review" in m for m in selected.values()), "Incomplete boundary diagnostics")


def load(report: Path, fastqs: list[Path], locus: str | None = None
         ) -> Iterator[tuple[dict[str, str], str | None]]:
    """Yield primary measurements in shard/read order, optionally by primary ID or gene.

    Coordinates are zero-based and end-exclusive on the original FASTQ strand.
    A missing interval yields None. No retry or optional review value is substituted.
    """
    report = Path(report)
    fastqs = [Path(path) for path in fastqs]
    flanks, expected = _check_inputs(report, fastqs)
    selected = _measurements(report / MEASUREMENTS, locus, expected)
    _attach_review(report, selected)
    for links, fastq in zip(flanks, fastqs):
        wanted = defaultdict(list)
        for link in _rows(links, LINK):
            meta = selected.get(_key(link))
            if meta is None:
                continue
            _require("gap_start" not in meta, "Duplicate primary interval link")
            _attach(meta, link)
            wanted[meta["read_id"]].append(meta)
        if wanted:
            yield from _read_gaps(fastq, wanted)
    _require(all("gap_start" in m for m in selected.values()), "Missing primary interval link")
