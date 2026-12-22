"""Exercise the main counter without the optional review table."""
from types import SimpleNamespace
import unittest

from rnatr_scout._measure import consensus as c
from rnatr_scout._measure.catalog.disease_arms import load
from rnatr_scout._measure.core7 import flank_core as fc

LEFT, RIGHT = load()["HD_HTT"]


class DefaultConsensus(unittest.TestCase):
    def test_twenty_bases_are_sufficient(self):
        r = dict(raw_unit="CAG", projected_target_read_start=20, projected_target_read_end=77,
                 raw_tract_start=20, raw_tract_end=77, screen_runs="20-77", projected_runs="20-77")
        seq = LEFT[-20:] + "CAG"*19 + RIGHT[:20]
        long, short, tag, opposite = fc.pair_test(seq, r, LEFT[-20:], RIGHT[:20])
        self.assertEqual((long["pair_status"], tag, opposite), ("BLOCK_SHORT", "SHORT_ONLY", 0))
        self.assertEqual((short["run_units"], short["run_positions"]), (19, "20-77"))

    def evaluate(self, reverse=False, duplicate=False, rival=False, **extra):
        seq = LEFT + "CAG"*19 + "T" + RIGHT[1:]
        if reverse:
            seq = c.cr.rc(seq)
        row = dict(evidence_id="a", strand="-" if reverse else "+", raw_unit="CTG" if reverse else "CAG",
                   target_chrom="chr4", target_start=3074876, target_end=3074933,
                   projected_target_read_start=100, projected_target_read_end=157,
                   decision="UNRESOLVED", gap_start=".", support="UNRESOLVED",
                   short_pair_status="WIDE_OK_AMBIGUOUS", std_pair_status="BLOCK_SHORT",
                   terminal_side="NONE", block_geometry="SUFFICIENT", sizing_status="CONTEXT_LIMITED_LOWER_BOUND",
                   catalog_role="OTHER", catalog_motif_used="true", review_reasons=".", opposite_pair="0",
                   screen_runs="100-157", projected_runs="100-157", run_positions=".", review_run_positions=".")
        row.update(extra)
        rec = dict(evidence_id="a", motif_ref_forward="CAG", runs=".", result="UNRESOLVED",
                   longest_exact=".", gap_start=".", gap_end=".", gap_bp=".", observed_structure=".", point_count_once=0)
        geo = SimpleNamespace(check=lambda r, s: "CLEAR", contains_gap=lambda r: True)
        engine = SimpleNamespace(veto=lambda *args: "NONE")
        rows, records = [row], [rec]
        if rival:
            rows.append(dict(row, evidence_id="b"))
            records.append(dict(rec, evidence_id="b"))
        c.finalize_read(seq, rows, records, {}, lambda *args: (LEFT[-20:], RIGHT[:20]),
                        geo, engine, [duplicate]*len(rows))
        return rec

    def test_both_strands_preserve_interval_uncertainty(self):
        for reverse in [False, True]:
            r = self.evaluate(reverse=reverse)
            self.assertEqual((r["count_status"], r["accepted_count_once"]), ("COUNT_ONLY", 1))
            self.assertEqual((r["accepted_count"], r["accepted_runs"]), (19, "100-157"))
            self.assertEqual((r["gap_start"], r["gap_end"], r["gap_bp"], r["observed_structure"],
                              r["point_count_once"]), (".", ".", ".", ".", 0))
            self.assertGreater(r["candidate_pairs"], 1)

    def test_blocked_or_competing_measurements_are_not_promoted(self):
        for reason, values in [
            ("CENSORED_OR_UNKNOWN", {"sizing_status": "RIGHT_CENSORED"}),
            ("INSUFFICIENT_BLOCK", {"terminal_side": "LEFT"}),
            ("SCREEN_DISAGREEMENT", {"screen_runs": "97-154"}),
            ("SAME_READ_CONFLICT", {"duplicate": True}),
            ("COMPETING_RUN", {"rival": True}),
            ("PRIOR_WARNING", {"opposite_pair": "1"}),
            ("NO_BOUNDARY_TIE", {"short_pair_status": "WIDE_ONE_WEAK"}),
        ]:
            with self.subTest(reason=reason):
                r = self.evaluate(**values)
                self.assertEqual((r["accepted_count_once"], r["accepted_count"], r["consensus_check"]),
                                 (0, ".", reason))

    def test_one_sided_count_only_still_needs_all_endpoint_checks(self):
        for label in sorted(c.boundaries.ONE_SIDED):
            for reverse in (True, False):
                row = self.evaluate(reverse=reverse, sizing_status=label)
                self.assertEqual((row["count_status"], row["accepted_count"], row["gap_bp"]),
                                 ("COUNT_ONLY", 19, "."))
                for patch in (dict(rival=True), dict(duplicate=True), dict(screen_runs="97-154"),
                              dict(projected_runs="97-154"), dict(terminal_side="UPSTREAM")):
                    result = self.evaluate(reverse=reverse, sizing_status=label, **patch)
                    self.assertEqual(result["accepted_count_once"], 0)

    def test_same_count_different_positions_abstains(self):
        self.assertEqual(c.review20.consensus("CAGCAGTTTCAGCAG", "CAG", 0, 15, [0, 9], [15]),
                         ("DIFFERENT_RUNS", None))
