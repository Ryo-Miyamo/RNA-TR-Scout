"""Read-level report for one selected motif per catalog candidate.

Coordinates always refer to the original read. Only a verified pair of flanks
can establish a measurement. A projected extension is a separate diagnostic.
"""
from collections import Counter
import re

if __package__:
    from . import extension3, transcripts, boundary_review
    from .repeat_structure import structure
else:
    import extension3, transcripts, boundary_review
    from repeat_structure import structure

FILE = "repeat_measurements.tsv.gz"
STEM = "repeat_measurements"
SPECIFIED = ["specified_class", "specified_basis"]
IDENTITY = "run_id sample_id read_id evidence_id target_source target_region_id strand catalog_role".split()
RAW = "raw_tract_start raw_tract_end sizing_status projected_target_read_start projected_target_read_end".split()
BOUNDS = "gap_start gap_end gap_bp std_pair_status short_pair_status".split()
BASE_FIELDS = [*IDENTITY, "gene", "motif_source", "motif_ref_forward", "longest_exact", "position_status", "runs",
          "result", "reason", "point_count_once", *BOUNDS, "interval_status", "observed_structure",
          "main_copies", "other_units", "partial_bp", "overlap", "all_main_runs_raw",
          "alignment", "edit_distance", "mismatch_bp", "insertion_bp", "deletion_bp",
          *RAW, "caller_bp", "caller_left_extra_bp", "caller_right_extra_bp", *extension3.FIELDS]
ANNOTATIONS = [("motif_tx" if name == "specified_motif_tx" else name) for name in structure.EXTRA]
ANNOTATIONS += ["residual_fragments", "tx_source"]
ANNOTATIONS.extend(boundary_review.FIELDS)
ANNOTATIONS.extend(structure.PURITY)
FIELDS = BASE_FIELDS + ANNOTATIONS
ALLOWED = {"EXACT_SPAN", "CONTEXT_LIMITED_LOWER_BOUND"}
ONE_SIDED = frozenset({"LOWER_BOUND_LEFT_CENSORED", "LOWER_BOUND_RIGHT_CENSORED"})
PASSED = {"STANDARD_SUPPORT", "SHORT_SUPPORT"}
COMPARATOR = {"IDENTICAL", "COVERS", "NESTED"}
DNA = re.compile("[ACGT]+")


def flank_context(seq, row, start, end):
    """For one-sided projections require both full, readable raw flanks.

    The primary placement (or consensus recheck) supplies the actual matching
    evidence. This extra test rules out a truncated raw flank matching by
    terminal deletions. For consensus use the union of candidate intervals.
    """
    if row["sizing_status"] in ALLOWED:
        return "CLEAR"
    if row["sizing_status"] not in ONE_SIDED:
        return "CENSORED_OR_UNKNOWN"
    if row["block_geometry"] != "SUFFICIENT" or row["terminal_side"] != "NONE":
        return "INSUFFICIENT_BLOCK"
    if not (20 <= start < end <= len(seq)-20):
        return "SHORT_READ_CONTEXT"
    if not DNA.fullmatch(seq, start-20, start) or not DNA.fullmatch(seq, end, end+20):
        return "UNCERTAIN_FLANK"
    return "CLEAR"


def _scales(row):
    branches = tuple(p for p in ("std", "short") if row[p+"_pair_status"] == "PAIRED")
    if branches != {"STANDARD_ONLY": ("std",), "SHORT_ONLY": ("short",),
                    "BOTH": ("std", "short")}.get(row["support"]):
        return False
    return all(row[f"{p}_{scale}_{k}"] == row["gap_"+k]
               for p in branches for scale in ("wide", "narrow") for k in ("start", "end"))


def _proof(seq, row, geo, unit, count, runs):
    if row["terminal_side"] != "NONE":
        return "TERMINAL_RECHECK"
    a, b = int(row["gap_start"]), int(row["gap_end"])
    context = flank_context(seq, row, a, b)
    if context != "CLEAR":
        return context
    if row["opposite_pair"] != "0" or not _scales(row):
        return "UNSTABLE_ENDPOINTS"
    if not DNA.fullmatch(unit) or count in ("", ".") or int(count) < 2:
        return "NO_STABLE_RUN"
    if runs == "." or ";" in runs:
        return "POSITION_UNCERTAIN"
    x, y = map(int, runs.split("-"))
    if row["sizing_status"] in ONE_SIDED and not (
            x < int(row["projected_target_read_end"]) and y > int(row["projected_target_read_start"])):
        return "DETACHED"
    k = len(unit)
    if not (0 <= a <= x < y <= b <= len(seq) and y-x == k*int(count)
            and seq[x:y] == unit*int(count)):
        raise ValueError("Bounded repeat does not match read")
    if x < k or y+k > len(seq) or not DNA.fullmatch(seq, x-k, y+k):
        return "MISSING_CONTEXT"
    if seq[x-k:x] == unit or seq[y:y+k] == unit:
        return "STILL_EXTENDS"
    status = geo.check(row, seq)
    if status != "CLEAR":
        return status
    if not geo.contains_gap(row):
        return "OUTSIDE_ALIGNED_BLOCK"
    return "FLANK_BOUNDED"


def specified(seq, row, d, geo):
    """QC, alternate definitions and independent endpoint checks must all agree."""
    status = d["disease_decision"]
    if status == "UNRESOLVED":
        return "UNRESOLVED", d["disease_reasons"]
    if status not in PASSED or d["disease_count_once"] != "1":
        return "HELD", d["disease_reasons"]
    for field, required in (("run_check", "BOTH_ENDS_SEEN"), ("geometry", "CLEAR"),
                            ("placement", "CLEAR"), ("attribution", "SUPPORTED_OBSERVED")):
        if d[field] != required:
            return "HELD", field.upper()+"_"+d[field]
    if d["closed_n"] != d["disease_n"] or d["supported_observed_n"] != d["disease_n"]:
        raise ValueError("Inconsistent specified count")
    reason = _proof(seq, row, geo, d["disease_read_unit"], d["disease_n"], d["disease_runs"])
    return ("POINT" if reason == "FLANK_BOUNDED" else "HELD"), reason


def _general(seq, r, geo, native, conflict):
    if r["decision"] == "UNRESOLVED":
        return "UNRESOLVED", r["unresolved_reason"]
    if conflict:
        return "HELD", "SAME_READ_CONFLICT"
    if r["decision"] not in PASSED:
        return "HELD", r["review_reasons"]
    if r["count_once"] != "1":
        return "HELD", "DUPLICATE"
    if r["catalog_role"] in COMPARATOR | {"COORDINATE_MISMATCH"}:
        return "HELD", "COMPARATOR_OR_MISMATCH"
    if r["needs_position_review"] != "0":
        return "HELD", "POSITION_REVIEW"
    if native["closed_status"] != "BOTH_ENDS_SEEN":
        return "HELD", native["closed_status"]
    if int(native["closed_n"]) != int(r["run_units"]):
        raise ValueError("Inconsistent native count")
    reason = _proof(seq, r, geo, r["raw_unit"], r["run_units"], r["run_positions"])
    return ("POINT" if reason == "FLANK_BOUNDED" else "HELD"), reason


def _structure(seq, r, motif, exons=None):
    # Use the same observed blocks and same fixed-phase edit model as the panel.
    if r["gap_start"] == ".":
        return {"interval_status": "NO_PRIMARY_INTERVAL"}
    a, b = int(r["gap_start"]), int(r["gap_end"])
    if not 0 <= a < b <= len(seq) or b-a != int(r["gap_bp"]):
        raise ValueError("Invalid general interval")
    if r["raw_unit"] != (motif if r["strand"] == "+" else structure.rc(motif)):
        raise ValueError("General motif orientation mismatch")
    raw = seq[a:b]
    if not DNA.fullmatch(raw):
        return {"interval_status": "UNCERTAIN_BASES"}
    forward = raw if r["strand"] == "+" else structure.rc(raw)
    meta = dict(r, specified_repeat_count=r["run_units"], specified_runs=r["run_positions"])
    obs, blocks = structure.observe(forward, motif, meta)
    strand, source = transcripts.resolve(r, exons)
    obs.update(structure.composition({"specified_motif": motif}, blocks, strand),
               interval_status="MEASURED", tx_source=source)
    if len(raw)*len(motif) > 200_000:
        distance, low, high, d0, d1 = structure.model.metrics_only(forward, motif)
        obs.update(structure.gap_metrics(obs, len(raw), len(motif), distance, d0, d1))
        return dict(obs, alignment="SIZE_LIMIT", template_copies_min=low, template_copies_max=high)
    # General rows only need base totals. Avoid constructing event objects
    # and model strings for up to 32 paths per read.
    distance, paths, truncated, low, high, d0, d1 = structure.model.align_with_metrics(forward, motif)
    obs.update(structure.gap_metrics(obs, len(raw), len(motif), distance, d0, d1))
    obs.update(template_copies_min=low, template_copies_max=high)
    obs.update(edit_distance=distance,
               alignment="TRUNCATED" if truncated else "UNIQUE" if len(paths)==1 else "MULTIPLE")
    if not truncated:
        for code, field in (("X", "mismatch_bp"), ("I", "insertion_bp"), ("D", "deletion_bp")):
            totals = {ops.count(code) for ops in paths}
            if len(totals) == 1:
                obs[field] = totals.pop()
    return obs


def observation(seq, r, geo, native=None, panel=None, conflict=False, exons=None):
    result = dict.fromkeys(FIELDS, ".")
    result.update({k:r[k] for k in IDENTITY+RAW+BOUNDS})
    if panel is not None:
        d, detail = panel
        motif, unit = d["disease_motif"], d["disease_read_unit"]
        count, runs = d["disease_n"], d["disease_runs"]
        status, reason = d["specified_class"], d["specified_basis"]
        result.update(motif_source="SPECIFIED", gene=d["gene"])
    else:
        if r["catalog_role"] in ("PRIMARY", "REFERENCE"):
            raise ValueError("Missing specified-motif result")
        unit = r["raw_unit"]
        motif = unit if r["strand"] == "+" else structure.rc(unit)
        count, runs = r["run_units"], r["run_positions"]
        status, reason = _general(seq, r, geo, native, conflict)
        result["motif_source"] = "GENERAL"
        detail = _structure(seq, r, motif, exons)
    if detail.get("interval_status") == "MEASURED":
        for key in ANNOTATIONS:
            source_key = "specified_motif_tx" if key == "motif_tx" else key
            result[key] = detail.get(source_key, ".")
    if detail.get("longest_exact") is not None and str(detail["longest_exact"]) != str(count):
        raise ValueError("Run and sequence summaries differ")
    for key in ("interval_status", *structure.OBSERVED, "alignment", "edit_distance",
                "mismatch_bp", "insertion_bp", "deletion_bp"):
        if key in result and key in detail:
            result[key] = detail[key]
    result["caller_purity"] = r.get("caller_purity", ".")
    positions = "MULTIPLE" if ";" in runs else "UNIQUE" if runs != "." else "NONE"
    raw_a, raw_b = int(r["raw_tract_start"]), int(r["raw_tract_end"])
    if not 0 <= raw_a < raw_b <= len(seq):
        raise ValueError("Invalid raw caller boundaries")
    if r["gap_start"] != ".":
        result.update(caller_left_extra_bp=int(r["gap_start"])-raw_a,
                      caller_right_extra_bp=raw_b-int(r["gap_end"]))
    if status != "POINT":
        reasons = [reason, r["unresolved_reason"] if r["gap_start"] == "." else ".",
                   "TIED_LONGEST_RUNS" if positions == "MULTIPLE" else "."]
        reason = "|".join(dict.fromkeys(t for part in reasons for t in part.split("|") if t != ".")) or "REVIEW"
    reason = reason.replace("DISEASE", "SPECIFIED")
    result.update(motif_ref_forward=motif, longest_exact=count, runs=runs, position_status=positions,
                  result=status, reason=reason, point_count_once=int(status == "POINT"),
                  caller_bp=raw_b-raw_a, extension_status="NOT_TESTED", extension_count_once=0)
    if status == "UNRESOLVED" and r["gap_start"] == "." and unit != ".":
        result.update(extension3.assess(seq, unit, r, geo))
    return result


def conflicts(rows):
    keys = [(r["target_source"], r["target_region_id"],
             r["raw_unit"] if r["strand"] == "+" else structure.rc(r["raw_unit"])) for r in rows]
    frequency = Counter(keys)
    return [frequency[key] > 1 for key in keys]
