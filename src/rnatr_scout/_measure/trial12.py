"""Recount saved trial intervals in native and disease phase on raw FASTQ.

One row per available trial gap. SHORT20 and the dev10 trial may refer to
the same read and must not be summed as independent observations. A bounded
zero is observable, unlike a missing interval or an ambiguous motif. Results
are diagnostic and never modify a decision, count, or assignment.
"""
from bridge import cr

ID = 'run_id sample_id read_id evidence_id target_source target_region_id strand'.split()
FIELDS = ID + ('''gene primary_id method outcome gap_a gap_b
    decision count_once review_reasons trial_status disease_decision disease_count_once disease_reasons
    short20_status short20_geometry short20_marker split_class split_overlap boundary_source
    native_short20_status trial_split_class trial_split_overlap saved_native_trial_n
    raw_unit native_trial_n native_trial_runs native_trial_extended_n native_trial_extended_runs
    disease_motif disease_read_unit disease_trial_n disease_trial_runs disease_trial_ties
    disease_trial_extended_n disease_trial_extended_runs disease_trial_extended_ties
    disease_trial_extension disease_trial_check native_comparison native_extended_comparison
    trial_reasons adoption''').split()


def _require(test, reason):
    if not test:
        raise ValueError('Trial recount: '+reason)


def _same(a,b,keys):
    _require(all(a[k]==b[k] for k in keys),'identity or status mismatch')


def _bounds(row,left,right,length):
    a,b=row[left],row[right]
    _require((a in cr.MISSING)==(b in cr.MISSING),'incomplete interval')
    if a in cr.MISSING:
        return None
    a,b=int(a),int(b)
    _require(0<=a<b<=length,'interval outside raw read')
    return a,b


def _expect(row,n,runs,value):
    _require((str(row[n]),row[runs])==(str(value[0]),cr.encode(value[1])),'saved measurement mismatch')


def _compare(value,other):
    if value[0]!=other[0]:return 'COUNT'
    if not value[0]:return 'BOTH_ZERO'
    return 'SAME' if value==other else 'POSITION'


def _check(fixed,ext,spans):
    if fixed[0]<2:return 'FEWER_THAN_TWO'
    if len(fixed[1])!=1:return 'MULTIPLE'
    if fixed!=ext:return 'EXTENDS'
    return 'MATCHES_NATIVE' if fixed[1]==spans else 'DIFFERENT'


def _record(seq,r,d,t,z,interval):
    a,b=interval
    short=t is None
    method='SHORT20' if short else t['method']
    outcome=d['short20_status'] if short else t['outcome']
    obj=dict.fromkeys(FIELDS,'.')
    for src,keys in ((r,ID+['decision','count_once','review_reasons','trial_status','raw_unit']),
                     (d,'gene primary_id disease_decision disease_count_once disease_reasons disease_motif disease_read_unit short20_status short20_geometry short20_marker'.split()),
                     (z,['split_class','split_overlap','boundary_source'])):
        obj.update({key:src[key] for key in keys})
    obj.update(method=method,outcome=outcome,gap_a=a,gap_b=b,adoption='NEVER')
    native,native_ext=cr.measure(seq,r['raw_unit'],a,b)
    obj.update(native_trial_n=native[0],native_trial_runs=cr.encode(native[1]),
               native_trial_extended_n=native_ext[0],native_trial_extended_runs=cr.encode(native_ext[1]))
    if not short:
        # The panel split check may refer to a different gap on this read.
        obj.update(native_short20_status=t.get('short20_status','.'),
                   trial_split_class=t['split_class'],trial_split_overlap=t.get('split_overlap','.'),
                   saved_native_trial_n=t['n'])
        # dev10 omits native lengths below two, but still recounts the disease unit.
        if t['n'] not in cr.MISSING:
            _expect(t,'n','positions',native)
            _expect(t,'extended_n','extended_runs',native_ext)
        else:
            _require(native[0]<2 and t['outcome']=='TOO_SHORT' and
                     all(t[k] in cr.MISSING for k in ('positions','extended_n','extended_runs')),
                     'missing native measurement')
    reasons=[outcome]
    if not short and t['split_class'] not in ('.','NO_SA'):
        reasons.append(t['split_class'])
    if short and d['short20_geometry'] not in ('.','CLEAR'):
        reasons.append(d['short20_geometry'])
    unit=d['disease_read_unit']
    if unit in cr.MISSING:
        _require(not short and z['disease_trial_n']==z['disease_trial_check']=='.','missing disease unit')
        reasons.append('NO_FIXED_UNIT')
    else:
        fixed,ext=cr.measure(seq,unit,a,b)
        # Match dev10's comparison to the archived native placement, even
        # when a sub-threshold native result had no archived positions.
        check=_check(fixed,ext,native[1] if short else cr.decode(t['positions']))
        if short:
            _expect(d,'short20_n','short20_runs',fixed)
            _require(fixed[0]>=2,'subthreshold short trial')
        else:
            _require((str(z['disease_trial_n']),z['disease_trial_check'])==(str(fixed[0]),check),
                     'saved disease recount mismatch')
        same,after=_compare(fixed,native),_compare(ext,native_ext)
        obj.update(disease_trial_n=fixed[0],disease_trial_runs=cr.encode(fixed[1]),
                   disease_trial_ties=len(fixed[1]),disease_trial_extended_n=ext[0],
                   disease_trial_extended_runs=cr.encode(ext[1]),disease_trial_extended_ties=len(ext[1]),
                   disease_trial_extension=int(ext!=fixed),disease_trial_check=check,
                   native_comparison=same,native_extended_comparison=after)
        if fixed[0]<2:reasons.append('FEWER_THAN_TWO')
        if len(fixed[1])>1:reasons.append('MULTIPLE')
        if ext!=fixed:reasons.append('EXTENDS')
        if len(ext[1])>1:reasons.append('EXTENDED_MULTIPLE')
        if same not in ('SAME','BOTH_ZERO'):reasons.append('NATIVE_'+same)
        if after not in ('SAME','BOTH_ZERO'):reasons.append('EXTENDED_NATIVE_'+after)
    obj['trial_reasons']='|'.join(dict.fromkeys(reasons))
    return {k:str(obj[k]) for k in FIELDS}


def records(seq,r,d,t,z):
    """Return SHORT20 then SPLICE/ONE_WEAK if saved gaps exist, in raw orientation."""
    _same(r,d,ID[:4]+['strand','decision','count_once'])
    _same(r,z,ID)
    _same(d,z,['primary_id','gene','disease_decision','attribution'])
    _require(r['target_region_id']==d['primary_id'] and r['strand'] in ('+','-'),'target')
    motif=d['disease_motif']
    expected=motif if r['strand']=='+' else cr.rc(motif)
    _require(d['disease_read_unit']==(expected if motif and not set(motif)-set('ACGT') else '.'),
             'disease motif orientation')
    saved=(z['new_trial'],str(z['native_trial_n']))
    if t is not None:
        _same(r,t,ID)
        _require(t['method'] in ('SPLICE','ONE_WEAK') and saved==(t['outcome'],str(t['n'])),'dev10 join')
    else:
        _require(saved==('NOT_TESTED','.'),'lost dev10 trial')
    seq=seq.upper()
    result=[]
    short=_bounds(d,'short20_start','short20_end',len(seq))
    if short:
        result.append(_record(seq,r,d,None,z,short))
    else:
        _require(d['short20_n']==d['short20_runs']=='.','short trial missing gap')
    trial=None if t is None else _bounds(t,'gap_a','gap_b',len(seq))
    if trial:
        result.append(_record(seq,r,d,t,z,trial))
    else:
        _require(z['disease_trial_n']==z['disease_trial_check']=='.' and
                 (t is None or all(t[k] in cr.MISSING for k in ('n','positions','extended_n','extended_runs'))),
                 'dev10 measurement missing gap')
    return result
