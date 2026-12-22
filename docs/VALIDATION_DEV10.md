# RNA-TR-Scout 0.6.1.dev10

## Reading the count table

Use the unified report `repeat_measurements.tsv.gz`. Select `accepted_count_once=1` and use `accepted_count` for one read–target count. All intervals are zero-based and half-open on the original read. The panel table carries the same final count fields. Its earlier decision and attribution fields preserve the original steps. The two additions are enabled by default at the report stage. The caller score, mapping options, primary intervals, purity and structure estimation are unchanged.

| Final result | Reason for acceptance | Interpretation |
|---|---|---|
| POINT | FLANK_BOUNDED | One longest run and a verified primary interval |
| COUNT_ONLY | CONSENSUS20 | The count and all maximal positions agree across the original boundary candidates |
| COUNT_ONLY | LEFT_EDGE_1BP | One complete run after verifying a clipped first base at the reference-left edge |
| COUNT_ONLY | TIED_MAXIMA | All maximal positions retained, count once. The prior interval remains available for review |

Use `result=POINT` for interval or structure analyses. Use `position_status=UNIQUE` together with the acceptance flag when analysis requires a single position. Never split a tied row into independent samples. `accepted_runs` is a list of observed co-maxima. It does not identify which of two adjacent tracts is biologically intended. A held row may report diagnostic values without contributing to the accepted total.

## Evidence rules

The one-base correction is evaluated only after the 20 bp boundary check returns different runs. In reference-forward orientation the right boundary is fixed and candidate starts span at most two bases. The base immediately before the latest start must itself be a candidate start. The interval from that base to the right boundary must contain only complete copies of the motif, with at least three copies and at least 20 readable bases on each side. The motif must have at least two bases. The latest candidate loses exactly one copy and retains the other copies. All candidates must recover precisely the same maximal run by following exact contiguous copies. No run outside the candidate envelope can be added. A passed count leaves the gap and its annotation unset. The name describes a one-base boundary discrepancy and does not identify a true substitution.

For ties, the primary pair must have stable endpoints at every successful width. All tied maxima must be non-overlapping, closed, at least two copies long and intersect the projected target. Recounting across the endpoints, the wider screen and the projected screen must reproduce every maximum. The only permissible earlier warnings are the tie, the related multiple-position flag and a change in review status after motif rotation. An actual disjoint shift, a weak seed or a range of two or more units remains disqualifying. Existing mapping, strand, block, opposite placement, competing locus, alternative definition and read-level collision checks remain in force. Ambiguous sequence or duplicate evidence cannot provide a new count. Previously accepted counts have priority.

The optional splice reader requires proof of every verified tied span in the same aligned target block. Other historical rules for unverified ties remain active.

## Paired evaluation

Local HTT data were processed with identical FASTQ, projected intervals, alignment and initial caller records. The 2,122-read set gained 4 left-edge and 24 tied counts (1,515 to 1,543), with no loss or change of earlier accepted results. The separate 988 reads enriched for long runs retained 849 accepted counts. These are selected RNA read sets. Neither the mapping quality across the entire genome nor biological ground truth was assessed.

In 273 synthetic HTT reads, `minimap2 -A 2` gave 267 accepted exact observations and six held exact observations. The standard mapping gave 179 accepted exact observations and omitted the entire 100-copy group from quantitative acceptance. In the 1,652 short-context stress set there were two discordant counts in each build, representing both orientations of one sequence. The 870 boundary substitution conditions yielded 824 correct counts with complete positions. The unchanged control is separate. There were still seven accepted intervals one base longer than designed.

A separate challenge contains 2,424 oriented reads. The nominal target excludes an additional repeat, even when both blocks lie within the same flanks. Among 1,920 reads with an intervening flank segment, the number accepted rose from 98 to 242, all exact. Among 504 reads with an internal decoy, 170 discordant counts persisted and 16 new observations had the correct count plus an additional equally long position. These 16 are marked TIED_MAXIMA. The internal design is intrinsically ambiguous. For example, the same CAG9–CAA–CAG9 sequence can be labeled as an interrupted tract or two intended targets. The designed mixture, paired orientations and shared sequences across tests preclude pooling rates across fixtures.

## Full ENCSR307SHM comparison

We reran measurement and splice analysis on the same 5,312,696 input reads, reusing the original v0.6.0 mapping and general caller outputs across 144 partitions. Both builds used GENCODE v50. We paired 8,189,502 candidate records by read, target and evidence. One read can contribute to several targets. Percentages below use candidate records as the denominator.

| Measurement | dev9 | dev10 | Change |
|---|---:|---:|---:|
| Accepted counts | 1,613,423 (19.70%) | 1,631,652 (19.92%) | +18,229 |
| POINT | 1,515,709 | 1,515,709 | 0 |
| COUNT_ONLY | 97,714 | 115,943 | +18,229 |
| HELD | 2,686,872 | 2,673,942 | −12,930 |
| UNRESOLVED | 3,889,207 | 3,883,908 | −5,299 |

All gains occurred outside the 80-interval panel. The left-edge check recovered 5,299 unresolved counts. Another 12,930 records previously held for review qualified with tied maxima. Every previously accepted count kept its value and all its positions. The primary intervals and observed structures were unchanged. Every newly accepted run overlapped its projected target. Projection overlap cannot distinguish adjacent blocks within that target or establish molecular accuracy.

The panel had 2,574 read–target pairs at 45 active intervals. Both builds accepted 371 counts and linked 250 pairs to at least one qualifying splice junction. HTT contributed 17 candidate pairs, nine accepted counts and nine linked pairs. The HTT subset in this run differs from the selected local sets above.

The dev10 reporting step took 1,250 seconds with 12 workers. This time excludes mapping, core calling, splice analysis and comparison. The [v0.6.0 performance report](release/VALIDATION_v0.6.0.md) covers a different set of steps.
