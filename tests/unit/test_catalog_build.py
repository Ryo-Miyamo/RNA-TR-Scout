"""The catalog compiler must be independent of observed reads and target names."""
import csv
from pathlib import Path
import runpy
import unittest

ROOT = Path(__file__).resolve().parents[2]
BUILD = runpy.run_path(str(ROOT/'scripts/rnatr_build_catalog_pairs.py'))['compile_panel']
P = ('x','gene','chr7',10,20,'CAG',False,'linked')


def target(name, a, b, region_type='TR'):
    return dict(analysis_region_id=name,chrom='chr7',region_start=a,region_end=b,
                region_type=region_type,motifs='AGC',representative_locus_id=name)


def parse(data):
    return list(csv.DictReader(data.decode().splitlines(), delimiter='\t'))


class TestCompiler(unittest.TestCase):
    def test_greater_fraction_and_equal_aliases(self):
        hits=[target('outer',8,20),target('alias_b',10,19),target('alias_a',10,19),
              target('same',10,20),target('partial',19,29),target('none',20,25),
              target('other',10,19,'TR_FALLBACK')]
        r=BUILD([P],hits)
        self.assertEqual(r,BUILD([P],list(reversed(hits))))
        self.assertEqual([x['alternate_id'] for x in parse(r['catalog_pairs.tsv'])],['alias_a','alias_b'])
        self.assertEqual(len(parse(r['catalog_overlap.tsv'])),5)
        self.assertEqual(parse(r['catalog_coverage.tsv'])[0]['best_iou'],'9/10')

    def test_ambiguous_or_unsupported(self):
        a,b=target('inner',10,18),target('tie',12,20)
        for panel,hits,reason in [
            ([P],[a,b],'TIED_INTERVALS'),
            ([P,('second','gene2',*P[2:])],[a],'AMBIGUOUS_OWNER'),
            ([P],[target('same',10,20),target('part',19,26)],'NO_DISTINCT_CONTAINMENT'),
            ([(*P[:-2],True,P[-1])],[a],'MANUAL'),
            ([(*P[:-3],'CNN',False,P[-1])],[a],'UNSUPPORTED_UNIT'),
            ([(*P[:-3],'AGAG',False,P[-1])],[a],'UNSUPPORTED_UNIT')]:
            result=BUILD(panel,hits)
            self.assertFalse(parse(result['catalog_pairs.tsv']))
            self.assertEqual({x['status'] for x in parse(result['catalog_coverage.tsv'])},{reason})

    def test_linked_alias_precedes_other_motif_only_with_clear_evidence(self):
        exact=target('linked',10,20)
        rival=dict(target('rival',10,18),motifs='GCC')
        for family_match in ['CAG','AGC','GCA','CTG','TGC','GCT']:
            r=BUILD([P],[dict(exact,motifs=family_match),rival])
            self.assertFalse(parse(r['catalog_pairs.tsv']))
            c,=parse(r['catalog_coverage.tsv'])
            self.assertEqual((c['status'],c['rc5_status'],c['linked_identical']),
                             ('COMPETITOR_ONLY','RECOUNT','1'))
            alias,third=parse(r['catalog_overlap.tsv'])
            self.assertEqual((alias['matched_id'],alias['motif_family']),('1','SAME'))
            self.assertEqual((third['active'],third['rc5_active'],third['motif_family']),
                             ('0','1','DIFFERENT'))

    def test_no_exclusion_from_overlap_or_motif_name_alone(self):
        exact=target('linked',10,20)
        rival=dict(target('rival',10,18),motifs='GCC')
        for hits in [[rival], [target('unlinked',10,20),rival],
                     [dict(exact,motifs='CGA'),rival], [target('linked',9,19),rival],
                     [exact,dict(rival,motifs='GCT')], [exact,dict(rival,motifs='GCN')],
                     [exact,dict(rival,motifs='AGC,GCC')], [exact,dict(rival,motifs='CC')],
                     [exact,rival,target('other',10,18)]]:
            r=BUILD([P],hits)
            self.assertTrue(parse(r['catalog_pairs.tsv']))
            self.assertTrue(all(x['rc5_active']==x['active'] for x in parse(r['catalog_overlap.tsv'])))

    def test_frozen_registry(self):
        c=parse((ROOT/'docs/catalog_coverage.tsv').read_bytes())
        overlap=parse((ROOT/'docs/catalog_overlap.tsv').read_bytes())
        pairs=parse((ROOT/'src/rnatr_scout/_measure/catalog/catalog_pairs.tsv').read_bytes())
        self.assertEqual((len(c),len({r['primary_id'] for r in c})),(80,80))
        self.assertEqual(sum(r['manual']=='1' for r in c),19)
        self.assertEqual(sum(r['best_rows']!='0' for r in c),45)
        self.assertEqual((len(pairs),len({r['primary_id'] for r in pairs})),(31,27))
        self.assertEqual({(r['primary_id'],r['alternate_id']) for r in pairs},
                         {(r['primary_id'],r['alternate_id']) for r in overlap if r['active']=='1'})
        self.assertEqual(sum(x['rc5_active']=='1' for x in overlap),33)
        self.assertEqual({x['primary_id'] for x in overlap if x['rc5_active']!=x['active']},
                         {'FTDALS1_C9orf72','HMNR7_VWA1'})
        self.assertEqual({x['primary_id'] for x in c if x['status']=='COMPETITOR_ONLY'},
                         {'FTDALS1_C9orf72','HMNR7_VWA1'})
        self.assertEqual(sum(x['rc5_status']=='RECOUNT' for x in c),29)
        self.assertTrue(all(r['manual']=='0' for r in c if int(r['active_rows'])))
