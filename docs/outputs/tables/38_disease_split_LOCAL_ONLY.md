# `report/measurements/shard_NNN/disease_split_LOCAL_ONLY.tsv.gz`

[All tables](../index.md) · [Examples](../README.md)

This is a shard-level table. The sample totals are in `report/`. Some files precede the multi-segment checks and can have different columns from the merged outputs.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `run_id` | Identifier for the analysis run. Include this key when linking records so that repeated analyses remain separate. | `RUN01` |
| 2 | `sample_id` | Identifier for the sample. Summarize each locus separately for each sample. | `S01` |
| 3 | `read_id` | Read name from the original FASTQ. Use it to trace multiple candidate loci and repeat searches on the same read. | `R001` |
| 4 | `evidence_id` | Identifier for the candidate within a read. Join detailed records using this identifier together with run_id, sample_id and read_id. | `EV001` |
| 5 | `target_source` | Catalog of the primary interval. This table covers disease-related STRchive entries. | `STRchive` |
| 6 | `target_region_id` | Catalog interval ID. Matches primary_id in this table. | `HD_HTT` |
| 7 | `strand` | Orientation of the read alignment relative to the forward genomic strand. For a minus-strand alignment, count the reverse complement of the genomic motif in the original read. The direction of transcription is a separate property. | `-` |
| 8 | `gene` | Gene associated with the disease panel entry. Use primary_id to distinguish multiple registered intervals for one gene. | `HTT` |
| 9 | `primary_id` | Identifier of the primary STRchive interval. This ID stays fixed when there are several comparison entries. | `HD_HTT` |
| 10 | `disease_decision` | Technical decision for the disease-specific motif. STANDARD_SUPPORT requires standard flanks. SHORT_SUPPORT uses only the short flank pair. REVIEW indicates outstanding concerns and UNRESOLVED an indeterminate result. | `SHORT_SUPPORT` |
| 11 | `attribution` | Additional locus check. SUPPORTED_OBSERVED requires technical support and verified run ends, alignment and flank placement. TERMINAL_PROVISIONAL marks a provisional terminal result. HELD indicates insufficient evidence for attribution. | `SUPPORTED_OBSERVED` |
| 12 | `boundary_source` | Source of the interval for checking split alignments. The first unique interval in the order CLOSED, TRIAL20 and NATIVE_TRIAL is used. NO_UNIQUE indicates none was available. | `TRIAL20` |
| 13 | `target_geometry` | Position of the target relative to the alignment blocks. TARGET_CROSSES_N indicates overlap with a CIGAR N operation. TARGET_END_AND_N means the target also extends beyond the alignment. | `TARGET_CROSSES_N` |
| 14 | `new_trial` | Outcome of a SPLICE or ONE_WEAK retry. NOT_TESTED indicates that neither method was attempted. | `NEW_REVIEW` |
| 15 | `native_trial_n` | Longest consecutive copy count after recounting the general motif in the trial interval. Includes zero and one. | `44` |
| 16 | `disease_trial_n` | Longest uninterrupted run of the disease-specific motif in the trial interval, in copies. Zero means no complete unit. A dot can indicate that the motif is undefined. | `44` |
| 17 | `disease_trial_check` | Recount of the retry interval with the specified disease motif. After checking for short runs, ties and extensions, compare remaining positions with the general measurement. | `MATCHES_NATIVE` |
| 18 | `split_class` | Relationship between the chosen interval and other primary or supplementary alignments. NO_SA indicates a single primary alignment without split alignment warnings. | `NO_SA` |
| 19 | `split_overlap` | Overlap of other primary or supplementary alignments with the repeat and up to 20 bases on each side. REPEAT_ONLY indicates only the repeat and FLANK_ONLY only the flanks. | `NONE` |
| 20 | `split_orientation` | Orientation of other primary or supplementary alignments relative to the selected alignment. Prioritizes those hitting the repeat or its 20 bp flanks. Otherwise summarizes all other eligible alignments. | `OPPOSITE` |
| 21 | `split_reference` | Relation of the other primary or supplementary reference blocks to the target. TARGET indicates overlap. Blocks include deletions, so an overlap alone cannot confirm that bases are present. | `TARGET` |
| 22 | `split_records` | Status of primary and supplementary alignment records and SA tags. SA_AND_SEGMENTS indicates both additional alignment records and an SA tag. | `SA_AND_SEGMENTS` |
