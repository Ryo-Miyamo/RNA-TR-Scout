"""Cross-catalogue observations for dev7. Read-only. Standard library, Python 3.10+.

Call assess_read(sequence, all_rows_for_this_read, panel) after dev7 worker().
Never edit decision, count_once or review_reasons. Coordinates are raw-read
0-based half-open. Compare a fixed target motif in the read's orientation.
"""
from __future__ import annotations
import csv
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import re

PANEL = Path(__file__).with_name("catalog_pairs.tsv")
KEY = ("run_id", "sample_id", "read_id")
SITES = ("target_source", "target_region_id")
REQUIRED = set(KEY+SITES) | set("""target_chrom target_start target_end strand
gap_start gap_end run_positions run_units raw_unit decision count_once review_reasons
measurement_class evidence_id projected_target_read_start projected_target_read_end
terminal_side needs_position_review best_alignment_class best_mapq
catalog_consistent_only flank_status flank_pure flank_longest_units support""".split())
SCALES = {branch+"_"+key for branch in ("short","std")
          for key in ("pair_status","wide_start","wide_end","narrow_start","narrow_end")}
REQUIRED |= SCALES
MISSING = (None, ".", "")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def key(r, cols):
    return tuple(r[c] for c in cols)


def region(r):
    return (r["target_chrom"], int(r["target_start"]), int(r["target_end"]))


def relation(p, q):
    c, a, b = p
    d, x, y = q
    if c != d or x >= b or y <= a:
        return "DISJOINT"
    if a == x and b == y:
        return "IDENTICAL"
    if a <= x and y <= b:
        return "INSIDE"
    if x <= a and b <= y:
        return "COVERS"
    return "PARTIAL"


@dataclass(frozen=True)
class Profile:
    gene: str
    motif: str
    locus: tuple
    interval: tuple


class Panel:
    """Only registered pairs are comparable. Unknown overlaps remain third targets."""
    def __init__(self, path=PANEL):
        self.index = {}
        self.intervals = {}
        self.profiles = {}
        with Path(path).open(encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                check(r["assembly"] == "GRCh38", "Unexpected assembly")
                p = (r["primary_source"], r["primary_id"])
                alt = (r["alternate_source"], r["alternate_id"])
                a = (r["chrom"], int(r["start"]), int(r["end"]))
                b = (r["chrom"], int(r["alt_start"]), int(r["alt_end"]))
                check(0 <= a[1] < a[2] and 0 <= b[1] < b[2], "Invalid interval")
                check(relation(a,b) == r["relation"] and r["relation"] in
                      ("IDENTICAL", "INSIDE", "COVERS"), "Unapproved relation")
                u = r["motif"]
                check(re.fullmatch("[ACGT]{1,100}",u) and (u+u).find(u,1)==len(u),
                      "Expected a primitive ACGT motif")
                prof = Profile(r["gene"],u,p,a)
                check(p != alt and alt not in self.index and
                      self.index.get(p,prof)==prof, "Ambiguous or repeated catalogue rule")
                self.profiles[p] = self.index[p] = self.index[alt] = prof
                self.intervals[p],self.intervals[alt] = a,b
        check(self.index, "No registered pairs")


def rc(unit):
    return unit.translate(str.maketrans("ACGT","TGCA"))[::-1]


def encode(spans):
    return ";".join(f"{a}-{b}" for a,b in spans) or "."


def decode(value):
    if value in MISSING:
        return ()
    pairs = tuple(tuple(map(int, t.split("-"))) for t in value.split(";"))
    check(all(0 <= a < b for a,b in pairs), "Invalid read coordinates")
    return tuple(sorted(set(pairs)))


def overlaps(a,b):
    return any(x < v and u < y for x,y in a for u,v in b)


def best(spans, k):
    w = max((b-a for a,b in spans), default=0)
    return w//k, tuple(sorted((a,b) for a,b in spans if b-a==w))


@lru_cache(maxsize=128)
def pattern(unit):
    return re.compile("(?=("+re.escape(unit)+"))")


def measure(s, u, a, b):
    """Seed every complete unit in gap. Extend every run, THEN find all ties.
    Do not extend from a partial unit or jump an interruption. Empty gap evidence
    (0, ()) differs from no measurement (None).
    """
    check(0 <= a < b <= len(s) and re.fullmatch("[ACGT]+",u), "Bad gap/unit")
    k = len(u)
    starts = {m.start() for m in pattern(u).finditer(s,a,b)}
    bounded, extended = set(), set()
    for i in starts:
        if i-k in starts:
            continue
        j = i+k
        while j in starts:
            j += k
        bounded.add((i,j))
        while i>=k and s.startswith(u,i-k):
            i -= k
        while s.startswith(u,j):
            j += k
        extended.add((i,j))
    return best(bounded,k), best(extended,k)


def value(r,s,u):
    a,b = r["gap_start"],r["gap_end"]
    check((a in MISSING)==(b in MISSING), "Incomplete flank coordinates")
    if a in MISSING:
        return None
    return measure(s,u,int(a),int(b))


def compare(v, others):
    if v is None:
        return "NO_PRIMARY"
    if not others:
        return "NO_COMPARATOR"
    if len(set(others))>1:
        return "COMPARATOR_CONFLICT"
    t = others[0]
    if t[0] != v[0]:
        return "COUNT"
    if not v[0]:
        return "BOTH_ZERO"
    return "SAME" if t==v else "POSITION"


def flags(r):
    return set() if r["review_reasons"] in MISSING else set(r["review_reasons"].split("|"))


def pack(values):
    return "|".join(sorted(set(values))) or "."


def outside(r, spans):
    p,q = int(r["projected_target_read_start"]),int(r["projected_target_read_end"])
    return p >= q or not overlaps(spans, ((p,q),))


def consistent_scales(seq, r, expected, motif):
    """Recount the target motif at both widths of each successful pair."""
    unit=motif if r["strand"]=="+" else rc(motif)
    seen=set()
    for branch in ("std","short"):
        if r[branch+"_pair_status"]!="PAIRED":
            continue
        for kind in ("wide","narrow"):
            start=branch+"_"+kind+"_"
            pos=(int(r[start+"start"]),int(r[start+"end"]))
            if pos not in seen and measure(seq,unit,*pos)!=expected:
                return False
            seen.add(pos)
    return (int(r["gap_start"]),int(r["gap_end"])) in seen


def verify_calls(r, v):
    """Fail closed if cached dev7 disease-specific fields and read disagree."""
    if v is None:
        check(all(r.get(k) in MISSING for k in ("run_units","run_positions",
              "profile_bounded_n","profile_extended_n")), "Unexpected value without gap")
        return
    for pre, (n,w) in zip(("profile_bounded_","profile_extended_"),v):
        if r.get(pre+"n") not in MISSING:
            check((int(r[pre+"n"]),decode(r[pre+"runs"]))==(n,w), "Inconsistent profile coordinates")

def assess_read(sequence, rows, panel, guard=None):
    """Accept dev7 dictionaries (in memory or TSV); emit once per sample/read/primary ID.
    All rows must come from ONE read and include other targets for collision checks.
    """
    if not rows:
        return []
    readkey = key(rows[0], KEY)
    groups = defaultdict(list)
    for r in rows:
        check(key(r,KEY)==readkey, "Mixed reads")
        site = key(r,SITES)
        if site in panel.index:
            check(region(r)==panel.intervals[site], "Catalogue coordinate mismatch: "+site[1])
            groups[panel.index[site]].append(r)
    return [_assess(sequence, rows, prof, group, guard)
            for prof,group in sorted(groups.items(), key=lambda v:v[0].locus)]


def _assess(seq, rows, prof, group, guard):
    group = sorted(group, key=lambda r:key(r,SITES))
    check(len({key(r,SITES) for r in group}) == len(group), "Duplicate target ID for read")
    pri = next((r for r in group if key(r,SITES)==prof.locus),None)
    alts = [r for r in group if r is not pri]
    seq = seq.upper()
    pairs = {}
    for r in group:
        check(r["strand"] in ("+","-"), "Invalid strand")
        u = prof.motif if r["strand"]=="+" else rc(prof.motif)
        v = value(r,seq,u)
        verify_calls(r,v)
        if v is not None:
            observed=value(r,seq,r["raw_unit"])[0]
            check(observed==(int(r["run_units"]),decode(r["run_positions"])),
                  "Native measurement mismatch: verify source FASTQ")
        pairs[key(r,SITES)] = v
    ref = pairs.get(prof.locus)
    measured = [r for r in alts if pairs[key(r,SITES)] is not None]
    alt = [pairs[key(r,SITES)] for r in measured]
    opposed = pri is not None and any(r["strand"]!=pri["strand"] for r in alts)
    states = [("STRAND" if opposed and ref and alt else
              compare(ref[i] if ref else None,[v[i] for v in alt])) for i in (0,1)]
    fixed, extended = states
    n,w = ref[0] if ref else (".",())
    m,t = ref[1] if ref else (".",())
    terminal = any(r["terminal_side"]!="NONE" for r in group)
    incomplete = len(measured) != len(alts)
    legacy = bool(pri and pri["decision"]=="REVIEW" and
                  flags(pri)=={"OVERLAPPING_CATALOG"} and not terminal and
                  not incomplete and fixed=="SAME")
    issues = set()
    if incomplete: issues.add("MISSING_ALTERNATE_INTERVAL")
    if terminal: issues.add("TERMINAL_RECHECK")
    if opposed: issues.add("STRAND")
    if pri and pri["decision"]=="REVIEW":
        issues.update(flags(pri)-{"OVERLAPPING_CATALOG"})
    allflags = set().union(*(flags(r) for r in alts))
    # Do not transfer a native-motif warning into the normalized count.
    # Keep every original warning and test the normalized boundary separately.
    raw_flags = {"OVERLAPPING_CATALOG",
                 "CROSSES_BOUNDARY","CHECK_MOTIF","TIED","ONE_UNIT","NO_UNIT"}
    issues.update("ALT_"+f for f in allflags-raw_flags)
    if ref:
        if ref[0]!=ref[1]: issues.add("PRIMARY_CHANGED")
        if any(v[0]!=v[1] for v in alt): issues.add("ALTERNATE_CHANGED")
        if any(len(vv[1])>1 for v in [ref]+alt for vv in v): issues.add("TIED")
        if any(v[0][0]<2 for v in [ref]+alt): issues.add("TOO_SHORT")
        k=len(prof.motif)
        if any(x<k or len(seq)-y<k for x,y in t): issues.add("READ_EDGE")
        for r,v in zip([pri]+measured,[ref]+alt):
            side="PRIMARY" if r is pri else "ALT"
            if str(r["needs_position_review"])=="1":
                issues.add(side+"_POSITION_WARNING")
            if not overlaps(decode(r["run_positions"]),v[0][1]):
                issues.add(side+"_NATIVE_DISJOINT_OR_EMPTY")
            if legacy and not consistent_scales(seq,r,v,prof.motif):
                issues.add(side+"_SCALE_DISAGREEMENT")
        if any(outside(r,v[0][1]) for r,v in zip([pri]+measured,[ref]+alt)):
            issues.add("OUTSIDE_PROJECTION")
        if any(r["best_alignment_class"]!="primary" or
               not str(r["best_mapq"]).isdigit() or not 20<=int(r["best_mapq"])<255
               for r in [pri]+measured):
            issues.add("ALIGNMENT")
    # A known pair cannot clear a third target that also hits the observation.
    # Capture native and normalized intervals; unmapped extra targets stay explicit.
    hits, related, pending = set(),set(),set()
    own = {key(r,SITES) for r in group}
    relevant = set(w+t)
    for r in group:
        relevant.update(decode(r["run_positions"]))
        v=pairs[key(r,SITES)]
        if v:
            relevant.update(v[0][1])
            relevant.update(v[1][1])
    for r in rows:
        if key(r,SITES) in own:
            continue
        rel = relation(prof.interval,region(r))
        other = r["target_source"]+":"+r["target_region_id"]
        if rel!="DISJOINT":
            related.add(rel+"@"+other)
        tracts = set(decode(r["run_positions"]))
        if r.get("extended_start") not in MISSING and r.get("extended_end") not in MISSING:
            tracts.add((int(r["extended_start"]),int(r["extended_end"])))
        for field in ("review_run_positions","profile_bounded_runs","profile_extended_runs"):
            tracts.update(decode(r.get(field)))
        if overlaps(tracts,relevant):
            hits.add(rel+"@"+other)
        elif rel!="DISJOINT" and r["gap_start"] in MISSING:
            pending.add(other)
    if hits: issues.add("OTHER_TARGET_HIT")
    if pending: issues.add("UNMEASURED_NEIGHBOR")
    if legacy and not any(overlaps(decode(pri["run_positions"]),decode(r["run_positions"]))
                          for r in measured):
        issues.add("UNEXPLAINED_OVERLAP")
    rival="NOT_APPLICABLE"
    if legacy:
        unit=prof.motif if pri["strand"]=="+" else rc(prof.motif)
        rival=guard(seq,dict(pri),unit) if guard else "NOT_RUN"
        check(rival in ("NOT_RUN","CLEAR","NOT_TESTABLE","RIVAL_FLANK_PAIR","RIVAL_LOWER_IDENTITY"),
              "Unknown rival outcome")
        if rival!="CLEAR":
            issues.add("GUARD_"+rival)
    change = bool(ref and ref[0]!=ref[1])
    if not ref or not alt: state="UNPAIRED"
    elif opposed: state="STRAND_CONFLICT"
    elif fixed=="BOTH_ZERO": state="NO_UNIT"
    elif fixed=="SAME" and extended=="SAME":
        state="SAME_CHANGED" if change or any(v[0]!=v[1] for v in alt) else "SAME_STABLE"
    elif extended=="SAME": state="EXTENSION_ONLY"
    else: state="DISCORDANT"
    if not legacy: bucket="NOT_PAIR_ONLY"
    elif state!="SAME_STABLE" or issues: bucket="ADDITIONAL_REVIEW"
    elif related: bucket="OTHER_ANNOTATION"
    elif allflags-{"OVERLAPPING_CATALOG"}: bucket="MATCH_ALT_FLAGS"
    else: bucket="MATCH_NO_EXTRA_FLAGS"
    result = {k:group[0][k] for k in KEY}
    result.update(gene=prof.gene,primary_source=prof.locus[0],primary_id=prof.locus[1],
                  motif_forward=prof.motif,primary_present=int(pri is not None),
                  alternate_rows=len(alts),alternate_measured=len(alt),
                  bounded=fixed,extended=extended,pair_state=state,
                  primary_overlap_match=int(legacy),primary_changed=int(change),
                  bucket=bucket,catalog_candidate=int(bucket.startswith("MATCH_")),
                  rival_recheck=rival,extra_review=pack(issues),primary_n=n,primary_runs=encode(w),
                  extended_n=m,extended_runs=encode(t),alternate_flags=pack(allflags),
                  other_genomic=pack(related),third_overlaps=pack(hits),
                  unmeasured_neighbors=pack(pending))
    for col in PRIMARY_FIELDS:
        result[col]=pri[col] if pri and pri[col] not in MISSING else "."
    result["alternate_details"]=details(alts,pairs)
    return result


PRIMARY_FIELDS = """strand decision count_once measurement_class review_reasons raw_unit
run_units run_positions needs_position_review catalog_consistent_only evidence_id
flank_status flank_pure flank_longest_units""".split()


def details(alts,pairs):
    import json
    observations=[]
    for r in alts:
        sig=pairs[key(r,SITES)]
        data={k:r[k] for k in SITES+("evidence_id","review_reasons","decision",
            "raw_unit","run_units","run_positions","strand","terminal_side","needs_position_review")}
        if sig:
            data.update(n=sig[0][0],runs=encode(sig[0][1]),
                        extended=sig[1][0],extended_runs=encode(sig[1][1]))
        observations.append(data)
    return json.dumps(observations, separators=(",",":"))
