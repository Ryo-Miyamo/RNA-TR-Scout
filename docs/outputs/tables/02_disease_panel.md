# `report/specified_motif_panel.tsv`

[All tables](../index.md) · [Examples](../README.md)



Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `sample_id` | Sample identifier. Use run_id to distinguish repeated analyses of the same sample. | `Sample01` |
| 2 | `gene` | Gene linked to the registered interval. Use target_region_id to distinguish multiple intervals in one gene. | `HTT` |
| 3 | `target_region_id` | Interval identifier within the catalog. HD_HTT identifies the STRchive entry for HTT. In specified_motif_measurements.tsv.gz this maps to primary_id. | `HD_HTT` |
| 4 | `panel_status` | CANDIDATE_PRESENT means an eligible candidate for the specified motif exists. NO_ELIGIBLE_CANDIDATE means none qualified for this automatically assessed interval. MANUAL_REVIEW identifies an interval requiring separate assessment. The last two states have dots in count and measurement fields. | `CANDIDATE_PRESENT` |
| 5 | `target_chrom` | GRCh38 chromosome or sequence name of the registered interval. | `chr4` |
| 6 | `target_start` | Zero-based inclusive start of the registered genomic interval, in bases. Read coordinates are reported separately. | `3074876` |
| 7 | `target_end` | Exclusive end of the registered genomic interval, in bases. The example spans 3,074,933 minus 3,074,876, or 57 bp. A repeat on a read can be longer. | `3074933` |
| 8 | `motif_ref_forward` | Designated repeat unit in the forward genomic orientation on GRCh38. See specified_motif_tx in specified_motif_measurements.tsv.gz for transcript orientation. | `CAG` |
| 9 | `region` | Location assigned in the catalog. CDS means coding sequence. A 5-prime or 3-prime UTR is an untranslated region. The remaining labels identify an intron, another region, a locus outside the representative transcript or an unspecified representative transcript. The transcript observed in a read can differ. | `CDS` |
| 10 | `metric` | SPECIFIED_LONGEST_EXACT_IN_GAP on every row. The longest uninterrupted repeat count is the maximum number of consecutive complete copies of the specified motif between the flanks. | `SPECIFIED_LONGEST_EXACT_IN_GAP` |
| 11 | `observed` | Number of distinct reads with candidates for the specified motif at this interval, including review and unresolved reads. A dot indicates no eligible candidate or a manually assessed interval. | `238` |
| 12 | `measured` | Number of observed reads with a numeric specified_repeat_count, including values under review. Excludes values obtained only through a retry. | `203` |
| 13 | `qc_pass` | Number of reads with specified_count_once=1. Includes point estimates and lower bounds that passed quality checks. Use confirmed for the subset passing additional checks. | `169` |
| 14 | `confirmed` | Number of reads that passed quality checks and the additional repeat-end, alignment and flank placement checks. Includes point estimates and lower bounds with attribution=SUPPORTED_OBSERVED. | `165` |
| 15 | `point` | Number of reads that passed quality checks and were classified as POINT because upstream sizing_status was EXACT_SPAN. Includes reads that may have failed additional checks. | `17` |
| 16 | `point_median` | Median repeat count among point estimates that passed quality checks. Uses the pooled frequency distribution across shards and averages the middle two values for an even sample size. A dot means no point estimates or no distribution. | `40` |
| 17 | `point_max` | Largest point estimate in repeat units among reads that passed quality checks. Excludes lower bounds and review calls. A dot means no qualifying value. | `42` |
| 18 | `lower_bound` | Number of reads that passed quality checks and have LOWER_BOUND in the upstream sizing status. Interpret each as at least the observed copy count. Additional endpoint evidence preserves this classification. | `152` |
| 19 | `lower_bound_max` | Largest lower bound in repeat units among reads that passed quality checks. A value of 83 indicates a read with at least 83 copies. The true maximum remains uncertain. A dot means no qualifying value. | `83` |
| 20 | `review` | Number of reads with specified_decision=REVIEW. Competing evidence may prevent acceptance even with a numeric value. | `34` |
| 21 | `unresolved` | Number of reads with specified_decision=UNRESOLVED. A retry can yield a provisional value without changing this count. Repeat length remains unknown. | `35` |
| 22 | `candidate_rows` | Number of candidate rows for the specified motif. Equals observed when candidates are present because each read contributes once per interval. | `238` |
| 23 | `run_id` | Analysis run identifier. Match this and sample_id across tables. | `Run01` |
