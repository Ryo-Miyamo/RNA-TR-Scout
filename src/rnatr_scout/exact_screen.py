"""Catalog-independent exact tandem repeats on raw FASTQ reads.

Units have minimal period k=2..6. At least ceil(90/k) complete units are
required. Maximal spans include trailing partial units (0..k-1 bases).
Coordinates are zero-based, end-exclusive, in the original read orientation.
These observations do not assign genomic loci or alter support decisions.
"""
from functools import lru_cache
import re

_COMPLEMENT = bytes.maketrans(b'ACGT', b'TGCA')
_MIN = {k: (90+k-1)//k for k in range(2,7)}
_RUN = {k: re.compile(b'|'.join(bytes([c])+b'{%d,}' % n for c in b'ACGT'))
        for k,n in _MIN.items()}
_NEEDLES = {k: tuple(bytes([c])*n for c in b'ACGT') for k,n in _MIN.items()}
_GRID12 = (b'A'*7, b'C'*7, b'G'*7, b'T'*7)
_GRID10 = (b'A'*9, b'C'*9, b'G'*9, b'T'*9)


@lru_cache(maxsize=5500)
def _family(u):
    if u in (u+u)[1:-1]:  # a shorter period divides the proposed unit
        return None
    return min(v[i:]+v[:i] for v in (u, u.translate(_COMPLEMENT)[::-1])
               for i in range(len(u))).decode('ascii')


def _period(s, k, hits):
    # In a k-periodic tract each residue class has a constant base. In a
    # run [i,j) on lane d the tract may begin k-1 bases before that run's
    # first base and must end before its first mismatch. Intersect all lanes.
    lanes=[]
    for d in range(k):
        q=s[d::k]
        runs=[]
        for needle in _NEEDLES[k]:
            i=q.find(needle)
            while i>=0:
                stop=_RUN[k].match(q,i).end()
                runs.append((d+k*i-k+1, d+k*stop))
                i=q.find(needle,stop)
        if not runs:
            return
        lanes.append(iter(sorted(runs)))
    heads=[next(it) for it in lanes]
    minimum=k*_MIN[k]
    while True:
        a=max(x for x,y in heads)
        end,j=min((y,j) for j,(x,y) in enumerate(heads))
        if end-a>=minimum:
            family=_family(s[a:a+k])
            if family:
                hits.append((a,end,family))
        item=next(lanes[j],None)
        if item is None:
            return
        heads[j]=item


def _test(s,step,patterns,periods,hits):
    # A qualifying interval covers at least floor(90/step) identical
    # samples on each grid lane since step is a multiple of every period
    # tested here. A primitive motif must contain at least two bases.
    q=s[::step]
    a,c,g,t=patterns
    if a not in q and c not in q and g not in q and t not in q:
        return
    first=next(p for p in patterns if p in q)
    q+=b''.join(s[i::step] for i in range(1,max(periods)))
    if not any(p in q for p in patterns if p!=first):
        return
    for k in periods:
        _period(s,k,hits)


def spans(seq:bytes) -> list[tuple[int,int,str]]:
    """Return sorted (start, end, canonical family) for each maximal span."""
    if len(seq)<90:
        return []
    s=seq.upper()
    hits=[]
    _test(s,12,_GRID12,(2,3,4,6),hits)
    _test(s,10,_GRID10,(5,),hits)
    return sorted(hits)

import csv
import gzip
import tempfile
from collections import Counter
from pathlib import Path

def _require(ok,reason):
    if not ok:raise ValueError(reason)

def direct(fq,out):
    # Locate all tracts before conditioning on any locus or mapping result.
    import sqlite3
    c=Counter();reads=hit_reads=0
    from contextlib import closing
    with tempfile.TemporaryDirectory(dir=out) as temp,closing(sqlite3.connect(str(Path(temp)/'seen'))) as db:
        db.execute('CREATE TABLE ids (rid BLOB PRIMARY KEY)')
        raw=out/'raw_repeats_LOCAL_ONLY.tsv.gz'
        with (gzip.open if fq.suffix.lower()==".gz" else open)(fq,"rb") as f,gzip.open(raw,'xt',encoding='utf-8',newline='') as g:
            w=csv.writer(g,delimiter='\t',lineterminator='\n')
            w.writerow('read_number read_id a b period family raw_unit units extra bp q_mean observation'.split())
            for header in f:
                pieces=header[1:].split(None,1)
                s=next(f).rstrip(b'\r\n')
                _require(header.startswith(b'@') and pieces and next(f).startswith(b'+'),'Invalid FASTQ format')
                rid=pieces[0]
                qual=next(f).rstrip(b'\r\n')
                _require(len(qual)==len(s)>0,'FASTQ sequence and quality lengths differ or the read is empty')
                reads+=1
                hits=spans(s)
                if hits:
                    db.execute('INSERT INTO ids VALUES (?)',(rid,))
                    hit_reads+=1
                for i,j,family in hits:
                    k=len(family);unit=s[i:i+k].upper()
                    units,extra=divmod(j-i,k)
                    _require((unit*(units+1))[:j-i]==s[i:j].upper(),'Cannot reconstruct the exact run')
                    w.writerow([reads,rid.decode(),i,j,k,family,unit.decode(),units,extra,j-i,
                                round(sum(qual[i:j])/(j-i)-33,2),'SCREEN_ONLY'])
                    c[k,'180_PLUS' if j-i>=180 else '90_TO_179']+=1
                if reads%250000==0:print('Reads processed',reads,flush=True)
    _require(reads>0,'Empty FASTQ file')
    with gzip.open(raw,'rb') as g:_require(sum(1 for _ in g)==sum(c.values())+1,'Unexpected row count')
    with (out/'screen_summary.tsv').open('x',encoding='utf8',newline='') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(('period','length','rows'))
        for key,num in sorted(c.items()):w.writerow((*key,num))
    return dict(reads=reads,raw_reads=hit_reads,raw_tracts=sum(c.values())),['screen_summary.tsv']


def execute(fastq,output):
    """Atomically create a new local-only results directory."""
    import os, json
    dest=Path(output).expanduser().absolute()
    if dest.exists() or dest.is_symlink():
        raise FileExistsError('Output directory already exists')
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as wd:
        root=Path(wd)/'result'
        root.mkdir(mode=0o700)
        result,_=direct(Path(fastq).expanduser(),root)
        (root/'QC.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
        if dest.exists() or dest.is_symlink():
            raise FileExistsError('Output directory already exists')
        os.rename(root,dest)
    return result
