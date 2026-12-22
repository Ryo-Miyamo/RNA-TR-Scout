"""Describe specified-motif sequences between measured primary flanks, without changing calls."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import ExitStack
import csv
from functools import lru_cache
import hashlib
import gzip
import io
import json
import os
from pathlib import Path
import tempfile

from . import inputs, model

if "." in __package__:
    from .. import boundary_review
else:
    import boundary_review

VERSION = "0.1.0.dev5"
KEY = (*inputs.KEY, "primary_id")
BASE = (*inputs.META, *inputs.GAP)
COUNTS = ("template_copies", "mismatch_bp", "insertion_bp", "deletion_bp",
          "insertion_events", "deletion_events")
OBSERVED = ("main_copies", "CAG", "CAA", "CAT", "CCG", "other_units", "partial_bp",
            "observed_structure", "longest_exact", "all_main_runs_raw", "overlap")
TX = ("tx_strand", "specified_motif_tx", "observed_structure_tx", "unit_counts_tx",
      "residual_fragments_tx")
EXTRA = (*TX, "unit_counts", "remainder_bp", "unphased_bp",
         "template_copies_min", "template_copies_max")
PURITY = ("caller_purity", "gap_motif_purity", "gap_base_identity",
          "gap_base_identity_min", "gap_base_identity_max")
COLUMNS = {
    "read_structure": (*BASE, "interval_status", *OBSERVED, "alignment", "edit_distance",
                       "optimal_paths", *COUNTS, "model_structure", *EXTRA, *boundary_review.FIELDS, *PURITY),
    "observed_blocks": (*KEY, "block", "kind", "gap_offset", "gap_stop", "read_start",
                        "read_end", "sequence", "copies"),
    "model_paths": (*KEY, "alignment", "path", *COUNTS, "model_structure"),
    "model_events": (*KEY, "alignment", "path", "event", "operation", "gap_offset", "gap_stop",
                     "read_start", "read_end", "template_offset", "template_stop", "expected", "observed"),
}


def rc(seq):
    return seq.translate(str.maketrans("ACGT", "TGCA"))[::-1]


def coords(meta, start, stop):
    if meta["strand"] == "+":
        a = int(meta["gap_start"])
        return a+start, a+stop
    b = int(meta["gap_end"])
    return b-stop, b-start


def observe(seq, motif, meta):
    """Maximal exact runs at *all* phases. Tokenize intervening sequence separately."""
    k = len(motif)
    starts = set()
    pos = seq.find(motif)
    while pos >= 0:
        starts.add(pos)
        pos = seq.find(motif, pos+1)
    runs = []
    for a in sorted(starts):
        if a-k not in starts:
            b = a+k
            while b in starts:
                b += k
            runs.append((a, b))
    size = max((b-a for a, b in runs), default=0)
    all_raw = sorted(coords(meta, a, b) for a, b in runs)
    ties = ";".join(f"{a}-{b}" for a, b in all_raw if b-a == size) or "."
    stats = dict(longest_exact=size//k, all_main_runs_raw=";".join(f"{a}-{b}" for a, b in all_raw) or ".")
    if (str(size//k), ties) != (str(meta["specified_repeat_count"]), meta["specified_runs"]):
        raise ValueError("Count or tied positions disagree with the primary result: " + meta["read_id"])
    if any(a < prev for (_, prev), (a, _) in zip(runs, runs[1:])):
        # Do not double-count overlapping matches or choose a preferred reading frame.
        stats.update(overlap=1, observed_structure="{"+seq+"}")
        return stats, [("OVERLAP", 0, len(seq), seq, ".")]
    blocks, tokens = [], []
    partial = 0
    cursor = 0
    for a, b in runs + [(len(seq), len(seq))]:
        if cursor < a:
            fragment = seq[cursor:a]
            if len(fragment) % k == 0:
                tokens.extend(fragment[j:j+k] for j in range(0, len(fragment), k))
                blocks.append(("OTHER", cursor, a, fragment, "."))
            else:
                # No forced phase or guessed indel inside a residual fragment.
                partial += len(fragment)
                tokens.append("{" + fragment + "}")
                blocks.append(("RESIDUAL", cursor, a, fragment, "."))
        if b > a:
            copies = (b-a)//k
            tokens.extend([motif]*copies)
            blocks.append(("MAIN", a, b, motif, copies))
        cursor = b
    units = Counter(t for t in tokens if len(t) == k and t.isalpha())
    stats.update(main_copies=units[motif], partial_bp=partial, overlap=0,
                 observed_structure=model.compact(tokens),
                 other_units=",".join(f"{t}={units[t]}" for t in sorted(units) if t != motif) or ".")
    if k == 3:
        stats.update({m: units[m] for m in ("CAG", "CAA", "CAT", "CCG")})
    return stats, blocks


@lru_cache(maxsize=1)
def _transcripts():
    """Only use an annotated transcript for the same panel record and motif."""
    panel = Path(__file__).resolve().parents[1] / "catalog" / "catalog80.tsv"
    records = {}
    with panel.open(encoding="utf-8", newline="") as f:
        for item in csv.DictReader(f, delimiter="\t"):
            strand, unit = item["strand"], item["unit"]
            if strand not in ("+", "-") or item["transcript"] in ("", "."):
                continue
            if item["motif_tx"] == (rc(unit) if strand == "-" else unit):
                records[item["id"], item["gene"], unit] = strand
    return records


def _counts(words, main):
    counts = Counter(words)
    order = sorted(counts, key=lambda w: (w != main, w))
    return ",".join(f"{w}={counts[w]}" for w in order) or "."


def composition(meta, blocks, strand=None):
    """Reuse the literal segmentation. Never impose a frame on residual bases."""
    motif = meta["specified_motif"]
    k = len(motif)
    if "primary_id" in meta:
        strand = _transcripts().get((meta["primary_id"], meta["gene"], motif), strand)
    if strand not in (None, "+", "-"):
        raise ValueError("Invalid transcript strand")
    fields = {}
    reverse = strand == "-"
    if strand:
        fields.update(tx_strand=strand, specified_motif_tx=rc(motif) if reverse else motif)
    if blocks[0][0] == "OVERLAP":
        if strand:
            text = blocks[0][3]
            fields["observed_structure_tx"] = "{" + (rc(text) if reverse else text) + "}"
        return fields

    # A residual of length k+1 has one base of remainder, but no uniquely
    # phased k-mer. The two lengths together equal the legacy partial_bp.
    tokens, words, residuals = [], [], []
    for kind, _, _, text, copies in blocks:
        if kind == "RESIDUAL":
            residuals.append(text)
            tokens.append("{" + text + "}")
        else:
            chunk = ([motif] * copies if kind == "MAIN" else
                     [text[j:j+k] for j in range(0, len(text), k)])
            tokens.extend(chunk)
            words.extend(chunk)
    remainder = sum(len(text) % k for text in residuals)
    fields.update(residual_fragments=",".join(residuals) or ".",
                  unit_counts=_counts(words, motif), remainder_bp=remainder,
                  unphased_bp=sum(map(len, residuals)) - remainder)
    if strand:
        if reverse:
            tokens = ["{" + rc(t[1:-1]) + "}" if t.startswith("{") else rc(t)
                      for t in reversed(tokens)]
            words = [rc(w) for w in words]
            residuals = [rc(text) for text in reversed(residuals)]
        fields.update(observed_structure_tx=model.compact(tokens),
                      unit_counts_tx=_counts(words, fields["specified_motif_tx"]),
                      residual_fragments_tx=",".join(residuals) or ".")
    return fields


def gap_metrics(obs, length, period, distance, del_low, del_high):
    """Report observed complete-unit coverage and optimal global identities.

    Every optimal path has E edits and N+D alignment columns, so identity
    is 1-E/(N+D). Its extrema occur at the two deletion-count extrema.
    Use integer equality before rounding and do not choose a path on ties.
    """
    if not (length > 0 and 0 <= del_low <= del_high <= distance <= length):
        raise ValueError("Invalid gap model totals")
    low, high = length + del_low, length + del_high
    a, b = (low-distance)/low, (high-distance)/high
    values = dict(gap_base_identity_min=a, gap_base_identity_max=b,
                  gap_base_identity=a if low == high else ".")
    if obs["overlap"] == 0:
        covered = obs["main_copies"] * period
        if not 0 <= covered <= length:
            raise ValueError("Invalid motif coverage")
        values["gap_motif_purity"] = covered/length
    return values


def analyze(meta, raw, *, tx_strand=None):
    """Measure the primary gap in reference orientation, then annotate for display."""
    row = {k: meta[k] for k in BASE}
    row["caller_purity"] = meta.get("caller_purity", ".")
    motif = meta["specified_motif"]
    if raw is None:
        return dict(row, interval_status="NO_PRIMARY_INTERVAL"), [], []
    if (meta["strand"] not in ("+", "-") or len(raw) != int(meta["gap_bp"]) or not raw
            or int(meta["gap_end"]) - int(meta["gap_start"]) != len(raw)):
        raise ValueError("Invalid primary interval or orientation")
    if not motif or set(motif) - set("ACGT"):
        return dict(row, interval_status="UNSPECIFIED_MOTIF"), [], []
    if set(raw) - set("ACGT"):
        return dict(row, interval_status="UNCERTAIN_BASES"), [], []
    reverse = meta["strand"] == "-"
    if meta["specified_read_unit"] != (rc(motif) if reverse else motif):
        raise ValueError("Motif orientation mismatch")
    seq = rc(raw) if reverse else raw
    observations, blocks = observe(seq, motif, meta)
    row.update(observations, interval_status="MEASURED")
    row.update(composition(meta, blocks, tx_strand))
    distance, paths, truncated, low, high, d0, d1 = model.align_with_metrics(seq, motif)
    row.update(gap_metrics(row, len(seq), len(motif), distance, d0, d1))
    row.update(template_copies_min=low, template_copies_max=high)
    alternatives = [model.explain(seq, motif, ops) for ops in paths]
    status = "TRUNCATED" if truncated else "UNIQUE" if len(paths) == 1 else "MULTIPLE"
    row.update(alignment=status, edit_distance=distance,
               optimal_paths=f">{len(paths)}" if truncated else len(paths))
    if not truncated:
        for k in COUNTS:
            vals = {counts[k] for counts, _, _ in alternatives}
            row[k] = next(iter(vals)) if len(vals) == 1 else "."
    if len(paths) == 1 and not truncated:
        row["model_structure"] = alternatives[0][1]
    return row, blocks, alternatives


class Tables:
    """Shared streaming writer for native reporting and archived-report replay."""

    def __init__(self, stack, folder, *, shard=False):
        self.writers = {}
        self.counts = Counter()
        self.intervals = Counter()
        self.models = Counter()
        for name, columns in COLUMNS.items():
            if shard:
                raw = stack.enter_context((folder / shard_file(name)).open("xb"))
                gz = stack.enter_context(gzip.GzipFile(filename="", fileobj=raw, mode="wb",
                                                       mtime=0, compresslevel=3))
                stream = stack.enter_context(io.TextIOWrapper(gz, encoding="utf-8", newline=""))
            else:
                stream = stack.enter_context((folder / (name + ".tsv")).open("x", newline="", encoding="utf-8"))
            writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
            writer.writerow(columns)
            self.writers[name] = writer
            self.counts[name] = 0

    def summary(self):
        return dict(rows=dict(self.counts), intervals=dict(self.intervals), models=dict(self.models))

    def put(self, name, fields):
        if len(fields) != len(COLUMNS[name]):
            raise ValueError("Output field mismatch")
        self.writers[name].writerow(fields)
        self.counts[name] += 1

    def add(self, meta, raw, *, tx_strand=None, sequence=None, arms=None):
        row, blocks, alternatives = analyze(meta, raw, tx_strand=tx_strand or meta.get("_tx_strand"))
        if sequence is not None:
            row.update(boundary_review.assess(sequence, meta, row, arms))
        elif "_review" in meta:
            row.update(meta["_review"])
        elif row["interval_status"] == "MEASURED":
            row["structure_review"] = "NOT_ASSESSED"
        key = [meta[k] for k in KEY]
        self.intervals[row["interval_status"]] += 1
        self.put("read_structure", [row.get(k, ".") for k in COLUMNS["read_structure"]])
        for i, (kind, a, b, text, copies) in enumerate(blocks, 1):
            self.put("observed_blocks", [*key, i, kind, a, b, *coords(meta, a, b), text, copies])
        if alternatives:
            self.models[row["alignment"]] += 1
        for i, (values, text, events) in enumerate(alternatives, 1):
            prefix = [*key, row["alignment"], i]
            self.put("model_paths", [*prefix, *(values[k] for k in COUNTS), text])
            for j, (op, a, b, x, y, expected, observed) in enumerate(events, 1):
                self.put("model_events", [*prefix, j, op, a, b, *coords(meta, a, b), x, y, expected, observed])

        return row

    def primary(self, sequence, flank, entry, *, tx_strand=None, arms=None):
        """Called while the original FASTQ read and both primary records are available."""
        meta = {k: entry[k] for k in inputs.META if not k.startswith("specified_")}
        for field in ("motif", "read_unit", "runs", "count_once", "decision"):
            meta["specified_" + field] = entry["disease_" + field]
        decision = meta["specified_decision"]
        meta["specified_decision"] = {"STANDARD_SUPPORT": "PASS_STANDARD",
                                      "SHORT_SUPPORT": "PASS_SHORT"}.get(decision, decision)
        meta["specified_repeat_count"] = entry["disease_n"]
        inputs._attach(meta, flank)
        meta["caller_purity"] = flank.get("caller_purity", ".")
        raw = None
        if meta["gap_start"] != ".":
            a, b = int(meta["gap_start"]), int(meta["gap_end"])
            if not 0 <= a < b <= len(sequence):
                raise ValueError("Invalid primary interval in structure report")
            raw = sequence[a:b].upper()
        return self.add(meta, raw, tx_strand=tx_strand, sequence=sequence, arms=arms)


def shard_file(name):
    return "structure_" + name + "_LOCAL_ONLY.tsv.gz"


def write_tables(records, out, source):
    """Produce a separate local directory after successful processing of all rows."""
    out = Path(out).absolute()
    if out.exists() or out.is_symlink():
        raise FileExistsError("Use a new output directory")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        dest = Path(temp) / "structure"
        dest.mkdir(mode=0o700)
        with ExitStack() as stack:
            tables = Tables(stack, dest)
            for meta, raw in records:
                tables.add(meta, raw)
        hashes = {}
        for path in dest.glob("*.tsv"):
            with path.open("rb") as stream:
                h = hashlib.sha256()
                for chunk in iter(lambda: stream.read(1 << 20), b""):
                    h.update(chunk)
            hashes[path.name] = h.hexdigest()
        stats = dict(version=VERSION, source=source, **tables.summary(), max_paths=model.MAX_PATHS, orientation="reference_forward",
                     transcript_columns=TX, sha256=hashes, complete=True)
        (dest/"QC.json").write_text(json.dumps(stats, indent=2, sort_keys=True)+"\n", encoding="utf-8")
        if out.exists() or out.is_symlink():
            raise FileExistsError(out)
        dest.rename(out)
    return stats


def examples():
    """Designed gaps only. R001 through R005 follow the five worked examples."""
    examples = [("CAG"*100, 100, "0-300"),
                ("CAG"*49+"CAA"+"CAG"*50, 50, "150-300"),
                ("CAG"*60+"CAA"+"CAG"*20+"CAT"+"CAG"*18, 60, "0-180"),
                ("CAG"*55+"A"+"CAG"*45, 55, "0-165"),
                ("CAG"*95+"CCG"*5, 95, "0-285"),
                ("CAG"*3+"CA"+"CAG"*2, 3, "0-9"),
                ("CAGCAGG", 2, "0-6")]
    for i, (s, longest, runs) in enumerate(examples, 1):
        meta = dict.fromkeys(BASE, ".")
        meta.update(run_id="illustration", sample_id="synthetic", read_id=f"R{i:03d}",
                    evidence_id=f"e{i}", primary_id="HD_HTT", gene="HTT", strand="+",
                    specified_motif="CAG", specified_read_unit="CAG", specified_repeat_count=str(longest),
                    specified_runs=runs, gap_start="0", gap_end=str(len(s)), gap_bp=str(len(s)))
        yield meta, s


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--report", type=Path, help="Completed 0.6.1.dev1 through 0.6.1.dev10 report directory")
    group.add_argument("--demo", action="store_true", help="Run seven synthetic gaps without external data")
    parser.add_argument("--fastq", nargs="+", type=Path, help="Original shard FASTQs, in order")
    parser.add_argument("--locus", help="Primary ID or gene, e.g. HD_HTT")
    parser.add_argument("--out", type=Path, required=True, help="New private directory outside the source report")
    args = parser.parse_args()
    os.umask(0o077)
    csv.field_size_limit(max(csv.field_size_limit(), 1 << 28))
    if args.demo:
        if args.fastq or args.locus:
            parser.error("Use --demo with --out only")
        records, source = examples(), {"kind": "synthetic"}
    else:
        if not args.fastq:
            parser.error("--report requires --fastq")
        if args.out.resolve().is_relative_to(args.report.resolve()):
            parser.error("Choose an output directory outside the report")
        records = inputs.load(args.report, args.fastq, args.locus)
        source = dict(kind="primary_report", locus=args.locus,
                      qc_sha256=hashlib.sha256((args.report/"QC.json").read_bytes()).hexdigest())
    stats = write_tables(records, args.out, source)
    print(json.dumps({k: stats[k] for k in ("intervals", "models")}, sort_keys=True))


if __name__ == "__main__":
    main()
