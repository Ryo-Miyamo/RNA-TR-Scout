"""Reconcile measurements across views and annotate multi-segment geometry."""
import json
import re

from .events import check, gate
from .geometry import analyze


TABLES = dict(
    native="flanks_LOCAL_ONLY.tsv.gz", support="supported_repeats.tsv.gz",
    review="review_candidates.tsv.gz", ends="general_ends_LOCAL_ONLY.tsv.gz",
    disease="observed_LOCAL_ONLY.tsv.gz", short="general_rescue_LOCAL_ONLY.tsv.gz",
    retry="candidate_check_LOCAL_ONLY.tsv.gz", long="long_repeats.tsv",
)
IDENTITY = (
    "sample_id run_id read_id evidence_id target_source target_region_id caller_record_id "
    "repeat_event_id projection_id representative_locus_id strand"
).split()
CORE = (
    "run_id sample_id read_id evidence_id repeat_event_id caller_record_id "
    "representative_locus_id target_region_id target_source strand call_status "
    "compound_status canonical_motif exact_repeat_bp sizing_status lps_exact_sequence_bp purity"
).split()
VIEWS = {
    "native": ("raw_unit run_units run_positions measurement_class screen_units screen_runs "
               "projected_units position_flag unresolved_reason review_reasons catalog_role "
               "gap_start gap_end extended_units best_alignment_class best_mapq"),
    "disease": ("disease_decision disease_count_once disease_n disease_read_unit "
                "disease_runs disease_reasons"),
    "long": "flag_bp flag_n flag_source flag_read_unit flag_runs flag_evidence shared_read_span",
    "short": "short20_n short20_status",
    "retry": "method outcome split_class",
}


def positions(text):
    if text in ("", ".", "NA"):
        return []
    return [tuple(map(int, pair.split("-"))) for pair in text.split(";")]


def overlap(a, b, x, y):
    return a < y and x < b


def link(pos, tract):
    """Report all relationships of tied runs to the original component intervals."""
    if not pos:
        return "ABSENT"

    def status(a, b):
        matches = sum(overlap(a, b, x, y) for x, y in tract["parts"])
        if matches > 1:
            return "MULTIPLE_PARTS"
        if matches == 1:
            return "ONE_PART"
        return "IN_GAP" if overlap(a, b, tract["start"], tract["end"]) else "ELSEWHERE"

    return "+".join(sorted({status(a, b) for a, b in pos}))


def exact(seq, unit, n, pos):
    """Verify every tied continuous interval against FASTQ, including its phase."""
    if n in (None, ".", "", "NA"):
        return "."
    n = int(n)
    if n == 0:
        check(not positions(pos), "nonempty zero run")
        return 0
    pairs = positions(pos)
    check(n > 0 and unit not in ("", ".") and pairs and
          all(0 <= a < b <= len(seq) and b-a == n * len(unit) and seq[a:b] == unit*n
              for a, b in pairs), "run does not agree with original FASTQ")
    return len(unit) * n


def unique(rows):
    result = {}
    for row in rows:
        key = row["evidence_id"]
        check(key not in result, "duplicate evidence in table")
        result[key] = row
    return result


def target(call, native):
    if native:
        return (native["target_chrom"], int(native["target_start"]),
                int(native["target_end"]), "REGISTERED")
    match = re.fullmatch(r"TR:(.+?)-(\d+)-(\d+):.*", call["target_region_id"])
    if match:
        return match[1], int(match[2]), int(match[3]), "REGISTERED"
    match = re.fullmatch(r"(.+?)-(\d+)-(\d+)-[^-]+", call["representative_locus_id"])
    if match:
        return match[1], int(match[2]), int(match[3]), "REPRESENTATIVE"
    return ".", -1, -1, "UNKNOWN"


def _validate(call, tract, seq, views):
    native, disease, support = views["native"], views["disease"], views["support"]
    for name, row in views.items():
        for field in IDENTITY:
            if field in row:
                check(row[field] == call[field], "identity mismatch " + name + " " + field)
        for field in ("decision", "count_once"):
            if field in row:
                check(row[field] == native.get(field), field + " mismatch " + name)
    check(bool(native) == (gate(call) == "ELIGIBLE"), "eligibility mismatch")
    counted = native.get("count_once") == "1"
    check((not support or counted) and counted == bool(views["ends"]), "support/endpoint mismatch")
    check(bool(views["short"]) == (native.get("decision") == "UNRESOLVED"), "short retry mismatch")
    check(bool(disease) == (native.get("catalog_role") in ("PRIMARY", "REFERENCE")),
          "disease evidence mismatch")
    if disease:
        check(disease["primary_id"] == call["target_region_id"], "disease target mismatch")
    if views["long"]:
        check(all(views["long"][key] == disease.get(key, ".")
                  for key in ("disease_count_once", "disease_decision")), "display support mismatch")
    if support:
        check(all(support[z] == native[z] for z in ("run_units", "run_positions", "raw_unit")),
              "support fields")
    check(0 <= tract["start"] < tract["end"] <= len(seq), "outside FASTQ")
    offset = int(call["candidate_window_read_start"])
    for gap in json.loads(call["interruption_segments_json"]):
        a, b = int(gap["read_start"]) + offset, int(gap["read_end"]) + offset
        if gap.get("sequence") and len(gap["sequence"]) == b-a:
            check(seq[a:b] == gap["sequence"].upper(), "gap sequence mismatch")


def summarize_one(index, call, tract, seq, align, tables, other, coordinates):
    views = {key: h.get(call["evidence_id"], {}) for key, h in tables.items()}
    _validate(call, tract, seq, views)
    native, disease = views["native"], views["disease"]
    chrom, lo, hi, how = coordinates
    out = {z: call[z] for z in CORE}
    out.update({k: v for k, v in tract.items() if k not in ("parts", "motifs", "gaps")})
    out.update(
        shard=index, read_length=len(seq), target_basis=how, target_chrom=chrom,
        target_start=lo, target_end=hi, segment_count=len(tract["parts"]),
        parts=";".join("%d-%d" % p for p in tract["parts"]),
        motifs=";".join(tract["motifs"]),
        gaps=";".join("%d-%d" % p for p in tract["gaps"]) or ".",
        gate=gate(call), support_table=int(bool(views["support"])),
        review_table=int(bool(views["review"])), long_list=int(bool(views["long"])),
        decision=native.get("decision", "NOT_SELECTED"), count_once=native.get("count_once", "."),
        in_disease=int(bool(disease)), native_end=views["ends"].get("closed_status", "."),
        disease_attribution=disease.get("attribution", "."),
        disease_confirmed=int(disease.get("attribution") == "SUPPORTED_OBSERVED"),
        native_confirmed=int(views["ends"].get("closed_status") == "BOTH_ENDS_SEEN"),
        retry_n=views["retry"].get("n", "."), disease_extended_n=disease.get("extended_n", "."),
    )
    for view, names in VIEWS.items():
        for name in names.split():
            out[name] = views[view].get(name, ".")
    for label, unit, n, pos in (
        ("native", out["raw_unit"], out["run_units"], out["run_positions"]),
        ("screen", out["raw_unit"], out["screen_units"], out["screen_runs"]),
        ("disease", out["disease_read_unit"], out["disease_n"], out["disease_runs"]),
        ("display", out["flag_read_unit"], out["flag_n"], out["flag_runs"]),
    ):
        out[label + "_bp"] = exact(seq, unit, n, pos)
        out[label + "_link"] = link(positions(pos), tract)
    if views["long"]:
        check(str(out["display_bp"]) == views["long"]["flag_bp"], "flag length mismatch")
    if disease:
        exact(seq, out["disease_read_unit"], out["disease_extended_n"], disease["extended_runs"])
    out["other_long_same_read"] = len(other)
    out["other_long_on_parts"] = sum(
        any(overlap(a, b, x, y) for a, b in positions(row["flag_runs"]) for x, y in tract["parts"])
        for row in other)
    out["other_long_same_target"] = sum(
        x["target_region_id"] == call["target_region_id"] and x["target_source"] == call["target_source"]
        for x in other)
    # No separate FASTQ discovery table is supplied at this stage.
    out.update(raw_checked=0, raw_hits_parts=".", raw_hits_span=".")
    out.update(analyze(len(seq), tract["parts"], align, chrom, lo, hi))
    out["review_geometry"] = int(out["aln_opp_distinct_target"] or out["flip_phase"])
    out["equal_span_display"] = int(out["display_bp"] == out["span_bp"])
    out["equal_span_supported"] = int(
        (out["support_table"] and out["native_bp"] == out["span_bp"]) or
        (out["disease_count_once"] == "1" and out["disease_bp"] == out["span_bp"]))
    return out
