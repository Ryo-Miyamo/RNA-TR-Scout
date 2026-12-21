"""Preserve read-level data for a future, independent analysis of each measured shard.

The post-caller inputs already validated by the measurement engine are copied
without recompression, clipping, projection filtering or alignment selection.
The optional full audit follows foreign keys within a single shard.
"""
from __future__ import annotations

from collections import Counter
import csv
import gzip
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

FLANKS = "flanks_LOCAL_ONLY.tsv.gz"
PROJECTION = "read_target_projection.v0.3.3.tsv.gz"
ALIGNMENT = "alignment_segments.tsv.gz"
MANIFEST = "manifest.json"
SCHEMA = "rnatr-read-links-1"
READ = ["run_id", "sample_id", "read_id"]
TARGET = ["target_source", "target_region_id", "strand", "best_alignment_class", "best_mapq"]
REQUIRED = {
    FLANKS: READ + TARGET + ["evidence_id", "projection_id", "decision", "count_once", "run_units"],
    PROJECTION: READ + TARGET + ["projection_id", "best_alignment_id"],
    ALIGNMENT: READ + ["alignment_id", "alignment_class", "strand", "mapq", "cigar", "chrom",
                       "ref_start", "ref_end", "sam_flag", "segment_index"],
}
JOINS = {
    "measurement_key": READ + ["evidence_id"],
    "measurement_to_projection": {"keys": READ + ["projection_id"], "matches_per_left_row": 1},
    "projection_to_selected_alignment": {
        "left": READ + ["best_alignment_id"], "right": READ + ["alignment_id"],
        "matches_per_left_row": 1,
    },
    "all_alignments_of_read": {"keys": READ, "cardinality": "one_to_many"},
}


def _check(ok, message):
    if not ok:
        raise ValueError("retention: " + message)


def _header(path, name):
    with gzip.open(path, "rb") as f:
        line = f.readline(1 << 20)
    fields = line.decode("utf-8-sig").rstrip("\r\n").split("\t")
    _check(line.endswith(b"\n") and len(fields) == len(set(fields)) and
           set(REQUIRED[name]).issubset(fields), "missing or duplicate columns in " + name)
    return hashlib.sha256(line).hexdigest()


def _inspect(path, name):
    _check(path.is_file() and not path.is_symlink(), "missing or linked retained file " + name)
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return dict(sha256=h.hexdigest(), bytes=path.stat().st_size, header_sha256=_header(path, name))


def _copy(source, dest, expected):
    # Hash the original and the committed bytes separately. Keep the source intact.
    h = hashlib.sha256()
    before = source.stat()
    with source.open("rb") as f, dest.open("xb") as g:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
            g.write(block)
    after = source.stat()
    _check((before.st_size, before.st_mtime_ns, before.st_dev, before.st_ino, before.st_ctime_ns) ==
           (after.st_size, after.st_mtime_ns, after.st_dev, after.st_ino, after.st_ctime_ns),
           "source changed during copy of " + dest.name)
    checksum = h.hexdigest()
    _check(expected is None or expected == checksum, "measurement input mismatch for " + dest.name)
    facts = _inspect(dest, dest.name)
    _check(facts["bytes"] == before.st_size and facts["sha256"] == checksum,
           "copy mismatch for " + dest.name)
    return facts


def _rows(folder, name):
    with gzip.open(folder / name, "rt", encoding="utf-8-sig", newline="") as f:
        rows = csv.reader(f, delimiter="\t", strict=True)
        fields = next(rows)
        cols = REQUIRED[name]
        positions = [fields.index(k) for k in cols]
        for values in rows:
            _check(len(values) == len(fields), "malformed row in " + name)
            row = dict(zip(cols, (values[i] for i in positions)))
            _check(all(row[k] not in ("", ".") for k in READ), "missing read key")
            yield row


def _key(row, field):
    _check(row[field] not in ("", "."), "missing " + field)
    return tuple(row[k] for k in READ) + (row[field],)


def _audit(folder):
    """Consume all gzip members (including trailers) and check exact join cardinalities."""
    prior = csv.field_size_limit()
    csv.field_size_limit(max(prior, 1 << 28))
    try:
        alignments, projections, measured, evidence = {}, {}, set(), set()
        per_read, classes, selected = Counter(), Counter(), Counter()
        for row in _rows(folder, ALIGNMENT):
            key = _key(row, "alignment_id")
            _check(key not in alignments, "duplicate alignment key")
            _check(row["alignment_class"] in ("primary", "secondary", "supplementary", "unmapped"),
                   "unrecognized alignment class")
            alignments[key] = row["alignment_class"], row["strand"], row["mapq"]
            per_read[key[:3]] += 1
            classes[row["alignment_class"]] += 1
        for row in _rows(folder, PROJECTION):
            key = _key(row, "projection_id")
            _check(key not in projections, "duplicate projection key")
            _check(alignments.get(_key(row, "best_alignment_id")) ==
                   (row["best_alignment_class"], row["strand"], row["best_mapq"]),
                   "missing or inconsistent selected alignment")
            projections[key] = tuple(row[k] for k in TARGET)
        for row in _rows(folder, FLANKS):
            key = _key(row, "evidence_id")
            _check(key not in evidence, "duplicate measurement key")
            _check(projections.get(_key(row, "projection_id")) == tuple(row[k] for k in TARGET),
                   "missing or inconsistent projection")
            evidence.add(key)
            selected[row["best_alignment_class"]] += 1
            measured.add(key[:3])
        return dict(alignments=len(alignments), projections=len(projections), measurements=len(evidence),
                    alignment_classes=dict(classes), measurement_alignment_classes=dict(selected),
                    reads=len(per_read), measured_reads=len(measured),
                    measured_reads_with_multiple_alignments=sum(per_read[k] > 1 for k in measured))
    finally:
        csv.field_size_limit(prior)


def _binding(shard):
    source = shard / "measurement.json"
    if not source.is_file():
        return "NO_MEASUREMENT_MANIFEST", {}
    report = json.loads(source.read_bytes())
    hashes = {FLANKS: report["files"][FLANKS], PROJECTION: report["input_sha256"]["projection"],
              ALIGNMENT: report["input_sha256"]["alignment"]}
    _check(all(isinstance(d, str) and len(d) == 64 for d in hashes.values()), "missing measurement hash")
    return "MEASUREMENT_SHA256", hashes


def retain(shard: Path, projection: Path, alignment: Path, dest: Path, *, index: int = 0,
           audit: bool = False) -> dict:
    """Atomically create one private directory of independent byte-for-byte copies."""
    _check(type(index) is int and index >= 0, "invalid shard index")
    shard, projection, alignment, dest = map(Path, (shard, projection, alignment, dest))
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(dest)
    binding, expected = _binding(shard)
    sources = {FLANKS: shard / FLANKS, PROJECTION: projection, ALIGNMENT: alignment}
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / "data"
        stage.mkdir(mode=0o700)
        files = {k: _copy(p, stage / k, expected.get(k)) for k, p in sources.items()}
        report = dict(schema=SCHEMA, index=index, files=files, joins=JOINS, binding=binding,
                      audit=_audit(stage) if audit else None)
        with (stage / MANIFEST).open("x", encoding="utf-8") as f:
            json.dump(report, f, sort_keys=True, indent=2)
            f.write("\n")
        if dest.exists() or dest.is_symlink():
            raise FileExistsError(dest)
        stage.rename(dest)
    return report


def verify(dest: Path, *, audit: bool = False) -> dict:
    """Recompute all fingerprints. Optional row checks return counts without changing any file."""
    dest = Path(dest)
    _check(not (dest / MANIFEST).is_symlink(), "linked manifest")
    report = json.loads((dest / MANIFEST).read_bytes())
    _check(report["schema"] == SCHEMA and report["joins"] == JOINS and
           set(report["files"]) == set(REQUIRED), "unexpected manifest")
    for name in REQUIRED:
        _check(report["files"][name] == _inspect(dest / name, name), "retained file mismatch for " + name)
    if audit:
        facts = _audit(dest)
        _check(report["audit"] is None or facts == report["audit"], "row count mismatch")
        report["audit"] = facts
    return report
