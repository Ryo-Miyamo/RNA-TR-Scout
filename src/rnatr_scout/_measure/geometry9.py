"""Independent read geometry checks on verified compact dev7 tables.

Checks reference blocks and terminal padding without consulting saved soft-clip
totals. Raw read intervals are half-open, including hard-clipped bases in the
original read coordinate system. This is a veto only, never evidence of support.
"""
from collections import defaultdict
from pathlib import Path
import csv
import gzip
import re

_ID = 'run_id sample_id read_id strand'.split()
_TARGET = _ID + ('target_source target_region_id target_chrom target_start target_end '
                 'projected_target_read_start projected_target_read_end best_alignment_class best_mapq').split()
_P = _TARGET + 'projection_id read_length_bp best_alignment_id selected_block_start selected_block_end'.split()
_A = _ID + ('alignment_id alignment_class chrom ref_start ref_end mapq sam_flag cigar '
            'sa_tag_present is_chimeric_candidate').split()
_OP = re.compile(r'([1-9][0-9]*)([MIDNSHP=X])')


def _selected(path, fields, wanted):
    with gzip.open(path, 'rt', encoding='utf-8', newline='') as f:
        rows = csv.reader(f, delimiter='\t')
        keys = next(rows, [])
        if len(set(keys)) != len(keys) or set(fields) - set(keys):
            raise ValueError('Incompatible geometry header')
        i = keys.index('read_id')
        cols = [keys.index(k) for k in fields]
        for row in rows:
            if len(row) != len(keys):
                raise ValueError('Malformed geometry record')
            if row[i] in wanted:
                yield dict(zip(fields, (row[j] for j in cols)))


def _decode(a, length):
    cigar = a['cigar']
    parts = _OP.findall(cigar)
    if not parts or ''.join(n+op for n, op in parts) != cigar:
        raise ValueError('Invalid CIGAR')
    ops = [(int(n), op) for n, op in parts]
    flag = int(a['sam_flag'])
    if flag & 4 or a['strand'] != ('-' if flag & 16 else '+'):
        raise ValueError('Mapping flags')
    expected = 'secondary' if flag & 256 else 'supplementary' if flag & 2048 else 'primary'
    if expected != a['alignment_class']:
        raise ValueError('Mapping class')
    if sum(n for n, op in ops if op in 'MISH=X') != length:
        raise ValueError('Missing read bases')
    clips = []
    for side in (ops, ops[::-1]):
        width = 0
        for n, op in side:
            if op not in 'SH':
                break
            width += n
        clips.append(width)
    if a['strand'] == '-':
        clips.reverse()
    if sum(clips) >= length:
        raise ValueError('No aligned bases')
    pos = start = int(a['ref_start'])
    blocks = []
    if start < 0:
        raise ValueError('Invalid reference start')
    for i, (n, op) in enumerate(ops):
        if op == 'H' and i not in (0, len(ops)-1):
            raise ValueError('Internal hard clip')
        if op == 'S' and not (i in (0, len(ops)-1) or
                i == 1 and ops[0][1] == 'H' or i == len(ops)-2 and ops[-1][1] == 'H'):
            raise ValueError('Internal soft clip')
        if op == 'N':
            if pos <= start:
                raise ValueError('Empty block')
            blocks.append((start, pos))
            start = pos = pos+n
        elif op in 'MD=X':
            pos += n
    if pos != int(a['ref_end']) or pos <= start:
        raise ValueError('Invalid reference span')
    blocks.append((start, pos))
    return blocks, clips[0], length-clips[1]


class Geometry:
    def __init__(self, root, read_ids):
        self.projections = {}
        self.alignments = defaultdict(dict)
        wanted = set(read_ids)
        if not wanted:
            return
        shards = list(root) if isinstance(root,(tuple,list)) else sorted((Path(root)/'upstream').glob('shard_*'))
        if not shards:
            raise ValueError('Missing compact shards')
        owners = {}
        for shard in shards:
            files = list(shard.glob('11_projection/*/v0.3.3/read_target_projection.v0.3.3.tsv.gz'))
            if len(files) != 1:
                raise ValueError('Missing or ambiguous projection table')
            path = files[0]
            source = shard/'11_assignment'/path.parent.parent.name/'alignment_segments.tsv.gz'
            for file, fields, key in ((path, _P, 'projection_id'), (source, _A, 'alignment_id')):
                for rec in _selected(file, fields, wanted):
                    rid = rec['read_id']
                    if owners.setdefault(rid, shard) != shard:
                        raise ValueError('Read split across shards')
                    dest = self.projections if key == 'projection_id' else self.alignments[rid]
                    if rec[key] in dest or rec[key] in ('', '.'):
                        raise ValueError('Duplicate or missing geometry key')
                    dest[rec[key]] = rec

    def check(self, r, seq):
        try:
            return self._check(r, len(seq))
        except (TypeError, KeyError, ValueError, IndexError):
            return 'INVALID_GEOMETRY'

    def _check(self, r, length):
        p = self.projections.get(r['projection_id'])
        if not p or int(p['read_length_bp']) != length or any(str(r[k]) != p[k] for k in _TARGET):
            return 'PROJECTION_MISMATCH'
        segments = self.alignments.get(r['read_id'], {})
        a = segments.get(p['best_alignment_id'])
        if not a or any(a[k] != p[k] for k in _ID) or a['chrom'] != p['target_chrom'] or (
                a['alignment_class'], a['mapq']) != (p['best_alignment_class'], p['best_mapq']):
            return 'ALIGNMENT_MISMATCH'
        blocks, q0, q1 = _decode(a, length)
        x, y = int(p['selected_block_start']), int(p['selected_block_end'])
        l, h = int(p['target_start']), int(p['target_end'])
        if (x, y) not in blocks or not x <= l < h <= y:
            return 'BLOCK_MISMATCH'
        side = r['terminal_side']
        if side == 'UPSTREAM':
            if x != blocks[0][0]:
                return 'INTERNAL_SPLICE'
            near, far = l-x, y-h
        elif side == 'DOWNSTREAM':
            if y != blocks[-1][1]:
                return 'INTERNAL_SPLICE'
            near, far = y-h, l-x
        elif side == 'NONE':
            near, far = min(l-x,y-h),max(l-x,y-h)
        else:
            return 'TERMINAL_SIDE'
        if a['is_chimeric_candidate'] != 'false' or a['sa_tag_present'] != 'false':
            return 'CHIMERIC'
        if a['alignment_class'] != 'primary' or not 20 <= int(a['mapq']) < 255 or 'H' in a['cigar']:
            return 'ALIGNMENT'
        if min(near, far) < 20:
            return 'REFERENCE_PADDING'
        start, end = int(r['gap_start']), int(r['gap_end'])
        u, v = int(p['projected_target_read_start']), int(p['projected_target_read_end'])
        if not (0 <= start < end <= length and 0 <= u < v <= length and
                max(start,u,q0) < min(end,v,q1)):
            return 'QUERY_SPAN'
        for other in segments.values():
            if other is a or other['alignment_class'] not in ('primary','supplementary'):
                continue
            if any(other[k] != a[k] for k in ('sample_id','run_id')):
                return 'ALIGNMENT_MISMATCH'
            _, i, j = _decode(other,length)
            if i < end and start < j:
                return 'MULTIPLE_ALIGNMENT'
        return 'CLEAR'

    def contains_gap(self, r):
        """After check(), require the entire gap in the selected aligned block."""
        p = self.projections[r['projection_id']]
        a = self.alignments[r['read_id']][p['best_alignment_id']]
        if int(a['sam_flag']) & (512 | 1024):
            return False
        start, stop = int(p['selected_block_start']), int(p['selected_block_end'])
        ref = int(a['ref_start'])
        query = 0
        begin = None
        for size, op in _OP.findall(a['cigar']):
            n = int(size)
            if op == 'N':
                if begin is not None:
                    break
                ref += n
                continue
            if op in 'SH':
                if begin is not None:
                    break
                query += n
                continue
            if begin is None and ref == start:
                begin = query
            if op in 'M=XD':
                ref += n
            if op in 'M=XI':
                query += n
        if ref != stop or begin is None:
            return False
        if a['strand'] == '-':
            length = int(p['read_length_bp'])
            begin, query = length-query, length-begin
        return begin <= int(r['gap_start']) < int(r['gap_end']) <= query
