# `report/measurements/shard_NNN/candidate_check_LOCAL_ONLY.tsv.gz`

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
| 8 | `method` | Recheck strategy. SPLICE rebuilds flanks across splice junctions using the alignment. ONE_WEAK uses a longer flank on the weakly matching side. | `SPLICE` |
| 9 | `prev_trial` | Value of trial_status before the additional search. This is the initial restricted 20/18 bp check. The broader check is recorded in short20_status. | `NOT_TARGETED` |
| 10 | `geometry` | Relation of the target to the original alignment block before rechecking. Corresponds to block_geometry in the original record. | `SPLICE_EDGE` |
| 11 | `short20_status` | Result of the general 20/18 bp recheck. DIAGNOSTIC_ONLY indicates a provisional count that passed the conflict checks. This step leaves the original quality assessment unchanged. | `DIAGNOSTIC_ONLY` |
| 12 | `outcome` | Recheck conclusion. NEW_REVIEW flags a new candidate for inspection. SAME_AS_20 indicates agreement with the 20/18 bp positions. Neither outcome changes the original quality assessment. | `NEW_REVIEW` |
| 13 | `n` | Longest general count within the rechecked gap. Counts of at least two copies are saved even if outcome identifies a quality concern. | `44` |
| 14 | `positions` | All longest intervals in the rechecked gap. | `100-232` |
| 15 | `gap_a` | Inclusive read start of the gap between rechecked flanks. The repeat itself may begin later. | `100` |
| 16 | `gap_b` | Exclusive read end of the gap between rechecked flanks. | `232` |
| 17 | `extended_n` | Provisional maximum after extending each continuous run in the rechecked gap. The original decision remains unchanged. | `45` |
| 18 | `extended_runs` | All longest positions after extension in the recheck. The procedure considers every initial run. | `97-232` |
| 19 | `split_class` | Summary of other primary and supplementary alignments. NO_SA means only the primary alignment was found, without an SA tag or a chimerism flag. Secondary alignments are handled separately. | `NO_SA` |
| 20 | `split_overlap` | Which parts of the read overlap other primary or supplementary alignments. The check covers the repeat and 20 bp on either side. REPEAT_ONLY means overlap restricted to the repeat. | `REPEAT_ONLY` |
| 21 | `split_orientation` | Orientation of other primary or supplementary alignments relative to the selected alignment. Prioritizes those hitting the repeat or its 20 bp flanks. Otherwise summarizes all other eligible alignments. | `OPPOSITE` |
| 22 | `split_reference` | Relation of the other primary or supplementary reference blocks to the target. TARGET indicates overlap. Blocks include deletions, so an overlap alone cannot confirm that bases are present. | `TARGET` |
| 23 | `split_records` | Status of primary and supplementary alignment records and SA tags. SA_AND_SEGMENTS indicates both additional alignment records and an SA tag. | `SA_AND_SEGMENTS` |
