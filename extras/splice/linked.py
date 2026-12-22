"""Splicing from report read_links or the preserved ENCSR307SHM archive."""
import argparse
import json
import sys
import tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
if __name__=='__main__':
    sys.path.insert(0,str(ROOT))
import splice
from rnasplice import inputs as ip, links, VERSION
from rnasplice.annotation import Annotation
from rnasplice.analyze import Summary
from types import SimpleNamespace


def run(root,out,workers,expected=None,run_sample=None):
    root=root.resolve()
    out=out.resolve()
    ip.require(1<=workers<=16,'Choose --jobs between 1 and 16')
    ip.require(not out.exists() and not out.is_relative_to(root),'Use a new output outside the input directory')
    paths,jobs,q,mode=links.plan(root)
    resources={k:ROOT/'resources'/k for k in ip.RESOURCES}
    paths.update(resources)
    before=ip.stamp(paths)
    hashes={k:ip.sha(p) for k,p in paths.items() if '/' not in k and not k.startswith('shard_')}
    if expected is not None:
        ip.require(hashes['index']==expected,'Archive differs from the previous QC fingerprint')
    ip.require(all(hashes[k]==v for k,v in ip.RESOURCES.items()),'Wrong GENCODE or panel resource')
    model=Annotation(resources['gencode50.panel.gtf.gz'],resources['catalog80.tsv'])
    ip.require(len(model.catalog)==80 and sum(bool(model.exons(t)) for t in model.catalog)==77,
               'Reference coverage mismatch')
    ms=ip.measures(paths,model.catalog,q)
    if run_sample is not None:
        ip.require({key[:2] for key in ms}=={run_sample},'ENCSR307SHM run/sample mismatch')
    if mode=='RC2_LINKS':
        group='specified' if ip.SPECIFIED in q['files'] else 'disease'
        ip.require(q['views'][group]==len(ms) and q['views'][group+'_counted']==sum(
            int(x['specified_count_once']) for x in ms.values()),'Panel totals differ from report')
    qc=dict(version=VERSION,source=mode,input_sha256=hashes,shards=len(jobs),
            min_anchor=8,min_mapq=20,panel_size=80,assembly='GRCh38',gencode='50',
            fixture=bool(q.get('fixture')),script_sha256={f.name:ip.sha(f) for f in
            [ROOT/'linked.py',ROOT/'splice.py',*sorted((ROOT/'rnasplice').glob('*.py'))]})
    if 'version' in q:qc['upstream_version']=q['version']
    if mode=='RC2_LINKS' and 'code' in q['source']:qc['upstream_code']=q['source']['code']
    if mode=='RC2_LINKS' and 'version' in q:qc['source']='REPORT_LINKS'
    params=SimpleNamespace(min_anchor=8,min_mapq=20)
    out.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dest=Path(tmp)/'result'
        dest.mkdir(mode=0o700)
        splice.process(dest,paths,Summary(model),model,params,qc,
                       links.iterate(ms,model.catalog,jobs,workers))
        ip.require(qc['pairs']['read_target_pairs']==len(ms) and ip.stamp(paths)==before,
                   'Reconciliation failed or inputs changed during analysis')
        qc['outputs']={p.name:ip.sha(p) for p in sorted(dest.iterdir())}
        (dest/'QC.json').write_text(json.dumps(qc,sort_keys=True,indent=2)+'\n')
        ip.require(not out.exists(),'Output already exists')
        dest.rename(out)
    return qc


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--jobs',type=int,default=6)
    args=ap.parse_args()
    stats=run(args.input,args.out,args.jobs)
    print(stats['pairs'])
    print(args.out/'review.html')
