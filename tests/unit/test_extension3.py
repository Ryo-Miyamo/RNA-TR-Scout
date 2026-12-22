"""The projected-extension diagnostic cannot edit or promote a measurement."""
from copy import deepcopy
from types import SimpleNamespace
import unittest

from rnatr_scout._measure import extension3 as ext


def example(cigar="40M12I18M", motif="CAG", projected=(20, 38), copies=10, reverse=False):
    seq = "T" * 20 + motif * copies + "T" * 20
    x, y = projected
    if reverse:
        seq, motif = (s.translate(str.maketrans("ACGT", "TGCA"))[::-1] for s in (seq, motif))
        x, y = len(seq)-y, len(seq)-x
    identity = dict(sample_id="S", run_id="R", read_id="one", strand="-" if reverse else "+")
    row = dict(**identity, projection_id="pr", target_source="test", target_region_id="region",
               target_chrom="ref", target_start="100", target_end="118",
               best_alignment_class="primary", best_mapq="60",
               projected_target_read_start=str(x), projected_target_read_end=str(y),
               decision="UNRESOLVED", count_once="0", gap_start=".", gap_end=".")
    p = dict(row, read_length_bp=str(len(seq)), best_alignment_id="al",
             selected_block_start="80", selected_block_end="138")
    a = dict(**identity, alignment_id="al", alignment_class="primary", mapq="60",
             chrom="ref", ref_start="80", ref_end="138", sam_flag="16" if reverse else "0",
             cigar=cigar, is_chimeric_candidate="false", sa_tag_present="false")
    return seq, motif, row, p, a


class ProjectedExtensionTest(unittest.TestCase):
    def check(self, data, status, reason):
        before = deepcopy(data)
        value = ext.evaluate(*data)
        self.assertEqual(before, data)
        self.assertEqual(tuple(value), ext.FIELDS)
        self.assertEqual((value["extension_status"], value["extension_reason"]), (status, reason))
        self.assertEqual(value["extension_count_once"], 0)
        self.assertNotIn("gap_start", value)
        if status != "CANDIDATE":
            self.assertEqual((value["candidate_start"], value["candidate_end"]), (".", "."))
        return value

    def test_reverse_raw_coordinates_and_partial_unit(self):
        for reverse in (False, True):
            for cigar, projection, left, right in [
                ("40M12I18M", (20, 38), 0, 12),
                ("19M10I1M2I38M", (30, 50), 10, 0),
                ("40M11I1M1I17M", (20, 38), 0, 12),
            ]:
                args = example(cigar, projected=projection, reverse=reverse)
                result = self.check(args, "CANDIDATE", "EXACT_CONTINUATION")
                self.assertEqual((result["candidate_start"], result["candidate_end"]), (20, 50))
                observed = result["left_insertion_bp"], result["right_insertion_bp"]
                self.assertEqual(observed, (right, left) if reverse else (left, right))

    def test_other_units_and_both_sides(self):
        for unit, copies in (("AG", 15), ("GATC", 8), ("AAAAG", 7), ("TTAGGG", 6)):
            extra = copies * len(unit) - 18
            args = example(f"40M{extra}I18M", unit, copies=copies)
            out = self.check(args, "CANDIDATE", "EXACT_CONTINUATION")
            self.assertEqual(out["candidate_start"], 20)
        data = example("19M9I21M12I18M", projected=(29, 47), copies=13)
        out = self.check(data, "CANDIDATE", "EXACT_CONTINUATION")
        self.assertEqual((out["candidate_start"], out["candidate_end"]), (20, 59))
        seq = data[0]
        self.check((seq[:52]+"T"+seq[53:], *data[1:]), "UNSUPPORTED", "NO_EXACT_CONTINUATION")

    def test_boundary_insertion_is_already_projected(self):
        for cigar in ("20M12I38M", "38M12I20M"):
            self.check(example(cigar, projected=(20, 50)), "NO_INSERTION", "NO_NEARBY_INSERTION")
        self.check(example("42M12I16M"), "NO_INSERTION", "NO_NEARBY_INSERTION")
        self.check(example("40M6I18M", copies=8), "UNSUPPORTED", "SHORT_INSERTION")

    def test_repeat_continuing_past_cigar_limit_is_explicit(self):
        seq, *other = example()
        out = self.check((seq[:50]+"CAGCAG"+seq[56:], *other), "CANDIDATE", "CONTINUES_BEYOND_LIMIT")
        self.assertEqual(out["candidate_end"], 50)
        self.check((seq[:44]+"N"+seq[45:], *other), "UNDETERMINED", "UNCERTAIN_BASES")
        self.check((seq, "AGC", *other[1:]), "UNSUPPORTED", "NO_EXACT_CONTINUATION")

    def test_alignment_and_splice_exclusions(self):
        for cigar, reason in [("1S39M12I18M", "CLIPPED_OR_PADDED"), ("40M12I17M1H", "CLIPPED_OR_PADDED"),
                              ("39M1D1I12I18M", "LOCAL_DELETION"), ("30M1N10M12I18M", "SPLICE_EDGE")]:
            self.check(example(cigar), "UNSUPPORTED", reason)
        data = example("10M17N30M12I18M")
        data[-1]["ref_start"] = "63"
        data[-2]["selected_block_start"] = "90"
        self.check(data, "CANDIDATE", "EXACT_CONTINUATION")
        data[-1]["sa_tag_present"] = "true"
        self.check(data, "UNSUPPORTED", "ALIGNMENT_QUALITY")

    def test_required_metadata_and_joins(self):
        seq, unit, row, p, a = example()
        self.check((seq, unit, row, p, None), "UNDETERMINED", "INCOMPLETE_INPUT")
        for changes, reason in [(dict(cigar="."), "INVALID_CIGAR"), (dict(cigar="40M12I18M!"), "INVALID_CIGAR"),
                                (dict(cigar="40M12I17M"), "INVALID_GEOMETRY"),
                                (dict(sam_flag="16"), "INVALID_GEOMETRY"),
                                (dict(read_id="two"), "ALIGNMENT_MISMATCH")]:
            self.check((seq, unit, row, p, dict(a, **changes)), "UNDETERMINED", reason)
        self.check(example(projected=(20, 39)), "UNDETERMINED", "PROJECTION_MISMATCH")
        g = SimpleNamespace(projections={"pr": p}, alignments={"one":{"al": a}})
        self.assertEqual(ext.assess(seq, unit, row, g), ext.evaluate(seq, unit, row, p, a))
        g.alignments["one"]["other"] = dict(a, alignment_class="supplementary")
        self.assertEqual(ext.assess(seq, unit, row, g)["extension_reason"], "MULTIPLE_ALIGNMENTS")
        self.assertEqual(ext.assess(seq, unit, row, None)["extension_status"], "UNDETERMINED")
