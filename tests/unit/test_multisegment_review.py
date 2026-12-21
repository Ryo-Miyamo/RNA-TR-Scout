import csv
import gzip
from pathlib import Path
import tempfile
import unittest
from rnatr_scout.multisegment_review import annotate, export


def row(**kw):
    record = dict(read_id='a',evidence_id='b',repeat_event_id='c',cohort='GT50',
        support_table='1',decision='SHORT_SUPPORT',count_once='1',flip_phase='0',
        aln_opp_distinct_target='0',aln_opp_distinct_parts='0',native_link='ONE_PART',
        native_end='BOTH_ENDS_SEEN',long_list='0',display_link='ABSENT')
    record.update(kw)
    return record


class ReviewTest(unittest.TestCase):
    def test_no_gap_exclusion(self):
        self.assertFalse(annotate(row())['review_general_support'])
        for key,val in [('native_link','MULTIPLE_PARTS'),('native_link','ELSEWHERE'),
                        ('native_end','EXTENSION_CHANGED'),('flip_phase','1'),
                        ('aln_opp_distinct_target','1')]:
            self.assertTrue(annotate(row(cohort='LE50',**{key:val}))['review_general_support'])
    def test_only_screen(self):
        a=annotate(row(support_table='0',count_once='0',decision='UNRESOLVED',
                       long_list='1',display_link='ELSEWHERE',native_link='ABSENT'))
        self.assertEqual(a['review_general_support'],0)
        self.assertEqual(a['review_reasons_added'],'CHECK_DISPLAY_POSITION')
    def test_schema(self):
        for case in [row(decision='REVIEW'),row(aln_opp_distinct_parts='1'),row(native_link='ABSENT')]:
            with self.assertRaises(ValueError):annotate(case)
    def test_copy(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'in.tsv'; dest=Path(d)/'out'
            source=[row(),row(evidence_id='c',repeat_event_id='d',flip_phase='1')]
            with p.open('w') as f:
                w=csv.DictWriter(f,list(row()),delimiter='\t');w.writeheader();w.writerows(source)
            self.assertEqual(export(p,dest)['GT50','review_general_support'],1)
            with gzip.open(dest/'multi_LOCAL_ONLY.tsv.gz','rt') as f:
                saved=list(csv.DictReader(f,delimiter='\t'))
                self.assertEqual([{k:v[k] for k in row()} for v in saved],source)
            with self.assertRaises(ValueError):export(p,dest)
