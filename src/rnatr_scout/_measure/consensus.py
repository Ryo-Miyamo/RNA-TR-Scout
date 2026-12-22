"""Default count-only rescue. Do not choose an arbitrary interval."""
if __package__:
    from . import boundaries, review20, verified_counts
else:
    import boundaries, review20, verified_counts

FIELDS = ["count_status", "accepted_count", "accepted_runs", "accepted_count_once",
          "consensus_status", "consensus_check"]
DETAIL = ["candidate_pairs", "possible_starts", "possible_ends"]
# Preserve the entire pre-dev7 public prefix, including the consensus columns.
TABLE_FIELDS = boundaries.BASE_FIELDS + FIELDS + DETAIL + boundaries.ANNOTATIONS
cr = review20.catalog


def _proof(seq, r, unit, trial, arms, geo, engine, entry):
    """Use the union to check alignment coverage and the intersection to veto rivals."""
    if r["terminal_side"] != "NONE" or r["block_geometry"] != "SUFFICIENT":
        return "INSUFFICIENT_BLOCK"
    if r["catalog_role"] in boundaries.COMPARATOR | {"COORDINATE_MISMATCH"}:
        return "COMPARATOR_OR_MISMATCH"
    if r["catalog_motif_used"] != "true" or len(unit) != len(r["raw_unit"]) or r["raw_unit"] not in unit+unit[:-1]:
        return "MOTIF_FAMILY"
    tied = trial["result"] == verified_counts.TIED
    # The tie validator already permits only MULTIPLE_BEST and its phase-review warning.
    if (not tied and r["review_reasons"] != ".") or r["opposite_pair"] != "0":
        return "PRIOR_WARNING"
    if r["std_pair_status"] in {"SCALE_DISAGREEMENT", "WIDE_OFF_PROJECTION", "NARROW_OFF_PROJECTION",
                                "WIDE_NONPOSITIVE", "NARROW_NONPOSITIVE"}:
        return "STANDARD_CONFLICT"
    if int(trial["units"]) < 2:
        return "TOO_SHORT"
    starts = list(map(int, trial["possible_starts"].split(",")))
    ends = list(map(int, trial["possible_ends"].split(",")))
    limits = dict(r,gap_start=min(starts),gap_end=max(ends))
    flag = boundaries.flank_context(seq, r, limits["gap_start"], limits["gap_end"])
    if flag != "CLEAR":
        return flag
    flag = geo.check(limits, seq)
    if flag != "CLEAR":
        return flag
    if not geo.contains_gap(limits):
        return "OUTSIDE_ALIGNED_BLOCK"
    spans = cr.decode(trial["runs"])
    if not spans or cr.outside(r,spans):
        return "DETACHED"
    if entry:
        if entry["alternate_rows"] != "0":
            return "ALTERNATE_DEFINITION"
        screen = engine.units.measure(seq,r["strand"],entry["disease_motif"],
                   *(int(r[k]) for k in engine.units.BOUNDS),r["compound_status"])
        phase = engine.phase.flags(seq, {**r,**screen})
        if (any(phase[k] for k in ("phase_disjoint", "weak_seed", "phase_range_ge2"))
                or (phase["phase_review_changed"] and not tied)):
            return "PHASE_WARNING"
    else:
        screen = r
    if screen["screen_runs"] != trial["runs"] or screen["projected_runs"] != trial["runs"]:
        return "SCREEN_DISAGREEMENT"
    k = len(unit)
    for i,j in spans:
        if i < k or j+k > len(seq) or set(seq[i-k:j+k])-set("ACGT"):
            return "MISSING_CONTEXT"
        if seq[i-k:i] == unit or seq[j:j+k] == unit:
            return "STILL_EXTENDS"
    left,right = arms
    if r["strand"] == "-":
        left,right = cr.rc(right),cr.rc(left)
    if review20.endpoints(cr.rc(right),seq) and review20.endpoints(cr.rc(left)[::-1],seq[::-1]):
        return "REVERSE_PAIR"
    veto = engine.veto(seq,dict(r,decision="SHORT_SUPPORT",gap_start=max(starts),gap_end=min(ends),
                                raw_unit=unit),left,right)
    return "CLEAR" if veto == "NONE" else veto


def _trial(seq,r,record,entry,arms,geo,engine,duplicate):
    if duplicate:
        return {}, "SAME_READ_CONFLICT"
    if r["decision"] != "UNRESOLVED" or r["gap_start"] != "." or r["support"] != "UNRESOLVED":
        return {}, "NOT_ELIGIBLE"
    if "AMBIGUOUS" not in r["short_pair_status"]:
        return {}, "NO_BOUNDARY_TIE"
    if not arms:
        return {}, "NO_REFERENCE"
    motif = record["motif_ref_forward"]
    t = review20.measure(seq,r["strand"],int(r["projected_target_read_start"]),
                         int(r["projected_target_read_end"]),*arms,motif)
    if t["result"] == "DIFFERENT_RUNS":
        t = verified_counts.left_edge(seq, r["strand"], motif, t) or t
    if t["result"] not in {"CONSENSUS20", verified_counts.LEFT}:
        return t,t["result"]
    unit = cr.rc(motif) if r["strand"] == "-" else motif
    return t,_proof(seq,r,unit,t,arms,geo,engine,entry)


def finalize_read(seq, rows, records, panel, fetch, geo, engine, duplicates):
    """Preserve original interval fields and count a rescued run only once."""
    proposals = {}
    occupied = []
    for r,record,duplicate in zip(rows,records,duplicates,strict=True):
        key = r["evidence_id"]
        entry = panel[key][0] if key in panel else None
        status = record["result"]
        record.update(count_status=status, accepted_count=".", accepted_runs=".",
                      accepted_count_once=0, consensus_status="NOT_TESTED",consensus_check=".",
                      **dict.fromkeys(DETAIL,"."))
        if status == "POINT":
            record.update(accepted_count=record["longest_exact"],accepted_runs=record["runs"],
                          accepted_count_once=1)
        for runs in (record["runs"],r["run_positions"],r["review_run_positions"]):
            if runs != ".":
                occupied.append((key,cr.decode(runs)))
        if status == "HELD" and record["position_status"] == "MULTIPLE":
            tie = verified_counts.tied(seq, r, record, entry, duplicate)
            if tie:
                arms = fetch(*cr.region(r))
                check = (_proof(seq, r, r["raw_unit"], tie, arms, geo, engine, entry)
                         if arms and min(map(len, arms)) >= 20 else "NO_REFERENCE")
                record.update(consensus_status=tie["result"], consensus_check=check)
                if check == "CLEAR":
                    proposals[key] = tie
            continue
        if status != "UNRESOLVED":
            continue
        arms = fetch(*cr.region(r)) if "AMBIGUOUS" in r["short_pair_status"] else None
        t,check = _trial(seq,r,record,entry,arms,geo,engine,duplicate)
        record["consensus_check"] = check
        if t:
            record.update({k:t[k] for k in DETAIL})
            record["consensus_status"] = t["result"]
        if check == "CLEAR":
            proposals[key] = t
            if t["result"] == "CONSENSUS20":
                occupied.append((key,cr.decode(t["runs"])))
    # A new proposal may not displace a previously accepted count. Competing
    # new proposals are checked symmetrically, independent of row order.
    added = [(k, cr.decode(t["runs"])) for k,t in proposals.items() if t["result"] != "CONSENSUS20"]
    for record in records:
        key = record["evidence_id"]
        if key in proposals:
            t = proposals[key]
            spans = cr.decode(t["runs"])
            if (any(other != key and cr.overlaps(spans,loc) for other,loc in occupied) or
                    (t["result"] != "CONSENSUS20" and any(
                     other != key and cr.overlaps(spans, loc) for other,loc in added))):
                record["consensus_check"]="COMPETING_RUN"
            else:
                record.update(result="COUNT_ONLY",count_status="COUNT_ONLY",reason=t["result"],
                              longest_exact=t["units"],runs=t["runs"],accepted_count=t["units"],
                              accepted_runs=t["runs"],accepted_count_once=1,
                              position_status="UNIQUE" if len(spans)==1 else "MULTIPLE")
        if key in panel:
            entry = panel[key][0]
            entry.update({k:str(record[k]) for k in FIELDS})
