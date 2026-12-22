"""One row per catalog target per read. No recall or update of core decisions."""
from collections import Counter, defaultdict
import re

from .cigar import parse_segment
from .inputs import BASE, MEAS, COUNT_FIELDS, require

LINKS = 'projection_id alignment_id chrom mapq transcript tx_strand'.split()
READ = BASE + MEAS + ['specified_class', 'specified_basis', 'sizing_status'] + COUNT_FIELDS + LINKS + (
                              'analysis_n pair_flags n_junctions n_pass n_skip n_unregistered '
                              'junction_path strict_skip strict_unregistered junction_sides pass_side').split()
SITE = ('left0 right0 donor0 acceptor0 donor_label acceptor_label reference_event '
        'skipped_exons annotation').split()
EVENT = (BASE + 'primary_id gene specified_motif_tx specified_repeat_count analysis_n specified_decision attribution count_status '
         .split() + LINKS + ['order'] + SITE +
         'left_anchor right_anchor pair_flags junction_flags pass_joint repeat_side'.split())
COUNTS = ('read_target_pairs numeric_qc_pass observed_point aligned_point observed_count_only aligned_count_only with_N '
          'with_pass_link with_pass_skip with_pass_skip_known with_pass_skip_unregistered '
          'with_pass_unregistered with_pass_new_site no_N repeat_intersects_N '
          'with_pass_upstream_only with_pass_downstream_only with_pass_both').split()
PANEL = 'primary_id gene transcript motif_tx has_reference'.split() + COUNTS
SITE_COUNTS = ('primary_id gene transcript motif_tx chrom tx_strand'.split() + SITE +
               'all_pairs pass_pairs pass_n_counts'.split())
COMPARISON = ('primary_id gene transcript motif_tx donor_exon acceptor_exon skipped_exons '
              'annotation analysis_n skipped reference_path two_path_total other_or_incomplete').split()


def packed(flags):
    return '|'.join(flags) or '.'


def repeat_side(cat, left0, right0):
    """Position of the half-open N interval along transcription, independent of SAM orientation."""
    strand = cat['strand']
    if right0 <= int(cat['start0']):
        return {'+':'UPSTREAM', '-':'DOWNSTREAM'}.get(strand, 'UNKNOWN')
    if left0 >= int(cat['end0']):
        return {'+':'DOWNSTREAM', '-':'UPSTREAM'}.get(strand, 'UNKNOWN')
    return 'OVERLAP'


def _same_block(ops, a, p, run):
    """Check the accepted run in the genomic alignment block containing the target."""
    x, y = run
    if a['strand'] == '-':
        length = int(p['read_length_bp'])
        x, y = length - y, length - x
    lo, hi = int(p['target_start']), int(p['target_end'])
    ref_start = ref = int(a['ref_start'])
    query_start = query = 0
    for n, op in ops:
        if op == 'N':
            if ref_start <= lo < hi <= ref:
                return query_start <= x < y <= query
            ref += n
            ref_start, query_start = ref, query
        else:
            if op in 'MD=X':
                ref += n
            if op in 'MIS=X':
                query += n
    return ref_start <= lo < hi <= ref and query_start <= x < y <= query


def _geometry(a, p, spans, junctions, count_only=False, verified_tie=False):
    length = int(p['read_length_bp'])
    ops = [(int(n), op) for n, op in re.findall(r'([0-9]+)([A-Z=])', a['cigar'])]
    require(sum(n for n, op in ops if op in 'MISH=X') == length, 'CIGAR and read length disagree')
    flags = []
    if count_only:
        if len(spans) != 1 and not verified_tie:
            flags.append('TIED_CONSENSUS_RUNS')
        elif 'H' in a['cigar'] or not spans or any(not _same_block(ops, a, p, pos) for pos in spans):
            flags.append('CONSENSUS_OUTSIDE_BLOCK')
    if a['strand'] == '-':
        ops.reverse()
    def clip(items):
        k = 0
        for n, op in items:
            if op not in 'SH':
                break
            k += n
        return k
    x, y = clip(ops), length - clip(reversed(ops))
    lo, hi = int(p['target_start']), int(p['target_end'])
    if any(u < x or v > y for u, v in spans):
        flags.append('REPEAT_CLIPPED')
    if not (int(a['ref_start']) <= lo < hi <= int(a['ref_end'])):
        flags.append('TARGET_NOT_SPANNED')
    if any(j['left0'] < hi and lo < j['right0'] for j in junctions):
        flags.append('TARGET_INTERSECTS_N')
    return flags


def record(m, p, a, model, anchor, mapq):
    target = m['primary_id']
    cat = model.catalog[target]
    count_only = m.get('count_status') == 'COUNT_ONLY'
    js, flags = parse_segment(a, anchor, max(20, mapq) if count_only else mapq)
    flags += _geometry(a, p, m['_spans'], js, count_only, m.get('consensus_status') == 'TIED_MAXIMA')
    if not model.exons(target):
        flags.append('NO_REFERENCE')
    effective = m.get('specified_class', m['measurement_class'])
    if not count_only:
        if m['specified_count_once'] != '1':
            flags.append('REPEAT_' + m['specified_decision'])
        elif m['attribution'] != 'SUPPORTED_OBSERVED':
            flags.append('ATTRIBUTION_HELD')
        if effective != 'POINT':
            flags.append('NOT_POINT')
    result = {k:m[k] for k in BASE+MEAS}
    result.update({k:m.get(k, '.') for k in COUNT_FIELDS})
    result.update(specified_class=effective, specified_basis=m.get('specified_basis', 'LEGACY_MEASUREMENT_CLASS'),
                  sizing_status=m.get('sizing_status', '.'))
    result.update(projection_id=p['projection_id'], alignment_id=a['alignment_id'],
                  chrom=a['chrom'], mapq=a['mapq'], transcript=cat['transcript'], tx_strand=cat['strand'],
                  analysis_n=m.get('accepted_count', m['specified_repeat_count']) if not flags else '.',
                  pair_flags=packed(flags))
    if cat['strand'] == '-':
        js.reverse()
    links, path, skips, novel = [], [], [], []
    for order, j in enumerate(js, 1):
        loc = model.annotate(target, a['chrom'], j['left0'], j['right0'])
        local = list(j['flags'])
        if loc['annotation'] in ('OUTSIDE','UNKNOWN'):
            local.append('NOT_IN_GENE_MODEL')
        entry = dict(result, **{k:v for k,v in j.items() if k != 'flags'})
        entry.update(loc)
        ok = not flags and not local
        entry.update(order=order, junction_flags=packed(local), pass_joint=int(ok),
                     repeat_side=repeat_side(cat, j['left0'], j['right0']))
        links.append(entry)
        label = loc['donor_label'] + '>' + loc['acceptor_label']
        path.append(label)
        if ok and loc['reference_event'] == 'SKIP':
            skips.append(label)
        if ok and loc['annotation'].startswith('NEW_'):
            novel.append(label + '@' + loc['donor0'] + '>' + loc['acceptor0'])
    sides = {j['repeat_side'] for j in links if j['pass_joint']}
    require(sides <= {'UPSTREAM', 'DOWNSTREAM'}, 'Cannot orient a passing junction')
    pass_side = 'BOTH' if len(sides) == 2 else next(iter(sides)) + '_ONLY' if sides else '.'
    result.update(n_junctions=len(links), n_pass=sum(j['pass_joint'] for j in links),
                  n_skip=sum(j['reference_event']=='SKIP' for j in links),
                  n_unregistered=sum(j['annotation'].startswith('NEW_') for j in links),
                  junction_path=';'.join(path) or '.', strict_skip=';'.join(skips) or '.',
                  strict_unregistered=';'.join(novel) or '.',
                  junction_sides=';'.join(j['repeat_side'] for j in links) or '.', pass_side=pass_side)
    return result, links


class Summary:
    def __init__(self, model):
        self.model = model
        self.totals = defaultdict(Counter)
        self.sites = defaultdict(Counter)
        self.paths = defaultdict(Counter)
        self.tests = defaultdict(set)

    def add(self, r, links):
        t = r['primary_id']
        c = self.totals[t]
        c['read_target_pairs'] += 1
        c['numeric_qc_pass'] += int(r['specified_count_once'])
        c['observed_point'] += int(r['attribution']=='SUPPORTED_OBSERVED' and r['specified_class']=='POINT')
        count_only = r['count_status'] == 'COUNT_ONLY'
        c['observed_count_only'] += int(count_only)
        c['aligned_count_only'] += int(count_only and r['analysis_n'] != '.')
        c['aligned_point'] += int(not count_only and r['analysis_n'] != '.')
        c['with_N' if links else 'no_N'] += 1
        c['repeat_intersects_N'] += int('TARGET_INTERSECTS_N' in r['pair_flags'])
        usable = [v for v in links if v['pass_joint']]
        skips = [v for v in usable if v['reference_event']=='SKIP']
        c['with_pass_link'] += int(bool(usable))
        if usable:
            c['with_pass_' + r['pass_side'].lower()] += 1
        c['with_pass_skip'] += int(bool(skips))
        c['with_pass_skip_known'] += int(any(v['annotation']=='KNOWN' for v in skips))
        c['with_pass_skip_unregistered'] += int(any(v['annotation'].startswith('NEW_') for v in skips))
        c['with_pass_unregistered'] += int(any(v['annotation'].startswith('NEW_') for v in usable))
        c['with_pass_new_site'] += int(any(v['annotation'] in ('NEW_BOTH','NEW_DONOR','NEW_ACCEPTOR') for v in usable))
        for v in links:
            s = self.sites[(t, *(v[k] for k in SITE))]
            s['all'] += 1
            if v['pass_joint']:
                s[int(v['analysis_n'])] += 1
        # Only complete, high-quality edges can support either tested path.
        # Any intervening unassessed edge breaks a possible run of reference edges.
        if r['analysis_n'] != '.':
            path = []
            for v in links:
                if v['pass_joint'] and v['reference_event'] in ('SKIP','ADJACENT'):
                    i,j = int(v['donor_label'][1:]), int(v['acceptor_label'][1:])
                    path.append((i,j))
                    if j > i+1:
                        self.tests[t].add((i,j,v['annotation']))
                else:
                    path.append(None)
            self.paths[t][(int(r['analysis_n']), tuple(path))] += 1

    def panel(self):
        for t, c in self.model.catalog.items():
            yield [t,c['gene'],c['transcript'],c['motif_tx'],int(bool(self.model.exons(t))),
                   *(self.totals[t][key] for key in COUNTS)]

    def junctions(self):
        for (t,*site), counts in sorted(self.sites.items()):
            cat = self.model.catalog[t]
            ns = sorted(k for k in counts if k != 'all')
            yield [t,cat['gene'],cat['transcript'],cat['motif_tx'],cat['chrom'],cat['strand'],
                   *site,counts['all'],sum(counts[k] for k in ns),
                   ';'.join(f"{k}={counts[k]}" for k in ns) or '.']

    def contrasts(self):
        for t in sorted(self.tests):
            cat = self.model.catalog[t]
            for i,j,known in sorted(self.tests[t]):
                by_n = defaultdict(Counter)
                full = tuple((h,h+1) for h in range(i,j))
                for (n,path), count in self.paths[t].items():
                    direct = (i,j) in path
                    ref = full[0] in path and path[path.index(full[0]):][:len(full)] == full
                    require(not (direct and ref), 'Incompatible splice paths')
                    by_n[n]['skip' if direct else 'ref' if ref else 'other'] += count
                for n,c in sorted(by_n.items()):
                    yield [t,cat['gene'],cat['transcript'],cat['motif_tx'],i,j,
                           ','.join(map(str,range(i+1,j))),known,n,c['skip'],c['ref'],
                           c['skip']+c['ref'],c['other']]


CHOICES = ('primary_id gene transcript motif_tx chrom tx_strand donor0 acceptor0 donor_label '
           'acceptor_label annotation shared_end analysis_n unregistered_site '
           'reference_junction other_pass_junctions same_end_total').split()


def choices(sites):
    """Compare different partners of the *same* splice site, stratified by count.

    A monotone alignment cannot contain the same donor or acceptor twice. Thus
    these counts each represent separate rows of the source measurements table.
    Only single-end changes permit a straightforward anchored comparison.
    """
    buckets = defaultdict(Counter)
    changes = {}
    for (t,*vals), counts in sites.items():
        s = dict(zip(SITE,vals))
        ann = s['annotation']
        if ann in ('NEW_ACCEPTOR','NEW_DONOR') and any(k!='all' for k in counts):
            shared = 'donor0' if ann == 'NEW_ACCEPTOR' else 'acceptor0'
            changes[t,s['donor0'],s['acceptor0']] = (s,shared,counts)
        for end in ('donor0','acceptor0'):
            for n, k in counts.items():
                if n != 'all':
                    totals = buckets[t,end,s[end]]
                    totals[n,'any'] += k
                    if s['reference_event']=='ADJACENT':
                        totals[n,'ref'] += k
    for (t,d,a), (s,shared,counts) in sorted(changes.items()):
        totals = buckets[t,shared,s[shared]]
        for n in sorted(x for x,y in totals if y=='any'):
            new, ref, all_n = counts[n], totals[n,'ref'], totals[n,'any']
            require(new+ref<=all_n,'Shared endpoint count mismatch')
            yield t,d,a,s,shared,n,new,ref,all_n-new-ref,all_n
