"""Annotate a genomic CIGAR N against a fixed transcript and a gene's other isoforms.

Intervals are 0-based, end-exclusive. Donor/acceptor coordinates are *cuts*
between bases, never 1-based exon coordinates. The catalog transcript gives
exon numbering only; a read need not originate from that transcript. KNOWN
means observed as one exact intron of one annotated transcript in that gene.
"""
import csv
import gzip
import re
from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, List, Set, Tuple

Interval = Tuple[int, int]
_ATTRIBUTES = re.compile(
    r'(?:^|;)[ \t]*(gene_name|gene_id|transcript_id|exon_number)[ \t]+"?([^";]+)"?'
)


def _text(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    return opener(path, "rt", encoding="utf-8")


def _read_catalog(path):
    records = {}
    with _text(path) as source:
        rows = csv.DictReader(source, delimiter="\t")
        required = {"id", "gene", "chrom", "transcript", "strand"}
        if not required.issubset(rows.fieldnames or []):
            raise ValueError("Missing catalog columns: " + str(required - set(rows.fieldnames or [])))
        for row in rows:
            key = row["id"]
            if not key or key in records or row["strand"] not in ("+", "-", "."):
                raise ValueError(f"Invalid or duplicate catalog target: {key!r}")
            records[key] = row
    return records


def _read_exons(path, wanted):
    """Collect all exons. Never make a junction across different transcripts."""
    groups = defaultdict(lambda: defaultdict(dict))
    spans = {}
    with _text(path) as source:
        for line_no, line in enumerate(source, 1):
            if line.startswith("#") or not line.strip():
                continue
            fields = line.rstrip("\r\n").split("\t")
            if len(fields) != 9:
                raise ValueError(f"Malformed GTF row {line_no}")
            chrom, _, kind, x, y, _, strand, _, attrs = fields
            if kind not in ("exon", "transcript") or chrom not in wanted:
                continue
            fields = dict(_ATTRIBUTES.findall(attrs))
            gene = fields.get("gene_name")
            if gene not in wanted[chrom]:
                continue
            gid, tid = fields.get("gene_id"), fields.get("transcript_id")
            start, end = int(x) - 1, int(y)
            if not (gid and tid and strand in ("+", "-") and 0 <= start < end):
                raise ValueError(f"Invalid GTF identifiers or coordinates on row {line_no}")
            key = gene, chrom, strand, gid
            if kind == "transcript":
                spans[key, tid] = (start, end)
                continue
            number = int(fields["exon_number"]) if "exon_number" in fields else None
            exons = groups[key][tid]
            if (start, end) in exons and exons[start, end] != number:
                raise ValueError(f"Conflicting exon numbers for {tid}")
            exons[start, end] = number

    # An omitted middle exon would otherwise create a false KNOWN junction.
    for (key, tid), (start, end) in spans.items():
        exons = groups[key][tid]
        if not exons or min(exons)[0] != start or max(exons)[1] != end:
            raise ValueError(f"Incomplete exon coverage for {tid}")
    result = {}
    for key, transcripts in groups.items():
        result[key] = {}
        for tid, numbers in transcripts.items():
            genomic = sorted(numbers)
            if any(x[1] >= y[0] for x, y in zip(genomic, genomic[1:])):
                raise ValueError(f"Overlapping or abutting exons in {tid}")
            ordered = genomic[::-1] if key[2] == "-" else genomic
            for i, interval in enumerate(ordered, 1):
                if numbers[interval] not in (None, i):
                    raise ValueError(f"Incomplete or inconsistent exon numbering in {tid}")
            result[key][tid] = ordered
    return result


def _junctions(exons, strand):
    for previous, following in zip(exons, exons[1:]):
        yield ((previous[1], following[0]) if strand == "+"
               else (previous[0], following[1]))


@dataclass
class _Model:
    exons: List[Interval]
    ref_donors: Dict[int, int]
    ref_acceptors: Dict[int, int]
    gene_span: Interval
    known: Set[Interval]
    donors: Set[int]
    acceptors: Set[int]

    @classmethod
    def build(cls, transcripts, tid, strand):
        exons = transcripts[tid]
        reference = list(_junctions(exons, strand))
        known = {pair for tx in transcripts.values() for pair in _junctions(tx, strand)}
        start = min(a for tx in transcripts.values() for a, _ in tx)
        end = max(b for tx in transcripts.values() for _, b in tx)
        return cls(
            exons,
            {d: i for i, (d, _) in enumerate(reference, 1)},
            {a: i for i, (_, a) in enumerate(reference, 2)},
            (start, end),
            known, {d for d, _ in known}, {a for _, a in known},
        )

    def classify(self, donor, acceptor):
        if (donor, acceptor) in self.known:
            return "KNOWN"
        if donor in self.donors:
            return "NEW_COMBINATION" if acceptor in self.acceptors else "NEW_ACCEPTOR"
        return "NEW_DONOR" if acceptor in self.acceptors else "NEW_BOTH"

    def label(self, number, flank_base):
        """Position of the retained base immediately adjacent to the cut."""
        if number is not None:
            return f"E{number}"
        for i, (start, end) in enumerate(self.exons, 1):
            if start <= flank_base < end:
                return f"E{i}_INTERNAL"
            if i < len(self.exons):
                a, b = self.exons[i]
                if min(b, end) <= flank_base < max(start, a):
                    return f"I{i}"
        return "OUTSIDE_REFERENCE"


class Annotation:
    """Use the catalog's exact, versioned transcript ID and its own gene ID."""

    def __init__(self, gtf_path, catalog_path):
        self.catalog = _read_catalog(catalog_path)
        wanted = defaultdict(set)
        for row in self.catalog.values():
            wanted[row["chrom"]].add(row["gene"])
        groups = _read_exons(gtf_path, wanted)
        self._models = {}
        for target, row in self.catalog.items():
            prefix = row["gene"], row["chrom"], row["strand"]
            tid = row["transcript"]
            if not tid or tid == "." or row["strand"] == ".":
                continue
            matches = [tx for key, tx in groups.items() if key[:3] == prefix and tid in tx]
            if len(matches) == 1:
                self._models[target] = _Model.build(matches[0], tid, row["strand"])

    def exons(self, target_id):
        """Return a copy of reference exons in transcription order."""
        if target_id not in self.catalog:
            raise KeyError(target_id)
        model = self._models.get(target_id)
        return list(model.exons) if model else []

    def annotate(self, target_id, chrom, left0, right0):
        """Classify one positive-length genomic N interval, irrespective of read orientation."""
        if not (isinstance(left0, int) and isinstance(right0, int) and 0 <= left0 < right0):
            raise ValueError(f"Invalid N interval [{left0}, {right0})")
        row = self.catalog[target_id]
        strand = row["strand"]
        result = dict(
            gene=row["gene"], transcript=row["transcript"], tx_strand=strand,
            donor0=".", acceptor0=".", donor_label=".", acceptor_label=".",
            reference_event="NO_REFERENCE", skipped_exons=".", annotation="UNKNOWN",
        )
        if chrom != row["chrom"]:
            result.update(reference_event="OUTSIDE", annotation="OUTSIDE")
            return result
        model = self._models.get(target_id)
        if not model:
            return result

        # The left exonic base is left0-1, the right exonic base is right0.
        donor, acceptor = (left0, right0) if strand == "+" else (right0, left0)
        donor_base, acceptor_base = ((left0 - 1, right0) if strand == "+"
                                     else (right0, left0 - 1))
        i = model.ref_donors.get(donor)
        j = model.ref_acceptors.get(acceptor)
        dl = model.label(i, donor_base)
        al = model.label(j, acceptor_base)
        result.update(donor0=str(donor), acceptor0=str(acceptor), donor_label=dl, acceptor_label=al)
        start, end = model.gene_span
        if not start < left0 < right0 < end:
            result.update(reference_event="OUTSIDE", annotation="OUTSIDE")
            return result

        result["annotation"] = model.classify(donor, acceptor)
        if "OUTSIDE_REFERENCE" in (dl, al):
            result["reference_event"] = "OUTSIDE"
        elif i is not None and j is not None and i < j:
            result["reference_event"] = "ADJACENT" if j == i + 1 else "SKIP"
            if j > i + 1:
                result["skipped_exons"] = ",".join(map(str, range(i + 1, j)))
        else:
            result["reference_event"] = "OTHER"
        return result
