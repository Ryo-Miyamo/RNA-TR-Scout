"""Check deletion extrema against globally aligned, explicit templates."""
from itertools import product
from unittest import TestCase
from unittest.mock import patch

from rnatr_scout._measure.repeat_structure import model


def explicit_metrics(seq, motif):
    # Align to all prefixes up to 2n. Longer templates cost more than the
    # empty template. Each cell retains the full set of optimal deletion counts.
    k = len(motif)
    template = motif * (2 * len(seq) // k)
    row = [(j, {j}) for j in range(len(template) + 1)]
    for i, base in enumerate(seq, 1):
        current = [(i, {0})]
        for j, ref in enumerate(template, 1):
            candidates = [
                (row[j-1][0] + (base != ref), row[j-1][1]),
                (row[j][0] + 1, row[j][1]),
                (current[-1][0] + 1, {d + 1 for d in current[-1][1]}),
            ]
            best = min(cost for cost, _ in candidates)
            current.append((best, {d for cost, ds in candidates if cost == best for d in ds}))
        row = current
    scores = row[::k]
    distance = min(cost for cost, _ in scores)
    copies = [n for n, (cost, _) in enumerate(scores) if cost == distance]
    deletions = {d for n in copies for d in scores[n][1]}
    return distance, min(copies), max(copies), min(deletions), max(deletions)


class DeletionRanges(TestCase):
    def test_explicit_templates(self):
        for n in range(6):
            for letters in product("AC", repeat=n):
                seq = "".join(letters)
                for motif in ("A", "CA", "AAA", "ACA", "CAC", "AACC"):
                    with self.subTest(seq=seq, motif=motif):
                        expected = explicit_metrics(seq, motif)
                        out = model.align_with_metrics(seq, motif)
                        self.assertEqual(out[:5], model.align_with_range(seq, motif))
                        self.assertEqual((out[0], *out[3:]), expected)
                        self.assertEqual(model.metrics_only(seq, motif), expected)
                        with patch.object(model, "MAX_PATHS", 1):
                            limited = model.align_with_metrics(seq, motif)
                            self.assertEqual((limited[0], *limited[3:]), expected)

    def test_same_template_different_deletions(self):
        # Two substitutions or a deletion and an insertion, both at one copy.
        with patch.object(model, "MAX_PATHS", 1):
            out = model.align_with_metrics("AAC", "ACA")
        self.assertEqual(out, (2, ["MXX"], True, 1, 1, 0, 1))

    def test_many_unlisted_alignments(self):
        seq, motif = "A"*12, "A"*8
        distance, paths, truncated, *limits = model.align_with_metrics(seq, motif)
        self.assertTrue(truncated)
        self.assertEqual(len(paths), model.MAX_PATHS)
        self.assertEqual((distance, *limits), (4, 1, 2, 0, 4))
        self.assertEqual(model.metrics_only(seq, motif), (4, 1, 2, 0, 4))

    def test_large_gap_without_traceback(self):
        with patch.object(model, "_align", side_effect=AssertionError("unexpected traceback")):
            self.assertEqual(model.metrics_only("CAG"*3000 + "CA", "CAG"),
                             (1, 3001, 3001, 1, 1))

    def test_invalid_input(self):
        for seq, motif in [("N", "CAG"), ("A", ""), ("A", "N")]:
            for fn in (model.align_with_metrics, model.metrics_only):
                with self.assertRaises(ValueError):
                    fn(seq, motif)
