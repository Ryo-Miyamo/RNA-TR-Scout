# `report/measurements/shard_NNN/disease_split.tsv`

[All tables](../index.md) · [Examples](../README.md)

This is a shard-level table. The sample totals are in `report/`. Some files precede the multi-segment checks and can have different columns from the merged outputs.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `gene` | Gene associated with the disease panel entry. Use primary_id to distinguish multiple registered intervals for one gene. | `HTT` |
| 2 | `primary_id` | Identifier of the primary STRchive interval. This ID stays fixed when there are several comparison entries. | `HD_HTT` |
| 3 | `disease_decision` | Technical decision for the disease-specific motif. STANDARD_SUPPORT requires standard flanks. SHORT_SUPPORT uses only the short flank pair. REVIEW indicates outstanding concerns and UNRESOLVED an indeterminate result. | `SHORT_SUPPORT` |
| 4 | `attribution` | Additional locus check. SUPPORTED_OBSERVED requires technical support and verified run ends, alignment and flank placement. TERMINAL_PROVISIONAL marks a provisional terminal result. HELD indicates insufficient evidence for attribution. | `SUPPORTED_OBSERVED` |
| 5 | `boundary_source` | Source of the interval for checking split alignments. The first unique interval in the order CLOSED, TRIAL20 and NATIVE_TRIAL is used. NO_UNIQUE indicates none was available. | `TRIAL20` |
| 6 | `target_geometry` | Position of the target relative to the alignment blocks. TARGET_CROSSES_N indicates overlap with a CIGAR N operation. TARGET_END_AND_N means the target also extends beyond the alignment. | `TARGET_CROSSES_N` |
| 7 | `new_trial` | Outcome of a SPLICE or ONE_WEAK retry. NOT_TESTED indicates that neither method was attempted. | `NEW_REVIEW` |
| 8 | `native_trial_n` | Longest consecutive copy count after recounting the general motif in the trial interval. Includes zero and one. | `44` |
| 9 | `disease_trial_n` | Longest uninterrupted run of the disease-specific motif in the trial interval, in copies. Zero means no complete unit. A dot can indicate that the motif is undefined. | `44` |
| 10 | `disease_trial_check` | Recount of the retry interval with the specified disease motif. After checking for short runs, ties and extensions, compare remaining positions with the general measurement. | `MATCHES_NATIVE` |
| 11 | `split_class` | Relationship between the chosen interval and other primary or supplementary alignments. NO_SA indicates a single primary alignment without split alignment warnings. | `NO_SA` |
| 12 | `split_overlap` | Overlap of other primary or supplementary alignments with the repeat and up to 20 bases on each side. REPEAT_ONLY indicates only the repeat and FLANK_ONLY only the flanks. | `NONE` |
| 13 | `split_orientation` | Orientation of other primary or supplementary alignments relative to the selected alignment. Prioritizes those hitting the repeat or its 20 bp flanks. Otherwise summarizes all other eligible alignments. | `OPPOSITE` |
| 14 | `split_reference` | Relation of the other primary or supplementary reference blocks to the target. TARGET indicates overlap. Blocks include deletions, so an overlap alone cannot confirm that bases are present. | `TARGET` |
| 15 | `split_records` | Status of primary and supplementary alignment records and SA tags. SA_AND_SEGMENTS indicates both additional alignment records and an SA tag. | `SA_AND_SEGMENTS` |
| 16 | `rows` | Number of rows in this shard with the same values in all preceding columns. Several rows can come from one read. | `3` |
