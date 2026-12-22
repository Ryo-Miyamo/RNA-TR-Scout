"""Measure one v0.5.0 shard in an isolated process, without remapping or changing inputs."""
import argparse
from contextlib import redirect_stdout
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
FIELDS = ('fastq', 'calls', 'projection', 'alignment', 'fasta', 'fai')


def build(fastq, calls, projection, alignment, fasta, fai, dest, jobs=1, review20=False, tx_index=None):
    """Build a new shard directory. Return the measurement report as a dictionary.

    Only Python standard library imports run in the parent. Two mutually
    exclusive pinned analysis modules are deliberately run in isolated processes.
    """
    inputs = (fastq, calls, projection, alignment, fasta, fai)
    cmd = [sys.executable, '-I', '-B', HERE / 'adapter.py']
    if review20:
        cmd.append('--review20')
    if tx_index is not None:
        cmd.extend(('--tx-index', str(tx_index)))
    for key, path in zip(FIELDS, inputs, strict=True):
        cmd.extend(('--' + key, Path(path).expanduser()))
    output = Path(dest).expanduser()
    subprocess.run([*cmd, '--dest', output, '--jobs', str(jobs)], check=True)
    return json.loads((output / 'measurement.json').read_text(encoding='utf-8'))


def _state(paths):
    def stamp(path):
        st = path.stat()
        return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns
    return tuple(map(stamp, paths))


def _layout(work, projection, alignment):
    # Use the historical directory grammar so the frozen measurement code
    # opens exactly these two supplied tables. Never discover adjacent run files.
    pr = work / '11_projection' / 'input' / 'v0.3.3' / 'read_target_projection.v0.3.3.tsv.gz'
    al = work / '11_assignment' / 'input' / 'alignment_segments.tsv.gz'
    for link, path in ((pr, projection), (al, alignment)):
        with path.open('rb') as f:
            if f.read(2) != b'\x1f\x8b':
                raise ValueError('Projection and alignment tables must each be gzip compressed')
        link.parent.mkdir(parents=True)
        link.symlink_to(path)
    return pr


def _write(work, paths, jobs, review20=False, tx_index=None):
    # This entry point executes only within a separate interpreter.
    sys.path.insert(0, str(HERE))
    from bridge import digest, disease_arms, require
    from alternate import alternate_references
    from joint import joint, LIMITS
    fq, calls, proj, align, fa, ix = paths
    before = _state(paths)
    projection = _layout(work, proj, align)
    arms = disease_arms.load_fasta(fa, ix)
    alts = alternate_references(fa, ix)
    hashes = [digest(p) for p in paths[:4]] + [disease_arms.FA_SHA, disease_arms.FAI_SHA]
    out = work / 'tables'
    out.mkdir(mode=0o700)
    cmd = [sys.executable, '-I', '-B', HERE / 'core7' / 'measure.py',
           fq, calls, projection, fa, ix, out, str(jobs)]
    with (out / 'measure.log').open('x', encoding='utf-8') as log:
        subprocess.run(cmd, stdout=log, check=True)
        v = json.loads((out / 'base.json').read_text(encoding='utf-8'))
        with redirect_stdout(log):
            result = joint(out, fq, out, fa, ix, arms, alts, [work], review20=review20, tx_index=tx_index)
    require(v['n_eligible'] == result['counts']['source_rows'] and
            v['views']['distinct_reads'] == result['counts']['reads_with_candidates'],
            'Inconsistent shard row counts')
    require(_state(paths) == before, 'Inputs changed while measuring')
    result['measurement'] = v
    code = hashlib.sha256()
    for path in sorted(HERE.rglob('*')):
        if path.is_file() and path.suffix in {'.py', '.tsv'}:
            code.update((path.relative_to(HERE).as_posix() + '\0' + digest(path)).encode())
    report = dict(schema='rnatr-single-shard-1', measurement_engine='catalog-rc6',
                  code_sha256=code.hexdigest(), thresholds=list(LIMITS),
                  input_sha256=dict(zip(FIELDS, hashes, strict=True)), result=result,
                  files={p.name: digest(p) for p in sorted(out.iterdir()) if p.is_file()})
    with (out / 'measurement.json').open('x', encoding='utf-8') as f:
        json.dump(report, f, sort_keys=True, indent=2, allow_nan=False)
        f.write('\n')
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in (*FIELDS, 'dest'):
        parser.add_argument('--' + key, type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--review20', action='store_true')
    parser.add_argument('--tx-index', type=Path)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    dest = args.dest.expanduser().absolute()
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(dest)
    paths = [getattr(args, k).expanduser().absolute() for k in FIELDS]
    if any(not p.is_file() for p in paths):
        raise ValueError('One or more input files are missing')
    dest.parent.mkdir(parents=True, exist_ok=True)
    os.umask(0o077)
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix='.measure-') as tmp:
        out = _write(Path(tmp), paths, args.jobs, review20=args.review20, tx_index=args.tx_index)
        if dest.exists() or dest.is_symlink():
            raise FileExistsError(dest)
        out.rename(dest)


if __name__ == '__main__':
    main()
