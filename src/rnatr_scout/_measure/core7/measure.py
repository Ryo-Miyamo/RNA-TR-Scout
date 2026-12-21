"""Isolated entry point for the archived dev7fix1 measurement and three views."""
import json,resource,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import run_flanks,views7

def main():
    fq,calls,proj,fa,ix,out=map(Path,sys.argv[1:7])
    start=time.monotonic()
    s=run_flanks.write_sidecar(fq,calls,[proj],fa,ix,out,out,int(sys.argv[7]),False)
    views=views7.generate(out,fa,ix,s['n_eligible'])
    if s['assignment']['no_assignment'] or s['assignment']['assignment_files']!=1:
        raise ValueError('incomplete assignment')
    report={k:s[k] for k in ('reads','n_calls','n_eligible','assignment')}
    g=s['groups']['ALL']
    double=g.get('extended_scale_sensitive',0)
    if g.get('extended',0)!=g.get('attribution/CROSSES_BOUNDARY',0)+double or (
            g.get('extended',0)!=views['extended_review_rows']):
        raise ValueError('extension audit mismatch')
    report['extended_scale_sensitive']=double
    report.update(views=views,seconds=round(time.monotonic()-start,3),
                  main_maxrss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                  child_maxrss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    with (out/'base.json').open('x') as f:json.dump(report,f,sort_keys=True)
if __name__=='__main__':main()
