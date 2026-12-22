"""Check review-only measurements and all positions of tied maxima."""
from collections import Counter
import csv
import hashlib
import itertools
from pathlib import Path
import random
import unittest

from rnatr_scout._measure import review20 as rev
from rnatr_scout._measure.catalog.disease_arms import load

LEFT, RIGHT = load()["HD_HTT"]
DESIGN = Path(__file__).resolve().parents[2] / "validation/review20/htt_design.tsv"


def synthetic(r):
    start, end = 120, 120 + 3 * int(r["copies"])
    seq = "CCGGTGCTGAGCGGCGCCGC" + LEFT + "CAG" * int(r["copies"]) + RIGHT + "CGCCGCCCCCGCCGCCACCC"
    if r["side"] != "none":
        pos = int(r["position1"])
        i = {"left": start - pos, "repeat": start + pos - 1, "right": end + pos - 1}[r["side"]]
        if seq[i] != r["ref"]:
            raise ValueError("Reference base mismatch " + r["id"])
        seq = seq[:i] + r["alt"] + seq[i + 1:]
    return seq


class Review20(unittest.TestCase):
    def test_saved_design(self):
        summary = Counter()
        h = hashlib.sha256()
        with DESIGN.open() as stream:
            for r in csv.DictReader(stream, delimiter="\t"):
                seq = synthetic(r)
                h.update(seq.encode())
                z = rev.measure(seq, "+", int(r["projection_start"]), int(r["projection_end"]),
                                LEFT, RIGHT, "CAG")
                summary[r["copies"], z["result"]] += 1
                if z["units"] != ".":
                    self.assertEqual((str(z["units"]), z["runs"]),
                                     (r["expected_n"], r["expected_runs"]), r["id"])
                else:
                    self.assertEqual((r["condition"], r["side"]), ("boundary", "left"))
        self.assertEqual(h.hexdigest(), "6799d10087c33bac6b202b41b3bcdcabb859c33e19f8a0dc97481b619cfe33b6")
        self.assertEqual(summary, Counter({(n, k): v for n in ("19", "60", "100") for k, v in
                                           [("UNIQUE20", 81), ("CONSENSUS20", 7), ("DIFFERENT_RUNS", 3)]}))

    def test_reverse_and_other_motifs(self):
        for motif in ("AT", "CAG", "AGTC", "AAAGG"):
            seq = LEFT + motif * 9 + RIGHT
            j = 100 + len(motif) * 9
            for sequence, strand in ((seq, "+"), (rev.rc(seq), "-")):
                z = rev.measure(sequence, strand, 100, j, LEFT, RIGHT, motif)
                self.assertEqual((z["units"], z["runs"], z["result"]), (9, f"100-{j}", "UNIQUE20"))
        self.assertEqual(rev.longest("ATATA", "ATA", 0, 5), (1, ((0, 3), (2, 5))))

    def test_multiple_boundaries_do_not_create_a_unique_gap(self):
        seq = LEFT + "CAG" * 19 + "T" + RIGHT[1:]
        z = rev.measure(seq, "+", 100, 157, LEFT, RIGHT, "CAG")
        self.assertEqual((z["result"], z["units"], z["runs"]), ("CONSENSUS20", 19, "100-157"))
        self.assertEqual((z["start"], z["end"]), (".", "."))
        self.assertGreater(z["candidate_pairs"], 1)
        self.assertEqual(rev.measure(seq, "+", 100, 157, LEFT, RIGHT, "CAG", False)["result"],
                         "NOT_ELIGIBLE")
        self.assertEqual(rev.measure(seq, "+", 100, 157, "", RIGHT, "CAG")["result"], "NO_REFERENCE")
        self.assertEqual(rev.measure(seq, "+", 100, 157, LEFT, RIGHT, "CAN")["result"], "UNSPECIFIED_MOTIF")

    def test_equal_counts_alone_do_not_suffice(self):
        self.assertEqual(rev.consensus("CAGCAGAAACAGCAG", "CAG", 0, 15, [0, 9], [15]),
                         ("DIFFERENT_RUNS", None))
        self.assertEqual(rev.consensus("AAAA", "CAG", 0, 4, [0, 1], [4])[0], "NO_COMPLETE_COPY")
        self.assertEqual(rev.consensus("AAAA", "CAG", 0, 4, [0], [4])[1], (0, ()))
        self.assertEqual(rev.consensus("CAGN", "CAG", 0, 4, [0], [3, 4])[0], "UNCERTAIN_BASES")
        self.assertEqual(rev.consensus("CAGCAG", "CAG", 0, 3, [0, 3], [6])[0], "INVALID_INTERVAL")
        self.assertEqual(rev.consensus("CAGCAG", "CAG", 0, 3, [], [6])[0], "WEAK")

    def test_extremes_are_equivalent_to_all_pairs(self):
        rng = random.Random(271904)
        for _ in range(400):
            s = "".join(rng.choices(["ATA", "CAG", "TT", "AAA", "A", "G"], k=14))
            motif = rng.choice(["ATA", "CAG", "TT", "A"])
            xs = sorted(rng.sample(range(7), 3))
            ys = sorted(rng.sample(range(len(s)-6, len(s)+1), 3))
            values = {rev.longest(s, motif, a, b) for a, b in itertools.product(xs, ys)}
            expected = next(iter(values)) if len(values) == 1 and next(iter(values))[0] else None
            self.assertEqual(rev.consensus(s, motif, 0, len(s), xs, ys)[1], expected)

    def test_no_overwrite_and_no_new_pass(self):
        orig = {k: "r" for k in rev.KEY}
        orig.update(primary_id="HD_HTT", strand="+", disease_n=".", disease_runs=".",
                    disease_decision="UNRESOLVED", disease_count_once=0, disease_motif="CAG",
                    disease_read_unit="CAG")
        row = dict(short_narrow_status="PLACED", projected_target_read_start=100, projected_target_read_end=157)

        def check(n, runs, action):
            source = dict(orig, disease_n=n, disease_runs=runs)
            before = source.copy()
            z = rev.observation(LEFT + "CAG" * 19 + RIGHT, row, source, {"HD_HTT": (LEFT, RIGHT)})
            self.assertEqual(source, before)
            self.assertEqual((z["action"], z["prior_n"], z["review_count_once"]), (action, n, 0))

        check(".", ".", "REVIEW")
        check(18, "100-154", "KEEP_AND_FLAG")
        check(19, "100-157", "KEEP")
        row["short_narrow_status"] = "NOT_TESTED"
        check(".", ".", "NO_CALL")
