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
from rnasplice.inputs import sha
from rnasplice.links import DISEASE,NAMES,SCHEMA


def put(path,payload):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(payload,sort_keys=True)+'\n')
    return sha(path)


def fixture(root,legacy=False,duplicate=False):
    records=[demo._rows(i,*case) for i,case in enumerate(demo.CASES,1)]
    root.mkdir()
    dfile=root/DISEASE
    demo._write_table(dfile,[r['disease_measurements'] for r in records])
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
    meta={DISEASE:dict(bytes=dfile.stat().st_size,sha256=sha(dfile))}
    if legacy:
        put(root/'manifest.json',dict(schema='rnatr-retained-dev12-1',complete=True,fixture=True,
            disease_files=meta,shards=old,joins={}))
    else:
        h=put(base/'manifest.json',dict(schema=SCHEMA,shards=shards,joins={}))
        put(root/'QC.json',dict(complete=True,fixture=True,files=meta,shards=2,read_links_sha256=h,
                source=dict(inputs=upstream),views=dict(disease=6,disease_counted=5)))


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
