"""Independent endpoint evidence on one read. Never edit the source rating."""
from collections import Counter,defaultdict
from pathlib import Path
import csv
from bridge import rd, cr, ds, require, assess_table
from geometry9 import Geometry
from why39 import summarize

EXTRA='sizing_status terminal_side run_check closed_n closed_start closed_end pure_gap geometry placement terminal_check attribution supported_observed_n terminal_observed_n'.split()
def closure(s,d,r):
    """Require one whole readable unit on each side to exclude continuation."""
    u=d['disease_read_unit']
    if d['disease_n'] in cr.MISSING:return 'NO_MEASUREMENT'
    if int(d['disease_n'])<2:return 'TOO_SHORT'
    spans=cr.decode(d['disease_runs'])
    if len(spans)!=1:return 'MULTIPLE_POSITIONS'
    if (d['disease_n'],d['disease_runs'])!=(d['extended_n'],d['extended_runs']):return 'EXTENSION_CHANGED'
    x,y=spans[0]; k=len(u)
    a,b=int(r['gap_start']),int(r['gap_end'])
    require(0<=a<=x<y<=b<=len(s) and s[x:y]==u*int(d['disease_n']),'run not in read')
    if x<k or len(s)-y<k:return 'READ_EDGE'
    if set(s[x-k:y+k])-set('ACGT'):return 'AMBIGUOUS_BASE'
    if s[x-k:x]==u or s[y:y+k]==u:return 'STILL_EXTENDS'
    return 'BOTH_ENDS_SEEN'

def placement(e,s,r,name):
    import flank_core as fc
    if name not in e.arms:return 'NO_REFERENCE'
    left,right=e.arms[name]
    ref=e.registry[name]
    if ref['chrom']!=r['target_chrom'] or r['strand'] not in ('+','-'):return 'NO_REFERENCE'
    if cr.region(r) in getattr(e,'alternate_arms',{}):
        left,right=e.alternate_arms[cr.region(r)]
        ref=dict(ref,start0=r['target_start'],end0=r['target_end'])
    dl=int(ref['start0'])-int(r['target_start'])
    dr=int(r['target_end'])-int(ref['end0'])
    if min(dl,dr)<0:return 'INTERNAL_ARM'
    left,right=left[:len(left)-dl] if dl<len(left) else '',right[dr:]
    if r['strand']=='-':left,right=cr.rc(right),cr.rc(left)
    a,b=int(r['gap_start']),int(r['gap_end'])
    if str(r['opposite_pair'])!='0':return 'OPPOSITE'
    if r['support'] not in ds.TAGS:return 'NO_PAIR'
    passed=False
    for branch,widths in [('short',(25,20)),('std',(100,50))]:
        if r[branch+'_pair_status']!='PAIRED':continue
        for scale,w in zip(['wide','narrow'],widths):
            if min(len(left),len(right))<w:return 'NO_REFERENCE'
            l,h=left[-w:],right[:w]
            z=fc._place(l,h,s,s[::-1])
            cols=[branch+'_'+scale+'_'+q for q in ['start','end','left_ed','right_ed']]
            if z[0]!='PLACED' or z[1:]!=tuple(int(r[key]) for key in cols):return 'REPLAY_FAILED'
            if z[1:3]!=(a,b):return 'ENDS_DIFFER'
            if fc._place(cr.rc(h),cr.rc(l),s,s[::-1])[0]=='PLACED':return 'OPPOSITE'
            passed=True
    return 'CLEAR' if passed else 'NO_PAIR'


def terminal(e,s,rows,r,d,geo):
    """Re-evaluate terminal risk on private copies after explicit endpoint proof."""
    if r['terminal_side']=='NONE':return 'NOT_TERMINAL'
    if r['gap_start'] in cr.MISSING:return 'NO_PAIR'
    if d['disease_decision']!='REVIEW' or 'TERMINAL_RECHECK' not in cr.flags(r):return 'OTHER_STATUS'
    if geo.check(r,s)!='CLEAR':return 'ALIGNMENT_HOLD'
    if len(cr.decode(d['disease_runs']))!=1:return 'NO_UNIQUE_RUN'
    if int(d['alternate_rows'])!=int(d['alternate_measured']):return 'ALTERNATE_MISSING'
    ids=set(d['alternate_ids'].split('|'))-{'.'}
    selected=[b for b in rows if b is r or (b['target_source']=='TRExplorer' and b['target_region_id'] in ids)]
    if len(selected)!=1+int(d['alternate_rows']):return 'ALTERNATE_JOIN'
    replacement={}
    for b in selected:
        if not ds.map_ok(b) or geo.check(b,s)!='CLEAR':return 'ALIGNMENT_HOLD'
        if b['terminal_side']!=r['terminal_side'] or b['strand']!=r['strand']:return 'MIXED_TERMINALS'
        if b['block_geometry']!='TERMINAL' or b['dev3_short_status']!='BLOCK_SHORT' or b['short_pair_status']!='PAIRED' or b['support']!='SHORT_ONLY':return 'GEOMETRY_HOLD'
        if min(int(b['gap_start']),len(s)-int(b['gap_end']))<25:return 'SHORT_READ_CONTEXT'
        if placement(e,s,b,d['primary_id'])!='CLEAR':return 'PLACEMENT_HOLD'
        flags=cr.flags(b)
        if 'TERMINAL_RECHECK' not in flags:return 'MISSING_FLAG'
        remaining=flags-{'TERMINAL_RECHECK'}
        # Retain every other warning for dev8 motif/competitor/phase checks.
        replacement[id(b)]=dict(b,terminal_side='NONE',review_reasons=cr.pack(remaining),
                                decision=b['decision'] if remaining else 'SHORT_SUPPORT')
    copy=[replacement.get(id(b),b) for b in rows]
    q,=[z for z in e.assess(s,copy) if z['primary_id']==d['primary_id']]
    if not q['disease_count_once'] or q['rival_recheck']!='CLEAR':return 'REPLAY_HOLD'
    if any(str(q[k])!=str(d[k]) for k in ['disease_n','disease_runs','extended_n','extended_runs']):return 'REPLAY_CHANGED'
    return 'RECHECKED'

def classify(e,geo,s,rows,r,d):
    state=closure(s,d,r)
    extra=dict.fromkeys(EXTRA,'.')
    extra.update(run_check=state,sizing_status=r['sizing_status'],terminal_side=r['terminal_side'],
                 attribution='HELD',terminal_check='NOT_RUN')
    if state!='BOTH_ENDS_SEEN':return extra
    x,y=cr.decode(d['disease_runs'])[0]
    pair=(int(r['gap_start']),int(r['gap_end']))
    extra.update(closed_start=x,closed_end=y,closed_n=d['disease_n'],pure_gap=int(pair==(x,y)),
                 geometry=geo.check(r,s),placement=placement(e,s,r,d['primary_id']))
    screening=terminal(e,s,rows,r,d,geo)
    extra['terminal_check']=screening
    if extra['geometry']=='CLEAR' and extra['placement']=='CLEAR':
        if int(d['disease_count_once'])==1:
            extra.update(attribution='SUPPORTED_OBSERVED',supported_observed_n=d['disease_n'])
        elif screening=='RECHECKED':
            extra.update(attribution='TERMINAL_PROVISIONAL',terminal_observed_n=d['disease_n'])
    return extra


EXTRA+='trial_status short20_status short20_n short20_runs short20_geometry short20_start short20_end short20_marker'.split()
def rescue(e,geo,s,r,d,extra,rows):
    """Secondary measurement only. Never treated as a definitive locus assignment."""
    import flank_core as fc
    extra.update(trial_status=r['trial_status'],short20_status='NOT_ATTEMPTED')
    if d['disease_reasons']!='NO_PRIMARY_GAP':return
    name=d['primary_id']
    if name not in e.arms:return
    if r['block_geometry'] not in ('SUFFICIENT','TERMINAL'):
        extra.update(short20_status='BLOCK_EXCLUDED')
        return
    l,h=e.arms[name]
    if r['strand']=='-':l,h=cr.rc(h),cr.rc(l)
    rev=s[::-1]; bounds=[]
    for w in (20,18):
        a,b=l[-w:],h[:w]
        status,x,y,*_=fc._place(a,b,s,rev)
        if status!='PLACED':
            extra.update(short20_status='NO_PAIR_'+str(w))
            return
        if fc.locate(cr.rc(b),s)[2] is not None and fc.locate(cr.rc(a)[::-1],rev)[2] is not None:
            extra.update(short20_status='REVERSE_PAIR')
            return
        bounds.append((x,y))
    if bounds[0]!=bounds[1] or min(x,len(s)-y)<20 or set(s[x:y])-set('ACGT') or cr.outside(r,[(x,y)]):
        extra.update(short20_status='UNSTABLE')
        return
    u=d['disease_read_unit']
    val,ext=cr.measure(s,u,x,y)
    if val[0]<2:
        extra.update(short20_status='TOO_SHORT')
        return
    g=geo.check(dict(r,gap_start=x,gap_end=y),s)
    status='DIAGNOSTIC_ONLY'
    competitors=[b for b in rows if b is not r and (b['strand']!=r['strand'] or cr.region(b)!=cr.region(r))]
    overlap=any(cr.overlaps(val[1],cr.decode(b[k])) for b in competitors for k in ('run_positions','review_run_positions'))
    if overlap:status='CATALOG_CONFLICT'
    elif r['trial_status'] in ('COMPETITION','REVERSE_PAIR','DIFFERENT_PROJECTED','STANDARD_CONFLICT','STRONG_END_MOVED') or r.get('trial_competes') in ('1','true'):
        status='CONFLICT'
    elif any(r['short_wide_'+k] not in ('.',str(v)) for k,v in [('start',x),('end',y)]):status='END_CONFLICT'
    elif val!=ext or len(val[1])!=1 or cr.outside(r,val[1]):status='RUN_CONFLICT'
    elif g!='CLEAR':status='ALIGNMENT_HOLD'
    extra.update(short20_geometry=g,short20_status=status,short20_n=val[0],short20_runs=cr.encode(val[1]),
                 short20_start=x,short20_end=y)

class Audit:
    def __init__(self,e,geo,records):
        self.general=None
        self.e=e
        self.geo=geo
        self.known={cr.key(r,cr.KEY+('primary_id',)):r for r in records}
        require(len(self.known)==len(records),'duplicate dev8 record')
    def evaluate(self,seq,rows):
        if self.general is not None:self.general(seq,rows)
        if not any(self.e.wanted(r) for r in rows):return []
        seq=seq.upper()
        out=[]
        for d in self.e.assess(seq,rows):
            old=self.known.pop(cr.key(d,cr.KEY+('primary_id',)))
            require(all(str(d[k])==old[k] for k in ds.FIELDS),'dev8 replay mismatch')
            r,=[r for r in rows if r['evidence_id']==d['evidence_id'] and r['target_region_id']==d['primary_id']]
            extra=classify(self.e,self.geo,seq,rows,r,d)
            rescue(self.e,self.geo,seq,r,d,extra,rows)
            out.append({**old,**extra})
        return out

def replay(root,prev,fq,out,arms=None,alternate_arms=None,general=None):
    table=root/'flanks_LOCAL_ONLY.tsv.gz'
    disease=prev/'disease_LOCAL_ONLY.tsv.gz'
    with rd.open_text(disease) as f:records=list(csv.DictReader(f,delimiter='\t'))
    e=ds.Engine(arms=arms)
    e.alternate_arms=alternate_arms or {}
    geo=Geometry(root,{r['read_id'] for r in records})
    audit=Audit(e,geo,records)
    audit.general=general
    counts=Counter()
    with rd.open_text(table) as f,rd.detail_writer(out,False,'observed',list(ds.FIELDS)+EXTRA) as wr:
        for r in assess_table(audit,f,fq,counts):
            wr.writerow(r)
            counts['rows']+=1
            counts[r['attribution']]+=1
            counts[r['run_check']]+=1
            if r['short20_n']!='.':counts['short20_values']+=1
    require(not audit.known and counts['rows']==len(records),'missing dev8 row')
    return counts
