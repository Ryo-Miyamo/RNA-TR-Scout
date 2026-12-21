"""Compare CIGAR-side S lengths and proximity classes in 11b and 11d3."""
from __future__ import annotations

import csv
import gzip
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

try:
    import pysam
except ImportError:
    pysam = None


ROOT = Path(__file__).resolve().parents[2]


def write_rows(path, rows):
    with gzip.open(path, "wt", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)


def read_rows(path):
    with gzip.open(path, "rt") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


@unittest.skipIf(pysam is None, "requires pysam")
class TestProjectionClips(unittest.TestCase):
    def run_stage(self, role, component, heredoc, *args):
        runtime = runpy.run_path(str(ROOT / "scripts/rnatr_core_generic_unit_v0.1.1.py"))
        manifest = ROOT / "config/core_runtime/v0.1.0/resource_manifest.json"
        components = json.loads(manifest.read_text())["components"]
        shell = self.work / f"{role}.sh"
        result = runtime["write_runtime_shell"](
            source=ROOT / components[component]["relative_path"], destination=shell,
            paths_env=self.work / "paths.env", run_id="run", sample_id="sample",
            role=role,
            assignment_validator=ROOT / components["assignment_validator_v031"]["relative_path"],
            candidate_fastq=self.work / "candidate.fq", window_fastq=self.work / "window.fq",
        )
        self.assertEqual(result["source_sha256"], components[component]["sha256"])
        script = self.work / f"{role}.py"
        body = shell.read_text().split(f"""cat > "${heredoc}" <<'PY'\n""", 1)[1]
        script.write_text(body.split("\nPY\n", 1)[0])
        subprocess.run([sys.executable, str(script), *map(str, args)], check=True)

    def test_softclips_next_to_hardclips(self):
        with tempfile.TemporaryDirectory() as directory:
            self.work = Path(directory)
            self.check_projections()

    def check_projections(self):
        # FLAG, CIGAR, CIGAR-left and CIGAR-right S lengths.
        cases = [
            (2048, "5H3S40M7S9H", 3, 7),
            (2064, "5H3S40M7S9H", 3, 7),
            (256, "5H3S40M9H", 3, 0),
            (272, "5H40M7S9H", 0, 7),
            (2048, "5H40M9H", 0, 0),
            (16, "3S40M7S", 3, 7),
        ]
        bam, fq = self.work / "reads.bam", self.work / "candidate.fq"
        header = {"SQ": [{"SN": "chr1", "LN": 500}]}
        with pysam.AlignmentFile(str(bam), "wb", header=header) as out, fq.open("w") as fastq:
            for i, (flag, cigar, _, _) in enumerate(cases):
                record = pysam.AlignedSegment()
                record.query_name = f"read{i}"
                record.reference_id = 0
                record.reference_start = 100
                record.mapping_quality = 50
                record.flag = flag
                record.cigarstring = cigar
                if not record.is_secondary:
                    record.query_sequence = ("T" if record.is_reverse else "A") * record.infer_query_length()
                n = record.infer_read_length()
                fastq.write(f"@read{i}\n{'A' * n}\n+\n{'I' * n}\n")
                out.write(record)

        segments = self.work / "align.gz"
        self.run_stage("11b", "11b_target_assignment", "EXTRACTOR",
                       bam, "run", "sample", segments, self.work / "blocks", self.work / "qc_b",
                       500, 20, len(cases), len(cases))
        targets = [
            dict(target_source="test", target_region_id=side, chrom="chr1", start=start,
                 end=start + 6, region_type="test", analysis_mode="test", representative_locus_id=side)
            for side, start in [("LEFT", 94), ("RIGHT", 140), ("MID", 114)]
        ]
        candidates = []
        for segment in read_rows(segments):
            for rank, target in enumerate(targets, 1):
                inside = target["target_region_id"] == "MID"
                candidates.append(dict(
                    **target, read_id=segment["read_id"], best_alignment_id=segment["alignment_id"],
                    assignment_rank=rank, read_candidate_target_count=len(targets),
                    candidate_basis="test", target_overlap_bp=6 if inside else 0, target_distance_bp=0,
                ))
        catalog, rows = self.work / "targets.gz", self.work / "candidates.gz"
        write_rows(catalog, targets)
        write_rows(rows, candidates)
        result = self.work / "projection.gz"
        self.run_stage("11d3", "11d3_raw_projection", "PROJECTOR",
                       bam, rows, catalog, fq, result, self.work / "window.gz", self.work / "qc_d",
                       "run", "sample", 5, 20, 8, 20, len(candidates), len(cases))
        projections = read_rows(result)
        self.assertEqual(len(projections), len(candidates))
        for row in projections:
            flag, cigar, left, right = cases[int(row["read_id"][4:])]
            side = row["target_region_id"]
            with self.subTest(cigar=cigar, flag=flag, side=side):
                self.assertEqual(int(row["genomic_left_softclip_bp"]), left)
                self.assertEqual(int(row["genomic_right_softclip_bp"]), right)
                if side == "MID":
                    self.assertEqual(row["geometry_class"], "BOTH_FLANKS_PROJECTABLE")
                    offset = (9 if flag & 16 else 5) if "H" in cigar else 0
                    start = offset + (right + 20 if flag & 16 else left + 14)
                    self.assertEqual(int(row["projected_target_read_start"]), start)
                    self.assertEqual(int(row["projected_target_read_end"]), start + 6)
                else:
                    clip = left if side == "LEFT" else right
                    qualifier = "WITH" if clip else "NO"
                    self.assertEqual(row["geometry_class"], f"PROXIMAL_{side}_{qualifier}_SOFTCLIP")
                    self.assertEqual(row["projection_status"], "PASS" if clip else "WARN")
