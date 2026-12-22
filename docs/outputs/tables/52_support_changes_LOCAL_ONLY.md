# `report/measurements/shard_NNN/support_changes_LOCAL_ONLY.tsv.gz`

[All tables](../index.md) · [Examples](../README.md)

This is a shard-level table. The sample totals are in `report/`. Some files precede the multi-segment checks and can have different columns from the merged outputs.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `target_source` | Catalog of the primary interval. This table covers the STRchive entries in the panel. | `STRchive` |
| 2 | `panel` | Comparison group for the specified motif. This table excludes intervals with only general measurements. | `DISEASE` |
| 3 | `gene` | Gene associated with the panel entry. Use primary_id to distinguish multiple registered intervals for one gene. | `HTT` |
| 4 | `primary_id` | Identifier of the primary STRchive interval. This ID stays fixed when there are several comparison entries. | `HD_HTT` |
| 5 | `motif_length_bin` | Length of the general raw_unit in bases, grouped into individual lengths 1 through 6, 7_12 or 13_PLUS. MISSING denotes unavailable data. | `3` |
| 6 | `native_length_bin` | Bounded general run_units grouped into 0, 1, 2_5, 6_9, 10_19, 20_29, 30_59 or 60_PLUS. MISSING denotes unavailable data. | `30_59` |
| 7 | `measurement_class` | Length classification inherited from the upstream caller. EXACT_SPAN maps to POINT, any sizing_status containing LOWER_BOUND maps to LOWER_BOUND, and all other values map to OTHER. Recounting both ends leaves this class unchanged. | `LOWER_BOUND` |
| 8 | `decision` | General decision for this primary entry. STANDARD_SUPPORT and SHORT_SUPPORT indicate that the measurement passed quality checks. REVIEW calls for inspection. UNRESOLVED means that the measurement could not be established. | `REVIEW` |
| 9 | `count_once` | A value of 1 counts this read once in the general tally. Duplicate observations can have 0 even if they passed quality checks. Use disease_count_once for the specified motif. | `0` |
| 10 | `disease_decision` | Quality assessment for the specified motif. STANDARD_SUPPORT requires standard flanks. SHORT_SUPPORT uses only the short flank pair. REVIEW indicates outstanding concerns and UNRESOLVED an indeterminate result. | `SHORT_SUPPORT` |
| 11 | `disease_count_once` | A value of 1 counts the observation once among reads that passed quality checks for this panel interval. Keep it separate from general counts. Check attribution for additional locus verification. | `1` |
| 12 | `change` | Within the same software version, GAINED means that counting changed from 0 in the general analysis to 1 in the analysis of the specified motif. LOST means the reverse. This table contains only changed rows. | `GAINED` |
| 13 | `review_reasons` | Reasons for reviewing the general measurement. The example indicates overlapping measured runs from different catalog entries. A vertical bar separates reasons. This comparison table groups unrecognized reasons under OTHER_REASON. | `OVERLAPPING_CATALOG` |
| 14 | `disease_reasons` | Unresolved issues affecting the count for the specified motif. The example indicates that the primary flanks could not define an interval. A vertical bar separates reasons. Separate fields retain resolved flags. This comparison table groups unrecognized reasons under OTHER_REASON. | `NO_PRIMARY_GAP` |
| 15 | `resolution` | Comparison result. SAME indicates matching bounded and extended runs. ALT_EXTENDED indicates agreement after extending the comparator. SINGLE means no measurable comparator, CONFLICT a discrepancy and UNRESOLVED an indeterminate comparison. Check disease_decision separately. | `SAME` |
| 16 | `run_id` | Identifier for the analysis run. Include this key when linking records so that repeated analyses remain separate. | `RUN01` |
| 17 | `sample_id` | Identifier for the sample. Summarize each locus separately for each sample. | `S01` |
| 18 | `read_id` | Read name from the original FASTQ. Use it to trace multiple candidate loci and repeat searches on the same read. | `R001` |
| 19 | `evidence_id` | Identifier for the candidate within a read. Join detailed records using this identifier together with run_id, sample_id and read_id. | `EV001` |
| 20 | `strand` | Orientation of the read alignment relative to the forward genomic strand. For a minus-strand alignment, count the reverse complement of the genomic motif in the original read. The direction of transcription is a separate property. | `-` |
| 21 | `raw_unit` | General unit in original read orientation. Its starting phase can differ from the specified unit. | `CTG` |
| 22 | `run_units` | Maximum number of uninterrupted complete copies of the general motif between the two flanks of the primary entry. Zero means no complete unit. A dot means no value. | `44` |
| 23 | `run_positions` | All positions attaining run_units. Intervals on the original read are zero-based and end-exclusive. Semicolons separate tied runs. | `9638-9770` |
| 24 | `disease_motif` | Motif specified by the panel on the forward genomic strand, including the specified starting base. | `CAG` |
| 25 | `disease_read_unit` | Unit specified by the panel and oriented to the original read. A forward CAG corresponds to CTG on a reverse alignment. A dot indicates an undefined unit. | `CTG` |
| 26 | `disease_n` | Longest uninterrupted repeat count. This is the maximum number of consecutive complete copies of the specified motif between the primary flanks. See disease_runs for all tied positions. Zero means no complete copy. A dot means no count is available. | `44` |
| 27 | `disease_runs` | All intervals giving disease_n on the original FASTQ read. The zero-based start is inclusive and the end exclusive. A span of 132 bp divided by 3 bp gives 44 copies. | `9638-9770` |
| 28 | `extended_n` | Largest copy count after extending each run across the boundaries while complete units continue without interruption. This check preserves the original reported count. | `44` |
| 29 | `extended_runs` | All positions of the longest runs of the specified motif after extension. Compare positions even if the maximum count is unchanged. | `9638-9770` |
| 30 | `primary_resolved_flags` | Original flags on the primary entry cleared by recounting and competition checks when the count for the specified motif passed quality checks. | `OVERLAPPING_CATALOG` |
| 31 | `alternate_resolved_flags` | Original comparison flags cleared when the count for the specified motif met the quality criteria and resolution was SAME or ALT_EXTENDED. | `CHECK_MOTIF\|OVERLAPPING_CATALOG` |
