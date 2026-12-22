# Interpreting general repeat measurements on individual reads

[One-sided mapping in dev5](../VALIDATION_DEV5.md) · The original sizing label is retained. Use the final acceptance flag after checking both flanks and both ends of the run.

**[Dev10](../VALIDATION_DEV10.md)** · Select `motif_source=GENERAL` and `accepted_count_once=1` in `repeat_measurements.tsv.gz`. Use `accepted_count` and `accepted_runs` once per accepted record. Select `result=POINT` in the unified report for primary interval analysis. A verified one-base recovery or a verified tie contributes one `COUNT_ONLY` observation. A tie retains every longest position.

[Read the guide](README.md) · [Column dictionary](index.md)

The general measurement step revisits selected single-motif calls on the original reads, including interrupted repeats. These tables cover only the candidates eligible for remeasurement.

## 1. Read the count and the interval together

Suppose the left flank ends immediately before read position 100 and the right flank starts at 232. Read intervals use zero-based coordinates and exclude the end. The gap spans 232 − 100 = 132 bp. If CTG fills that gap, the read contains 44 consecutive copies. The output is `gap_bp=132`, `run_units=44` and `run_positions=100-232`.

Now consider eight CTG copies, six intervening bases and another eight CTG copies. The longest run has eight copies. Both positions appear in `run_positions=100-124;130-154`. A preliminary `TIED` flag can coexist with a final `TIED_MAXIMA` acceptance. Check `accepted_count_once`. Adding the two counts would overstate the uninterrupted run length.

## 2. Determine how the flanks were placed

The reference sequences immediately to the left and right of a target serve as flanks. The initial search uses sequence from within the same splice-delimited alignment block. Each width in the table applies to each side independently.

| Flank test | Initial width | Confirmation width | Allowed edits per flank, respectively |
|---|---:|---:|---:|
| Standard | 100 bp | 50 bp | 10 and 5 |
| Short | 20 bp | Single placement | 2 |

Substitutions, insertions and deletions together may total up to 10% of the flank length, rounded down. Placement is ambiguous if two inner boundaries tie for the best edit distance or if a boundary more than 5 bp away is within one edit of the best match. At each width, the two flanks must enclose a positive-length interval that overlaps the projected target. The gap must contain only unambiguous bases. The standard test requires boundary agreement within 2 bp between widths. The short test places each flank once. Its legacy `short_wide_*` and `short_narrow_*` fields mirror that placement.

The algorithm evaluates both tests whenever the reference block permits.

- `support=STANDARD_ONLY` or `SHORT_ONLY` means that only the indicated test returned `PAIRED`.
- If both tests pass, the algorithm compares the two gaps. A shift greater than 2 bp at either boundary gives `BOUNDARY_CONFLICT`. If the boundaries agree within tolerance but the longest positions differ, including ties, the result is `RUN_CONFLICT`. Both conflicts lead to `REVIEW` and can leave the representative count missing. Agreement gives `BOTH` and selects the standard gap.
- If neither test passes, the decision is `UNRESOLVED`. Inspect `unresolved_reason`, `std_pair_status` and `short_pair_status`. For example, `WIDE_ONE_WEAK` means one 20 bp flank matched poorly in the short test. For ambiguous placements, check `count_status` separately. An accepted consensus requires all candidate intervals to give the same longest count and positions, with clear alignment, screening and competition checks.

## 3. Check measurement quality

A placed flank pair must also pass the following checks.

- At least two complete copies form a unique longest run. Its positions agree across applicable placements. No complete unit continues directly across the boundary, and the run overlaps the projection by at least one base.
- The selected alignment is primary, with MAPQ from 20 through 254, and the caller used a catalog motif. Terminal rechecks, a reverse-orientation flank pair, competition with another locus or a competing flank pair outside the gap trigger review.
- Across cyclic rotations of the motif, the range of longest counts stays below two copies. No alternative unique maximum is disjoint from the original unique maximum, and the need for position review stays the same. A maximum extending beyond the search window with fewer than two complete in-phase copies in the initial search interval triggers a weak-seed warning.

Calls passing these checks receive `PASS_STANDARD` if the standard test or both tests succeeded. They receive `PASS_SHORT` if only the short test succeeded. **Short refers to flank length.** A run of either 44 or 83 copies can receive this label. Use `count_status=POINT` to select verified intervals. The initial `measurement_class` is retained for tracing.

If another CTG immediately precedes the 44-copy example, the table can show `run_units=44` and `extended_units=45`. The extra copy crosses a boundary, so the algorithm retains 45 for inspection without automatically accepting that count. See `changed_ends.tsv.gz` for cases in which extending all runs changes the winning count or positions among observations that passed quality checks.

## 4. Avoid double counting

Within a read, rows that passed quality checks and describe the same chromosome, target start and end, strand, canonical motif and longest positions share one representative. Passing with standard flanks takes precedence, followed by `evidence_id` order. Only the representative receives `count_once=1`. The reporting step also directs conflicting measurements for the same read and target to review. Use `locus_summary.tsv` for routine totals. Summing rows that passed quality checks and rows listed for review would count some observations twice because position and multi-segment warnings can generate inspection copies.

In `general_ends.tsv.gz`, `BOTH_ENDS_SEEN` means that at least one unit length of readable sequence flanks each end of the longest run, neither side continues the same unit and the result agrees across the paired flank widths and after extension. The original caller classification remains visible.

## 5. Follow unresolved candidates

These diagnostic searches remain separate from the default 20 bp placement and consensus decision.

- `general_rescue.tsv.gz` includes unresolved observations. Where eligible, the procedure checks whether 20 and 18 bp flanks give exactly the same boundaries. A count of two or more copies can coexist with a conflict in `short20_status`. The earlier check on a restricted subset is recorded in `trial_status`.
- In `candidate_check.tsv.gz`, `SPLICE` reconstructs flanks across adjacent blocks in the same alignment and tests 25 and 20 bp widths. `ONE_WEAK` uses 50 and 35 bp flanks on the weak side, or 40 and 30 bp when 40–49 bp are available. The opposite side uses 25 and 20 bp. Both boundaries must agree exactly between the two placements.
- `NEW_REVIEW` identifies a candidate for further inspection. Rechecks preserve the original general decision and total number of reads passing quality checks. Even a long run can originate from a competing locus or alignment.
