# `report/measurements/shard_NNN/general_rescue_LOCAL_ONLY.tsv.gz`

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
| 9 | `decision` | General call status. STANDARD_SUPPORT and SHORT_SUPPORT indicate that the measurement passed quality checks using standard or short flanks. REVIEW requires inspection. UNRESOLVED means neither flank test established the interval. | `SHORT_SUPPORT` |
| 10 | `count_once` | Set to 1 for the representative general call that passed quality checks after deduplication. Zero can indicate failed checks or a suppressed duplicate. Report generation also checks conflicting rows at one target. | `1` |
| 11 | `trial_status` | Result of the initial 20/18 bp recheck limited to selected weak-flank cases. PAIR20_18 supplies a provisional value. NOT_TARGETED means ineligible. See short20_status for the later check of all unresolved candidates. | `PAIR20_18` |
| 12 | `terminal_side` | Side rechecked at an alignment end when the block supplied fewer than 25 bp on one side. UPSTREAM means lower reference coordinates, DOWNSTREAM higher coordinates and NONE no terminal recheck. | `UPSTREAM` |
| 13 | `unresolved_reason` | Principal reason the short-flank test failed in an unresolved call. WIDE_ONE_WEAK means one 25 bp flank matched poorly. Other decisions carry NOT_UNRESOLVED. | `WIDE_ONE_WEAK` |
| 14 | `block_geometry` | Position of the target relative to the alignment block. SPLICE_EDGE indicates insufficient flanking sequence at an internal splice boundary. SUFFICIENT means at least 25 bp on each side. | `SPLICE_EDGE` |
| 15 | `short20_status` | Result of the general 20/18 bp recheck. DIAGNOSTIC_ONLY indicates a provisional count that passed the conflict checks. This step leaves the original quality assessment unchanged. | `DIAGNOSTIC_ONLY` |
| 16 | `short20_start` | Inclusive read start of the gap located identically by both 20 and 18 bp flanks. | `100` |
| 17 | `short20_end` | Exclusive read end of the gap located identically by both 20 and 18 bp flanks. | `232` |
| 18 | `short20_n` | Provisional longest general count using 20 and 18 bp flanks. Counts of at least two copies are retained, including results with warnings. | `44` |
| 19 | `short20_runs` | All positions tied for the longest run in the general 20/18 bp recheck. | `100-232` |
| 20 | `extended_n` | Provisional maximum after extending each continuous run in the rechecked gap. The original decision remains unchanged. | `45` |
| 21 | `extended_runs` | All longest positions after extension in the recheck. The procedure considers every initial run. | `97-232` |
