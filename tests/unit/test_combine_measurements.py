"""Two small independent measurement shards, with no external sample inputs."""
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from rnatr_scout import combine_measurements as cm, exact_screen, rawjoin
from rnatr_scout.finalize import digest


def _write(path, fields, rows=()):
    op = gzip.open if path.suffix == ".gz" else open
    with op(path, "wt", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fields, delimiter="\t", lineterminator="\n", restval=".")
        writer.writeheader()
        writer.writerows(rows)


class TestCombineMeasurements(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Load the isolated adapter's headers without changing application imports.
        schema = """
import sys, json
sys.path.insert(0, sys.argv[1])
import combine11 as c, discovery12 as d, merge11 as m, impact12 as i
print(json.dumps(dict(loci=c.HEADER, stats=c.STAT, discovery=d.FIELDS, trial=d.trial12.FIELDS,
                      impact=i.GROUP, detail=i.LOCAL, extras=m.NAMES)))
"""
        cls.fields = json.loads(subprocess.check_output(
            [sys.executable, "-I", "-B", "-c", schema, str(Path(cm.__file__).parent / "_measure")]))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.full, self.raw = self.root / "full", self.root / "raw.gz"

    def shard(self, name, n=30, sample="s", read=None):
        d = self.root / name
        d.mkdir()
        read = read or name
        seq = "CAG" * n
        fastq = d / "reads.fq"
        fastq.write_text("@" + read + "\n" + seq + "\n+\n" + "I" * len(seq) + "\n")
        exact_screen.direct(fastq, d)
        meta = dict(sample_id=sample, run_id="run", target_source="TRExplorer", target_region_id="site")
        ref = dict(meta, target_chrom="chr1", target_start=10, target_end=70, ref_exact_units=20,
                   catalog_role="OTHER", metric="LONGEST_EXACT_IN_GAP", motif_ref_forward="CAG")
        stats = dict.fromkeys(self.fields["stats"], 0)
        stats.update(observed=1, measured=1, supported=1, candidate_rows=1, standard=1, confirmed=1,
                     point=1, confirmed_point=1)
        native = dict(ref, **stats, point_max=n, confirmed_max=n)
        _write(d / "native_loci_LOCAL_ONLY.tsv", self.fields["loci"], [native])
        _write(d / "disease_loci_LOCAL_ONLY.tsv", self.fields["loci"])
        run = dict(meta, read_id=read, evidence_id=name, decision="STANDARD_SUPPORT", count_once=1,
                   flag_n=n, flag_bp=n*3, flag_read_unit="CAG", flag_runs="0-" + str(n*3),
                   flag_evidence="SUPPORTED_CALL", shared_read_span="NONE")
        _write(d / "long_repeats.tsv", self.fields["discovery"], [run])
        _write(d / "disease_trials_LOCAL_ONLY.tsv.gz", self.fields["trial"])
        _write(d / "support_changes_LOCAL_ONLY.tsv.gz", self.fields["detail"])
        impact = dict(target_source="TRExplorer", panel="GENERIC", motif_length_bin="3",
                      native_length_bin="30_59", measurement_class="POINT",
                      decision="STANDARD_SUPPORT", count_once=1, disease_decision="NO_DISEASE_PROFILE",
                      change="NO_DISEASE_PROFILE", rows=1)
        _write(d / "impact.tsv", self.fields["impact"] + ["rows"], [impact])
        for key in cm.DETAIL_COUNTS:
            extra = [dict(meta, read_id=read, evidence_id=name)] if key == "general_ends" else []
            _write(d / (key + "_LOCAL_ONLY.tsv.gz"), self.fields["extras"][key], extra)
        base = dict(reads=1, n_calls=1, n_eligible=1, views=dict(supported_rows=1))
        (d / "base.json").write_text(json.dumps(base))
        result = dict(measurement=base, counts=dict(supported_source=1),
                      discovery=dict(long_rows=1, long_native_STANDARD_SUPPORT=1, long_general=1,
                                     long_basis_SUPPORTED_CALL=1),
                      impact=dict(rows=1, generic_rows=1, original_counted=1),
                      reconciled={"native_" + k: v for k, v in stats.items()})
        report = dict(schema="rnatr-single-shard-1", measurement_engine="catalog-rc6", thresholds=[30, 90],
                      input_sha256=dict(fasta="a", fai="b", fastq=digest(fastq)), code_sha256="test",
                      files={k: digest(d / k) for k in cm.TABLES}, result=result)
        (d / "measurement.json").write_text(json.dumps(report))
        return d

    def test_two_shards(self):
        info = cm.combine([self.shard("one"), self.shard("two", 42)], self.full, self.raw)
        self.assertEqual(info["loci"]["native_loci"], 1)
        self.assertEqual(info["views"]["supported"], 2)
        self.assertEqual(info["views"]["disease_counted"], 0)
        self.assertEqual(info["raw"], dict(raw_tracts=2, raw_reads=2))
        with (self.full / "native_loci_LOCAL_ONLY.tsv").open() as f:
            row, = csv.DictReader(f, delimiter="\t")
            self.assertEqual((row["observed"], row["point_max"]), ("2", "42"))
        with (self.full / "long_repeats.tsv").open() as f:
            self.assertEqual([r["flag_n"] for r in csv.DictReader(f, delimiter="\t")], ["42", "30"])
        with gzip.open(self.full / "general_ends_LOCAL_ONLY.tsv.gz", "rt") as f:
            self.assertEqual([r["read_id"] for r in csv.DictReader(f, delimiter="\t")], ["one", "two"])
        out = self.root / "joined"
        self.assertEqual(rawjoin.build(self.raw, self.full / "long_repeats.tsv", out)["listed_all_flags"], 2)
        with gzip.open(out / "raw_repeats.tsv.gz", "rt") as f:
            rows = list(csv.DictReader(f, delimiter="\t"))
            self.assertEqual([r["shard"] for r in rows], ["0", "1"])
            self.assertTrue(all(r["primary"] == "NOT_ASSESSED" for r in rows))

    def test_mixed_sample(self):
        with self.assertRaisesRegex(ValueError, "shard source"):
            cm.combine([self.shard("one"), self.shard("two", sample="other")], self.full, self.raw)
        self.assertFalse(self.full.exists() or self.raw.exists())

    def test_reused_screen_identifier(self):
        with self.assertRaisesRegex(ValueError, "repeated screen read"):
            cm.combine([self.shard("one"), self.shard("two", n=32, read="one")], self.full, self.raw)
        self.assertFalse(self.full.exists() or self.raw.exists())

    def test_missing_unlisted_screen_row(self):
        shard = self.shard("one")
        _write(shard / cm.RAW, cm.RAW_FIELDS)
        with self.assertRaisesRegex(ValueError, "independent screen total"):
            cm.combine([shard], self.full, self.raw)
        self.assertFalse(self.full.exists() or self.raw.exists())

    def test_no_overwrite_or_input_changes(self):
        shard = self.shard("one")
        with self.assertRaisesRegex(ValueError, "duplicated input"):
            cm.combine([shard, shard], self.full, self.raw)
        with self.assertRaisesRegex(ValueError, "repeated input FASTQ"):
            cm.combine([shard, self.shard("two", read="one")], self.full, self.raw)
        (shard / "long_repeats.tsv").write_text("partial")
        with self.assertRaisesRegex(ValueError, "modified"):
            cm.combine([shard], self.full, self.raw)
        self.assertFalse(self.full.exists() or self.raw.exists())
        self.raw.write_bytes(b"previous")
        with self.assertRaises(FileExistsError):
            cm.combine([shard], self.full, self.raw)
        self.assertEqual(self.raw.read_bytes(), b"previous")
