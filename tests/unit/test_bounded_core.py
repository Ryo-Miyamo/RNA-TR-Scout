"""Bounded validation must agree with the frozen validator on the merged package."""
from pathlib import Path
import gzip
import runpy
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "config/evidence_schema/v0.4.2"
CORE = runpy.run_path(str(ROOT / "scripts/rnatr_core_generic_sharded_v0.1.2.py"))
CONFIG = {"components": {"validator_v042_package": {"path": str(SCHEMA / "rnatr_v042_validate_package.py")}}}


class BoundedValidation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.package = self.work / "merged"
        self.package.mkdir()
        self.rows = []
        self.completed = {}

    def build(self, duplicate=False):
        # Two locally valid units. A duplicate caller ID across units still
        # has distinct projection/merge keys and must fail the global check.
        for i in range(2):
            shard = f"shard_{i:03d}"
            unit = self.work / "units" / shard / "attempt_001/result"
            unit.mkdir(parents=True)
            self.rows.append(dict(shard=shard, primary_reads=1, fastq_reads=1,
                                  status="PASS_EXACT_ID_SET", bam_sha256="b", fastq_sha256="f"))
            call_id = "c0" if duplicate else f"c{i}"
            record = dict(evidence_id=f"e{i}", read_id=f"r{i}", projection_id=f"p{i}",
                          caller_record_id=call_id, best_caller_record_id=call_id,
                          best_projection_id=f"p{i}", caller_attempt_count=1, caller_called_count=0,
                          caller_error_count=0, repeat_event_count=0, repeat_call_count=0,
                          left_flank_uniqueness_status="NOT_ASSESSED",
                          right_flank_uniqueness_status="NOT_ASSESSED")
            for table in CORE["TABLE_ORDER"]:
                header = (SCHEMA / "templates" / (table + ".tsv")).read_text().strip().split("\t")
                body = []
                if table in ("read_evidence", "general_repeat_calls"):
                    body.append({k: record.get(k, ".") for k in header})
                CORE["write_tsv"](unit / (table + ".tsv"), body, header)
            CORE["atomic_write_json"](unit / "core_result_manifest.json",
                                      {"manifest_version": CORE["MANIFEST_VERSION"]})
            checked = CORE["validate_unit_result"](unit, CONFIG)
            self.completed[shard] = dict(shard=shard, output_root=str(unit), attempt=1, status="COMPLETE",
                                         input_bam_sha256="b", input_fastq_sha256="f", **checked)
        units, hashes = CORE["_validated_units"](self.work, self.rows, self.completed)
        self.merged = []
        for table in CORE["TABLE_ORDER"]:
            inputs = [p / (table + ".tsv") for p in units]
            self.merged.append(CORE["merge_table_plain"](table, inputs, self.package,
                                                         expected_sha256=hashes[table]))
        self.repackage()

    def repackage(self):
        records = []
        for table in CORE["TABLE_ORDER"]:
            plain = self.package / (table + ".tsv")
            compressed = self.package / (table + ".tsv.gz")
            compressed.write_bytes(gzip.compress(plain.read_bytes()))
            for f in [plain, compressed]:
                records.append(dict(artifact=f.name, table=table, rows=CORE["data_rows"](plain),
                                    bytes=f.stat().st_size, sha256=CORE["sha256_file"](f)))
        CORE["write_tsv"](self.package / "package_manifest.tsv", records, list(records[0]))

    def validate(self, **opts):
        return CORE["validate_merged_package"](self.package, self.work, CONFIG, self.rows,
                                               self.completed, **opts)

    def test_replay_and_manifest_drift(self):
        self.build()
        self.assertEqual(self.validate(), "rnatr_v042_validate_package.py")
        self.assertEqual(self.validate(force_bounded=True), CORE["BOUNDED_VALIDATOR"])
        for row in self.rows:
            row["primary_reads"] = row["fastq_reads"] = "50001"
        self.assertEqual(self.validate(merged=self.merged), CORE["BOUNDED_VALIDATOR"])
        calls = self.package / "general_repeat_calls.tsv"
        calls.write_bytes(calls.read_bytes().replace(b"\tr0\t", b"\tz0\t"))
        self.repackage()
        with self.assertRaisesRegex(CORE["ShardedRunError"], "differs from validated shard union"):
            self.validate()

    def test_duplicate_across_units_rejected(self):
        self.build(duplicate=True)
        with self.assertRaisesRegex(CORE["ShardedRunError"], "package validator failed"):
            self.validate()
        with self.assertRaisesRegex(RuntimeError, "duplicate general_repeat_calls caller_record_id"):
            self.validate(force_bounded=True, merged=self.merged)

    def test_changed_unit_rejected(self):
        self.build()
        calls = Path(self.completed["shard_001"]["output_root"]) / "general_repeat_calls.tsv"
        calls.write_bytes(calls.read_bytes().replace(b"\tr1\t", b"\tz1\t"))
        with self.assertRaisesRegex(CORE["ShardedRunError"], "stream differs"):
            self.validate(force_bounded=True)
