"""Exercise the command parser, strict joins and outputs on synthetic HTT rows."""
import csv
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import demo
import splice


def rows(path):
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt", encoding="utf-8",
                                                      newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


class PipelineTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name) / "input"
        self.out = Path(temp.name) / "output"
        demo.build(self.source)
        self.report = self.source / "report"
        self.files = {k: self.source / f"{k}.tsv.gz" for k in ("calls", "projection", "alignment")}
        self.measured = self.report / "disease_measurements.tsv.gz"

    def execute(self, *options, archive=False):
        argv = (["--archive-measurements", str(self.measured)]
                if archive else ["--report", str(self.report)])
        for key, path in self.files.items():
            argv += ["--" + key, str(path)]
        return splice.run(splice.parser().parse_args(argv + ["--out", str(self.out), *options]))

    def rewrite(self, key, edit):
        path = self.measured if key == "measurements" else self.files[key]
        data = rows(path)
        edit(data)
        path.unlink()
        demo._write_table(path, data)

    def reject(self, message, archive=True):
        with self.assertRaisesRegex(ValueError, message):
            self.execute(archive=archive)
        self.assertFalse(self.out.exists())

    def test_counts_and_comparable_paths(self):
        qc = self.execute()
        self.assertEqual(qc["source"], "SYNTHETIC")
        self.assertEqual(qc["distinct_reads"], 6)
        self.assertEqual(qc["active_targets"], 1)
        self.assertEqual(qc["pairs"]["with_pass_link"], 5)
        self.assertEqual(qc["pairs"]["with_pass_skip"], 2)
        self.assertEqual(qc["pairs"]["with_pass_new_site"], 1)
        self.assertEqual((qc["events"]["N"], qc["events"]["pass"]), (9, 8))
        panel = rows(self.out / "panel.tsv")
        self.assertEqual(len(panel), 80)
        self.assertEqual(sum(int(r["read_target_pairs"]) for r in panel), 6)
        self.assertEqual(sum(int(r["numeric_qc_pass"]) for r in panel), 5)
        for filename in ("reads.tsv.gz", "junctions.tsv.gz", "candidate_links.tsv"):
            row = rows(self.out / filename)[0]
            self.assertFalse(any(k.startswith("disease_") for k in row))
            self.assertEqual(row["specified_decision"], "PASS_STANDARD")
            self.assertEqual(row["specified_motif_tx"], "CAG")
            self.assertTrue(row["specified_repeat_count"].isdigit())
        reads = {r["read_id"]: r for r in rows(self.out / "reads.tsv.gz")}
        self.assertEqual(reads["SYNTHETIC_03"]["strict_skip"], "E1>E3")
        self.assertEqual(reads["SYNTHETIC_04"]["strict_skip"], "E2>E4")
        self.assertEqual(reads["SYNTHETIC_05"]["junction_path"], "E1>I1")
        low = reads["SYNTHETIC_06"]
        self.assertIn("LOW_MAPQ", low["pair_flags"])
        self.assertEqual((low["specified_repeat_count"], low["analysis_n"], low["n_pass"]), ("33", ".", "0"))
        comp = {(r["donor_exon"], r["acceptor_exon"], r["analysis_n"]): r
                for r in rows(self.out / "skip_by_repeat.tsv")}
        both = comp["1", "3", "42"]
        self.assertEqual((both["skipped"], both["reference_path"], both["two_path_total"]),
                         ("1", "1", "2"))
        self.assertEqual(comp["2", "4", "42"]["other_or_incomplete"], "2")
        self.assertNotIn(("1", "3", "33"), comp)

    def test_stricter_anchor_breaks_incomplete_reference_path(self):
        self.execute("--min-anchor", "100")
        links = rows(self.out / "junctions.tsv.gz")
        e2 = [x for x in links if x["read_id"] == "SYNTHETIC_02"]
        self.assertEqual([x["junction_flags"] for x in e2],
                         ["SHORT_RIGHT_ANCHOR", "SHORT_LEFT_ANCHOR"])
        comp = [r for r in rows(self.out / "skip_by_repeat.tsv") if r["analysis_n"] == "42"]
        self.assertEqual(len(comp), 1)
        self.assertEqual((comp[0]["skipped"], comp[0]["reference_path"],
                          comp[0]["other_or_incomplete"]), ("1", "0", "1"))

    def test_unspliced_and_repeat_intersecting_gap_retained(self):
        plain = demo._rows(1, 20, (), 60)
        gap = demo._rows(2, 42, (), 60)
        # Keep query length and recorded repeat coordinates. Force the
        # alignment to skip the entire catalog interval [3074876, 3074933).
        length = gap["projection"]["read_length_bp"]
        gap["alignment"].update(cigar=f"196M57N{length - 196}M", splice_junction_count=1,
                                intron_bases=57, insertion_bases=0,
                                reference_span_bp=length + 57,
                                ref_end=demo.E1[0] + length + 57)
        for name in ("projection", "alignment"):
            def edit(data):
                data[:2] = [plain[name], gap[name]]
            self.rewrite(name, edit)
        qc = self.execute(archive=True)
        self.assertEqual(qc["source"], "UNVERIFIED_ARCHIVE")
        self.assertEqual(qc["pairs"]["no_N"], 1)
        self.assertEqual(qc["pairs"]["repeat_intersects_N"], 1)
        by_id = {r["read_id"]: r for r in rows(self.out / "reads.tsv.gz")}
        self.assertEqual(by_id["SYNTHETIC_01"]["n_junctions"], "0")
        held = by_id["SYNTHETIC_02"]
        self.assertIn("TARGET_INTERSECTS_N", held["pair_flags"])
        self.assertEqual((held["analysis_n"], held["n_pass"]), (".", "0"))

    def test_missing_selected_link_same_read_wrong_sample(self):
        self.rewrite("alignment", lambda data: data[0].update(sample_id="OTHER"))
        self.reject("missing .*links on alignment_id")

    def test_duplicated_projection(self):
        self.rewrite("projection", lambda data: data.append(data[0]))
        self.reject("Ambiguous join on projection_id")

    def test_inconsistent_measurement_even_in_archive(self):
        self.rewrite("measurements", lambda data: data[0].update(disease_n="21"))
        self.reject("Invalid repeat count for a QC pass")

    def test_target_id_conflict(self):
        self.rewrite("calls", lambda data: data[0].update(target_region_id="SCA2_ATXN2"))
        self.reject("Target ID mismatch")

    def test_qc_rejects_changed_inputs(self):
        self.rewrite("calls", lambda data: data.reverse())
        self.reject("calls differs from QC", archive=False)
        self.rewrite("measurements", lambda data: data.reverse())
        self.reject("Measurement file differs from QC", archive=False)

    def test_current_short_flank_measurement(self):
        measured = self.report / "specified_motif_measurements.tsv.gz"
        data = [{("specified_repeat_count" if k == "disease_n" else k.replace("disease_", "specified_")):
                 ("PASS_SHORT" if v == "STANDARD_SUPPORT" else v) for k,v in row.items()}
                for row in rows(self.measured)]
        digest = demo._write_table(measured, data)
        path = self.report / "QC.json"
        qc = json.loads(path.read_bytes())
        qc["files"] = {measured.name: dict(sha256=digest, bytes=measured.stat().st_size)}
        qc["source"]["inputs"] = [qc["source"]["inputs"]]
        path.write_text(json.dumps(qc))
        self.execute()
        read = rows(self.out / "reads.tsv.gz")[0]
        self.assertEqual(read["specified_decision"], "PASS_SHORT")
        self.assertEqual(read["analysis_n"], data[0]["specified_repeat_count"])

    def test_legacy_lower_bound_stays_excluded(self):
        self.rewrite("measurements", lambda data: data[0].update(measurement_class="LOWER_BOUND"))
        qc = self.execute(archive=True)
        read = rows(self.out / "reads.tsv.gz")[0]
        self.assertEqual(read["specified_class"], read["measurement_class"])
        self.assertEqual(read["specified_basis"], "LEGACY_MEASUREMENT_CLASS")
        self.assertEqual(read["analysis_n"], ".")
        self.assertEqual(qc["pairs"]["observed_point"], 4)
        self.assertEqual(qc["pairs"]["with_pass_link"], 4)

    def test_incomplete_report(self):
        qc = self.report / "QC.json"
        data = json.loads(qc.read_text(encoding="utf-8"))
        data["complete"] = False
        qc.write_text(json.dumps(data), encoding="utf-8")
        self.reject("completed one-shard report", archive=False)

    def test_existing_output_is_untouched(self):
        self.out.mkdir()
        keep = self.out / "QC.json"
        keep.write_bytes(b"prior run")
        with self.assertRaisesRegex(ValueError, "new --out"):
            self.execute()
        self.assertEqual(keep.read_bytes(), b"prior run")
        with self.assertRaises(FileExistsError):
            demo.build(self.source)


    def test_same_donor_and_private_outputs(self):
        self.execute()
        sites = rows(self.out / "partners_by_repeat.tsv")
        self.assertTrue(all(x['shared_end']=='donor0' for x in sites))
        counts = {x['analysis_n']:(x['unregistered_site'],x['reference_junction'],
                                    x['other_pass_junctions'],x['same_end_total']) for x in sites}
        self.assertEqual(counts['42'],('0','1','1','2'))
        self.assertEqual(counts['24'],('1','0','0','1'))
        self.assertNotIn('33',counts)
        cand = rows(self.out / "candidate_links.tsv")
        self.assertEqual(len(cand),4)
        self.assertEqual(sum(int(r['pass_joint']) for r in cand),3)
        html = (self.out / 'review.html').read_text(encoding='utf-8')
        self.assertIn('Synthetic demo',html)
        self.assertNotIn('SYNTHETIC_01',html)

    def test_summary_identical_on_rerun(self):
        self.execute()
        prev=json.loads((self.out/'QC.json').read_text())
        self.out = self.out.parent / 'another'
        self.execute()
        self.assertEqual(prev, json.loads((self.out/'QC.json').read_text()))


if __name__ == "__main__":
    unittest.main()
