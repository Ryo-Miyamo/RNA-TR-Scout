"""Minimum unit-cost edits to a whole number of copies of a fixed DNA motif."""
from collections import Counter
from itertools import groupby

MAX_PATHS = 32


def align(sequence, motif):
    """Return the distance, up to MAX_PATHS edit paths and a truncation flag."""
    return _align(sequence, motif)[:3]


def align_with_range(sequence, motif):
    """Also return the minimum and maximum whole-copy template sizes at optimum."""
    return align_with_metrics(sequence, motif)[:5]


def align_with_metrics(sequence, motif):
    """Return alignment, copy extrema and deletion-bp extrema at minimum cost.

    All optimal paths contribute, including those beyond MAX_PATHS. Copy
    and deletion extrema are independent and need not occur on the same path.
    """
    distance, paths, truncated, masks = _align(sequence, motif)
    k = len(motif)
    if truncated:
        low, high, del_low, del_high = _optimal_limits(masks, k)
    else:
        sizes = [(len(ops) - ops.count("I")) // k for ops in paths]
        deletions = [ops.count("D") for ops in paths]
        low, high = min(sizes), max(sizes)
        del_low, del_high = min(deletions), max(deletions)
    return distance, paths, truncated, low, high, del_low, del_high


def range_only(sequence, motif):
    """Return the same optimal copy extrema as align_with_range in O(k) space."""
    return metrics_only(sequence, motif)[1:3]


def metrics_only(sequence, motif):
    """Return minimum cost, copy extrema and deletion-bp extrema in O(k) space.

    Keep only one row of predecessor masks for the k phases of the motif.
    No traceback is needed, even when many edit paths are equally optimal.
    """
    n, k = len(sequence), len(motif)
    if not k or any(base not in "ACGT" for text in (motif, sequence) for base in text):
        raise ValueError("Expected an unambiguous motif and DNA sequence")
    if n % k == 0 and all(sequence.startswith(motif, i) for i in range(0, n, k)):
        return 0, n // k, n // k, 0, 0
    masks = bytearray(k)
    previous = low = high = del_low = del_high = list(range(k))
    for base in sequence:
        previous = _alignment_row(previous, base, motif, masks, 0)
        low, high = _limits_row(low, high, masks, 0)
        del_low, del_high = _limits_row(del_low, del_high, masks, 0, diagonal=0)
    return previous[0], low[0] // k, high[0] // k, del_low[0], del_high[0]


def _alignment_row(previous, base, motif, masks, offset):
    """Compute phase costs and write all optimal predecessor bits for one base."""
    k = len(motif)
    diagonal = [previous[j-1] + int(base != motif[j-1]) for j in range(k)]
    costs = [min(diagonal[j], previous[j]+1) for j in range(k)]
    for _ in range(2):
        for j in range(k):
            if costs[j-1]+1 < costs[j]:
                costs[j] = costs[j-1]+1
    for j, value in enumerate(costs):
        masks[offset+j] = ((1 if diagonal[j] == value else 0)
                           | (2 if previous[j]+1 == value else 0)
                           | (4 if costs[j-1]+1 == value else 0))
    return costs


def _limits_row(low, high, masks, offset, diagonal=1):
    """Count template bases (diagonal=1) or only deletions (diagonal=0)."""
    k = len(low)
    start = next(j for j in range(k) if not (masks[offset+j] & 4))
    lo, hi = [0]*k, [0]*k
    for i in range(start, start+k):
        j = i % k
        mask = masks[offset+j]
        if mask & 1:
            lo[j], hi[j] = low[j-1]+diagonal, high[j-1]+diagonal
        elif mask & 2:
            lo[j], hi[j] = low[j], high[j]
        else:  # Deletion is the only predecessor.
            lo[j], hi[j] = lo[j-1]+1, hi[j-1]+1
            continue
        if mask & 1 and mask & 2:
            lo[j], hi[j] = min(lo[j], low[j]), max(hi[j], high[j])
        if mask & 4:
            lo[j], hi[j] = min(lo[j], lo[j-1]+1), max(hi[j], hi[j-1]+1)
    return lo, hi


def _optimal_limits(masks, k):
    """Propagate lengths and deletion counts over all optimal predecessors.

    Each diagonal or deletion consumes a template base. Insertions consume none.
    A deletion costs one, so its optimal edges within a row cannot form a cycle.
    Start at a phase with no such predecessor and sweep once round the ring.
    """
    low = high = del_low = del_high = list(range(k))  # Delete j bases to reach phase j.
    for offset in range(k, len(masks), k):
        low, high = _limits_row(low, high, masks, offset)
        del_low, del_high = _limits_row(del_low, del_high, masks, offset, diagonal=0)
    return low[0] // k, high[0] // k, del_low[0], del_high[0]


def _align(sequence, motif):
    """Global Levenshtein to motif*, fixed phase, all optimal paths up to MAX_PATHS.

    Retain phase rather than total length. Positive cost prevents deletion-only
    cycles. Two sweeps relax every simple deletion chain round the phase ring.
    """
    n, k = len(sequence), len(motif)
    if not k or set(sequence + motif) - set("ACGT"):
        raise ValueError("Expected an unambiguous motif and DNA sequence")
    if n % k == 0 and sequence == motif * (n // k):
        return 0, ["M" * n], False, None
    masks = bytearray((n + 1) * k)
    previous = list(range(k))
    for j in range(1, k):
        masks[j] = 4
    for i, base in enumerate(sequence, 1):
        previous = _alignment_row(previous, base, motif, masks, i*k)
    # Iterative traceback with shared prefixes.
    stack = [(n, 0, 0, "")]
    paths, reverse_ops = [], []
    while stack:
        if len(paths) == MAX_PATHS:
            return previous[0], paths, True, masks
        i, j, depth, op = stack.pop()
        del reverse_ops[depth:]
        if op:
            reverse_ops.append(op)
        while i or j:
            m = masks[i*k+j]
            if not m:
                raise ValueError("Missing alignment predecessor")
            prev_j = (j - 1) % k
            if m & 4 and m & 3:
                stack.append((i, prev_j, len(reverse_ops), "D"))
            if m & 2 and m & 1:
                stack.append((i-1, j, len(reverse_ops), "I"))
            if m & 1:
                reverse_ops.append("M" if sequence[i-1] == motif[prev_j] else "X")
                i, j = i-1, prev_j
            elif m & 2:
                reverse_ops.append("I")
                i -= 1
            else:
                reverse_ops.append("D")
                j = prev_j
        paths.append("".join(reversed(reverse_ops)))
    return previous[0], paths, False, None


def compact(tokens):
    out = []
    for token, group in groupby(tokens):
        size = sum(1 for _ in group)
        out.append(token if size == 1 else f"({token}){size}")
    return "-".join(out) or "."


def explain(seq, unit, ops):
    """One reconstruction, with relative gap and inferred template coordinates."""
    tokens, events, current = [], [], []
    i = j = 0
    k = len(unit)
    for op, group in groupby(ops):
        length = sum(1 for _ in group)
        i1 = i + (0 if op == "D" else length)
        j1 = j + (0 if op == "I" else length)
        if op != "M":
            expect = ("".join(unit[x % k] for x in range(j, j1)) or ".")
            events.append((op, i, i1, j, j1, expect, seq[i:i1] or "."))
        if op == "I":
            target = current if j % k else tokens
            target.append("[+" + seq[i:i1] + "]")
        else:
            for pos in range(length):
                if op == "D":
                    current.append("[-" + unit[(j+pos) % k] + "]")
                else:
                    current.append(seq[i+pos])
                if (j+pos+1) % k == 0:
                    tokens.append("".join(current))
                    current = []
        i, j = i1, j1
    if i != len(seq) or j % k or current:
        raise ValueError("Incomplete alignment")
    blocks = Counter(e[0] for e in events)
    counts = dict(template_copies=j//k, mismatch_bp=ops.count("X"), insertion_bp=ops.count("I"),
                  deletion_bp=ops.count("D"), insertion_events=blocks["I"], deletion_events=blocks["D"])
    return counts, compact(tokens), events
