"""RNA-TR-Scout development sidecar. No network or modification of core results."""
import argparse,csv,gzip,hashlib,io,itertools,json,multiprocessing as mp,os,sqlite3,tempfile,zipfile,time
from collections import Counter,defaultdict
from datetime import datetime
from pathlib import Path
import terminal,attribution,evidence,catalog_join
import baseinputs,flank_core,phaseqc,rnatr_units as u

VERSION='0.6.0.dev7'
JOIN='run_id sample_id read_id strand target_source target_region_id representative_locus_id projected_target_read_start projected_target_read_end'.split()
def require(x,msg):
    if not x:raise ValueError(msg)

def reference_phase(stream,index,p,unit):
    """Anchor a pure, whole-copy reference array to its leftmost base.

    Use only rotations of the given forward-strand motif. Partial arrays,
    interruptions and different families retain the original caller phase.
    No read, gene, annotation or support information influences this choice.
    """
    a,b=int(p['target_start']),int(p['target_end'])
    k=len(unit)
    if b-a<2*k or (b-a)%k:return unit
    entry=index[p['target_chrom']]
    require(0<=a<b<=entry[0],'invalid reference span')
    word=baseinputs._fetch(stream,entry,a,a+k)
    if word==unit or word not in unit+unit[:-1]:return unit
    # Bound memory even for a very long registered interval.
    step=k*1024
    for start in range(a,b,step):
        end=min(b,start+step)
        if baseinputs._fetch(stream,entry,start,end)!=word*((end-start)//k):
            return unit
    return word

def make_tasks(db,fq,projections,fa,ix,old,counters):
    index=baseinputs.load_index(ix)
    phases={}
    with fa.open('rb') as stream:
        for rid,seq in u.fastq(fq):
            counters['reads']+=1
            group=[]
            for payload, in db.execute('SELECT payload FROM events WHERE rd=? ORDER BY rowid',(rid,)):
                r,unit,mode=json.loads(payload)
                p=projections.pop(r['projection_id'])
                for key in JOIN: require(r[key]==p[key],'Projection mismatch for field '+key)
                require(int(p['read_length_bp'])==len(seq),'Read length mismatch')
                for key in ('target_chrom','target_start','target_end','best_alignment_class','best_mapq'):
                    r[key]=p[key]
                if mode=='CALLER_ROTATION':
                    key=(r['target_chrom'],r['target_start'],r['target_end'],unit)
                    if key not in phases:phases[key]=reference_phase(stream,index,p,unit)
                    if phases[key]!=unit:unit,mode=phases[key],'REFERENCE_ROTATION'
                prior=old.pop(r['evidence_id'],None)
                r['previous']='OTHER'
                r['block_geometry']=evidence.geometry(p)
                ends=(int(prior['flank_left100']),int(prior['flank_right100'])) if prior else None
                l,h,reason=baseinputs.reference_flanks(p,stream,index)
                extra=terminal.arms(p,stream,index) if reason=='BLOCK_SHORT' else ('','','NONE')
                group.append((r,unit,mode,l,h,reason,ends,extra))
            if group:
                counters['used_reads']+=1
                yield seq,group
    require(not projections,'Unmatched projections remain')

def positions(row):
    return [tuple(map(int,s.split('-'))) for s in (row['run_positions'] or '.').split(';') if s!='.']

def classify(rows):
    # Compare against other measured targets on the SAME read. Identical
    # genomic coordinates from two catalogues alone do not imply competition.
    placed=[(r,positions(r)) for r in rows if r['run_units']]
    for row in rows:row.update(other_locus=0,overlap_catalog=0,disjoint_catalog=0)
    for (i,xi),(j,xj) in itertools.combinations(placed,2):
        if all(i[k]==j[k] for k in ('target_chrom','target_start','target_end')):continue
        if any(a<d and c<b for a,b in xi for c,d in xj):
            i['other_locus']=j['other_locus']=1
            overlap=(i['target_chrom']==j['target_chrom'] and int(i['target_start'])<int(j['target_end'])
                     and int(j['target_start'])<int(i['target_end']))
            field='overlap_catalog' if overlap else 'disjoint_catalog'
            i[field]=j[field]=1
    for r in rows:
        reasons=[]
        if r['opposite_pair']:reasons.append('OPPOSITE_PAIR')
        if r['overlap_catalog']:reasons.append('OVERLAPPING_CATALOG')
        if r['disjoint_catalog']:reasons.append('DISTINCT_TARGETS')
        if r['support'] in ('BOUNDARY_CONFLICT','RUN_CONFLICT'):reasons.append(r['support'])
        if r['attribution'] not in (None,'UNIQUE_INSIDE'):reasons.append(r['attribution'])
        if r['best_alignment_class']!='primary' or not str(r['best_mapq']).isdigit() or not 20<=int(r['best_mapq'])<255:reasons.append('ALIGNMENT_REVIEW')
        if r['catalog_motif_used']!='true':reasons.append('CHECK_MOTIF')
        for key in ('weak_seed','phase_disjoint','phase_range_ge2','phase_review_changed'):
            if r[key]:reasons.append(key.upper())
        if r['support']=='UNRESOLVED':status='UNRESOLVED'
        elif reasons:status='REVIEW'
        elif r['support']=='SHORT_ONLY':status='SHORT_SUPPORT'
        else:status='STANDARD_SUPPORT'
        r.update(decision=status,review_reasons='|'.join(reasons) or '.')
    return rows

def worker(args):
    seq,group=args
    output=[]
    for r,unit,mode,l,h,reason,old_ends,extra in group:
        row=u.annotate(seq,r,unit,mode)
        row.update(phaseqc.flags(seq,row))
        row.update(flank_core.summarize_pair(seq,row,l,h,reason))
        row['prior_comparison']='NOT_TESTED'
        if old_ends:
            ends=(row['std_gap_start'],row['std_gap_end'])
            row['prior_comparison']='SAME' if ends==old_ends else 'UNAVAILABLE' if ends[0] is None else 'DIFFERENT'
        output.append(row)
    classify(output)
    for row,task in zip(output,group):
        row.update(dev3_decision=row['decision'],dev3_reasons=row['review_reasons'],
            dev3_support=row['support'],dev3_short_status=row['short_pair_status'],
            dev3_run_units=row['run_units'],dev3_run_positions=row['run_positions'])
        x,y,side=task[-1]
        row['terminal_side']=side
        if side!='NONE':
            require(row['support']=='UNRESOLVED' and row['short_pair_status']=='BLOCK_SHORT','Recheck would replace a measurement')
            row.update(flank_core.summarize_pair(seq,row,x,y,'OK'))
    return catalog_join.annotate(seq,evidence.annotate(seq,attribution.finish(seq,classify(output)),group))

def counts(r,out):
    groups=['ALL']
    if r['previous']!='OTHER':groups.extend(['PREV_746',r['previous']])
    if r['needs_position_review']:groups.append('DEV2_REVIEW')
    if r['screen_units']>r['projected_units']: groups.append('DEV2_COUNT_CHANGE')
    if r['detached'] and r['screen_units']>r['inner_units']:groups.append('DETACHED_GAIN')
    if len(r['raw_unit'])>1 and r['screen_units']>=10:groups.append('BASE_GE10')
    if r['phase_range_ge2']:groups.append('SWING_GE2')
    if r['phase_disjoint']:groups.append('PHASE_DISJOINT')
    if r['other_locus']:groups.append('SHARED_RUN')
    if r['support']=='SHORT_ONLY' and r['std_pair_status']=='BLOCK_SHORT':groups.append('SHORT_WHEN_BLOCK_SHORT')
    if r['compound_status']==u.SPLIT:groups.append('INTERRUPTED')
    if r['sizing_status']=='EXACT_SPAN':groups.append('CORE_POINT')
    # Output only branch enums and counts. Never group by row identifiers or sequence.
    x=Counter(rows=1)
    evidence.add_counts(r,x)
    catalog_join.count(r,x)
    x['dev3/'+r['dev3_decision']]+=1
    x['transition/'+r['dev3_decision']+'/'+r['decision']]+=1
    x['terminal/'+r['terminal_side']]+=1
    x['projection_relation/'+r['projection_relation']]+=1
    x['measurement_class/'+r['measurement_class']]+=1
    if r['count_once']:x['count_once']+=1
    if r['profile_primary']:x['profile_primary']+=1
    if r['catalog_consistent_only']:x['catalog_consistent_only']+=1
    if r['terminal_side']!='NONE':
        groups.append('TERMINAL_'+r['terminal_side'])
        if r['gap_start'] is not None:x['terminal_paired']+=1
        require(r['decision'] in ('UNRESOLVED','REVIEW'),'recheck auto-promotion')
    if r['dev3_run_units'] is not None:x['dev3_measurable']+=1
    if r['profile_role']!='GENERAL':groups.append('PROFILE_'+r['profile_role'])
    for k in ['decision','support','std_pair_status','short_pair_status','prior_comparison','attribution',
              'interval_kind','screen_relation','projected_relation','std_core_ends','std_run_ends','short_run_ends','position_flag']:
        if r[k]!=None:x[k+'/'+r[k]]=1
    for k in ('weak_seed','phase_disjoint','phase_range_ge2','phase_review_changed','other_locus','opposite_pair','overlap_catalog','disjoint_catalog'):
        if r[k]:x[k]=1
    for tag in r['review_reasons'].split('|'):
        if tag!='.':x['review/'+tag]=1
    if r['std_pair_status']=='PAIRED' and r['short_pair_status']=='PAIRED':
        x['both_count/'+('SAME' if r['std_run_units']==r['short_run_units'] else 'DIFFERENT')]=1
        x['both_ends/'+('EXACT' if r['std_gap_start']==r['short_gap_start'] and r['std_gap_end']==r['short_gap_end'] else 'CHANGED')]=1
    if r['gap_start'] is not None:
        x['measurable']=1
        if r['run_units']>=2:x['multi_unit']=1
        if r['run_touches_projection']==0:x['run_off_projection']=1
        for name in ('screen','projected'):
            v=r['run_units']-r[name+'_units']
            x[name+'_vs_inside/'+('INSIDE_HIGHER' if v>0 else 'INSIDE_LOWER' if v<0 else 'EQUAL')]=1
        if r['screen_units']!=r['projected_units']:
            x['inside_count_match/'+('SCREEN' if r['run_units']==r['screen_units'] else 'PROJECTED' if r['run_units']==r['projected_units'] else 'NEITHER')]=1
    for g in groups:out[g].update(x)
    out['TIER_'+r['support']].update(x)

def write_sidecar(fq,calls,paths,fa,ix,root,dest,jobs,check_panel=True):
    out=defaultdict(Counter)
    old={}
    n_previous=len(old)
    ng=Counter()
    table=dest/'flanks_LOCAL_ONLY.tsv.gz'
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        db=sqlite3.connect(Path(tmp)/'calls.db')
        try:
            n,expected=u.populate(db,calls,u.profile_map(None),True,None,Counter())
            require(expected>0,'No eligible calls')
            wanted={json.loads(p)[0]['projection_id'] for p, in db.execute('SELECT payload FROM events')}
            require(len(wanted)==expected,'Duplicate projection IDs')
            print('Candidates',expected,'records, checking the projection table',flush=True)
            proj=baseinputs.load_projection(paths,wanted)
            assignment=terminal.attach(proj,paths)
            tasks=make_tasks(db,fq,proj,fa,ix,old,ng)
            with table.open('xb') as stream,gzip.GzipFile(filename='',mode='wb',fileobj=stream,mtime=0,compresslevel=4) as raw,io.TextIOWrapper(raw,encoding='utf-8',newline='') as f,mp.get_context('fork').Pool(jobs) as pool:
                wr=None
                progress=10000
                while chunk:=list(itertools.islice(tasks,512)):
                    for rows in pool.imap(worker,chunk,chunksize=4):
                        for r in rows:
                            # Preserve all historical column positions.
                            r['caller_purity']=r.pop('caller_purity')
                            if not wr:
                                wr=csv.DictWriter(f,fieldnames=list(r),delimiter='\t',lineterminator='\n')
                                wr.writeheader()
                            wr.writerow({k:'.' if v is None else v for k,v in r.items()})
                            counts(r,out)
                        if out['ALL']['rows']>=progress:
                            print('Checked',out['ALL']['rows'],'/',expected,flush=True)
                            progress+=10000
        finally:
            db.close()
    require(out['ALL']['rows']==expected,'Output count mismatch')
    return dict(version=VERSION,assignment=assignment,n_calls=n,n_eligible=expected,n_previous=n_previous,
                previous_unmatched=len(old),groups=out,**ng)
