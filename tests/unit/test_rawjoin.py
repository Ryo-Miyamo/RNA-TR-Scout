"""The FASTQ screen counts tracts, not catalog records or technical supports."""
import csv
import gzip
import tempfile
import unittest
from pathlib import Path

from rnatr_scout.exact_screen import direct
from rnatr_scout.rawjoin import build


class RawJoinTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.p = Path(directory.name)
        self.raw = self.p/'screen.tsv.gz'
        self.long = self.p/'long.tsv'
        self.result = self.p/'views'
        self.header = ('read_id a b period family raw_unit units extra bp shown '
                       'observation primary review_order')
        self.tracts = [
            'r1 10 111 2 AC CA 50 1 101 0 ADDITIONAL INSIDE CHECK_BOTH_FLANKS',
            'r1 200 300 2 AC CA 50 0 100 1 LISTED INSIDE IN_EXISTING_LIST',
            'r2 10 100 3 AGC CAG 30 0 90 1 LISTED INSIDE IN_EXISTING_LIST',
            'r3 10 100 2 AT AT 45 0 90 0 ADDITIONAL CLIPPED OUTSIDE_OR_UNKNOWN',
        ]
        self.flags = [
            'r1 60 30 AC 11-71;201-261',
            'r1 88 44 CA 10-98',
            'r1 90 45 CA 200-290',
            'r2 90 30 CAG 10-100',
            'r3 60 30 AT 120-180',
            'r1 100 25 CACA 200-300',
        ]

    def write(self):
        with gzip.open(self.raw, 'wt') as f:
            for line in [self.header] + self.tracts:
                f.write(line.replace(' ', '\t') + '\n')
        with self.long.open('w') as f:
            f.write('read_id\tflag_bp\tflag_n\tflag_read_unit\tflag_runs\n')
            for line in self.flags:
                f.write(line.replace(' ', '\t') + '\n')

    def read(self, name):
        with gzip.open(self.result/(name+'_repeats.tsv.gz'), 'rt') as f:
            return list(csv.DictReader(f, delimiter='\t'))

    def test_ties_and_rotations_count_tracts_once(self):
        self.write()
        qc = build(self.raw, self.long, self.result)
        self.assertEqual((qc['raw_tracts'], qc['raw_reads'], qc['additional_90bp'],
                          qc['listed_all_flags'], qc['additional_all_flags']), (4, 3, 2, 3, 1))
        self.assertEqual((qc['dimer_30_44_rows'], qc['dimer_30_44_matched_rows'],
                          qc['dimer_30_44_runs'], qc['dimer_30_44_matched_runs']), (3, 2, 4, 3))
        self.assertEqual((qc['short_only_matches'], qc['short_matches_already_listed'],
                          qc['short_only_check_first'], qc['check_first_all_flags'],
                          qc['nonprimitive_2_6_rows']), (1, 1, 1, 0, 1))
        all_rows = self.read('raw')
        self.assertEqual([r['shown'] for r in all_rows], ['2', '2', '1', '0'])
        self.assertEqual([r['shown_90bp'] for r in all_rows], ['0', '1', '1', '0'])
        self.assertEqual(all_rows[0]['review_order_90bp'], 'CHECK_BOTH_FLANKS')
        self.assertEqual(all_rows[0]['review_order'], 'IN_EXISTING_LIST')
        self.assertEqual(all_rows[0]['observation'], 'LISTED')
        self.assertEqual(self.read('additional'), [all_rows[-1]])
        self.assertEqual(all_rows[-1]['primary'], 'CLIPPED')
        with self.assertRaises(FileExistsError):
            build(self.raw, self.long, self.result)

    def test_reject_mismatched_inputs(self):
        original = self.flags[:]
        for idx, bad in [(0, 'r1 60 30 AC 12-72'), (0, 'r1 60 30 GT 11-71'),
                         (0, 'r1 60 30 AC 11-71;11-71'), (0, 'r1 60 30 AC 11-74'),
                         (3, 'r4 90 30 CAG 10-100'), (3, 'r2 90 30 CTG 10-100')]:
            with self.subTest(flag=bad):
                self.flags = original[:]
                self.flags[idx] = bad
                self.write()
                with self.assertRaises(ValueError):
                    build(self.raw, self.long, self.result)
                self.assertFalse(self.result.exists())
        self.flags = original[:-2] + [original[3]]
        self.write()
        with self.assertRaisesRegex(ValueError, 'counts do not reproduce'):
            build(self.raw, self.long, self.result)
        self.tracts.append(self.tracts[0])
        self.write()
        with self.assertRaisesRegex(ValueError, 'duplicate raw interval'):
            build(self.raw, self.long, self.result)

    def test_direct_scan_without_mapping(self):
        self.flags = ['r 60 30 CA 1-61']
        self.write()
        fq = self.p/'reads.fq'
        seq = 'AC'*51 + 'NN' + 'CTG'*30
        fq.write_text('@r\n'+seq+'\n+\n'+'I'*len(seq)+'\n')
        direct(fq, self.p)
        qc = build(self.p/'raw_repeats_LOCAL_ONLY.tsv.gz', self.long, self.result)
        self.assertEqual((qc['raw_tracts'], qc['listed_all_flags'], qc['additional_all_flags']),
                         (2, 1, 1))
        extra, = self.read('additional')
        self.assertEqual(extra['raw_unit'], 'CTG')
        self.assertEqual(extra['primary'], 'NOT_ASSESSED')
        self.assertEqual(extra['review_order'], 'NOT_ASSESSED')

    def test_header_only_tables(self):
        self.flags = []
        self.tracts = []
        self.write()
        qc = build(self.raw, self.long, self.result)
        self.assertTrue(all(value == 0 for value in qc.values()))
        self.assertEqual(self.read('raw'), self.read('additional'))
        self.assertEqual(self.read('raw'), [])


if __name__ == '__main__':
    unittest.main()
