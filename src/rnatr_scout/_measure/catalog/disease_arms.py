"""Verified genomic flanks for disease-profile competitor checks, Python 3.10+.

load() returns {STRchive_id: (left100, right100)} for 15 loci in the frozen
UCSC hg38 fragments. load_fasta(fa, fai) returns the same mapping built for
all eligible loci in dev7's uncompressed GENCODE v50 GRCh38 primary assembly.
It requires the *exact* dev7 FASTA and FAI bytes (baseinputs.py digests).
Call once per job. Neither function uses the network or reads sample data.
Missing keys mean untestable. Do not infer a negative competitor screen.

catalog80.tsv is the unchanged dev7/resources table, derived from STRchive
v2.24.2 (see notices/STRchive_ATTRIBUTION_CC_BY_4.0.txt). Of 80 definitions
65 have concrete ACGT units. disease_arms.tsv records coverage of every ID,
including missing arms as periods. seq_sha256 covers the entire uppercase
DNA fragment in the corresponding public UCSC API response, not just its arms.
To regenerate using the HG002 dev6 evidence archive, run
python3 -I -B disease_arms.py /path/to/prior/ref > regenerated.tsv
and compare with disease_arms.tsv. All 16 source fragments are verified,
including PABPN1 whose GCN unit is excluded from exact-motif analysis.

Targets are GRCh38 genomic [start0,end0), zero-based. Arms are genomic
[start0-100,start0), [end0,end0+100), both in forward orientation. Validate
source, ID, chrom and coordinates before lookup. On a negative-strand read,
reverse-complement both and swap them. These are reference arms for rechecking
the original measured branch only. Never supply new flanks across a splice or
replace the selected alignment block with these windows.
"""
from hashlib import sha256
from pathlib import Path
import csv
import json
import sys

CATALOG = Path(__file__).with_name('catalog80.tsv')
ARMS = Path(__file__).with_name('disease_arms.tsv')
CATALOG_SHA = '85d269c8bac35e6c78f3873f8f0c7d20456876881b99889cebccc3870c4b758d'
REGISTER_SHA = '4db94040aad008c2a6cc1687f8060a3ab3001552b09c5744214bcd6bbe8a4c79'
ARMS_SHA = 'c29c8e6bf2095eff166701a295916979c1261175664d0557c3e87ace01534ea8'
FA_SHA = 'e49b92b3e4f321bf254c042f25b726d9931c4d74c7523e8b6bb530e63b0cfd4b'
FAI_SHA = 'a2c323ea4cff34d7123ace4578f7e122b2d2f5a22f40dc23eb8b97d17723d169'
KEYS = 'id gene chrom start0 end0 unit'.split()
COLUMNS = KEYS + 'status left100 right100 seq_sha256 url'.split()


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _verify(path, expected):
    h = sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(4 * 1024 * 1024), b''):
            h.update(block)
    _require(h.hexdigest() == expected, 'Unexpected SHA-256 for '+Path(path).name)


def _rows(path):
    with Path(path).open(encoding='ascii', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def _catalog():
    _verify(CATALOG, CATALOG_SHA)
    return [{k: r[k] for k in KEYS} for r in _rows(CATALOG)]


def _dna(seq):
    return bool(seq) and not set(seq).difference('ACGT')


def _fragments(refdir):
    register = Path(refdir) / 'reference.tsv'
    _verify(register, REGISTER_SHA)
    for r in _rows(register):
        src = json.loads((register.parent / (r['gene'] + '.json')).read_text())
        lo, hi = int(r['start']), int(r['end'])
        _require((src['genome'], src['chrom'], src['start'], src['end']) ==
                 ('hg38', r['chrom'], lo, hi), 'UCSC fragment identity mismatch')
        dna = src['dna'].upper()
        _require(len(dna) == hi-lo and
                 sha256(dna.encode('ascii')).hexdigest() == r['seq_sha256'],
                 'UCSC sequence mismatch for ' + r['gene'])
        yield r, lo, hi, dna


def regenerate(refdir, output):
    """Emit one coverage record per catalog80 ID in original order."""
    fragments = list(_fragments(refdir))
    writer = csv.DictWriter(output, fieldnames=COLUMNS, delimiter='\t', lineterminator='\n')
    writer.writeheader()
    for t in _catalog():
        a, b = int(t['start0']), int(t['end0'])
        matches = [(r, lo, dna) for r, lo, hi, dna in fragments
                   if r['chrom'] == t['chrom'] and lo <= a-100 and b+100 <= hi]
        _require(len(matches) <= 1, 'Overlapping UCSC fragments')
        row = dict(t, left100='.', right100='.', seq_sha256='.', url='.',
                   status='NO_FRAGMENT' if _dna(t['unit']) else 'DEGENERATE_UNIT')
        if matches:
            meta, lo, dna = matches[0]
            row.update(seq_sha256=meta['seq_sha256'], url=meta['url'])
            if _dna(t['unit']):
                left, right = dna[a-lo-100:a-lo], dna[b-lo:b-lo+100]
                if _dna(left+right):
                    row.update(status='OK', left100=left, right100=right)
                else:
                    row.update(status='AMBIGUOUS_ARMS')
        writer.writerow(row)


def load():
    """Verified bundled UCSC arms, keyed by primary STRchive ID."""
    _verify(ARMS, ARMS_SHA)
    result = {}
    for t, r in zip(_catalog(), _rows(ARMS), strict=True):
        _require(all(t[k] == r[k] for k in KEYS), 'Arm target mismatch')
        x, y = r['left100'], r['right100']
        if r['status'] == 'OK':
            _require(len(x) == len(y) == 100 and _dna(x+y+t['unit']), 'Invalid arm pair')
            result[t['id']] = x, y
        else:
            _require(x == y == '.', 'Unexpected arm pair')
    return result


def _fetch(stream, entry, a, b):
    length, offset, bases, width = entry
    _require(0 <= a < b <= length and 0 < bases <= width, 'Invalid FASTA coordinates')
    def pos(i):
        return offset + (i // bases)*width + i % bases
    start = pos(a)
    stream.seek(start)
    raw = stream.read(pos(b-1)+1-start)
    seq = raw.replace(b'\n', b'').replace(b'\r', b'').decode('ascii').upper()
    _require(len(seq) == b-a and '>' not in seq, 'FASTA index mismatch')
    return seq


def load_fasta(fa, fai):
    """Return all concrete loci with two unambiguous arms in the pinned FASTA."""
    _verify(fai, FAI_SHA)
    _verify(fa, FA_SHA)
    index = {}
    with Path(fai).open(encoding='ascii') as f:
        for line in f:
            chrom, *fields = line.rstrip().split('\t')
            _require(chrom not in index and len(fields) >= 4, 'Invalid FAI record')
            index[chrom] = tuple(map(int, fields[:4]))
    result = {}
    with Path(fa).open('rb') as f:
        for t in _catalog():
            if not _dna(t['unit']):
                continue
            a, b = int(t['start0']), int(t['end0'])
            entry = index[t['chrom']]
            left = _fetch(f, entry, a-100, a)
            right = _fetch(f, entry, b, b+100)
            if _dna(left+right):
                result[t['id']] = left, right
    for key, pair in load().items():
        _require(result.get(key) == pair, 'UCSC/FASTA arm discrepancy for '+key)
    return result


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    regenerate(sys.argv[1], sys.stdout)
