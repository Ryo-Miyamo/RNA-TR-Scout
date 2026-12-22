"""Optional review of specified motifs. All positions are on the original read."""
from contextlib import contextmanager
import csv
import gzip
import io
import re

if __package__:
    from .core7 import flank_core as fc
    from .catalog import catalog_review as catalog
else:  # Isolated measurement adapter
    from core7 import flank_core as fc
    from catalog import catalog_review as catalog


FILE = "repeat_count_review20.tsv.gz"
KEY = ("run_id", "sample_id", "read_id", "evidence_id", "primary_id", "gene", "strand")
FIELDS = (*KEY, "specified_motif", "specified_read_unit", "prior_decision", "prior_count_once",
          "prior_n", "prior_runs", "result", "candidate_pairs", "possible_starts", "possible_ends",
          "start", "end", "units", "runs", "action", "review_count_once")
DNA = re.compile("[ACGT]+")
rc = fc.units.rc


def endpoints(pattern, seq):
    """Collect all ties and distant runners-up using the original ambiguity rule."""
    hits = {}
    for a, b in fc.regions(pattern, seq, 3):
        for end, score in enumerate(fc.distances(pattern, seq[a:b]), a + 1):
            if score <= 3:
                hits[end] = score
    if not hits:
        return ()
    best, first = min((score, i) for i, score in hits.items())
    if best > 2:
        return ()
    return tuple(sorted(i for i, score in hits.items()
                        if score == best or (abs(i - first) > 5 and score == best + 1)))


def longest(seq, unit, x, y):
    # Same complete-copy and tie handling as the primary specified-motif method.
    return catalog.measure(seq, unit, x, y)[0]


def consensus(seq, unit, p, q, xs, ys):
    if not xs or not ys:
        return "WEAK", None
    # Every possible interval contains the intersection and lies in the union.
    # Both extremes are themselves candidate pairs. If their maximal count
    # and ALL its positions agree, no intermediate pair can add or lose a tie.
    a, b, x, y = min(xs), max(ys), max(xs), min(ys)
    if not (0 <= a <= x < y <= b <= len(seq) and x < q and y > p):
        return "INVALID_INTERVAL", None
    if fc.NON_DNA.search(seq, a, b):
        return "UNCERTAIN_BASES", None
    inner = longest(seq, unit, x, y)
    if len(xs) == len(ys) == 1:
        return "UNIQUE20", inner
    if inner != longest(seq, unit, a, b):
        return "DIFFERENT_RUNS", None
    if inner[0] == 0:
        return "NO_COMPLETE_COPY", None
    return "CONSENSUS20", inner


def encode(spans):
    return ";".join(f"{x}-{y}" for x, y in spans) or "."


def measure(seq, strand, p, q, left, right, motif, eligible=True):
    """Use upstream and downstream reference arms in genomic orientation."""
    if strand not in ("+", "-") or not 0 <= p < q <= len(seq):
        raise ValueError("Invalid orientation or projection")
    seq = seq.upper()
    xs, ys = (), ()
    value = None
    left, right = left[-20:], right[:20]
    if not eligible:
        reason = "NOT_ELIGIBLE"
    elif not DNA.fullmatch(motif):
        reason = "UNSPECIFIED_MOTIF"
    elif len(left) != 20 or len(right) != 20 or not DNA.fullmatch(left + right):
        reason = "NO_REFERENCE"
    else:
        if strand == "-":
            left, right, motif = rc(right), rc(left), rc(motif)
        xs = endpoints(left, seq)
        ys = tuple(sorted(len(seq) - i for i in endpoints(right[::-1], seq[::-1])))
        reason, value = consensus(seq, motif, p, q, xs, ys)
    unique = reason == "UNIQUE20"
    return dict(result=reason, units=value[0] if value is not None else ".",
                runs=encode(value[1]) if value else ".", start=xs[0] if unique else ".",
                end=ys[0] if unique else ".", candidate_pairs=len(xs) * len(ys),
                possible_starts=",".join(map(str, xs)) or ".",
                possible_ends=",".join(map(str, ys)) or ".")


def observation(seq, row, original, arms):
    """The caller checks primary coordinates against the panel before this step."""
    left, right = arms.get(original["primary_id"], ("", ""))
    # Only reconsider rows where the short search ran, including its existing
    # terminal recheck. Never introduce a new search across a splice junction.
    eligible = row["short_narrow_status"] not in (None, "", ".", "NOT_TESTED")
    trial = measure(seq, original["strand"], int(row["projected_target_read_start"]),
                    int(row["projected_target_read_end"]), left, right,
                    original["disease_motif"], eligible)
    n, runs = original["disease_n"], original["disease_runs"]
    if n not in catalog.MISSING:
        same = (str(n), runs) == (str(trial["units"]), trial["runs"])
        action = "KEEP" if same else "KEEP_AND_FLAG"
    else:
        action = "REVIEW" if trial["units"] != "." else "NO_CALL"
    return {**{k: original[k] for k in KEY}, "specified_motif": original["disease_motif"],
            "specified_read_unit": original["disease_read_unit"],
            "prior_decision": original["disease_decision"],
            "prior_count_once": original["disease_count_once"], "prior_n": n,
            "prior_runs": runs, **trial, "action": action, "review_count_once": 0}


@contextmanager
def writer(out):
    with (out / FILE).open("xb") as raw, gzip.GzipFile(
            filename="", fileobj=raw, mode="wb", mtime=0, compresslevel=3) as gz, \
            io.TextIOWrapper(gz, encoding="utf-8", newline="") as text:
        table = csv.DictWriter(text, fieldnames=FIELDS, delimiter="\t", lineterminator="\n")
        table.writeheader()
        yield table
