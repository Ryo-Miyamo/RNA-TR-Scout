"""Independent synthetic controls for complete units. Run from this directory."""
import unittest

from rnatr_scout.rnatr_units import measure

SIMPLE = 'SINGLE_MOTIF'
INTERRUPTED = 'INTERRUPTED_SINGLE_MOTIF'


def reverse_complement(s):
    return s.translate(str.maketrans('ACGT', 'TGCA'))[::-1]


class UnitControls(unittest.TestCase):
    def both(self, s, motif, projection, window, call, kind, inner, screen,
             location=None, detached=None):
        """The same experiment in both sequencing directions."""
        n = len(s)
        for strand in ('+', '-'):
            with self.subTest(strand=strand, motif=motif):
                def coords(pair):
                    a, b = pair
                    return (a, b) if strand == '+' else (n - b, n - a)

                raw = s if strand == '+' else reverse_complement(s)
                observed = measure(raw, strand, motif, *coords(projection),
                                   *coords(window), *coords(call), kind)
                self.assertEqual(observed['inner_units'], inner)
                self.assertEqual(observed['screen_units'], screen)
                result = observed['screen_start'], observed['screen_end']
                if location is None:
                    self.assertEqual(result, (None, None))
                else:
                    self.assertEqual(result, coords(location))
                    a, b = result
                    tract = raw[a:b] if strand == '+' else reverse_complement(raw[a:b])
                    self.assertEqual(tract, motif * screen)
                if detached is not None:
                    self.assertEqual(observed['detached'], detached)

    def test_internal_cut_with_partial_terminal_units(self):
        # 66 bp projection, hence 33 bp extra on either side of the split.
        for gap in (10, 11, 12):
            start = 80 + 24 + gap
            end = start + 53 * 3
            seq = 'T'*80 + 'CAG'*8 + 'T'*gap + 'CAG'*53 + 'T'*80
            with self.subTest(gap=gap):
                self.both(seq, 'CAG', (80, 146), (16, 210), (80, 179),
                          INTERRUPTED, 53, 53, (start, end), 0)

    def test_non_htt_outer_cut_and_partial_unit(self):
        # Window ends one to three bases into an extra 4-base unit.
        s = 'C'*40 + 'AAAG'*30 + 'C'*40
        for partial in range(4):
            with self.subTest(partial=partial):
                self.both(s, 'AAAG', (40, 72), (8, 100 + partial),
                          (40, 100 + partial), SIMPLE, 30, 30, (40, 160), 0)

    def test_internal_minimum_and_maximum_margin(self):
        # margin is clamped to [12, 50] even for a very short or long projection.
        for span, padding in ((18, 12), (55, 27), (124, 50)):
            end = 80 + span + padding
            s = 'G'*80 + 'TTTCA'*50 + 'G'*80
            with self.subTest(span=span, padding=padding):
                self.both(s, 'TTTCA', (80, 80+span), (4, end+20), (80, end),
                          INTERRUPTED, 50, 50, (80, 330), 0)

    def test_one_gap_followed_by_a_second_run(self):
        # The second run starts beyond the split edge. Extension cannot bridge
        # the interruption, but the independent outer-window screen can see it.
        s = 'T'*80 + 'CAG'*33 + 'CAA' + 'CAG'*47 + 'T'*80
        self.both(s, 'CAG', (80, 146), (16, 246), (80, 179),
                  INTERRUPTED, 33, 47, (182, 323), 1)

    def test_unknown_base_breaks_run(self):
        s = 'T'*80 + 'CAG'*15 + 'N' + 'CAG'*40 + 'T'*80
        self.both(s, 'CAG', (80, 98), (0, 116), (80, 116),
                  SIMPLE, 15, 15, (80, 125), 0)

    def test_inner_cut_not_used_for_simple_call(self):
        # The coordinate happens to equal a split margin. No split occurred.
        s = 'T'*80 + 'CAG'*53 + 'T'*80
        self.both(s, 'CAG', (80, 146), (16, 210), (80, 179),
                  SIMPLE, 33, 33, (80, 179), 0)

    def test_first_mismatching_triplet_stops_extension(self):
        s = 'T'*80 + 'CAG'*15 + 'CAA' + 'CAG'*80 + 'T'*80
        self.both(s, 'CAG', (80, 98), (0, 116), (80, 116),
                  SIMPLE, 15, 15, (80, 125), 0)

    def test_detached_decoy_is_not_the_inner_count(self):
        # The larger distant tract must never silently replace the inner count.
        s = 'T'*80 + 'CAG'*8 + 'T'*25 + 'CAG'*16 + 'T'*60
        self.both(s, 'CAG', (80, 104), (16, 175), (80, 104),
                  INTERRUPTED, 8, 16, (129, 177), 1)
        self.both(s, 'CAG', (80, 104), (16, 175), (80, 104),
                  SIMPLE, 8, 8, (80, 104), 0)

    def test_extension_precedes_longest_run_selection(self):
        # A shorter visible run at the edge becomes the longest on extension.
        s = 'T'*80 + 'CAG'*12 + 'TTTT' + 'CAG'*20 + 'T'*40
        self.both(s, 'CAG', (80, 113), (16, 135), (80, 135),
                  SIMPLE, 20, 20, (120, 180), 0)

    def test_equal_maxima_have_no_unique_location(self):
        s = 'T'*80 + 'CAG'*9 + 'TTTT' + 'CAG'*9 + 'T'*80
        self.both(s, 'CAG', (80, 138), (16, 202), (80, 138),
                  INTERRUPTED, 9, 9)

    def test_no_complete_unit(self):
        s = 'T'*80 + 'CAAT'*20 + 'T'*80
        self.both(s, 'CAG', (80, 120), (16, 184), (80, 140),
                  SIMPLE, 0, 0)

    def test_dinucleotide_reaches_read_end(self):
        s = 'T'*50 + 'AC'*41
        self.both(s, 'AC', (50, 78), (12, 96), (50, 96),
                  SIMPLE, 41, 41, (50, 132), 0)

    def test_phase_is_not_rotated_into_partial_terminal_triplet(self):
        # The trailing CA of CAA must not be included as a partial CAG.
        s = 'T'*80 + 'CAG'*38 + 'CAACAGCCGCCACC' + 'T'*40
        self.both(s, 'CAG', (80, 165), (16, 237), (80, 196),
                  SIMPLE, 38, 38, (80, 194), 0)


if __name__ == '__main__':
    unittest.main()
