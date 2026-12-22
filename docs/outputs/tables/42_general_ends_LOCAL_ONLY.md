# `report/measurements/shard_NNN/general_ends_LOCAL_ONLY.tsv.gz`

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
| 8 | `raw_unit` | Complete repeat unit used for general counting in the original FASTQ orientation. | `CTG` |
| 9 | `sizing_status` | Original sizing label. LOWER_BOUND_RIGHT_CENSORED indicates incomplete observation on the right. Remeasurement retains this label. | `LOWER_BOUND_RIGHT_CENSORED` |
| 10 | `measurement_class` | Upstream sizing category. EXACT_SPAN gives POINT. Any sizing label containing LOWER_BOUND gives LOWER_BOUND. Other labels give OTHER. Endpoint checks preserve this category. | `LOWER_BOUND` |
| 11 | `decision` | General call status. STANDARD_SUPPORT and SHORT_SUPPORT indicate that the measurement passed quality checks using standard or short flanks. REVIEW requires inspection. UNRESOLVED means neither flank test established the interval. | `SHORT_SUPPORT` |
| 12 | `run_units` | Largest number of consecutive complete copies between the selected flanks. Zero means no complete unit was found. A dot means no count was assigned. Check decision for the quality assessment. | `44` |
| 13 | `run_positions` | All longest intervals inside the flanks. With a 3 bp motif, the example represents two tied runs of eight units each. Keep the two counts separate. | `100-124;130-154` |
| 14 | `closed_n` | Longest count in a representative row that passed both the general quality checks and the additional endpoint checks. Lower-bound measurements can pass this check. | `44` |
| 15 | `closed_status` | BOTH_ENDS_SEEN requires a unique run of at least two units, unchanged after extension and across all paired flank widths, with one readable noncontinuing unit length on each side. SCALE_CONFLICT indicates disagreement across widths. | `BOTH_ENDS_SEEN` |
| 16 | `gap_kind` | PURE means the longest run fills the entire gap. PARTIAL_OR_INTERRUPTED indicates partial units or interruptions. | `PURE` |
