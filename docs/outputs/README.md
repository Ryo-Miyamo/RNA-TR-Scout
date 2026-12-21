# Reading RNA-TR-Scout v0.6.0 results

[Quick start](Quickstart.md) · [Search offline](guide.html) · [53 tables](index.md) · [Field dictionary](fields.tsv) · [HTT examples](examples.tsv)

[Locus summaries](loci.md) · [Long repeats](long.md) · [General calls](general.md) · [Disease calls](disease.md) · [FASTQ and segments](multi.md) · [Core tables](core.md) · [Splicing](splice.md) · [QC and tracing](qc.md)

**Open `report/locus_summary.tsv` first.** Select a sample, locus and `metric`. Check how many reads contributed to the summary before interpreting a repeat count. The paths below assume `rnatr-scout run --with-report --output-mode compact`. With the separate `report` command, start in the output directory you specified.

| Question | Start here | What to look for |
|---|---|---|
| How many reads support the result? | `locus_summary.tsv` | Follow `observed`, `measured`, `supported` and `confirmed`. Separate point estimates from lower bounds. |
| Did the screen cover a particular disease interval? | `disease_panel.tsv` | Check `panel_status`, then look up individual reads in `disease_measurements.tsv.gz`. |
| Could I have missed a long repeat? | `long_repeats.tsv` | Read `flag_n` together with `flag_bp`, `flag_source`, `flag_evidence` and `flag_runs`. Include unresolved observations in a search. |
| Were there repeat sequences outside that list? | `additional_repeats.tsv.gz` | Use `read_id` and bounds `a` and `b` to locate the sequence. The genomic origin is unassigned. |
| Why was a general call held for review? | `review_candidates.tsv.gz` and `supported_repeats.tsv.gz` | Check `decision`, `count_once`, `review_copy` and `view_reason`. Some entries appear in both tables. |
| Is a long span one uninterrupted run? | `multisegment_review.tsv.gz` | Compare the outer span, the sum of segment lengths and the length of the continuous repeat. |
| Which junctions occur on the same read? | Optional splice output, `review.html` and `reads.tsv.gz` | Check `analysis_n` and inspect `pass_joint` in `junctions.tsv.gz`. |

A **read** is one sequenced molecule's recorded sequence. A **locus** is a place in the reference genome. A **catalog** records intervals and their repeat units. Two catalogs can give the same locus different boundaries. A **candidate** links a read to a possible repeat at a particular interval. One read can generate several candidates.

## Why does only one of two 44-copy reads count?

These three examples come from HTT reads. A, B and C replace the original identifiers. The reference motif is CAG. All three reads align in reverse orientation, so the sequence in the original FASTQ is CTG. A disease-specific result uses the catalog's specified motif. It does not establish a DNA genotype or a clinical diagnosis.

| Field | Read A | Read B | How to interpret it |
|---|---|---|---|
| `flag_n` and `flag_bp` | 44 and 132 | 44 and 132 | Each read contains 44 uninterrupted copies of a three-base unit. |
| `flag_runs` | 9638-9770 | 9738-9870 | Coordinates on each original read. The first base is 0 and the end is excluded. |
| `flag_source` | DISEASE_GAP | DISEASE_SHORT20 | A came from the primary flank pair. B came from a retry. |
| `flag_evidence` | SUPPORTED_CALL | DIAGNOSTIC | A's displayed count contributes to a support tally. B's is for inspection. |
| `decision` and `count_once` | REVIEW and 0 | UNRESOLVED and 0 | Neither enters the general support tally. |
| `disease_decision` and `disease_count_once` | SHORT_SUPPORT and 1 | UNRESOLVED and 0 | Only A enters the disease-specific tally. |
| `disease_n` and `disease_short20_n` | 44 and `.` | `.` and 44 | B has a retry value only. |
| `position_flag` | AGREE | AGREE | Two sequence searches select the same single run on each read. |
| `attribution` | SUPPORTED_OBSERVED | HELD | A passes the additional checks linking the observation to the locus. |
| `measurement_class` | LOWER_BOUND | LOWER_BOUND | Both retain an upstream warning. Neither belongs in a point-estimate distribution. |

### 1. Locate the two flanks on the read

The **flanks** are reference sequences immediately to the left and right of the interval. The software searches the read for both. Their inner edges define the gap to measure. Here `GAP` refers to the sequence between those edges.

The standard test uses 100 bases on each side and repeats the placement with 50. The short test uses 25 and 20. **SHORT_SUPPORT refers to the length of the flanks.** Even an 83-copy repeat can qualify. The separate `SHORT20` retry uses 20 and 18 bases.

| Field in `flanks_LOCAL_ONLY.tsv.gz` | A | B |
|---|---|---|
| `std_pair_status` | BLOCK_SHORT | BLOCK_SHORT |
| `short_wide_status` | PLACED | OK_WEAK |
| `short_narrow_status` | PLACED | PLACED |
| `short_pair_status` | PAIRED | WIDE_OK_WEAK |

Neither alignment block provided enough space for the standard pair. For A, both short placements gave inner edges 9,638 and 9,770. The interval spans 132 bases, exactly 44 copies of CTG.

B needed another check near the alignment end (`TERMINAL_RECHECK`). The left 25-base flank passed, but the right flank exceeded the error tolerance. Placement with 20 bases succeeded. This left only one of the two required placements, so `unresolved_reason=WIDE_ONE_WEAK` and `disease_reasons=NO_PRIMARY_GAP`. The retry recovered 44 copies. Keeping that observation visible lets a researcher investigate it without counting it as supported. `DIAGNOSTIC` refers to software inspection.

### 2. Why does A still say REVIEW?

STRchive registers the interval on chromosome 4 at `[3074876,3074933)`. A second catalog registers `[3074876,3074968)`. The entries share a start but span 57 and 92 bases. Both point to the same read sequence in A. This triggered `review_reasons=OVERLAPPING_CATALOG` for the general measurement.

The disease-specific check recounted both entries in the same orientation with the same specified motif. The copy count and positions of the longest runs agreed. Look for `resolution=SAME` and `rival_recheck=CLEAR` in `disease_measurements.tsv.gz`. A also passed the other required checks. The general and disease-specific decisions stay separate.

### 3. What agrees when position_flag is AGREE?

The alignment maps the registered interval onto read coordinates. This **projection** is `[9638,9695)` for A. Adding 100 bases on each side gives the search window `[9538,9795)` in this example. The window can vary by candidate and read end.

- `screen_units` counts the longest uninterrupted run found in the search. A has 44 copies at `[9638,9770)`.
- `projected_units` considers only runs overlapping the projection by at least one base. It counts the entire run that qualifies. A still has 44 copies even though the projection spans only 57 bases.
- Both searches chose the same unique run. That explains `AGREE`. The projection and the run have different right edges. B also has `AGREE`, but its flank check failed.

### 4. Why is C a lower bound even with both ends visible?

For C, `flag_runs=9680-9929` gives 249 bases or 83 CTG copies. Its projection was `[9680,9737)` and its initial search window was `[9580,9837)`. The software followed the continuing motif past the window edge to 9,929. Both short flank placements agreed with the run. Both measurements received `SHORT_SUPPORT`.

The earlier sizing step reported `LOWER_BOUND_RIGHT_CENSORED`. The later check saw both ends (`native_end_check=BOTH_ENDS_SEEN`). The output preserves both observations. Report 83 as a lower bound in this classification. Do not use it in the point-estimate median.

## Decide what to count

- `decision` gives the technical verdict. `count_once=1` selects a contribution to the general tally. `disease_decision` and `disease_count_once` do the same for the disease-specific tally. A value of 1 in both columns still describes one read. Never add these two tallies.
- For disease-specific point estimates that pass additional locus checks, filter `disease_measurements.tsv.gz` on **all three** conditions `disease_count_once=1`, `attribution=SUPPORTED_OBSERVED` and `measurement_class=POINT`. Summarize `disease_n`. Keep lower bounds and held candidates separately for discovery.
- If an observation is missing from a tally, inspect `review_reasons`, `disease_reasons`, `unresolved_reason` and `trial_reasons`. A dot (`.`) indicates an unavailable, inapplicable or untested value. Zero is a recorded value. `NOT_UNRESOLVED` also applies to rows under review.
