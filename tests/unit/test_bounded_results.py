"""Small direct checks for independent endpoint proof and unified output."""
import unittest
from types import SimpleNamespace

from rnatr_scout._measure import boundaries as b
from rnatr_scout._measure.geometry9 import Geometry


def example(n=100):
    seq = "T"*30 + "CAG"*n + "CAA" + "CCG"*39
    end = str(30+3*n)
    r = dict.fromkeys(b.IDENTITY + b.RAW + b.BOUNDS, ".")
    r.update(read_id="r", strand="+", target_source="TRExplorer", target_region_id="t",
             sizing_status="CONTEXT_LIMITED_LOWER_BOUND", catalog_role="OTHER",
             block_geometry="SUFFICIENT", projected_target_read_start="30", projected_target_read_end=end,
             raw_tract_start="30", raw_tract_end=str(int(end)+94), gap_start="30", gap_end=end,
             gap_bp=str(3*n), raw_unit="CAG", run_units=str(n), run_positions="30-"+end,
             support="SHORT_ONLY", short_pair_status="PAIRED", short_wide_start="30",
             short_narrow_start="30", short_wide_end=end, short_narrow_end=end, opposite_pair="0",
             decision="SHORT_SUPPORT", count_once="1", terminal_side="NONE", needs_position_review="0",
             compound_status="SINGLE_MOTIF", unresolved_reason=".", review_reasons=".")
    d = dict(disease_decision="SHORT_SUPPORT", disease_count_once="1", disease_reasons=".",
             placement="CLEAR", run_check="BOTH_ENDS_SEEN", geometry="CLEAR",
             attribution="SUPPORTED_OBSERVED", disease_read_unit="CAG", disease_n=str(n),
             closed_n=str(n), supported_observed_n=str(n), disease_runs=r["run_positions"])
    g = SimpleNamespace(check=lambda row,seq:"CLEAR", contains_gap=lambda row:True)
    native = dict(closed_n=n, closed_status="BOTH_ENDS_SEEN")
    return seq,r,d,g,native


class BoundedTests(unittest.TestCase):
    def test_keep_raw_recalculate_general(self):
        s,r,d,g,n = example()
        ans = b.observation(s,r,g,n)
        self.assertEqual((ans["caller_bp"],ans["caller_right_extra_bp"]), (394,94))
        self.assertEqual((ans["observed_structure"],ans["gap_bp"],ans["result"]), ("(CAG)100","300","POINT"))
        self.assertEqual((ans["mismatch_bp"],ans["deletion_bp"],ans["insertion_bp"]), (0,0,0))
        self.assertEqual(b.specified(s,r,d,g),("POINT","FLANK_BOUNDED"))
        self.assertEqual(r["sizing_status"], "CONTEXT_LIMITED_LOWER_BOUND")
        self.assertEqual(ans["extension_count_once"], 0)
        self.assertEqual(set(ans), set(b.FIELDS))

    def test_holds(self):
        s,r,d,g,n = example()
        for patch in (dict(sizing_status="LOWER_BOUND_UNKNOWN_GEOMETRY"),dict(terminal_side="UPSTREAM"),
                      dict(short_wide_end="329"),dict(opposite_pair="1"),dict(support="BOTH")):
            self.assertEqual(b.specified(s,dict(r,**patch),d,g)[0],"HELD")
            self.assertEqual(b.observation(s,dict(r,**patch),g,n)["point_count_once"],0)
        for patch in (dict(geometry="CHIMERIC"),dict(placement="ENDS_DIFFER"),dict(disease_count_once="0"),
                      dict(attribution="HELD"),dict(run_check="EXTENSION_CHANGED")):
            self.assertEqual(b.specified(s,r,dict(d,**patch),g)[0],"HELD")
        self.assertEqual(b.observation(s,dict(r,catalog_role="COVERS"),g,n)["result"],"HELD")
        self.assertEqual(b.observation(s,r,g,n,conflict=True)["result"],"HELD")
        g.contains_gap=lambda r:False
        self.assertEqual(b.specified(s,r,d,g)[0],"HELD")

    def test_one_sided_verified_run_in_both_metrics(self):
        seq, row, panel, geo, native = example(19)
        for label in sorted(b.ONE_SIDED):
            with self.subTest(label=label):
                r = dict(row, sizing_status=label)
                self.assertEqual(b.specified(seq, r, panel, geo), ("POINT", "FLANK_BOUNDED"))
                out = b.observation(seq, r, geo, native)
                self.assertEqual((out["result"], out["longest_exact"], out["runs"]), ("POINT", "19", "30-87"))
                self.assertEqual((out["sizing_status"], r["sizing_status"]), (label, label))

    def test_one_sided_cannot_override_other_holds(self):
        seq, r, panel, geo, native = example(19)
        r["sizing_status"] = "LOWER_BOUND_LEFT_CENSORED"
        for patch in (dict(block_geometry="TERMINAL"), dict(terminal_side="DOWNSTREAM"),
                      dict(short_pair_status="WEAK"), dict(opposite_pair="1"), dict(short_narrow_end="86"),
                      dict(sizing_status="LOWER_BOUND_BOTH_CENSORED"), dict(sizing_status="LOW_CONFIDENCE"),
                      dict(projected_target_read_start="87", projected_target_read_end="90")):
            row = dict(r, **patch)
            self.assertEqual(b.specified(seq, row, panel, geo)[0], "HELD")
            self.assertEqual(b.observation(seq, row, geo, native)["point_count_once"], 0)
        for patch in (dict(geometry="CHIMERIC"), dict(placement="REPLAY_FAILED"),
                      dict(run_check="READ_EDGE"), dict(attribution="HELD")):
            self.assertEqual(b.specified(seq, r, dict(panel, **patch), geo)[0], "HELD")
        self.assertEqual(b.observation(seq, r, geo, native, conflict=True)["result"], "HELD")
        for data, why in ((seq[:106], "SHORT_READ_CONTEXT"), (seq[:10]+"N"+seq[11:], "UNCERTAIN_FLANK"),
                          (seq[:87]+"CAG"+seq[90:], "STILL_EXTENDS")):
            self.assertEqual(b.specified(data, r, panel, geo), ("HELD", why))
        geo.contains_gap = lambda r: False
        self.assertEqual(b.specified(seq, r, panel, geo), ("HELD", "OUTSIDE_ALIGNED_BLOCK"))

    def test_read_context_limits(self):
        seq = "C"*20 + "CAG"*2 + "A"*20
        r = dict(sizing_status="LOWER_BOUND_RIGHT_CENSORED", block_geometry="SUFFICIENT", terminal_side="NONE")
        self.assertEqual(b.flank_context(seq, r, 20, 26), "CLEAR")
        for a, e in ((19, 26), (20, 27)):
            self.assertEqual(b.flank_context(seq, r, a, e), "SHORT_READ_CONTEXT")

    def test_tied_count_preserved(self):
        s,r,d,g,n = example(7)
        s = s[:39]+"CAA"+s[42:]
        r.update(run_units="3", run_positions="30-39;42-51", decision="REVIEW",
                 review_reasons="TIED",count_once="0")
        row = b.observation(s,r,g)
        self.assertEqual((row["longest_exact"],row["position_status"],row["point_count_once"]),("3","MULTIPLE",0))
        self.assertEqual((row["main_copies"],row["observed_structure"],row["mismatch_bp"]),(6,"(CAG)3-CAA-(CAG)3",1))

    def test_query_block(self):
        geo = Geometry(".",[])
        geo.projections["p"] = dict(best_alignment_id="a",selected_block_start="150",selected_block_end="170",
                                    read_length_bp="43")
        a = dict(cigar="5S10M40N20M8S",ref_start="100",strand="+",sam_flag="0")
        geo.alignments["r"]["a"]=a
        row=dict(read_id="r",projection_id="p",gap_start=15,gap_end=35)
        self.assertTrue(geo.contains_gap(row))
        for left,right in ((14,35),(15,36)):
            self.assertFalse(geo.contains_gap(dict(row,gap_start=left,gap_end=right)))
        a.update(strand="-",sam_flag="16")
        self.assertTrue(geo.contains_gap(dict(row,gap_start=8,gap_end=28)))
        self.assertFalse(geo.contains_gap(row))
