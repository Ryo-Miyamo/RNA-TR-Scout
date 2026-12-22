"""Local ambiguity at a single flank. Counts and gap coordinates are immutable."""
from itertools import product
import unittest

from rnatr_scout._measure import boundary_review as br
from rnatr_scout._measure.repeat_structure import model, structure


LEFT = "AGGCCGCTTGGAGTGGCAGC"
RIGHT = "CAACAGCCGCCACCGCCGCC"
CAG19 = "CAG"*19


def score(gap, left=LEFT, right=RIGHT, strand="+", motif="CAG", arms=(LEFT, RIGHT)):
    read = left + gap + right
    a, b = len(left), len(left)+len(gap)
    if strand == "-":
        read, a, b = structure.rc(read), len(read)-b, len(read)-a
    fields = dict(gap_start=a, gap_end=b, edit_distance=model.align(gap, motif)[0],
                  motif_ref_forward=motif, interval_status="MEASURED", result="POINT")
    before = fields.copy()
    result = br.assess(read, {"strand":strand}, fields, arms)
    assert fields == before
    return result


class BoundaryReview(unittest.TestCase):
    def test_flank_substitution_mimics_insertion(self):
        for strand in "+-":
            out = score(CAG19+"A", right="C"+RIGHT[2:], strand=strand)
            self.assertEqual(out["structure_review"], "BOUNDARY_1BP")
            self.assertEqual(out["boundary_shift"], "RIGHT_IN")
            self.assertEqual((out["flank_edits_before"], out["flank_edits_after"]), ("1", "2"))
            self.assertEqual((out["total_edits_before"], out["total_edits_after"]), (2, "2"))

    def test_real_edge_insertion_is_also_ambiguous(self):
        for base in "ACTG":
            for gap, shift in ((base+CAG19, "LEFT_IN"), (CAG19+base, "RIGHT_IN")):
                out = score(gap)
                self.assertEqual(out, score(gap, strand="-"))
                self.assertEqual((out["structure_review"],out["boundary_shift"]), ("BOUNDARY_1BP",shift))
                self.assertEqual((out["flank_edits_before"],out["flank_edits_after"]), ("0","1"))

    def test_clean_internal_and_deleted_base(self):
        for gap in (CAG19, CAG19[:28]+"T"+CAG19[28:], CAG19[:28]+CAG19[29:]):
            self.assertEqual(score(gap)["structure_review"], "NO_FLAG")
        out = score(CAG19[1:], left=LEFT+"C")
        self.assertEqual(out["boundary_shift"], "LEFT_OUT")
        self.assertEqual(out, score(CAG19[1:], left=LEFT+"C", strand="-"))

    def test_above_threshold_and_missing_inputs(self):
        self.assertEqual(score(CAG19+"A", left="T"*20)["structure_review"], "SCORE_ONLY_1BP")
        self.assertEqual(score(CAG19+"A", arms=None)["structure_review"], "NOT_ASSESSED")
        self.assertEqual(score(CAG19+"A",right="N"+RIGHT[1:])["structure_review"], "NOT_ASSESSED")
        missing = br.assess(None, {}, {"interval_status":"NO_PRIMARY_INTERVAL"}, None)
        self.assertEqual(set(missing.values()), {"."})

    def test_no_forced_choice_between_edges(self):
        # Removing either end gives a perfect repeat.
        out = score("A"*7, motif="AA")
        self.assertEqual(out["boundary_shift"], "LEFT_IN,RIGHT_IN")
        self.assertEqual(out["total_edits_after"], "1,1")

    def test_substitution_only_certificate_against_full_alignment(self):
        for n in range(1,7):
            for seq in map("".join, product("AC",repeat=n)):
                for unit in ("AC", "CAA"):
                    cost = model.align(seq, unit)[0]
                    for alt in (seq[1:], seq[:-1], seq+"A", "C"+seq):
                        if not alt:
                            continue
                        dist, paths, truncated = model.align(alt, unit)
                        expected = dist == cost-1 and any("I" not in p and "D" not in p for p in paths)
                        if not truncated:
                            self.assertEqual(br._one_less(alt, unit, cost), expected)
