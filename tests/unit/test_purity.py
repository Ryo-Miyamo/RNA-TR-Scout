"""Independent checks of the dev9 columns on panel and general records."""
from unittest import TestCase

from rnatr_scout._measure import boundaries, consensus
from rnatr_scout._measure.repeat_structure import structure as st


class TestPurity(TestCase):
    def test_observed_and_global_fractions(self):
        expected = [(1, 1), (99/100, 299/300), (98/100, 298/300),
                    (300/301, 300/301), (95/100, 295/300), (15/17, 17/18)]
        for (meta, seq), (coverage, identity) in zip(st.examples(), expected):
            with self.subTest(meta["read_id"]):
                meta["caller_purity"] = "0.798"
                row, _, _ = st.analyze(meta, seq)
                self.assertEqual(row["caller_purity"], "0.798")
                self.assertEqual(row["gap_motif_purity"], coverage)
                self.assertEqual([row[k] for k in st.PURITY[2:]], [identity]*3)
                for strand in "+-":
                    raw = seq if strand == "+" else st.rc(seq)
                    unit = "CAG" if strand == "+" else "CTG"
                    runs = meta["specified_runs"]
                    if strand == "-":
                        x, y = map(int, runs.split("-"))
                        runs = f"{len(seq)-y}-{len(seq)-x}"
                    r = dict(meta, catalog_role="OTHER", raw_unit=unit, strand=strand,
                             run_units=meta["specified_repeat_count"], run_positions=runs)
                    general = boundaries._structure(raw, r, "CAG")
                    self.assertEqual([general[k] for k in st.PURITY[1:]], [row[k] for k in st.PURITY[1:]])

    def test_missing_or_unreadable_interval(self):
        meta, raw = next(st.examples())
        meta["caller_purity"] = "0.77"
        for seq in (None, "N"+raw[1:]):
            row, _, _ = st.analyze(meta, seq)
            self.assertEqual(row["caller_purity"], "0.77")
            self.assertTrue(all(row.get(k, ".") == "." for k in st.PURITY[1:]))
        del meta["caller_purity"]
        self.assertEqual(st.analyze(meta, raw)[0]["caller_purity"], ".")

    def test_disagreement_and_overlap(self):
        obs = st.gap_metrics(dict(overlap=0, main_copies=0), 3, 3, 2, 0, 1)
        self.assertEqual(obs["gap_base_identity"], ".")
        self.assertEqual((obs["gap_base_identity_min"], obs["gap_base_identity_max"]), (1/3, 1/2))
        self.assertEqual(obs["gap_motif_purity"], 0)
        self.assertNotIn("gap_motif_purity", st.gap_metrics(dict(overlap=1), 5, 2, 1, 0, 1))

    def test_headers_append_only(self):
        self.assertEqual(tuple(consensus.TABLE_FIELDS[76:]), st.PURITY)
        self.assertEqual(st.COLUMNS["read_structure"][55:], st.PURITY)
