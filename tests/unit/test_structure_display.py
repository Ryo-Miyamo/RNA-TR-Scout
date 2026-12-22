"""Literal sequence display must not depend on the strand of a FASTQ read."""
import csv
from pathlib import Path
import unittest

from rnatr_scout._measure.repeat_structure import structure as st


class TranscriptDisplay(unittest.TestCase):
    def test_every_annotated_panel_motif_both_read_strands(self):
        panel = Path(st.__file__).resolve().parents[1] / "catalog" / "catalog80.tsv"
        with panel.open(encoding="utf-8") as f:
            for item in csv.DictReader(f, delimiter="\t"):
                unit = item["unit"]
                for strand in ("+", "-"):
                    with self.subTest(locus=item["id"], strand=strand):
                        raw_unit = unit if strand == "+" else st.rc(unit)
                        meta, _ = next(st.examples())
                        n = 3 * len(unit)
                        meta.update(primary_id=item["id"], gene=item["gene"], strand=strand,
                                    specified_motif=unit, specified_read_unit=raw_unit,
                                    specified_runs=f"0-{n}", specified_repeat_count="3",
                                    gap_end=str(n), gap_bp=str(n))
                        row, _, _ = st.analyze(meta, raw_unit * 3)
                        if set(unit) - set("ACGT"):
                            self.assertEqual(row["interval_status"], "UNSPECIFIED_MOTIF")
                            self.assertFalse(set(st.EXTRA) & row.keys())
                            continue
                        if item["strand"] not in ("+", "-"):
                            self.assertFalse(set(st.TX) & row.keys())
                            self.assertEqual(row["unit_counts"], unit + "=3")
                            continue
                        self.assertEqual(row["tx_strand"], item["strand"])
                        self.assertEqual(row["specified_motif_tx"], item["motif_tx"])
                        self.assertEqual(row["observed_structure_tx"], f"({item['motif_tx']})3")
                        self.assertEqual(row["unit_counts_tx"], item["motif_tx"] + "=3")

    def test_negative_gene_order_words_and_residuals(self):
        # Reference-forward A-(CTG)2-TTG-ATG-(CTG)3-GG
        seq = "A" + "CTG"*2 + "TTGATG" + "CTG"*3 + "GG"
        for strand, raw, runs, unit in (("+", seq, "13-22", "CTG"),
                                        ("-", st.rc(seq), "2-11", "CAG")):
            meta, _ = next(st.examples())
            meta.update(primary_id="SCA2_ATXN2", gene="ATXN2", strand=strand,
                        specified_motif="CTG", specified_read_unit=unit,
                        specified_runs=runs, specified_repeat_count="3",
                        gap_end=str(len(seq)), gap_bp=str(len(seq)))
            row, _, _ = st.analyze(meta, raw)
            self.assertEqual(row["observed_structure_tx"], "{CC}-(CAG)3-CAT-CAA-(CAG)2-{T}")
            self.assertEqual(row["residual_fragments_tx"], "CC,T")
            self.assertEqual(row["unit_counts_tx"], "CAG=5,CAA=1,CAT=1")
            self.assertEqual(row["unit_counts"], "CTG=5,ATG=1,TTG=1")
            self.assertEqual((row["remainder_bp"], row["unphased_bp"]), (3, 0))

    def test_no_double_count_or_guessed_partial_word(self):
        meta, _ = next(st.examples())
        meta.update(gap_end="13", gap_bp="13", specified_repeat_count="2", specified_runs="7-13")
        row, _, _ = st.analyze(meta, "CAGCAATCAGCAG")
        self.assertEqual(row["observed_structure_tx"], "CAG-{CAAT}-(CAG)2")
        self.assertEqual(row["unit_counts_tx"], "CAG=3")
        self.assertEqual((row["partial_bp"], row["remainder_bp"], row["unphased_bp"]), (4, 1, 3))
        row, _, _ = st.analyze(*list(st.examples())[1])
        self.assertEqual(row["unit_counts_tx"], "CAG=99,CAA=1")
        self.assertEqual((row["longest_exact"], row["template_copies_min"],
                          row["template_copies_max"]), (50, 100, 100))

    def test_missing_gap_unknown_strand_and_overlap(self):
        meta, seq = next(st.examples())
        meta.update(primary_id="UNKNOWN")
        row, _, _ = st.analyze(meta, seq)
        self.assertFalse(set(st.TX) & row.keys())
        self.assertEqual(row["unit_counts"], "CAG=100")
        row, _, _ = st.analyze(meta, None)
        self.assertFalse(set(st.EXTRA) & row.keys())
        meta.update(specified_motif="AA", specified_read_unit="AA", gap_end="3",
                    gap_bp="3", specified_repeat_count="1", specified_runs="0-2;1-3")
        row, _, _ = st.analyze(meta, "AAA")
        self.assertEqual(row["overlap"], 1)
        self.assertNotIn("unit_counts", row)
        self.assertNotIn("remainder_bp", row)
