"""Optional terminal flank search. Upstream/downstream use increasing reference coordinates.
The returned flanks are always in raw-read orientation. Never extend across an internal N.
"""
import csv
import gzip
import re
from collections import Counter, defaultdict
from pathlib import Path

if __package__:
    from . import baseinputs
else:
    import baseinputs

_OP = re.compile(r'([1-9][0-9]*)([MIDNSHP=X])')
_JOIN = dict(run_id='run_id', sample_id='sample_id', read_id='read_id', target_chrom='chrom',
             strand='strand', best_alignment_class='alignment_class', best_mapq='mapq')
_MARK = '_terminal_edge'


def _candidate(p):
    if any(p.get(k) in (None, '.', '') for k in ('selected_block_start', 'selected_block_end')):
        return 'NONE'
    left = int(p['target_start']) - int(p['selected_block_start'])
    right = int(p['selected_block_end']) - int(p['target_end'])
    if 0 <= left < 20 <= right:
        return 'UPSTREAM'
    if 0 <= right < 20 <= left:
        return 'DOWNSTREAM'
    return 'NONE'


def _assignment(path):
    # 11_projection/RUN/v0.3.3/read_target_projection.v0.3.3.tsv.gz
    path = Path(path)
    if path.parent.parent.parent.name != '11_projection':
        return None
    return (path.parent.parent.parent.parent / '11_assignment' /
            path.parent.parent.name / 'alignment_segments.tsv.gz')


def _blocks(r, stats):
    start = pos = int(r['ref_start'])
    spans = set()
    cigar = r['cigar']
    cursor = 0
    for m in _OP.finditer(cigar):
        if cursor != m.start():
            raise ValueError('Invalid assignment CIGAR')
        cursor = m.end()
        op = m[2]
        if op == 'N':
            if pos > start:
                spans.add((start, pos))
            start = pos = pos + int(m[1])
        elif op in 'MD=X':
            pos += int(m[1])
    if not cursor or cursor != len(cigar) or pos != int(r['ref_end']):
        raise ValueError('Invalid CIGAR or reference span')
    if pos > start:
        spans.add((start, pos))
    # Count per unique joined alignment. Never use the stored clip values for geometry.
    if 'softclip_left_bp' in r and 'softclip_right_bp' in r:
        left = re.match(r'(?:\d+H)?(\d+)S', cigar)
        right = re.search(r'(\d+)S(?:\d+H)?$', cigar)
        obs = r['softclip_left_bp'], r['softclip_right_bp']
        if all(v not in ('.', '', None) for v in obs):
            stored = tuple(map(int, obs))
            stats['softclip_checked'] += 1
            if min(stored) < 0:
                stats['negative_softclip'] += 1
                if r.get('alignment_class') == 'secondary':
                    stats['negative_secondary'] += 1
            if stored != tuple(int(m[1]) if m else 0 for m in (left, right)):
                stats['softclip_disagrees'] += 1
    return spans


def attach(projections, paths):
    """Join only one-sided short blocks. Missing files leave the affected rows untested.
    Checks every selected block against a CIGAR split at N. One alignment may
    serve several projections. All returned statistics are anonymous counts.
    """
    stats = Counter(assignment_files=0, missing_assignment_files=0, short_one_side=0,
                    joined_alignments=0, joined_projections=0, no_assignment=0,
                    internal_edge=0, upstream=0, downstream=0, softclip_checked=0,
                    negative_softclip=0, negative_secondary=0, softclip_disagrees=0)
    wanted = defaultdict(list)
    for key, p in projections.items():
        p[_MARK] = 'NONE'
        p['_internal_edge'] = False
        side = _candidate(p)
        if side == 'NONE':
            continue
        stats['short_one_side'] += 1
        if p.get('best_alignment_id') in (None, '', '.'):
            stats['no_assignment'] += 1
            continue
        if p.get('projection_id',key) != key:
            raise ValueError('Projection ID mismatch')
        wanted[p['best_alignment_id']].append((p, side))
    matched = set()
    eligible = []
    for path in paths:
        src = _assignment(path)
        if src is None or not src.is_file():
            stats['missing_assignment_files'] += 1
            continue
        stats['assignment_files'] += 1
        if not wanted:
            continue
        with gzip.open(src, 'rt', newline='') as stream:
            table = csv.DictReader(stream, delimiter='\t')
            fields = table.fieldnames or []
            if len(fields) != len(set(fields)) or not {'alignment_id','ref_start','ref_end','cigar'} <= set(fields):
                raise ValueError('Malformed assignment header')
            for row in table:
                key = row['alignment_id']
                if key not in wanted:
                    continue
                if key in matched or None in row or None in row.values():
                    raise ValueError('Duplicate or malformed selected alignment')
                matched.add(key)
                spans = _blocks(row, stats)
                stats['joined_alignments'] += 1
                for p, side in wanted[key]:
                    for field, column in _JOIN.items():
                        if field in p and str(p[field]) != row.get(column):
                            raise ValueError('Alignment identity mismatch: '+field)
                    a, b = int(p['selected_block_start']), int(p['selected_block_end'])
                    if (a,b) not in spans:
                        raise ValueError('Projection block is not a CIGAR block')
                    stats['joined_projections'] += 1
                    edge = (a == int(row['ref_start']) if side == 'UPSTREAM'
                            else b == int(row['ref_end']))
                    if edge:
                        eligible.append((p, side))
                        stats[side.lower()] += 1
                    else:
                        stats['internal_edge'] += 1
                        p['_internal_edge'] = True
    missing = wanted.keys() - matched
    if missing and stats['assignment_files'] and not stats['missing_assignment_files']:
        raise ValueError('Missing selected alignment in assignment tables')
    stats['no_assignment'] += sum(len(wanted[k]) for k in missing)
    for p, side in eligible:
        p[_MARK] = side
    return dict(stats)


def arms(p, stream, index):
    """Return the immediate 20-bp arms only for a verified terminal geometry."""
    side = p.get(_MARK, 'NONE')
    if side == 'NONE' or side != _candidate(p):
        return '', '', 'NONE'
    a,b = int(p['target_start']), int(p['target_end'])
    if a < 20 or b + 20 > index[p['target_chrom']][0]:
        return '', '', 'NONE'
    # A copy keeps the original selected block and projection unchanged.
    frame = dict(p, selected_block_start=a-20, selected_block_end=b+20)
    left,right,why = baseinputs.reference_flanks(frame, stream, index)
    if why != 'OK':
        return '', '', 'NONE'
    return left,right,side
