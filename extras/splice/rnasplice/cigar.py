"""Decode one RNA-TR-Scout alignment_segments row in genomic order.

All interval coordinates are zero-based, end-exclusive. Strand reversal is
the annotation layer's responsibility. M can contain mismatches, so anchor
length measures contiguous M/= support and does not validate sequence identity.
"""

import re


_OP = re.compile(r"([1-9][0-9]*)([MIDNSHP=X])")
_UINT = re.compile(r"[0-9]+")
_MISSING = (None, "", ".", "*")


def _number(row, field):
    s = str(row.get(field))
    if not _UINT.fullmatch(s):
        raise ValueError(f"Invalid or missing {field}")
    return int(s)


def _qc(row, min_mapq):
    flags = []
    category = str(row.get("alignment_class", "")).lower()
    incomplete = category in ("", ".", "*", "none")
    if not incomplete and category not in ("primary", "secondary", "supplementary"):
        raise ValueError("Unknown or unmapped alignment class")
    if row.get("sam_flag") in _MISSING:
        incomplete = True
    else:
        sam = _number(row, "sam_flag")
        if sam > 65535 or sam & 4:
            raise ValueError("Invalid or unmapped SAM flag")
        actual = ("secondary" if sam & 256 else
                  "supplementary" if sam & 2048 else "primary")
        if not incomplete and category != actual:
            raise ValueError("SAM flag conflicts with alignment class")
        category = actual
        if row.get("strand") not in _MISSING and row["strand"] != ("-" if sam & 16 else "+"):
            raise ValueError("SAM flag conflicts with alignment strand")
        if sam & 512:
            flags.append("SAM_QC_FAIL")
        if sam & 1024:
            flags.append("DUPLICATE")
    if category in ("secondary", "supplementary"):
        flags.append("NON_PRIMARY")
    mapq = 255 if row.get("mapq") in _MISSING else _number(row, "mapq")
    if mapq > 255:
        raise ValueError("Invalid MAPQ")
    if mapq == 255:
        flags.append("MAPQ_UNKNOWN")
    elif mapq < min_mapq:
        flags.append("LOW_MAPQ")
    for name, label in (("sa_tag_present", "SA_TAG"),
                        ("is_chimeric_candidate", "CHIMERIC")):
        if row.get(name) in _MISSING:
            incomplete = True
            continue
        value = str(row[name]).lower()
        if value in ("true", "1"):
            flags.append(label)
        elif value not in ("false", "0"):
            raise ValueError(f"Invalid {name}")
    if "qc_status" in row and row["qc_status"] != "PASS":
        flags.append("UPSTREAM_QC")
    if incomplete:
        flags.append("INCOMPLETE_QC")
    return flags


def _anchor(ops, index, step):
    n = 0
    while 0 <= index < len(ops) and ops[index][1] in "M=":
        n += ops[index][0]
        index += step
    return n


def parse_segment(row: dict, min_anchor: int = 8, min_mapq: int = 20) -> tuple:
    """Return (junctions, segment_flags), retaining all flagged evidence.

    Only CIGAR N emits a junction. Short-anchor flags apply individually.
    Missing quality metadata never earns an unqualified pass. Invalid syntax,
    inconsistent spans and gaps without aligned blocks raise ValueError.
    """
    if type(min_anchor) is not int or min_anchor < 1:
        raise ValueError("min_anchor must be a positive integer")
    if type(min_mapq) is not int or not 0 <= min_mapq <= 254:
        raise ValueError("min_mapq must be an integer from 0 to 254")
    flags = _qc(row, min_mapq)
    start, end = _number(row, "ref_start"), _number(row, "ref_end")
    cigar = row.get("cigar")
    parts = _OP.findall(cigar) if isinstance(cigar, str) else []
    if not parts or "".join(n + op for n, op in parts) != cigar:
        raise ValueError("Malformed CIGAR")
    ops = [(int(n), op) for n, op in parts]
    # H is outermost. S may abut H at the ends. Ignore historical clip totals.
    lo = int(ops[0][1] == "H")
    hi = len(ops) - int(ops[-1][1] == "H")
    if lo < hi and ops[lo][1] == "S":
        lo += 1
    if lo < hi and ops[hi - 1][1] == "S":
        hi -= 1
    junctions = []
    pos = start
    paired = False
    query = skipped = inserted = deleted = 0
    for i in range(lo, hi):
        n, op = ops[i]
        if op in "SH":
            raise ValueError("Misplaced clipping operation")
        if op in "M=X":
            paired = True
            query += n
            pos += n
        elif op == "I":
            query += n
            inserted += n
        elif op == "D":
            deleted += n
            pos += n
        elif op == "N":
            if not paired:
                raise ValueError("Missing aligned bases before N")
            left = _anchor(ops, i - 1, -1)
            right = _anchor(ops, i + 1, 1)
            local = []
            if left < min_anchor:
                local.append("SHORT_LEFT_ANCHOR")
            if right < min_anchor:
                local.append("SHORT_RIGHT_ANCHOR")
            junctions.append(dict(left0=pos, right0=pos + n, left_anchor=left,
                                  right_anchor=right, flags=local))
            skipped += n
            pos += n
            paired = False
        # P consumes neither reference nor query.
    if not paired or pos != end:
        raise ValueError("Missing aligned block or inconsistent reference span")
    expected = dict(reference_span_bp=end - start, aligned_query_bp=query,
                    splice_junction_count=len(junctions), intron_bases=skipped,
                    insertion_bases=inserted, deletion_bases=deleted)
    for key, count in expected.items():
        if row.get(key) not in _MISSING and _number(row, key) != count:
            raise ValueError(f"CIGAR conflicts with {key}")
    if row.get("query_start") not in _MISSING and row.get("query_end") not in _MISSING:
        if _number(row, "query_end") - _number(row, "query_start") != query:
            raise ValueError("CIGAR conflicts with query span")
    return junctions, flags
