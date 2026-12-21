import csv
import gzip
import tempfile
import unittest
from pathlib import Path
from rnatr_scout import finalize as mod
from rnatr_scout.cli import build_parser


class TestFinalize(unittest.TestCase):
    def setUp(self):
        self.context = tempfile.TemporaryDirectory()
        self.addCleanup(self.context.cleanup)
        self.d = Path(self.context.name)

    def test_no_rewrite_or_recount(self):
        a = self.d / 'a.gz'
        b = self.d / 'b.gz'
        tail = b'\t.' * len(mod.fj.EXTRA)
        with gzip.open(a, 'wb') as f:
            f.write(b'decision\tn\nSHORT_SUPPORT\t33\n')
        with gzip.open(b, 'wb') as f:
            f.write(b'decision\tn' + tail + b'\nSHORT_SUPPORT\t33' + tail + b'\ncopy\t33' + tail + b'\n')
        self.assertEqual(mod._compare(a, b, 1), 1)
        with self.assertRaises(ValueError):
            mod._compare(a, b, 0)
        with gzip.open(a, 'wb') as f:
            f.write(b'decision\tn\nSHORT_SUPPORT\t32\n')
        with self.assertRaises(ValueError):
            mod._compare(a, b, 1)

    def test_merge_header_and_contents(self):
        paths = [self.d / str(i) for i in range(3)]
        for p, body in zip(paths, [b'1\n', b'', b'2\n3\n']):
            with gzip.open(p, 'wb') as f:
                f.write(b'id\n' + body)
        mod._merge_gzip(paths, self.d / 'a', 3)
        with gzip.open(self.d / 'a', 'rb') as f:
            self.assertEqual(f.read(), b'id\n1\n2\n3\n')
        with self.assertRaises(ValueError):
            mod._merge_gzip(paths, self.d / 'b', 4)

    def test_caution_belongs_to_matching_motif_and_metric(self):
        k = 'run_id sample_id target_source target_region_id'.split()
        with gzip.open(self.d / mod.fj.MULTI, 'wt', newline='') as f:
            w = csv.writer(f, delimiter='\t')
            w.writerow(k + 'strand raw_unit evidence_id review_general_support'.split())
            w.writerow(['run','s','source','locus','-','CTG','a','1'])
            w.writerow(['run','s','source','locus','+','CAG','b','0'])
        path = self.d / 'locus_summary.tsv'
        with path.open('w', newline='') as f:
            w = csv.writer(f, delimiter='\t')
            w.writerow(k + ['motif_ref_forward', 'metric', 'supported'])
            for kind, unit in [('disease','CAG'), ('native','AGC'), ('native','CAG')]:
                w.writerow(['run','s','source','locus',unit,mod.locusview.METRICS[kind],1])
        mod._annotate_summary(self.d, dict(multi=2, review_general_support=1))
        with path.open() as f:
            self.assertEqual([r['native_support_to_review'] for r in csv.DictReader(f, delimiter='\t')],
                             ['.', '0', '1'])

    def test_output_and_cli(self):
        with self.assertRaises(FileExistsError):
            mod.assemble(self.d,self.d,self.d,self.d)
        args = build_parser().parse_args(['measure-and-report','--fastq','reads','--calls','calls',
                  '--alignment','align','--projection','proj','--fasta','ref','--fai','fai','--out','out'])
        self.assertEqual(args.output_mode,'compact')

    def test_incomplete_input(self):
        (self.d/'shards'/'shard_001').mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, 'shard set'):
            mod.assemble(self.d,self.d,self.d,self.d/'out')
        self.assertFalse((self.d/'out').exists())
