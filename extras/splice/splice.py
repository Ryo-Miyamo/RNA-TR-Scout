#!/usr/bin/env python3
"""Join repeat measurements to the selected RNA alignment for one local rc1 shard."""
import argparse
from collections import Counter
from contextlib import contextmanager
import csv
import gzip
import io
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
if __name__ == '__main__':
    sys.path.insert(0, str(HERE))
from rnasplice import VERSION, analyze as an, inputs
from rnasplice.annotation import Annotation
from rnasplice.report import render


@contextmanager
def table(path, keys):
    with path.open('xb') as raw:
        stream = (gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0, compresslevel=3)
                  if path.suffix == '.gz' else raw)
        with io.TextIOWrapper(stream, encoding='utf-8', newline='') as handle:
            w = csv.writer(handle, delimiter='\t', lineterminator='\n')
            w.writerow(keys)
            def write(row):
                if isinstance(row, dict):
                    row = [row[k] for k in keys]
                inputs.require(len(row) == len(keys), 'Incorrect output width')
                w.writerow(row)
            yield write


def run(args):
    out = args.out.absolute()
    inputs.require(not out.exists() and not out.is_symlink(), "Choose a new --out directory")
    inputs.require(args.min_anchor >= 1 and 0 <= args.min_mapq <= 254, "Invalid threshold")
    paths = {k:getattr(args,k) for k in ('calls','projection','alignment')}
    if args.report:
        qc_path = args.report/'QC.json'
        name = inputs.measurement_name(json.loads(qc_path.read_bytes())['files'])
        paths.update(measurements=args.report/name, qc=qc_path)
    else:
        paths['measurements'] = args.archive_measurements
    paths.update({k:HERE/'resources'/k for k in inputs.RESOURCES})
    before = inputs.stamp(paths)
    hashes, mode = inputs.verify(paths)
    model = Annotation(paths['gencode50.panel.gtf.gz'], paths['catalog80.tsv'])
    inputs.require(len(model.catalog)==80 and sum(bool(model.exons(t)) for t in model.catalog)==77,
                   "Unexpected annotation coverage")
    summary = an.Summary(model)
    qc = dict(version=VERSION, source=mode, input_sha256=hashes, min_anchor=args.min_anchor,
              min_mapq=args.min_mapq, assembly="GRCh38", gencode="50", panel_size=len(model.catalog),
              single_shard=True, script_sha256={p.name:inputs.sha(p) for p in
                  [Path(__file__).resolve(), *sorted((HERE/'rnasplice').glob('*.py'))]})
    if args.report:
        src = json.loads(paths['qc'].read_text(encoding='utf-8'))
        qc['upstream_version'] = src.get('version','.')
        qc['upstream_scope'] = src.get('scope','.')
    out.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as scratch:
        dest = Path(scratch)/'result'
        dest.mkdir(mode=0o700)
        process(dest,paths,summary,model,args,qc)
        inputs.require(before == inputs.stamp(paths), "Inputs changed during analysis")
        qc['outputs'] = {f.name:inputs.sha(f) for f in sorted(dest.iterdir())}
        (dest/'QC.json').write_text(json.dumps(qc,indent=2,sort_keys=True)+'\n',encoding='utf-8')
        inputs.require(not out.exists() and not out.is_symlink(), 'Output already exists')
        dest.rename(out)
    return qc


def process(dest,paths,summary,model,args,qc,joined=None):
    totals, events, errors, local = Counter(), Counter(), Counter(), Counter()
    reads = set()
    with table(dest/'reads.tsv.gz', an.READ) as detail, table(dest/'junctions.tsv.gz', an.EVENT) as event, table(
            dest/'candidate_links.tsv', an.EVENT) as candidates:
        for m,p,a in (inputs.joined(paths,model.catalog) if joined is None else joined):
            read, links = an.record(m,p,a,model,args.min_anchor,args.min_mapq)
            detail(read)
            summary.add(read,links)
            reads.add(m['read_id'])
            errors.update(k for k in read['pair_flags'].split('|') if k!='.')
            for j in links:
                event(j)
                if j['reference_event']=='SKIP' or j['annotation'].startswith('NEW_'):
                    candidates(j)
                    events['candidate_rows'] += 1
                events['N'] += 1
                events['pass'] += j['pass_joint']
                events['all/'+j['reference_event']+'/'+j['annotation']] += 1
                if j['pass_joint']:
                    events['pass/'+j['reference_event']+'/'+j['annotation']] += 1
                local.update(k for k in j['junction_flags'].split('|') if k!='.')
    panel = list(summary.panel())
    site_rows = list(summary.junctions())
    comparisons = list(summary.contrasts())
    choices = []
    for t,d,ac,site,shared,n,new,ref,other,total in an.choices(summary.sites):
        c = model.catalog[t]
        choices.append([t,c['gene'],c['transcript'],c['motif_tx'],c['chrom'],c['strand'],
                        d,ac,site['donor_label'],site['acceptor_label'],site['annotation'],
                        shared,n,new,ref,other,total])
    for name,keys,rows in (('panel',an.PANEL,panel),('sites',an.SITE_COUNTS,site_rows),
                           ('skip_by_repeat',an.COMPARISON,comparisons),('partners_by_repeat',an.CHOICES,choices)):
        with table(dest/(name+'.tsv'), keys) as write:
            for row in rows:
                write(row)
    for c in summary.totals.values():
        totals.update(c)
    inputs.require(totals['read_target_pairs'] == totals['no_N'] + totals['with_N']
                   and events['N']==sum(r[-3] for r in site_rows)
                   and events['pass']==sum(r[-2] for r in site_rows), 'Reconciliation failed')
    qc.update(distinct_reads=len(reads), pairs={k:totals[k] for k in an.COUNTS}, events=events,
              pair_flags=errors, junction_flags=local,
              active_targets=sum(bool(c['read_target_pairs']) for c in summary.totals.values()))
    render(dest/'review.html',qc,panel,site_rows,comparisons,choices)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument('--report',type=Path,help='compact or full rc1 report folder with QC.json')
    group.add_argument('--archive-measurements',type=Path,help='standalone observed table without QC hash verification. Exploratory only')
    for name in ('calls','projection','alignment','out'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--min-anchor',type=int,default=8,help='consecutive adjacent M or = per side (default 8)')
    p.add_argument('--min-mapq',type=int,default=20,help='default 20, MAPQ 255 always held')
    return p


if __name__ == '__main__':
    app = parser()
    args = app.parse_args()
    try:
        stats = run(args)
    except (KeyError, IndexError, OSError, ValueError, TypeError, EOFError, csv.Error) as exc:
        app.error(str(exc))
    print('RNATR splice',VERSION,stats['source'])
    print(json.dumps(stats['pairs'],sort_keys=True))
    print(args.out/'review.html')
