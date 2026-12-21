import csv
import gzip
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from rnatr_scout import locusview as lv


def _row(tag='native', **kw):
    r = dict.fromkeys(lv.COUNTS, '0')
    r.update({k + '_max': '.' for k in lv.PEAK})
    r.update(sample_id='sample', run_id='run', gene='HTT', target_source='STRchive',
             target_region_id='HD_HTT', target_chrom='chr4', target_start='3074876',
             target_end='3074933', motif_ref_forward='CAG', ref_exact_units='19',
             disease_panel='CATALOG80', catalog_role='REFERENCE', metric=lv.METRICS[tag],
             observed='5', candidate_rows='5', measured='5', supported='5', short='5',
             point='4', point_max='18', lower_bound='1', lower_bound_max='50')
    r.update(kw)
    return r


def _write(path, rows, fields=None):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'wt', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields or list(rows[0]), delimiter='\t', lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def _read(path):
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t'))


class LocusViewTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.full, self.dest = self.root / 'full', self.root / 'results'
        self.full.mkdir()
        self.native = self.full / 'native_loci_LOCAL_ONLY.tsv'
        self.disease = self.full / 'disease_loci_LOCAL_ONLY.tsv'
        _write(self.native, [_row()], lv.SOURCE)
        _write(self.disease, [_row('disease', point_max='19', confirmed='2', confirmed_point='1',
                                    confirmed_lower_bound='1', confirmed_max='50')], lv.SOURCE)

    def make_shards(self):
        for i, (points, lower, disease) in enumerate([('4:1', '.', [5]), ('7:1,12:1,18:1', '50:1', [8, 13, 19, 50])]):
            s = self.root / 'shards' / f'shard_{i:03d}'
            s.mkdir(parents=True)
            _write(s / 'locus_summary.tsv', [dict(run_id='run', sample_id='sample', target_source='STRchive',
                                                  target_region_id='HD_HTT', motif_ref_forward='CAG',
                                                  point_histogram=points, lower_bound_histogram=lower)])
            rows = [dict(run_id='run', sample_id='sample', primary_id='HD_HTT', disease_motif='CAG',
                         disease_n=str(n), disease_count_once='1',
                         measurement_class='LOWER_BOUND' if n == 50 else 'POINT') for n in disease]
            _write(s / 'observed_LOCAL_ONLY.tsv.gz', rows)

    def test_distinct_distributions(self):
        self.make_shards()
        stats = lv.build(self.full, self.dest)
        self.assertEqual(stats['distribution_shards'], 2)
        d, n = _read(self.dest / 'locus_summary.tsv')
        self.assertEqual((d['metric'], n['metric']), (lv.METRICS['disease'], lv.METRICS['native']))
        self.assertEqual((d['point_median'], n['point_median']), ('10.5', '9.5'))
        self.assertEqual(n['lower_bound_histogram'], '50:1')
        self.assertEqual(n['point_histogram'], '4:1,7:1,12:1,18:1')
        self.assertEqual(d['confirmed'], '2')
        self.assertEqual((stats['native_supported'], stats['disease_supported']), (5, 5))
        self.assertEqual(lv._median({2: 1, 3: 3, 4: 1}), '3')
        self.assertEqual(lv._median({}), '.')

    def test_panel_no_imputation(self):
        stats = lv.build(self.full, self.dest)
        self.assertEqual(stats['panel_manual'], 19)
        self.assertEqual(stats['panel_no_candidate'], 60)
        rows = _read(self.dest / 'disease_panel.tsv')
        self.assertEqual(len(rows), 80)
        for r in rows:
            if r['target_region_id'] == 'HD_HTT':
                self.assertEqual(r['panel_status'], 'CANDIDATE_PRESENT')
                self.assertEqual(r['confirmed'], '2')
                self.assertEqual(r['point_median'], '.')
            else:
                self.assertIn(r['panel_status'], {'MANUAL_REVIEW', 'NO_ELIGIBLE_CANDIDATE'})
                self.assertEqual(r['supported'], '.')
        self.assertEqual(_read(self.dest / 'locus_summary.tsv')[0]['distribution_source'], 'UNAVAILABLE')
        with self.assertRaises(ValueError):
            lv.build(self.full, self.dest)

    def test_empty_disease_table(self):
        _write(self.native, [_row(target_source='TRExplorer', target_region_id='unknown',
                                  gene='.', disease_panel='.', catalog_role='OTHER')], lv.SOURCE)
        _write(self.disease, [], lv.SOURCE)
        stats = lv.build(self.full, self.dest)
        self.assertEqual((stats['panel_no_candidate'], stats['disease_supported']), (61, 0))

    def test_histogram_mismatch(self):
        self.make_shards()
        _write(self.native, [_row(lower_bound_max='51')], lv.SOURCE)
        with self.assertRaisesRegex(ValueError, 'distribution mismatch'):
            lv.build(self.full, self.dest)
        self.assertFalse((self.dest / 'locus_summary.tsv').exists())

    def test_invalid_sources(self):
        for key, value in [('point', '0'), ('metric', lv.METRICS['disease']),
                           ('target_start', '1'), ('observed', '-1')]:
            with self.subTest(key=key):
                _write(self.native, [_row(**{key: value})], lv.SOURCE)
                with self.assertRaises(ValueError):
                    lv.build(self.full, self.dest)
        _write(self.native, [_row(), _row()], lv.SOURCE)
        with self.assertRaisesRegex(ValueError, 'invalid locus'):
            lv.build(self.full, self.dest)
        self.assertFalse((self.dest / 'disease_panel.tsv').exists())
