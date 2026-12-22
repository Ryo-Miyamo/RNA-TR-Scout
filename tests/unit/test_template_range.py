"""Test whole-copy extrema against ordinary edit distance to explicit templates."""
from itertools import product
from unittest import TestCase
from unittest.mock import patch

from rnatr_scout._measure.repeat_structure import model


def explicit_limits(sequence, motif):
    # The empty template costs n, so any template longer than 2n cannot win.
    k = len(motif)
    template = motif * (2*len(sequence) // k)
    row = list(range(len(template)+1))
    for i, base in enumerate(sequence, 1):
        result = [i]
        for j, ref in enumerate(template, 1):
            result.append(min(row[j]+1, result[-1]+1, row[j-1]+(base != ref)))
        row = result
    scores = row[::k]
    best = min(scores)
    copies = [n for n, cost in enumerate(scores) if cost == best]
    return best, min(copies), max(copies)


class TemplateRange(TestCase):
    def test_whole_copy_templates(self):
        units = ["".join(s) for k in range(1, 4) for s in product("AC", repeat=k)]
        for n in range(7):
            for letters in product("AC", repeat=n):
                seq = "".join(letters)
                for motif in units:
                    expected = explicit_limits(seq, motif)
                    with self.subTest(seq=seq, motif=motif):
                        out = model.align_with_range(seq, motif)
                        self.assertEqual(out[:3], model.align(seq, motif))
                        self.assertEqual((out[0], *out[3:]), expected)
                        self.assertEqual(model.range_only(seq, motif), expected[1:])
                        # Force omitted tracebacks even on small ambiguous inputs.
                        with patch.object(model, "MAX_PATHS", 1):
                            self.assertEqual(model.align_with_range(seq, motif)[3:], expected[1:])

    def test_limits_include_unlisted_paths(self):
        for seq, unit, limits in [("T"*12, "CAG", (0, 4)), ("A"*12, "A"*8, (1, 2))]:
            distance, paths, truncated, low, high = model.align_with_range(seq, unit)
            self.assertTrue(truncated)
            self.assertEqual(len(paths), model.MAX_PATHS)
            self.assertEqual((low, high), limits)
            self.assertEqual(model.range_only(seq, unit), limits)
            self.assertEqual((distance, low, high), explicit_limits(seq, unit))
            self.assertGreater(min((len(ops)-ops.count("I"))//len(unit) for ops in paths), low)

    def test_fixed_copy_count_with_many_paths(self):
        distance, _, truncated, low, high = model.align_with_range("A"*101, "AAAA")
        self.assertEqual((distance, truncated, low, high), (1, True, 25, 25))

    def test_range_beyond_traceback_limit(self):
        # A single substitution costs one. Changing the length by a complete
        # copy would cost at least three, so the optimal size is unique.
        seq = "CAG"*12000 + "CAA" + "CAG"*11000
        self.assertGreater(len(seq)*3, 200000)
        with patch.object(model, "_align", side_effect=AssertionError("unexpected traceback")):
            self.assertEqual(model.range_only(seq, "CAG"), (23001, 23001))

    def test_invalid_input(self):
        for seq, unit in [("N", "CAG"), ("A", ""), ("A", "N")]:
            with self.assertRaises(ValueError):
                model.align_with_range(seq, unit)
            with self.assertRaises(ValueError):
                model.range_only(seq, unit)
