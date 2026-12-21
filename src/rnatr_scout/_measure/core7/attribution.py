"""dev7 research decisions. Each call retains its coordinates, including every tie."""
import rnatr_units as units
# The generic pass uses only the caller's unit. Historical profile columns
# stay empty for schema compatibility. Recount registered pairs in catalog_join.
def describe(s,r):
    a,b=r['gap_start'],r['gap_end']
    r.update(profile_role='GENERAL',full_unit_runs=None,nonunit_bp=None,intervening_bp=None,
             projection_relation='UNMEASURED',htt_cag_units=None,htt_cag_runs=None,
             htt_comparison='NOT_PAIRED',count_once=0,profile_primary=0)
    if a is None:return
    if not 0<=a<b<=len(s):raise ValueError('invalid flank interval')
    u=r['raw_unit']; width=len(u)
    # Maximal exact blocks at all starts, without assuming that a gap contains only units.
    v=s[a:b]
    spans=sorted((a+i,a+j) for i,j in units._tracts(v,u,0,len(v),0,len(v)))
    if units._pack(units._best(spans))!=r['run_positions']:raise ValueError('inconsistent runs')
    r['full_unit_runs']=units._pack(spans)
    end=a;missing=0;between=[]
    for x,y in spans:
        if end!=a:between.append(max(0,x-end))
        missing+=max(0,x-end);end=max(end,y)
    r['nonunit_bp']=missing+b-end
    r['intervening_bp']=','.join(map(str,between)) or '.'
    p,q=int(r['projected_target_read_start']),int(r['projected_target_read_end'])
    best=units._best(spans)
    if not best:rel='NO_UNIT'
    elif len(best)>1:rel='TIED'
    else:
        x,y=best[0]
        rel='DISJOINT' if x>=q or y<=p else 'CONTAINS' if x<=p and q<=y else 'PARTIAL'
    r['projection_relation']=rel

def finish(seq,rows):
    """After rechecking both read ends, compare ALL rivals on this read again."""
    for r in rows:describe(seq,r)
    for r in rows:
        reasons=[] if r['review_reasons']=='.' else r['review_reasons'].split('|')
        if r['terminal_side']!='NONE':reasons.append('TERMINAL_RECHECK')
        if r['projection_relation']=='DISJOINT':reasons.append('DETACHED_RUN')
        if r['decision']!='UNRESOLVED' and reasons:r['decision']='REVIEW'
        r['review_reasons']='|'.join(dict.fromkeys(reasons)) or '.'
        r['catalog_consistent_only']=0
        r['measurement_class']='POINT' if r['sizing_status']=='EXACT_SPAN' else (
            'LOWER_BOUND' if 'LOWER_BOUND' in r['sizing_status'] else 'OTHER')
    return count_supported(rows)

def count_supported(rows):
    seen=set()
    for r in rows:r['count_once']=0
    # One technical observation per read and identical genomic interval, strand,
    # motif and run. Prefer standard over short. Never conflate distinct targets.
    for r in sorted(rows,key=lambda x:(x['decision']!='STANDARD_SUPPORT',x['evidence_id'])):
        if r['decision'] not in ('STANDARD_SUPPORT','SHORT_SUPPORT'):continue
        key=tuple(r[k] for k in ('target_chrom','target_start','target_end','strand','canonical_motif','run_positions'))
        if key not in seen:r['count_once']=1
        seen.add(key)
    return rows
