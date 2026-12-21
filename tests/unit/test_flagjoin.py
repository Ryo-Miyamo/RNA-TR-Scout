"""Synthetic shards cover additions, existing review copies and failed joins."""

import csv
import gzip
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from rnatr_scout import flagjoin as j


def event(key, **changes):
    record = dict(shard='0', run_id='R', sample_id='S', read_id='same-read',
                  evidence_id=key, repeat_event_id='event-' + key, caller_record_id='c-' + key,
                  target_region_id='locus-' + key, target_source='Catalog',
                  target_chrom='chr1', target_start='3', target_end='63', strand='+',
                  support_table='1', review_table='0', in_disease='0', long_list='1',
                  cohort='GT50', decision='SHORT_SUPPORT', count_once='1',
                  review_copy='0', view_reason='.', measurement_class='LOWER_BOUND',
                  flip_phase='1', aln_opp_distinct_target='0', aln_opp_distinct_parts='0',
                  native_end='BOTH_ENDS_SEEN', native_link='ONE_PART', display_link='ONE_PART',
                  raw_unit='GCT', run_units='35', run_positions='5-110', extended_units='35',
                  screen_units='35', projected_units='35', flag_n='35', flag_bp='105',
                  flag_source='NATIVE', flag_runs='5-110', flag_read_unit='GCT',
                  flag_evidence='SUPPORTED_CALL', disease_n='.', disease_runs='.',
                  disease_count_once='.', disease_decision='.', disease_extended_n='.',
                  disease_read_unit='.', disease_attribution='.')
    record.update(changes)
    return record


def write(path, fields, records):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'wt', encoding='utf-8', newline='') as handle:
        w = csv.writer(handle, delimiter='\t', lineterminator='\n')
        w.writerow(fields)
        for record in records:
            w.writerow([record[j.ALIASES.get(k, k)] for k in fields])


def read(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf-8', newline='') as handle:
        return list(csv.DictReader(handle, delimiter='\t'))


class TestFlagJoin(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.src = root / 'shard_000'
        self.src.mkdir()
        self.dest = root / 'views'
        self.audit = root / 'multi.tsv.gz'

    def stage(self, records, audited=None):
        write(self.audit, list(event('A')), records if audited is None else audited)
        for name, membership in j.MEMBERS.items():
            fields = list(j.COLUMNS[name])
            if name in (j.SUPPORT, j.REVIEW):
                fields += ['review_copy', 'view_reason']
            write(self.src / name, fields, [r for r in records if r[membership] == '1'])

    def run_join(self):
        return j.build(self.src, self.audit, self.dest)

    def test_same_read_different_loci_and_previous_copy(self):
        a = event('a')
        b = event('b', in_disease='1', disease_n='34', disease_runs='6-108',
                  disease_read_unit='CTG', disease_extended_n='35', disease_count_once='0',
                  disease_decision='REVIEW', disease_attribution='HELD',
                  review_table='1', review_copy='1', view_reason='POSITION_REVIEW')
        c = event('c', cohort='LE50', flip_phase='0')
        d = event('d', flip_phase='0', long_list='0')
        self.stage([a, b, c, d], [a, b, c])
        stats = self.run_join()
        self.assertEqual((stats['supported'], stats['review'], stats['review_added']), (4, 2, 1))
        self.assertEqual((stats['review_general_support'], stats['gt50_review_and_listed']), (2, 2))
        self.assertEqual((stats['disease'], stats['disease_counted']), (1, 0))
        review = read(self.dest / j.REVIEW)
        self.assertEqual([(x['evidence_id'], x['review_copy'], x['view_reason']) for x in review],
                         [('b', '1', 'POSITION_REVIEW'), ('a', '1', 'MULTI_SEGMENT|MOTIF_REVERSED')])
        supported = read(self.dest / j.SUPPORT)
        self.assertEqual([x['review_copy'] for x in supported], ['0', '1', '0', '0'])
        self.assertEqual([x['review_general_support'] for x in supported], ['1', '1', '0', '0'])
        self.assertEqual([x['multisegment'] for x in supported], ['1', '1', '1', '0'])
        for name in j.MEMBERS:
            original = read(self.src / name)
            final = read(self.dest / name)
            self.assertEqual([{k: v for k, v in row.items() if k not in j.EXTRA}
                              for row in final[:len(original)]], original)
        with self.assertRaises(ValueError):
            self.run_join()
        self.assertEqual(read(self.dest / j.REVIEW), review)

    def test_display_only_and_unmeasured_retained(self):
        a = event('a', support_table='0', review_table='1', count_once='0', decision='REVIEW',
                  flip_phase='0', display_link='ELSEWHERE', flag_evidence='SCREEN_ONLY')
        b = event('b', support_table='0', count_once='.', decision='NOT_SELECTED', long_list='0')
        self.stage([a, b])
        stats = self.run_join()
        self.assertEqual((stats['multi'], stats['supported'], stats['review_added']), (2, 0, 0))
        self.assertEqual(read(self.dest / j.LONG)[0]['review_reasons_added'], 'CHECK_DISPLAY_POSITION')
        self.assertEqual(len(read(self.dest / j.MULTI)), 2)

    def test_empty_audit(self):
        self.stage([event('a')], [])
        self.assertEqual(self.run_join()['multi'], 0)
        self.assertEqual(read(self.dest / j.LONG)[0]['multisegment'], '0')

    def test_bad_identity_value_or_membership(self):
        for key, val in [('run_id', 'wrong'), ('read_id', 'wrong'), ('target_region_id', 'other'),
                         ('strand', '-'), ('flag_bp', '108'), ('run_units', '36'), ('review_table', '1'),
                         ('shard', '2'), ('long_list', '0'), ('in_disease', '1')]:
            with self.subTest(key=key):
                self.stage([event('a')], [event('a', **{key: val})])
                with self.assertRaises(ValueError):
                    self.run_join()
                self.assertFalse(list(self.dest.iterdir()))

    def test_duplicate_key(self):
        a = event('a')
        for original, audited in [([a], [a, a]), ([a, a], [a])]:
            self.stage(original, audited)
            with self.assertRaises(ValueError):
                self.run_join()
            self.assertFalse(list(self.dest.iterdir()))
