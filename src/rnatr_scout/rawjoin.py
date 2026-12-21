"""Reconcile exact FASTQ tracts with the long-repeat table, one sample at a time.

Both inputs use the original read orientation and zero-based, half-open coordinates.
A single displayed run must be contained in one tract, match its primitive family
and have the correct phase and orientation. Several displayed runs can point to a
single tract. A listing says nothing about locus assignment or support.
"""
import csv
import gzip
import io
import re
from collections import Counter, defaultdict
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

_RAW = 'read_id a b period family raw_unit units extra bp observation'
_LONG = 'read_id flag_bp flag_n flag_read_unit flag_runs'
_ARCHIVE = ['shown', 'primary', 'review_order']
_EXTRA = ['shown_90bp', 'observation_90bp', 'review_order_90bp', 'short_dimer_matches']


def _require(ok, reason):
    if not ok:
        raise ValueError('rawjoin: ' + reason)


def _valid_rows(reader):
    for row in reader:
        _require(None not in row and None not in row.values(), 'invalid row width')
        yield row


@contextmanager
def _table(path, keys):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream, delimiter='\t')
        names = reader.fieldnames or []
        _require(len(names) == len(set(names)) and set(keys.split()) <= set(names),
                 'wrong input columns')
        yield names, _valid_rows(reader)


@contextmanager
def _writer(path, names):
    with path.open('xb') as raw, \
            gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0, compresslevel=4) as gz, \
            io.TextIOWrapper(gz, encoding='utf-8', newline='') as text:
        writer = csv.DictWriter(text, fieldnames=names, delimiter='\t', lineterminator='\n')
        writer.writeheader()
        yield writer


@lru_cache(maxsize=5500)
def _family(u):
    _require(re.fullmatch('[ACGT]{2,6}', u), 'non-DNA unit')
    if u in (u + u)[1:-1]:
        return ''
    rc = u.translate(str.maketrans('ACGT', 'TGCA'))[::-1]
    return min(s[i:] + s[:i] for s in (u, rc) for i in range(len(u)))


def _index(rows, archived):
    index = defaultdict(list)
    seen = set()
    for i, r in enumerate(rows):
        rid, u = r['read_id'], r['raw_unit']
        a, b, k = int(r['a']), int(r['b']), len(u)
        family = _family(u)
        _require(family and family == r['family'] and k == int(r['period']), 'raw family')
        _require(a >= 0 and b - a == int(r['bp']) and divmod(b-a, k) ==
                 (int(r['units']), int(r['extra'])) and int(r['units']) * k >= 90,
                 'raw interval')
        if archived:
            shown = int(r['shown'])
            _require(shown >= 0 and r['observation'] == ('LISTED' if shown else 'ADDITIONAL'),
                     'raw observation')
        else:
            _require(r['observation'] == 'SCREEN_ONLY', 'expected scan-raw or archived data')
        key = (rid, a, b, k)
        _require(rid and rid != '.' and key not in seen, 'duplicate raw interval or missing read ID')
        seen.add(key)
        index[rid, family].append((a, b, u, i))
    return index


def _matches(index, flags):
    """Count tied spans, distinguishing 30–44 copy dimers from runs of >=90 bp."""
    prev, short = Counter(), Counter()
    out = dict(long_rows=0, original_eligible_rows=0, original_matched_runs=0,
               dimer_30_44_rows=0, dimer_30_44_runs=0, dimer_30_44_matched_rows=0,
               dimer_30_44_matched_runs=0, nonprimitive_2_6_rows=0)
    for r in flags:
        out['long_rows'] += 1
        u = r['flag_read_unit']
        k = len(u)
        if not 2 <= k <= 6:
            continue
        family = _family(u)
        if not family:
            out['nonprimitive_2_6_rows'] += 1
            continue
        n, bp = int(r['flag_n']), int(r['flag_bp'])
        _require(n * k == bp and n >= 2 and (n >= 30 or bp >= 90), 'unexpected flag threshold')
        old = bp >= 90
        _require(old or (k == 2 and 30 <= n <= 44), 'unexpected short flag')
        out['original_eligible_rows' if old else 'dimer_30_44_rows'] += 1
        spans = r['flag_runs'].split(';')
        _require(len(set(spans)) == len(spans), 'duplicate tied span')
        matched = False
        for span in spans:
            x, y = map(int, span.split('-'))
            _require(0 <= x < y and y - x == bp, 'flag interval')
            hits = []
            for a, b, unit, i in index.get((r['read_id'], family), ()):
                if a <= x and y <= b:
                    offset = (x-a) % k
                    _require(unit[offset:] + unit[:offset] == u, 'flag phase differs from raw')
                    hits.append(i)
            _require(len(hits) <= 1 and (not old or hits), 'flag containment discrepancy')
            if not old:
                out['dimer_30_44_runs'] += 1
            if hits:
                matched = True
                (prev if old else short)[hits[0]] += 1
                out['original_matched_runs' if old else 'dimer_30_44_matched_runs'] += 1
        if matched and not old:
            out['dimer_30_44_matched_rows'] += 1
    return prev, short, out


def build(raw: Path, long: Path, dest: Path) -> dict[str, int]:
    """Write two gzipped views to a caller-owned staging directory.

    Input is a dev13 annotated table or the output of scan-raw. The latter
    carries no alignment evidence. Preserve the 90 bp comparison separately.
    Neither input nor the original support and review decisions are modified.
    """
    with _table(Path(raw), _RAW) as (names, reader):
        archived = 'shown' in names
        _require(all((k in names) == archived for k in _ARCHIVE) and
                 not set(names).intersection(_EXTRA), 'partial or previously joined table')
        rows = list(reader)
    index = _index(rows, archived)
    with _table(Path(long), _LONG) as (_, flags):
        prev, short, out = _matches(index, flags)
    if archived:
        _require(all(int(r['shown']) == prev[i] for i, r in enumerate(rows)),
                 'archived shown counts do not reproduce')

    out.update(raw_tracts=len(rows), raw_reads=len({r['read_id'] for r in rows}),
               listed_90bp=len(prev), additional_90bp=len(rows)-len(prev),
               short_matches_already_listed=len(short.keys() & prev.keys()),
               short_only_matches=len(short.keys() - prev.keys()),
               listed_all_flags=0, additional_all_flags=0, dimer_tracts=0,
               dimer_listed_90bp=0, dimer_listed_all_flags=0, short_only_inside=0,
               short_only_check_first=0, inside_additional_all_flags=0, check_first_all_flags=0)
    columns = names + ([] if archived else _ARCHIVE) + _EXTRA
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    first = dest/'raw_repeats.tsv.gz'
    second = dest/'additional_repeats.tsv.gz'
    if first.exists() or second.exists() or first.is_symlink() or second.is_symlink():
        raise FileExistsError('rawjoin: output already exists')
    with _writer(first, columns) as complete, _writer(second, columns) as additional:
        for i, row in enumerate(rows):
            if not archived:
                row['primary'] = 'NOT_ASSESSED'
                row['review_order'] = 'IN_EXISTING_LIST' if prev[i] else 'NOT_ASSESSED'
            row['shown_90bp'] = prev[i]
            row['observation_90bp'] = 'LISTED' if prev[i] else 'ADDITIONAL'
            row['review_order_90bp'] = row['review_order']
            row['short_dimer_matches'] = short[i]
            row['shown'] = prev[i] + short[i]
            row['observation'] = 'LISTED' if row['shown'] else 'ADDITIONAL'
            inside = row['primary'] == 'INSIDE'
            priority = row['review_order_90bp'] == 'CHECK_BOTH_FLANKS'
            if int(row['period']) == 2:
                out['dimer_tracts'] += 1
                out['dimer_listed_90bp'] += bool(prev[i])
                out['dimer_listed_all_flags'] += bool(row['shown'])
            if row['shown']:
                row['review_order'] = 'IN_EXISTING_LIST'
                out['listed_all_flags'] += 1
                if not prev[i]:
                    out['short_only_inside'] += inside
                    out['short_only_check_first'] += priority
            else:
                out['additional_all_flags'] += 1
                out['inside_additional_all_flags'] += inside
                out['check_first_all_flags'] += priority
                additional.writerow(row)
            complete.writerow(row)
    out['dimer_additional_90bp'] = out['dimer_tracts'] - out['dimer_listed_90bp']
    out['dimer_additional_all_flags'] = out['dimer_tracts'] - out['dimer_listed_all_flags']
    return out
