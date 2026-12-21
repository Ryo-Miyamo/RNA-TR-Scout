"""Human-readable locus views of a verified single-sample catalog-rc6 archive.

Rows of the two metrics overlap. Never add their counts. The supported counts
are the technical decisions at measurement time, before advisory flags. At
disease loci 'confirmed' additionally includes attribution checks. 'held' is
the extension-change count, not the complement of 'confirmed'.

panel_input.tsv is the frozen GRCh38 derivative of STRchive 2.24.2, with our
manual-processing flags and English region labels. See THIRD_PARTY_NOTICES.md.
"""
import csv
import gzip
import hashlib
import io
from collections import Counter, defaultdict
from importlib.resources import files
from pathlib import Path
from tempfile import TemporaryDirectory

PANEL_SHA = '220ffbf97bfb9931982a3024aba9dc45cef242d77d762281b55682ea1bd888b6'
METRICS = {'native': 'LONGEST_EXACT_IN_GAP', 'disease': 'DISEASE_LONGEST_EXACT_IN_GAP'}
META = ('run_id sample_id target_source target_region_id target_chrom target_start target_end '
        'gene disease_panel catalog_role metric motif_ref_forward ref_exact_units').split()
COUNTS = ('observed measured supported point lower_bound review unresolved duplicate_only '
          'standard short confirmed confirmed_point confirmed_lower_bound held held_point held_lower_bound '
          'dev9_numeric dev9_candidate dev10_tested dev10_numeric dev10_candidate '
          'terminal_provisional candidate_rows').split()
PEAK = ('point lower_bound confirmed held held_after review dev9_numeric dev9_candidate '
        'dev10_numeric dev10_candidate terminal_provisional').split()
SOURCE = META + COUNTS + [name + '_max' for name in PEAK]
EXTRA = 'point_median point_histogram lower_bound_histogram distribution_source'.split()
# Retain every source field, moving the useful measurements near the left.
FIRST = ('sample_id gene metric motif_ref_forward target_source target_region_id target_chrom '
         'target_start target_end ref_exact_units observed measured supported point point_median '
         'point_max lower_bound lower_bound_max review unresolved confirmed disease_panel').split()
COLUMNS = FIRST + [k for k in SOURCE + EXTRA if k not in FIRST]
PANEL = ('sample_id gene target_region_id panel_status target_chrom target_start target_end '
         'motif_ref_forward region metric observed measured supported confirmed point point_median '
         'point_max lower_bound lower_bound_max review unresolved candidate_rows run_id').split()


def _require(ok, reason):
    if not ok:
        raise ValueError('locus view: ' + reason)


def _natural(value):
    _require(value.isascii() and value.isdigit(), 'invalid count')
    return int(value)


def _panel():
    data = files(__package__).joinpath('panel_input.tsv').read_bytes()
    _require(hashlib.sha256(data).hexdigest() == PANEL_SHA, 'unrecognized panel')
    rows = csv.DictReader(io.StringIO(data.decode('utf-8')), delimiter='\t')
    return {r['id']: r for r in rows}


def _median(hist):
    """Integer or exact half-unit median for point calls only."""
    size = sum(hist.values())
    if not size:
        return '.'
    lo = None
    count = 0
    for n in sorted(hist):
        count += hist[n]
        if lo is None and count > (size - 1) // 2:
            lo = n
        if count > size // 2:
            return str((lo + n) // 2) + ('.5' if (lo + n) % 2 else '')
    raise ValueError('invalid histogram')


def _key(row):
    return row['target_source'], row['target_region_id'], row['motif_ref_forward']


def _pair():
    return Counter(), Counter()


def _histograms(shards, who):
    """Histograms for disjoint read shards; never average shard medians."""
    hist = {k: defaultdict(_pair) for k in METRICS}
    for shard in shards:
        with (shard / 'locus_summary.tsv').open(encoding='utf-8', newline='') as f:
            table = csv.reader(f, delimiter='\t')
            header = next(table, [])
            fields = ('run_id sample_id target_source target_region_id motif_ref_forward '
                      'point_histogram lower_bound_histogram').split()
            _require(len(set(header)) == len(header) and set(fields) <= set(header), 'shard summary fields')
            i, j, s, t, m, a, b = (header.index(k) for k in fields)
            for v in table:
                _require(len(v) == len(header) and (v[i], v[j]) == who, 'shard summary sample')
                if v[a] == v[b] == '.':
                    continue
                h = hist['native'][v[s], v[t], v[m]]
                for counts, value in zip(h, (v[a], v[b])):
                    if value != '.':
                        for item in value.split(','):
                            unit, freq = item.split(':')
                            n = _natural(freq)
                            _require(n > 0, 'empty bin')
                            counts[_natural(unit)] += n
        with gzip.open(shard / 'observed_LOCAL_ONLY.tsv.gz', 'rt', encoding='utf-8', newline='') as f:
            for r in csv.DictReader(f, delimiter='\t'):
                _require((r['run_id'], r['sample_id']) == who and r['disease_count_once'] in ('0', '1'),
                         'disease observation')
                if r['disease_count_once'] == '1':
                    idx = ('POINT', 'LOWER_BOUND').index(r['measurement_class'])
                    key = 'STRchive', r['primary_id'], r['disease_motif']
                    hist['disease'][key][idx][_natural(r['disease_n'])] += 1
    return hist


def _check_counts(row, tag):
    c = {k: _natural(row[k]) for k in COUNTS}
    _require(c['candidate_rows'] >= c['observed'] >= c['measured'] >= c['supported']
             and c['observed'] > 0
             and c['observed'] == c['supported'] + c['review'] + c['unresolved'] + c['duplicate_only']
             and c['supported'] == c['point'] + c['lower_bound'] == c['standard'] + c['short']
             and c['confirmed'] == c['confirmed_point'] + c['confirmed_lower_bound']
             and c['confirmed_point'] <= c['point'] and c['confirmed_lower_bound'] <= c['lower_bound']
             and c['held'] <= c['observed'] and c['terminal_provisional'] <= c['review']
             and c['dev9_candidate'] <= c['dev9_numeric'] <= c['unresolved']
             and c['dev10_candidate'] <= c['dev10_numeric'] <= c['dev10_tested'] <= c['unresolved']
             and c['dev9_candidate'] + c['dev10_candidate'] <= c['unresolved'], 'count mismatch')
    if tag == 'native':
        _require(c['held'] == c['held_point'] + c['held_lower_bound']
                 and c['held'] + c['confirmed'] <= c['supported'], 'native endpoints')
    for k in PEAK:
        v = row[k + '_max']
        if k == 'review' and v == '.':
            continue  # disagreement may leave no numerical value
        _require((v != '.') == bool(c['held' if k == 'held_after' else k]), 'missing or unexpected maximum')
        if v != '.':
            _natural(v)
    return c


def _distribution(row, hist):
    if hist is None:
        row.update(point_median='.', point_histogram='.', lower_bound_histogram='.',
                   distribution_source='UNAVAILABLE')
        return
    h = hist.pop(_key(row), ({}, {}))
    for label, bins in zip(('point', 'lower_bound'), h):
        _require(sum(bins.values()) == int(row[label])
                 and str(max(bins, default='.')) == row[label + '_max'], 'distribution mismatch')
        row[label + '_histogram'] = ','.join(f'{n}:{bins[n]}' for n in sorted(bins)) or '.'
    row.update(point_median=_median(h[0]), distribution_source='SHARDS')


def _write_panel(path, panel, hits, who):
    with path.open('x', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=PANEL, delimiter='\t', lineterminator='\n', extrasaction='ignore')
        writer.writeheader()
        for key, p in panel.items():
            v = dict.fromkeys(PANEL, '.')
            v.update(run_id=who[0], sample_id=who[1], gene=p['gene'], target_region_id=key,
                     target_chrom=p['chrom'], target_start=p['start0'], target_end=p['end0'],
                     motif_ref_forward=p['unit'], region=p['region'], metric=METRICS['disease'])
            if key in hits:
                v.update(hits[key], panel_status='CANDIDATE_PRESENT')
            else:
                v['panel_status'] = 'MANUAL_REVIEW' if p['manual'] == 'true' else 'NO_ELIGIBLE_CANDIDATE'
            writer.writerow(v)


def build(full: Path, dest: Path) -> dict[str, int]:
    """Export the two verified metrics and a complete, non-diagnostic inventory.

    If full is accompanied by ../shards/shard_NNN directories, derive exact
    distributions of supported values. A stand-alone full directory lacks
    those inputs; it retains all summary fields and labels this omission.
    """
    full, dest = Path(full), Path(dest)
    outputs = ('locus_summary.tsv', 'disease_panel.tsv')
    dest.mkdir(parents=True, exist_ok=True)
    _require(not any((dest / name).exists() for name in outputs), 'output exists')
    panel = _panel()
    manual = sum(p['manual'] == 'true' for p in panel.values())
    stats = dict(native_loci=0, native_supported=0, disease_loci=0, disease_supported=0,
                 disease_confirmed=0, panel_total=len(panel), panel_manual=manual)
    with (full / 'native_loci_LOCAL_ONLY.tsv').open(encoding='utf-8', newline='') as f:
        lead = next(csv.DictReader(f, delimiter='\t'), None)
        _require(lead is not None, 'missing native sample')
        who = lead['run_id'], lead['sample_id']
        _require(all(x and x != '.' for x in who), 'invalid sample')
    shards = sorted((full.parent / 'shards').glob('shard_[0-9][0-9][0-9]'))
    hist = _histograms(shards, who) if shards else dict.fromkeys(METRICS)
    stats['distribution_shards'] = len(shards)
    hits, native_counts = {}, Counter()
    with TemporaryDirectory(dir=dest) as tmp:
        with (Path(tmp) / outputs[0]).open('x', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=COLUMNS, delimiter='\t', lineterminator='\n')
            writer.writeheader()
            for tag in ('disease', 'native'):
                seen = set()
                with (full / f'{tag}_loci_LOCAL_ONLY.tsv').open(encoding='utf-8', newline='') as src:
                    table = csv.DictReader(src, delimiter='\t')
                    _require(table.fieldnames == SOURCE, 'locus schema')
                    for row in table:
                        _require(None not in row and None not in row.values()
                                 and (row['run_id'], row['sample_id']) == who
                                 and row['metric'] == METRICS[tag], 'metric or sample mismatch')
                        k = _key(row)
                        _require(k not in seen and all(v and v != '.' for v in k)
                                 and _natural(row['target_start']) < _natural(row['target_end']), 'invalid locus')
                        seen.add(k)
                        c = _check_counts(row, tag)
                        _distribution(row, hist[tag])
                        if tag == 'disease' or row['disease_panel'] == 'CATALOG80':
                            key = k[1]
                            p = panel.get(key)
                            _require(p and p['manual'] == 'false' and k[0] == 'STRchive'
                                     and row['disease_panel'] == 'CATALOG80'
                                     and row['catalog_role'] in ('PRIMARY', 'REFERENCE')
                                     and (row['gene'], row['target_chrom'], row['target_start'], row['target_end'])
                                     == (p['gene'], p['chrom'], p['start0'], p['end0']), 'panel mismatch')
                            if tag == 'disease':
                                _require(key not in hits and k[2] == p['unit'], 'disease motif or identifier')
                                hits[key] = row
                                stats['disease_confirmed'] += c['confirmed']
                            else:
                                native_counts[key] += c['candidate_rows']
                        stats[tag + '_loci'] += 1
                        stats[tag + '_supported'] += c['supported']
                        writer.writerow(row)
                _require(not hist[tag], 'unmatched shard distribution')
        _require(native_counts == {k: int(v['candidate_rows']) for k, v in hits.items()}, 'panel totals')
        stats['panel_no_candidate'] = len(panel) - manual - len(hits)
        _write_panel(Path(tmp) / outputs[1], panel, hits, who)
        for name in outputs:
            (Path(tmp) / name).replace(dest / name)
    return stats
