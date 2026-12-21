"""Annotate legacy multi-segment events without changing any support decision.

Coordinates are zero-based, end-exclusive. parts must be in original FASTQ
orientation, not local coordinates in the caller's search window. Target bases
are supported geometrically by M, = or X only, not necessarily identical.
No MAPQ filtering. Secondary mappings are included as possible alternatives.

*_contig considers the target chromosome. An opposite pair is any two valid
alignments on opposite strands of it. *_supp_* requires at least one member
to be supplementary. The nested flags are:
  opp_span_target    both reference spans overlap the target, including N/D
  opp_paired_target  both align at least one query base to the target
  opp_shared_ref     both pair a base at the same target reference position
  opp_distinct_target additionally disjoint raw target envelopes
  opp_distinct_parts additionally disjoint original parts at a common
                     paired reference position.
The envelopes are conservative: intervening insertions are spanned, but
an insertion, clipping, deletion or reference skip alone is never a hit.
Primary insertion maxima refer to the entire read (max_i_bp) and the largest
overlap of one insertion with one original part (part_i_bp).
Bad CIGAR or inconsistent metadata are counted in bad_n. Incomplete lengths
are counted separately in partial_n. Neither contributes paired evidence.
Use aln_status to distinguish a negative observation from unavailable data.
These are review indicators, never a test for the presence of a chimera.
"""
import re

FIELDS = tuple(('aln_' + k) for k in (
    'n mapped_n bad_n partial_n has_sa has_chimera primary_max_i_bp '
    'primary_part_i_bp supp_contig opp_contig opp_supp_contig opp_span_target '
    'opp_paired_target opp_shared_ref opp_distinct_target opp_distinct_parts '
    'opp_supp_distinct_parts status'
).split())
_OP = re.compile(r'([1-9][0-9]*)([MIDNSHP=X])')


def _contig(name):
    if name in (None, '', '.', '*'):
        return ''
    value = str(name)
    if value.startswith('chr'):
        value = value[3:]
    return 'MT' if value == 'M' else value


def _positive(value):
    return str(value).lower() in ('true', 'yes', '1')


def _decode(r, flag, size, parts, left, right):
    """Return None for a plausible but truncated record."""
    strand = '-' if flag & 16 else '+'
    if r.get('strand', strand) != strand:
        raise ValueError('FLAG and strand')
    start = ref = int(r['ref_start'])
    end = int(r['ref_end'])
    if start < 0 or end <= start:
        raise ValueError('reference coordinates')
    text = r['cigar']
    raw = _OP.findall(text)
    if not raw or ''.join(n+op for n,op in raw) != text:
        raise ValueError('CIGAR format')
    ops = [(int(n),op) for n,op in raw]
    rev = bool(flag & 16)
    q = largest = within = 0
    blocks = []
    any_pair = False
    for i,(n,op) in enumerate(ops):
        if op == 'H' and i not in (0,len(ops)-1):
            raise ValueError('internal hard clip')
        if op == 'S' and not (i in (0,len(ops)-1) or
                               (i == 1 and ops[0][1] == 'H') or
                               (i == len(ops)-2 and ops[-1][1] == 'H')):
            raise ValueError('internal soft clip')
        if op in 'M=X':
            any_pair = True
            a,b = max(ref,left), min(ref+n,right)
            if a < b:
                lo,hi = q+a-ref, q+b-ref
                if rev:
                    lo,hi = size-hi,size-lo
                blocks.append((a,b,lo,hi))
        if op == 'I':
            largest = max(largest,n)
            lo,hi = (size-q-n,size-q) if rev else (q,q+n)
            for x,y in parts:
                within = max(within,min(y,hi)-max(x,lo))
        if op in 'MIS=XH':
            q += n
        if op in 'MDN=X':
            ref += n
    if not any_pair:
        raise ValueError('no paired sequence')
    if ref != end or q != size:
        return None
    env = (min(t[2] for t in blocks),max(t[3] for t in blocks)) if blocks else None
    paired_parts = []
    for a,b,lo,hi in blocks:
        for j,(x,y) in enumerate(parts):
            u,v = max(x,lo),min(y,hi)
            if u >= v:
                continue
            if rev:
                paired_parts.append((a+hi-v,a+hi-u,j))
            else:
                paired_parts.append((a+u-lo,a+v-lo,j))
    return (largest,within,start < right and left < end,blocks,env,paired_parts)


def analyze(seq_len: int, parts: list[tuple[int,int]], alignments: list[dict],
            chrom: str, target_start: int, target_end: int) -> dict:
    """Return fixed-width fields even when geometry cannot be checked."""
    out = dict.fromkeys(FIELDS,0)
    rows = alignments or ()
    out['aln_n'] = len(rows)
    out['aln_status'] = 'UNCHECKED' if rows else 'NO_ALIGNMENT'
    if not rows:
        return out
    try:
        size = int(seq_len)
    except (TypeError,ValueError,OverflowError):
        size = 0
    name = _contig(chrom)
    try:
        left,right = int(target_start),int(target_end)
        if not (0 <= left < right) or not name:
            left = right = 0
    except (TypeError,ValueError,OverflowError):
        left = right = 0
    try:
        ranges = sorted((int(x),int(y)) for x,y in parts)
        if any(not 0 <= a < b <= size for a,b in ranges):
            ranges = []
    except (TypeError,ValueError,OverflowError):
        ranges = []
    groups = {False:[],True:[]}
    usable = primary = 0
    for r in rows:
        try:
            if _positive(r.get('sa_tag_present')):
                out['aln_has_sa'] = 1
            if _positive(r.get('is_chimeric_candidate')):
                out['aln_has_chimera'] = 1
            flag = int(r['sam_flag'])
            if not 0 <= flag <= 65535:
                raise ValueError('sam_flag')
            if flag & 4:
                continue
            out['aln_mapped_n'] += 1
            contig = _contig(r['chrom'])
            if not contig:
                raise ValueError('contig')
            record = _decode(r,flag,size,ranges,left,right)
        except (KeyError,AttributeError,TypeError,ValueError,OverflowError):
            out['aln_bad_n'] += 1
            continue
        if record is None:
            out['aln_partial_n'] += 1
            continue
        usable += 1
        largest,within,span,blocks,env,paired_parts = record
        if not flag & 0x900:
            primary += 1
            out['aln_primary_max_i_bp'] = max(out['aln_primary_max_i_bp'],largest)
            out['aln_primary_part_i_bp'] = max(out['aln_primary_part_i_bp'],within)
        if contig != name:
            continue
        supp = bool(flag & 2048)
        if supp:
            out['aln_supp_contig'] = 1
        groups[bool(flag & 16)].append((supp,span,blocks,env,paired_parts))
    if not usable:
        if not out['aln_bad_n'] and not out['aln_mapped_n']:
            out['aln_status'] = 'NO_ALIGNMENT'
        return out
    complete = (not out['aln_bad_n'] and not out['aln_partial_n'] and
                right > left and ranges and primary == 1)
    out['aln_status'] = 'OK' if complete else 'PARTIAL'
    for sa,span_a,aa,ea,pa in groups[False]:
        for sb,span_b,bb,eb,pb in groups[True]:
            out['aln_opp_contig'] = 1
            if sa or sb:
                out['aln_opp_supp_contig'] = 1
            if not (span_a and span_b):
                continue
            out['aln_opp_span_target'] = 1
            if not (ea and eb):
                continue
            out['aln_opp_paired_target'] = 1
            if not any(x < v and u < y for x,y,_,_ in aa for u,v,_,_ in bb):
                continue
            out['aln_opp_shared_ref'] = 1
            if ea[0] < eb[1] and eb[0] < ea[1]:
                continue
            out['aln_opp_distinct_target'] = 1
            # Some legacy caller segments overlap. Keep such events but
            # do not use two overlapping parts to establish distinct legs.
            if any((ranges[i][1] <= ranges[j][0] or ranges[j][1] <= ranges[i][0])
                   and x < v and u < y for x,y,i in pa for u,v,j in pb):
                out['aln_opp_distinct_parts'] = 1
                if sa or sb:
                    out['aln_opp_supp_distinct_parts'] = 1
    return out
