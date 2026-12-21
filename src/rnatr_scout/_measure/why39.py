"""Anonymous technical breakdown of dev8 UNRESOLVED rows. WIDE/NARROW are
100/50 bp (standard), 25/20 bp (short). Grouping labels are not diagnoses.
"""
from collections import Counter
from pathlib import Path
import csv
import gzip

# The report and the decision engine use the same packaged registry.
with (Path(__file__).parent/'catalog'/'catalog80.tsv').open(encoding='utf-8') as _catalog:
    GENES = {row['id']:row['gene'] for row in csv.DictReader(_catalog,delimiter='\t')}
KEY = 'run_id sample_id read_id'.split()
MATCH = 'evidence_id strand decision count_once measurement_class run_units run_positions review_reasons support'.split()
BASE = set('BLOCK_SHORT AMBIGUOUS_REFERENCE SCALE_DISAGREEMENT UNCERTAIN_GAP'.split())
FAIL = dict(WEAK_OK='ONE_WEAK', OK_WEAK='ONE_WEAK', WEAK_WEAK='BOTH_WEAK',
            AMBIGUOUS_WEAK='WEAK_AMBIGUOUS', WEAK_AMBIGUOUS='WEAK_AMBIGUOUS',
            AMBIGUOUS_OK='AMBIGUOUS', OK_AMBIGUOUS='AMBIGUOUS', AMBIGUOUS_AMBIGUOUS='AMBIGUOUS')
FAILURES = set(FAIL) | {'OFF_PROJECTION','NONPOSITIVE'}
PAIR = {x:x for x in BASE | {'PAIRED'}}
for width in ('WIDE_', 'NARROW_'):
    for failure in FAILURES:
        PAIR[width+failure] = width+FAIL[failure] if failure in FAIL else failure
LABELS = {
    'block_geometry': set('NO_BLOCK INCOMPLETE_TARGET BOTH_SHORT SPLICE_EDGE TERMINAL UNVERIFIED_EDGE SUFFICIENT'.split()),
    'terminal_side': {'NONE','UPSTREAM','DOWNSTREAM'},
    'std_pair_status': set(PAIR),
    'short_pair_status': set(PAIR),
    'short_narrow_status': FAILURES | {'PLACED','NOT_TESTED'},
    'trial_status': set('COMPETITION DIFFERENT_PROJECTED FLAGGED NOT_TARGETED NO_CONFIRM18 NO_PAIR20 ONE_UNIT PAIR20_18 REVERSE_PAIR STANDARD_CONFLICT TERMINAL_EXCLUDED TIED_OR_ABSENT BLOCK_EXCLUDED STRONG_END_MOVED INDETERMINATE DETACHED BOUNDARY'.split())
}

def require(ok, why):
    if not ok:
        raise ValueError(why)

def rows(path, fields):
    with gzip.open(path,'rt',encoding='utf-8',newline='') as handle:
        reader = csv.reader(handle,delimiter='\t')
        header = next(reader,[])
        require(len(header)==len(set(header)) and set(fields)<=set(header),'Invalid input header')
        indices = [header.index(k) for k in fields]
        for line in reader:
            require(len(line)==len(header),'Invalid field count')
            yield dict(zip(fields,(line[i] for i in indices)))

def summarize(sidecar:Path,disease:Path,outdir:Path):
    """Read only local files. Create one new aggregate in the existing directory."""
    index = {}
    for d in rows(disease, KEY+MATCH+'primary_id gene disease_decision disease_reasons disease_count_once'.split()):
        locus = d['primary_id']
        require(locus in GENES and d['gene']==GENES[locus],'Unknown catalog definition')
        key = tuple(d[k] for k in KEY)+(locus,)
        require(key not in index,'Duplicate disease record')
        index[key] = d
    result = dict(source_rows=0,audit_rows=len(index),unresolved=0,no_primary_gap=0,degenerate_unit=0)
    counts, reasons = Counter(), Counter()
    fields = KEY+MATCH+'target_source target_region_id gap_start unresolved_reason'.split()+list(LABELS)
    for r in rows(sidecar, fields):
        result['source_rows'] += 1
        locus = r['target_region_id']
        if r['target_source']!='STRchive' or locus not in GENES:
            continue
        d = index.pop(tuple(r[k] for k in KEY)+(locus,),None)
        require(d is not None and all(r[k]==d[k] for k in MATCH),'Missing, duplicate or mismatched record')
        if d['disease_decision']!='UNRESOLVED':
            require(d['disease_decision'] in {'STANDARD_SUPPORT','SHORT_SUPPORT','REVIEW'},'Invalid decision')
            continue
        reason = d['disease_reasons']
        require(reason in {'NO_PRIMARY_GAP','DEGENERATE_UNIT'} and d['disease_count_once']=='0','Unexpected unresolved record')
        require(all(r[k] in valid for k,valid in LABELS.items()),'Unknown diagnostic label')
        tech = 'DEGENERATE_UNIT'
        if reason=='NO_PRIMARY_GAP':
            require(r['decision']==r['support']=='UNRESOLVED' and r['gap_start']==r['run_units']=='.'
                    and 'PAIRED' not in (r['std_pair_status'],r['short_pair_status']),'Contradictory missing gap')
            tech = PAIR[r['short_pair_status']]
            require(tech==r['unresolved_reason'],'Inconsistent failure label')
        counts[(GENES[locus],locus,reason,tech)+tuple(r[k] for k in LABELS)] += 1
        reasons[tech] += 1
        result['unresolved'] += 1
        result[reason.lower()] += 1
    require(not index,'Unmatched disease record')
    result['technical_reasons'] = dict(sorted(reasons.items()))
    with (outdir/'reasons_by_locus.tsv').open('x',encoding='utf-8',newline='') as handle:
        writer = csv.writer(handle,delimiter='\t',lineterminator='\n')
        writer.writerow(['gene','primary_id','disease_reason','technical_reason',*LABELS,'rows'])
        for labels,n in sorted(counts.items()):
            writer.writerow([*labels,n])
    return result
