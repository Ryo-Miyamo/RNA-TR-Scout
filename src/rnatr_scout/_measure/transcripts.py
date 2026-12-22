"""Resolve display strands from annotated exons, independent of read alignment."""
from bisect import bisect_right
from collections import defaultdict
from functools import lru_cache
import gzip
import json
from pathlib import Path

# Pinned files from config/resources/standard_v0.1.1/validated_profile.json.
FASTA_SHA = "e49b92b3e4f321bf254c042f25b726d9931c4d74c7523e8b6bb530e63b0cfd4b"
GTF = "gencode.v50.primary_assembly.annotation.gtf.gz"
GTF_SHA = "89bbad69a8c89fee5fadec0a2f14a098752d27a4ef7f24e4de9bac681e1b18f4"
BED = "gencode.v50.multi_exon_transcripts.bed12"
BED_SHA = "34b5a798c2f9bba3b42592e6d2c6599dc77597ff4e8e8f073c4d20fe012a6d5c"


def format_of(path):
    suffix = path.name.lower().removesuffix(".gz").split(".")[-1]
    if suffix not in ("gtf", "bed", "bed12"):
        raise ValueError("Expected a .gtf, .bed or .bed12 transcript annotation, optionally gzipped")
    return "GTF" if suffix == "gtf" else "BED12"


def standard_files(fasta):
    """A full GTF includes single-exon transcripts. The mapping BED12 does not."""
    return [(fasta.parent / GTF, GTF_SHA),
            (Path.home() / ".cache" / "rnatr-scout" / "gencode_v50" / GTF, GTF_SHA),
            (fasta.parent / "junctions" / BED, BED_SHA)]


def _exons(path):
    kind = format_of(path)
    with (gzip.open if path.name.lower().endswith(".gz") else open)(path, "rt", encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            if not line.strip() or line.startswith(("#", "track ", "browser ")):
                continue
            fields = line.rstrip("\r\n").split("\t")
            try:
                if kind == "GTF":
                    if len(fields) != 9:
                        raise ValueError
                    if fields[2] != "exon":
                        continue
                    strand = fields[6]
                    blocks = [(int(fields[3])-1, int(fields[4]))]
                else:
                    if len(fields) < 12:
                        raise ValueError
                    left, right = int(fields[1]), int(fields[2])
                    strand = fields[5]
                    sizes, starts = [list(map(int, part.rstrip(",").split(","))) for part in fields[10:12]]
                    if not (len(sizes) == len(starts) == int(fields[9]) > 0):
                        raise ValueError
                    blocks = [(left+a, left+a+n) for a, n in zip(starts, sizes)]
                    if left < 0 or any(a < left or b > right for a, b in blocks):
                        raise ValueError
                if strand not in ("+", "-", ".") or not fields[0]:
                    raise ValueError
                for a, b in blocks:
                    if not 0 <= a < b:
                        raise ValueError
                    if strand != ".":
                        yield fields[0], strand, a, b
            except ValueError as exc:
                raise ValueError(f"Invalid {kind} annotation at line {line_no}") from exc


def prepare(path, dest):
    """Index once per report. Keep only exons extending the prior maximum end."""
    starts = defaultdict(dict)
    for chrom, strand, a, b in _exons(path):
        bucket = starts[chrom, strand]
        if b > bucket.get(a, 0):
            bucket[a] = b
    if not starts:
        raise ValueError("No stranded exons in transcript annotation")
    index = {}
    for (chrom, strand), sizes in starts.items():
        left, right = [], []
        for a in sorted(sizes):
            if not right or sizes[a] > right[-1]:
                left.append(a)
                right.append(sizes[a])
        index.setdefault(chrom, {})[strand] = (left, right)
    with dest.open("x", encoding="utf-8") as out:
        json.dump(index, out, sort_keys=True, separators=(",", ":"))


class Exons:
    def __init__(self, path):
        with Path(path).open(encoding="utf-8") as f:
            self.index = json.load(f)

    def strand(self, chrom, start, stop):
        """A single exon must span the entire locus. Never stitch adjacent exons."""
        if not 0 <= start < stop:
            raise ValueError("Invalid target coordinates")
        hit = None
        for strand, (left, right) in self.index.get(chrom, {}).items():
            j = bisect_right(left, start)-1
            if j >= 0 and right[j] >= stop:
                if hit is not None:
                    return None, "CONFLICT"
                hit = strand
        return (hit, "EXON") if hit else (None, "NO_EXON")


@lru_cache(maxsize=1)
def _panel_strands():
    if __package__:
        from .repeat_structure.structure import _transcripts
    else:
        from repeat_structure.structure import _transcripts
    return {key[0]: value for key, value in _transcripts().items()}


def resolve(row, exons):
    # The panel join previously required the registered source, ID and coordinates.
    role = row["catalog_role"]
    if role in ("IDENTICAL", "NESTED", "COVERS", "REFERENCE", "PRIMARY"):
        strand = _panel_strands().get(row.get("catalog_base"))
        if strand:
            return strand, "PANEL" if role in ("REFERENCE", "PRIMARY") else "PANEL_ALTERNATE"
    if role == "COORDINATE_MISMATCH":
        return None, "COORDINATE_MISMATCH"
    if exons is None:
        return None, "NO_ANNOTATION"
    return exons.strand(row["target_chrom"], int(row["target_start"]), int(row["target_end"]))
