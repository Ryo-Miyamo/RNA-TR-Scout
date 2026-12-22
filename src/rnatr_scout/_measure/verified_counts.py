"""Two restricted count-only proposals. Never replace a primary gap or a legacy call."""
if __package__:
    from . import boundaries, review20
else:
    import boundaries, review20

cr = review20.catalog
LEFT = "LEFT_EDGE_1BP"
TIED = "TIED_MAXIMA"
TIE_FLAGS = {"TIED", "POSITION", "TIED_LONGEST_RUNS", "PHASE_REVIEW_CHANGED",
             "SPECIFIED_PHASE_REVIEW_CHANGED"}


def left_edge(seq, strand, motif, trial):
    """Resolve a one-base loss at the reference-left edge, in either read orientation.

    The witness must be an existing endpoint. Across the endpoint envelope only
    one uninterrupted tract may explain the difference. No base outside the
    envelope, interrupted tract or other end is used to lengthen the run.
    """
    if trial["result"] != "DIFFERENT_RUNS" or len(motif) < 2:
        return None
    xs, ys = [tuple(map(int, trial[key].split(","))) for key in ("possible_starts", "possible_ends")]
    n = len(seq)
    if strand == "-":
        xs, ys = tuple(n-y for y in reversed(ys)), tuple(n-x for x in reversed(xs))
        seq = cr.rc(seq)
    if len(ys) != 1 or len(xs) < 2 or xs[-1]-xs[0] > 2:
        return None
    a, b = xs[-1]-1, ys[0]
    k = len(motif)
    if a not in xs or a < 20 or b+20 > n or b-a < 3*k or (b-a) % k:
        return None
    if not review20.DNA.fullmatch(seq, a-20, b+20) or seq[a:b] != motif*((b-a)//k):
        return None
    count = (b-a)//k
    # The clipped interval must retain at least two complete copies of this
    # very same tract. Only its first complete unit can be recovered.
    for x in xs:
        fixed, extended = cr.measure(seq, motif, x, b)
        expected = (count-1, ((a+k, b),)) if x > a else (count, ((a, b),))
        if fixed != expected or extended != (count, ((a, b),)):
            return None
    i, j = (a, b) if strand == "+" else (n-b, n-a)
    return dict(trial, result=LEFT, units=count, runs=f"{i}-{j}")


def tied(seq, r, record, entry, duplicate):
    """A declared phase, all co-maxima closed and every position reproducible."""
    if (duplicate or record["result"] != "HELD" or record["position_status"] != "MULTIPLE"
            or record["interval_status"] != "MEASURED" or r["decision"] != "REVIEW"
            or r["position_flag"] != "MULTIPLE_BEST" or r["support"] not in
            {"BOTH", "STANDARD_ONLY", "SHORT_ONLY"} or not boundaries._scales(r)):
        return None
    reasons = set(record["reason"].split("|"))
    flags = cr.flags(r)
    if ("TIED" not in flags or not flags <= {"TIED", "PHASE_REVIEW_CHANGED"}
            or not reasons <= TIE_FLAGS or "TIED_LONGEST_RUNS" not in reasons):
        return None
    if entry and (entry["disease_decision"] != "REVIEW" or entry["rival_recheck"] != "CLEAR"
                  or entry["resolution"] != "SINGLE"):
        return None
    motif = record["motif_ref_forward"]
    unit = motif if r["strand"] == "+" else cr.rc(motif)
    runs = record["runs"]
    if unit != r["raw_unit"] or runs != r["run_positions"] or not review20.DNA.fullmatch(unit):
        return None
    count = int(record["longest_exact"])
    spans = cr.decode(runs)
    if count < 2 or len(spans) < 2 or cr.encode(spans) != runs:
        return None
    a, b = int(r["gap_start"]), int(r["gap_end"])
    p, q = int(r["projected_target_read_start"]), int(r["projected_target_read_end"])
    if min(a, len(seq)-b) < 20 or not review20.DNA.fullmatch(seq, a-20, b+20):
        return None
    if any(x >= q or y <= p for x,y in spans) or any(v >= x for (_,v),(x,_) in zip(spans,spans[1:])):
        return None
    fixed, extended = cr.measure(seq, unit, a, b)
    if fixed != (count, spans) or fixed != extended:
        return None
    # This is one accepted count with all tied positions, not a new primary
    # interval. The old interval and its warnings remain in the diagnostic table.
    return dict(result=TIED, units=count, runs=runs, possible_starts=str(a), possible_ends=str(b),
                candidate_pairs=1)
