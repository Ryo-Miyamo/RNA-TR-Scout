"""Complete-unit measurements on retained calls. Never modifies the five core tables."""
import argparse, csv, gzip, hashlib, io, json, os, re, sqlite3
from collections import Counter
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

VERSION='0.6.1.dev10'
SINGLE='SINGLE_MOTIF'
SPLIT='INTERRUPTED_SINGLE_MOTIF'
ID='run_id sample_id read_id target_source target_region_id representative_locus_id evidence_id repeat_event_id caller_record_id strand'.split()
BOUNDS='projected_target_read_start projected_target_read_end candidate_window_read_start candidate_window_read_end raw_tract_start raw_tract_end'.split()
META='canonical_motif oriented_motif compound_status sizing_status lps_exact_sequence_bp'.split()
REQUIRED=ID+BOUNDS+META+'schema_version caller_version call_status integration_status materialization_status'.split()
csv.field_size_limit(32000000)

def sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for block in iter(lambda:f.read(1<<20),b''):
            h.update(block)
    return h.hexdigest()

def rc(s):
    return s.translate(str.maketrans('ACGT','TGCA'))[::-1]

@lru_cache(4096)
def canon(unit):
    if not re.fullmatch('[ACGT]{1,100}',unit) or (unit+unit).find(unit,1)<len(unit):
        raise ValueError('Expected a primitive DNA unit of length 1..100')
    return min(u[i:]+u[:i] for u in (unit,rc(unit)) for i in range(len(u)))

def _tracts(s,u,start,end,left,right):
    """All phases, including self-overlapping motifs. Seed on a complete unit."""
    k=len(u)
    hits=set()
    pos=s.find(u,start,end)
    while pos!=-1:
        a,b=pos,pos+k
        while b+k<=end and s.startswith(u,b):
            b+=k
        # A primitive unit cannot start inside two successive exact copies
        # except at the same phase. Check overlaps with the last copy.
        pos=s.find(u,b-k+1,end)
        if a-left<k:
            while a>=k and s.startswith(u,a-k):
                a-=k
        if right-b<k:
            while b+k<=len(s) and s.startswith(u,b):
                b+=k
        hits.add((a,b))
    return hits

def _best(tracts):
    size=max((b-a for a,b in tracts),default=0)
    return sorted((a,b) for a,b in tracts if b-a==size)

def _summary(hits,k):
    a,b=hits[0] if len(hits)==1 else (None,None)
    n=(hits[0][1]-hits[0][0])//k if hits else 0
    return n,a,b,len(hits)

def longest(s,u,start,end,left,right):
    return _summary(_best(_tracts(s,u,start,end,left,right)),len(u))

def _pack(hits):
    return ';'.join(f'{a}-{b}' for a,b in hits) or '.'

def _dual(tracts,k,p,q):
    """Compare complete maximal tracts before and after a 1-bp overlap filter.
    Filter before taking maxima. Retain full endpoints including all ties.
    A merely abutting tract has no base in common with [p,q).
    """
    whole=_best(tracts)
    local=_best([(a,b) for a,b in tracts if a<q and b>p])
    if not whole:
        flag='NO_COMPLETE_UNIT'
    elif not local:
        flag='NO_UNIT_TOUCHES_PRIOR'
    elif whole[0][1]-whole[0][0]>local[0][1]-local[0][0]:
        flag='LONGEST_OUTSIDE_PRIOR'
    elif local!=whole:
        flag='TIE_ACROSS_PRIOR'
    elif len(whole)>1:
        flag='MULTIPLE_BEST'
    else:
        flag='AGREE'
    return _summary(whole,k),_summary(local,k),_pack(whole),_pack(local),flag

def measure(seq,strand,unit,p,q,l,h,x,y,kind):
    """Reference-forward unit, raw read half-open coordinates."""
    if not (strand in ('+','-') and 0<=l<=p<q<=h<=len(seq) and l<=x<y<=h):
        raise ValueError('Invalid coordinates or strand')
    if kind not in (SINGLE,SPLIT):
        raise ValueError('Compound motifs need separate assessment')
    canon(unit)
    u=unit if strand=='+' else rc(unit)
    margin=max(12,min(50,(q-p)//2))
    split=kind==SPLIT
    left=split and x==p-margin and x>l
    right=split and y==q+margin and y<h
    original=_tracts(seq,u,x,y,l,h)
    pilot=_summary(_best(original),len(u))
    limited=_tracts(seq,u,x,y,x if left else l,y if right else h) if left or right else original
    first=_dual(limited,len(u),p,q)
    # Keep the inner candidate and the independent wider screen separate.
    # The wide screen must not silently replace an assigned locus length.
    expanded=_dual(_tracts(seq,u,l,h,l,h),len(u),p,q) if split else first
    inner,inner_local,inner_runs,inner_local_runs,inner_flag=first
    screen,local,screen_runs,local_runs,flag=expanded
    n,a,b,t=screen
    review=int(flag not in ('AGREE','NO_COMPLETE_UNIT'))
    return dict(raw_unit=u,inner_left=int(left),inner_right=int(right),
                outer_left=int(x==l),outer_right=int(y==h),
                pilot_units=pilot[0],inner_units=inner[0],inner_start=inner[1],inner_end=inner[2],
                inner_ties=inner[3],inner_runs=inner_runs,inner_projected_units=inner_local[0],
                inner_projected_runs=inner_local_runs,inner_position_flag=inner_flag,
                screen_units=n,screen_start=a,screen_end=b,screen_ties=t,screen_runs=screen_runs,
                projected_units=local[0],projected_start=local[1],projected_end=local[2],
                projected_ties=local[3],projected_runs=local_runs,position_flag=flag,
                needs_position_review=review,
                screen_overlaps_projection=int(a<q and b>p) if a is not None else None,
                detached=int(b<=x or a>=y) if a is not None else None,
                near_read_edge=int(a<len(u) or len(seq)-b<len(u)) if a is not None else None)

def annotate(s,r,unit,mode):
    p,q,l,h,x,y=(int(r[c]) for c in BOUNDS)
    d=measure(s,r['strand'],unit,p,q,l,h,x,y,r['compound_status'])
    flags=[]
    if d['needs_position_review']:
        flags.extend(['POSITION_REVIEW',d['position_flag']])
    if d['inner_position_flag'] not in ('AGREE','NO_COMPLETE_UNIT'):
        flags.append('INNER_POSITION_REVIEW')
    if d['inner_left'] or d['inner_right']:
        flags.append('INTERNAL_EDGE')
    if d['inner_units']>d['pilot_units']:
        flags.append('INNER_EXTENDED')
    if d['screen_units']>d['inner_units']:
        flags.append('SPLIT_WINDOW_GAIN')
    if d['detached']:
        flags.append('DETACHED_REVIEW')
    if d['screen_overlaps_projection']==0:
        flags.append('OFF_PROJECTION')
    if d['near_read_edge']:
        flags.append('READ_EDGE')
    if d['screen_ties']!=1:
        flags.append('TIED' if d['screen_ties'] else 'NO_FULL_UNIT')
    if r['sizing_status']!='EXACT_SPAN':
        flags.append('CORE_NOT_POINT')
    if mode=='CALLER_ROTATION':
        flags.append('PHASE_UNVERIFIED')
    # Retain the historical sidecar fields for readers of the v0.2.0 schema.
    # No validation-panel anchor enters measurement at any locus.
    f=dict(flank_status='NOT_REQUESTED',flank_start=None,flank_end=None,
           flank_span_bp=None,flank_longest_units=None,flank_total_units=None,flank_pure=None)
    return {**r,'unit_basis':mode,**d,**f,'qc':'|'.join(flags) or 'OK'}

def open_text(path):
    return (gzip.open if str(path).endswith('.gz') else open)(path,'rt',encoding='utf-8',newline='')

def fastq(path):
    with open_text(path) as f:
        while header:=f.readline():
            seq=f.readline().rstrip('\r\n').upper()
            sep=f.readline()
            quality=f.readline().rstrip('\r\n')
            rid=header[1:].split()
            if not header.startswith('@') or not rid or not sep.startswith('+') or not seq or len(seq)!=len(quality):
                raise ValueError('Malformed four-line FASTQ')
            yield rid[0],seq

def binding(calls,digests,unbound):
    path=calls.with_name('core_result_manifest.json')
    if not path.is_file():
        if not unbound:
            raise ValueError('Missing core manifest. Use --unbound only for research subsets.')
        return None
    m=json.loads(path.read_text())
    if (m['validation']['status']!='PASS' or m['scientific_contract']['evidence_schema']!='0.4.2'
        or m['resources']['source_reads']['sha256']!=digests['fastq']
        or not any(v.get('logical_name','') in ('general_repeat_calls.tsv','general_repeat_calls.tsv.gz')
                   and v['sha256']==digests['calls'] for v in m['artifacts'])):
        raise ValueError('Core manifest/FASTQ/calls mismatch')
    digests['manifest']=sha(path)
    return dict(core_result_manifest_sha256=digests['manifest'],
                core_evidence_schema_version='0.4.2',core_result_manifest_version=m['manifest_version'],
                run_id=m['run']['run_id'],sample_id=m['run']['sample_id'])

def profile_map(path):
    prof={}
    if path:
        with open_text(path) as src:
            rows=csv.DictReader(src,delimiter='\t')
            if rows.fieldnames!=['target_region_id','unit']:
                raise ValueError('Expected TSV header target_region_id and unit')
            for r in rows:
                key,u=r['target_region_id'],r['unit'].upper()
                if not key or key in prof:
                    raise ValueError('Empty or duplicate profile')
                canon(u)
                prof[key]=u
    return prof

def populate(db,calls,profiles,include_all,core,counts):
    db.execute('CREATE TABLE events(rd TEXT, cid TEXT PRIMARY KEY, payload TEXT)')
    db.execute('CREATE TABLE seen(rd TEXT PRIMARY KEY)')
    total=0
    pairs=set()
    with open_text(calls) as f:
        rows=csv.DictReader(f,delimiter='\t')
        if not rows.fieldnames or set(REQUIRED)-set(rows.fieldnames) or len(set(rows.fieldnames))!=len(rows.fieldnames):
            raise ValueError('Missing or duplicate v0.5.0 call columns')
        for r in rows:
            total+=1
            if None in r or any(r[k] is None for k in REQUIRED) or r['schema_version']!='0.4.2':
                raise ValueError('Malformed or unsupported call table')
            pairs.add((r['run_id'],r['sample_id']))
            if core and (r['run_id']!=core['run_id'] or r['sample_id']!=core['sample_id']):
                raise ValueError('Wrong run or sample')
            if not (r['materialization_status']=='RETAINED_PRIMARY_EVENT' and
                    r['call_status']=='PASS' and r['integration_status']=='CALLED'):
                counts['SKIP_NOT_RETAINED_PASS']+=1
                continue
            if r['caller_version']!='rnatr_general_repeat_caller_ref_v0.4.1':
                raise ValueError('Different native caller. Revalidate internal limits.')
            key=r['target_region_id']
            if key not in profiles and not include_all:
                counts['SKIP_UNPROFILED']+=1
                continue
            if r['compound_status'] not in (SINGLE,SPLIT):
                counts['SKIP_OTHER_STRUCTURE']+=1
                continue
            if key in profiles:
                unit=profiles[key]
                mode='USER_UNIT'
            else:
                raw=r['oriented_motif']
                unit=raw if r['strand']=='+' else rc(raw)
                mode='CALLER_ROTATION'
            try:
                match=canon(unit)==r['canonical_motif']
            except ValueError:
                counts['SKIP_INVALID_UNIT']+=1
                continue
            if not match:
                counts['SKIP_DIFFERENT_MOTIF']+=1
                continue
            sub={k:r[k] for k in ID+BOUNDS+META}
            db.execute('INSERT INTO events VALUES(?,?,?)',
                       (r['read_id'],r['caller_record_id'],json.dumps([sub,unit,mode],separators=(',',':'))))
    if len(pairs)>1:
        raise ValueError('Use one sample and run per invocation')
    db.execute('CREATE INDEX by_read ON events(rd)')
    db.commit()
    return total,db.execute('SELECT count(*) FROM events').fetchone()[0]

def run(calls,fastq_path,out,profiles=None,include_all=False,unbound=False):
    calls,fastq_path,out=map(Path,(calls,fastq_path,out))
    if out.exists() or out.is_symlink():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True,exist_ok=True)
    digests={'calls':sha(calls),'fastq':sha(fastq_path)}
    if profiles:
        digests['profiles']=sha(profiles)
    core=binding(calls,digests,unbound)
    prof=profile_map(profiles)
    # A supplied profile filters to its explicit targets unless --all is given.
    # Without a profile every eligible caller rotation is treated alike.
    include_all = profiles is None or include_all
    counts=Counter()
    qc=Counter()
    used=reported=nread=0
    with TemporaryDirectory(dir=out.parent,prefix='.units_') as tmp:
        root=Path(tmp)
        dest=root/'public'
        dest.mkdir()
        target=dest/'complete_units.tsv.gz'
        db=sqlite3.connect(root/'index.db')
        try:
            n_calls,expected=populate(db,calls,prof,include_all,core,counts)
            if not expected:
                raise ValueError('No eligible calls in the requested profile')
            with target.open('wb') as stream, gzip.GzipFile(filename='',mode='wb',fileobj=stream,mtime=0) as raw, io.TextIOWrapper(raw,encoding='utf-8',newline='') as f:
                writer=None
                for rid,s in fastq(fastq_path):
                    nread+=1
                    active=False
                    for payload, in db.execute('SELECT payload FROM events WHERE rd=? ORDER BY rowid',(rid,)):
                        if not active:
                            db.execute('INSERT INTO seen VALUES(?)',(rid,))
                            active=True
                            used+=1
                        r,u,mode=json.loads(payload)
                        d=annotate(s,r,u,mode)
                        if writer is None:
                            writer=csv.DictWriter(f,fieldnames=list(d),delimiter='\t',lineterminator='\n')
                            writer.writeheader()
                        writer.writerow({k:'.' if v is None else v for k,v in d.items()})
                        reported+=1
                        counts[mode]+=1
                        counts['POSITION_'+d['position_flag']]+=1
                        counts[r['compound_status']+'_'+d['position_flag']]+=1
                        if d['screen_units']>d['projected_units']:
                            counts['SHORTER_OR_ABSENT_OVER_PROJECTION']+=1
                            if r['sizing_status']=='EXACT_SPAN':
                                counts['POINT_WITH_SHORTER_OR_ABSENT_OVER_PROJECTION']+=1
                        if d['screen_units']>d['inner_units'] and d['detached']:
                            counts['SCREEN_GAIN_DETACHED']+=1
                        if d['needs_position_review'] and r['sizing_status']=='EXACT_SPAN':
                            counts['REVIEW_CORE_POINT']+=1
                        counts[r['compound_status']]+=1
                        counts['FLANK_'+d['flank_status']]+=1
                        if d['inner_units']>d['pilot_units']:
                            counts['INNER_GAIN']+=1
                        if d['screen_units']>d['inner_units']:
                            counts['SCREEN_GAIN']+=1
                        qc.update(d['qc'].split('|'))
                        if d['inner_left'] or d['inner_right']:
                            counts['INTERNAL_EDGE_POINT' if r['sizing_status']=='EXACT_SPAN' else 'INTERNAL_EDGE_OTHER']+=1
            if reported!=expected:
                raise ValueError(f'FASTQ matched {reported}/{expected} eligible calls')
        finally:
            db.close()
        summary=dict(version=VERSION,n_calls=n_calls,n_reads=nread,n_reported=reported,n_used_reads=used,
                     counts=dict(counts),qc_counts=dict(qc),input_sha256=digests)
        manifest=dict(sidecar_name='complete_units',sidecar_schema_version='0.2.0',sidecar_software_version=VERSION,
                      created_utc=datetime.now(timezone.utc).isoformat(),core_reference=core,
                      validation_status='PASS' if core else 'UNBOUND_RESEARCH',
                      scope='identity_and_format_only',output_sha256=sha(target),include_all=include_all,
                      profiles=prof,input_sha256=digests,core_five_tables_immutable=True)
        for key,val in (('summary',summary),('manifest',manifest)):
            (dest/(key+'.json')).write_text(json.dumps(val,sort_keys=True,indent=2)+'\n')
        if out.exists():
            raise FileExistsError(out)
        os.rename(dest,out)
        return summary

def configure(parser):
    parser.add_argument('--calls',required=True,type=Path,help='general_repeat_calls.tsv[.gz]')
    parser.add_argument('--fastq',required=True,type=Path,help='Original four-line FASTQ[.gz]')
    parser.add_argument('--out',required=True,type=Path,help='New output directory')
    parser.add_argument('--profiles',type=Path,help='Limit to listed targets and use their reference-forward units (TSV columns target_region_id, unit)')
    parser.add_argument('--all',action='store_true',help='Include unlisted eligible targets using caller rotation (default without --profiles)')
    parser.add_argument('--unbound',action='store_true',help='Allow research subsets with no sibling core manifest')

def dispatch(args):
    print(json.dumps(run(args.calls,args.fastq,args.out,args.profiles,args.all,args.unbound),sort_keys=True))
    return 0

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    configure(parser)
    raise SystemExit(dispatch(parser.parse_args()))
