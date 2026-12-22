# Reading RNA-TR-Scout v0.6.1.dev10 results

**[New in dev10](../VALIDATION_DEV10.md)** · For each read and locus select `accepted_count_once=1` and use `accepted_count`. `COUNT_ONLY` includes `CONSENSUS20`, `LEFT_EDGE_1BP` and `TIED_MAXIMA`. Count each row once even if `accepted_runs` contains multiple spans. Only `POINT` enters the primary interval distribution. Earlier decision fields describe preliminary steps.

**[New in dev9](../VALIDATION_DEV9.md)** · Use `gap_motif_purity` for complete exact motif coverage and `gap_base_identity` for matching alignment columns between flanks. `caller_purity` is the original local alignment statistic.

**[New in dev8](../VALIDATION_DEV8.md)** · For a possible terminal insertion or deletion check `structure_review` and the local edit costs. A count can be accepted while a structural interpretation remains uncertain.

**[New in dev7](../VALIDATION_DEV7.md)** · The unified table now displays word counts, residual fragments, optimal template limits and transcript-oriented sequence for both general and panel loci. Check `tx_source` for the strand evidence.

[One-sided mapping in dev5](../VALIDATION_DEV5.md) · The original sizing label is retained. Use the final acceptance flag after checking both flanks and both ends of the run.

**Dev5** · Select `accepted_count_once=1` in `repeat_measurements.tsv.gz` and summarize `accepted_count`. The `accepted_runs` field gives the positions on the original read. Use `count_status=POINT` for a verified interval. For the original `CONSENSUS20` path, every candidate interval gives the same count and set of longest runs, but the exact boundaries remain unresolved.

**[Repeat structure](../../extras/repeat_structure/README.md)** · Open `report/structure/read_structure.tsv` for the observed sequence and model estimates. The four structure tables are included automatically. [Column order](structure_headers.tsv)

[Quick start](Quickstart.md) · [Search offline](guide.html) · [Table index](index.md) · [Field dictionary](fields.tsv) · [HTT examples](examples.tsv)

[Locus summaries](loci.md) · [Long repeats](long.md) · [General calls](general.md) · [Uninterrupted repeat counts](disease.md) · [FASTQ and segments](multi.md) · [Core tables](core.md) · [Splicing](splice.md) · [QC and tracing](qc.md)

**Open `report/locus_summary.tsv` first.** Select a sample, locus and `metric`. Check how many reads contributed to the summary before interpreting a repeat count. The paths below assume `rnatr-scout run --with-report --output-mode compact`. With the separate `report` command, start in the output directory you specified.

The [optional 20 bp review](../VALIDATION_20BP.md) adds `repeat_count_review20.tsv.gz` when you use `--review20`. Dev5 runs its short search and consensus checks by default. This optional table adds diagnostic detail and leaves the accepted counts unchanged.

| Question | Start here | What to look for |
|---|---|---|
| How many reads passed quality checks? | `locus_summary.tsv` | Use `accepted_reads`, `accepted_median` and `accepted_max`. The accepted total equals `bounded_point + count_only`. |
| Did the screen cover a particular panel interval? | `specified_motif_panel.tsv` | Check `panel_status`, then look up individual reads in `specified_motif_measurements.tsv.gz`. |
| Could I have missed a long repeat? | `long_repeats.tsv` | Read `flag_n` together with `flag_bp`, `flag_source`, `flag_evidence` and `flag_runs`. Include unresolved observations in a search. |
| Were there repeat sequences outside that list? | `additional_repeats.tsv.gz` | Use `read_id` and bounds `a` and `b` to locate the sequence. The genomic origin is unassigned. |
| Why was a general call held for review? | `review_candidates.tsv.gz` and `qc_pass_repeats.tsv.gz` | Check `decision`, `count_once`, `review_copy` and `view_reason`. Some entries appear in both tables. |
| Is a long span one uninterrupted run? | `multisegment_review.tsv.gz` | Compare the outer span, the sum of segment lengths and the length of the continuous repeat. |
| Which junctions occur on the same read? | Optional splice output, `review.html` and `reads.tsv.gz` | Check `analysis_n` and inspect `pass_joint` in `junctions.tsv.gz`. |

A **read** is one sequenced molecule's recorded sequence. A **locus** is a place in the reference genome. A **catalog** records intervals and their repeat units. Two catalogs can give the same locus different boundaries. A **candidate** links a read to a possible repeat at a particular interval. One read can generate several candidates.

## Historical HTT example from before dev4

The following examples use the earlier 25/20 bp short test and caller classifications. Dev5 uses one 20 bp placement per side. The legacy `short_wide_*` and `short_narrow_*` fields mirror this single test. The standard 100/50 bp test remains unchanged.

### Why does only one of two 44-copy reads count?

These three examples come from HTT reads. A, B and C replace the original identifiers. The panel entry specifies CAG as the reference motif. All three reads align in reverse orientation, so the sequence in the original FASTQ is CTG.

The **longest uninterrupted repeat count** (`specified_repeat_count`) is the maximum number of consecutive complete copies of the specified motif in the measurement interval. If several runs tie for the maximum, `specified_runs` lists all their positions. The result cannot establish a DNA genotype or a clinical diagnosis.

| Field | Read A | Read B | How to interpret it |
|---|---|---|---|
| `flag_n` and `flag_bp` | 44 and 132 | 44 and 132 | Each read contains 44 uninterrupted copies of a three-base unit. |
| `flag_runs` | 9638-9770 | 9738-9870 | Coordinates on each original read. The first base is 0 and the end is excluded. |
| `flag_source` | SPECIFIED_GAP | SPECIFIED_SHORT20 | A came from the primary flank pair. B came from a retry. |
| `flag_evidence` | QC_PASS | DIAGNOSTIC | A's displayed count contributes to the number of reads passing quality checks. B's is for inspection. |
| `decision` and `count_once` | REVIEW and 0 | UNRESOLVED and 0 | Neither enters the general tally of reads passing quality checks. |
| `specified_decision` and `specified_count_once` | PASS_SHORT and 1 | UNRESOLVED and 0 | Only A enters the tally for the specified motif. |
| `specified_repeat_count` and `specified_short20_n` | 44 and `.` | `.` and 44 | B has a retry value only. |
| `position_flag` | AGREE | AGREE | Two sequence searches select the same single run on each read. |
| `attribution` | SUPPORTED_OBSERVED | HELD | A passes the additional checks linking the observation to the locus. |
| `measurement_class` | LOWER_BOUND | LOWER_BOUND | Both retain an upstream warning. Neither belongs in a point-estimate distribution. |

### 1. Locate the two flanks on the read

The **flanks** are reference sequences immediately to the left and right of the interval. The software searches the read for both. Their inner edges define the gap to measure. Here `GAP` refers to the sequence between those edges.

In the historical run, the standard test used 100 and 50 bases on each side. The short test used 25 and 20. **PASS_SHORT refers to the length of the flanks.** Even an 83-copy repeat can qualify. The separate `SHORT20` retry uses 20 and 18 bases.

| Field in `flanks_LOCAL_ONLY.tsv.gz` | A | B |
|---|---|---|
| `std_pair_status` | BLOCK_SHORT | BLOCK_SHORT |
| `short_wide_status` | PLACED | OK_WEAK |
| `short_narrow_status` | PLACED | PLACED |
| `short_pair_status` | PAIRED | WIDE_OK_WEAK |

Neither alignment block provided enough space for the standard pair. For A, both short placements gave inner edges 9,638 and 9,770. The interval spans 132 bases, exactly 44 copies of CTG.

B needed another check near the alignment end (`TERMINAL_RECHECK`). The left 25-base flank passed, but the right flank exceeded the error tolerance. Placement with 20 bases succeeded. This left only one of the two required placements, so `unresolved_reason=WIDE_ONE_WEAK` and `specified_reasons=NO_PRIMARY_GAP`. The retry recovered 44 copies. Keeping that observation visible lets a researcher investigate it without counting it as a result that passed quality checks. `DIAGNOSTIC` refers to software inspection.

### 2. Why does A still say REVIEW?

STRchive registers the interval on chromosome 4 at `[3074876,3074933)`. A second catalog registers `[3074876,3074968)`. The entries share a start but span 57 and 92 bases. Both point to the same read sequence in A. This triggered `review_reasons=OVERLAPPING_CATALOG` for the general measurement.

Scout recounted both entries in the same orientation using the motif specified by the panel entry. The copy count and positions of the longest runs agreed. Look for `resolution=SAME` and `rival_recheck=CLEAR` in `specified_motif_measurements.tsv.gz`. A also passed the other required checks. Scout reports separate decisions for the general motif and the motif specified by the panel.

### 3. What agrees when position_flag is AGREE?

The alignment maps the registered interval onto read coordinates. This **projection** is `[9638,9695)` for A. Adding 100 bases on each side gives the search window `[9538,9795)` in this example. The window can vary by candidate and read end.

- `screen_units` counts the longest uninterrupted run found in the search. A has 44 copies at `[9638,9770)`.
- `projected_units` considers only runs overlapping the projection by at least one base. It counts the entire run that qualifies. A still has 44 copies even though the projection spans only 57 bases.
- Both searches chose the same unique run. That explains `AGREE`. The projection and the run have different right edges. B also has `AGREE`, but its flank check failed.

### 4. Why is C a lower bound even with both ends visible?

For C, `flag_runs=9680-9929` gives 249 bases or 83 CTG copies. Its projection was `[9680,9737)` and its initial search window was `[9580,9837)`. The software followed the continuing motif past the window edge to 9,929. Both short flank placements agreed with the run. Both measurements received `PASS_SHORT`.

The earlier sizing step reported `LOWER_BOUND_RIGHT_CENSORED`. The later check saw both ends (`native_end_check=BOTH_ENDS_SEEN`). The output preserves both observations. That historical classification counted 83 as a lower bound. For a new dev5 analysis use the final acceptance flag.

## Decide what to count in dev5

- `decision` reports the quality assessment. `count_once=1` selects a contribution to the general tally. `specified_decision` and `specified_count_once` play the same roles for the specified motif. A value of 1 in both columns still describes one read. Never add these two tallies.
- For panel counts, select `accepted_count_once=1` in `specified_motif_measurements.tsv.gz`. Use `count_status=POINT` to require a verified interval. `COUNT_ONLY` can qualify even when the original `specified_decision` remains `UNRESOLVED`. The dev3 point-only workflow excluded these consensus counts.
- If an observation is missing from a tally, inspect `review_reasons`, `specified_reasons`, `unresolved_reason` and `trial_reasons`. A dot (`.`) indicates an unavailable, inapplicable or untested value. Zero is a recorded value. `NOT_UNRESOLVED` also applies to rows under review.
