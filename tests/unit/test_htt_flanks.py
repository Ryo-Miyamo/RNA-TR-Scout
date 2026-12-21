"""Tests of the historical marker comparator, outside the installed caller."""
import unittest

if __package__:
    from .htt_marker_oracle import assess
else:
    from htt_marker_oracle import assess


UP = "CCCTCAAGTCCTTC"
DOWN = "CAACAGCCGCCACC"


def rc(seq):
    return seq.translate(str.maketrans("ACGT", "TGCA"))[::-1]


def read(middle):
    return "ATGA" + UP + middle + DOWN + "TT"


class TestFlanks(unittest.TestCase):
    def count(self, s, strand="+", p=18, q=21):
        record = assess(s, strand, p, q)
        self.assertEqual(record["flank_status"], "EXACT_PAIR")
        return record

    def missing(self, status, s, strand="+", p=18, q=21):
        record = assess(s, strand, p, q)
        self.assertEqual(set(record), set(assess(read("CAG" * 38), "+", 18, 21)))
        self.assertEqual(record.pop("flank_status"), status)
        self.assertTrue(all(value is None for value in record.values()))

    def test_excludes_downstream_caa_cag_in_both_orientations(self):
        s = read("CAG" * 38)
        expected = dict(flank_status="EXACT_PAIR", flank_start=18, flank_end=132,
                        flank_span_bp=114, flank_longest_units=38, flank_total_units=38,
                        flank_pure=1)
        self.assertEqual(self.count(s), expected)
        self.assertEqual(self.count(rc(s), "-"), {**expected, "flank_start": 16,
                                                   "flank_end": 130})

    def test_interruption_and_projection_overlapping_only_shorter_run(self):
        s = read("CAG" * 20 + "CAT" + "CAG" * 40)
        r = self.count(s)
        self.assertEqual((r["flank_span_bp"], r["flank_longest_units"],
                          r["flank_total_units"], r["flank_pure"]), (183, 40, 60, 0))
        self.assertEqual(self.count(rc(s), "-")["flank_longest_units"], 40)

    def test_partial_and_shifted_triplets(self):
        r = self.count(read("CAG" * 3 + "A" + "CAG" * 3 + "CA"))
        self.assertEqual((r["flank_longest_units"], r["flank_total_units"],
                          r["flank_pure"]), (3, 6, 0))
        self.assertEqual(self.count(read("T" * 8))["flank_total_units"], 0)

    def test_rejects_missing_or_alternate_anchor(self):
        self.missing("NO_EXACT_PAIR", UP + "CAG" * 10)
        self.missing("NO_EXACT_PAIR", UP + "CAG" * 10 + "CAG" + DOWN[3:])
        self.missing("NO_EXACT_PAIR", "A" + UP[1:] + "CAG" * 10 + DOWN)
        self.missing("UNCERTAIN_BASES", read("CAGNCAG"))
        self.missing("EMPTY_INTERVAL", read(""))

    def test_projection_and_strand(self):
        s = read("CAG" * 2)
        self.missing("STRAND_CONFLICT", s, "-")
        self.missing("INVALID_PROJECTION", s, "+", -1, 6)
        self.missing("INVALID_PROJECTION", s, "+", 18, 18)
        self.missing("INVALID_PROJECTION", s, "+", 18, len(s) + 1)
        self.missing("INVALID_PROJECTION", s, "?")
        self.missing("NO_PROJECTION_OVERLAP", s, "+", 0, 18)
        self.missing("NO_PROJECTION_OVERLAP", s, "+", 24, 25)
        self.assertEqual(self.count(s, "+", 23, 24)["flank_longest_units"], 2)

    def test_competing_exact_and_approximate_sites(self):
        s = read("CAG" * 40)
        self.missing("MULTIPLE_PAIRS", s + s)
        self.missing("MULTIPLE_PAIRS", s + rc(s))
        other = "AG" + UP[2:] + "CAG" * 20 + DOWN[:-2] + "TT"
        self.missing("COMPETING_SITE", s + rc(other))
        self.missing("COMPETING_SITE", s + "A" * 1001 + other)

    def test_guard(self):
        self.assertEqual(self.count(read("T" * 1000))["flank_span_bp"], 1000)
        self.missing("NO_EXACT_PAIR", read("T" * 1001))


if __name__ == "__main__":
    unittest.main()
