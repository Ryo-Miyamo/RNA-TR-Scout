"""Genomic flanks and bounded counting on raw reads. Half-open intervals.
Both flanks must be supplied in raw orientation. Never modifies core calls.
"""
import re
if __package__:
    from . import rnatr_units as units
else:
    import rnatr_units as units
NON_DNA = re.compile('[^ACGT]')
SCALES = {100:50,30:20,25:20,20:20}

def distances(p,s):
    # Bit-parallel Levenshtein; free prefix of s, end-exclusive position for every score.
    eq={}
    for j,ch in enumerate(p):eq[ch]=eq.get(ch,0)|(1<<j)
    m=len(p);top=1<<(m-1);mask=(1<<m)-1
    vp=mask; vn=0; d=m
    for ch in s:
        x=eq.get(ch,0)|vn
        z=(((x&vp)+vp)^vp)|x
        plus=vn|~(z|vp);minus=vp&z
        if plus&top:d+=1
        elif minus&top:d-=1
        plus=(plus<<1)&mask
        vp=((minus<<1)|~(z|plus))&mask;vn=z&plus
        yield d

def regions(p,s,k):
    """Every <=k edit path preserves at least one of k+1 disjoint seeds.
    Include k bp on both sides of its implied placement, then merge.
    """
    m=len(p)
    if len(s)<4*m:
        yield 0,len(s)
        return
    hits=[]
    for j in range(k+1):
        a,b=j*m//(k+1),(j+1)*m//(k+1)
        seed=p[a:b]
        i=s.find(seed)
        while i>=0:
            hits.append(i-a)
            if len(hits)>len(s)//m+24:
                yield 0,len(s)
                return
            i=s.find(seed,i+1)
    lo=hi=-1
    for i in sorted(hits):
        start=max(0,i-k)
        if start>hi:
            if lo>=0: yield lo,hi
            lo=start
        hi=min(len(s),i+m+k)
    if lo>=0: yield lo,hi

def locate(p,s):
    limit=len(p)//10
    hits={}
    for a,b in regions(p,s,limit+1):
        for i,d in enumerate(distances(p,s[a:b]),a+1):
            if d<=limit+1: hits[i]=d
    if not hits: return 'WEAK',None,None
    d,i=min((v,j) for j,v in hits.items())
    if d>limit: return 'WEAK',None,None
    if any(i!=j and (v==d or (abs(i-j)>5 and v<=d+1)) for j,v in hits.items()):
        return 'AMBIGUOUS',None,d
    return 'OK',i,d

def _place(a,b,seq,revseq):
    ls,x,edl=locate(a,seq)
    rs,z,edr=locate(b[::-1],revseq)
    y=len(seq)-z if z is not None else None
    status=ls+'_'+rs if (ls,rs)!=('OK','OK') else ('NONPOSITIVE' if x>=y else 'PLACED')
    return status,x,y,edl,edr

def _relation(runs,a,b,hits):
    if not runs or runs=='.':return 'NO_RUN'
    ss=[tuple(map(int,part.split('-'))) for part in runs.split(';')]
    if not all(x<y for x,y in ss): raise ValueError('Malformed run coordinates')
    if ss==hits and len(ss)==1:return 'EXACT'
    if set(ss)&set(hits):return 'SHARED_BEST'
    if any(a<=x<y<=b for x,y in ss):return 'INSIDE_OTHER'
    if any(x<b and y>a for x,y in ss):return 'CROSSES'
    return 'OUTSIDE'

def _delta(a,b,x,y):
    if x is None or x=='.':return 'NO_UNIQUE'
    x,y=int(x),int(y)
    out=max(a-x,y-b)>5
    inn=max(x-a,b-y)>5
    return 'BOTH' if out and inn else 'OUT' if out else 'IN' if inn else 'WITHIN5'

def _range(seq,u,a,b):
    # Slice first so dev2's _tracts cannot extend outside the flanks.
    inside=seq[a:b]
    hits=units._best(units._tracts(inside,u,0,len(inside),0,len(inside)))
    return [(x+a,y+a) for x,y in hits]

def assess(seq,r,left,right,reason='OK'):
    """The standard branch compares 100 and 50 bp. The short branch
    places 20 bp once. Its two legacy slots mirror that single observation.
    """
    p,q=(int(r[c]) for c in units.BOUNDS[:2])
    if not 0<=p<q<=len(seq):raise ValueError('Invalid projection')
    u=r['raw_unit'];units.canon(u)
    k=len(u)
    ans=dict(pair_status=reason,tier='NONE',left_bp=len(left),right_bp=len(right),
             wide_status='NOT_TESTED',narrow_status='NOT_TESTED',
             wide_start=None,wide_end=None,narrow_start=None,narrow_end=None,
             wide_left_ed=None,wide_right_ed=None,narrow_left_ed=None,narrow_right_ed=None,
             gap_start=None,gap_end=None,gap_bp=None,run_units=None,run_start=None,
             run_end=None,run_ties=None,run_positions=None,narrow_units=None,
             interval_kind='UNKNOWN',edge_continuation=None,scale_same_runs=None,
             attribution='UNRESOLVED',screen_relation='UNRESOLVED',projected_relation='UNRESOLVED',
             core_ends='UNRESOLVED',run_ends='UNRESOLVED',run_touches_projection=None,
             core_start_delta=None,core_end_delta=None)
    def end(status):
        ans['pair_status']=status
        return ans
    if reason!='OK': return ans
    if len(left) not in SCALES or len(right) not in SCALES:raise ValueError('Unrecognized reference length')
    ans['tier']='STANDARD' if len(left)==len(right)==100 else 'SHORT'
    if NON_DNA.search(left+right):return end('AMBIGUOUS_REFERENCE')
    rev=seq[::-1]
    for label,l,rgt in [('wide',left,right),('narrow',left[-SCALES[len(left)]:],right[:SCALES[len(right)]])]:
        if label == 'narrow' and len(left)==len(right)==20:
            for key in ('status','start','end','left_ed','right_ed'):
                ans['narrow_'+key] = ans['wide_'+key]
            continue
        status,x,y,ed1,ed2=_place(l,rgt,seq,rev)
        if status=='PLACED' and (x>=q or y<=p):status='OFF_PROJECTION'
        ans.update({label+'_'+key:v for key,v in zip(('status','start','end','left_ed','right_ed'),(status,x,y,ed1,ed2))})
    if ans['wide_status']!='PLACED':return end('WIDE_'+ans['wide_status'])
    if ans['narrow_status']!='PLACED':return end('NARROW_'+ans['narrow_status'])
    a,b,c,d=[ans[key] for key in ('wide_start','wide_end','narrow_start','narrow_end')]
    if max(abs(a-c),abs(b-d))>2:return end('SCALE_DISAGREEMENT')
    if NON_DNA.search(seq,min(a,c),max(b,d)):return end('UNCERTAIN_GAP')
    main=_range(seq,u,a,b)
    alt=_range(seq,u,c,d) if (a,b)!=(c,d) else main
    n,x,y,t=units._summary(main,k)
    extension=any((i>=k and seq.startswith(u,i-k)) or seq.startswith(u,j) for i,j in main)
    kind='NO_UNIT' if n==0 else 'CONTIGUOUS' if n*k==b-a else 'PARTIAL_OR_INTERRUPTED'
    if n==0 and main==alt:why='NO_UNIT'
    elif main!=alt:why='SCALE_SENSITIVE'
    elif t!=1:why='TIED'
    elif extension:why='CROSSES_BOUNDARY'
    elif n<2:why='ONE_UNIT'
    else:why='UNIQUE_INSIDE'
    ans.update(gap_start=a,gap_end=b,gap_bp=b-a,run_units=n,run_start=x,run_end=y,run_ties=t,
               run_positions=units._pack(main),narrow_units=units._summary(alt,k)[0],interval_kind=kind,
               edge_continuation=int(extension),scale_same_runs=int(main==alt),attribution=why,
               screen_relation=_relation(r['screen_runs'],a,b,main),
               projected_relation=_relation(r['projected_runs'],a,b,main),
               core_ends=_delta(a,b,r['raw_tract_start'],r['raw_tract_end']),
               run_ends=_delta(a,b,x,y),run_touches_projection=int(x<q and y>p) if x is not None else None,
               core_start_delta=int(r['raw_tract_start'])-a,core_end_delta=int(r['raw_tract_end'])-b)
    return end('PAIRED')

def pair_test(seq,r,left,right,reason='OK'):
    """Return both branch results, plus conflicts. Never pick the larger count.
    Two compatible branches use the standard one as a coordinate convention.
    """
    full=assess(seq,r,left,right,reason) if reason!='OK' or len(left)==len(right)==100 else assess(seq,r,'','','BLOCK_SHORT')
    short=assess(seq,r,left[-20:],right[:20],reason)
    a,b=[w['pair_status']=='PAIRED' for w in (full,short)]
    picked=full if a else short if b else None
    tag='STANDARD_ONLY' if a else 'SHORT_ONLY' if b else 'UNRESOLVED'
    if a and b:
        tag='BOTH'
        if max(abs(full[x]-short[x]) for x in ('gap_start','gap_end'))>2:
            tag='BOUNDARY_CONFLICT'
        elif full['run_positions']!=short['run_positions']:
            tag='RUN_CONFLICT'
    opposite=0
    if picked:
        # Two possible molecular orientations on the same read are a warning.
        # A projection is not required for the rival, and no rival is substituted.
        rev={**r,'projected_target_read_start':0,'projected_target_read_end':len(seq)}
        for width in ([20,100] if len(left)==len(right)==100 else [20]):
            other=assess(seq,rev,units.rc(right[:width]),units.rc(left[-width:]))
            if other['pair_status']=='PAIRED':
                opposite=1
                break
    return full,short,tag,opposite

def summarize_pair(seq,r,left,right,reason):
    full,short,tag,rival=pair_test(seq,r,left,right,reason)
    pick=None if tag in ('BOUNDARY_CONFLICT','RUN_CONFLICT','UNRESOLVED') else short if tag=='SHORT_ONLY' else full
    out=dict(support=tag,opposite_pair=rival)
    for k in ('gap_start','gap_end','gap_bp','run_units','run_positions','attribution','interval_kind','run_start','run_end','screen_relation','projected_relation','run_touches_projection'):
        out[k]=pick[k] if pick else None
    for name,branch in [('std',full),('short',short)]:
        out.update({name+'_'+key:v for key,v in branch.items() if key not in ('tier','left_bp','right_bp')})
    return out
