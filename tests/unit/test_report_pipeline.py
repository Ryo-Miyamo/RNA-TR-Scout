"""Check the interface between saved core runs and the optional report."""
import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from rnatr_scout import cli, report_pipeline as rp


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, dict):
        data = json.dumps(data).encode()
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


class TestReportPipeline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.work = self.root / "work/core"
        self.state = self.work / "state"
        final = put(self.root / "final/core_result_manifest.json", {})
        put(self.state / "final.json", dict(core_result_manifest_sha256=final))
        partitions = put(self.work / "partitions/partition_manifest.tsv", b"partition\n")
        put(self.state / "run.json", dict(shards=2, run_id="r", sample_id="s",
                                          partition_manifest_sha256=partitions))
        self.expected = []
        for i in range(2):
            name = f"shard_{i:03d}"
            fq = self.work / "partitions" / name / "source_reads.fastq.gz"
            fq_hash = put(fq, gzip.compress(f"@read{i} comment\nAC\n+\nII\n".encode()))
            base = self.work / "units" / name
            ok = base / "attempt_002"
            manifest = put(ok / "result/core_result_manifest.json", {})
            table = ok / "result/general_repeat_calls.tsv"
            calls = put(table, b"run_id\tsample_id\tread_id\nr\ts\tread%d\n" % i)
            put(base / "attempt_003/result/general_repeat_calls.tsv", b"invalid\n")
            put(self.state / (name + ".json"),
                dict(shard=name, status="COMPLETE", validator_status="PASS", attempt=2,
                     input_fastq_sha256=fq_hash, core_result_manifest_sha256=manifest,
                     output_root=str(ok / "result"),
                     tables=[dict(table="general_repeat_calls", rows=1, sha256=calls)]))
            data = ok / "work/project/results"
            pr = data / "11_projection/r/v0.3.3/read_target_projection.v0.3.3.tsv.gz"
            aln = data / "11_assignment/r/alignment_segments.tsv.gz"
            for p in (pr, aln):
                put(p, gzip.compress(b"header\n"))
            self.expected.append(rp.Inputs(fq, table, pr, aln))

    def test_only_recorded_successful_attempts(self):
        self.assertEqual(rp.core_inputs(self.root), self.expected)
        self.assertEqual(rp._unique_reads(self.expected, self.root / "ids.sqlite"), [1, 1])

    def test_changed_table_rejected(self):
        put(self.expected[1].calls, b"run_id\tsample_id\tread_id\nr\ts\tother\n")
        with self.assertRaises(ValueError):
            rp.core_inputs(self.root)

    def test_changed_attempt_rejected(self):
        state = self.state / "shard_000.json"
        record = json.loads(state.read_bytes())
        record["attempt"] = 3
        put(state, record)
        with self.assertRaises(ValueError):
            rp.core_inputs(self.root)

    def test_duplicate_read_across_shards_rejected_even_if_comments_differ(self):
        put(self.expected[1].fastq, gzip.compress(b"@read0 new\nAG\n+\nII\n"))
        with self.assertRaisesRegex(ValueError, "Duplicate read ID"):
            rp._unique_reads(self.expected, self.root / "ids.sqlite")

    def test_run_report_opt_in(self):
        parser = cli.build_parser()
        args = "run --fastq reads.fastq --sample-id x --output-dir results".split()
        self.assertFalse(parser.parse_args(args).with_report)
        opts = parser.parse_args(args + ["--with-report", "--output-mode", "full", "--report-jobs", "8"])
        self.assertTrue(opts.with_report)
        self.assertEqual((opts.output_mode, opts.report_jobs), ("full", 8))

    def test_post_run_report_command(self):
        opts = cli.build_parser().parse_args("report --core-dir existing --out report --resume".split())
        self.assertEqual((opts.core_dir, opts.out), (Path("existing"), Path("report")))
        self.assertEqual(opts.output_mode, "compact")
        self.assertTrue(opts.resume)


if __name__ == "__main__":
    unittest.main()
