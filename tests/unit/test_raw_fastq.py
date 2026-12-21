import csv, gzip, tempfile, unittest
from pathlib import Path
from rnatr_scout.exact_screen import execute

class TestFastq(unittest.TestCase):
    def test_unmapped_and_multiple(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for gz in (False,True):
                path=p/('reads.fq.gz' if gz else 'reads.fq')
                out=p/('out'+str(gz))
                seq=['A'*240,'CAG'*60+'NN'+'CG'*50,'AAGC'*23,'TTTGA'*18,'AAGGGC'*15]
                with (gzip.open if gz else open)(path,'wt') as f:
                    for i,s in enumerate(seq):f.write('@r%d\n%s\n+\n%s\n'%(i,s,'B'*len(s)))
                v=execute(path,out)
                self.assertEqual(v,dict(reads=5,raw_tracts=5,raw_reads=4))
                with gzip.open(out/'raw_repeats_LOCAL_ONLY.tsv.gz','rt') as f:
                    rows=list(csv.DictReader(f,delimiter='\t'))
                    self.assertEqual([int(t['period']) for t in rows],[3,2,4,5,6])
                    self.assertEqual({t['observation'] for t in rows},{'SCREEN_ONLY'})
                with self.assertRaises(FileExistsError):execute(path,out)
    def test_partial_file(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/'bad.fq').write_text('@id\nAC\n+\nI\n')
            with self.assertRaises(ValueError):execute(p/'bad.fq',p/'output')
            self.assertFalse((p/'output').exists())
