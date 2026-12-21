"""Supplemental GRCh38 definitions. Never alters the caller or releases a review flag."""
import csv
from collections import defaultdict
from pathlib import Path
from functools import lru_cache
import rnatr_units as u

ROOT=Path(__file__).resolve().parent.parent/'catalog'
ALTERNATES=frozenset(('NESTED','COVERS','IDENTICAL'))
@lru_cache(maxsize=1)
def definitions():
    with (ROOT/'catalog80.tsv').open() as fh:
        ref=list(csv.DictReader(fh,delimiter='\t'))
    by_id={r['id']:r for r in ref}
    if len(by_id)!=len(ref) or len(ref)!=80:raise ValueError('expected 80 distinct loci')
    index={}
    for name,r in by_id.items():
        if int(r['end0'])-int(r['start0'])!=int(r['bp']):raise ValueError('span')
        index['STRchive',name]=(r['chrom'],r['start0'],r['end0'],r,'REFERENCE')
    selected=set()
    # Use the same generated registry as the disease adjudicator. An overlap
    # on its own never grants equivalence or removes another warning.
    with (ROOT/'catalog_pairs.tsv').open() as fh:
        for t in csv.DictReader(fh,delimiter='\t'):
            r=by_id[t['primary_id']]
            if (t['assembly'],t['primary_source'],t['chrom'],t['start'],t['end'],t['gene'],t['motif'])!=(
                    'GRCh38','STRchive',r['chrom'],r['start0'],r['end0'],r['gene'],r['unit']):
                raise ValueError('inconsistent primary definition')
            a,b=int(r['start0']),int(r['end0'])
            x,y=int(t['alt_start']),int(t['alt_end'])
            rel=('IDENTICAL' if (x,y)==(a,b) else 'INSIDE' if a<=x<y<=b else
                 'COVERS' if x<=a<b<=y else None)
            if x<0 or not rel or rel!=t['relation']:raise ValueError('inconsistent alternate interval')
            key=t['alternate_source'],t['alternate_id']
            if key in index:raise ValueError('duplicate source ID')
            selected.add(r['id'])
            index[key]=(t['chrom'],t['alt_start'],t['alt_end'],r,'NESTED' if rel=='INSIDE' else rel)
    return index,selected

def signature(seq,unit,a,b):
    """Re-evaluate all bounded runs, retaining all ties at both stages."""
    if not 0<=a<b<=len(seq):raise ValueError('gap')
    u.canon(unit)
    k=len(unit)
    inner=seq[a:b]
    seeds={(a+i,a+j) for i,j in u._tracts(inner,unit,0,b-a,0,b-a)}
    ext=set()
    for i,j in seeds:
        while i>=k and seq.startswith(unit,i-k):i-=k
        while seq.startswith(unit,j):j+=k
        ext.add((i,j))
    def best(spans):
        v=u._best(spans)
        return ((v[0][1]-v[0][0])//k if v else 0, u._pack(v))
    return (*best(seeds),*best(ext))

def identify(row):
    index,selected=definitions()
    key=row['target_source'],row['target_region_id']
    hit=index.get(key)
    if not hit:return 'OTHER',None
    chrom,x,y,r,kind=hit
    if (row['target_chrom'],str(row['target_start']),str(row['target_end']))!=(chrom,x,y):
        return 'COORDINATE_MISMATCH',None
    if kind=='REFERENCE' and r['id'] in selected:kind='PRIMARY'
    return kind,r

def compare(items,extended):
    first=[r for r in items if r['catalog_role']=='PRIMARY']
    if len(first)!=1 or first[0]['profile_bounded_n'] is None:return 'NO_PRIMARY'
    r=first[0]
    alts=[s for s in items if s['catalog_role'] in ALTERNATES and s['profile_bounded_n'] is not None]
    if not alts:return 'NO_COMPARATOR'
    if any(s['strand']!=r['strand'] for s in items):return 'STRAND'
    key='profile_extended_' if extended else 'profile_bounded_'
    ref=(r[key+'n'],r[key+'runs'])
    alt={(s[key+'n'],s[key+'runs']) for s in alts}
    if len(alt)>1:return 'COMPARATOR_CONFLICT'
    other=next(iter(alt))
    if ref[0]!=other[0]:return 'COUNT'
    if not ref[0]:return 'BOTH_ZERO'
    return 'SAME' if ref==other else 'POSITION'

def annotate(seq,rows):
    groups=defaultdict(list)
    for row in rows:
        role,r=identify(row)
        row.update(catalog_role=role,catalog_base=None,profile_read_unit=None,
                   profile_bounded_n=None,profile_bounded_runs=None,profile_extended_n=None,
                   profile_extended_runs=None,profile_pair=None,profile_pair_extended=None)
        if not r:continue
        row['catalog_base']=r['id']
        if role!='PRIMARY' and role not in ALTERNATES:continue
        group=tuple(row.get(k) for k in ('run_id','sample_id','read_id'))+(r['id'],)
        groups[group].append(row)
        if row['gap_start'] is None:continue
        if row['strand'] not in ('+','-'):raise ValueError('strand')
        unit=r['unit'] if row['strand']=='+' else u.rc(r['unit'])
        a,b=map(int,(row['gap_start'],row['gap_end']))
        n,w,m,v=signature(seq,unit,a,b)
        row.update(profile_read_unit=unit,profile_bounded_n=n,profile_bounded_runs=w,
                   profile_extended_n=m,profile_extended_runs=v)
    for group in groups.values():
        first=[r for r in group if r['catalog_role']=='PRIMARY']
        if len(first)>1:raise ValueError('duplicate primary for same sample/read/definition')
        if first:
            primary=first[0]
            primary.update(profile_pair=compare(group,False),profile_pair_extended=compare(group,True))
            # A descriptive flag only. Support is adjudicated separately.
            primary['catalog_consistent_only']=int(
                primary['profile_pair']=='SAME' and primary['decision']=='REVIEW'
                and primary['review_reasons']=='OVERLAPPING_CATALOG'
                and all(x['terminal_side']=='NONE' and x['profile_bounded_n'] is not None for x in group))
    return rows

def count(row,x):
    role=row['catalog_role']
    x['catalog_role/'+role]+=1
    if role!='PRIMARY':return
    x['primary_pairs/'+row['profile_pair']]+=1
    x['extended_pairs/'+row['profile_pair_extended']]+=1
    if row['profile_bounded_runs']!=row['profile_extended_runs']:
        x['profile_position_change']+=1
