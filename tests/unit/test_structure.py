"""Checks for observed blocks, model ambiguity and raw coordinates."""
import csv
import tempfile
from pathlib import Path
import unittest

from rnatr_scout._measure.repeat_structure import structure as st


class Structure(unittest.TestCase):
    def test_worked_examples(self):
        expected = [
            (100, 0, 0, 0, 0, 0, 100, "(CAG)100"),
            (99, 1, 0, 0, 0, 0, 50, "(CAG)49-CAA-(CAG)50"),
            (98, 1, 1, 0, 0, 0, 60, "(CAG)60-CAA-(CAG)20-CAT-(CAG)18"),
            (100, 0, 0, 0, 1, 0, 55, "(CAG)55-[+A]-(CAG)45"),
            (95, 0, 0, 5, 0, 0, 95, "(CAG)95-(CCG)5"),
            (5, 0, 0, 0, 0, 1, 3, "(CAG)3-CA[-G]-(CAG)2")]
        for (m, s), want in zip(st.examples(), expected):
            r, blocks, models = st.analyze(m, s)
            self.assertEqual(tuple(r[k] for k in
                "CAG CAA CAT CCG insertion_bp deletion_bp longest_exact model_structure".split()), want)
            self.assertEqual(len(models), 1)
            rebuilt = "".join(t*n if kind=="MAIN" else t for kind, a, b, t, n in blocks)
            self.assertEqual(rebuilt, s)

    def test_same_count_ambiguous_position(self):
        row, _, paths = st.analyze(*list(st.examples())[-1])
        self.assertEqual((row["optimal_paths"], row["insertion_bp"], row["insertion_events"]), (2, 1, 1))
        self.assertNotIn("model_structure", row)
        self.assertEqual({events[0][1] for _, _, events in paths}, {5, 6})

    def test_reverse_strand(self):
        m, s = list(st.examples())[1]
        m.update(gap_start="120", gap_end="420", strand="-", specified_read_unit="CTG",
                 specified_runs="120-270")
        result, blocks, paths = st.analyze(m, st.rc(s))
        self.assertEqual(result["observed_structure"], "(CAG)49-CAA-(CAG)50")
        self.assertEqual(st.coords(m, *blocks[1][1:3]), (270, 273))
        self.assertEqual(st.coords(m, *paths[0][2][0][1:3]), (270, 271))

    def test_ambiguous_totals_and_cap(self):
        m, _ = next(st.examples())
        m.update(specified_repeat_count="0", specified_runs=".", gap_bp="3", gap_end="3")
        row, _, choices = st.analyze(m, "TTT")
        self.assertEqual(row["alignment"], "MULTIPLE")
        self.assertEqual(row["insertion_bp"], ".")
        m.update(gap_bp="12", gap_end="12")
        row, _, choices = st.analyze(m, "T"*12)
        self.assertEqual(row["alignment"], "TRUNCATED")
        self.assertNotIn("deletion_bp", row)

    def test_overlap_missing_and_invalid(self):
        m, _ = next(st.examples())
        m.update(specified_repeat_count="1", specified_runs="0-3;2-5", gap_bp="5", gap_end="5",
                 specified_read_unit="ATA", specified_motif="ATA")
        r, _, _ = st.analyze(m, "ATATA")
        self.assertEqual(r["overlap"], 1)
        self.assertNotIn("main_copies", r)
        self.assertEqual(st.analyze(m, "NTATA")[0]["interval_status"], "UNCERTAIN_BASES")
        self.assertEqual(st.analyze(m, None)[0]["interval_status"], "NO_PRIMARY_INTERVAL")
        m["specified_runs"] = "0-3"
        with self.assertRaisesRegex(ValueError, "positions"):
            st.analyze(m, "ATATA")

    def test_output_and_atomicity(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)/"output"
            st.write_tables(st.examples(), target, {"kind":"test"})
            with (target/"read_structure.tsv").open() as f:
                rows = list(csv.DictReader(f, delimiter="\t"))
            self.assertEqual(rows[6]["model_structure"], ".")
            with self.assertRaises(FileExistsError):
                st.write_tables(st.examples(), target, {})
            def broken():
                yield next(st.examples())
                raise ValueError("invalid")
            failed = target.with_name("failed")
            with self.assertRaisesRegex(ValueError, "invalid"):
                st.write_tables(broken(), failed, {})
            self.assertFalse(failed.exists())
