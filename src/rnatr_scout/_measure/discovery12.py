"""Read-only candidate discovery. Ranks are flags and have no support semantics."""
import csv, gzip, heapq
from collections import Counter
from contextlib import ExitStack
from bridge import cr,rd,require
import trial12

LONG='long_repeats.tsv'
TRIAL='disease_trials_LOCAL_ONLY.tsv.gz'
ID=trial12.ID
FIELDS=('gene target_source target_region_id target_chrom target_start target_end '
        'flag_bp flag_n flag_read_unit flag_source flag_runs flag_evidence '
        'shared_read_span overlapping_targets best_alignment_class best_mapq decision count_once disease_decision disease_count_once measurement_class '
        'raw_unit run_units extended_units review_units screen_units projected_units '
        'short20_n short20_extended_n short20_status retry_method retry_n retry_extended_n retry_outcome '
        'disease_motif disease_read_unit disease_n disease_extended_n disease_short20_n '
        'disease_short20_extended_n disease_retry_n disease_retry_extended_n disease_retry_check '
        'marker_n attribution split_class unresolved_reason review_reasons disease_reasons '
        'position_flag native_end_check trial_reasons strand sample_id run_id read_id evidence_id').split()
def order(row):
    return (-int(row['flag_bp']),-int(row['flag_n']),row['target_source'],row['target_region_id'],
            row['sample_id'],row['read_id'],row['evidence_id'])
def chosen(n,u,limits):
    return n>=2 and (n>=limits[0] or n*len(u)>=limits[1])
def rank(seq,r,d,t,z,s,e,x,trials,limits):
    """Collect every qualifying row, without replacing the reported call by its peak."""
    u=r['raw_unit']
    best=None
    def add(name,n,unit,runs,confidence='DIAGNOSTIC'):
        nonlocal best
        if n in cr.MISSING or unit in cr.MISSING:return
        n=int(n)
        if not chosen(n,unit,limits):return
        size=n*len(unit)
        # A tie keeps the earliest source (disease and native calls before trial and broad screen).
        if best is not None and best[:2]>=(size,n):return
        pairs=cr.decode(runs)
        require(pairs and all(b<=len(seq) and b-a==size and seq[a:b]==unit*n for a,b in pairs),
                'discovery coordinates disagree with read: '+name)
        best=(size,n,unit,name,runs,confidence)
    du=d.get('disease_read_unit','.')
    if d:
        add('DISEASE_GAP',d['disease_n'],du,d['disease_runs'],
            'SUPPORTED_CALL' if d['disease_count_once']=='1' else 'REVIEW_ONLY')
    add('NATIVE_GAP',r['run_units'],u,r['run_positions'],
        'SUPPORTED_CALL' if r['count_once']=='1' else 'REVIEW_ONLY')
    if d:add('DISEASE_EXTENDED',d['extended_n'],du,d['extended_runs'])
    if x:add('END_RECHECK',x['n_after'],u,x['positions_after'])
    if r['extended_units']!='.':
        add('NATIVE_EXTENDED',r['extended_units'],u,r['extended_start']+'-'+r['extended_end'])
    short=extra={}
    for a in trials:
        if a['method']=='SHORT20':short=a
        else:extra=a
        add('DISEASE_'+a['method'],a['disease_trial_n'],du,a['disease_trial_runs'])
        add('DISEASE_'+a['method']+'_EXTENDED',a['disease_trial_extended_n'],du,a['disease_trial_extended_runs'])
    if s:
        add('SHORT20',s['short20_n'],u,s['short20_runs'])
        add('SHORT20_EXTENDED',s['extended_n'],u,s['extended_runs'])
    if t:
        add(t['method'],t['n'],u,t['positions'])
        add(t['method']+'_EXTENDED',t['extended_n'],u,t['extended_runs'])
    add('REVIEW',r['review_units'],u,r['review_run_positions'])
    for k in ('std','short'):
        add(k.upper()+'_PAIR',r[k+'_run_units'],u,r[k+'_run_positions'])
    add('PROJECTED',r['projected_units'],u,r['projected_runs'],'SCREEN_ONLY')
    add('SCREEN',r['screen_units'],u,r['screen_runs'],'SCREEN_ONLY')
    if best is None:return
    o={k:r.get(k,'.') for k in FIELDS}
    for k in ('gene','disease_decision','disease_count_once','disease_reasons','disease_motif',
              'disease_read_unit','disease_n','attribution'):o[k]=d.get(k,'.')
    o.update(zip(('flag_bp','flag_n','flag_read_unit','flag_source','flag_runs','flag_evidence'),best))
    o.update(short20_n=s.get('short20_n','.'),short20_extended_n=s.get('extended_n','.'),
             short20_status=s.get('short20_status','.'),retry_method=t.get('method','.'),
             retry_n=t.get('n','.'),retry_extended_n=t.get('extended_n','.'),retry_outcome=t.get('outcome','.'),
             disease_extended_n=d.get('extended_n','.'),disease_short20_n=short.get('disease_trial_n','.'),
             disease_short20_extended_n=short.get('disease_trial_extended_n','.'),
             disease_retry_n=extra.get('disease_trial_n','.'),
             disease_retry_extended_n=extra.get('disease_trial_extended_n','.'),
             disease_retry_check=extra.get('disease_trial_check','.'),native_end_check=e.get('closed_status','.'),
             trial_reasons=';'.join(a['method']+'='+a['trial_reasons'] for a in trials) or '.',
             marker_n='.',split_class=z.get('split_class',t.get('split_class','.')))
    return o

def mark_overlaps(items):
    # Separate overlapping catalogue records from distinct genomic targets.
    # This describes reuse of the same raw sequence, never resolves an assignment.
    spans=[cr.decode(r['flag_runs']) for r in items]
    for i,r in enumerate(items):
        hits=set()
        tags=set()
        for j,x in enumerate(items):
            site=(x['target_source'],x['target_region_id'])
            if i==j or (r['target_source'],r['target_region_id'])==site:continue
            if not cr.overlaps(spans[i],spans[j]):continue
            hits.add(site)
            tags.add('DISTINCT' if cr.relation(cr.region(x),cr.region(r))=='DISJOINT' else 'OVERLAPPING')
        r['shared_read_span']='|'.join(sorted(tags)) if tags else 'NONE'
        r['overlapping_targets']=len(hits)

def write_long(out,rows):
    counts=Counter(long_rows=0)
    with (out/LONG).open('x',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=FIELDS,delimiter='\t',lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow(row)
            counts['long_rows']+=1
            counts['long_shared_distinct']+=int('DISTINCT' in row['shared_read_span'])
            counts['long_native_'+row['decision']]+=1
            counts['long_disease_'+row['disease_decision'] if row['disease_decision']!='.' else 'long_general']+=1
            counts['long_basis_'+row['flag_evidence']]+=1
    return counts

def emit_trial(w,counts,records):
    for a in records:
        w.writerow(a)
        counts['trial_rows']+=1
        counts['trial_'+a['method']]+=1
        counts['trial_changed']+=int(a['disease_trial_extension']=='1')
        counts['trial_tied_after']+=int(a['disease_trial_extended_ties']!='.' and int(a['disease_trial_extended_ties'])>1)

class Sink:
    def __init__(self,target):
        self.target=target
        self.buf={}
    def writerow(self,row):
        k=row['evidence_id']
        require(k not in self.buf,'duplicate discovery key')
        self.buf[k]={a:str(b) for a,b in row.items()}
        if self.target:self.target.writerow(row)

class View:
    def __init__(self,stack,out,limits,writers):
        import impact12
        self.w={k:Sink(v) for k,v in writers.items()}
        self.limits,self.out=limits,out
        self.impact=stack.enter_context(impact12.Audit(out))
        self.tw=stack.enter_context(rd.detail_writer(out,False,'disease_trials',trial12.FIELDS))
        self.long=[]
        self.cnt=Counter(trial_rows=0)
    def consume(self,seq,rows):
        def take(name):
            row=self.w[name].buf.pop(r['evidence_id'],{})
            if row:require(all(row[k]==r[k] for k in ID[:4]),'misplaced observation')
            return row
        hits=[]
        for r in rows:
            d=take('observed')
            t=take('candidate_check')
            z=take('disease_split')
            s=take('general_rescue')
            e=take('general_ends')
            x=take('changed_ends')
            require(bool(d)==bool(z)==(r['catalog_role'] in ('PRIMARY','REFERENCE')) and
                    bool(s)==(r['decision']=='UNRESOLVED') and bool(e)==(r['count_once']=='1'),
                    'incomplete audit inputs')
            self.impact.observe(r,d or None)
            trials=trial12.records(seq,r,d,t or None,z) if d else ()
            emit_trial(self.tw,self.cnt,trials)
            row=rank(seq,r,d,t,z,s,e,x,trials,self.limits)
            if row:hits.append(row)
        mark_overlaps(hits)
        self.long.extend(hits)
        require(not any(w.buf for w in self.w.values()),'unmatched audit rows')
        return []
    def finish(self):
        self.cnt.update(write_long(self.out,sorted(self.long,key=order)))
        return {'discovery':dict(self.cnt),'impact':self.impact.finish()}

def ordered(rows):
    prev=None
    for r in rows:
        key=order(r)
        require(prev is None or key>=prev,'unsorted long repeat input')
        prev=key
        yield r

def combine(roots,out):
    import impact12
    counts=Counter(trial_rows=0)
    with rd.detail_writer(out,False,'disease_trials',trial12.FIELDS) as w:
        for p in roots:
            with gzip.open(p/TRIAL,'rt',newline='') as f:
                rows=csv.DictReader(f,delimiter='\t')
                require(rows.fieldnames==trial12.FIELDS,'trial schema mismatch')
                emit_trial(w,counts,rows)
    with ExitStack() as stack:
        inputs=[]
        for p in roots:
            rows=csv.DictReader(stack.enter_context((p/LONG).open(newline='')),delimiter='\t')
            require(rows.fieldnames==FIELDS,'long repeat schema mismatch')
            inputs.append(ordered(rows))
        counts.update(write_long(out,heapq.merge(*inputs,key=order)))
    return {'discovery':dict(counts),'impact':impact12.combine(roots,out)}
