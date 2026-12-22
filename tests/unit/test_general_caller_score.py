"""The active local alignment score implies the old final purity check."""
import hashlib
import json
import platform
import runpy
import unittest
from dataclasses import asdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "config/core_runtime/v0.1.0/resource_manifest.json"
ENTRY = json.loads(MANIFEST.read_text())["components"]["caller_native_v041"]
NATIVE = ROOT / ENTRY["relative_path"]
REFERENCE = NATIVE.parent.with_name("reference_v0.4.1") / NATIVE.name

# Include both sides of the minimum path length and a zero-score alignment.
CASES = (
    ("N" * 9, ["CAG"], "LOW_CONFIDENCE", "SINGLE_MOTIF"),
    ("CAG" * 2, ["CAG"], "LOW_CONFIDENCE", "SINGLE_MOTIF"),
    ("CAG" * 3, ["CAG"], "PASS", "SINGLE_MOTIF"),
    ("CAG" * 5 + "CAA" + "CAG" * 5, ["CAG"], "PASS", "SINGLE_MOTIF"),
    ("CAG" * 5 + "T" + "CAG" * 5, ["CAG"], "PASS", "SINGLE_MOTIF"),
    ("CAG" * 5 + "CA" + "CAG" * 5, ["CAG"], "PASS", "SINGLE_MOTIF"),
    ("CAG" * 15 + "TTAACCGG" + "CAG" * 15, ["CAG"], "PASS", "INTERRUPTED_SINGLE_MOTIF"),
    ("CAG" * 12 + "CAA" * 12, ["CAG", "CAA"], "PASS", "COMPOUND"),
)


class GeneralCallerScore(unittest.TestCase):
    def test_runtime_binding(self):
        self.assertEqual(hashlib.sha256(NATIVE.read_bytes()).hexdigest(), ENTRY["sha256"])
        self.assertEqual(NATIVE.read_bytes(), REFERENCE.read_bytes())

    def check_calls(self, path):
        call_repeat = runpy.run_path(str(path))["call_repeat"]
        results = []
        for seq, motifs, status, kind in CASES:
            with self.subTest(path=path.parent.name, seq=seq):
                call = call_repeat(seq, 0, len(seq), motifs)
                self.assertEqual((call.call_status, call.compound_status), (status, kind))
                errors = call.mismatches + call.insertions + call.deletions
                total = call.matches + errors
                self.assertEqual(call.score, 2 * call.matches - 3 * errors)
                self.assertEqual(call.purity, call.matches / total if total else 0.0)
                if total:
                    self.assertGreater(call.score, 0)
                    self.assertGreater(call.purity, 0.60)
                else:
                    self.assertEqual(call.motif_path_bp, 0)
                if kind == "INTERRUPTED_SINGLE_MOTIF":
                    self.assertEqual(call.interruption_count, 1)
                    self.assertLess(total, call.repeat_bp_observed)
                results.append(asdict(call))
        return results

    def test_reference_score_and_status(self):
        self.check_calls(REFERENCE)

    @unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64",
                         "requires the bundled Linux x86-64 native kernel")
    def test_native_matches_reference(self):
        self.assertEqual(self.check_calls(NATIVE), self.check_calls(REFERENCE))


if __name__ == "__main__":
    unittest.main()
