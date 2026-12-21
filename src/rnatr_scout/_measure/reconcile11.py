"""Join frozen per-read outputs without calling a repeat or changing a decision.

Rows count distinct reads per run/sample/catalog interval/forward motif. Native
and disease read counts overlap and must never be added. Point and lower-bound
maxima describe the original support. Confirmed denotes both endpoints of a
supported run, with dev9's extra attribution checks for disease. Held denotes
extension changes at the specified unit, a warning subset, not a subtraction.
Only DIAGNOSTIC_ONLY and NEW_REVIEW enter the candidate columns. Disease
NEW_REVIEW also requires a separate disease-unit recount matching the placement.
"""
from collections import Counter, defaultdict
from contextlib import ExitStack
import csv
import gzip
from itertools import groupby
from operator import itemgetter

FILES = ('native_loci_LOCAL_ONLY.tsv', 'disease_loci_LOCAL_ONLY.tsv')
KEY = 'run_id sample_id read_id evidence_id'.split()
IDENT = KEY + 'target_source target_region_id strand'.split()
SITE = 'run_id sample_id target_source target_region_id target_chrom target_start target_end'.split()
META = SITE + 'gene disease_panel catalog_role metric motif_ref_forward ref_exact_units'.split()
EQUAL = 'strand run_units run_positions gap_start gap_end measurement_class extended_units extended_start extended_end'.split()
BASE = 'observed measured supported point lower_bound review unresolved duplicate_only'.split()
STAT = BASE + ('standard short confirmed confirmed_point confirmed_lower_bound held held_point held_lower_bound '
               'dev9_numeric dev9_candidate dev10_tested dev10_numeric dev10_candidate '
               'terminal_provisional candidate_rows').split()
PEAK = 'point lower_bound confirmed held held_after review dev9_numeric dev9_candidate dev10_numeric dev10_candidate terminal_provisional'.split()
OK = ('STANDARD_SUPPORT','SHORT_SUPPORT')
VALID = OK+('REVIEW','UNRESOLVED')
RC = str.maketrans('ACGT','TGCA')
FLANK = set(IDENT+SITE+EQUAL+('raw_unit decision count_once catalog_role support trial_status '
                            'terminal_side unresolved_reason block_geometry sizing_status').split())
MKEY = itemgetter(*SITE,'motif_ref_forward')


def _check(ok, reason):
    if not ok:
        raise ValueError('dev11 reconciliation: '+reason)


def _rows(stack, path, required=(), slim=False):
    opener = gzip.open if path.suffix == '.gz' else open
    f = stack.enter_context(opener(path,'rt',encoding='utf-8',newline=''))
    src = csv.reader(f,delimiter='\t')
    fields = next(src,[])
    _check(fields and len(fields)==len(set(fields)) and set(required)<=set(fields),'bad header '+path.name)
    keys = tuple(sorted(required)) if slim else fields
    select = itemgetter(*(fields.index(k) for k in keys)) if slim else None
    for line in src:
        _check(len(line)==len(fields),'malformed '+path.name)
        yield dict(zip(keys,select(line) if slim else line))


def _next(tables, name, r, fields=IDENT):
    x = next(tables[name],None)
    _check(x is not None and all(x[k]==r[k] for k in fields),name+' out of order or mismatched')
    return x


def _unit(unit, strand):
    # dev7 canon() accepts only upper-case primitive DNA. Reject changed input
    # rather than silently reversing a lower-case base without complementing it.
    _check(unit and not set(unit)-set('ACGT'),'invalid measured DNA unit')
    return unit if strand=='+' else unit.translate(RC)[::-1]


def _number(n):
    _check(n.isascii() and n.isdigit(),'invalid repeat number')
    return int(n)


def _hit(c, category, n):
    v = _number(n)
    c[category] += 1
    name = category+'_max'
    if name not in c or v>c[name]:
        c[name]=v


def _support(c, decision, kind, n, confirmed):
    _check(decision in OK and kind in ('POINT','LOWER_BOUND'),'bad supported class')
    c['supported']+=1
    c['standard' if decision==OK[0] else 'short']+=1
    _hit(c,kind.lower(),n)
    if confirmed:
        _hit(c,'confirmed',n)
        c['confirmed_'+kind.lower()]+=1


def _link(r, tables):
    decision = r['decision']
    _check(decision in VALID and r['count_once'] in ('0','1') and r['strand'] in ('+','-'),'invalid source')
    _check(r['count_once']=='0' or decision in OK,'support flag')
    conflict = r['support'] in ('BOUNDARY_CONFLICT','RUN_CONFLICT')
    _check((r['run_units']=='.')==(decision=='UNRESOLVED' or conflict) and
           (not conflict or decision=='REVIEW'),'measurement mask')
    if r['count_once']=='1':
        cols=IDENT+['raw_unit','sizing_status','measurement_class','decision','run_units','run_positions']
        e = _next(tables,'general_ends',r,cols)
        status = e['closed_status']
        _check(e['closed_n']==(r['run_units'] if status=='BOTH_ENDS_SEEN' else '.'),'endpoint mismatch')
        r['_closed']=status=='BOTH_ENDS_SEEN'
        if status=='EXTENSION_CHANGED':
            x = _next(tables,'changed_ends',r,IDENT+['measurement_class','decision'])
            _check((x['n_before'],x['positions_before'])==(r['run_units'],r['run_positions'])
                   and (x['n_after'],x['positions_after'])!=(x['n_before'],x['positions_before'])
                   and _number(x['n_after'])>=_number(x['n_before'])
                   and x['change'] in ('NEW_TIE','OTHER_RUN','LONGER_SAME_RUN','OTHER_CHANGE'),'changed boundary')
            r['_after']=x['n_after']
    if decision!='UNRESOLVED':
        return
    cols=IDENT+'raw_unit decision count_once trial_status terminal_side unresolved_reason block_geometry'.split()
    a = r['_rescue'] = _next(tables,'general_rescue',r,cols)
    method = ('SPLICE' if r['block_geometry']=='SPLICE_EDGE' else
              'ONE_WEAK' if r['block_geometry']=='SUFFICIENT' and r['unresolved_reason']=='WIDE_ONE_WEAK' else None)
    if method:
        t = r['_trial'] = _next(tables,'candidate_check',r)
        _check((t['method'],t['prev_trial'],t['geometry'],t['short20_status'])==
               (method,r['trial_status'],r['block_geometry'],a['short20_status']),'trial source')
        if t['outcome']=='NEW_REVIEW':
            _check(a['short20_n']=='.' and _number(t['n'])>=2 and t['positions']!='.'
                   and (t['n'],t['positions'])==(t['extended_n'],t['extended_runs'])
                   and t['split_class']=='NO_SA','invalid new trial')
        if t['outcome']=='SAME_AS_20':
            _check(t['positions']==a['short20_runs']!='.' and t['n']==a['short20_n'],'trial agreement')


def _trials(c, rows):
    # Count each read once, retaining the largest value for each view only.
    hits={}
    attempted=False
    for status,n,t,trial_n,match in rows:
        if status=='DIAGNOSTIC_ONLY':
            _check(_number(n)>=2,'empty diagnostic')
            hits['dev9_candidate']=max(hits.get('dev9_candidate',0),int(n))
        if n!='.':
            hits['dev9_numeric']=max(hits.get('dev9_numeric',0),_number(n))
        if t:
            attempted=True
            if trial_n!='.' and _number(trial_n)>=2:
                hits['dev10_numeric']=max(hits.get('dev10_numeric',0),int(trial_n))
                if t['outcome']=='NEW_REVIEW' and match and n=='.':
                    hits['dev10_candidate']=max(hits.get('dev10_candidate',0),int(trial_n))
    if 'dev9_numeric' in hits:
        hits.pop('dev10_candidate',None)
    c['dev10_tested']+=int(attempted)
    for tag,x in hits.items():
        _hit(c,tag,str(x))


def _native(c, items):
    c['observed']+=1
    c['candidate_rows']+=len(items)
    c['measured']+=int(any(r['run_units']!='.' for r in items))
    # Reproduce the frozen dev7 read/locus conflict and same-read tie rules.
    conflict=len(items)>1 and len({itemgetter(*EQUAL)(r) for r in items})>1
    if conflict or any(r['decision'] not in OK for r in items):
        if all(r['decision']=='UNRESOLVED' for r in items):
            c['unresolved']+=1
            _trials(c,((r['_rescue']['short20_status'],r['_rescue']['short20_n'],r.get('_trial'),
                        r.get('_trial',{}).get('n','.'),True) for r in items))
        else:
            c['review']+=1
            v=max((_number(r['run_units']) for r in items if r['run_units']!='.'),default=None)
            if v is not None:c['review_max']=max(c['review_max'],v)
        return
    winners=[r for r in items if r['count_once']=='1']
    if not winners:
        c['duplicate_only']+=1
        return
    r=min(winners,key=lambda t:(t['decision']!=OK[0],t['evidence_id']))
    _support(c,r['decision'],r['measurement_class'],r['run_units'],r['_closed'])
    if '_after' in r:
        _hit(c,'held',r['run_units'])
        c['held_after_max']=max(c['held_after_max'],_number(r['_after']))
        c['held_'+r['measurement_class'].lower()]+=1


def _disease(c, r, m, tables):
    d=_next(tables,'observed',r,KEY+'strand decision count_once measurement_class run_units run_positions'.split())
    z=_next(tables,'disease_split',r)
    _check((d['primary_id'],d['native_motif'],d['disease_motif'],d['gene'])==
           (r['target_region_id'],r['motif_ref_forward'],m['base_motif'],m['gene']),'disease unit join')
    _check(all(z[k]==d[k] for k in ('gene','primary_id','disease_decision','attribution')),'disease split join')
    t=r.get('_trial')
    _check((z['new_trial'],z['native_trial_n'])==((t['outcome'],t['n']) if t else ('NOT_TESTED','.')),'recount origin')
    _check(z['disease_trial_n']=='.' or t is not None,'orphan recount')
    status,n=d['disease_decision'],d['disease_n']
    # Only a fixed catalog motif can be measured. The 15 N-containing
    # profiles remain in the denominator even if the native call is supported.
    motif=d['disease_motif']
    _check(motif and not set(motif)-set('ACGTN'),'unrecognized catalog motif')
    if 'N' in motif:
        _check(status=='UNRESOLVED' and d['disease_read_unit']==n==d['short20_n']==z['disease_trial_n']=='.',
               'degenerate motif assigned a count')
    else:
        _check(d['disease_read_unit']==_unit(motif,r['strand']),'wrong disease orientation')
    supported=status in OK
    _check(status in VALID and d['disease_count_once']==str(int(supported)),'disease support flag')
    _check(d['closed_n']==(n if d['run_check']=='BOTH_ENDS_SEEN' else '.'),'disease closure')
    confirmed=d['supported_observed_n']!='.'
    terminal=d['terminal_observed_n']!='.'
    _check(d['attribution']==('SUPPORTED_OBSERVED' if confirmed else 'TERMINAL_PROVISIONAL' if terminal else 'HELD')
           and (not confirmed or supported and d['supported_observed_n']==d['closed_n'])
           and (not terminal or status=='REVIEW' and d['terminal_observed_n']==d['closed_n']),'disease endpoint')
    c['observed']+=1
    c['candidate_rows']+=1
    c['measured']+=int(n!='.')
    if supported:
        _support(c,status,r['measurement_class'],n,confirmed)
    elif status=='REVIEW':
        c['review']+=1
        if n!='.':c['review_max']=max(c['review_max'],_number(n))
        if terminal:_hit(c,'terminal_provisional',n)
    else:
        c['unresolved']+=1
        _trials(c,[(d['short20_status'],d['short20_n'],t,z['disease_trial_n'],
                    z['disease_trial_check']=='MATCHES_NATIVE')])
    if d['run_check']=='EXTENSION_CHANGED':
        _hit(c,'held',n)
        c['held_after_max']=max(c['held_after_max'],_number(d['extended_n']))
        if r['measurement_class'] in ('POINT','LOWER_BOUND'):
            c['held_'+r['measurement_class'].lower()]+=1


def _summaries(p7,p9,p10,stack):
    meta={}
    for m in _rows(stack,p7/'locus_summary.tsv',META+['base_motif','base_ref_local_units','candidate_rows']+
                   [k+'_reads' for k in BASE]+['point_max','lower_bound_max'],True):
        key=MKEY(m)
        _check(key not in meta,'duplicate source summary')
        meta[key]=m
    tabs={name:_rows(stack,root/(name+'_LOCAL_ONLY.tsv.gz'),KEY) for root,names in
          ((p9,('general_ends','general_rescue','observed')),(p10,('changed_ends','candidate_check','disease_split'))) for name in names}
    native=defaultdict(Counter)
    disease=defaultdict(Counter)
    dmeta={}
    source=_rows(stack,p7/'flanks_LOCAL_ONLY.tsv.gz',FLANK,True)
    seen=defaultdict(set)
    for who,rows in groupby(source,itemgetter('run_id','sample_id','read_id')):
        seen_reads=seen[who[:2]]
        _check(who[2] not in seen_reads,'ungrouped source read')
        seen_reads.add(who[2])
        by=defaultdict(list)
        ids=set()
        panel=set()
        for r in rows:
            _check(r['evidence_id'] not in ids,'duplicate source evidence')
            ids.add(r['evidence_id'])
            _link(r,tabs)
            r['motif_ref_forward']=_unit(r['raw_unit'],r['strand'])
            key=MKEY(r)
            m=meta.get(key)
            _check(m and r['catalog_role']==m['catalog_role'],'source metadata')
            by[key].append(r)
            if r['catalog_role'] in ('PRIMARY','REFERENCE'):
                _check(r['target_source']=='STRchive' and r['target_region_id'] not in panel,'duplicate disease primary')
                panel.add(r['target_region_id'])
                # Several native phases may correspond to one disease unit.
                dkey=(*key[:-1],m['base_motif'])
                prior=dmeta.setdefault(dkey,m)
                _check(all(m[k]==prior[k] for k in ('gene','catalog_role','base_ref_local_units')),
                       'disease metadata changed')
                _disease(disease[dkey],r,m,tabs)
        for key,items in by.items():
            _native(native[key],items)
    for name,source in tabs.items():
        _check(next(source,None) is None,'unmatched '+name)
    _check(native and native.keys()==meta.keys(),'missing native locus')
    for k,c in native.items():
        m=meta[k]
        _check(all(c[a]==int(m[a+'_reads']) for a in BASE) and c['candidate_rows']==int(m['candidate_rows'])
               and all(str(c.get(a,'.'))==m[a] for a in ('point_max','lower_bound_max')),'dev7 replay')
    return native,disease,meta,dmeta,sum(map(len,seen.values()))


def reconcile(p7,p9,p10,out):
    """Read saved directories, create two local TSVs, return no identifiers."""
    with ExitStack() as stack:
        native,disease,source_meta,dmeta,nreads=_summaries(p7,p9,p10,stack)
    report={'reads_with_candidates':nreads}
    _check(not any((out/name).exists() for name in FILES),'output already exists')
    for name,tag,groups,meta in zip(FILES,('native','disease'),(native,disease),(source_meta,dmeta)):
        totals=Counter()
        with (out/name).open('x',encoding='utf-8',newline='') as stream:
            writer=csv.writer(stream,delimiter='\t',lineterminator='\n')
            writer.writerow(META+STAT+[k+'_max' for k in PEAK])
            for key in sorted(groups,key=lambda k:(meta[k]['disease_panel']!='CATALOG80',meta[k]['gene'],-groups[k]['observed'],k)):
                m,c=meta[key],groups[key]
                _check(c['observed']==sum(c[k] for k in ('supported','review','unresolved','duplicate_only'))
                       and c['supported']==c['point']+c['lower_bound']==c['standard']+c['short']
                       and c['confirmed']<=c['supported'] and c['dev9_candidate']+c['dev10_candidate']<=c['unresolved'],'tally')
                if tag=='disease':
                    m=dict(m,metric='DISEASE_LONGEST_EXACT_IN_GAP',motif_ref_forward=m['base_motif'],
                           ref_exact_units=m['base_ref_local_units'])
                writer.writerow([m[k] for k in META]+[c[k] for k in STAT]+[c.get(k+'_max','.') for k in PEAK])
                totals.update({k:c[k] for k in STAT})
        report[tag+'_loci']=len(groups)
        report.update({tag+'_'+k:totals[k] for k in STAT})
    return report
