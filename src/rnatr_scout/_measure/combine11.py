"""Merge local per-locus tables of verified disjoint read shards.

The caller verifies read partitioning. Read totals across loci cannot be
recovered from this view. The return value therefore omits reads_with_candidates.
"""
import csv
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from contextlib import closing
from reconcile11 import FILES, META, STAT, PEAK, _check, _number

MAX = [k+'_max' for k in PEAK]
HEADER = META+STAT+MAX


def _validate(c, tag):
    _check(c['observed']>0 and c['candidate_rows']>=c['observed']>=c['measured']>=c['supported']
           and c['observed']==c['supported']+c['review']+c['unresolved']+c['duplicate_only']
           and c['supported']==c['point']+c['lower_bound']==c['standard']+c['short']
           and c['confirmed']==c['confirmed_point']+c['confirmed_lower_bound']
           and c['confirmed_point']<=c['point'] and c['confirmed_lower_bound']<=c['lower_bound']
           and c['held']<=c['observed'] and c['terminal_provisional']<=c['review']
           and c['dev9_candidate']<=c['dev9_numeric']<=c['unresolved']
           and c['dev10_candidate']<=c['dev10_numeric']<=c['dev10_tested']<=c['unresolved']
           and c['dev9_candidate']+c['dev10_candidate']<=c['unresolved'],'shard counts')
    if tag=='native':
        _check(c['held']==c['held_point']+c['held_lower_bound'] and c['held']+c['confirmed']<=c['supported'],
               'shard endpoint holds')
    for name in PEAK:
        count=c['held' if name=='held_after' else name]
        present=c[name+'_max']>=0
        _check((count>0)==present or (name=='review' and not present),'shard maximum')


def _schema(db,tag):
    # Disease is indexed by the disease unit in its own table. No native
    # measurement or count participates in the disease update.
    key=['target_source','target_region_id']+(['motif_ref_forward'] if tag=='native' else [])
    db.execute('CREATE TABLE '+tag+' ('+','.join(
        [s+' TEXT NOT NULL' for s in META]+[s+' INTEGER NOT NULL' for s in STAT+MAX]+
        ['last_shard INTEGER NOT NULL','PRIMARY KEY ('+','.join(key)+')'])+') WITHOUT ROWID')
    update=([s+'='+s+'+excluded.'+s for s in STAT]+
            [s+'=max('+s+',excluded.'+s+')' for s in MAX]+['last_shard=excluded.last_shard'])
    agree=' AND '.join(s+'=excluded.'+s for s in META if s not in key)
    return ('INSERT INTO '+tag+' VALUES ('+','.join('?' for _ in range(len(HEADER)+1))+') '
            'ON CONFLICT DO UPDATE SET '+','.join(update)+' WHERE last_shard<excluded.last_shard AND '+agree)


def _add(db, tag, stmt, path, shard, sample):
    kind='LONGEST_EXACT_IN_GAP' if tag=='native' else 'DISEASE_LONGEST_EXACT_IN_GAP'
    n=0
    with path.open('rt',encoding='utf-8',newline='') as f:
        recs=csv.reader(f,delimiter='\t')
        _check(next(recs,None)==HEADER,'shard schema')
        for values in recs:
            _check(len(values)==len(HEADER),'shard row width')
            m=dict(zip(HEADER,values))
            who=m['run_id'],m['sample_id']
            if sample is None:sample=who
            _check(sample==who and all(x not in ('','.') for x in who) and m['metric']==kind
                   and _number(m['target_start'])<_number(m['target_end'])
                   and m['motif_ref_forward'] not in ('','.'),'shard source')
            c={k:_number(m[k]) for k in STAT}
            c.update({k:-1 if m[k]=='.' else _number(m[k]) for k in MAX})
            _validate(c,tag)
            args=values[:len(META)]+list(c.values())+[shard]
            _check(db.execute(stmt,args).rowcount==1,'duplicate locus or incompatible metadata')
            n+=1
    _check(n or tag=='disease','empty native summary')
    return sample


def _save(db,tag,path,report):
    order=("disease_panel!='CATALOG80',gene,observed DESC,"+
           'target_source,target_region_id,target_chrom,target_start,target_end,motif_ref_forward')
    query='SELECT '+','.join(HEADER)+' FROM '+tag+' ORDER BY '+order
    n=0
    totals=[0]*len(STAT)
    offset=len(META)+len(STAT)
    with path.open('x',newline='',encoding='utf-8') as f:
        writer=csv.writer(f,delimiter='\t',lineterminator='\n')
        writer.writerow(HEADER)
        for row in db.execute(query):
            n+=1
            for j,v in enumerate(row[len(META):offset]):
                _check(type(v) is int,'count overflow')
                totals[j]+=v
            writer.writerow([*row[:offset],*('.' if v==-1 else v for v in row[offset:])])
    report[tag+'_loci']=n
    report.update({tag+'_'+k:v for k,v in zip(STAT,totals)})


def combine(roots,out):
    """Write one local TSV per metric, never overwrite files or expose IDs."""
    paths=[Path(root).resolve(strict=True) for root in roots]
    _check(paths and len(set(paths))==len(paths),'missing or repeated shard')
    out=Path(out)
    _check(not any((out/k).exists() for k in FILES),'existing output')
    sample=None
    report={}
    seen=set()
    with TemporaryDirectory(dir=out) as tmp, closing(sqlite3.connect(str(Path(tmp)/'merge.sqlite'))) as db:
        db.execute('PRAGMA temp_store=FILE')
        db.execute('PRAGMA cache_size=-24576')
        stmts={tag:_schema(db,tag) for tag in ('native','disease')}
        with db:
            for i,root in enumerate(paths):
                for tag,name in zip(stmts,FILES):
                    path=root/name
                    stat=path.stat()
                    ident=stat.st_dev,stat.st_ino
                    _check(ident not in seen,'repeated shard file')
                    seen.add(ident)
                    sample=_add(db,tag,stmts[tag],path,i,sample)
        for tag,name in zip(stmts,FILES):
            _save(db,tag,Path(tmp)/name,report)
        for name in FILES:
            with (Path(tmp)/name).open('rb') as f, (out/name).open('xb') as dest:
                while chunk:=f.read(1<<20):
                    dest.write(chunk)
    return report
