"""Optional post-processing for completed RNA-TR-Scout reports."""
from pathlib import Path
import argparse, csv, json, os, sys, tempfile
if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import linked
from rnasplice.inputs import require, sha
from rnasplice import VERSION

UPSTREAM={
    '0.6.0':'28f07da498eb618cf4e7a19ec7cc998ac95fa56e758bd4ebf9a5ef74511a6e48',
    '0.6.0rc3':'bfe788354b4a46d986d7e1c0043d3100841b1e9ab0041f1770dfde46db0d7560',
    '0.6.0rc4':'517d83bcd24436df6c739a4389b9141ed158ee1e0d2181baebd0ad051ab69cff',
    '0.6.0rc6':'2ec277619e42c7890a996d811e9a76ecc4cfa783a311320b7a07327aa68c1062',
}
FULL_ID=('ENCSR307SHM_stage15c_full5312696_seed20260809_mm2splice_v1','ENCSR307SHM')

def validate(q,expected=None):
    ver=q.get('version')
    require(q.get('complete') is True and not q.get('fixture') and not q.get('demo') and
            ver in UPSTREAM,'Use a completed v0.6.0, RC3, RC4 or RC6 report.')
    require(q.get('source',{}).get('code')==UPSTREAM[ver],'The source fingerprint does not match the report version.')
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
                qc['source']=='REPORT_LINKS' and qc['upstream_version']==ver and qc['upstream_code']==UPSTREAM[ver],'The input version or report contents changed during processing.')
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
