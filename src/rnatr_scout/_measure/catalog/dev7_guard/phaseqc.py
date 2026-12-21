"""Additive QC for cyclic rotations of the dev2 *screen* measurement.

Coordinates use the original read. No reverse complement is needed here:
raw_unit already has the correct orientation. No phase replaces the caller's
unit, its count, the projected count or the flank-restricted measurement.

phase_disjoint compares a UNIQUE baseline maximum to every UNIQUE alternative
maximum. Abutting intervals count as disjoint. Ties and absent runs cannot
establish a move. As in dev2, a tie or a sole best run missing the projection
requires position review, whereas an empty result does not.

weak_seed examines all tied global maxima across all rotations. It flags any
winner extending outside the original candidate window with fewer than two
complete in-phase copies inside the seed search interval. That interval is the
raw tract for single motifs and the entire window for interrupted motifs.
This conservative warning need not imply a change in count. It differs from
the diagnostic short_seed_all statistic which uses <2*k-1 bp for ALL winners.
"""
if __package__:
    from . import rnatr_units as units
else:
    import rnatr_units as units


def _weak(a, b, k, start, stop, left, right):
    if left <= a and b <= right:
        return False
    # Count copies bounded on both sides, not partial bases at the two edges.
    first = max(0, (start - a + k - 1) // k)
    last = (min(stop, b) - a) // k
    return last - first < 2


def flags(seq, r):
    """Return five integer QC fields for a complete_units row and raw DNA."""
    p, q, left, right, x, y = (int(r[c]) for c in units.BOUNDS)
    u = r['raw_unit']
    k = len(u)
    units.canon(u)
    if not (0 <= left <= p < q <= right <= len(seq) and left <= x < y <= right):
        raise ValueError('Inconsistent dev2 coordinates')
    kind = r['compound_status']
    if kind not in (units.SINGLE, units.SPLIT):
        raise ValueError('Unsupported compound status')
    start, stop = (left, right) if kind == units.SPLIT else (x, y)
    changed = disjoint = weak = False
    hi = -1
    for i in range(k):
        rotated = u[i:] + u[:i]
        best = units._best(units._tracts(seq, rotated, start, stop, left, right))
        n = (best[0][1] - best[0][0]) // k if best else 0
        single = best[0] if len(best) == 1 else None
        review = bool(best) and (single is None or single[1] <= p or single[0] >= q)
        if i == 0:
            base, initial, lo = single, review, n
            if 'screen_runs' in r and (units._pack(best) != r['screen_runs']
                                       or int(r['screen_units']) != n):
                raise ValueError('Cannot reproduce dev2 screen measurement')
        else:
            changed |= review != initial
            if base and single:
                disjoint |= base[1] <= single[0] or single[1] <= base[0]
            lo = min(lo, n)
        if n > hi:
            hi, weak = n, False
        if n == hi and not weak:
            weak = any(_weak(a, b, k, start, stop, left, right) for a, b in best)
    return dict(weak_seed=int(weak), phase_disjoint=int(disjoint),
                phase_review_changed=int(changed), phase_range_ge2=int(hi-lo >= 2),
                phase_max_units=hi)
