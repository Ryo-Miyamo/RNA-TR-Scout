"""Diagnostic labels for dev5 flank-placement failures, with a dev4 aggregate reader.

A candidate only enters this tally if neither width arm produced a pair.
We use the recorded short (25/20 bp) branch as the common diagnostic and
retain the standard (100/50 bp) status separately. The labels WIDE
and NARROW refer to the 25 and 20 bp checks within that branch. When both
checks fail, the recorded status describes the 25 bp failure first.
No label proves a biological cause or changes support, coordinates or rank.
"""
from collections import Counter


def cause(row):
    """Return a mutually exclusive label, including NOT_UNRESOLVED for other rows."""
    if row['support'] != 'UNRESOLVED':
        return 'NOT_UNRESOLVED'
    status = row['short_pair_status']
    if row.get('std_pair_status') == 'PAIRED' or status == 'PAIRED':
        raise ValueError('A paired arm contradicts UNRESOLVED')
    if status in ('BLOCK_SHORT', 'AMBIGUOUS_REFERENCE', 'SCALE_DISAGREEMENT',
                  'UNCERTAIN_GAP'):
        return status
    for width in ('WIDE', 'NARROW'):
        prefix = width + '_'
        if not status.startswith(prefix):
            continue
        result = status[len(prefix):]
        if result in ('OFF_PROJECTION', 'NONPOSITIVE'):
            return result
        if result in ('WEAK_OK', 'OK_WEAK'):
            return prefix + 'ONE_WEAK'
        if result == 'WEAK_WEAK':
            return prefix + 'BOTH_WEAK'
        if result in ('AMBIGUOUS_WEAK', 'WEAK_AMBIGUOUS'):
            return prefix + 'WEAK_AMBIGUOUS'
        if result in ('OK_AMBIGUOUS', 'AMBIGUOUS_OK', 'AMBIGUOUS_AMBIGUOUS'):
            return prefix + 'AMBIGUOUS'
    raise ValueError('Unrecognized short_pair_status: ' + str(status))


def review_seed(row):
    """Nonterminal, 25 bp WEAK/OK with a placed 20 bp pair. Triage only."""
    return (cause(row) == 'WIDE_ONE_WEAK' and row['terminal_side'] == 'NONE'
            and row['short_narrow_status'] == 'PLACED')


def from_summary(summary):
    """Recover a cross-tab from dev4/5 aggregate groups, with arithmetic checks.

    Only applicable when every terminal recheck uses the short arm alone.
    Upstream and downstream are defined on the reference, regardless of strand.
    """
    groups = summary['groups']

    def extract(group, terminal):
        counts = Counter()
        if terminal and group['rows'] != (group.get('support/SHORT_ONLY', 0)
                                          + group.get('support/UNRESOLVED', 0)):
            raise ValueError('Unexpected terminal branch')
        if not terminal and group.get('support/UNRESOLVED', 0) != group['rows']:
            raise ValueError('Expected only unresolved rows')
        for key, n in group.items():
            if not key.startswith('short_pair_status/'):
                continue
            status = key.split('/', 1)[1]
            if terminal and status == 'PAIRED':
                continue
            counts[cause(dict(support='UNRESOLVED', short_pair_status=status))] += n
        if sum(counts.values()) != group.get('support/UNRESOLVED', 0):
            raise ValueError('Incomplete short-branch totals')
        return counts

    all_pending = groups.get('TIER_UNRESOLVED', {'rows': 0})
    total = extract(all_pending, False)
    if sum(total.values()) != groups['ALL'].get('decision/UNRESOLVED', 0):
        raise ValueError('Decision count disagrees with unpaired count')
    up, down = (extract(groups.get('TERMINAL_' + side, {'rows': 0}), True)
                for side in ('UPSTREAM', 'DOWNSTREAM'))
    for side, data in (('UPSTREAM', up), ('DOWNSTREAM', down)):
        if sum(data.values()) != all_pending.get('terminal/' + side, 0):
            raise ValueError('Terminal count disagrees with unresolved count')
    rows = []
    for label in sorted(total.keys() | up.keys() | down.keys(), key=lambda k: (-total[k], k)):
        neither = total[label] - up[label] - down[label]
        if min(neither, up[label], down[label]) < 0:
            raise ValueError('Negative stratum count')
        rows.append((label, total[label], neither, up[label], down[label]))
    return rows


if __name__ == '__main__':
    import json
    import sys
    from zipfile import ZipFile
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python3 -I -B causes.py <dev4_or_dev5_upload.zip>')
    with ZipFile(sys.argv[1]) as archive:
        rows = from_summary(json.loads(archive.read('summary.json')))
    print('cause', 'unresolved', 'no_terminal_recheck', 'recheck_upstream',
          'recheck_downstream', sep='\t')
    for row in rows:
        print(*row, sep='\t')
