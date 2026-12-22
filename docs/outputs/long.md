# Finding candidates in the long-repeat list

[Read the guide](README.md) · [Column dictionary](index.md)

## Which observations qualify?

For each qualifying candidate row, `long_repeats.tsv` displays the longest result across the methods tested. A run must contain **at least two consecutive complete copies of the same unit** and meet at least one threshold, **30 copies or 90 bp**. These are screening thresholds. They carry no clinical interpretation.

| Example | Length | Included? |
|---|---:|---|
| 2 bp × 30 copies | 60 bp | Yes, by copy count |
| 3 bp × 29 copies | 87 bp | No, below both thresholds |
| 6 bp × 15 copies | 90 bp | Yes, by length |
| 100 bp × 1 copy | 100 bp | No, fewer than two copies |

When several values qualify, the program selects the largest `flag_bp`, then the largest `flag_n`. If both tie, it keeps the first source tested in the order below. The quality assessment does not determine the ranking. For example, a routine measurement may yield 31 CAG copies while a broader search finds 40 copies at another position. The list can display 40 while retaining the measurement of 31 and its decision in their original columns.

## Which method supplied the displayed value?

Read `flag_source` in the following order, from left to right within each group.

| Order | Source | Interpretation |
|---|---|---|
| 1 | `SPECIFIED_GAP`, `NATIVE_GAP` | Longest uninterrupted repeat count between the flanks, first for the specified motif and then for the general motif. Each count is the maximum number of consecutive complete copies of that motif. |
| 2 | `SPECIFIED_EXTENDED`, `END_RECHECK`, `NATIVE_EXTENDED` | Extension of the specified motif, general endpoint recheck and general extension. These counts can include copies beyond the flank boundaries. |
| 3 | `SPECIFIED_SHORT20`, `SPECIFIED_SPLICE`, `SPECIFIED_ONE_WEAK` | Recounts of the specified motif after a short-flank retry and, where applicable, a splice-aware retry or a retry with a longer flank on one side. Each method is immediately followed by its `_EXTENDED` result. |
| 4 | `SHORT20`, `SPLICE`, `ONE_WEAK` | The corresponding general retries. Each method tests the count inside the interval before its `_EXTENDED` result. |
| 5 | `REVIEW`, `STD_PAIR`, `SHORT_PAIR` | Additional general review value, then the counts from the standard and short flank pairs evaluated separately. |
| 6 | `PROJECTED`, `SCREEN` | Longest general run overlapping the projection, then the longest run in the entire search. |

## What evidence underlies the displayed value?

`flag_evidence` describes the selected value. Other values on the same row can have different quality assessments.

| Value | Condition | Interpretation |
|---|---|---|
| `QC_PASS` | `SPECIFIED_GAP` with `specified_count_once=1`, or `NATIVE_GAP` with `count_once=1` | The measurement passed the relevant quality checks. Check attribution and measurement class separately. |
| `REVIEW_ONLY` | Either of those two gap sources with its corresponding inclusion flag set to 0 | Measured between flanks. Check why the value was held for review or excluded as a duplicate. |
| `DIAGNOSTIC` | A source in groups 2–5 | A value retained for technical inspection. It has no diagnostic significance. |
| `SCREEN_ONLY` | `PROJECTED` or `SCREEN` | The sequence contains the run. Its assignment to the candidate locus remains uncertain. |

## Comparing positions in the general search

`position_flag` compares the longest runs in the full search with the longest runs that share at least one base with the projected interval. The program filters for overlap **before** selecting the longest overlapping run. A run at `[130,160)` merely touches a projection at `[100,130)`. They share zero bases.

| Value | Interpretation |
|---|---|
| `AGREE` | The search has one longest run and it shares at least one base with the projection. |
| `LONGEST_OUTSIDE_PRIOR` | A run outside the projection is longer than the longest overlapping run. For example, the overlapping run has 10 copies and a separate run has 15. |
| `TIE_ACROSS_PRIOR` | Several runs tie for the maximum. Some overlap the projection and others lie outside it. |
| `MULTIPLE_BEST` | Several runs tie for the maximum and all overlap the projection. |
| `NO_UNIT_TOUCHES_PRIOR` | Complete copies exist, but none of the runs overlap the projection. |
| `NO_COMPLETE_UNIT` | The search found no complete copy of the unit. |

`flag_runs` records the positions returned by the selected method. For example, `100-130;170-200` describes two tied 30 bp runs. Keep their lengths separate. The longest observed run is 30 bp.

`shared_read_span` identifies bases shared on a read with another registration in this list. `OVERLAPPING_CATALOG` warns of potential competition during general measurement. The two checks consider different sets of candidates, so their results can differ.
