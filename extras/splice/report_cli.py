"""Optional post-processing for completed RNA-TR-Scout reports."""
from pathlib import Path
import argparse, csv, json, os, sys, tempfile
if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import linked
from rnasplice.inputs import require, sha, SPECIFIED, measurement_name, class_schema
from rnasplice import VERSION

UPSTREAM={
    '0.6.0':'28f07da498eb618cf4e7a19ec7cc998ac95fa56e758bd4ebf9a5ef74511a6e48',
    '0.6.0rc3':'bfe788354b4a46d986d7e1c0043d3100841b1e9ab0041f1770dfde46db0d7560',
    '0.6.0rc4':'517d83bcd24436df6c739a4389b9141ed158ee1e0d2181baebd0ad051ab69cff',
    '0.6.0rc6':'2ec277619e42c7890a996d811e9a76ecc4cfa783a311320b7a07327aa68c1062',
}
ARCHIVED_SPECIFIED={
    '0.6.1.dev9':'c596bfc8e9ba4b09acdc1a45f8de15f7922b0fde73ca7c5964abb162493e411b',
    '0.6.1.dev1':'11720940af940635583fa8d34d5f96979e6773b1c615b4f2ae6405edf49a9898',
    '0.6.1.dev2':'e891cd3ac95f2c8bde9cfe06412941e24f9f16f78a2549c6b869ed89a0d8432d',
    '0.6.1.dev3':'ab48fcc8085490751d5999d8bce356d065e396b1326e81cf7f0cc7f61ee81853',
    '0.6.1.dev4':'b59953781594f3947d9b4a6bbd369eb6a5fb6e03a4fb02a271b0757c6d912409',
    '0.6.1.dev5':'96a97023468c91dada12374af3688340333b37328b87628fdf55804611f6fa80',
    '0.6.1.dev6':'54f318c812ff7867c981270af3e19da342166555c70102b0c30e1aec3643dd99',
    '0.6.1.dev7':'53882b67d7e5203354ec3357a1dd00431d46b6ae664746ece18090452f9c81d5',
    '0.6.1.dev8':'5a43e37951d46ca404e44192fcf2d811391358d344a930cfbda5953b7b33214b',
}
FULL_ID=('ENCSR307SHM_stage15c_full5312696_seed20260809_mm2splice_v1','ENCSR307SHM')


def current_source():
    """Use the same version and source fingerprint as the local report writer."""
    src = Path(__file__).resolve().parents[2] / 'src'
    sys.path.insert(0, str(src))
    try:
        from rnatr_scout import report_pipeline
        return report_pipeline.__version__, report_pipeline._code()
    finally:
        sys.path.remove(str(src))


def validate(q,expected=None):
    ver=q.get('version')
    require(q.get('complete') is True and not q.get('fixture') and not q.get('demo'),
            'Use a completed RNA-TR-Scout report.')
    class_schema(q)
    if SPECIFIED in q.get('files',{}):
        measurement_name(q['files'])
        version, code = current_source()
        if ver != version:
            require(ver in ARCHIVED_SPECIFIED, 'Unknown specified-motif report version.')
            code = ARCHIVED_SPECIFIED[ver]
    else:
        require(ver in UPSTREAM,'Unknown legacy report version.')
        code = UPSTREAM[ver]
    require(q.get('source',{}).get('code')==code,'The source fingerprint does not match the report version.')
    if expected is not None:
        require(ver==expected and q['shards']==144 and q['views']['reads']==5312696,
                'Expected the full validation dataset for the selected version.')
    return ver


def main():
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',required=True,type=Path,help='Completed report directory with read_links')
    parser.add_argument('--out',required=True,type=Path,help='New directory outside the report')
    parser.add_argument('--jobs',type=int,default=6,choices=range(1,17),metavar='N')
    args=parser.parse_args()
    src=args.input.expanduser().resolve()
    out=args.out.expanduser()
    require(not out.is_symlink() and not out.exists(), 'Choose a new output directory')
    out=out.resolve()
    require(not out.is_relative_to(src), 'Use a separate output location')
    qpath=src/'QC.json'
    require(qpath.is_file() and not qpath.is_symlink() and (src/'read_links').is_dir() and
            not (src/'manifest.json').exists(),'Choose a completed report directory containing QC.json and read_links.')
    report_hash=sha(qpath)
    q=json.loads(qpath.read_bytes())
    ver=validate(q)
    print('RNA-TR-Scout',ver,'→ splice',VERSION,flush=True)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        work=Path(temp)/'results'
        qc=linked.run(src,work,args.jobs)
        require(report_hash==qc['input_sha256']['report_qc']==sha(qpath) and
                qc['source']=='REPORT_LINKS' and qc['upstream_version']==ver and qc['upstream_code']==q['source']['code'],'The input version or report contents changed during processing.')
        n=qc['pairs']
        require(n['with_pass_link']==sum(n[k] for k in ('with_pass_upstream_only','with_pass_downstream_only','with_pass_both')),
                'Upstream, downstream and bidirectional counts do not sum to the linked pair count.')
        with (work/'panel.tsv').open(encoding='utf-8-sig') as handle:
            panel=list(csv.DictReader(handle,delimiter='\t'))
        require(len(panel)==len(set(r['primary_id'] for r in panel))==80 and
                all(sum(int(row[k]) for row in panel)==val for k,val in n.items()),'The panel must contain 80 unique intervals and its totals must match the read-level summary.')
        require(not out.exists() and not out.is_symlink(), 'Output appeared during execution')
        work.rename(out)
    print('PASS', n['read_target_pairs'], 'read–target pairs,', n['with_pass_link'], 'with linked junctions')
    print(out/'review.html')


if __name__=='__main__':
    main()
