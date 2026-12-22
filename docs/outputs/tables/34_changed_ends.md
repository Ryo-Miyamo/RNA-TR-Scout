# `report/measurements/shard_NNN/changed_ends.tsv`

[All tables](../index.md) · [Examples](../README.md)

This is a shard-level table. The sample totals are in `report/`. Some files precede the multi-segment checks and can have different columns from the merged outputs.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `measurement_class` | Upstream sizing category. EXACT_SPAN gives POINT. Any sizing label containing LOWER_BOUND gives LOWER_BOUND. Other labels give OTHER. Endpoint checks preserve this category. | `LOWER_BOUND` |
| 2 | `decision` | General call status. STANDARD_SUPPORT and SHORT_SUPPORT indicate that the measurement passed quality checks using standard or short flanks. REVIEW requires inspection. UNRESOLVED means neither flank test established the interval. | `SHORT_SUPPORT` |
| 3 | `change` | Change after extending all runs in the gap. NEW_TIE indicates multiple maxima after extension. OTHER_RUN means the new maximum shares no bases with the previous maximum. | `OTHER_RUN` |
| 4 | `n_before` | Longest general count restricted to the interval between the flanks. | `44` |
| 5 | `n_after` | Longest count after extending every continuous run in both directions and selecting the maximum again. The original quality assessment is retained. | `46` |
| 6 | `split_class` | Summary of other primary and supplementary alignments. NO_SA means only the primary alignment was found, without an SA tag or a chimerism flag. Secondary alignments are handled separately. | `NO_SA` |
| 7 | `split_overlap` | Which parts of the read overlap other primary or supplementary alignments. The check covers the repeat and 20 bp on either side. REPEAT_ONLY means overlap restricted to the repeat. | `REPEAT_ONLY` |
| 8 | `split_orientation` | Orientation of other primary or supplementary alignments relative to the selected alignment. Prioritizes those hitting the repeat or its 20 bp flanks. Otherwise summarizes all other eligible alignments. | `OPPOSITE` |
| 9 | `split_reference` | Relation of the other primary or supplementary reference blocks to the target. TARGET indicates overlap. Blocks include deletions, so an overlap alone cannot confirm that bases are present. | `TARGET` |
| 10 | `split_records` | Status of primary and supplementary alignment records and SA tags. SA_AND_SEGMENTS indicates both additional alignment records and an SA tag. | `SA_AND_SEGMENTS` |
| 11 | `rows` | Number of rows in this shard with the same values in all preceding columns. Several rows can come from one read. | `3` |
