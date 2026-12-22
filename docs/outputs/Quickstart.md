# Reading an RNA-TR-Scout v0.6.1.dev5 report

[One-sided mapping in dev5](../VALIDATION_DEV5.md) · The original sizing label is retained. Use the final acceptance flag after checking both flanks and both ends of the run.

**[Dev10](../VALIDATION_DEV10.md)** · Filter `repeat_measurements.tsv.gz` on `accepted_count_once=1`. Use `accepted_count` and `accepted_runs` once per accepted record. Select `result=POINT` in the unified report for primary interval analysis. A verified one-base recovery or a verified tie contributes one `COUNT_ONLY` observation. A tie retains every longest position.

**[Repeat structure](../../extras/repeat_structure/README.md)** · Open `report/structure/read_structure.tsv` for the observed sequence and model estimates. The four structure tables are included automatically. [Column order](structure_headers.tsv)

[Detailed guide](README.md) · [Column definitions and examples](fields.tsv) · [Optional 20 bp review](../VALIDATION_20BP.md)

## Start with the sample

The **bounded count for a specified motif** (`specified_repeat_count`) is the maximum number of consecutive complete copies of the specified motif in the measurement interval. If several runs tie for the maximum, `specified_runs` lists all their positions.

Open `report/locus_summary.tsv`. Choose a sample, catalog interval, motif and `metric`. The general metric (`LONGEST_EXACT_IN_GAP`) uses the motif selected during screening. The panel metric (`SPECIFIED_LONGEST_EXACT_IN_GAP`) uses the motif specified by the catalog. **The same read can contribute to both metrics. Never add their counts.**

- `observed` counts distinct reads with candidates in that row. `measured` counts numerical results for the interval measurement, including values under review. `qc_pass` refers to interval QC. Both exclude COUNT_ONLY.
- `confirmed` counts reads that also passed further checks. General measurements require evidence for both repeat ends. Counts for the specified motif also require alignment and flank placement checks.
- `accepted_reads` equals `bounded_point + count_only`. Use `accepted_median` and `accepted_max` for accepted counts. The `caller_` columns preserve the earlier sizing labels. A dot indicates an unavailable or inapplicable value.
- `specified_motif_panel.tsv` lists all 80 registered intervals. Distinguish `MANUAL_REVIEW` from `NO_ELIGIBLE_CANDIDATE`. Neither establishes a normal repeat length.

## Historical HTT example from before dev4

The following examples use the earlier 25/20 bp short test and caller classifications. Dev5 uses one 20 bp placement per side. The legacy `short_wide_*` and `short_narrow_*` fields mirror this single test. The standard 100/50 bp test remains unchanged.

### Why two reads with 44 copies can have different decisions

Open `long_repeats.tsv` for candidates with **at least two complete copies and either 30 or more copies or a length of at least 90 bp**, including unresolved observations. These HTT reads align in reverse orientation, so the reference motif CAG appears as CTG. Read coordinates are zero-based and exclude the end.

| Read | CTG run | Interpretation for the specified motif |
|---|---|---|
| A | 44 copies, [9638, 9770) | Both short flank lengths placed the same boundaries. Catalog reconciliation resolved the overlap. `PASS_SHORT` counts once for the panel metric. The general decision remains `REVIEW`. |
| B | 44 copies, [9738, 9870) | The right 25 bp flank did not meet the placement criteria. A 20/18 bp retry produced a `DIAGNOSTIC` observation. Both decisions remain `UNRESOLVED`. |
| C | 83 copies, [9680, 9929) | The run passed quality checks for both metrics. The upstream right-censoring flag keeps it in `LOWER_BOUND` even though both ends were subsequently observed. |

In dev5, select `accepted_count_once=1` in `specified_motif_measurements.tsv.gz` for the panel. Use `count_status=POINT` to restrict this selection to verified intervals. RNA observations alone cannot establish a DNA genotype.

## Follow up exploratory findings

- `additional_repeats.tsv.gz` contains unmatched FASTQ tracts with a shortest period of 2–6 bases and at least 90 bp in complete units. Their genomic origin requires review.
- Keep `read_links/` private and intact. The optional splice step writes a separate `review.html`. Check `analysis_n` in `reads.tsv.gz` and `pass_joint=1` in `junctions.tsv.gz`. Multiple junctions can occur on one read. Co-occurrence alone cannot establish causation.
