"""Verify correspondence, empty panels, and digest checks for integrated reports."""
from contextlib import ExitStack
import csv
import gzip
import json
from pathlib import Path
import tempfile
import unittest

from rnatr_scout import structure_report as report
from rnatr_scout._measure.repeat_structure import structure as st
from rnatr_scout.finalize import digest


class Integration(unittest.TestCase):
    def setup_report(self, include=True, mismatch=False):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        result = root / "report"
        result.mkdir()
        slots = [root/"shard_000", root/"shard_001"]
        primary = result / st.inputs.MEASUREMENTS
        with gzip.open(primary, "wt", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, st.inputs.META, delimiter="\t", extrasaction="ignore")
            writer.writeheader()
            for i, slot in enumerate(slots):
                shard = slot/"measurements"
                shard.mkdir(parents=True)
                with ExitStack() as stack:
                    table = st.Tables(stack, shard, shard=True)
                    if include and i == 1:
                        meta, seq = list(st.examples())[1]
                        meta.update(specified_count_once="1", specified_decision="PASS_STANDARD",
                                    measurement_class="LOWER_BOUND")
                        entry = {k.replace("specified_", "disease_"):v for k, v in meta.items()}
                        entry.update(disease_n="50", disease_decision="STANDARD_SUPPORT")
                        flank = dict(meta, target_region_id=meta["primary_id"], target_source="STRchive")
                        table.primary(seq, flank, entry)
                        if mismatch:
                            meta["read_id"] = "wrong"
                        writer.writerow(meta)
                manifest = {"result": {"structure": table.summary()},
                            "files": {p.name: digest(p) for p in shard.glob("*.gz")}}
                (shard/"measurement.json").write_text(json.dumps(manifest))
        stats = dict(views=dict(specified=int(include)), files={primary.name: dict(sha256=digest(primary))})
        report.merge(slots, result, stats)
        return result, stats

    def test_digest_and_structure(self):
        root, stats = self.setup_report()
        report.verify(root, stats)
        self.assertEqual(stats["structure"]["models"], {"UNIQUE": 1})
        with (root/"structure/read_structure.tsv").open() as f:
            row, = csv.DictReader(f, delimiter="\t")
        self.assertEqual((row["CAG"],row["CAA"],row["longest_exact"]), ("99","1","50"))
        path = root / "structure/model_paths.tsv.gz"
        path.write_bytes(b"damaged")
        with self.assertRaisesRegex(ValueError, "structure file"):
            report.verify(root, stats)

    def test_no_panel_rows(self):
        root, stats = self.setup_report(include=False)
        report.verify(root, stats)
        self.assertEqual(set(stats["structure"]["rows"].values()), {0})

    def test_cross_read_mismatch(self):
        with self.assertRaisesRegex(ValueError, "specified-motif"):
            self.setup_report(mismatch=True)
