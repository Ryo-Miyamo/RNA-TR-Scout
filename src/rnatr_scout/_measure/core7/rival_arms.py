"""Flag a competing paired placement even when the chosen projection and
the strongest reference match both point to the same (potentially wrong) site.
This is a review guard, not a reassignment algorithm. An alternative must be
fully observable outside the selected gap; partially overlapping duplications
and wrong loci absent from the read may still be missed.
"""
from flank_core import distances, regions

def _endpoints(arm, seq):
    """All exclusive ends within the usual 10% edit budget, ties retained."""
    limit=len(arm)//10
    for a,b in regions(arm,seq,limit):
        for end,cost in enumerate(distances(arm,seq[a:b]),a+1):
            if cost<=limit:
                yield end

def _consistent(arm,short,seq):
    """Inner ends at both scales. Always use base coordinates in local sequence."""
    wide=set(_endpoints(arm,seq))
    if not wide:
        return set()
    if len(arm)==short:return wide
    thin=set(_endpoints(arm[-short:],seq))
    return {x for x in wide if any(y in thin for y in range(x-2,x+3))}

def _outside(s,unit,l,r,narrow):
    # Short-circuit without running Levenshtein on most flanks.
    min_arm=len(l)-len(l)//10
    if len(s)<2*(min_arm+len(unit)) or s.find(unit*2,min_arm,len(s)-min_arm)<0:
        return False
    starts=_consistent(l,narrow,s)
    if not starts:
        return False
    rev_ends=_consistent(r[::-1],narrow,s[::-1])
    if not rev_ends:
        return False
    # Earliest start and latest end supply the largest eligible interval.
    # Endpoints are intentionally permissive because this can only remove
    # automatic support. Require the exact pair of units also inside the
    # corresponding narrower boundaries, never an unrelated motif.
    left=min(starts)
    right=len(s)-min(rev_ends)
    if s.find(unit*2,left,right)<0:
        return False
    thin_left=min(y for y in _endpoints(l[-narrow:],s) if abs(y-left)<=2)
    thin_right=len(s)-min(y for y in _endpoints(r[:narrow][::-1],s[::-1]) if abs(y-len(s)+right)<=2)
    return s.find(unit*2,max(left,thin_left),min(right,thin_right))>=0

def has_rival(seq,row,left,right):
    """Check the selected branch. Inputs are in original read orientation."""
    status=row['decision']
    if status not in ('SHORT_SUPPORT','STANDARD_SUPPORT'):
        return False
    width,narrow=(100,50) if status=='STANDARD_SUPPORT' else (20,20)
    a,b=int(row['gap_start']),int(row['gap_end'])
    if min(len(left),len(right))<width or not 0<=a<b<=len(seq):
        raise ValueError('invalid supported flank geometry')
    unit=row['raw_unit']
    if not unit or unit*2 not in seq[a:b]:
        raise ValueError('supported candidate lacks two complete units')
    return any(_outside(piece,unit,left[-width:],right[:width],narrow)
               for piece in (seq[:a],seq[b:]))

def _identity(a,b):
    if len(a)!=len(b) or len(a)==0:return False
    budget=len(a)//5
    for x,y in zip(a,b):
        if x!=y:
            budget-=1
            if budget<0:return False
    return True

def _weaker_pair(s,unit,l,r,narrow):
    """Screen only: both complete arms, >=80% ungapped identity at each
    width, immediately flanking a different run. No substitution of lengths.
    The 80% setting is an exploratory veto, not an alignment acceptance limit.
    """
    k=len(unit)
    w=len(l)
    if len(s)<2*(w+k):return False
    pos=s.find(unit*2,w,len(s)-w)
    while pos!=-1:
        stop=pos+2*k
        while s.startswith(unit,stop):stop+=k
        # Primitive units preclude other phases inside consecutive copies.
        if (s[pos-k:pos]!=unit and stop+w<=len(s)
             and _identity(l[-narrow:],s[pos-narrow:pos])
             and _identity(r[:narrow],s[stop:stop+narrow])
             and _identity(l,s[pos-w:pos]) and _identity(r,s[stop:stop+w])):
            return True
        pos=s.find(unit*2,stop-k+1,len(s)-w)
    return False

def veto(seq,row,left,right):
    if row['decision'] not in ('SHORT_SUPPORT','STANDARD_SUPPORT'):return 'NONE'
    if has_rival(seq,row,left,right):return 'RIVAL_FLANK_PAIR'
    w,n=(100,50) if row['decision']=='STANDARD_SUPPORT' else (20,20)
    for s in (seq[:row['gap_start']],seq[row['gap_end']:]):
        if _weaker_pair(s,row['raw_unit'],left[-w:],right[:w],n):return 'RIVAL_LOWER_IDENTITY'
    return 'NONE'
