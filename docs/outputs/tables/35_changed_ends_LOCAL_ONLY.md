# `report/measurements/shard_NNN/changed_ends_LOCAL_ONLY.tsv.gz`

[All tables](../index.md) · [Examples](../README.md)

This is a shard-level table. The sample totals are in `report/`. Some files precede the multi-segment checks and can have different columns from the merged outputs.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `run_id` | Analysis run identifier. Use it to separate similarly named reads from different runs. | `RUN01` |
| 2 | `sample_id` | Sample identifier. Include run_id when comparing samples with the same name across runs. | `S01` |
| 3 | `read_id` | Identifier from the original FASTQ header. Use the run and sample identifiers with it when combining results. | `R001` |
| 4 | `evidence_id` | Identifier linking one candidate to its measurement and recheck records. Include run, sample and read identifiers when joining tables. | `E001` |
| 5 | `target_source` | Catalog defining this target. Use together with target_region_id. | `STRchive` |
| 6 | `target_region_id` | Identifier within the source catalog. HD_HTT identifies an interval and carries no diagnostic interpretation. | `HD_HTT` |
| 7 | `strand` | Orientation of the selected genomic alignment. A minus sign calls for the reverse complement of the forward reference motif. Transcript orientation may differ. | `-` |
| 8 | `measurement_class` | Upstream sizing category. EXACT_SPAN gives POINT. Any sizing label containing LOWER_BOUND gives LOWER_BOUND. Other labels give OTHER. Endpoint checks preserve this category. | `LOWER_BOUND` |
| 9 | `decision` | General call status. STANDARD_SUPPORT and SHORT_SUPPORT indicate that the measurement passed quality checks using standard or short flanks. REVIEW requires inspection. UNRESOLVED means neither flank test established the interval. | `SHORT_SUPPORT` |
| 10 | `change` | Change after extending all runs in the gap. NEW_TIE indicates multiple maxima after extension. OTHER_RUN means the new maximum shares no bases with the previous maximum. | `OTHER_RUN` |
| 11 | `n_before` | Longest general count restricted to the interval between the flanks. | `44` |
| 12 | `n_after` | Longest count after extending every continuous run in both directions and selecting the maximum again. The original quality assessment is retained. | `46` |
| 13 | `positions_before` | All longest positions before extension, restricted to the interval between the flanks. | `100-232` |
| 14 | `positions_after` | All longest positions after extending every run. A different position may become the maximum. | `250-388` |
| 15 | `split_class` | Summary of other primary and supplementary alignments. NO_SA means only the primary alignment was found, without an SA tag or a chimerism flag. Secondary alignments are handled separately. | `NO_SA` |
| 16 | `split_overlap` | Which parts of the read overlap other primary or supplementary alignments. The check covers the repeat and 20 bp on either side. REPEAT_ONLY means overlap restricted to the repeat. | `REPEAT_ONLY` |
| 17 | `split_orientation` | Orientation of other primary or supplementary alignments relative to the selected alignment. Prioritizes those hitting the repeat or its 20 bp flanks. Otherwise summarizes all other eligible alignments. | `OPPOSITE` |
| 18 | `split_reference` | Relation of the other primary or supplementary reference blocks to the target. TARGET indicates overlap. Blocks include deletions, so an overlap alone cannot confirm that bases are present. | `TARGET` |
| 19 | `split_records` | Status of primary and supplementary alignment records and SA tags. SA_AND_SEGMENTS indicates both additional alignment records and an SA tag. | `SA_AND_SEGMENTS` |
