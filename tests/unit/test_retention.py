import csv
import gzip
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from rnatr_scout import retention as rt


class TestReadRetention(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.out = self.root / "keep"
        self.shard = self.root / "shard_007"
        self.shard.mkdir()
        self.p = self.root / "projection.gz"
        self.a = self.root / "alignment.gz"
        self.f = self.shard / rt.FLANKS
        base = dict(sample_id="sample-x", run_id="run-x", read_id="private-r1", strand="-",
                    target_source="source", target_region_id="region", best_alignment_class="supplementary",
                    best_mapq="40", projection_id="p1")
        self.measure = dict(base, evidence_id="e1", count_once="0", run_units=".", decision="UNRESOLVED")
        self.projection = dict(base, best_alignment_id="a1")
        self.align = dict(run_id="run-x", sample_id="sample-x", read_id="private-r1", alignment_id="a1",
                          alignment_class="supplementary", segment_index="1", strand="-", mapq="40",
                          cigar="20H4M500N3M", chrom="chr1", ref_start="1000", ref_end="1507",
                          sam_flag="2064", seq=".")
        self._write(self.a, [dict(self.align, alignment_id="a0", alignment_class="primary",
                                  segment_index="0", sam_flag="16"), self.align,
                             dict(self.align, alignment_id="a2", alignment_class="secondary",
                                  segment_index="2", sam_flag="272"),
                             dict(self.align, alignment_id="a3", read_id="unmapped-r2", strand=".",
                                  alignment_class="unmapped", sam_flag="4", cigar=".", mapq=".")])
        self._write(self.p, [self.projection, dict(self.projection, projection_id="p2")])
        self._write(self.f, [self.measure])

    def _write(self, path, rows):
        with gzip.open(path, "wt", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter="\t")
            w.writeheader()
            w.writerows(rows)

    def _bind(self):
        def digest(path):
            return hashlib.sha256(path.read_bytes()).hexdigest()
        data = dict(files={rt.FLANKS: digest(self.f)},
                    input_sha256=dict(alignment=digest(self.a), projection=digest(self.p)))
        (self.shard / "measurement.json").write_text(json.dumps(data))

    def _keep(self, audit=False):
        return rt.retain(self.shard, self.p, self.a, self.out, index=7, audit=audit)

    def test_independent_copies_and_join(self):
        self._bind()
        manifest = self._keep()
        self.assertEqual(manifest["index"], 7)
        self.assertEqual(manifest["binding"], "MEASUREMENT_SHA256")
        self.assertNotIn("private-r1", json.dumps(manifest))
        self.assertEqual(rt.verify(self.out), manifest)
        for src, name in [(self.a, rt.ALIGNMENT), (self.p, rt.PROJECTION), (self.f, rt.FLANKS)]:
            copy = self.out / name
            self.assertFalse(copy.samefile(src))
            self.assertEqual(copy.read_bytes(), src.read_bytes())
        self.a.unlink()
        detail = rt.verify(self.out, audit=True)["audit"]
        self.assertEqual((detail["alignments"], detail["projections"], detail["measurements"]), (4, 2, 1))
        self.assertEqual(detail["measured_reads_with_multiple_alignments"], 1)
        self.assertEqual(detail["measurement_alignment_classes"], dict(supplementary=1))
        self.assertEqual(set(detail["alignment_classes"]), {"primary", "secondary", "supplementary", "unmapped"})
        self.assertEqual(rt.verify(self.out), manifest)

    def test_changed_source_rejected(self):
        self._bind()
        self._write(self.p, [self.projection])
        with self.assertRaisesRegex(ValueError, "measurement input mismatch"):
            self._keep()
        self.assertFalse(self.out.exists())

    def test_duplicate_and_broken_keys(self):
        for path, rows, error in [
            (self.a, [self.align, self.align], "duplicate alignment key"),
            (self.a, [dict(self.align, sample_id="other")], "selected alignment"),
            (self.p, [self.projection, self.projection], "duplicate projection key"),
            (self.p, [dict(self.projection, best_alignment_id="absent")], "selected alignment"),
            (self.f, [dict(self.measure, read_id="other")], "projection"),
            (self.f, [dict(self.measure, projection_id="p2", strand="+")], "projection"),
            (self.f, [self.measure, self.measure], "duplicate measurement key"),
        ]:
            with self.subTest(error=error):
                original = path.read_bytes()
                self._write(path, rows)
                with self.assertRaisesRegex(ValueError, error):
                    self._keep(audit=True)
                self.assertFalse(self.out.exists())
                path.write_bytes(original)

    def test_reject_changed_copy_and_never_overwrite(self):
        self._keep(audit=True)
        with self.assertRaises(FileExistsError):
            self._keep()
        with (self.out / rt.PROJECTION).open("ab") as f:
            f.write(b"corrupt")
        with self.assertRaisesRegex(ValueError, "file mismatch"):
            rt.verify(self.out)

    def test_missing_columns(self):
        self._write(self.p, [{"read_id": "private-r1"}])
        with self.assertRaisesRegex(ValueError, "columns"):
            self._keep()
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
