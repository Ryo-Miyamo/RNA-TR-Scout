"""Position relative to the catalog interval follows gene, not read, strand."""
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from rnasplice import analyze as an
from rnasplice.report import render


class Model:
    def __init__(self, strand):
        self.catalog = {"T": dict(gene="GENE", transcript="R", motif_tx="CAG",
                                  strand=strand, start0="120", end0="130", chrom="chr1")}

    def exons(self, target):
        return [(100, 110), (120, 130), (140, 150)]

    def annotate(self, target, chrom, left0, right0):
        return dict(donor0=str(left0), acceptor0=str(right0), donor_label="E1",
                    acceptor_label="I1", skipped_exons=".", reference_event="OTHER",
                    annotation="OUTSIDE" if left0 == 150 else "KNOWN")


def example(model, cigar="10M10N10M10N10M", quality=60):
    width = sum(map(int, re.findall(r"(\d+)[MN]", cigar)))
    m = dict.fromkeys(an.BASE + an.MEAS, ".")
    m.update(primary_id="T", gene="GENE", specified_count_once="1", attribution="SUPPORTED_OBSERVED",
             measurement_class="POINT", specified_repeat_count="3", _spans=[(10, 19)])
    p = dict(projection_id="P", read_length_bp=width - 10*cigar.count("N"),
             target_start="120", target_end="130")
    a = dict(alignment_id="A", alignment_class="primary", chrom="chr1", ref_start=100,
             ref_end=100+width, mapq=quality, sam_flag=0, strand="+", cigar=cigar,
             sa_tag_present="false", is_chimeric_candidate="false", qc_status="PASS")
    return an.record(m, p, a, model, 8, 20)


class DirectionTest(unittest.TestCase):
    def test_boundaries_and_gene_strand(self):
        for strand, left, right in [("+", "UPSTREAM", "DOWNSTREAM"),
                                     ("-", "DOWNSTREAM", "UPSTREAM"),
                                     (".", "UNKNOWN", "UNKNOWN")]:
            cat = Model(strand).catalog["T"]
            self.assertEqual(an.repeat_side(cat, 110, 120), left)
            self.assertEqual(an.repeat_side(cat, 130, 140), right)
            for bounds in [(110, 121), (129, 141), (120, 130), (100, 140)]:
                self.assertEqual(an.repeat_side(cat, *bounds), "OVERLAP")

    def test_qc_and_partition(self):
        for strand in ("+", "-"):
            model = Model(strand)
            summary = an.Summary(model)
            for cigar, expected, quality in [
                ("10M10N10M10N10M", "BOTH", 60),
                ("5M10N15M10N10M", "DOWNSTREAM_ONLY" if strand == "+" else "UPSTREAM_ONLY", 60),
                ("10M10N15M10N5M", "UPSTREAM_ONLY" if strand == "+" else "DOWNSTREAM_ONLY", 60),
                ("10M10N10M10N10M", ".", 5),
            ]:
                read, links = example(model, cigar, quality)
                self.assertEqual(read["junction_sides"], "UPSTREAM;DOWNSTREAM")
                self.assertEqual(read["pass_side"], expected)
                self.assertEqual([j["repeat_side"] for j in links], ["UPSTREAM", "DOWNSTREAM"])
                summary.add(read, links)
            panel = dict(zip(an.PANEL, next(summary.panel())))
            self.assertEqual([panel[k] for k in an.COUNTS[-3:]], [1, 1, 1])
            self.assertEqual(panel["with_pass_link"], 3)

    def test_outside_gene_retained_on_read_only(self):
        read, links = example(Model("+"), "10M10N30M10N10M")
        self.assertEqual(links[-1]["annotation"], "OUTSIDE")
        self.assertEqual("NOT_IN_GENE_MODEL", links[-1]["junction_flags"])
        self.assertEqual(read["junction_sides"], "UPSTREAM;DOWNSTREAM")
        self.assertEqual(read["pass_side"], "UPSTREAM_ONLY")

    def test_retained_report_modes(self):
        model = Model("+")
        summary = an.Summary(model)
        summary.add(*example(model))
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "review.html"
            for mode in ("RC2_LINKS", "RETAINED_LINKS"):
                qc = dict(source=mode, min_anchor=8, min_mapq=20, version="0.2.0",
                          upstream_scope="RESEARCH_TEST_ONLY: HG002 targeted 1,596-read",
                          pairs=summary.totals["T"])
                render(path, qc, list(summary.panel()), [], [], [])
                html = path.read_text(encoding="utf-8")
                self.assertNotIn("HG002", html)
                self.assertIn("Upstream only", html)
                self.assertIn("Downstream only", html)
                self.assertIn('data-id="T"><td>GENE</td><td>1</td><td>0</td><td>0</td><td>1</td>', html)


if __name__ == "__main__":
    unittest.main()
