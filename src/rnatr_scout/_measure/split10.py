"""Annotate split alignment geometry only. Never change a support decision.

The query interval is half-open in raw FASTQ orientation. Overlap refers to
the union of other primary/supplementary query spans (secondary hits ignored).
Flanks are the available 20 bases on either side. Orientation and reference
summarize segments hitting that window, or all others if none hit. Reference
overlap uses N-split blocks including deletions, not evidence of aligned bases.
Collinear means same strand and target-overlapping block, not proof of origin.
"""
from geometry9 import _decode, _TARGET

FIELDS = ('split_class', 'split_overlap', 'split_orientation', 'split_reference', 'split_records')


def _result(label, overlap='UNKNOWN', orientation='UNKNOWN', reference='UNKNOWN', records='UNKNOWN'):
    return dict(zip(FIELDS, (label, overlap, orientation, reference, records)))


def _consensus(values):
    unique = set(values)
    if len(unique) == 1:
        return next(iter(unique))
    return 'MIXED' if unique else 'NONE'


def classify(geo, r, s, start, end):
    """Return categorical diagnostics. None, None denotes unavailable query bounds."""
    try:
        return _classify(geo, r, len(s), start, end)
    except (KeyError, TypeError, ValueError, IndexError):
        return _result('INVALID_GEOMETRY')


def _classify(geo, r, length, x, y):
    p = geo.projections.get(r['projection_id'])
    if not p:
        return _result('MISSING_PROJECTION')
    if int(p['read_length_bp']) != length or any(str(r[k]) != p[k] for k in _TARGET):
        return _result('PROJECTION_MISMATCH')
    segments = geo.alignments.get(r['read_id'], {})
    best = segments.get(p['best_alignment_id'])
    if not best:
        return _result('MISSING_ALIGNMENT')
    if (best['chrom'], best['strand'], best['alignment_class'], best['mapq']) != (
            p['target_chrom'], p['strand'], p['best_alignment_class'], p['best_mapq']):
        return _result('ALIGNMENT_MISMATCH')
    lo, hi = int(p['target_start']), int(p['target_end'])
    if not 0 <= lo < hi:
        return _result('INVALID_TARGET')
    bounded = x is not None or y is not None
    if bounded and not (type(x) is int and type(y) is int and 0 <= x < y <= length):
        return _result('INVALID_INTERVAL')
    tagged = False
    flagged = False
    primaries = 0
    others = []
    for a in segments.values():
        if any(a[k] != p[k] for k in ('read_id', 'sample_id', 'run_id')):
            return _result('ALIGNMENT_MISMATCH')
        if a['alignment_class'] == 'secondary':
            if a is best:
                return _result('SECONDARY_SELECTED')
            continue
        if any(a[k] not in ('true','false') for k in ('sa_tag_present','is_chimeric_candidate')):
            return _result('INVALID_FLAGS')
        blocks, i, j = _decode(a, length)
        primaries += int(a['alignment_class'] == 'primary')
        tagged |= a['sa_tag_present'] == 'true'
        flagged |= a['is_chimeric_candidate'] == 'true'
        if a is best:
            continue
        same = a['strand'] == best['strand']
        local = a['chrom'] == p['target_chrom'] and any(l < hi and lo < h for l, h in blocks)
        repeat = bounded and i < y and x < j
        flank = bounded and ((i < x and j > x-20) or (i < y+20 and j > y))
        others.append((same, local, repeat, flank))
    if not others:
        if not primaries:
            return _result('MISSING_PRIMARY', records='SUPPLEMENTARY_ONLY')
        if tagged:
            return _result('SA_ONLY', records='SA_ONLY')
        if flagged:
            return _result('FLAG_ONLY', records='FLAG_ONLY')
        return _result('NO_SA', 'NONE', 'NONE', 'NONE', 'PRIMARY_ONLY')
    records = 'SA_AND_SEGMENTS' if tagged else 'SEGMENTS_NO_SA'
    if primaries != 1:
        records = 'MULTIPLE_PRIMARY' if primaries else 'MISSING_PRIMARY'
    hits = [t for t in others if t[2] or t[3]]
    orient = _consensus('SAME' if t[0] else 'OPPOSITE' for t in hits or others)
    ref = _consensus('TARGET' if t[1] else 'OTHER' for t in hits or others)
    repeat = any(t[2] for t in hits)
    flank = any(t[3] for t in hits)
    overlap = ('UNKNOWN' if not bounded else 'REPEAT_AND_FLANK' if repeat and flank else
               'REPEAT_ONLY' if repeat else 'FLANK_ONLY' if flank else 'NONE')
    if primaries != 1:
        label = records
    elif not bounded:
        label = 'NO_INTERVAL'
    elif not hits:
        label = 'ELSEWHERE'
    elif any(t[3] and not (t[0] and t[1]) for t in hits):
        label = 'FLANK_CONFLICT'
    elif all(t[0] and t[1] for t in hits):
        label = 'SAME_LOCUS_COLLINEAR'
    elif flank:
        label = 'COLLINEAR_FLANK_OTHER_REPEAT'
    else:
        label = 'REPEAT_ONLY'
    return _result(label, overlap, orient, ref, records)
