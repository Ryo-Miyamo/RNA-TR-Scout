"""20/18 bp diagnostic on every dev7 UNRESOLVED row, using its original read unit.

The caller verifies FASTA/FAI and dev7 hashes. No decision or count is revised.
A diagnostic value does not imply verified alignment geometry or locus attribution.
"""
from collections import Counter
from functools import lru_cache
import csv
from bridge import assess_table, cr, disease_arms, ds, rd, require
from why39 import PAIR, LABELS

DETAIL='general_rescue_LOCAL_ONLY.tsv.gz'
EXPORT='general_rescue.tsv'
GROUP='unresolved_reason block_geometry short20_status'.split()
LOCAL=('run_id sample_id read_id evidence_id target_source target_region_id strand raw_unit '
       'decision count_once trial_status terminal_side').split()
EXTRA='short20_start short20_end short20_n short20_runs extended_n extended_runs'.split()
OLD_HOLD={'COMPETITION','REVERSE_PAIR','DIFFERENT_PROJECTED','STANDARD_CONFLICT','STRONG_END_MOVED'}

def _reference(stream,fai):
    index={}
    with fai.open(encoding='ascii') as f:
        for line in f:
            chrom,*fields=line.rstrip().split('\t')
            require(chrom not in index and len(fields)>=4,'Bad FASTA index')
            index[chrom]=tuple(map(int,fields[:4]))
    @lru_cache(maxsize=8192)
    def arms(chrom,start,end):
        entry=index[chrom]
        require(0<=start<end<=entry[0],'Invalid target coordinates')
        if start<20 or end+20>entry[0]:return None
        l=disease_arms._fetch(stream,entry,start-20,start)
        h=disease_arms._fetch(stream,entry,end,end+20)
        return (l,h) if not set(l+h)-set('ACGT') else None
    return arms

def _trial(s,rev,r,arms,extra):
    import flank_core as fc
    if r['block_geometry'] not in ('SUFFICIENT','TERMINAL'):return 'BLOCK_EXCLUDED'
    pair=arms(*cr.region(r))
    if not pair:return 'NO_REFERENCE'
    l,h=pair
    if r['strand']=='-':l,h=cr.rc(h),cr.rc(l)
    unit=r['raw_unit']
    if not unit or set(unit)-set('ACGT'):return 'INVALID_UNIT'
    ends=[]
    for width in (20,18):
        a,b=l[-width:],h[:width]
        state,x,y,*_=fc._place(a,b,s,rev)
        if state!='PLACED':return 'NO_PAIR_'+str(width)
        if fc.locate(cr.rc(b),s)[2] is not None and fc.locate(cr.rc(a)[::-1],rev)[2] is not None:
            return 'REVERSE_PAIR'
        ends.append((x,y))
    if ends[0]!=ends[1]:return 'ENDS_DIFFER'
    if min(x,len(s)-y)<20:return 'READ_EDGE'
    if cr.outside(r,[(x,y)]):return 'OFF_PROJECTION'
    if set(s[x:y])-set('ACGT'):return 'UNCERTAIN_GAP'
    val,ext=cr.measure(s,unit,x,y)
    if val[0]<2:return 'TOO_SHORT'
    extra.update(short20_start=x,short20_end=y,short20_n=val[0],short20_runs=cr.encode(val[1]),
                 extended_n=ext[0],extended_runs=cr.encode(ext[1]))
    if r['trial_status'] in OLD_HOLD or r['trial_competes'] in ('1','true'):return 'CONFLICT'
    if any(r['short_wide_'+k] not in ('.',str(v)) for k,v in [('start',x),('end',y)]):return 'END_CONFLICT'
    if val!=ext or len(val[1])!=1 or cr.outside(r,val[1]):return 'RUN_CONFLICT'
    return 'DIAGNOSTIC_ONLY'

def _locus(r):
    return (*cr.region(r),r['strand'])

class Audit:
    def __init__(self,arms):
        self.arms=arms

    def evaluate(self,seq,rows):
        pending=[r for r in rows if r['decision']=='UNRESOLVED']
        if not pending:return []
        rev=seq[::-1]
        # Include measured, review and preliminary placements from all loci.
        occupied=[]
        for r in rows:
            for col in ('run_positions','review_run_positions'):
                spans=cr.decode(r[col])
                if spans:occupied.append((_locus(r),spans))
        proposals=[]
        for r in pending:
            require(r['strand'] in ('+','-') and r['count_once']=='0' and r['support']=='UNRESOLVED'
                    and r['run_units']==r['gap_start']=='.','Inconsistent unresolved input')
            require(r['block_geometry'] in LABELS['block_geometry'] and r['short_pair_status']!='PAIRED'
                    and PAIR.get(r['short_pair_status'])==r['unresolved_reason'],'Unknown failure label')
            extra=dict.fromkeys(EXTRA,'.')
            extra.update({k:r[k] for k in LOCAL+GROUP[:2]})
            extra['short20_status']=_trial(seq,rev,r,self.arms,extra)
            spans=cr.decode(extra['short20_runs'])
            where=_locus(r)
            proposals.append((where,spans,extra))
            if spans:occupied.append((where,spans))
        # Symmetric veto also for two new proposals. No first-row preference.
        out=[]
        for where,spans,extra in proposals:
            if spans and any(where!=locus and cr.overlaps(spans,hits) for locus,hits in occupied):
                extra['short20_status']='CATALOG_CONFLICT'
            out.append(extra)
        return out

def run(table,fq,fa,fai,out):
    """Write local details and anonymous categorical counts into an existing directory."""
    ds.Engine()  # Verify and import frozen dev7 modules before using flank_core.
    counts=Counter(source_rows=0,reads_with_candidates=0,unresolved=0,found=0,diagnostic_only=0)
    groups,found,status=Counter(),Counter(),Counter()
    with fa.open('rb') as stream, rd.open_text(table) as src, \
         rd.detail_writer(out,False,'general_rescue',LOCAL+GROUP+EXTRA) as wr:
        audit=Audit(_reference(stream,fai))
        for r in assess_table(audit,src,fq,counts):
            wr.writerow(r)
            key=tuple(r[k] for k in GROUP)
            groups[key]+=1
            measured=r['short20_n']!='.'
            found[key]+=int(measured)
            counts['unresolved']+=1
            if counts['unresolved']%10000==0:print('Reviewing unresolved general candidates',counts['unresolved'],'records',flush=True)
            counts['found']+=int(measured)
            status[r['short20_status']]+=1
            counts['diagnostic_only']+=int(r['short20_status']=='DIAGNOSTIC_ONLY')
    require(sum(groups.values())==sum(status.values())==counts['unresolved'] and
            counts['diagnostic_only']<=counts['found']==sum(found.values()),'Unbalanced 20/18 audit')
    with (out/EXPORT).open('x',newline='',encoding='utf-8') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(GROUP+['rows','found'])
        for key,n in sorted(groups.items()):w.writerow([*key,n,found[key]])
    return {**counts,'statuses':dict(sorted(status.items()))}
