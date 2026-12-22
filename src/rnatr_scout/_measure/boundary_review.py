"""One-base boundary alternatives for display only. Keep primary measurements."""
if __package__:
    from .core7.flank_core import distances
else:
    from core7.flank_core import distances

FIELDS = ("structure_review", "boundary_shift", "flank_edits_before",
          "flank_edits_after", "total_edits_before", "total_edits_after")
WIDTH = 20
LIMIT = 2
_COMP = str.maketrans("ACGT", "TGCA")


def _cost(arm, prefix):
    """Best suffix ending at this boundary. Deleting the entire arm costs WIDTH,
    so a suffix longer than 2*WIDTH cannot attain the minimum.
    """
    if prefix.endswith(arm):
        return 0
    return list(distances(arm, prefix[-2*WIDTH:]))[-1] if prefix else len(arm)


def _one_less(gap, motif, cost):
    """An ungapped template one edit cheaper certifies an optimal alternative.

    Moving one boundary changes the sequence by one base. Its minimum edit
    distance to the set of templates cannot drop by more than one.
    """
    k = len(motif)
    if not gap or len(gap) % k:
        return False
    errors = 0
    for i, base in enumerate(gap):
        errors += base != motif[i % k]
        if errors >= cost:
            return False
    return errors == cost-1


def assess(seq, row, fields, arms):
    """Score the same two 20 bp flanks and the period model at each placement.

    Display directions relative to the forward reference. Never select a
    new pair of flanks, position, repeat count or QC class.
    """
    out = dict.fromkeys(FIELDS, ".")
    if fields["interval_status"] != "MEASURED":
        return out
    out["structure_review"] = "NOT_ASSESSED"
    motif = fields.get("motif_ref_forward", fields.get("specified_motif"))
    if fields.get("edit_distance", ".") in (None, ".") or not motif or motif == ".":
        return out
    d = int(fields["edit_distance"])
    a, b = int(fields["gap_start"]), int(fields["gap_end"])
    if not d or len(motif) == 1 or (b-a) % len(motif) not in (1, len(motif)-1):
        out["structure_review"] = "NO_FLAG"
        return out
    if seq is None or row["strand"] not in ("+", "-") or not 0 < a < b < len(seq):
        return out
    lo, hi = max(0, a-2*WIDTH-1), min(len(seq), b+2*WIDTH+1)
    region = seq[lo:hi].upper()
    if row["strand"] == "-":
        region = region.translate(_COMP)[::-1]
        a, b = hi-b, hi-a
    else:
        a, b = a-lo, b-lo
    if region[a-1] not in "ACGT" or region[b] not in "ACGT":
        return out
    shifts = [("LEFT_IN", a+1, b), ("RIGHT_IN", a, b-1),
              ("LEFT_OUT", a-1, b), ("RIGHT_OUT", a, b+1)]
    candidates = [(name, x, y) for name, x, y in shifts
                  if _one_less(region[x:y], motif, d)]
    if not candidates:
        out["structure_review"] = "NO_FLAG"
        return out
    if callable(arms):
        arms = arms()
    if not arms:
        return out
    left, right = arms[0][-WIDTH:], arms[1][:WIDTH][::-1]
    if len(left) != WIDTH or len(right) != WIDTH or set(left+right)-set("ACGT"):
        return out
    l0, r0 = _cost(left, region[:a]), _cost(right, region[b:][::-1])
    total = l0+r0+d
    hits = []
    for name, x, y in candidates:
        l1 = _cost(left, region[:x]) if x != a else l0
        r1 = _cost(right, region[y:][::-1]) if y != b else r0
        score = l1+r1+d-1
        if score <= total:
            within = max(l0, r0, l1, r1) <= LIMIT
            before, after = (l0, l1) if x != a else (r0, r1)
            hits.append((within, name, before, after, score))
    if not hits:
        out["structure_review"] = "NO_FLAG"
        return out
    # Prefer comparisons passing both arm limits. Keep all such alternatives.
    inside = any(h[0] for h in hits)
    hits = [h for h in hits if h[0] == inside]
    out["structure_review"] = "BOUNDARY_1BP" if inside else "SCORE_ONLY_1BP"
    out["total_edits_before"] = total
    for key, col in (("boundary_shift", 1), ("flank_edits_before", 2),
                     ("flank_edits_after", 3), ("total_edits_after", 4)):
        out[key] = ",".join(str(h[col]) for h in hits)
    return out
