"""Exercise the extractor that the generic 11b runtime actually generates."""
from __future__ import annotations

import csv
import gzip
import json
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import pysam
except ImportError:
    pysam = None


ROOT = Path(__file__).resolve().parents[2]


class TestSoftclips(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)
        runtime = runpy.run_path(str(ROOT / "scripts/rnatr_core_generic_unit_v0.1.1.py"))
        manifest = ROOT / "config/core_runtime/v0.1.0/resource_manifest.json"
        components = json.loads(manifest.read_text())["components"]
        component = components["11b_target_assignment"]
        shell = self.work / "11b.sh"
        result = runtime["write_runtime_shell"](
            source=ROOT / component["relative_path"], destination=shell,
            paths_env=self.work / "paths.env", run_id="run", sample_id="sample",
            role="11b",
            assignment_validator=ROOT / components["assignment_validator_v031"]["relative_path"],
            candidate_fastq=self.work / "candidate.fq", window_fastq=self.work / "window.fq",
        )
        self.assertEqual(result["source_sha256"], component["sha256"])
        self.extractor = self.work / "extract.py"
        body = shell.read_text().split("""cat > "$EXTRACTOR" <<'PY'\n""", 1)[1]
        self.extractor.write_text(body.split("\nPY\n", 1)[0])

    def test_reject_invalid_mapped_cigar(self):
        # Test malformed tuples directly, before htslib can normalize them.
        code = self.extractor.read_text()
        namespace = {}
        exec(code[code.index("def terminal_softclips"):code.index("def non_splice_reference_blocks")], namespace)
        check = namespace["terminal_softclips"]
        for cigar in ([], [(4, 8)], [(0, 0)], [(9, 1), (0, 5)],
                      [(0, 1), (4, 3), (0, 1)], [(0, 2), (5, 3), (0, 2)]):
            with self.subTest(cigar=cigar), self.assertRaises(ValueError):
                check(cigar, 0)
        with self.assertRaises(ValueError):
            check([(0, 9)], 10)

    @unittest.skipIf(pysam is None, "requires pysam")
    def test_mixed_bam(self):
        bam = self.work / "test.bam"
        rows = [
            # FLAG, CIGAR, SEQ present, expected left and right S lengths
            (0, "2S12M3S", True, "2", "3"),
            (256, "2S12M3S", False, "2", "3"),
            (272, "6H2S5=1X1I3M6N2M3S7H", False, "2", "3"),
            (16, "6H2S5=1X1I3M6N2M3S7H", True, "2", "3"),
            (256, "12M", False, "0", "0"),
            (2048, "4H12M3S", False, "0", "3"),
            (4, None, True, ".", "."),
        ]
        header = {"SQ": [{"SN": "chr1", "LN": 2000}]}
        with pysam.AlignmentFile(str(bam), "wb", header=header) as out:
            for i, (flag, cigar, seq, _, _) in enumerate(rows):
                record = pysam.AlignedSegment()
                record.query_name = f"read_{i}"
                record.flag = flag
                if cigar:
                    record.reference_id = 0
                    record.reference_start = 30
                    record.cigarstring = cigar
                if seq:
                    record.query_sequence = "A" * (record.infer_query_length() or 12)
                out.write(record)
        table, blocks = self.work / "align.tsv.gz", self.work / "blocks.tsv"
        subprocess.run(
            [sys.executable, str(self.extractor), str(bam), "run", "sample",
             str(table), str(blocks), str(self.work / "qc.tsv"), "500", "20",
             str(len(rows)), str(len(rows))], check=True,
        )
        with gzip.open(table, "rt") as f:
            observed = list(csv.DictReader(f, delimiter="\t"))
        self.assertEqual(len(observed), len(rows))
        for actual, (_, _, _, left, right) in zip(observed, rows):
            self.assertEqual((actual["softclip_left_bp"], actual["softclip_right_bp"]), (left, right))
        self.assertEqual((observed[2]["hardclip_left_bp"], observed[2]["hardclip_right_bp"]), ("7", "6"))
        self.assertNotIn("SOFTCLIPPED", observed[4]["qc_flags"])
        self.assertEqual([int(line.split("\t")[-1]) for line in blocks.read_text().splitlines()],
                         [5, 5, 5, 5, 5, 5, 0, 3])
