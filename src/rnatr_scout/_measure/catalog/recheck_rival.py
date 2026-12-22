"""Optional repeat competitor screen. Load once before processing any reads.

Use make_guard(dev7_dir)(seq, primary, motif_in_read_orientation). CLEAR means
only that dev7's outside-gap rival veto did not fire. No decision is changed.
Arms are public GRCh38 slices, forward orientation, 0-based half-open target.
Rebuild using the unpacked HG002_dev6 evidence prior/ref directory:
python3 -I -B recheck_rival.py path/to/prior/ref > regenerated.tsv
"""
from pathlib import Path
from hashlib import sha256
import csv
import json
import sys

ARMS = Path(__file__).with_name('panel_arms.tsv')
PAIRS = Path(__file__).with_name('catalog_pairs.tsv')
REF_SHA = '4db94040aad008c2a6cc1687f8060a3ab3001552b09c5744214bcd6bbe8a4c79'
ARMS_SHA = '69927cd76e9aec909771bc1f65e374b3d77ac941419c23405c43676dfb8c51e4'
MODULES = {
    'rival_arms': 'f11e12790ca7bcb40a2fb90a4223af6f44f3ccb18351a1964ecff4552753f500',
    'flank_core': '5ff34d70235d72cc9434cbb9f18836647796be14605664fbb419ecf84eb7fbac',
    'rnatr_units': 'c4f959905f29644b517db6201bf722e908344482a0ee6f05c78cdb40fe2fe066',
}
FIELDS = 'assembly gene motif chrom primary_source primary_id start end'.split()


def _check(ok, msg):
    if not ok:
        raise ValueError(msg)


def _rc(seq):
    return seq.translate(str.maketrans('ACGT', 'TGCA'))[::-1]


def _rows(path):
    with Path(path).open(encoding='ascii', newline='') as f:
        yield from csv.DictReader(f, delimiter='\t')


def regenerate(reference_dir, output, pairs=PAIRS):
    """Verify the original 16-locus reference register and each needed fragment."""
    refdir = Path(reference_dir)
    register = refdir / 'reference.tsv'
    _check(sha256(register.read_bytes()).hexdigest() == REF_SHA, 'Reference register mismatch')
    refs = {r['gene']: r for r in _rows(register)}
    # Reproduce only the archived reference fragments. Runtime arms are
    # independently loaded for the complete panel in disease_support.Engine.
    _check(sha256(ARMS.read_bytes()).hexdigest() == ARMS_SHA, 'Arm file mismatch')
    archived = {r['primary_id'] for r in _rows(ARMS)}
    primaries = {}
    for spec in _rows(pairs):
        if spec['primary_id'] not in archived:
            continue
        r = {k: spec[k] for k in FIELDS}
        gene = r['gene']
        _check(r['assembly'] == 'GRCh38' and primaries.setdefault(gene, r) == r,
               'Assembly or primary conflict')
    _check({r['primary_id'] for r in primaries.values()} == archived, 'Missing archived locus')
    writer = csv.DictWriter(output, fieldnames=FIELDS + ['left100','right100','seq_sha256','url'],
                            delimiter='\t', lineterminator='\n')
    writer.writeheader()
    for gene, spec in sorted(primaries.items()):
        meta = refs[gene]
        src = json.loads((refdir / (gene + '.json')).read_text())
        sequence = src['dna'].upper()
        lo, hi = int(meta['start']), int(meta['end'])
        _check((src['genome'],src['chrom'],src['start'],src['end']) ==
               ('hg38',spec['chrom'],lo,hi) and meta['chrom'] == spec['chrom'],
               'Fragment assignment mismatch')
        _check(len(sequence) == hi-lo and sha256(sequence.encode('ascii')).hexdigest() ==
               meta['seq_sha256'], 'Fragment length or digest mismatch')
        a,b = int(spec['start'])-lo, int(spec['end'])-lo
        _check(100 <= a < b <= len(sequence)-100, 'Insufficient reference coverage')
        left,right = sequence[a-100:a], sequence[b:b+100]
        _check(not set(left+right)-set('ACGT'), 'Ambiguous reference')
        writer.writerow(dict(spec, left100=left, right100=right,
                             seq_sha256=meta['seq_sha256'], url=meta['url']))


def _veto(dev7_dir):
    root = Path(dev7_dir).resolve()
    for name,digest in MODULES.items():
        src = root / (name + '.py')
        _check(sha256(src.read_bytes()).hexdigest() == digest, 'Unexpected dev7 source: '+name)
        if name in sys.modules:
            _check(Path(sys.modules[name].__file__).resolve() == src.resolve(),
                   'Conflicting module: '+name)
    sys.path.insert(0,str(root))
    try:
        import rival_arms
        return rival_arms.veto
    finally:
        sys.path.pop(0)


def make_guard(dev7_dir, arms_file=ARMS):
    """The measured primary branch determines width. No terminal or guessed pair."""
    _check(sha256(Path(arms_file).read_bytes()).hexdigest() == ARMS_SHA, 'Arm file mismatch')
    arms = {}
    for t in _rows(arms_file):
        key = (t['primary_source'],t['primary_id'],t['chrom'],t['start'],t['end'])
        motif,left,right = t['motif'],t['left100'],t['right100']
        arms[key+('+',)] = (motif,left,right)
        arms[key+('-',)] = (_rc(motif),_rc(right),_rc(left))
    veto = _veto(dev7_dir)

    def guard(seq, primary, read_oriented_disease_unit):
        key = tuple(str(primary.get(k,'')) for k in
                    ('target_source','target_region_id','target_chrom','target_start','target_end','strand'))
        if (key not in arms or primary.get('decision') != 'REVIEW'
                or primary.get('terminal_side') != 'NONE'):
            return 'NOT_TESTABLE'
        motif,left,right = arms[key]
        if motif != read_oriented_disease_unit:
            return 'NOT_TESTABLE'
        support = primary.get('support')
        if support not in ('SHORT_ONLY','STANDARD_ONLY','BOTH'):
            return 'NOT_TESTABLE'
        branch = 'short' if support == 'SHORT_ONLY' else 'std'
        try:
            a,b = (int(str(primary.get(k))) for k in ('gap_start','gap_end'))
        except ValueError:
            return 'NOT_TESTABLE'
        if (primary.get(branch+'_pair_status','PAIRED') != 'PAIRED'
                or str(primary.get(branch+'_gap_start',a)) != str(a)
                or str(primary.get(branch+'_gap_end',b)) != str(b)
                or not 0 <= a < b <= len(seq)):
            return 'NOT_TESTABLE'
        seq = seq.upper()
        if motif*2 not in seq[a:b] or set(seq[a:b])-set('ACGT'):
            return 'NOT_TESTABLE'
        decision = 'SHORT_SUPPORT' if branch == 'short' else 'STANDARD_SUPPORT'
        scratch = dict(primary, decision=decision, raw_unit=motif, gap_start=a, gap_end=b)
        flag = veto(seq,scratch,left,right)
        _check(flag in ('NONE','RIVAL_FLANK_PAIR','RIVAL_LOWER_IDENTITY'), 'Unexpected rival flag')
        return 'CLEAR' if flag == 'NONE' else flag
    return guard


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    regenerate(sys.argv[1], sys.stdout)
