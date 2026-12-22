# Reading the direct FASTQ screen and multi-segment review

[Read the guide](README.md) · [Column dictionary](index.md)

The outer span of a repeat event, the length of its longest uninterrupted run and the length displayed in the long-repeat list can all differ on the same read. The examples below use synthetic intervals. Read coordinates refer to the original FASTQ sequence, count from zero and exclude the end position.

## Find tracts missing from the long-repeat list

`raw_repeats.tsv.gz` has one row per tract found directly in the original FASTQ, regardless of catalog membership or alignment. The shortest repeating unit must be 2–6 bases long. Complete consecutive units must cover at least 90 bp. For periods of 2, 3, 4, 5 and 6 bases, the minimum counts are 45, 30, 23, 18 and 15 copies, respectively. This screen excludes homopolymers, periods of seven or more bases and tracts that reach the cutoff only by combining interrupted runs.

Suppose 44 copies of CAG start at position 100 and a final C continues the pattern for one more base.

| Fields | Values | Interpretation |
|---|---|---|
| `a` and `b` | 100 and 233 | Positions 100 through 232 inclusive |
| `period` and `units` | 3 and 44 | 3 bases × 44 copies = 132 bp |
| `extra` and `bp` | 1 and 133 | The final C contributes one base to tract length and no complete copy |

If `long_repeats.tsv` displays 44 CAG copies covering the 132 bp interval `[100, 232)`, the direct screen reports `observation=LISTED`. To match, the displayed run must lie entirely within the directly observed tract on the same read, with a matching motif family, orientation and phase. The two sets of endpoints may differ. When multiple catalog entries display the same sequence, `shown` can exceed one for a single tract.

- `additional_repeats.tsv.gz` contains only the rows with `shown=0`, also labeled `observation=ADDITIONAL`. Do not add the two tables together. An unmatched tract could reflect a missed known locus, an uncataloged locus, a sequencing artifact or a mapping problem.
- The long-repeat list can include dinucleotide runs with only 30–44 copies. For example, if the direct screen finds 50 AC copies and the list contains a single internal run of 40 AC copies, the tract has `shown_90bp=0`, `short_dimer_matches=1` and `shown=1`. It stays out of the additional table.
- In the standard report, `primary=NOT_ASSESSED` means the direct screen did not compare the tract to the primary alignment. To investigate its origin, look up the original alignment by `read_id`. For multiple shards only, a zero-based `shard` column follows `observation`. The one-based `read_number` restarts in each shard and cannot identify a read across the full run on its own.

## Distinguish a long event from a continuous run

Each row of `multisegment_review.tsv.gz` describes one event retained upstream with at least two component segments. Suppose `parts=100-136;250-280` contains two CAG runs of 12 and 10 copies, separated by unrelated sequence.

| Measure | Calculation | Result |
|---|---|---:|
| Outer span when both event boundaries are resolved, `exact_repeat_bp` | 280 − 100 | 180 bp |
| Bases covered by the segments, `union_bp` | 36 + 30 | 66 bp |
| Intervening bases, `gap_bp` | 250 − 136 | 114 bp |
| Longest continuous run when the flanks enclose both segments, `native_bp` | 12 × 3 | 36 bp |

Dividing 180 bp by three would count the intervening sequence as part of a 60-copy repeat. The two runs contain 22 copies in total, but only 12 occur consecutively in the longer run. The interruption occupies 114 of 180 bases, so `cohort=GT50`. Exactly 50% falls in `LE50`. An event without a resolved outer length receives `NO_EXACT`. This classification leaves the quality assessment unchanged.

### Check the location of a measured run

The four link fields compare runs to the same upstream components. Use `native_link` for the general measurement, `specified_link` for the longest run of the specified motif, `screen_link` for the broader search and `display_link` for the long-repeat list. A single shared base counts as overlap.

| Value | Interpretation |
|---|---|
| `ONE_PART` | The run overlaps exactly one segment. |
| `MULTIPLE_PARTS` | The run overlaps several segments. The original segments can themselves overlap. |
| `IN_GAP` | The run intersects the outer span but misses all segments. |
| `ELSEWHERE` | The run lies outside the outer span. |
| `ABSENT` | There is no run position to compare for this method. |

When several runs tie for the maximum length, the table joins distinct relationships with `+`. If all tied runs overlap one segment each, the table reports `ONE_PART` even if they overlap different segments.

### Use the priority review table

`priority_review.tsv` lists general measurements that passed quality checks and meet at least one of the four criteria below (`review_general_support=1`). Look up `evidence_id` in the multi-segment table for more detail. This table prioritizes technical checks and has no diagnostic ranking.

| Reason | What to inspect |
|---|---|
| `MOTIF_REVERSED` | The event contains distinguishable reverse-complement units, such as CAG and CTG, even after allowing for phase shifts. |
| `OPPOSITE_TARGET_REVISIT` | Disjoint portions of the read align to a shared target base on opposite strands. |
| `CHECK_SUPPORTED_POSITION` | The general run passed quality checks but has a relationship other than `ONE_PART`. |
| `CHECK_SUPPORTED_ENDS` | The general run passed quality checks but failed to obtain `BOTH_ENDS_SEEN` on rechecking. |

`OPPOSITE_PARTS` adds evidence that separate original segments participate in the opposite-strand alignment. `CHECK_DISPLAY_POSITION` identifies a positional concern about the displayed long run. That reason alone does not put a row in priority review.

The alignment checks include secondary and supplementary records without a MAPQ cutoff. Read `aln_status` first. An incomplete check with a zero flag cannot rule out a reversal. Opposite-strand alignments alone cannot establish that a read is a fold-back chimera.

The review preserves the original decisions and counts. `review_table` describes membership **before** the additional check. A value of zero can still lead to a new copy with `review_copy=1` in the final review table. Do not count this copy again. Check `specified_count_once` and `specified_attribution` separately for the assessment of the specified motif.
