"""Create six deterministic synthetic records for the splice add-on.

No read sequence, patient data or real measurements are included.
The minimal input tables exercise joins and junction annotation only.
The counts and support flags are fixtures, not results of running the caller.
"""
import argparse
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path

# GRCh38, 0-based half-open, ENST00000355072.11. The intronic interval
# is an artificial extension used to exercise a non-reference acceptor.
E1 = (3074680, 3075088)
E2 = (3086938, 3087022)
E3 = (3099273, 3099394)
E4 = (3103823, 3103883)
INTRONIC = (3080000, 3080100)
TARGET = (3074876, 3074933)
CASES = (
    (20, (E2, E3), 60),
    (42, (E2, E3), 60),
    (42, (E3,), 60),
    (66, (E2, E4), 60),
    (24, (INTRONIC,), 60),
    (33, (E3,), 5),
)


def _rows(index, n, blocks, mapq):
    # Insert additional CAG units after the first 10 reference units. The
    # insertion consumes query bases only. Each N consumes reference only.
    start, end = E1
    cut = TARGET[0] + 30
    inserted = 3 * n - (TARGET[1] - TARGET[0])
    cigar = f"{cut-start}M{inserted}I{end-cut}M"
    length = end - start + inserted
    for left, right in blocks:
        cigar += f"{left-end}N{right-left}M"
        length += right - left
        end = right

    common = dict(run_id="DEMO_SYNTHETIC", sample_id="DEMO_SYNTHETIC",
                  read_id=f"SYNTHETIC_{index:02}", strand="+")
    evidence = f"demo_evidence_{index:02}"
    projection = f"demo_projection_{index:02}"
    alignment = f"demo_alignment_{index:02}"
    target = dict(projection_id=projection, target_source="STRchive",
                  target_region_id="HD_HTT", best_mapq=mapq)
    offset = TARGET[0] - start
    span = f"{offset}-{offset + 3*n}"
    passed = mapq >= 20
    return {
        "calls": dict(**common, **target, evidence_id=evidence),
        "projection": dict(**common, **target, target_chrom="chr4",
                           target_start=TARGET[0], target_end=TARGET[1],
                           best_alignment_id=alignment, best_alignment_class="primary",
                           read_length_bp=length),
        "alignment": dict(**common, alignment_id=alignment, alignment_class="primary",
                          chrom="chr4", ref_start=start, ref_end=end, mapq=mapq,
                          sam_flag=0, cigar=cigar, sa_tag_present="false",
                          is_chimeric_candidate="false", qc_status="PASS",
                          query_start=0, query_end=length, aligned_query_bp=length,
                          reference_span_bp=end-start, splice_junction_count=len(blocks),
                          intron_bases=end-start-length+inserted, insertion_bases=inserted,
                          deletion_bases=0),
        "disease_measurements": dict(
            **common, evidence_id=evidence, gene="HTT", primary_id="HD_HTT",
            disease_motif="CAG", disease_motif_tx="CAG", disease_read_unit="CAG",
            disease_n=n, disease_runs=span, extended_n=n, extended_runs=span,
            disease_decision="STANDARD_SUPPORT" if passed else "REVIEW",
            disease_count_once=int(passed), measurement_class="POINT",
            attribution="SUPPORTED_OBSERVED" if passed else "HELD",
            disease_reasons="." if passed else "LOW_MAPQ",
            supported_observed_n=n if passed else "."),
    }


def _write_table(path, rows):
    with path.open("xb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as stream:
            with io.TextIOWrapper(stream, encoding="utf-8", newline="") as out:
                writer = csv.DictWriter(out, fieldnames=list(rows[0]), delimiter="\t",
                                        lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(folder: Path):
    """Require an unused directory. Write QC last, after all four tables."""
    folder = Path(folder)
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    report = folder / "report"
    report.mkdir()
    rows = [_rows(i, *case) for i, case in enumerate(CASES, 1)]
    hashes = {key: _write_table(folder / f"{key}.tsv.gz", [r[key] for r in rows])
              for key in ("calls", "projection", "alignment")}
    measured = report / "disease_measurements.tsv.gz"
    digest = _write_table(measured, [r["disease_measurements"] for r in rows])
    qc = dict(demo=True, version="0.6.0rc1", shards=1, complete=True,
              source=dict(inputs=hashes),
              files={measured.name: dict(sha256=digest, bytes=measured.stat().st_size)})
    with (report / "QC.json").open("x", encoding="utf-8") as out:
        json.dump(qc, out, indent=2, sort_keys=True)
        out.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="New folder for synthetic input tables")
    args = parser.parse_args()
    try:
        build(args.folder)
    except FileExistsError:
        parser.error("Choose a new demo folder. Existing files are never overwritten.")
    print(f"Synthetic demo (6 reads) written to {args.folder}")
