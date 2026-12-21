"""Two measured endpoints are required. No automatic support is assigned here."""
import csv
from collections import Counter
from functools import lru_cache
from bridge import cr,rd,ds,require,assess_table,disease_arms
from geometry9 import Geometry,_decode
import split10
import general9

def reference(fa,ix):
    with ix.open() as f:index={t[0]:tuple(map(int,t[1:5])) for t in (line.split() for line in f)}
    @lru_cache(32768)
    def fetch(chrom,x,y):
        if chrom not in index or not 0<=x<y<=index[chrom][0]:return ''
        return disease_arms._fetch(fa,index[chrom],x,y)
    return fetch

def locate_pair(s,arms,widths,r):
    import flank_core as fc
    rev=s[::-1]
    hits=[]
    for w,h in widths:
        a,b=arms[0][-w:],arms[1][:h]
        if len(a)!=w or len(b)!=h or set(a+b)-set('ACGT'):return 'NO_ARMS',None
        status,x,y,*_=fc._place(a,b,s,rev)
        if status!='PLACED':return ('NO_WIDE' if not hits else 'NO_NARROW'),None
        if x<w or len(s)-y<h:return 'READ_EDGE',None
        if fc.locate(cr.rc(b),s)[2] is not None and fc.locate(cr.rc(a)[::-1],rev)[2] is not None:
            return 'REVERSE_PAIR',None
        hits.append((x,y))
    if len(set(hits))!=1:return 'UNSTABLE',None
    if cr.outside(r,hits):return 'OFF_PROJECTION',None
    if set(s[x:y])-set('ACGT'):return 'UNCERTAIN_BASE',None
    return 'PAIRED',hits[0]

def plan(geo,r,s,fetch):
    import splice10
    if r['block_geometry']=='SPLICE_EDGE':
        status,l,h=splice10.arms(geo,r,fetch)
        if not l or not h:return status,None
        if r['strand']=='-':l,h=cr.rc(h),cr.rc(l)
        return locate_pair(s,(l,h),[(25,25),(20,20)],r)
    if r['unresolved_reason']!='WIDE_ONE_WEAK' or r['block_geometry']!='SUFFICIENT':
        return 'NOT_TARGETED',None
    p=geo.projections[r['projection_id']]
    c,a,b=cr.region(r)
    available=(a-int(p['selected_block_start']),int(p['selected_block_end'])-b)
    if r['strand']=='-':available=available[::-1]
    weak=0 if r['short_pair_status']=='WIDE_WEAK_OK' else 1
    if min(available)<25 or available[weak]<40:return 'SHORT_BLOCK',None
    wide,thin=(50,35) if available[weak]>=50 else (40,30)
    widths=[(wide,25),(thin,20)] if weak==0 else [(25,wide),(20,thin)]
    l,h=widths[0] if r['strand']=='+' else widths[0][::-1]
    sides=(fetch(c,a-l,a),fetch(c,b,b+h))
    if r['strand']=='-':sides=cr.rc(sides[1]),cr.rc(sides[0])
    return locate_pair(s,sides,widths,r)

def locus(r):return (*cr.region(r),r['strand'])
def key(r):return (r['read_id'],r['evidence_id'])
def read_rows(path):
    with rd.open_text(path) as f:yield from csv.DictReader(f,delimiter='\t')
def add_unique(tab,r):
    k=key(r)
    require(k not in tab,'duplicate input identity')
    tab[k]=r

def change(fixed,ext):
    if fixed==ext:return 'UNCHANGED'
    if len(ext[1])>1:return 'NEW_TIE'
    if not cr.overlaps(fixed[1],ext[1]):return 'OTHER_RUN'
    return 'LONGER_SAME_RUN' if ext[0]>fixed[0] else 'OTHER_CHANGE'

def group9(r):
    if r['block_geometry']=='SPLICE_EDGE':return 'SPLICE'
    if r['unresolved_reason']=='WIDE_ONE_WEAK' and r['block_geometry']=='SUFFICIENT':return 'ONE_WEAK'
    return 'OTHER'
def bucket(a):
    return 'NONE' if a in cr.MISSING else 'ONE' if int(a)==1 else 'TWO_PLUS'

ID='run_id sample_id read_id evidence_id target_source target_region_id strand'.split()
NEW='method prev_trial geometry short20_status outcome n positions gap_a gap_b extended_n extended_runs'.split()+list(split10.FIELDS)
END='measurement_class decision change n_before n_after positions_before positions_after'.split()+list(split10.FIELDS)
PANEL='gene primary_id disease_decision attribution boundary_source target_geometry new_trial native_trial_n disease_trial_n disease_trial_check'.split()+list(split10.FIELDS)

def record(r,fields,**kw):
    return {k:kw.get(k,r.get(k,'.')) for k in ID+fields}

def safety(geo,r,s,span):
    return split10.classify(geo,r,s,*(span if span else (None,None)))


def target_geometry(geo,r,s):
    if r['block_geometry']!='INCOMPLETE_TARGET':return r['block_geometry']
    p=geo.projections[r['projection_id']]
    a=geo.alignments[r['read_id']][p['best_alignment_id']]
    try:blocks,_,_=_decode(a,len(s))
    except ValueError:return 'UNKNOWN_BLOCKS'
    _,x,y=cr.region(r)
    edge=x<blocks[0][0] or y>blocks[-1][1]
    splice=any(left[1]<y and x<right[0] for left,right in zip(blocks,blocks[1:]))
    if edge and splice:return 'TARGET_END_AND_N'
    if splice:return 'TARGET_CROSSES_N'
    if edge:return 'TARGET_PAST_ALIGNMENT'
    return 'OTHER_PARTIAL'

def recount(d,s,t):
    extra=dict(new_trial='NOT_TESTED',native_trial_n='.',disease_trial_n='.',disease_trial_check='.')
    if t is None:return extra
    extra.update(new_trial=t['outcome'],native_trial_n=t['n'])
    if t['gap_a']=='.' or d['disease_read_unit'] in cr.MISSING:return extra
    fixed,ext=cr.measure(s,d['disease_read_unit'],int(t['gap_a']),int(t['gap_b']))
    extra['disease_trial_n']=fixed[0]
    extra['disease_trial_check']=('FEWER_THAN_TWO' if fixed[0]<2 else 'MULTIPLE' if len(fixed[1])!=1 else
        'EXTENDS' if ext!=fixed else 'MATCHES_NATIVE' if cr.decode(t['positions'])==fixed[1] else 'DIFFERENT')
    return extra

class Audit:
    def __init__(self,geo,fetch,pan,warn,prior,wr):
        self.geo,self.fetch=geo,fetch
        self.pan,self.warn,self.prior,self.wr=pan,warn,prior,wr
        self.counts=Counter()
        self.aggs={k:Counter() for k in GROUPS}
    def log(self,tag,info):
        self.wr[tag].writerow(info)
        self.aggs[tag][tuple(str(info[k]) for k in GROUPS[tag])]+=1
        self.counts[tag]+=1
    def observe(self,s,r,t):
        if key(r) in self.pan:
            d=self.pan.pop(key(r))
            require(r['target_region_id']==d['primary_id'],'panel join')
            span=None
            src='NO_UNIQUE'
            if d['closed_n']!='.':
                src='CLOSED';span=(int(d['closed_start']),int(d['closed_end']))
            elif len(cr.decode(d['short20_runs']))==1:
                src='TRIAL20';span=cr.decode(d['short20_runs'])[0]
            if span is None and t is not None and len(cr.decode(t['positions']))==1:
                src='NATIVE_TRIAL'; span=cr.decode(t['positions'])[0]
            q=safety(self.geo,r,s,span)
            q.update(recount(d,s,t),target_geometry=target_geometry(self.geo,r,s))
            self.log('disease_split',record(r,PANEL,boundary_source=src,**q,
                          **{k:d[k] for k in PANEL[:4]}))
        if r['count_once']=='1':
            self.counts['supported_source']+=1
            if key(r) not in self.warn:return
            d=self.warn.pop(key(r))
            require(d['run_positions']==r['run_positions'] and d['run_units']==r['run_units'],'extension join')
            fixed,ext=cr.value(r,s,r['raw_unit'])
            require(fixed==(int(r['run_units']),cr.decode(r['run_positions'])) and fixed!=ext,'extension not reproduced')
            q=safety(self.geo,r,s,fixed[1][0] if len(fixed[1])==1 else None)
            self.log('changed_ends',record(r,END,change=change(fixed,ext),n_before=fixed[0],n_after=ext[0],
                positions_before=cr.encode(fixed[1]),positions_after=cr.encode(ext[1]),**q))
    def evaluate(self,s,rows):
        trials=[];hits=[]
        for r in rows:
            for col in ('run_positions','review_run_positions'):
                if r[col]!='.':hits.append((locus(r),cr.decode(r[col])))
            if r['decision']!='UNRESOLVED':continue
            tag=group9(r)
            last,runs=self.prior.pop(key(r))
            self.counts['unresolved']+=1
            if runs!='.':hits.append((locus(r),cr.decode(runs)))
            if tag=='OTHER':continue
            if self.counts['attempted'] and self.counts['attempted']%10000==0:print('Additional checks',self.counts['attempted'],'records',flush=True)
            self.counts['attempted']+=1
            data=record(r,NEW,method=tag,prev_trial=r['trial_status'],short20_status=last,geometry=r['block_geometry'])
            trials.append((r,data))
            status,pair=plan(self.geo,r,s,self.fetch)
            data['outcome']=status
            if not pair:continue
            a,b=pair
            data.update(gap_a=a,gap_b=b)
            u=r['raw_unit']
            if not u or set(u)-set('ACGT'):
                data['outcome']='UNIT_HOLD';continue
            fixed,ext=cr.measure(s,u,a,b)
            n,spans=fixed
            if n<2:
                data['outcome']='TOO_SHORT';continue
            self.counts['numeric_'+tag]+=1
            data.update(n=n,positions=cr.encode(spans),extended_n=ext[0],extended_runs=cr.encode(ext[1]))
            hits.append((locus(r),spans))
            if len(spans)!=1 or ext!=fixed or cr.outside(r,spans):
                data['outcome']='RUN_HOLD';continue
            x,y=spans[0]
            q=safety(self.geo,r,s,(x,y))
            data.update(q)
            if q['split_class']!='NO_SA' or not ds.map_ok(r):
                data['outcome']='ALIGNMENT_HOLD'
            elif min(x,len(s)-y)<len(u) or set(s[x-len(u):y+len(u)])-set('ACGT'):
                data['outcome']='READ_EDGE'
            elif tag=='ONE_WEAK' and any(r[k] not in ('.',str(v)) for k,v in
                    [('short_wide_start',a),('short_wide_end',b),('short_narrow_start',a),('short_narrow_end',b)]):
                data['outcome']='OLD_END_CONFLICT'
            elif last in ('CONFLICT','END_CONFLICT','RUN_CONFLICT','CATALOG_CONFLICT','REVERSE_PAIR') or r['trial_status'] in (
                    'COMPETITION','FLAGGED','DIFFERENT_PROJECTED','REVERSE_PAIR','STANDARD_CONFLICT','STRONG_END_MOVED'):
                data['outcome']='OLD_WARNING'
            elif runs!='.':
                data['outcome']='SAME_AS_20' if cr.decode(runs)==spans else 'DIFFERENT_FROM_20'
            elif r['review_reasons']!='.':
                data['outcome']='OLD_WARNING'
            else:
                data['outcome']='NEW_REVIEW'
        for r,d in trials:
            if d['outcome'] in ('NEW_REVIEW','SAME_AS_20') and any(
                ref!=locus(r) and cr.overlaps(cr.decode(d['positions']),other) for ref,other in hits):
                d['outcome']='OTHER_CATALOG'
            if d['outcome']=='NEW_REVIEW':self.counts['new_review_'+d['method']]+=1
            self.log('candidate_check',d)
        by={key(r):d for r,d in trials}
        for r in rows:self.observe(s,r,by.get(key(r)))
        return []

GROUPS={'disease_split':PANEL,'changed_ends':END[:5]+list(split10.FIELDS),'candidate_check':NEW[:5]+list(split10.FIELDS)}
COLUMNS={'disease_split':PANEL,'changed_ends':END,'candidate_check':NEW}


def execute(p7,p9,fastq,fa,ix,out):
    from contextlib import ExitStack
    ds.Engine()
    pan={};warn={};prior={};wanted=set()
    for r in read_rows(p9/'observed_LOCAL_ONLY.tsv.gz'):
        add_unique(pan,r)
        wanted.add(r['read_id'])
    for r in read_rows(p9/'general_ends_LOCAL_ONLY.tsv.gz'):
        if r['closed_status']=='EXTENSION_CHANGED':
            add_unique(warn,r)
            wanted.add(r['read_id'])
    for r in read_rows(p9/'general_rescue_LOCAL_ONLY.tsv.gz'):
        k=key(r)
        require(k not in prior,'duplicate unresolved')
        prior[k]=(r['short20_status'],r['short20_runs'])
        if group9(r)!='OTHER':wanted.add(r['read_id'])
    geo=Geometry(p7,wanted)
    q=Counter()
    with ExitStack() as stack:
        wr={tag:stack.enter_context(rd.detail_writer(out,False,tag,ID+names)) for tag,names in COLUMNS.items()}
        stream=stack.enter_context(fa.open('rb'))
        audit=Audit(geo,reference(stream,ix),pan,warn,prior,wr)
        with rd.open_text(p7/'flanks_LOCAL_ONLY.tsv.gz') as source:
            for _ in assess_table(audit,source,fastq,q):raise ValueError('unexpected rows')
        require(not pan and not warn and not prior,'unmatched dev9 observations')
    for k,ctr in audit.aggs.items():
        require(sum(ctr.values())==audit.counts[k],'aggregate balance')
        with (out/(k+'.tsv')).open('x',newline='') as f:
            w=csv.writer(f,delimiter='\t',lineterminator='\n')
            w.writerow([*GROUPS[k],'rows'])
            for g,n in sorted(ctr.items()):w.writerow([*g,n])
    return dict(q+audit.counts)
