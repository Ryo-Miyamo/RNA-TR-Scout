"""Diagnostic reference arms for a dev7 SPLICE_EDGE row.

The returned 25-mers are in increasing reference order, on both strands.
Only a logged N permits joining blocks. Keep small D bases in the reference.
The caller must check candidate placement, both scales, strand and competitors.
"""
from geometry9 import _ID, _TARGET, _decode, _OP

WIDTH = 25
MAX_DELETED = 2  # per arm or target, no more than the 25/20 edit allowance


def _parts(blocks, i, start, end):
    left, right = [], []
    need = WIDTH
    for j in range(i, -1, -1):
        a, b = blocks[j]
        if j == i:
            b = start
        if a < b:
            left.append((max(a, b-need), b))
            need -= min(b-a, need)
        if not need:
            break
    if need:
        return None
    need = WIDTH
    for j in range(i, len(blocks)):
        a, b = blocks[j]
        if j == i:
            a = end
        if a < b:
            right.append((a, min(b, a+need)))
            need -= min(b-a, need)
        if not need:
            break
    return None if need else (left[::-1], right)


def _geometry(geo, r):
    if r['block_geometry'] != 'SPLICE_EDGE' or r['terminal_side'] != 'NONE':
        return 'NOT_SPLICE_EDGE', None
    p = geo.projections.get(r['projection_id'])
    if not p or any(str(r[k]) != p[k] for k in _TARGET):
        return 'PROJECTION_MISMATCH', None
    records = geo.alignments.get(r['read_id'], {})
    a = records.get(p['best_alignment_id'])
    if not a or any(a[k] != p[k] for k in _ID) or a['chrom'] != p['target_chrom'] or (
            a['alignment_class'], a['mapq']) != (p['best_alignment_class'], p['best_mapq']):
        return 'ALIGNMENT_MISMATCH', None
    if a['is_chimeric_candidate'] != 'false' or a['sa_tag_present'] != 'false':
        return 'CHIMERIC', None
    if a['alignment_class'] != 'primary' or not 20 <= int(a['mapq']) < 255 or 'H' in a['cigar']:
        return 'ALIGNMENT', None
    length = int(p['read_length_bp'])
    blocks, q0, q1 = _decode(a, length)
    x, y = int(p['selected_block_start']), int(p['selected_block_end'])
    start, end = int(p['target_start']), int(p['target_end'])
    if (x, y) not in blocks or not x <= start < end <= y:
        return 'BLOCK_MISMATCH', None
    if len(blocks) < 2 or min(start-x, y-end) >= WIDTH:
        return 'NOT_SPLICE_EDGE', None
    parts = _parts(blocks, blocks.index((x, y)), start, end)
    if not parts:
        return 'REFERENCE_PADDING', None
    u, v = int(p['projected_target_read_start']), int(p['projected_target_read_end'])
    if not q0+WIDTH <= u < v <= q1-WIDTH:
        return 'QUERY_PADDING', None
    for other in records.values():
        if other is a or other['alignment_class'] not in ('primary', 'supplementary'):
            continue
        _, i, j = _decode(other, length)
        if i < v+WIDTH and u-WIDTH < j:
            return 'MULTIPLE_ALIGNMENT', None

    # Walk the logged CIGAR in reference orientation. A genomic span alone
    # does not prove query coverage, particularly if a D overlaps the target.
    if a['strand'] == '-':
        u, v, q0, q1 = length-v, length-u, length-q1, length-q0
    left, right = parts
    lo, hi = left[0][0], right[-1][1]
    ref, query = int(a['ref_start']), 0
    del_l = del_t = del_r = 0
    first = last = None
    for n, op in _OP.findall(a['cigar']):
        n = int(n)
        if op in 'M=X':
            if ref < end and ref+n > start:
                if first is None:
                    first = query+max(0, start-ref)
                last = query+min(n, end-ref)
            query += n
            ref += n
        elif op in 'IS':
            query += n
        elif op == 'N':
            ref += n
        elif op == 'D':
            if ref < hi and ref+n > lo:
                if n > MAX_DELETED:
                    return 'LARGE_DELETION', None
                if ref <= start < ref+n or ref < end <= ref+n:
                    return 'INCOMPLETE_TARGET', None
                del_l += max(0, min(ref+n, start)-max(ref, lo))
                del_t += max(0, min(ref+n, end)-max(ref, start))
                del_r += max(0, min(ref+n, hi)-max(ref, end))
                # Never use a completely deleted short exon fragment as a junction.
                if any(ref <= i and j <= ref+n for i, j in left+right):
                    return 'DELETED_ARM_SEGMENT', None
            ref += n
        if ref >= hi:
            break
    if max(del_l, del_t, del_r) > MAX_DELETED:
        return 'LARGE_DELETION', None
    if first is None or max(first, u) >= min(last, v):
        return 'NO_TARGET_BASES', None
    if first-q0 < WIDTH or q1-last < WIDTH:
        return 'QUERY_PADDING', None
    return 'OK', parts


def arms(geo, r, fetch):
    """Return ('OK', left25, right25), or (reason, None, None).

    fetch(chrom, start, end) returns a forward reference string, 0-based,
    half-open. Index and I/O failures propagate instead of silently losing rows.
    """
    try:
        status, parts = _geometry(geo, r)
    except (KeyError, ValueError, IndexError, TypeError):
        return 'INVALID_GEOMETRY', None, None
    if status != 'OK':
        return status, None, None
    sequences = []
    for arm in parts:
        fragments = []
        for i, j in arm:
            s = fetch(r['target_chrom'], i, j).upper()
            if len(s) != j-i:
                return 'SHORT_REFERENCE', None, None
            if set(s)-set('ACGT'):
                return 'AMBIGUOUS_REFERENCE', None, None
            fragments.append(s)
        sequences.append(''.join(fragments))
    return 'OK', sequences[0], sequences[1]
