"""Historical HTT exon 1 comparator for test fixtures only.

The exact 14 nt anchors are those of the HTT validation panel. This branch
cannot independently validate results defined by those same anchors. The
inner interval excludes the downstream CAA-CAG cassette. All coordinates are
0-based half-open in the original read, even on the reverse strand.

Only a unique exact pair can yield measurements. As in the validation panel,
distinct sites (including one other orientation) with up to two substitutions
per anchor veto a measurement. We never substitute a near match for an anchor.
The 1000 bp pairing guard, exact-anchor requirement and no-indel comparison can
exclude long or noncanonical alleles. Absence of a pair is inconclusive.
"""
from itertools import combinations, product
import re

LEFT = "CCCTCAAGTCCTTC"
RIGHT = "CAACAGCCGCCACC"
WIDTH = len(LEFT)
MAX_BP = 1000
_RC = str.maketrans("ACGT", "TGCA")
_TOKENS = re.compile(r"(?:CAG)+")
_UNCERTAIN = re.compile("[^ACGT]")


def _rc(seq):
    return seq.translate(_RC)[::-1]


# Each pair, in raw read order, is (low-coordinate, high-coordinate).
_ORDERS = (("+", LEFT, RIGHT), ("-", _rc(RIGHT), _rc(LEFT)))


def _neighborhood(word):
    """Full Hamming neighborhood over ACGT for conservative multi-site checks."""
    words = {word}
    for n in (1, 2):
        for positions in combinations(range(WIDTH), n):
            for letters in product(*("ACGT".replace(word[i], "") for i in positions)):
                trial = list(word)
                for pos, char in zip(positions, letters):
                    trial[pos] = char
                words.add("".join(trial))
    return words


_WORDS = {word: _neighborhood(word) for _, first, last in _ORDERS
          for word in (first, last)}


def _hits(seq, word, near):
    if not near:
        pos = seq.find(word)
        while pos != -1:
            yield pos
            pos = seq.find(word, pos + 1)
        return
    # Three disjoint seeds guarantee at least one hit with <=2 substitutions.
    seen = set()
    for left, right in ((0, 5), (5, 10), (10, WIDTH)):
        seed = word[left:right]
        pos = seq.find(seed, left)
        while pos != -1:
            start = pos - left
            if start not in seen and seq[start:start + WIDTH] in _WORDS[word]:
                seen.add(start)
                yield start
            pos = seq.find(seed, pos + 1)


def _pairs(seq, near=False):
    for orientation, first, last in _ORDERS:
        high = None
        for pos in _hits(seq, first, near):
            if high is None:
                high = sorted(_hits(seq, last, near))
            if not high:
                break
            start = pos + WIDTH
            for end in high:
                if end > start + MAX_BP:
                    break
                if end >= start:
                    yield orientation, start, end


def _result(status, start=None, end=None, longest=None, total=None):
    span = None if start is None else end - start
    return dict(flank_status=status, flank_start=start, flank_end=end,
                flank_span_bp=span, flank_longest_units=longest,
                flank_total_units=total,
                flank_pure=None if span is None else int(longest * 3 == span))


def assess(seq, strand, p, q):
    """Measure a unique, strand- and locus-consistent exact pair on one HTT read.

    seq is uppercase raw DNA. [p,q) is Scout's raw-read projection. A positive
    overlap is sufficient; the selected run itself need not overlap [p,q).
    flank_longest_units counts consecutive complete CAGs and flank_total_units
    counts all non-overlapping complete CAGs at any phase, inside the anchors.
    A zero count is possible in a callable interval with no complete CAGs.
    flank_pure describes the observed bases only. None denotes missing values.
    """
    if strand not in ("+", "-") or not 0 <= p < q <= len(seq):
        return _result("INVALID_PROJECTION")
    pairs = _pairs(seq)
    first = next(pairs, None)
    if first is None:
        return _result("NO_EXACT_PAIR")
    if next(pairs, None) is not None:
        return _result("MULTIPLE_PAIRS")
    orientation, start, end = first
    if any(ori != orientation or abs(a - start) >= WIDTH or abs(b - end) >= WIDTH
           for ori, a, b in _pairs(seq, near=True)):
        return _result("COMPETING_SITE")
    if orientation != strand:
        return _result("STRAND_CONFLICT")
    if start == end:
        return _result("EMPTY_INTERVAL")
    if start >= q or end <= p:
        return _result("NO_PROJECTION_OVERLAP")
    section = seq[start:end]
    if _UNCERTAIN.search(section):
        return _result("UNCERTAIN_BASES")
    if strand == "-":
        section = _rc(section)
    total = longest = 0
    for match in _TOKENS.finditer(section):
        units = (match.end() - match.start()) // 3
        total += units
        longest = max(longest, units)
    return _result("EXACT_PAIR", start, end, longest, total)
