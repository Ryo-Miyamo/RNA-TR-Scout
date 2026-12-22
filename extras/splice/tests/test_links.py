import csv
import gzip
import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import demo
import linked
import pc
from rnasplice.inputs import sha, SPECIFIED, validate_measurement
from rnasplice.links import DISEASE,NAMES,SCHEMA


def put(path,payload):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(payload,sort_keys=True)+'\n')
    return sha(path)


def read_rows(path):
    with gzip.open(path, 'rt', newline='') as stream:
        return list(csv.DictReader(stream, delimiter='\t'))


def classified(row):
    passed = row['specified_count_once'] == '1'
    return dict(row, specified_class='POINT' if passed else 'HELD', specified_basis='TEST',
                sizing_status='EXACT_SPAN', run_check='BOTH_ENDS_SEEN',
                closed_n=row['specified_repeat_count'], terminal_side='NONE',
                geometry='CLEAR' if passed else 'ALIGNMENT', placement='CLEAR')


def accepted(row, consensus=False):
    item=classified(row)
    counted=consensus or item['specified_class']=='POINT'
    item.update(count_status='COUNT_ONLY' if consensus else item['specified_class'],
                accepted_count=row['specified_repeat_count'] if counted else '.',
                accepted_runs=row['specified_runs'] if counted else '.',
                accepted_count_once=str(int(counted)), consensus_status='CONSENSUS20' if consensus else '.',
                consensus_check='CLEAR' if consensus else '.')
    if consensus:
        item.update(specified_class='UNRESOLVED', specified_basis='NO_PRIMARY_GAP',
                    specified_decision='UNRESOLVED', specified_count_once='0',
                    specified_repeat_count='.', specified_runs='.', specified_reasons='NO_PRIMARY_GAP',
                    extended_n='.', extended_runs='.', run_check='NO_MEASUREMENT', closed_n='.',
                    geometry='.', placement='.', attribution='HELD', supported_observed_n='.')
    return item


def fixture(root,legacy=False,duplicate=False,current=False):
    records=[demo._rows(i,*case) for i,case in enumerate(demo.CASES,1)]
    root.mkdir()
    dfile=root/(SPECIFIED if current else DISEASE)
    measurements=[r['disease_measurements'] for r in records]
    if current:
        measurements=[{('specified_repeat_count' if k=='disease_n' else k.replace('disease_', 'specified_')):
                       ('PASS_STANDARD' if v=='STANDARD_SUPPORT' else v) for k,v in row.items()}
                      for row in measurements]
    demo._write_table(dfile,measurements)
    base=root if legacy else root/'read_links'
    shards={}
    old=[]
    upstream=[]
    for i,part in enumerate([records[:2],records[2:]]):
        if duplicate and i:part=part+[records[0]]
        folder=base/f'shard_{i:03d}'
        folder.mkdir(parents=True)
        files={}
        for key,name in zip(('calls','projection','alignment'),NAMES):
            data=[r[key].copy() for r in part]
            if key=='calls':
                for x in data:x['best_alignment_class']='primary'
            f=folder/name
            demo._write_table(f,data)
            with gzip.open(f,'rb') as g:
                fields=hashlib.sha256(g.readline()).hexdigest()
            files[name]=dict(sha256=sha(f),bytes=f.stat().st_size,header_sha256=fields)
        upstream.append(dict(projection=files[NAMES[1]]['sha256'],alignment=files[NAMES[2]]['sha256']))
        h=put(folder/'manifest.json',dict(schema=SCHEMA,index=i,joins={},files=files,
               binding='NO_MEASUREMENT_MANIFEST' if legacy else 'MEASUREMENT_SHA256'))
        shards[folder.name]=h
        old.append(dict(index=i,folder=folder.name,manifest_sha256=h))
    meta={dfile.name:dict(bytes=dfile.stat().st_size,sha256=sha(dfile))}
    if legacy:
        put(root/'manifest.json',dict(schema='rnatr-retained-dev12-1',complete=True,fixture=True,
            disease_files=meta,shards=old,joins={}))
    else:
        h=put(base/'manifest.json',dict(schema=SCHEMA,shards=shards,joins={}))
        put(root/'QC.json',dict(complete=True,fixture=True,files=meta,shards=2,read_links_sha256=h,
                source=dict(inputs=upstream),views=(dict(specified=6,specified_counted=5) if current else dict(disease=6,disease_counted=5))))


class LinkTest(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.src=self.root/'src'
        self.out=self.root/'res'

    def test_layouts_and_export(self):
        fixture(self.src)
        fixture(self.root/'old',True)
        a=linked.run(self.src,self.out,2)
        b=linked.run(self.root/'old',self.root/'res2',1)
        self.assertEqual(a['pairs'],b['pairs'])
        self.assertEqual(a['pairs']['read_target_pairs'],6)
        for name in a['outputs']:
            if name!='review.html':self.assertEqual(a['outputs'][name],b['outputs'][name])
        with zipfile.ZipFile(pc.export(self.root,'test',{'pilot':(self.out,a)})) as z:
            self.assertEqual(len(z.namelist()),6)
            self.assertFalse(any(b'SYNTHETIC_01' in z.read(n) for n in z.namelist()))

    def test_wrong_fingerprint(self):
        fixture(self.src,True)
        with self.assertRaises(ValueError):linked.run(self.src,self.out,2,'f'*64)
        self.assertFalse(self.out.exists())

    def test_current_measurements_preserve_splice_tables(self):
        fixture(self.src,current=True)
        fixture(self.root/'prior')
        qpath=self.src/'QC.json'
        qc=json.loads(qpath.read_bytes())
        qc['files']['optional_review.tsv.gz']={'bytes':0}
        put(qpath,qc)
        a=linked.run(self.src,self.out,2)
        b=linked.run(self.root/'prior',self.root/'oldout',1)
        self.assertEqual(a['pairs'],b['pairs'])
        self.assertEqual(a['outputs'],b['outputs'])

    def test_current_measurements_must_match_qc(self):
        fixture(self.src,current=True)
        with (self.src/SPECIFIED).open('ab') as f:
            f.write(b'.')
        with self.assertRaisesRegex(ValueError,'measurement table mismatch'):
            linked.run(self.src,self.out,1)
        self.assertFalse(self.out.exists())

    def test_splice_uses_specified_class_and_keeps_raw_sizing(self):
        fixture(self.src,current=True)
        table=self.src/SPECIFIED
        data=[classified(row) for row in read_rows(table)]
        data[0].update(specified_decision='PASS_SHORT', measurement_class='LOWER_BOUND',
                       sizing_status='CONTEXT_LIMITED_LOWER_BOUND')
        data[1].update(specified_class='HELD', terminal_side='UPSTREAM')
        data[2].update(measurement_class='LOWER_BOUND', sizing_status='CONTEXT_LIMITED_LOWER_BOUND')
        table.unlink()
        digest=demo._write_table(table,data)
        path=self.src/'QC.json'
        qc=json.loads(path.read_bytes())
        qc.update(version='0.6.1.dev3',report_schema='specified-motif-2')
        qc['files'][SPECIFIED].update(bytes=table.stat().st_size,sha256=digest)
        put(path,qc)
        pairs=linked.run(self.src,self.out,1)['pairs']
        reads={row['read_id']:row for row in read_rows(self.out/'reads.tsv.gz')}
        short=reads['SYNTHETIC_01']
        self.assertEqual((short['measurement_class'], short['specified_class'], short['analysis_n']),
                         ('LOWER_BOUND','POINT','20'))
        self.assertEqual((short['specified_basis'], short['sizing_status']),
                         ('TEST','CONTEXT_LIMITED_LOWER_BOUND'))
        held=reads['SYNTHETIC_02']
        self.assertEqual((held['measurement_class'],held['specified_class'],held['analysis_n']),
                         ('POINT','HELD','.'))
        self.assertIn('NOT_POINT',held['pair_flags'])
        self.assertEqual([pairs[k] for k in ('numeric_qc_pass','observed_point','aligned_point',
                                             'with_pass_link')],[5,4,4,4])

    def test_dev3_missing_class_never_falls_back(self):
        fixture(self.src,current=True)
        path=self.src/'QC.json'
        qc=json.loads(path.read_bytes())
        qc.update(version='0.6.1.dev3',report_schema='specified-motif-2')
        put(path,qc)
        with self.assertRaisesRegex(ValueError,'missing fields'):
            linked.run(self.src,self.out,1)
        self.assertFalse(self.out.exists())

    def test_count_only_linkage_requires_unique_run_in_target_block(self):
        fixture(self.src,current=True)
        table=self.src/SPECIFIED
        data=[accepted(row,i in (0,2,3,4)) for i,row in enumerate(read_rows(table))]
        data[3]['accepted_runs']='0-198;210-408'
        data[4]['accepted_runs']='424-496'  # After the first N, outside the target block.
        table.unlink()
        digest=demo._write_table(table,data)
        path=self.src/'QC.json'
        qc=json.loads(path.read_bytes())
        qc.update(version='0.6.1.dev4',report_schema='specified-motif-3')
        qc['files'][SPECIFIED].update(bytes=table.stat().st_size,sha256=digest)
        qc['views']['specified_counted']=1
        put(path,qc)
        pairs=linked.run(self.src,self.out,2)['pairs']
        reads={row['read_id']:row for row in read_rows(self.out/'reads.tsv.gz')}
        good=reads['SYNTHETIC_03']
        self.assertEqual((good['specified_class'],good['count_status'],good['specified_repeat_count'],
                          good['analysis_n'],good['strict_skip']),('UNRESOLVED','COUNT_ONLY','.','42','E1>E3'))
        self.assertEqual(reads['SYNTHETIC_02']['count_status'],'POINT')
        for key,flag in (('SYNTHETIC_04','TIED_CONSENSUS_RUNS'),('SYNTHETIC_05','CONSENSUS_OUTSIDE_BLOCK')):
            self.assertIn(flag,reads[key]['pair_flags'])
            self.assertEqual((reads[key]['analysis_n'],reads[key]['n_pass']),('.','0'))
        self.assertEqual([pairs[k] for k in ('numeric_qc_pass','observed_point','aligned_point',
                                             'observed_count_only','aligned_count_only','with_pass_link')],
                         [1,1,1,4,2,3])
        links=read_rows(self.out/'junctions.tsv.gz')
        self.assertTrue(any(j['count_status']=='COUNT_ONLY' and j['pass_joint']=='1' for j in links))
        self.assertIn('Eligible consensus counts',(self.out/'review.html').read_text())

    def test_unverified_accepted_count_rejected(self):
        fixture(self.src,current=True)
        row=read_rows(self.src/SPECIFIED)[0]
        catalog=dict(gene='HTT',unit='CAG',motif_tx='CAG')
        count=accepted(row,True)
        point=accepted(row)
        for changes in (dict(accepted_count_once='0'), dict(accepted_count='1',accepted_runs='196-199'),
                        dict(consensus_check='HELD'),dict(consensus_status='UNIQUE20'),
                        dict(terminal_side='UPSTREAM'),dict(sizing_status='LOWER_BOUND_LEFT_CENSORED'),
                        dict(specified_class='HELD'),dict(specified_decision='REVIEW'),
                        dict(gap_start='196'),dict(accepted_runs='.'),dict(accepted_runs='196-253'),
                        dict(specified_repeat_count='20',specified_runs='196-256')):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate_measurement(dict(count,**changes),catalog)
        for changes in (dict(accepted_count='19'),dict(accepted_runs='197-257'),dict(count_status='HELD')):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate_measurement(dict(point,**changes),catalog)

    def test_dev5_through_dev9_censored_runs_retain_alignment_and_position_requirements(self):
        fixture(self.src,current=True)
        table=self.src/SPECIFIED
        data=[accepted(row,i in (1,3,4)) for i,row in enumerate(read_rows(table))]
        for i,row in enumerate(data):
            row.update(measurement_class='LOWER_BOUND',
                       sizing_status='LOWER_BOUND_RIGHT_CENSORED' if i in (1,2,5) else 'LOWER_BOUND_LEFT_CENSORED')
        data[3]['accepted_runs']='0-198;210-408'
        data[4]['accepted_runs']='424-496'
        table.unlink()
        digest=demo._write_table(table,data)
        path=self.src/'QC.json'
        qc=json.loads(path.read_bytes())
        qc.update(version='0.6.1.dev5',report_schema='specified-motif-3')
        qc['files'][SPECIFIED].update(bytes=table.stat().st_size,sha256=digest)
        qc['views']['specified_counted']=2
        put(path,qc)
        pairs=linked.run(self.src,self.out,1)['pairs']
        reads={row['read_id']:row for row in read_rows(self.out/'reads.tsv.gz')}
        self.assertEqual([reads[r['read_id']]['analysis_n'] for r in data],['20','42','42','.','.','.'])
        for r in data:
            read=reads[r['read_id']]
            self.assertEqual((read['measurement_class'],read['sizing_status'],read['count_status']),
                             ('LOWER_BOUND',r['sizing_status'],r['count_status']))
        self.assertIn('TIED_CONSENSUS_RUNS',reads['SYNTHETIC_04']['pair_flags'])
        self.assertIn('CONSENSUS_OUTSIDE_BLOCK',reads['SYNTHETIC_05']['pair_flags'])
        self.assertIn('LOW_MAPQ',reads['SYNTHETIC_06']['pair_flags'])
        self.assertEqual([pairs[k] for k in ('aligned_point','aligned_count_only','with_pass_link')],[2,1,3])

        for version in ('0.6.1.dev6','0.6.1.dev7','0.6.1.dev8','0.6.1.dev9','0.6.1.dev10'):
            put(path,dict(qc,version=version))
            target=self.root/version
            self.assertEqual(linked.run(self.src,target,1)['pairs'],pairs)
            for original in self.out.glob('*.tsv*'):
                self.assertEqual(sha(original),sha(target/original.name),original.name)

    def test_censoring_exception_needs_eligible_version_and_core_approval(self):
        fixture(self.src,current=True)
        row=read_rows(self.src/SPECIFIED)[0]
        catalog=dict(gene='HTT',unit='CAG',motif_tx='CAG')
        for side in ('LEFT','RIGHT'):
            for consensus in (False,True):
                r=dict(accepted(row,consensus),measurement_class='LOWER_BOUND',
                       sizing_status=f'LOWER_BOUND_{side}_CENSORED')
                for version in (None,'0.6.1.dev3','0.6.1.dev4','unknown'):
                    with self.assertRaises(ValueError):
                        validate_measurement(r.copy(),catalog,version)
                veto=dict(consensus_check='HELD') if consensus else dict(geometry='ALIGNMENT')
                for version in ('0.6.1.dev5', '0.6.1.dev6', '0.6.1.dev7', '0.6.1.dev8', '0.6.1.dev9', '0.6.1.dev10'):
                    validate_measurement(r.copy(),catalog,version)
                    for change in (veto, dict(accepted_count_once='0'),dict(terminal_side='UPSTREAM'),
                                   dict(sizing_status='LOWER_BOUND_BOTH_CENSORED'),dict(measurement_class='POINT')):
                        with self.assertRaises(ValueError):
                            validate_measurement(dict(r,**change),catalog,version)

    def test_unverified_point_rejected(self):
        fixture(self.src,current=True)
        m=classified(read_rows(self.src/SPECIFIED)[0])
        catalog=dict(gene='HTT',unit='CAG',motif_tx='CAG')
        validate_measurement(m.copy(),catalog)
        for changes in (dict(specified_count_once='0'), dict(specified_decision='REVIEW'),
                        dict(attribution='HELD',supported_observed_n='.'),
                        dict(supported_observed_n='19'), dict(closed_n='19'), dict(run_check='READ_EDGE'),
                        dict(geometry='ALIGNMENT'), dict(placement='ENDS_DIFFER'), dict(terminal_side='UPSTREAM'),
                        dict(sizing_status='LOWER_BOUND_RIGHT'), dict(specified_class='INVALID')):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate_measurement(dict(m,**changes),catalog)

    def test_mixed_report_versions_rejected(self):
        fixture(self.src,current=True)
        path=self.src/'QC.json'
        q=json.loads(path.read_bytes())
        q['files'][DISEASE]=q['files'][SPECIFIED]
        put(path,q)
        with self.assertRaisesRegex(ValueError,'one panel measurement'):
            linked.run(self.src,self.out,1)
        self.assertFalse(self.out.exists())

    def test_tamper(self):
        fixture(self.src)
        with (self.src/'read_links'/'shard_001'/NAMES[1]).open('ab') as z:z.write(b'.')
        with self.assertRaises(ValueError):linked.run(self.src,self.out,2)
        self.assertFalse(self.out.exists())

    def test_duplicate(self):
        fixture(self.src,duplicate=True)
        with self.assertRaisesRegex(ValueError,'duplicate'):linked.run(self.src,self.out,2)
        self.assertFalse(self.out.exists())

    def test_missing_child(self):
        fixture(self.src)
        (self.src/'read_links/shard_001/manifest.json').unlink()
        with self.assertRaises(ValueError):linked.run(self.src,self.out,2)
        self.assertFalse(self.out.exists())
