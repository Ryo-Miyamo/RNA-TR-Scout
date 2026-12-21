"""Produce a local multi-segment audit table from one fresh measurement shard.

This is an annotation pass. It does not reassign targets, combine intervening
sequence into a repeat length, or change the counts of supported observations.
The optional independent raw screen is joined elsewhere.
"""
import csv
import gzip
import io
import os
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from .events import check, extract, old_tables, parse, raw_reads, rows
from .geometry import _contig
from .linkage import TABLES, summarize_one, target, unique
from .schema import FIELDS


def _tables(shard, wanted, hits):
    tables, by_read = {}, defaultdict(list)
    for name, filename in TABLES.items():
        path = shard / filename
        if name == "long":
            for row in rows(path, "read_id", wanted):
                by_read[row["read_id"]].append(row)
            tables[name] = unique(r for v in by_read.values() for r in v
                                  if r["evidence_id"] in hits)
        else:
            tables[name] = unique(rows(path, "evidence_id", hits))
    return tables, by_read


def _coordinates(hits, projection, native, seqs):
    """Bind every tract to its projection, including calls without a measurement."""
    expected = defaultdict(list)
    for key, row in hits.items():
        expected[row["projection_id"]].append(key)
    result = {}
    for p in rows(projection, "projection_id", expected):
        for key in expected[p["projection_id"]]:
            check(key not in result, "duplicate projection")
            r = hits[key]
            check(all(p[field] == r[field] for field in (
                "run_id", "sample_id", "read_id", "strand", "target_region_id",
                "target_source", "representative_locus_id", "candidate_window_read_start",
                "candidate_window_read_end")), "call and projection disagree")
            check(int(p["read_length_bp"]) == len(seqs[r["read_id"]]), "read length mismatch")
            chrom, left, right, basis = target(r, native.get(key))
            p_left, p_right = int(p["target_start"]), int(p["target_end"])
            check(0 <= p_left < p_right and _contig(p["target_chrom"]), "invalid target")
            same = (_contig(chrom) == _contig(p["target_chrom"]) and
                    (left, right) == (p_left, p_right))
            if basis == "REGISTERED":
                check(same, "target coordinates disagree")
            elif not same:
                # A representative locus may differ from the actual registered
                # target. Resolve this from the current projection table.
                chrom, left, right, basis = p["target_chrom"], p_left, p_right, "PROJECTED"
            result[key] = chrom, left, right, basis
    check(len(result) == len(hits), "missing projection")
    return result


def _records(shard, fq, calls, projection, alignment, index):
    hits = extract(calls)
    if not hits:
        return
    stats = {key: parse(row) for key, row in hits.items()}
    old_tables(calls.parent, hits, stats)
    wanted = {r["read_id"] for r in hits.values()}
    seqs = raw_reads(fq, wanted)
    tables, by_read = _tables(shard, wanted, hits)
    coordinates = _coordinates(hits, projection, tables["native"], seqs)
    run = next(iter(hits.values()))
    align = defaultdict(list)
    for x in rows(alignment, "read_id", wanted):
        check((x["run_id"], x["sample_id"]) == (run["run_id"], run["sample_id"]),
              "foreign alignment")
        align[x["read_id"]].append(x)
    for key, row in hits.items():
        rid = row["read_id"]
        other = [x for x in by_read[rid] if x["evidence_id"] != key]
        yield summarize_one(index, row, stats[key], seqs[rid], align[rid], tables,
                            other, coordinates[key])


def build(shard: Path, fq: Path, calls: Path, projection: Path, alignment: Path,
          outfile: Path, index: int = 0) -> int:
    """Write a new, local-only TSV (.gz optional). Return event count.

    Use one run and one sample with the default measurement profiles per input.
    Coordinates are zero-based and end-exclusive. The FASTQ must use four lines
    per read. Sibling repeat_events and repeat_segments tables, when present,
    are cross-checked. All inputs remain unchanged.
    """
    check(type(index) is int and index >= 0, "invalid shard index")
    shard, fq, calls, projection, alignment, outfile = map(
        Path, (shard, fq, calls, projection, alignment, outfile))
    if outfile.exists():
        raise FileExistsError(outfile)
    for path in (fq, calls, projection, alignment, *(shard / v for v in TABLES.values())):
        if not path.is_file():
            raise FileNotFoundError(path)
    count = 0
    prior_limit = csv.field_size_limit()
    try:
        csv.field_size_limit(max(prior_limit, 1 << 28))
        with TemporaryDirectory(dir=outfile.parent) as tmp:
            stage = Path(tmp) / "table"
            with stage.open("xb") as out:
                stream = (gzip.GzipFile(filename="", mode="wb", fileobj=out,
                                        mtime=0, compresslevel=4)
                          if outfile.suffix == ".gz" else out)
                with io.TextIOWrapper(stream, encoding="utf-8", newline="") as text:
                    writer = csv.DictWriter(text, fieldnames=FIELDS, delimiter="\t",
                                            lineterminator="\n")
                    writer.writeheader()
                    for row in _records(shard, fq, calls, projection, alignment, index):
                        check(len(row) == len(FIELDS), "incomplete multi-segment record")
                        writer.writerow(row)
                        count += 1
            # Same-folder atomic creation without overwriting a concurrent writer.
            os.link(stage, outfile)
    finally:
        csv.field_size_limit(prior_limit)
    return count
