"""Add review indicators to a local multi14 event audit table.

The original columns and calls are retained. The optional aggregate ZIP mode
can only classify anonymous priority strata, not trace individual reads.
"""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
from pathlib import Path
import tempfile
import zipfile

CHECKS = ('flip_phase','aln_opp_distinct_target','aln_opp_distinct_parts')
FIELDS = ('review_motif','review_alignment','review_location','review_boundary',
          'review_general_support','review_reasons_added')
REQUIRED = set(CHECKS) | set('support_table native_link native_end long_list display_link decision count_once'.split())


def _require(value, reason):
    if not value:
        raise ValueError(reason)


def annotate(row):
    """Attach geometry and correspondence indicators without reclassifying calls."""
    def one(key):
        _require(str(row[key]) in ('0', '1'), 'Invalid binary indicator ' + key)
        return str(row[key]) == '1'

    flip, returning, parts = map(one, CHECKS)
    supported = one('support_table')
    _require(not parts or returning, 'Invalid opposite-strand hierarchy')
    _require(not supported or
             (str(row['count_once']) == '1' and row['decision'] in ('SHORT_SUPPORT','STANDARD_SUPPORT')),
             'Invalid general support row')
    loc = row['native_link']
    _require(not supported or loc not in ('ABSENT', '.', ''), 'Missing supported interval')
    _require(not supported or row['native_end'] not in ('.', ''), 'Missing boundary check')
    reasons = []
    if flip:
        reasons.append('MOTIF_REVERSED')
    if returning:
        reasons.append('OPPOSITE_TARGET_REVISIT')
    if parts:
        reasons.append('OPPOSITE_PARTS')
    other_pos = supported and loc != 'ONE_PART'
    if other_pos:
        reasons.append('CHECK_SUPPORTED_POSITION')
    boundary = supported and row['native_end'] != 'BOTH_ENDS_SEEN'
    if boundary:
        reasons.append('CHECK_SUPPORTED_ENDS')
    review = supported and bool(reasons)
    if one('long_list') and row['display_link'] != 'ONE_PART':
        reasons.append('CHECK_DISPLAY_POSITION')
    return dict(zip(FIELDS, (int(flip), int(returning), int(other_pos),
                             int(boundary), int(review), '|'.join(reasons) or '.')))


def _read_aggregate(path):
    with zipfile.ZipFile(path) as z:
        for name in ('QC.json', 'priority_counts.tsv'):
            _require(z.namelist().count(name)==1 and z.getinfo(name).file_size < 64*1024**2,
                     'Invalid audit archive member')
        qc = json.loads(z.read('QC.json'))
        _require(qc['version']=='multi14.1' and qc['complete'] and not qc['failed_shards']
                 and qc['shards_ok']==qc['shards_expected'], 'Incomplete archive')
        text = z.read('priority_counts.tsv').decode('utf-8-sig')
    return io.StringIO(text), qc['over_half']


def export(source, dest):
    """Write a separate review table and a complete copy with appended labels."""
    source, dest = Path(source), Path(dest)
    _require(not dest.exists(), 'Choose a new directory')
    aggregated = source.suffix == '.zip'
    if aggregated:
        stream, expected = _read_aggregate(source)
    else:
        stream = (gzip.open if source.suffix=='.gz' else open)(
            source, 'rt', encoding='utf-8-sig', newline='')
    tally = Counter()
    ids = set()
    with stream, tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp)/'results'
        stage.mkdir()
        rd = csv.DictReader(stream, delimiter='\t')
        names = rd.fieldnames or []
        _require(REQUIRED <= set(names) and not set(FIELDS).intersection(names)
                 and len(names)==len(set(names)), 'Wrong input schema')
        if not aggregated:
            _require({'evidence_id','read_id','repeat_event_id','cohort'} <= set(names), 'Need audit detail')
        suffix = '_counts.tsv' if aggregated else '_LOCAL_ONLY.tsv.gz'
        opener = open if aggregated else gzip.open
        base = 'priority' if aggregated else 'multi'
        with opener(stage/(base+suffix),'xt',encoding='utf-8',newline='') as complete, \
             opener(stage/('support_review'+suffix),'xt',encoding='utf-8',newline='') as review:
            writers = [csv.DictWriter(f,fieldnames=names+list(FIELDS),delimiter='\t',lineterminator='\n') for f in (complete,review)]
            for w in writers:
                w.writeheader()
            for r in rd:
                _require(None not in r and None not in r.values(), 'Malformed row')
                if not aggregated:
                    key = r['evidence_id']
                    _require(key not in ('','.') and key not in ids, 'Duplicate or missing evidence')
                    _require(r['cohort'] in ('GT50','LE50','NO_EXACT'), 'Invalid cohort')
                    ids.add(key)
                n = int(r['events']) if aggregated else 1
                _require(n>0,'Invalid event count')
                labels = annotate(r)
                annotated = {**r, **labels}
                writers[0].writerow(annotated)
                if labels['review_general_support']:
                    writers[1].writerow(annotated)
                for subset in (['GT50_PRIORITY'] if aggregated else ['ALL_MULTI',r['cohort']]):
                    for k,val in [('rows',1),('support_table',int(r['support_table'])),('long_list',int(r['long_list'])),
                                  ('review_general_support',labels['review_general_support']),
                                  ('review_and_listed',labels['review_general_support']*int(r['long_list']))]:
                        tally[subset,k] += n*val
        if aggregated:
            for k in ('support_table','long_list'):
                _require(tally['GT50_PRIORITY',k]==expected[k], 'Incomplete counted or displayed subset')
        with (stage/'review_counts.tsv').open('x',encoding='utf-8',newline='') as f:
            w = csv.writer(f,delimiter='\t',lineterminator='\n')
            w.writerow(['subset','metric','events'])
            w.writerows((group,k,tally[group,k]) for group,k in sorted(tally))
        _require(not dest.exists(),'Output directory now exists')
        stage.rename(dest)
    return tally


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    export(args.source,args.out)
    print(args.out/'review_counts.tsv')


if __name__=='__main__':
    main()
