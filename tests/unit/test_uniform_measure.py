"""Regression tests for the production per-read worker and disease catalog."""
import csv
import json
import random
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing, contextmanager
from pathlib import Path
from unittest.mock import patch


MEASURE = Path(__file__).resolve().parents[2] / 'src/rnatr_scout/_measure'
NAMED = ('HD_HTT', 'TR:4-3074876-3074968:4-3074876-3074968-C')
RENAMED = ('primary_test', 'alt_test')


@contextmanager
def isolated(path):
    """The worker and disease guard use distinct bare-name Python imports."""
    old_limit = csv.field_size_limit()
    with patch.dict(sys.modules), patch.object(sys, 'path', [str(MEASURE / path), *sys.path]):
        try:
            yield
        finally:
            csv.field_size_limit(old_limit)


def candidate(units, name, strand='+', index=0):
    row = dict.fromkeys(units.REQUIRED, 'test')
    row.update(
        schema_version='0.4.2', caller_version='rnatr_general_repeat_caller_ref_v0.4.1',
        materialization_status='RETAINED_PRIMARY_EVENT', call_status='PASS',
        integration_status='CALLED', compound_status='SINGLE_MOTIF',
        sizing_status='EXACT_SPAN', strand=strand, canonical_motif='AGC',
        oriented_motif='AGC' if strand == '+' else 'GCT',
        target_region_id=name, target_source=('STRchive', 'TRExplorer')[index],
        evidence_id=str(index), caller_record_id=name + strand, catalog_motif_used='true',
    )
    row.update(zip(units.BOUNDS, (100, 136, 0, 236, 100, 136)))
    return row


def measure_pair(ids, strand):
    # Nonperiodic flanks end and start with T. CAG has 12 complete copies,
    # while the same read in the caller's rotation AGC contains only 11.
    rng = random.Random(973)
    left = ''.join(rng.choices('ACGT', k=99)) + 'T'
    right = 'T' + ''.join(rng.choices('ACGT', k=99))
    reference = (left, right)
    with isolated('core7'):
        import run_flanks as rf
        if strand == '-':
            left, right = rf.u.rc(right), rf.u.rc(left)
        seq = left + ('CAG' if strand == '+' else 'CTG') * 12 + right
        tasks = []
        for i, name in enumerate(ids):
            r = candidate(rf.u, name, strand, i)
            r.update(target_chrom='chr4', target_start='3074876',
                     target_end=('3074933', '3074968')[i],
                     best_alignment_class='primary', best_mapq='60')
            tasks.append((r, 'AGC', 'CALLER_ROTATION', left, right, 'OK', None,
                          ('', '', 'NONE')))
        rows = rf.worker((seq, tasks))
    return seq, rows, reference


def inputs(units, rows, profiles):
    with tempfile.TemporaryDirectory() as tmp:
        table = Path(tmp) / 'calls.tsv'
        with table.open('w') as stream:
            writer = csv.DictWriter(stream, units.REQUIRED, delimiter='\t')
            writer.writeheader()
            writer.writerows(rows)
        with closing(sqlite3.connect(':memory:')) as db:
            units.populate(db, table, profiles, True, None, {})
            return [json.loads(r[0]) for r in db.execute('SELECT payload FROM events')]


class UniformMeasurement(unittest.TestCase):
    def test_reference_anchor_has_no_catalog_or_gene_dependency(self):
        from io import BytesIO
        with isolated('core7'):
            import run_flanks as rf
            def rotate(sequence, unit, source, ident):
                raw = ('TT' + sequence + 'A').encode()
                index = {'demo': (len(raw), 0, len(raw), len(raw))}
                p = dict(target_chrom='demo', target_start='2', target_end=str(len(raw)-1),
                         target_source=source, target_region_id=ident)
                return rf.reference_phase(BytesIO(raw), index, p, unit)
            for source, name in [('synthetic','new'),('STRchive',NAMED[0]),('TRExplorer',NAMED[1])]:
                for seq,unit,expected in [('CAG'*44,'AGC','CAG'),('TGA'*3,'ATG','TGA'),
                        ('AT'*3,'TA','AT'), ('CAG'*2+'CAA'+'CAG'*2,'AGC','AGC'),
                        ('CAG'*2+'C','AGC','AGC'), ('CAG','AGC','AGC'),
                        ('CTG'*4,'AGC','AGC'), ('CAG'*1024+'CAA','AGC','AGC'),
                        ('AAAAN'+'A'*5,'A','A'),('TCA'*2049,'ATC','TCA')]:
                    self.assertEqual(rotate(seq,unit,source,name),expected)

    def test_reference_phase_uses_forward_then_reverse_orientation(self):
        from io import BytesIO
        with isolated('core7'):
            import run_flanks as rf
            seq = 'CAG'*12
            p = dict(target_chrom='demo', target_start=0, target_end=len(seq))
            ix = {'demo':(len(seq),0,len(seq),len(seq))}
            u = rf.reference_phase(BytesIO(seq.encode()),ix,p,'AGC')
            for strand,raw in [('+','CAG'),('-','CTG')]:
                r=rf.u.measure(raw*12,strand,u,0,36,0,36,0,36,rf.u.SINGLE)
                self.assertEqual((r['raw_unit'],r['screen_units'],r['screen_runs']),(raw,12,'0-36'))

    def test_default_basis_follows_caller_on_both_strands(self):
        with isolated('core7'):
            import rnatr_units as u
            profiles = u.profile_map(None)
            self.assertEqual(profiles, {})
            rows = [candidate(u, name, strand) for name in (NAMED[0], RENAMED[0])
                    for strand in ('+', '-')]
            data = inputs(u, rows, profiles)
            self.assertEqual(len(data), 4)
            for row, motif, mode in data:
                self.assertEqual((motif, mode), ('AGC', 'CALLER_ROTATION'))
                self.assertEqual(row['oriented_motif'], 'AGC' if row['strand'] == '+' else 'GCT')

    def test_former_marker_pair_is_not_measured(self):
        with isolated('core7'):
            import rnatr_units as u
            seq = 'A' * 86 + 'CCCTCAAGTCCTTC' + 'CAG' * 12 + 'CAACAGCCGCCACC' + 'T' * 86
            # Even an explicitly supplied unit must not enable a second marker scan.
            profiles = {name: 'CAG' for name in (NAMED[0], RENAMED[0])}
            data = inputs(u, [candidate(u, name) for name in profiles], profiles)
            self.assertEqual(len(data), 2)
            for row, motif, mode in data:
                d = u.annotate(seq, row, motif, mode)
                self.assertEqual(d['screen_units'], 12)
                self.assertEqual(mode, 'USER_UNIT')
                self.assertIn(d.get('flank_status'), (None, '.', 'NOT_REQUESTED'))
                self.assertIn(d.get('flank_longest_units'), (None, '.'))

    def test_renaming_overlapping_targets_preserves_native_decisions(self):
        for strand in ('+', '-'):
            with self.subTest(strand=strand):
                _, named, _ = measure_pair(NAMED, strand)
                _, renamed, _ = measure_pair(RENAMED, strand)
                self.assertEqual([r['catalog_role'] for r in named], ['PRIMARY', 'COVERS'])
                self.assertEqual(named[0]['profile_pair'], 'SAME')
                self.assertEqual(named[0]['profile_bounded_n'], 12)
                self.assertEqual(named[0]['profile_bounded_runs'], '100-136')
                for row, other in zip(named, renamed, strict=True):
                    self.assertEqual(row['run_units'], 11)
                    self.assertEqual(row['decision'], 'REVIEW')
                    self.assertEqual(row['count_once'], 0)
                    self.assertEqual(row['review_reasons'], 'OVERLAPPING_CATALOG')
                    for key in ('raw_unit', 'run_units', 'run_positions', 'decision', 'count_once',
                                'review_reasons', 'position_flag', 'support', 'attribution'):
                        self.assertEqual(row[key], other[key], key)

    def test_missing_alternate_never_resolves_overlap(self):
        audit = dict(third_overlaps='.',unmeasured_neighbors='.')
        for strand in ('+', '-'):
            seq, rows, arms = measure_pair(RENAMED,strand)
            r,b=[{k: '.' if v is None else str(v) for k,v in z.items()} for z in rows]
            r['review_reasons']='.'
            b.update(gap_start='.',gap_end='.',terminal_side='NONE',opposite_pair='0',position_flag='AGREE')
            with self.subTest(strand=strand), isolated('catalog'):
                import disease_support as ds
                engine=ds.Engine(arms={RENAMED[0]:arms})
                def check(alt,primary=r,n=12):
                    issues=set()
                    status=engine._resolve(seq,primary,alt,'CAG' if strand=='+' else 'CTG',
                                           (n,((100,136),)),audit,issues)
                    return status,issues
                self.assertEqual(check([]),('SINGLE',set()))
                self.assertEqual(check([b]),('SINGLE',set()))
                self.assertEqual(check([b],dict(r,review_reasons='OVERLAPPING_CATALOG')),
                                 ('CONFLICT',{'UNEXPLAINED_OVERLAP'}))
                for key,val,reason in [('raw_unit','AAA','ALT_MOTIF_FAMILY'),
                                      ('best_mapq','255','ALT_GEOMETRY'),
                                      ('terminal_side','LEFT','ALT_GEOMETRY'),
                                      ('position_flag','DISJOINT','ALT_POSITION'),
                                      ('strand','-' if strand=='+' else '+','STRAND')]:
                    self.assertEqual(check([b,dict(b,**{key:val})]),('CONFLICT',{'MISSING_ALT',reason}))
                self.assertEqual(check([b],n=13),('CONFLICT',{'MISSING_ALT','ALT_CONFLICT'}))

    def test_each_registered_pair_both_strands_with_same_and_conflicting_units(self):
        # Deliberately supply a matched read unit regardless of the catalog label.
        # This tests the production join and comparison, not mapping or prevalence.
        with (MEASURE/'catalog/catalog_pairs.tsv').open() as f:
            rules=list(csv.DictReader(f,delimiter='\t'))
        self.assertEqual(len(rules),31)
        rng=random.Random(373)
        for rule in rules:
            unit=rule['motif']
            boundary=next(x for x in 'ACGT' if x not in (unit[0],unit[-1]))
            ref=(''.join(rng.choices('ACGT',k=99))+boundary,
                 boundary+''.join(rng.choices('ACGT',k=99)))
            for strand in ('+','-'):
                with self.subTest(site=rule['alternate_id'],strand=strand):
                    with isolated('core7'):
                        import run_flanks as rf
                        left,right=ref if strand=='+' else tuple(rf.u.rc(s) for s in ref[::-1])
                        raw=unit if strand=='+' else rf.u.rc(unit)
                        seq=left+raw*12+right
                        end=100+12*len(raw)
                        tasks=[]
                        for i,(name,prefix) in enumerate([('primary_id',''),('alternate_id','alt_')]):
                            r=candidate(rf.u,rule[name],strand,i)
                            r.update(canonical_motif=rf.u.canon(unit),oriented_motif=raw,
                                     target_chrom=rule['chrom'],target_start=rule[prefix+'start'],
                                     target_end=rule[prefix+'end'],best_alignment_class='primary',best_mapq='60')
                            r.update(zip(rf.u.BOUNDS,(100,end,0,len(seq),100,end)))
                            tasks.append((r,unit,'CALLER_ROTATION',left,right,'OK',None,('','','NONE')))
                        rows=rf.worker((seq,tasks))
                        alt=tasks[1]
                        different=dict(alt[0],canonical_motif='A',oriented_motif='A' if strand=='+' else 'T')
                        mismatch=rf.worker((seq,[tasks[0],(different,'A',*alt[2:])]))
                    self.assertEqual(rows[0]['profile_pair_extended'],'SAME')
                    rows=[{k:'.' if v is None else str(v) for k,v in z.items()} for z in rows]
                    with isolated('catalog'):
                        import disease_support as ds
                        engine=ds.Engine(arms={rule['primary_id']:ref})
                        obs,=engine.assess(seq,rows)
                        self.assertEqual((obs['disease_n'],obs['disease_runs'],obs['resolution']),
                                         (12,f'100-{end}','SAME'))
                        self.assertEqual(obs['disease_count_once'],1,obs['disease_reasons'])
                        rows[1].update(raw_unit='A',canonical_motif='A')
                        with self.assertRaisesRegex(ValueError,'Native measurement mismatch'):
                            engine.assess(seq,rows)
                        altrows=[{k:'.' if v is None else str(v) for k,v in z.items()} for z in mismatch]
                        fail,=engine.assess(seq,altrows)
                        self.assertEqual(fail['disease_count_once'],0)
                        self.assertIn('ALT_MOTIF_FAMILY',fail['disease_reasons'].split('|'))

    def test_catalog_recount_requires_registered_pair(self):
        for strand in ('+', '-'):
            seq, rows, arms = measure_pair(RENAMED, strand)
            # Emulate the TSV handoff between the two isolated measurement stages.
            rows = [{k: '.' if v is None else str(v) for k, v in r.items()} for r in rows]
            with self.subTest(strand=strand), isolated('catalog'), tempfile.TemporaryDirectory() as tmp:
                import catalog_review as cr
                import disease_support as ds
                engine = ds.Engine(arms={RENAMED[0]: arms})
                engine.registry[RENAMED[0]] = dict(engine.registry[NAMED[0]], gene='TEST')
                held, = engine.assess(seq, rows)
                self.assertEqual(held['disease_count_once'], 0)
                self.assertIn('OTHER_TARGET_HIT', held['disease_reasons'].split('|'))
                with cr.PANEL.open() as stream:
                    rule, = [r for r in csv.DictReader(stream, delimiter='\t')
                             if r['primary_id'] == NAMED[0] and r['alternate_id'] == NAMED[1]]
                rule.update(primary_id=RENAMED[0], alternate_id=RENAMED[1], gene='TEST')
                table = Path(tmp) / 'pairs.tsv'
                with table.open('w') as stream:
                    writer = csv.DictWriter(stream, list(rule), delimiter='\t')
                    writer.writeheader()
                    writer.writerow(rule)
                engine.panel = cr.Panel(table)
                result, = engine.assess(seq, rows)
                self.assertEqual(result['resolution'], 'SAME')
                self.assertEqual(result['disease_count_once'], 1, result['disease_reasons'])
                self.assertEqual(result['disease_read_unit'], 'CAG' if strand == '+' else 'CTG')
                self.assertEqual((result['disease_n'], result['disease_runs']), (12, '100-136'))
                self.assertEqual([r['run_units'] for r in rows], ['11', '11'])


if __name__ == '__main__':
    unittest.main()
