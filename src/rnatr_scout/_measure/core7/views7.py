"""Local-only researcher views. Input is ordered by raw read, one sample per run."""
import csv, gzip, io, itertools
from collections import Counter, defaultdict
from contextlib import contextmanager
from operator import itemgetter
import baseinputs, catalog_join, rnatr_units as u

ALL='flanks_LOCAL_ONLY.tsv.gz'
SUMMARY='locus_summary.tsv'
SUPPORT='supported_repeats.tsv.gz'
REVIEW='review_candidates.tsv.gz'
FILES=(ALL,SUMMARY,SUPPORT,REVIEW)
WHO='run_id sample_id read_id'.split()
LOCUS='run_id sample_id target_source target_region_id target_chrom target_start target_end motif_ref_forward'.split()
S_OK=('STANDARD_SUPPORT','SHORT_SUPPORT')
STATUS=(*S_OK,'REVIEW','UNRESOLVED')
META="""sample_id gene disease_panel target_source target_region_id target_chrom target_start target_end
metric motif_ref_forward ref_exact_units ref_span_bp catalog_role catalog_base
base_motif base_transcript_motif base_ref_local_units base_ref_Q_blocks run_id""".split()
DETAIL="""sample_id gene target_source target_region_id target_chrom target_start target_end
motif_ref_forward read_id decision review_copy measurement_class run_units extended_units screen_units
projected_units review_units flank_longest_units view_reason review_reasons unresolved_reason
gap_bp gap_start gap_end run_positions extended_start extended_end extra_units left_excess_bp
right_excess_bp edge_bucket read_edge projected_target_read_start projected_target_read_end
screen_runs projected_runs position_flag needs_position_review catalog_consistent_only strand raw_unit unit_basis canonical_motif count_once
support sizing_status interval_kind trial_status review_start review_end review_run_positions
marker14_review marker14_subset flank_status flank_pure flank_start flank_end terminal_side
projection_relation attribution rival_class std_pair_status short_pair_status block_geometry
best_alignment_class best_mapq weak_seed phase_disjoint phase_range_ge2 phase_review_changed
profile_role htt_cag_units htt_cag_runs htt_comparison catalog_role catalog_base
profile_read_unit profile_bounded_n profile_bounded_runs profile_extended_n profile_extended_runs
profile_pair profile_pair_extended disease_panel qc run_id caller_record_id evidence_id projection_id""".split()
TALLIES="""observed_reads measured_reads supported_reads point_reads lower_bound_reads other_class_reads
review_reads unresolved_reads duplicate_only_reads standard_reads short_reads conflict_reads
supported_with_position_warning extended_reads provisional_reads marker14_review_reads candidate_rows""".split()
SUMMARY_FIELDS=META[:10]+TALLIES[:8]+[
    'point_median','point_max','lower_bound_max','review_screen_max','review_extended_max',
    'review_marker14_max','review_provisional_max']+META[10:]+TALLIES[8:]+[
    'point_histogram','lower_bound_histogram']
EQUAL='strand run_units run_positions gap_start gap_end measurement_class extended_units extended_start extended_end'.split()

def check(condition, msg):
    if not condition: raise ValueError(msg)

def histogram(h):
    return ','.join(f'{k}:{h[k]}' for k in sorted(h)) or '.'

def median(h):
    n=sum(h.values())
    if not n:return '.'
    def at(i):
        for x in sorted(h):
            i-=h[x]
            if i<0:return x
        raise ValueError('invalid histogram')
    s=at((n-1)//2)+at(n//2)
    return s//2 if s%2==0 else s/2

@contextmanager
def writer(path,fields):
    with path.open('xb') as raw, gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0,compresslevel=4) as z, io.TextIOWrapper(z,encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,delimiter='\t',lineterminator='\n',extrasaction='ignore')
        w.writeheader()
        yield w

def metadata(r,fa,index):
    role,base=catalog_join.identify(r)
    check(role==r['catalog_role'] and r['catalog_base']==(base['id'] if base else '.'),'catalog inconsistency')
    lo,hi=int(r['target_start']),int(r['target_end'])
    entry=index[r['target_chrom']]
    check(0<=lo<hi<=entry[0],'invalid reference coordinates')
    motif=r['motif_ref_forward']
    seq=baseinputs._fetch(fa,entry,lo,hi)
    n='.' if set(seq)-set('ACGT') else u.longest(seq,motif,0,len(seq),0,len(seq))[0]
    b=base or {}
    alt=role in catalog_join.ALTERNATES
    return dict({k:r[k] for k in LOCUS}, gene=b.get('gene','.'),
        disease_panel='CATALOG80' if role in ('PRIMARY','REFERENCE') else
            ('COMPARATOR' if alt else 'MISMATCH' if role=='COORDINATE_MISMATCH' else '.'),
        ref_span_bp=hi-lo,ref_exact_units=n,metric='LONGEST_EXACT_IN_GAP',catalog_role=role,
        catalog_base=r['catalog_base'],base_motif=b.get('unit','.'),base_transcript_motif=b.get('motif_tx','.'),
        base_ref_local_units=b.get('local_max_n','.'),base_ref_Q_blocks=b.get('Q_blocks','.'))

def reason(r,conflict):
    labels=[]
    if conflict:labels.append('SAME_READ_CONFLICT')
    if r['decision']=='UNRESOLVED':labels.append(r['unresolved_reason'])
    if r['review_reasons']!='.':labels.append(r['review_reasons'])
    if not labels and r['decision']=='REVIEW':labels.append(r['support'])
    return '|'.join(labels) or '.'

class Locus:
    __slots__=('meta','counts','point','lower','alert')
    def __init__(self,meta):
        self.meta=meta
        self.counts=Counter()
        self.point=Counter()
        self.lower=Counter()
        self.alert={}

    def observe(self,rows,yes,no,totals):
        c=self.counts
        c['candidate_rows']+=len(rows)
        c['observed_reads']+=1
        if any(r['run_units']!='.' for r in rows):c['measured_reads']+=1
        if any(r['extra_units'] not in ('.','0') for r in rows):c['extended_reads']+=1
        if any(r['trial_status']=='PAIR20_18' for r in rows):c['provisional_reads']+=1
        if any(r['marker14_review']=='1' for r in rows):c['marker14_review_reads']+=1
        conflict=len(rows)>1 and (len({itemgetter(*EQUAL)(r) for r in rows})>1 or
                     len({r['decision'] in S_OK for r in rows})>1)
        winners=[r for r in rows if r['count_once']=='1']
        if conflict:
            c['conflict_reads']+=1
            totals['conflict_groups']+=1
        for r in rows:
            r.update(review_copy=0,gene=self.meta['gene'],disease_panel=self.meta['disease_panel'],view_reason=reason(r,conflict))
        if conflict or any(r['decision'] not in S_OK for r in rows):
            kind='unresolved_reads' if all(r['decision']=='UNRESOLVED' for r in rows) else 'review_reads'
            c[kind]+=1
            for r in rows:
                no.writerow(r)
                totals['review_rows']+=1
                totals['unresolved_rows']+=int(r['decision']=='UNRESOLVED')
                totals['extended_review_rows']+=int(r['extra_units'] not in ('.','0'))
                totals['provisional_rows']+=int(r['trial_status']=='PAIR20_18')
                totals['marker14_rows']+=int(r['marker14_review']=='1')
                for key,field in [('screen','screen_units'),('extended','extended_units'),
                                  ('marker14','flank_longest_units'),('provisional','review_units')]:
                    if r[field]!='.':
                        k='review_'+key+'_max'
                        self.alert[k]=max(self.alert.get(k,0),int(r[field]))
        elif winners:
            r=min(winners,key=lambda x:(x['decision']!='STANDARD_SUPPORT',x['evidence_id']))
            if r['needs_position_review']=='1':
                r.update(review_copy=1,view_reason='POSITION_REVIEW|'+r['position_flag'])
                no.writerow(r)
                totals['review_rows']+=1
                totals['review_copies']+=1
                c['supported_with_position_warning']+=1
                self.alert['review_screen_max']=max(self.alert.get('review_screen_max',0),int(r['screen_units']))
            yes.writerow(r)
            totals['supported_rows']+=1
            totals['suppressed_rows']+=len(rows)-1
            c['supported_reads']+=1
            c['standard_reads' if r['decision']==S_OK[0] else 'short_reads']+=1
            k=r['measurement_class']
            if k=='POINT':
                self.point[int(r['run_units'])]+=1
                c['point_reads']+=1
                totals['point_rows']+=1
            elif k=='LOWER_BOUND':
                self.lower[int(r['run_units'])]+=1
                c['lower_bound_reads']+=1
                totals['lower_bound_rows']+=1
            else:c['other_class_reads']+=1
        else:
            c['duplicate_only_reads']+=1
            totals['suppressed_rows']+=len(rows)

    def result(self):
        c=self.counts
        check(c['observed_reads']==sum(c[k] for k in ('supported_reads','review_reads','unresolved_reads','duplicate_only_reads')),'read balance')
        check(c['supported_reads']==c['standard_reads']+c['short_reads']==sum(self.point.values())+sum(self.lower.values())+c['other_class_reads'],'measurement balance')
        return dict(self.meta,**{k:c[k] for k in TALLIES},point_median=median(self.point),
            point_max=max(self.point,default='.'),lower_bound_max=max(self.lower,default='.'),
            point_histogram=histogram(self.point),lower_bound_histogram=histogram(self.lower),**self.alert)

def check_measurement(r,counts,line):
    """An unresolved call and a conflict between two valid placements both lack a pick."""
    status=r['decision']
    support=r['support']
    conflict=support in ('BOUNDARY_CONFLICT','RUN_CONFLICT')
    missing=r['run_units']=='.'
    if conflict:
        check(status=='REVIEW' and r['count_once']=='0' and
              r['std_pair_status']==r['short_pair_status']=='PAIRED' and
              support in r['review_reasons'].split('|') and
              all(r[k]=='.' for k in ('gap_start','gap_end','gap_bp','run_positions')),
              f'inconsistent paired conflict at TSV line {line}')
        counts[support.lower()+'_rows']+=1
    check(missing==(status=='UNRESOLVED' or conflict),
          f'invalid measurement at TSV line {line} ({status}, {support})')
    if not missing:counts['selected_measurement_rows']+=1

def generate(folder,fa,ix,expected=None):
    index=baseinputs.load_index(ix)
    groups={}
    counts=Counter({k:0 for k in ('candidate_rows','supported_rows','review_rows','review_copies','suppressed_rows',
        'unresolved_rows','point_rows','lower_bound_rows','conflict_groups','extended_review_rows',
        'provisional_rows','marker14_rows','boundary_conflict_rows','run_conflict_rows','selected_measurement_rows')})
    seen=set()
    with u.open_text(folder/ALL) as f, fa.open('rb') as reference, writer(folder/SUPPORT,DETAIL) as yes, writer(folder/REVIEW,DETAIL) as no:
        rows=csv.DictReader(f,delimiter='\t')
        fields=rows.fieldnames or []
        check(not (set(DETAIL)-{'gene','disease_panel','motif_ref_forward','view_reason','review_copy'}-set(fields)) and
            len(set(fields))==len(fields),'unexpected input columns')
        for who,items in itertools.groupby(rows,itemgetter(*WHO)):
            check(who not in seen,'input must be grouped by read')
            seen.add(who)
            by_locus=defaultdict(list)
            for r in items:
                check(None not in r and None not in r.values(),'malformed row')
                check(r['decision'] in STATUS and r['count_once'] in ('0','1') and
                      (r['count_once']=='0' or r['decision'] in S_OK),'invalid decision')
                check_measurement(r,counts,counts['candidate_rows']+2)
                check(r['strand'] in ('+','-'),'strand')
                r['motif_ref_forward']=r['raw_unit'] if r['strand']=='+' else u.rc(r['raw_unit'])
                check(u.canon(r['motif_ref_forward'])==r['canonical_motif'],'unit mismatch')
                by_locus[itemgetter(*LOCUS)(r)].append(r)
                counts['candidate_rows']+=1
            for key,items in by_locus.items():
                if key not in groups:groups[key]=Locus(metadata(items[0],reference,index))
                groups[key].observe(items,yes,no,counts)
    check(counts['candidate_rows']>0 and counts['candidate_rows']+counts['review_copies']==sum(counts[k] for k in
          ('suppressed_rows','supported_rows','review_rows')),'missing or duplicate outputs')
    if expected is not None:check(counts['candidate_rows']==expected,'missing candidates')
    with (folder/SUMMARY).open('x',newline='',encoding='utf-8') as f:
        out=csv.DictWriter(f,fieldnames=SUMMARY_FIELDS,delimiter='\t',lineterminator='\n',restval='.')
        out.writeheader()
        def order(k):
            g=groups[k]
            m=g.meta
            return (m['disease_panel']!='CATALOG80',m['disease_panel']!='COMPARATOR',
                    m['gene'], -g.counts['supported_reads'], -g.counts['observed_reads'],k)
        for key in sorted(groups,key=order):
            out.writerow(groups[key].result())
    counts.update(distinct_reads=len(seen),summary_rows=len(groups))
    for name,n in [(SUPPORT,'supported_rows'),(REVIEW,'review_rows'),(SUMMARY,'summary_rows')]:
        with u.open_text(folder/name) as f:
            check(sum(1 for _ in f)-1==counts[n],'saved output row count mismatch')
    return dict(counts)
