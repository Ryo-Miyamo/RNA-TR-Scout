"""Offline projection inputs and reference flanks. Python 3.10+.

Reference coordinates are 0-based and half-open. Flank sequences are
returned in raw FASTQ order. The target's own sequence is never included.
"""
import csv
import gzip
import hashlib
from pathlib import Path

_COLUMNS = set(('projection_id read_id read_length_bp target_source target_region_id '
                'strand target_chrom target_start target_end selected_block_start '
                'selected_block_end projected_target_read_start projected_target_read_end').split())
_COMPLEMENT = str.maketrans('ACGT', 'TGCA')


def load_projection(paths, wanted):
    """Return the complete projection rows for precisely the requested IDs."""
    wanted = set(wanted)
    if wanted & {'', '.', None}:
        raise ValueError('Missing requested projection ID')
    keep = {}
    for path in paths:
        path = Path(path)
        opener = gzip.open if path.suffix == '.gz' else open
        with opener(path, 'rt', newline='', encoding='utf-8') as stream:
            rows = csv.DictReader(stream, delimiter='\t')
            header = rows.fieldnames or []
            if _COLUMNS - set(header) or len(header) != len(set(header)):
                raise ValueError('Missing or duplicate projection columns')
            for r in rows:
                key = r['projection_id']
                if key not in wanted:
                    continue
                if key in keep:
                    raise ValueError('Duplicate requested projection ID')
                if None in r or None in r.values():
                    raise ValueError('Malformed projection row')
                keep[key] = r
    if len(keep) != len(wanted):
        raise ValueError(f'Missing {len(wanted)-len(keep)} requested projections')
    return keep


def load_index(ix):
    """Read FAI tuples (sequence length, byte offset, bases/line, bytes/line)."""
    index = {}
    with Path(ix).open(encoding='ascii') as stream:
        for line in stream:
            chrom, *fields = line.rstrip('\r\n').split('\t')
            size, offset, bases, width = map(int, fields[:4])
            if not chrom or chrom in index or size <= 0 or offset < 0 or not 0 < bases <= width:
                raise ValueError('Invalid or duplicate FASTA index entry')
            index[chrom] = (size, offset, bases, width)
    if not index:
        raise ValueError('Empty FASTA index')
    return index


def _fetch(stream, entry, start, end):
    _, offset, bases, width = entry
    def pos(i):
        return offset + i // bases * width + i % bases
    first = pos(start)
    stream.seek(first)
    raw = stream.read(pos(end-1) + 1 - first)
    seq = raw.replace(b'\n', b'').replace(b'\r', b'').decode('ascii').upper()
    if len(seq) != end - start or '>' in seq:
        raise ValueError('FASTA sequence and index disagree')
    return seq


def reference_flanks(r, fa_stream, index):
    """Read each flank within the selected block, longest of 100, 30 or 25 bp.

    fa_stream is a seekable FASTA stream opened in binary mode. No flank
    is returned if either side has fewer than 25 available bases.
    """
    strand = r['strand']
    entry = index[r['target_chrom']]
    a, b = int(r['target_start']), int(r['target_end'])
    if strand not in ('+', '-') or not 0 <= a < b <= entry[0]:
        raise ValueError('Invalid target interval or strand')
    if any(r[k] in ('', '.', None) for k in ('selected_block_start', 'selected_block_end')):
        return '', '', 'BLOCK_SHORT'
    start, end = int(r['selected_block_start']), int(r['selected_block_end'])
    l, h = a - max(0, start), min(entry[0], end) - b
    if min(l, h) < 25:
        return '', '', 'BLOCK_SHORT'
    def width(n):
        return 100 if n >= 100 else 30 if n >= 30 else 25
    left = _fetch(fa_stream, entry, a-width(l), a)
    right = _fetch(fa_stream, entry, b, b+width(h))
    if set(left+right) - set('ACGT'):
        return '', '', 'AMBIGUOUS_REFERENCE'
    if strand == '-':
        left, right = (s.translate(_COMPLEMENT)[::-1] for s in (right, left))
    return left, right, 'OK'
