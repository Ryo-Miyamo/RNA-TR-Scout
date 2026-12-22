# Reading the longest uninterrupted repeat count

[One-sided mapping in dev5](../VALIDATION_DEV5.md) · The original sizing label is retained. Use the final acceptance flag after checking both flanks and both ends of the run.

**[Dev10](../VALIDATION_DEV10.md)** · Filter `specified_motif_measurements.tsv.gz` on `accepted_count_once=1`. Use `accepted_count` and `accepted_runs` once per accepted record. Select `result=POINT` in the unified report for primary interval analysis. A verified one-base recovery or a verified tie contributes one `COUNT_ONLY` observation. A tie retains every longest position.

[Read the guide](README.md) · [Column dictionary](index.md)

The **longest uninterrupted repeat count** (`specified_repeat_count`) is the maximum number of consecutive complete copies of the specified motif in the measurement interval. If several runs tie for the maximum, `specified_runs` lists all their positions. The STRchive panel entry specifies the motif. The general count (`run_units`) uses the motif selected during screening.

## Historical HTT example before dev4

These two decisions reflect the earlier 25/20 bp short test and the caller classifications used at that time.

Match a row in the long-repeat list to `specified_motif_measurements.tsv.gz` using the run, sample, read and evidence identifiers. These examples come from validation reads covering HTT. Both aligned to the minus strand. The forward genomic motif CAG therefore corresponds to CTG in the original reads. Each read contained 44 uninterrupted copies spanning 132 bases.

| Field or check | Read A | Read B |
|---|---|---|
| Position in the long-repeat list | 9638–9770 | 9738–9870 |
| General decision and original warning | REVIEW, OVERLAPPING_CATALOG | UNRESOLVED, TERMINAL_RECHECK |
| Longest uninterrupted repeat count, `specified_repeat_count` | 44 | `.` |
| Additional search, `short20_n` | `.` | 44 |
| Decision and counting flag for the specified motif | PASS_SHORT, 1 | UNRESOLVED, 0 |
| Additional locus check, `attribution` | SUPPORTED_OBSERVED | HELD |

**The historical analysis counted A once in the lower-bound group.** The general analysis flagged an overlap because a second catalog entry also captured the repeat. Recounting with the specified motif gave the same copy count and endpoints for both entries. The observation also passed the checks for competing repeats. Only the short paired flanks met the placement criteria. In the long-repeat list, `SPECIFIED_GAP` identifies the interval used for the primary count. `QC_PASS` indicates that the measurement passed quality checks.

**The historical analysis retained B for inspection.** The usual flank pairs could not define the primary interval, giving `specified_reasons=NO_PRIMARY_GAP`. A further search with 20 and 18 bp flanks found 44 copies. The long-repeat list labels the method `SPECIFIED_SHORT20` and the evidence `DIAGNOSTIC`. The latter identifies a provisional result for technical review and has no clinical diagnostic meaning.

Both reads have `position_flag=AGREE`. In each read, the unique longest run in the search and the unique longest run overlapping the projected interval by at least one base were at the same position. Flank placement is a separate test.

## How dev5 checks the primary interval

1. **Orient the motif.** The primary STRchive entry specifies `specified_motif`. Orient it to the read to obtain `specified_read_unit`. A motif that cannot be specified using A, C, G and T alone yields `DEGENERATE_UNIT`. Missing primary flank boundaries yield `NO_PRIMARY_GAP`. If the general decision was already REVIEW in the latter case, the count for the specified motif stays under review.
2. **Locate both flanks.** The standard search uses 100 bp and then 50 bp on each side. The short search places 20 bp once per side. The legacy `short_wide_*` and `short_narrow_*` fields mirror this placement. The edit distance allowed per flank is 10% of its length rounded down. A tied placement at another endpoint, or a placement more than 5 bases away and within one edit of the best score, makes placement ambiguous. The standard widths must agree within 2 bases at each inner endpoint. The interval between flanks must overlap the projection and contain unambiguous bases.
3. **Count complete copies.** Record the largest uninterrupted count between flanks and every position tied for the maximum. Eight CAG copies followed by one CAA and another eight CAG copies yield a longest run of eight at two positions. Passing these checks requires a unique maximum of at least two copies, reproducibility across successful widths and unchanged count and position when the primary runs are extended beyond the boundaries. Zero means no complete unit in the interval. A dot indicates an unavailable measurement.
4. **Check position and orientation.** The primary entry requires a primary alignment with MAPQ 20–254, no dependency on a terminal search and no opposite-orientation flank pair. The general and specified motifs may use different cyclic rotations. The run of the specified motif must overlap both the projection and the general run, with space for at least one full unit on each side of the run. The screening result must agree in count and all positions. The software flags a count range of at least two copies across rotations, movement of a unique maximum to a disjoint position, changes in the need for position review, or extension outside the search window supported by fewer than two complete copies within the seed interval.
5. **Check competing observations.** In addition to the catalog comparisons below, the software looks outside the selected interval for another flank pair enclosing at least two consecutive copies of the same motif. A competing pair within the standard edit budget gives `RIVAL_FLANK_PAIR`. A second check for ungapped identity of at least 80% at both widths can give `RIVAL_LOWER_IDENTITY`. Both require review. Overlapping runs from separate panel entries on the same read give `SPECIFIED_COLLISION`.
6. **Assign the counting flag.** Outstanding concerns yield `REVIEW`. An indeterminate measurement generally yields `UNRESOLVED`. When all checks pass, a successful standard flank pair gives `PASS_STANDARD`. Success only with the short pair gives `PASS_SHORT`. Both set `specified_count_once=1`. The word SHORT refers to flank length.

When the primary interval remains unresolved because of ambiguous 20 bp placements, dev5 tests whether every candidate interval yields the same count and all the same longest positions. An accepted consensus requires at least two copies, a clear alignment, consistent screening results and no competing assignment. Look for `count_status=COUNT_ONLY`, `consensus_status=CONSENSUS20` and `consensus_check=CLEAR`.

## What catalog reconciliation resolves

Catalog entries represent genomic intervals. Several entries can identify the same repeat on one read. v0.6.0 applies the same rules to all 80 panel intervals. It selects 31 pairs at 27 intervals for recounting where one interval contains the other and the boundaries differ. For entries with identical coordinates, the software also checks orientation, motif, projection, flank interval, count and all read positions.

| resolution | Interpretation |
|---|---|
| SAME | Both bounded and extended comparison runs match the primary count and all positions after recounting with the specified motif. |
| ALT_EXTENDED | The comparator contains a unique shorter run of at least two copies inside the primary run. Extension restores full agreement. For example, seven copies in the comparator and eight in the primary interval become the same eight copies after extension. |
| SINGLE | No comparator has a measurable paired-flank interval. If a comparison candidate is present, additional checks cover the alignment, orientation, motif and screening positions. The primary measurement can qualify on its own. |
| CONFLICT | Counts or positions disagree, an overlap is unexplained, or a required comparison fails. |
| UNRESOLVED | The primary motif or interval could not be established for comparison. |

An overlapping run from a third entry on the read gives `OTHER_TARGET_HIT`. A genomically overlapping neighbor without a measurable interval can give `UNMEASURED_NEIGHBOR`. Both require review. Even SAME can coexist with a review decision when another warning remains. The original general warnings are preserved. The fields `primary_resolved_flags` and `alternate_resolved_flags` record those resolved when checking the specified motif.

## Separate quality checks, locus attribution and length interpretation

- For **reads that passed primary interval QC**, select `specified_count_once=1`.
- To require **additional locus verification**, also select `attribution=SUPPORTED_OBSERVED`. The sequence immediately before and after the longest run must be unambiguous for one full unit and show no further copy. The alignment and projection must pass their checks. Replaying every successful flank width must reproduce identical inner boundaries with no opposite-orientation placement. An SA tag, possible chimerism, hard clipping or another primary or supplementary alignment overlapping the interval can prevent attribution. Even if both ends are seen, `geometry=CHIMERIC` yields `HELD`. A terminal recheck that qualifies only for `TERMINAL_PROVISIONAL` supplies a provisional value.
- For **verified point estimates**, select `count_status=POINT` and summarize `accepted_count`. The original `measurement_class` describes the initial tract. A context-limited tract can still contain a fully verified run. The dev3 point-only examples predate count-only rescue.

## Trace additional searches and changes in counting

`specified_motif_trials.tsv.gz` recounts the same sequence with both motifs wherever an additional search found an interval. SHORT20 uses 20 and 18 bp flanks. SPLICE uses 25 and 20 bp flanks reconstructed across observed splice junctions. ONE_WEAK examines the weaker side at 50 and 35 bp or 40 and 30 bp, with 25 and 20 bp on the other side. Never sum multiple searches of one read as independent observations. All rows have `adoption=NEVER`.

`support_changes.tsv.gz` includes only rows whose counting flags differ between the general and panel analyses **within one software version**. Read A is GAINED because the general flag is 0 and the panel flag is 1. The reverse is LOST. B has two zeros and is absent from this table. Comparing software versions requires the corresponding records from each version.
