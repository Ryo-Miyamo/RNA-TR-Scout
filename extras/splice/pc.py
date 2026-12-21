"""Write an aggregate transfer package only. No per-read output."""
import json,zipfile
from rnasplice import VERSION

PUBLIC_TABLES = ('panel.tsv','sites.tsv','partners_by_repeat.tsv','skip_by_repeat.tsv','review.html')


def export(base,tag,results):
    path=base/('RNATR_splice_report_'+tag+'_UPLOAD.zip')
    base.mkdir(exist_ok=True,parents=True)
    with zipfile.ZipFile(path,'x',compression=zipfile.ZIP_DEFLATED) as z:
        summary=dict(version=VERSION,scope='aggregate only',checks={})
        for name,(folder,qc) in results.items():
            summary['checks'][name]={k:qc[k] for k in ('source','input_sha256','shards','pairs','events',
                                    'junction_flags','pair_flags','active_targets','distinct_reads','fixture','script_sha256','assembly','gencode','min_anchor','min_mapq')}
            if 'upstream_version' in qc:summary['checks'][name]['upstream_version']=qc['upstream_version']
            if 'upstream_code' in qc:summary['checks'][name]['upstream_code']=qc['upstream_code']
            for table in PUBLIC_TABLES:
                z.write(folder/table,name+'/'+table)
        z.writestr('QC.json',json.dumps(summary,indent=2,sort_keys=True)+'\n')
    return path
