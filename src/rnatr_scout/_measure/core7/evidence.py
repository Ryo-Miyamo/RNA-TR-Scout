"""Secondary evidence, repeat extensions, rival placements and failure modes."""
import causes,attribution,rival_arms
import flank_core as fc
from edge_continuation import extend_same_run
import rnatr_units as u

EXTRA='extended_start extended_end left_excess_bp right_excess_bp extra_units extended_units read_edge'.split()

def geometry(p):
    if any(p.get(k) in (None,'','.') for k in ('selected_block_start','selected_block_end')):
        return 'NO_BLOCK'
    x=int(p['target_start'])-int(p['selected_block_start'])
    y=int(p['selected_block_end'])-int(p['target_end'])
    if min(x,y)<0:return 'INCOMPLETE_TARGET'
    if max(x,y)<20:return 'BOTH_SHORT'
    if min(x,y)<20:
        if p.get('_internal_edge'):return 'SPLICE_EDGE'
        if p.get('_terminal_edge') in ('UPSTREAM','DOWNSTREAM'):return 'TERMINAL'
        return 'UNVERIFIED_EDGE'
    return 'SUFFICIENT'

def _recheck(seq,r,l,h):
    # The 20-bp available reference arms stay within one selected alignment block.
    if r['terminal_side']!='NONE':return 'TERMINAL_EXCLUDED'
    if min(len(l),len(h))<20:return 'BLOCK_EXCLUDED'
    if r['short_narrow_status']!='PLACED':return 'NO_PAIR20'
    a,b=r['short_narrow_start'],r['short_narrow_end']
    if any(i is not None and i!=j for i,j in
           ((r['short_wide_start'],a),(r['short_wide_end'],b))):
        return 'STRONG_END_MOVED'
    if fc.NON_DNA.search(seq,a,b):return 'INDETERMINATE'
    if r['std_pair_status'] in ('SCALE_DISAGREEMENT','WIDE_OFF_PROJECTION','NARROW_OFF_PROJECTION','WIDE_NONPOSITIVE','NARROW_NONPOSITIVE'):
        return 'STANDARD_CONFLICT'
    la,ra=l[-18:],h[:18]
    back=seq[::-1]
    if fc._place(la,ra,seq,back)[:3]!=('PLACED',a,b):return 'NO_CONFIRM18'
    if fc._place(u.rc(ra),u.rc(la),seq,back)[0]=='PLACED':return 'REVERSE_PAIR'
    if fc._place(u.rc(h[:20]),u.rc(l[-20:]),seq,back)[0]=='PLACED':return 'REVERSE_PAIR'
    spans=fc._range(seq,r['raw_unit'],a,b)
    if len(spans)!=1:return 'TIED_OR_ABSENT'
    x,y=spans[0]
    n=(y-x)//len(r['raw_unit'])
    if n<2:return 'ONE_UNIT'
    if not (x<int(r['projected_target_read_end']) and y>int(r['projected_target_read_start'])):
        return 'DETACHED'
    if r['projected_runs']!=u._pack(spans):return 'DIFFERENT_PROJECTED'
    if extend_same_run(seq,dict(raw_unit=r['raw_unit'],gap_start=a,gap_end=b,
             run_positions=u._pack(spans),run_units=n))['extra_units']:return 'BOUNDARY'
    if r['review_reasons']!='.':return 'FLAGGED'
    r.update(review_start=a,review_end=b,review_units=n,review_run_positions=u._pack(spans))
    return 'PAIR20_18'

def check_boundary(r,hit):
    """Check physical continuation independently of the priority of review labels."""
    branch={'BOTH':'std','STANDARD_ONLY':'std','SHORT_ONLY':'short'}.get(r['support'])
    if not branch or r[branch+'_pair_status']!='PAIRED':
        raise ValueError('missing paired branch for boundary check')
    # An unambiguous inner maximum can change when the flank width changes.
    # assess() labels that case SCALE_SENSITIVE even if it also crosses a boundary.
    cross=max(hit['left_excess_bp'],hit['right_excess_bp'])>0
    same=r[branch+'_scale_same_runs']
    expected=('SCALE_SENSITIVE' if same==0 else 'CROSSES_BOUNDARY' if cross
              else 'ONE_UNIT' if r['run_units']<2 else 'UNIQUE_INSIDE')
    if (same not in (0,1) or r[branch+'_edge_continuation']!=int(cross)
            or cross!=(hit['extra_units']>0) or r['attribution']!=expected
            or any(r[k]!=r[branch+'_'+k] for k in
                   ('gap_start','gap_end','run_units','run_positions','attribution'))):
        raise ValueError('boundary annotation discrepancy')
    if (cross or not same) and (r['decision']!='REVIEW' or r['count_once']):
        raise ValueError('automatic boundary promotion')

def annotate(seq,rows,group):
    occupied=[]
    for r in rows:
        if r['run_positions'] not in (None,'.'):
            occupied.extend((r,*map(int,x.split('-'))) for x in r['run_positions'].split(';'))
    for r,t in zip(rows,group,strict=True):
        r.update({k:None for k in EXTRA})
        r.update(unresolved_reason=causes.cause(r),edge_class='NO_UNIQUE',edge_bucket='UNAVAILABLE',
                 review_start=None,review_end=None,review_units=None,review_run_positions=None,
                 trial_status='NOT_TARGETED',marker14_review=0,marker14_subset=0,trial_competes=0,
                 pre_guard_decision=r['decision'],rival_pair=0)
        r['rival_class']=rival_arms.veto(seq,r,t[3],t[4])
        if r['rival_class']!='NONE':
            r.update(rival_pair=1,decision='REVIEW',review_reasons=r['rival_class'])
        hit=extend_same_run(seq,r)
        if hit is not None:
            r.update(hit)
            z=max(hit['left_excess_bp'],hit['right_excess_bp'])
            check_boundary(r,hit)
            r['edge_class']='BOTH' if min(hit['left_excess_bp'],hit['right_excess_bp']) else (
                'LEFT' if hit['left_excess_bp'] else 'RIGHT' if z else 'INSIDE')
            r['edge_bucket']='NONE' if z==0 else 'BP1_5' if z<=5 else 'BP6_10' if z<=10 else 'BP11_25' if z<=25 else 'BP26_PLUS'
        if r['decision']!='UNRESOLVED':continue
        if r['count_once'] or r['run_units'] is not None:raise ValueError('unexpected automatic measurement')
        if r['short_pair_status'] in ('WIDE_WEAK_OK','WIDE_OK_WEAK'):
            r['trial_status']=_recheck(seq,r,t[3],t[4])
            if r['trial_status']=='PAIR20_18':
                x,y=map(int,r['review_run_positions'].split('-'))
                occupied.append((r,x,y))
    for r,x,y in occupied:
        if r['trial_status']!='PAIR20_18':continue
        if any(r is not s and x<b and a<y and any(r[k]!=s[k] for k in
                 ('target_chrom','target_start','target_end','strand')) for s,a,b in occupied):
            r.update(trial_competes=1,trial_status='COMPETITION',review_start=None,review_end=None,
                     review_units=None,review_run_positions=None)
    return attribution.count_supported(rows)

def add_counts(r,x):
    x['pre_guard/'+r['pre_guard_decision']]+=1
    if r['rival_pair']:x['rival_pair']+=1
    if r['decision']=='UNRESOLVED':
        c=r['unresolved_reason']
        x['cause/'+c]+=1
        x['cause_geometry/'+c+'/'+r.get('block_geometry','UNSPECIFIED')]+=1
        x['trial/'+r['trial_status']]+=1
        if r['trial_status']=='PAIR20_18':
            for name in ('trial_gain','subset_union','review_union'):x[name]+=1
    if r['extra_units'] is not None:
        x['edge_unique']+=1
        if r['extra_units']>0:
            x['extended']+=1
            if r['attribution']=='SCALE_SENSITIVE':x['extended_scale_sensitive']+=1
            x['excess/'+r['edge_bucket']]+=1
            x['edge_side/'+r['edge_class']]+=1
            tier='ONE' if r['extra_units']==1 else 'TWO_PLUS'
            x['extension/'+r['edge_bucket']+'/'+tier]+=1
            t=str(r['extended_start'])+'-'+str(r['extended_end'])
            for field in ('screen','projected'):
                if t in r[field+'_runs'].split(';'):x['extended_match/'+field]+=1
            if r['read_edge']:x['extended_read_edge']+=1
            if r['decision']!='REVIEW' or r['count_once']:raise ValueError('automatic boundary promotion')

def verify_panel(stats):
    """Internal conservation checks and a separate consistency check against supplied summaries."""
    expected=dict(WIDE_ONE_WEAK=34937,BLOCK_SHORT=22344,WIDE_BOTH_WEAK=10595,WIDE_AMBIGUOUS=10069,
                  WIDE_WEAK_AMBIGUOUS=4279,NARROW_AMBIGUOUS=412,NONPOSITIVE=89,OFF_PROJECTION=55,SCALE_DISAGREEMENT=3)
    a=stats['groups']['ALL']
    g=stats['groups']['BASE_GE10']
    for group in stats['groups'].values():
        def subtotal(prefix):
            return sum(v for key,v in group.items() if key.startswith(prefix+'/'))
        if not (subtotal('decision')==subtotal('pre_guard')==group['rows'] and
                subtotal('cause')==subtotal('trial')==subtotal('cause_geometry')==group.get('decision/UNRESOLVED',0)
                and subtotal('excess')==subtotal('extension')==group.get('extended',0)==(
                    group.get('attribution/CROSSES_BOUNDARY',0)+group.get('extended_scale_sensitive',0))
                and group.get('pre_guard/REVIEW',0)+group.get('rival_pair',0)==group.get('decision/REVIEW',0)
                and group.get('review_union',0)==group.get('trial_gain',0)+group.get('profile14_review',0)-group.get('both_review_paths',0)
                and group.get('trial_gain',0)==group.get('trial/PAIR20_18',0)):
            raise ValueError('dev5 group totals inconsistent')
    stats['checks'].update(
        dev5_totals=True,
        dev5_unresolved={k.split('/')[1]:v for k,v in a.items() if k.startswith('cause/')}==expected,
        dev5_same_inputs=(a.get('measurable'),a.get('pre_guard/STANDARD_SUPPORT'),a.get('pre_guard/SHORT_SUPPORT'))==(71092,23126,17838),
        dev5_edges=tuple(g.get('excess/'+k,0) for k in ('BP1_5','BP6_10','BP11_25','BP26_PLUS'))==(159,2,7,0))
    return stats['checks']

def save_overview(folder,stats):
    g=stats['groups']['ALL']
    keys=['rows','measurable','count_once','decision/STANDARD_SUPPORT','decision/SHORT_SUPPORT','decision/REVIEW',
          'decision/UNRESOLVED','rival_pair','review/RIVAL_FLANK_PAIR','review/RIVAL_LOWER_IDENTITY','trial_gain',
          'profile14_review','marker14_subset','review_union','subset_union','extended']
    keys+=sorted(k for k in g if k.startswith(('cause/','trial/','cause_geometry/','extension/')))
    with (folder/'overview.tsv').open('x',encoding='utf-8') as out:
        print('metric','count',sep='\t',file=out)
        for key in keys:print(key,g.get(key,0),sep='\t',file=out)
