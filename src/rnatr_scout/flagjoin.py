"""Attach multi-segment review labels to the views from a single measurement shard.

The archived support and disease classifications are preserved. Newly queued
general supports are copies for inspection and must never be counted again.
Input provenance and cross-shard validation belong to the caller.
"""

import csv
import gzip
import io
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from .multisegment_review import FIELDS, REQUIRED, annotate

SUPPORT = 'supported_repeats.tsv.gz'
REVIEW = 'review_candidates.tsv.gz'
LONG = 'long_repeats.tsv'
DISEASE = 'observed_LOCAL_ONLY.tsv.gz'
MULTI = 'multisegment_review.tsv.gz'
OUTPUTS = (SUPPORT, REVIEW, LONG, DISEASE, MULTI)
EXTRA = ('multisegment', 'multi_cohort', *FIELDS)
NO_EVENT = (0, '.', 0, 0, 0, 0, 0, '.')
MEMBERS = {SUPPORT: 'support_table', REVIEW: 'review_table',
           LONG: 'long_list', DISEASE: 'in_disease'}
IDENTITY = 'run_id sample_id read_id evidence_id strand decision count_once measurement_class run_units'.split()
TARGET = 'target_source target_region_id target_chrom target_start target_end raw_unit'.split()
DETAIL = 'caller_record_id run_positions screen_units projected_units extended_units'.split()
OBSERVED = 'disease_decision disease_count_once disease_n disease_read_unit'.split()
DISPLAY = 'flag_n flag_bp flag_source flag_runs flag_read_unit flag_evidence'.split()
ALIASES = {'extended_n': 'disease_extended_n', 'primary_id': 'target_region_id',
           'attribution': 'disease_attribution', 'native_end_check': 'native_end'}
COLUMNS = {
    SUPPORT: IDENTITY + TARGET + DETAIL,
    REVIEW: IDENTITY + TARGET + DETAIL,
    LONG: IDENTITY + TARGET + OBSERVED + DISPLAY + ['native_end_check', 'disease_extended_n'],
    DISEASE: IDENTITY + OBSERVED + ['primary_id', 'run_positions', 'disease_runs', 'extended_n', 'attribution'],
}


def _check(ok, reason):
    if not ok:
        raise ValueError(reason)


@contextmanager
def _input(path, require):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf-8-sig', newline='') as handle:
        reader = csv.reader(handle, delimiter='\t', strict=True)
        header = next(reader, [])
        _check(set(require) <= set(header) and len(set(header)) == len(header)
               and not set(EXTRA).intersection(header), 'Invalid header in ' + path.name)

        def rows():
            for values in reader:
                _check(len(values) == len(header), 'Malformed record in ' + path.name)
                yield values

        yield header, rows()


@contextmanager
def _output(path, columns):
    with path.open('xb') as raw:
        stream = (gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0, compresslevel=4)
                  if path.suffix == '.gz' else raw)
        with io.TextIOWrapper(stream, encoding='utf-8', newline='') as text:
            writer = csv.writer(text, delimiter='\t', lineterminator='\n')
            writer.writerow(columns + list(EXTRA))
            yield writer


def _events(multi, dest, stats, shard):
    required = set(REQUIRED).union(MEMBERS.values(), ['repeat_event_id', 'cohort', 'shard'])
    for columns in COLUMNS.values():
        required.update(ALIASES.get(field, field) for field in columns)
    audit = {}
    event_ids = set()
    with _input(multi, required) as (header, rows), _output(dest / MULTI, header) as writer:
        for values in rows:
            event = dict(zip(header, values))
            key, eid = event['evidence_id'], event['repeat_event_id']
            _check(key not in ('', '.') and key not in audit and
                   eid not in ('', '.') and eid not in event_ids, 'Missing or repeated event key')
            _check(event['cohort'] in ('GT50', 'LE50', 'NO_EXACT'), 'Invalid interruption stratum')
            _check(all(event[k] in ('1', '0') for k in MEMBERS.values()), 'Invalid table membership')
            if shard.name.startswith('shard_') and shard.name[6:].isdigit():
                _check(int(event['shard']) == int(shard.name[6:]), 'Incorrect shard')
            event_ids.add(eid)
            flags = annotate(event)
            labels = (1, event['cohort'], *(flags[k] for k in FIELDS))
            writer.writerow((*values, *labels))
            audit[key] = event, labels
            stats['multi'] += 1
            gt = int(event['cohort'] == 'GT50')
            stats['gt50'] += gt
            urgent = flags['review_general_support']
            listed = urgent * int(event['long_list'])
            stats['review_general_support'] += urgent
            stats['review_and_listed'] += listed
            stats['gt50_review_general_support'] += gt * urgent
            stats['gt50_review_and_listed'] += gt * listed
    return audit


def _render(shard, stage, audit, stats):
    """Scan one view at a time. Save only the small set of new inspection copies."""
    queued = {}
    previous_copies = {}
    supported_keys = set()
    supported_header = None
    for name, metric in ((SUPPORT, 'supported'), (REVIEW, 'review_original'),
                         (LONG, 'long'), (DISEASE, 'disease')):
        indicator = MEMBERS[name]
        required = COLUMNS[name]
        if name in (SUPPORT, REVIEW):
            required = required + ['review_copy', 'view_reason']
        with _input(shard / name, required) as (header, rows), _output(stage / name, header) as writer:
            if name == SUPPORT:
                supported_header = header
            if name == REVIEW:
                _check(header == supported_header, 'Review and support schemas differ')
            index = {k: i for i, k in enumerate(header)}
            ident = index['evidence_id']
            seen = set()
            expected = {k for k, (ev, _) in audit.items() if ev[indicator] == '1'}
            compare = [(index[k], ALIASES.get(k, k)) for k in COLUMNS[name]]
            for row in rows:
                key = row[ident]
                _check(key not in ('', '.') and key not in seen, 'Invalid or duplicate key in ' + name)
                seen.add(key)
                labels = NO_EVENT
                if key in audit:
                    _check(key in expected, 'Unexpected multi-segment match in ' + name)
                    expected.remove(key)
                    ev, labels = audit[key]
                    for pos, col in compare:
                        if row[pos] != ev[col]:
                            raise ValueError('Inconsistent ' + col + ' in ' + name)
                    if name == SUPPORT and labels[-2] and ev['review_table'] == '0':
                        queued[key] = row.copy(), labels
                if name in (SUPPORT, REVIEW):
                    copy = row[index['review_copy']]
                    _check(copy in ('0', '1'), 'Invalid review copy indicator')
                    if name == SUPPORT:
                        _check(row[index['count_once']] == '1' and row[index['decision']]
                               in ('STANDARD_SUPPORT', 'SHORT_SUPPORT'), 'Invalid support')
                        if copy == '1':
                            previous_copies[key] = row
                    elif copy == '1':
                        _check(previous_copies.pop(key, None) == row, 'Unmatched original review copy')
                    else:
                        _check(key not in supported_keys, 'Unmarked original review copy')
                if name == DISEASE:
                    stats['disease_counted'] += int(row[index['disease_count_once']] == '1')
                writer.writerow((*row, *labels))
            _check(not expected, 'Missing audited events from ' + name)
            stats[metric] = len(seen)
            if name == SUPPORT:
                supported_keys = seen
                stats['review_copies_initial'] = len(previous_copies)
            if name == REVIEW:
                _check(not previous_copies, 'Missing original review copy')
                for key, (row, labels) in queued.items():
                    _check(key not in seen, 'Duplicate inspection entry')
                    row[index['review_copy']] = '1'
                    row[index['view_reason']] = 'MULTI_SEGMENT|' + labels[-1]
                    writer.writerow((*row, *labels))
                stats['review_added'] = len(queued)
                stats['review'] = len(seen) + len(queued)
                stats['review_copies'] = stats['review_copies_initial'] + len(queued)


def build(shard: Path, multi: Path, dest: Path) -> dict[str, int]:
    """Publish five views in a new or empty directory, or fail before publication."""
    shard, multi, dest = map(Path, (shard, multi, dest))
    dest.mkdir(exist_ok=True)
    _check(not any(dest.iterdir()), 'Destination must be empty')
    stats = dict.fromkeys(('multi', 'gt50', 'review_general_support', 'review_and_listed',
                           'gt50_review_general_support', 'gt50_review_and_listed', 'disease_counted'), 0)
    with TemporaryDirectory(dir=dest) as tmp:
        stage = Path(tmp)
        events = _events(multi, stage, stats, shard)
        _render(shard, stage, events, stats)
        for name in OUTPUTS:
            (stage / name).rename(dest / name)
    return stats
