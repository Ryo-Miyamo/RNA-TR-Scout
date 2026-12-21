"""Recover retained multi-segment tracts and their interruption geometry."""
import csv
import gzip
import json
from collections import defaultdict

from ..rnatr_units import canon, profile_map

_PROFILES = profile_map(None)
_TRI_RC = str.maketrans("ACGT", "TGCA")


def check(condition, msg):
    if not condition:
        raise ValueError(msg)


def gate(r):
    """Mirror the default measurement eligibility rules for retained events."""
    if r["integration_status"] != "CALLED":
        return "NOT_CALLED"
    if r["call_status"] != "PASS":
        return "NOT_PASS"
    if r["materialization_status"] != "RETAINED_PRIMARY_EVENT":
        return "NOT_RETAINED"
    if r["compound_status"] not in ("SINGLE_MOTIF", "INTERRUPTED_SINGLE_MOTIF"):
        return "OTHER_STRUCTURE"
    unit = _PROFILES.get(r["target_region_id"], r["oriented_motif"])
    try:
        family = canon(unit)
    except ValueError:
        return "UNIT_EXCLUDED"
    if family != r["canonical_motif"]:
        return "UNIT_EXCLUDED"
    return "ELIGIBLE"


def rc(s):
    return s.translate(_TRI_RC)[::-1]


def rot(s):
    return min(s[i:] + s[:i] for i in range(len(s)))


def flips(motifs):
    """Preserve the old literal comparison and also test all cyclic rotations."""
    observed = set(motifs)
    check(observed and all(isinstance(m, str) and m for m in observed),
          "missing segment motif")
    rotated = set(map(rot, observed))
    opposites = {x: rot(rc(x)) for x in rotated}
    return dict(
        flip_rc=int(any(u != rc(u) and rc(u) in observed for u in observed)),
        flip_adjacent=int(any(a != b and rc(a) == b for a, b in zip(motifs, motifs[1:]))),
        flip_phase=int(any(x != y and y in rotated for x, y in opposites.items())),
        strand_ambiguous=int(any(x == y for x, y in opposites.items())),
        distinct_motifs=int(len(observed) > 1),
        mixed_families=int(len({min(x, y) for x, y in opposites.items()}) > 1),
    )


def geometry(parts):
    """Return union length and internal gaps without counting overlapping bases twice."""
    spans = sorted(parts)
    check(spans, "empty segment list")
    last, gaps, union = spans[0][0], [], 0
    for a, b in spans:
        check(0 <= a < b, "invalid segment coordinates")
        if a > last:
            gaps.append((last, a))
        union += max(0, b - max(a, last))
        last = max(b, last)
    return union, gaps


def plain(p):
    return gzip.open(p, "rb") if p.suffix == ".gz" else p.open("rb")


def rows(p, key, subset):
    """Stream the requested unquoted IDs from core TSVs with JSON columns."""
    wanted = {x.encode() for x in subset}
    with plain(p) as src:
        fields = src.readline().decode("utf-8-sig").rstrip("\n\r").split("\t")
        check(key in fields and len(set(fields)) == len(fields), "invalid tabular header")
        j = fields.index(key)
        for line in src:
            prefix = line.split(b"\t", j+1)
            check(j < len(prefix), "truncated tabular row")
            if prefix[j].rstrip(b"\r\n") not in wanted:
                continue
            vals = next(csv.reader([line.decode()], delimiter="\t", strict=True))
            check(len(vals) == len(fields), "invalid tabular row")
            yield dict(zip(fields, vals))


def extract(path):
    """The old exact length spans interruptions. Keep even events without it."""
    hits, event_ids = {}, set()
    required = set(("repeat_segment_count materialization_status evidence_id "
                    "repeat_event_id schema_version sample_id run_id").split())
    run = None
    with plain(path) as f:
        fields = f.readline().decode("utf-8-sig").rstrip("\r\n").split("\t")
        check(required <= set(fields) and len(fields) == len(set(fields)),
              "incompatible call header")
        k = fields.index("repeat_segment_count")
        j = fields.index("materialization_status")
        for line in f:
            values = line.split(b"\t", max(j,k)+1)
            check(len(values) > max(j,k), "truncated core call")
            if values[j].rstrip(b"\r\n") != b"RETAINED_PRIMARY_EVENT" or int(values[k]) < 2:
                continue
            vals = next(csv.reader([line.decode()], delimiter="\t", strict=True))
            check(len(vals) == len(fields), "malformed core call")
            row = dict(zip(fields, vals))
            check(row["schema_version"] == "0.4.2", "incompatible core call version")
            key, event = row["evidence_id"], row["repeat_event_id"]
            check(key not in ("", ".") and key not in hits and
                  event not in ("", ".") and event not in event_ids, "event identity")
            source = row["run_id"], row["sample_id"]
            check(run is None or run == source, "mixed samples or runs")
            run = source
            event_ids.add(event)
            hits[key] = row
    return hits


def parse(r):
    """Convert caller-window positions to FASTQ coordinates and verify the gaps."""
    offset = int(r["candidate_window_read_start"])
    segments = json.loads(r["repeat_segments_json"])
    interruptions = json.loads(r["interruption_segments_json"])

    def interval(x):
        return int(x["read_start"]) + offset, int(x["read_end"]) + offset

    parts = [interval(x) for x in segments]
    motifs = [x["oriented_motif"] for x in segments]
    check(len(parts) == int(r["repeat_segment_count"]) >= 2, "component number differs")
    union, gaps = geometry(parts)
    a, b = int(r["raw_tract_start"]), int(r["raw_tract_end"])
    check(a == min(x for x, y in parts) and b == max(y for x, y in parts),
          "component bounds differ")
    check(0 <= offset <= a < b <= int(r["candidate_window_read_end"]),
          "component outside candidate window")
    check(b - a == int(r["repeat_bp_observed"]), "event span differs")
    declared = []
    for gap in interruptions:
        x, y = interval(gap)
        check(y - x == int(gap["length_bp"]) >= 0, "inconsistent gap length")
        if y > x:
            declared.append((x, y))
    g = sum(y - x for x, y in gaps)
    check(g + union == b - a and sorted(declared) == gaps, "gap reconstruction")
    exact = r["exact_repeat_bp"]
    if exact.isdigit():
        check(int(exact) == b - a, "exact span differs")
        label = "GT50" if 2*g > b - a else "LE50"
    else:
        label = "NO_EXACT"
    total = sum(y - x for x, y in parts)
    return dict(
        parts=parts, motifs=motifs, gaps=gaps, cohort=label, start=a, end=b,
        span_bp=b-a, gap_bp=g, max_gap_bp=max((y - x for x, y in gaps), default=0),
        segment_sum_bp=total, union_bp=union, overlap_bp=total-union,
        max_segment_bp=max(y - x for x, y in parts), **flips(motifs),
    )


def old_tables(directory, hits, stats):
    """If retained, cross-check legacy event and segment rows against serialized calls."""
    for name in ("repeat_events", "repeat_segments"):
        files = (directory / (name + ext) for ext in (".tsv", ".tsv.gz"))
        file = next((p for p in files if p.is_file()), None)
        if file is None:
            continue
        seen = defaultdict(list)
        for row in rows(file, "evidence_id", hits):
            key = row["evidence_id"]
            r, t = hits[key], stats[key]
            check(all(r[a] == row[a] for a in ("run_id", "sample_id", "read_id",
                                              "repeat_event_id")) and
                  row["locus_id"] == r["representative_locus_id"], "old event linkage mismatch")
            if name == "repeat_events":
                check(row["primary_caller_record_id"] == r["caller_record_id"] and
                      row["exact_repeat_bp"] == r["exact_repeat_bp"] and
                      int(row["interruption_bp_total"]) == t["gap_bp"] and
                      int(row["segment_count"]) == len(t["parts"]) and
                      int(row["read_start"]) == t["start"] and
                      int(row["read_end"]) == t["end"], "old event fields mismatch")
                seen[key].append(1)
            else:
                check(row["caller_record_id"] == r["caller_record_id"],
                      "old component caller mismatch")
                seen[key].append((int(row["read_start"]), int(row["read_end"]), row["motif"]))
        for key, t in stats.items():
            expected = [1] if name == "repeat_events" else sorted(
                (a, b, unit) for (a, b), unit in zip(t["parts"], t["motifs"]))
            check(sorted(seen[key]) == expected, "old component or event not reconciled")


def raw_reads(fq, needed):
    """Load only read sequences used in the audit, in original orientation."""
    out = {}
    wanted = {r.encode() for r in needed}
    with plain(fq) as f:
        for h in f:
            header = h[1:].split(None, 1)
            seq = f.readline().rstrip(b"\r\n")
            plus = f.readline()
            q = f.readline().rstrip(b"\r\n")
            check(h.startswith(b"@") and header and seq and plus.startswith(b"+")
                  and len(seq) == len(q), "invalid or truncated FASTQ record")
            if header[0] in wanted:
                key = header[0].decode()
                check(key not in out, "duplicate read")
                out[key] = seq.decode().upper()
    check(len(out) == len(needed), "missing raw read")
    return out
