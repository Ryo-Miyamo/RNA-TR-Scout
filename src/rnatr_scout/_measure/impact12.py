"""Compare original and disease-profile counting flags without changing either.

One impact row is a group of target records, not distinct reads. Generic rows
never enter the comparison denominator. Native length bins use bounded complete
units (not a disease count or an extended tract). Reasons are joint labels.
"""
from collections import Counter
from pathlib import Path
import csv,gzip
from bridge import rd,require
from why39 import GENES

SUMMARY='impact.tsv'
DETAIL='support_changes_LOCAL_ONLY.tsv.gz'
NONE='NO_DISEASE_PROFILE'
GROUP=('target_source panel gene primary_id motif_length_bin native_length_bin measurement_class '
       'decision count_once disease_decision disease_count_once change review_reasons disease_reasons resolution').split()
LOCAL=GROUP+('run_id sample_id read_id evidence_id strand raw_unit run_units run_positions '
             'disease_motif disease_read_unit disease_n disease_runs extended_n extended_runs '
             'primary_resolved_flags alternate_resolved_flags').split()
STATS=('rows disease_rows generic_rows original_counted disease_original_counted disease_counted '
       'lost gained retained neither original_duplicate disease_duplicate same').split()
MOTIFS=('MISSING','1','2','3','4','5','6','7_12','13_PLUS')
SIZES=('MISSING','0','1','2_5','6_9','10_19','20_29','30_59','60_PLUS')
SOURCES={'STRchive','TRExplorer','OTHER'}
RESOLUTIONS={'SAME','SINGLE','ALT_EXTENDED','UNRESOLVED','CONFLICT'}
NATIVE=set(('OPPOSITE_PAIR OVERLAPPING_CATALOG DISTINCT_TARGETS BOUNDARY_CONFLICT RUN_CONFLICT '
            'NO_UNIT SCALE_SENSITIVE TIED CROSSES_BOUNDARY ONE_UNIT ALIGNMENT_REVIEW CHECK_MOTIF '
            'WEAK_SEED PHASE_DISJOINT PHASE_RANGE_GE2 PHASE_REVIEW_CHANGED RIVAL_FLANK_PAIR RIVAL_LOWER_IDENTITY').split())
REASONS=NATIVE|{'ALT_'+x for x in NATIVE}|set(('DISEASE_COLLISION DISEASE_WEAK_SEED '
    'DISEASE_PHASE_DISJOINT DISEASE_PHASE_RANGE_GE2 DISEASE_PHASE_REVIEW_CHANGED POSITION '
    'SCREEN_DISAGREEMENT NO_REFERENCE_ARMS OTHER_TARGET_HIT '
    'UNMEASURED_NEIGHBOR UNEXPLAINED_OVERLAP MISSING_ALT STRAND ALT_GEOMETRY ALT_MOTIF_FAMILY '
    'ALT_CONFLICT ALT_DETACHED ALT_SCALES ALT_POSITION DEGENERATE_UNIT NO_PRIMARY_GAP MOTIF_FAMILY '
    'NATIVE_STATUS SIZING ALIGNMENT FLANK_GEOMETRY TOO_SHORT PRIMARY_CHANGED DETACHED READ_EDGE '
    'PRIMARY_SCALES NO_RIVAL_TEST OTHER_REASON').split())

def _reasons(s):
    if s=='.':return '.'
    return '|'.join(sorted({v if v in REASONS else 'OTHER_REASON' for v in s.split('|')}))

def _bins(r):
    unit=r['raw_unit']
    k=0 if unit in ('','.','*') else len(unit)
    n=r['run_units']
    if n in ('.',''):idx=0
    else:
        n=int(n)
        require(n>=0,'Invalid native repeat count')
        idx=1 if n==0 else 2 if n==1 else 3 if n<6 else 4 if n<10 else 5 if n<20 else 6 if n<30 else 7 if n<60 else 8
    return MOTIFS[k if k<=6 else 7 if k<=12 else 8],SIZES[idx]

def _check(dec,flag):
    require(dec in rd.SUPPORTED or dec in rd.HELD,'Unknown decision')
    require(flag=='0' or flag=='1' and dec in rd.SUPPORTED,'Invalid counting flag')

def _change(old,new):
    return {('1','1'):'RETAINED',('0','1'):'GAINED',('1','0'):'LOST',('0','0'):'NEITHER'}[old,new]

def _validate(key):
    src,panel,gene,locus,m,n,kind,dec,old,new_dec,new,change,orig,reason,resolution=key
    require(src in SOURCES and m in MOTIFS and n in SIZES and kind in ('POINT','LOWER_BOUND','OTHER'),
            'Unexpected impact labels')
    _check(dec,old)
    if panel=='GENERIC':
        require((gene,locus,new_dec,new,change,orig,reason,resolution)==('.','.',NONE,'.',NONE,'.','.','.'),
                'Invalid generic group')
        return
    _check(new_dec,new)
    require(panel=='DISEASE' and src=='STRchive' and GENES.get(locus)==gene and resolution in RESOLUTIONS
            and change==_change(old,new) and orig==_reasons(orig) and reason==_reasons(reason),
            'Invalid disease group')

def _summary(out,groups):
    totals=dict.fromkeys(STATS,0)
    with (out/SUMMARY).open('x',encoding='utf-8',newline='') as f:
        wr=csv.writer(f,delimiter='\t',lineterminator='\n')
        wr.writerow(GROUP+['rows'])
        for key,n in sorted(groups.items()):
            _validate(key)
            require(n>0,'Invalid impact count')
            wr.writerow([*key,n])
            r=dict(zip(GROUP,key))
            totals['rows']+=n
            totals['original_counted']+=n*int(r['count_once'])
            totals['original_duplicate']+=n*int(r['decision'] in rd.SUPPORTED and r['count_once']=='0')
            if r['panel']=='GENERIC':
                totals['generic_rows']+=n
                continue
            totals['disease_rows']+=n
            totals['disease_original_counted']+=n*int(r['count_once'])
            totals['disease_counted']+=n*int(r['disease_count_once'])
            totals['disease_duplicate']+=n*int(r['disease_decision'] in rd.SUPPORTED and r['disease_count_once']=='0')
            totals[r['change'].lower()]+=n
            totals['same']+=n*int(r['count_once']==r['disease_count_once'])
    return totals

class Audit:
    def __init__(self,out):
        self.out=Path(out)
        self.groups=Counter()
        self.done=None
    def __enter__(self):
        self.context=rd.detail_writer(self.out,False,'support_changes',LOCAL)
        self.writer=self.context.__enter__()
        return self
    def __exit__(self,*args):
        return self.context.__exit__(*args)
    def observe(self,r,d):
        require(self.done is None,'Impact audit is closed')
        source=r['target_source']
        source=source if source in SOURCES else 'OTHER'
        profiled=source=='STRchive' and r['target_region_id'] in GENES
        require(profiled==(d is not None),'Missing or unexpected disease comparison')
        classes=(*_bins(r),r['measurement_class'],r['decision'],r['count_once'])
        if d is None:
            self.groups[(source,'GENERIC','.','.',*classes,NONE,'.',NONE,'.','.','.')]+=1
            return
        require(all(r[k]==d[k] for k in ('run_id','sample_id','read_id','evidence_id','strand','decision',
                    'count_once','measurement_class','run_units','run_positions','review_reasons'))
                and r['target_region_id']==d['primary_id'] and GENES[d['primary_id']]==d['gene'],
                'Disease input does not match native row')
        _check(r['decision'],r['count_once'])
        _check(d['disease_decision'],d['disease_count_once'])
        change=_change(r['count_once'],d['disease_count_once'])
        key=(source,'DISEASE',d['gene'],d['primary_id'],*classes,d['disease_decision'],d['disease_count_once'],
             change,_reasons(r['review_reasons']),_reasons(d['disease_reasons']),d['resolution'])
        self.groups[key]+=1
        if change in ('LOST','GAINED'):
            detail={k:d.get(k,r.get(k,'.')) for k in LOCAL}
            detail.update(zip(GROUP,key))
            self.writer.writerow(detail)
    def finish(self):
        if self.done is None:self.done=_summary(self.out,self.groups)
        return dict(self.done)

def combine(roots,out):
    """Combine verified disjoint shards. Validate local change counts in each group."""
    groups=Counter()
    seen=set()
    out=Path(out)
    with rd.detail_writer(out,False,'support_changes',LOCAL) as wr:
        for root in map(Path,roots):
            resolved=root.resolve()
            require(resolved not in seen,'Repeated impact shard')
            seen.add(resolved)
            pending=Counter()
            with (root/SUMMARY).open(encoding='utf-8',newline='') as f:
                reader=csv.reader(f,delimiter='\t')
                require(next(reader,None)==GROUP+['rows'],'Impact schema')
                for row in reader:
                    require(len(row)==len(GROUP)+1 and int(row[-1])>0,'Malformed impact group')
                    key=tuple(row[:-1])
                    _validate(key)
                    groups[key]+=int(row[-1])
                    if key[GROUP.index('change')] in ('LOST','GAINED'):pending[key]+=int(row[-1])
            with gzip.open(root/DETAIL,'rt',encoding='utf-8',newline='') as f:
                reader=csv.DictReader(f,delimiter='\t')
                require(reader.fieldnames==LOCAL,'Impact change schema')
                for row in reader:
                    key=tuple(row[k] for k in GROUP)
                    require(None not in row and None not in row.values() and pending[key]>0 and
                            _bins(row)==(row['motif_length_bin'],row['native_length_bin']),'Unexpected change')
                    pending[key]-=1
                    wr.writerow(row)
            require(not any(pending.values()),'Missing change detail')
    require(seen,'No impact shards')
    return _summary(out,groups)
