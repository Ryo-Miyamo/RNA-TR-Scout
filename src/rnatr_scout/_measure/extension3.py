"""Review-only evidence from insertions just outside a projected repeat.

Report raw-read coordinates, zero-based and half-open. Never edit the projection,
the measured gap or a count. An insertion length is a limit on the proposed
extension, not a claim that all inserted bases belong to the repeat.
"""
import re


FIELDS = ("extension_status", "extension_reason", "left_insertion_bp", "right_insertion_bp",
          "candidate_start", "candidate_end", "extension_count_once")
_ID = ("run_id", "sample_id", "read_id", "strand")
_KEY = _ID + ("projection_id", "target_source", "target_region_id", "target_chrom",
              "target_start", "target_end", "best_alignment_class", "best_mapq",
              "projected_target_read_start", "projected_target_read_end")
_OP = re.compile(r"([1-9][0-9]*)([MIDNSHP=X])")
_DNA = re.compile("[ACGT]+")
_NEAR = 3  # Reference bases outside either boundary, excluding the boundary itself.


def _result(status, reason, left=".", right=".", start=".", end="."):
    return dict(zip(FIELDS, (status, reason, left, right, start, end, 0), strict=True))


def _evidence(seq, unit, start, edge, stop):
    """Test one side, oriented from outside toward the projected core."""
    k = len(unit)
    copies = (edge - start + k - 1) // k  # A unit straddling the edge counts once.
    if copies < 3:
        return "SHORT_INSERTION"
    # The entire added span, any partial unit at the projection edge, and
    # two complete units inside the projection must share a single phase.
    end = start + (copies + 2) * k
    if end > stop:
        return "SHORT_CORE"
    if seq[start:end] != unit * (copies + 2):
        return "NO_EXACT_CONTINUATION"
    return None


def _inspect(seq, unit, r, p, a):
    if not seq or not unit or not _DNA.fullmatch(unit):
        return _result("UNDETERMINED", "MISSING_SEQUENCE_OR_UNIT")
    if any(str(r[k]) in ("", ".", "None") or str(r[k]) != str(p[k]) for k in _KEY):
        return _result("UNDETERMINED", "PROJECTION_MISMATCH")
    if (any(a[k] != p[k] for k in _ID) or a["chrom"] != p["target_chrom"]
            or a["alignment_id"] != p["best_alignment_id"] or a["alignment_id"] in (None, ".", "")
            or a["alignment_class"] != p["best_alignment_class"] or int(a["mapq"]) != int(p["best_mapq"])):
        return _result("UNDETERMINED", "ALIGNMENT_MISMATCH")
    n = len(seq)
    x, y = int(p["projected_target_read_start"]), int(p["projected_target_read_end"])
    lo, hi = int(p["target_start"]), int(p["target_end"])
    block = int(p["selected_block_start"]), int(p["selected_block_end"])
    flag = int(a["sam_flag"])
    if (n != int(p["read_length_bp"]) or not 0 <= x < y <= n or not 0 <= lo < hi
            or a["strand"] != ("-" if flag & 16 else "+")):
        return _result("UNDETERMINED", "INVALID_GEOMETRY")
    if (flag & (4 | 256 | 512 | 1024 | 2048) or a["alignment_class"] != "primary"
            or not 20 <= int(a["mapq"]) < 255 or a["sa_tag_present"] != "false"
            or a["is_chimeric_candidate"] != "false"):
        return _result("UNSUPPORTED", "ALIGNMENT_QUALITY")
    cigar = a["cigar"]
    ops = _OP.findall(cigar)
    if not ops or "".join(size+op for size, op in ops) != cigar:
        return _result("UNDETERMINED", "INVALID_CIGAR")
    if any(op in "HSP" for _, op in ops):
        return _result("UNSUPPORTED", "CLIPPED_OR_PADDED")

    # Reconstruct the projection independently in SAM orientation. Insertions
    # exactly on either boundary are already included by the projection step.
    pos = block_start = int(a["ref_start"])
    query = before = after = 0
    projected = []
    blocks = []
    for size, op in ops:
        length = int(size)
        if op in "M=X":
            i, j = max(pos, lo), min(pos + length, hi)
            if i < j:
                projected.append((query + i - pos, query + j - pos))
        elif op == "I":
            if lo <= pos <= hi:
                projected.append((query, query + length))
            elif lo - _NEAR <= pos < lo:
                before += length
            elif hi < pos <= hi + _NEAR:
                after += length
        elif op in "DN":
            if pos < hi + _NEAR and pos + length > lo - _NEAR:
                return _result("UNSUPPORTED", "SPLICE_EDGE" if op == "N" else "LOCAL_DELETION")
            if op == "N":
                if pos <= block_start:
                    return _result("UNDETERMINED", "INVALID_CIGAR")
                blocks.append((block_start, pos))
                block_start = pos + length
        if op in "M=XDN":
            pos += length
        if op in "M=XI":
            query += length
    blocks.append((block_start, pos))
    if (query != n or pos != int(a["ref_end"]) or pos <= block_start or int(a["ref_start"]) < 0
            or block not in blocks or not projected):
        return _result("UNDETERMINED", "INVALID_GEOMETRY")
    if not (block[0] < lo - _NEAR and hi + _NEAR < block[1]):
        return _result("UNSUPPORTED", "BLOCK_EDGE")
    u, v = projected[0][0], projected[-1][1]
    if flag & 16:
        u, v = n - v, n - u
        before, after = after, before
    if (x, y) != (u, v) or x < before or y + after > n:
        return _result("UNDETERMINED", "PROJECTION_MISMATCH")
    if not (before or after):
        return _result("NO_INSERTION", "NO_NEARBY_INSERTION", 0, 0)

    start, end = x - before, y + after
    if not _DNA.fullmatch(seq, start, end):
        return _result("UNDETERMINED", "UNCERTAIN_BASES", before, after)
    reason = _evidence(seq, unit, start, x, y) if before else None
    if not reason and after:
        reason = _evidence(seq[x:end][::-1], unit[::-1], 0, after, end - x)
    if reason:
        status = "UNDETERMINED" if reason == "SHORT_CORE" else "UNSUPPORTED"
        return _result(status, reason, before, after)
    more = ((before and seq.endswith(unit, 0, start)) or (after and seq.startswith(unit, end)))
    reason = "CONTINUES_BEYOND_LIMIT" if more else "EXACT_CONTINUATION"
    return _result("CANDIDATE", reason, before, after, start, end)


def evaluate(seq, unit, row, projection, alignment):
    """Check a selected alignment. Supply the unit in original FASTQ orientation."""
    try:
        return _inspect(seq.upper(), unit.upper(), row, projection, alignment)
    except (AttributeError, KeyError, TypeError, ValueError, IndexError, OverflowError):
        return _result("UNDETERMINED", "INCOMPLETE_INPUT")


def assess(seq, unit, row, geometry):
    """Resolve the selected alignment through the existing Geometry index."""
    try:
        p = geometry.projections[row["projection_id"]]
        records = geometry.alignments.get(row["read_id"], {})
        a = records[p["best_alignment_id"]]
        if any(v is not a and v["alignment_class"] in ("primary", "supplementary")
               for v in records.values()):
            return _result("UNSUPPORTED", "MULTIPLE_ALIGNMENTS")
    except (AttributeError, KeyError, TypeError):
        return _result("UNDETERMINED", "MISSING_GEOMETRY")
    return evaluate(seq, unit, row, p, a)
