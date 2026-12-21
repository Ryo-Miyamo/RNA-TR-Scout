import unittest

from rnasplice.cigar import parse_segment


def segment(cigar="8M100N8M", end=216, **fields):
    row = dict(ref_start="100", ref_end=str(end), cigar=cigar, sam_flag="0",
               strand="+", alignment_class="primary", mapq="20", qc_status="PASS",
               is_chimeric_candidate="false", sa_tag_present="false")
    row.update(fields)
    return row


class CigarTest(unittest.TestCase):
    def test_reference_direction_and_span(self):
        row = segment("3H2S4M4=100N8M1I2M1D10M15N10=4S6H", 254,
                      sam_flag="16", strand="-", splice_junction_count="2",
                      reference_span_bp="154", intron_bases="115", insertion_bases="1",
                      deletion_bases="1", aligned_query_bp="39", query_start="2",
                      query_end="41")
        self.assertEqual(parse_segment(row), ([
            dict(left0=108, right0=208, left_anchor=8, right_anchor=8, flags=[]),
            dict(left0=229, right0=244, left_anchor=10, right_anchor=10, flags=[]),
        ], []))

    def test_only_n_produces_junctions(self):
        self.assertEqual(parse_segment(segment("5M2I3M100D8M")), ([], []))
        self.assertEqual(parse_segment(segment("4M1P4M1X7M", 116)), ([], []))
        self.assertEqual(parse_segment(segment("1M", 1, ref_start="0")), ([], []))

    def test_anchor_flags_are_local(self):
        row = segment("9M1X4M50N1D10M50N8M", 233)
        j, flags = parse_segment(row)
        self.assertEqual(flags, [])
        self.assertEqual(j[0]["flags"], ["SHORT_LEFT_ANCHOR", "SHORT_RIGHT_ANCHOR"])
        self.assertEqual((j[0]["left_anchor"], j[0]["right_anchor"]), (4, 0))
        self.assertEqual(j[1]["flags"], [])
        self.assertEqual(parse_segment(row, min_anchor=4)[0][0]["flags"],
                         ["SHORT_RIGHT_ANCHOR"])
        j, _ = parse_segment(segment("8M1I100N2I8M"))
        self.assertEqual((j[0]["left_anchor"], j[0]["right_anchor"]), (0, 0))

    def test_qc_retains_flagged_evidence(self):
        j, flags = parse_segment(segment(
            sam_flag="2048", alignment_class="supplementary", mapq="19",
            sa_tag_present="true", is_chimeric_candidate="true", qc_status="WARN"))
        self.assertEqual(len(j), 1)
        self.assertCountEqual(flags, ["NON_PRIMARY", "LOW_MAPQ", "SA_TAG",
                                      "CHIMERIC", "UPSTREAM_QC"])
        self.assertEqual(parse_segment(segment(sam_flag=256, alignment_class="secondary",
                                               softclip_right_bp="-16"))[1], ["NON_PRIMARY"])
        self.assertEqual(parse_segment(segment(sam_flag=1536))[1], ["SAM_QC_FAIL", "DUPLICATE"])
        self.assertEqual(parse_segment(segment(), min_mapq=21)[1], ["LOW_MAPQ"])
        for q in (255, ".", None):
            self.assertEqual(parse_segment(segment(mapq=q))[1], ["MAPQ_UNKNOWN"])
        self.assertIn("INCOMPLETE_QC", parse_segment(segment(sa_tag_present="."))[1])

    def test_malformed_and_empty_blocks(self):
        for cigar in ("", None, "*", "116", "0M116M", "0116M", "116Mx",
                      "116M\n", "8M100Z8M", "8M100N1S8M", "8M100N1H8M",
                      "1S3H116M", "116M2H1S", "100N16M", "16M100N",
                      "8M20N80N8M", "8M10N2I1D89N8M", "116D", "116I", "1H"):
            with self.subTest(cigar=cigar), self.assertRaises(ValueError):
                parse_segment(segment(cigar))

    def test_inconsistent_spans_and_invalid_flags(self):
        for change in (dict(ref_start="-1"), dict(ref_start="."), dict(ref_end="217"),
                       dict(query_start="4", query_end="21"), dict(aligned_query_bp="15"),
                       dict(splice_junction_count="0"), dict(intron_bases=101),
                       dict(reference_span_bp=216), dict(insertion_bases=1),
                       dict(deletion_bases="1"), dict(sa_tag_present="invalid"),
                       dict(mapq="256"), dict(sam_flag="4"), dict(sam_flag="256"),
                       dict(sam_flag="16"), dict(strand="-"), dict(alignment_class="bogus")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                parse_segment(segment(**change))
        for arg in (dict(min_anchor=0), dict(min_mapq=-1), dict(min_mapq=255)):
            with self.subTest(arg=arg), self.assertRaises(ValueError):
                parse_segment(segment(), **arg)


if __name__ == "__main__":
    unittest.main()
