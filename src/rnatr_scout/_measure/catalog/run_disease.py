"""Summarize disease-motif evidence in a complete, ordered dev7 sidecar.

Counts refer to assessed primary rows. Input rows from unrelated loci are
retained during assessment of competition but excluded from panel summaries.
Original and disease support each require their own count_once flag. changed_n
compares retained supports only. Compare old_n_changed_any to include readable
measurements that lost support. All per-read data stay in the LOCAL_ONLY file.
"""
import argparse
import csv
import gzip
import io
import itertools
import json
import os
import sys
import tempfile
from collections import Counter, defaultdict
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
if __name__ == "__main__":
    sys.path.insert(0, str(HERE))

import catalog_review as cr
import disease_arms
import disease_support
from run_catalog_review import digest, open_text, reads

VERSION = "disease-support-1.0"
SUPPORTED = {"STANDARD_SUPPORT": "standard", "SHORT_SUPPORT": "short"}
HELD = {"REVIEW": "review", "UNRESOLVED": "unresolved"}
VIA = {"SAME": "via_duplicate", "ALT_EXTENDED": "via_extension", "SINGLE": "via_single"}
METRICS = """input original_support original_standard original_short original_review
original_unresolved original_duplicate original_point original_lower_bound original_other
disease_support disease_standard disease_short disease_review disease_unresolved disease_duplicate
disease_point disease_lower_bound disease_other via_duplicate via_extension via_single
gained_support lost_support retained_support changed_n increased_n decreased_n
old_n_changed_any old_n_unavailable""".split()


def counted(a, prefix, c):
    label = prefix or "original"
    value = a["count_once" if not prefix else prefix + "_count_once"]
    flag = str(int(value)) if isinstance(value, bool) else str(value)
    ds = a["decision" if not prefix else prefix + "_decision"]
    cr.check(flag in ("0", "1"), "Invalid counting flag")
    if flag == "1":
        cr.check(ds in SUPPORTED, "Counted a non-support decision")
        c[label + "_support"] += 1
        c[label + "_" + SUPPORTED[ds]] += 1
        kind = {"POINT": "point", "LOWER_BOUND": "lower_bound"}.get(a["measurement_class"], "other")
        c[label + "_" + kind] += 1
        return True
    cr.check(ds in HELD or ds in SUPPORTED, "Unknown decision")
    c[label + "_" + HELD.get(ds, "duplicate")] += 1
    return False


def tally(a):
    c = Counter(input=1)
    old = counted(a, "", c)
    new = counted(a, "disease", c)
    if new:
        cr.check(a["resolution"] in VIA, "Unsupported resolution counted")
        c[VIA[a["resolution"]]] += 1
        c["retained_support" if old else "gained_support"] += 1
        cr.check(a["disease_n"] not in cr.MISSING, "Support without unit count")
    if old:
        if not new:
            c["lost_support"] += 1
        if a["run_units"] in cr.MISSING or a["disease_n"] in cr.MISSING:
            c["old_n_unavailable"] += 1
        else:
            delta = int(a["disease_n"]) - int(a["run_units"])
            if delta:
                c["old_n_changed_any"] += 1
                if new:
                    c["changed_n"] += 1
                    c["increased_n" if delta > 0 else "decreased_n"] += 1
    return c


def summary(path, keys, groups):
    with path.open("x", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(keys + METRICS)
        for group, c in sorted(groups.items()):
            w.writerow([*group, *(c[k] for k in METRICS)])


LEAN = """run_id sample_id read_id gene primary_id disease_motif_tx disease_motif disease_n
disease_runs disease_decision measurement_class resolution native_motif run_units decision evidence_id""".split()


@contextmanager
def detail_writer(out, summary_only, stem="disease", columns=disease_support.FIELDS):
    if summary_only:
        yield None
        return
    with (out / (stem+"_LOCAL_ONLY.tsv.gz")).open("xb") as raw, \
         gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0, compresslevel=4) as gz, \
         io.TextIOWrapper(gz, encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=columns, delimiter="\t", lineterminator="\n")
        wr.writeheader()
        yield wr


def assess_table(engine, source, fastq, counts):
    reader = csv.DictReader(source, delimiter="\t")
    names = reader.fieldnames or []
    cr.check(len(names) == len(set(names)) and cr.REQUIRED.issubset(names),
             "Use a complete dev7 flanks_LOCAL_ONLY table from one sample and run")
    seen = set()
    run_sample = None
    it = reads(fastq)
    for who, items in itertools.groupby(reader, lambda r: cr.key(r, cr.KEY)):
        if run_sample is None:
            run_sample = who[:2]
        cr.check(who[:2] == run_sample and all(v not in cr.MISSING for v in who),
                 "Mixed sample/run or missing ID")
        rows = list(items)
        cr.check(all(None not in r and None not in r.values() for r in rows), "Invalid row width")
        counts["source_rows"] += len(rows)
        counts["reads_with_candidates"] += 1
        cr.check(who[2] not in seen, "Repeated or non-contiguous read group")
        for rid, seq in it:
            cr.check(rid not in seen, "Repeated candidate read in FASTQ")
            if rid == who[2]:
                break
        else:
            raise ValueError("Missing read or wrong FASTQ order")
        seen.add(who[2])
        if any(engine.wanted(r) for r in rows):
            counts["panel_reads"] += 1
            yield from engine.assess(seq, rows)
    for rid, _ in it:
        cr.check(rid not in seen, "Repeated candidate read in FASTQ")


def process(table, fastq, dest, expected_rows=None, dev7=None, fa=None, fai=None, summary_only=False):
    table, fastq, dest = map(Path, (table, fastq, dest))
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(dest)
    cr.check((fa is None) == (fai is None), "Supply both --fa and --fai")
    guard = Path(dev7) if dev7 is not None else HERE / "dev7_guard"
    arms = disease_arms.load_fasta(fa, fai) if fa is not None else None
    engine = disease_support.Engine(guard, arms)
    counts = Counter(source_rows=0, reads_with_candidates=0, panel_reads=0, audit_rows=0)
    counts.update(dict.fromkeys(METRICS, 0))
    loci, motifs = defaultdict(Counter), defaultdict(Counter)
    sizes, reasons = Counter(), Counter()
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        out = Path(tmp) / "output"
        out.mkdir(mode=0o700)
        with open_text(table) as f, detail_writer(out, summary_only) as wr, \
             detail_writer(out, summary_only, "disease_supported", LEAN) as lean:
            for a in assess_table(engine, f, fastq, counts):
                c = tally(a)
                group = (a["gene"], a["primary_id"], a["disease_motif"], a["disease_motif_tx"])
                loci[group].update(c)
                motifs[group + (a["native_motif"],)].update(c)
                counts.update(c)
                counts["audit_rows"] += 1
                if wr is not None:
                    wr.writerow(a)
                if c["disease_support"]:
                    sizes[group+(a["measurement_class"],
                                 a["disease_decision"],a["resolution"],int(a["disease_n"]))]+=1
                    if lean is not None:lean.writerow({k:a[k] for k in LEAN})
                else:
                    reasons[group+(a["disease_decision"],a["disease_reasons"])]+=1
        cr.check(counts["source_rows"] > 0, "Empty candidate table")
        if expected_rows is not None:
            cr.check(counts["source_rows"] == expected_rows, "Source row count mismatch")
        keys = ["gene", "primary_id", "motif_forward", "motif_tx"]
        summary(out / "disease_summary.tsv", keys, loci)
        summary(out / "disease_by_original.tsv", keys + ["native_motif"], motifs)
        for name,cols,items in [
                ("disease_sizes",["input_class","tier","resolution","units"],sizes),
                ("disease_reasons",["status","reasons"],reasons)]:
            with (out/(name+".tsv")).open("x",newline="",encoding="utf-8") as f:
                w=csv.writer(f,delimiter="\t",lineterminator="\n")
                w.writerow(keys+cols+["reads"])
                for k,v in sorted(items.items()):w.writerow([*k,v])
        cr.check(sum(sizes.values())==counts["disease_support"] and
                 sum(sizes.values())+sum(reasons.values())==counts["audit_rows"],"Unbalanced disease outputs")
        hashes = {"table": digest(table), "fastq": digest(fastq), "rules": digest(cr.PANEL),
                  "catalog": digest(disease_arms.CATALOG), "bundled_arms": digest(disease_arms.ARMS)}
        if arms is not None:
            # load_fasta has already verified the exact reference and index digests.
            hashes.update(fa=disease_arms.FA_SHA, fai=disease_arms.FAI_SHA)
        qc = dict(version=VERSION, assembly="GRCh38", counts=dict(counts),
                  summary_only=summary_only, arm_source="bundled" if arms is None else "fasta",
                  expected_rows=expected_rows, input_sha256=hashes,
                  output_sha256={p.name: digest(p) for p in sorted(out.iterdir())})
        (out / "disease_qc.json").write_text(json.dumps(qc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        if dest.exists() or dest.is_symlink():
            raise FileExistsError(dest)
        out.rename(dest)
    return qc


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--table", type=Path, required=True, help="Complete dev7 flanks_LOCAL_ONLY.tsv.gz")
    p.add_argument("--fastq", type=Path, required=True, help="Original matching FASTQ, optionally gzip")
    p.add_argument("--out", type=Path, required=True, help="New output directory")
    p.add_argument("--expected-rows", type=int, help="Expected candidate rows before panel filtering")
    p.add_argument("--dev7", type=Path, help="Unpacked dev7 guard modules (default bundled dev7_guard)")
    p.add_argument("--fa", type=Path, help="Pinned GRCh38 FASTA with --fai")
    p.add_argument("--fai", type=Path, help="Pinned GRCh38 index with --fa")
    p.add_argument("--summary-only", action="store_true", help="Do not create a per-read file")
    a = p.parse_args()
    qc = process(a.table, a.fastq, a.out, a.expected_rows, a.dev7, a.fa, a.fai, a.summary_only)
    print(VERSION, qc["counts"])


if __name__ == "__main__":
    main()
