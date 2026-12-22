# `report/measurements/shard_NNN/candidate_check.tsv`

[All tables](../index.md) · [Examples](../README.md)

This is a shard-level table. The sample totals are in `report/`. Some files precede the multi-segment checks and can have different columns from the merged outputs.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `method` | Recheck strategy. SPLICE rebuilds flanks across splice junctions using the alignment. ONE_WEAK uses a longer flank on the weakly matching side. | `SPLICE` |
| 2 | `prev_trial` | Value of trial_status before the additional search. This is the initial restricted 20/18 bp check. The broader check is recorded in short20_status. | `NOT_TARGETED` |
| 3 | `geometry` | Relation of the target to the original alignment block before rechecking. Corresponds to block_geometry in the original record. | `SPLICE_EDGE` |
| 4 | `short20_status` | Result of the general 20/18 bp recheck. DIAGNOSTIC_ONLY indicates a provisional count that passed the conflict checks. This step leaves the original quality assessment unchanged. | `DIAGNOSTIC_ONLY` |
| 5 | `outcome` | Recheck conclusion. NEW_REVIEW flags a new candidate for inspection. SAME_AS_20 indicates agreement with the 20/18 bp positions. Neither outcome changes the original quality assessment. | `NEW_REVIEW` |
| 6 | `split_class` | Summary of other primary and supplementary alignments. NO_SA means only the primary alignment was found, without an SA tag or a chimerism flag. Secondary alignments are handled separately. | `NO_SA` |
| 7 | `split_overlap` | Which parts of the read overlap other primary or supplementary alignments. The check covers the repeat and 20 bp on either side. REPEAT_ONLY means overlap restricted to the repeat. | `REPEAT_ONLY` |
| 8 | `split_orientation` | Orientation of other primary or supplementary alignments relative to the selected alignment. Prioritizes those hitting the repeat or its 20 bp flanks. Otherwise summarizes all other eligible alignments. | `OPPOSITE` |
| 9 | `split_reference` | Relation of the other primary or supplementary reference blocks to the target. TARGET indicates overlap. Blocks include deletions, so an overlap alone cannot confirm that bases are present. | `TARGET` |
| 10 | `split_records` | Status of primary and supplementary alignment records and SA tags. SA_AND_SEGMENTS indicates both additional alignment records and an SA tag. | `SA_AND_SEGMENTS` |
| 11 | `rows` | Number of rows in this shard with the same values in all preceding columns. Several rows can come from one read. | `3` |
