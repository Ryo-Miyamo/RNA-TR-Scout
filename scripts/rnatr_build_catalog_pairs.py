"""Compile the frozen dual-catalog panel once per release, without read data."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAT = ROOT / 'src/rnatr_scout/_measure/catalog'
PAIRS = 'assembly gene motif chrom primary_source primary_id start end alternate_source alternate_id alt_start alt_end relation'
COVERAGE = 'primary_id gene chrom start end motif manual overlap_rows identical_rows partial_rows best_rows best_intervals best_iou status active_rows rc5_status matched_locus_id linked_identical'
OVERLAP = 'primary_id alternate_id chrom alt_start alt_end alternate_motifs relation iou best active rc5_active representative_locus_id matched_id motif_family'


def checked_files(folder):
    catalogs = json.loads((ROOT/'config/core_runtime/v0.1.0/resource_manifest.json').read_bytes())['catalogs']
    for name in ('disease_regions', 'analysis_regions'):
        spec = catalogs[name]
        path = Path(spec['relative_path'])
        path = folder / path.name if folder else ROOT / path
        digest = hashlib.sha256()
        with path.open('rb') as f:
            for block in iter(lambda: f.read(1024*1024), b''):
                digest.update(block)
        if digest.hexdigest() != spec['sha256']:
            raise ValueError('Catalog hash mismatch for ' + name)
        yield path


def rows(path):
    with (gzip.open if path.suffix == '.gz' else open)(path, 'rt', encoding='utf-8', newline='') as f:
        yield from csv.DictReader(f, delimiter='\t')


def targets(source):
    data = list(rows(source))
    index = {d['disease_region_id']: d for d in data}
    panel = list(rows(CAT/'catalog80.tsv'))
    if len(index) != len(data) or len(data) != len(panel) or {p['id'] for p in panel} != set(index):
        raise ValueError('Inconsistent disease targets')
    for p in panel:
        d = index[p['id']]
        if ((p['chrom'],p['start0'],p['end0'],p['unit'],p['gene']) !=
                (d['chrom'],d['start'],d['end'],d['reference_motif'],d['gene'])
                or d['manual_review_required'] not in ('true','false')):
            raise ValueError('Inconsistent target definition ' + p['id'])
        yield (p['id'], p['gene'], p['chrom'], int(p['start0']), int(p['end0']),
               p['unit'], d['manual_review_required'] == 'true', d['matched_trexplorer_locus_id'])


def encode(header, body):
    text = io.StringIO()
    w = csv.writer(text, delimiter='\t', lineterminator='\n')
    w.writerow(header.split())
    w.writerows(body)
    return text.getvalue().encode()


def motif_family(unit, other):
    """Do not infer discordance from ambiguous, compound or nonprimitive motifs."""
    for m in (unit, other):
        if not m or set(m)-set('ACGT') or m in (m+m)[1:-1]:
            return 'UNKNOWN'
    rev = unit.translate(str.maketrans('ACGT','TGCA'))[::-1]
    if len(other) == len(unit) and (other in unit+unit or other in rev+rev):
        return 'SAME'
    return 'DIFFERENT'


def compile_panel(panel, regions):
    by_chrom, hits = defaultdict(list), defaultdict(list)
    for key, gene, chrom, a, b, unit, manual, linked_id in panel:
        by_chrom[chrom].append((key, a, b))
    for d in regions:
        if d['region_type'] != 'TR':
            continue
        c, e = int(d['region_start']), int(d['region_end'])
        for key, a, b in by_chrom[d['chrom']]:
            intersection = min(b, e) - max(a, c)
            if intersection <= 0:
                continue
            relation = ('IDENTICAL' if (a,b) == (c,e) else 'INSIDE' if a <= c and e <= b
                        else 'COVERS' if c <= a and b <= e else 'PARTIAL')
            hits[key].append((d['analysis_region_id'], c, e, d['motifs'], relation,
                              Fraction(intersection, max(b, e)-min(a,c)), d['representative_locus_id']))
    picks, owners = {}, defaultdict(set)
    for key, group in hits.items():
        choices = [h for h in group if h[4] in ('INSIDE','COVERS')]
        score = max((h[5] for h in choices), default=None)
        picks[key] = [h for h in choices if h[5] == score]
        for h in picks[key]:
            owners[h[0]].add(key)
    pairs, coverage, overlap = [], [], []
    for key, gene, chrom, a, b, unit, manual, linked_id in panel:
        selected = picks.get(key, [])
        distinct = len({h[1:3] for h in selected})
        status = 'RECOUNT'
        if not selected:
            status = 'NO_DISTINCT_CONTAINMENT'
        elif manual:
            status = 'MANUAL'
        elif distinct > 1:
            status = 'TIED_INTERVALS'
        elif any(len(owners[h[0]]) > 1 for h in selected):
            status = 'AMBIGUOUS_OWNER'
        elif not unit or set(unit)-set('ACGT') or unit in (unit+unit)[1:-1]:
            status = 'UNSUPPORTED_UNIT'
        # A native competitor remains visible to the third-target screen. Only
        # drop the obligation to treat it as another measure of the same unit.
        rc5_status = status
        linked = linked_id not in ('', '.', 'NA', 'None')
        exact = any(h[4] == 'IDENTICAL' and h[6] == linked_id and
                    motif_family(unit, h[3]) == 'SAME' for h in hits[key]) if linked else False
        if (status == 'RECOUNT' and exact and
                all(h[6] != linked_id and motif_family(unit, h[3]) == 'DIFFERENT'
                    for h in selected)):
            status = 'COMPETITOR_ONLY'
        active = status == 'RECOUNT'
        cnt = Counter(h[4] for h in hits[key])
        coverage.append((key,gene,chrom,a,b,unit,int(manual),len(hits[key]),cnt['IDENTICAL'],
                         cnt['PARTIAL'],len(selected),distinct,selected[0][5] if selected else '.',
                         status,len(selected) if active else 0,rc5_status,linked_id,int(exact)))
        for h in sorted(hits[key]):
            alt,c,e,motif,relation,iou,representative = h
            best = h in selected
            overlap.append((key,alt,chrom,c,e,motif,relation,iou,int(best),int(best and active),
                            int(best and rc5_status == 'RECOUNT'),representative,
                            int(linked and representative == linked_id),motif_family(unit, motif)))
            if best and active:
                pairs.append(('GRCh38',gene,unit,chrom,'STRchive',key,a,b,'TRExplorer',alt,c,e,relation))
    if len({p[9] for p in pairs}) != len(pairs):
        raise ValueError('Repeated alternate ID')
    return {'catalog_pairs.tsv':encode(PAIRS, pairs), 'catalog_coverage.tsv':encode(COVERAGE,coverage),
            'catalog_overlap.tsv':encode(OVERLAP, overlap)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--catalog-dir', type=Path, help='Directory containing both pinned .tsv.gz files')
    ap.add_argument('--out', type=Path, help='New output folder. Default verifies all three files.')
    args = ap.parse_args()
    disease, analysis = checked_files(args.catalog_dir)
    tables = compile_panel(list(targets(disease)), rows(analysis))
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
    for filename, data in tables.items():
        if args.out:
            (args.out / filename).write_bytes(data)
        elif data != ((CAT if filename == 'catalog_pairs.tsv' else ROOT/'docs')/filename).read_bytes():
            raise ValueError('Regenerated table differs from ' + filename)
        print(filename, len(data.splitlines())-1, hashlib.sha256(data).hexdigest())


if __name__ == '__main__':
    main()
