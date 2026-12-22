# `report/measurements/shard_NNN/locus_summary.tsv`

[All tables](../index.md) · [Examples](../README.md)

This is a shard-level table. The sample totals are in `report/`. Some files precede the multi-segment checks and can have different columns from the merged outputs.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `sample_id` | Sample identifier. Use run_id to distinguish repeated analyses of the same sample. | `Sample01` |
| 2 | `gene` | Gene assigned to the panel interval or its comparator. A dot indicates no linked gene label. One gene can have several registered intervals. | `HTT` |
| 3 | `disease_panel` | CATALOG80 identifies a panel interval, COMPARATOR an alternative registration, MISMATCH an ID with conflicting coordinates and a dot an unrelated entry. General rows can also carry CATALOG80. Check metric. | `CATALOG80` |
| 4 | `target_source` | Catalog supplying the interval, either STRchive or TRExplorer. Use together with target_region_id. | `STRchive` |
| 5 | `target_region_id` | Interval identifier within the catalog. HD_HTT identifies the STRchive entry for HTT. In specified_motif_measurements.tsv.gz this maps to primary_id. | `HD_HTT` |
| 6 | `target_chrom` | GRCh38 chromosome or sequence name of the registered interval. | `chr4` |
| 7 | `target_start` | Zero-based inclusive start of the registered genomic interval, in bases. Read coordinates are reported separately. | `3074876` |
| 8 | `target_end` | Exclusive end of the registered genomic interval, in bases. The example spans 3,074,933 minus 3,074,876, or 57 bp. A repeat on a read can be longer. | `3074933` |
| 9 | `metric` | General measurement in this shard. Longest uninterrupted run of complete general motif units between flanks. | `LONGEST_EXACT_IN_GAP` |
| 10 | `motif_ref_forward` | Repeat unit in the forward genomic orientation. General rows use the measured unit and rows for the specified motif use the designated unit. Reverse-strand reads can contain CTG for a CAG reference motif. Transcript orientation may differ. | `CAG` |
| 11 | `observed_reads` | Distinct reads with at least one candidate for this catalog interval and general motif in the shard. Multiple candidates on one read count once. | `238` |
| 12 | `measured_reads` | Reads with at least one numerical run_units value, including results under review. | `203` |
| 13 | `supported_reads` | Reads accepted for general counting after resolving conflicts and suppressing duplicates. | `80` |
| 14 | `point_reads` | Supported reads with the original length class POINT. | `9` |
| 15 | `lower_bound_reads` | Supported reads with the original length class LOWER_BOUND. | `71` |
| 16 | `other_class_reads` | Supported reads with a length class other than POINT or LOWER_BOUND. | `0` |
| 17 | `review_reads` | Reads with conflicting candidates or at least one unsupported candidate, excluding reads whose candidates are all unresolved. | `123` |
| 18 | `unresolved_reads` | Reads for which every candidate in this group is UNRESOLVED. | `35` |
| 19 | `point_median` | Median repeat count among point estimates that passed quality checks. Uses the pooled frequency distribution across shards and averages the middle two values for an even sample size. A dot means no point estimates or no distribution. | `40` |
| 20 | `point_max` | Largest point estimate in repeat units among reads that passed quality checks. Excludes lower bounds and review calls. A dot means no qualifying value. | `42` |
| 21 | `lower_bound_max` | Largest lower bound in repeat units among reads that passed quality checks. A value of 83 indicates a read with at least 83 copies. The true maximum remains uncertain. A dot means no qualifying value. | `83` |
| 22 | `review_screen_max` | Largest screen_units among rows under review, unresolved rows and supported rows copied for a position warning. | `79` |
| 23 | `review_extended_max` | Largest extended_units among general candidates withheld for review or left unresolved. | `79` |
| 24 | `review_marker14_max` | Legacy maximum for candidates reviewed using fixed markers. Unused in version 0.6.0. | `.` |
| 25 | `review_provisional_max` | Largest supplementary review_units count among general candidates withheld for review or left unresolved. | `65` |
| 26 | `ref_exact_units` | Longest uninterrupted copy count in the reference. General rows scan the registered interval. Rows for the specified motif use the catalog value local_max_n. Interruptions and partial units can reduce the count. A dot means unavailable. | `19` |
| 27 | `ref_span_bp` | Width of the reference interval in bp, calculated as target_end minus target_start. | `57` |
| 28 | `catalog_role` | PRIMARY identifies a panel interval with a registered comparator and REFERENCE the remaining panel intervals. Alternatives are NESTED inside the interval, COVERS if enclosing it, or IDENTICAL for equal coordinates. Other values are COORDINATE_MISMATCH and OTHER. | `PRIMARY` |
| 29 | `catalog_base` | Identifier of the corresponding panel entry for this target or comparator. A dot indicates no matching entry. | `HD_HTT` |
| 30 | `base_motif` | Motif of the corresponding panel interval on the forward reference strand. | `CAG` |
| 31 | `base_transcript_motif` | Motif specified by the panel in transcriptional orientation. The orientation on the original read may differ. | `CAG` |
| 32 | `base_ref_local_units` | Longest uninterrupted run of the specified motif in the reference sequence for the panel interval, in complete copies. | `19` |
| 33 | `base_ref_Q_blocks` | Catalog annotation of glutamine blocks in the reference sequence. These values cannot be used as uninterrupted CAG counts on a read. | `21` |
| 34 | `run_id` | Analysis run identifier. Match this and sample_id across tables. | `Run01` |
| 35 | `duplicate_only_reads` | Reads for which all candidates in the group met the quality criteria but none was selected as the representative after duplicate suppression. | `0` |
| 36 | `standard_reads` | Supported reads accepted with the standard 100 and 50 bp flank pair. | `0` |
| 37 | `short_reads` | Supported reads accepted with the short 25 and 20 bp flank pair. | `80` |
| 38 | `conflict_reads` | Reads with candidates that disagree on strand, run positions or counts, interval boundaries, length class, extension or support status. | `0` |
| 39 | `supported_with_position_warning` | Supported reads also copied to the review table because of a position warning. | `0` |
| 40 | `extended_reads` | Reads with at least one general candidate whose extra_units value is positive. | `7` |
| 41 | `provisional_reads` | Reads with at least one candidate carrying trial_status PAIR20_18. | `0` |
| 42 | `marker14_review_reads` | Legacy read count for warnings from fixed markers. Unused in version 0.6.0. | `0` |
| 43 | `candidate_rows` | Candidate rows before grouping by read. Can exceed observed for the general metric. Rows for the specified motif have one candidate per read per interval. | `238` |
| 44 | `point_histogram` | Point estimates that passed quality checks, in ascending order as copies:reads. Frequencies sum to point. A dot means no point estimates or no distribution data. | `36:1,37:3,38:2,39:1,40:2,41:2,42:6` |
| 45 | `lower_bound_histogram` | Lower bounds that passed quality checks, in ascending order as minimum_copies:reads. Frequencies sum to lower_bound. A dot means no lower bounds or no distribution data. | `36:6,37:1,38:6,39:1,40:11,41:15,42:7,43:12,44:9,46:2,48:1,49:1,50:2,51:2,53:1,55:2,58:1,60:1,61:5,62:3,63:3,64:8,65:10,66:6,67:10,68:7,69:9,70:6,71:1,75:1,79:1,83:1` |
