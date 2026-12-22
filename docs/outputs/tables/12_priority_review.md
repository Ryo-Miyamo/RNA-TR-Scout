# `report/priority_review.tsv`

[All tables](../index.md) · [Examples](../README.md)



Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `sample_id` | Sample identifier. Keep samples separate when combining reports. | `S01` |
| 2 | `run_id` | Identifies the analysis run. Use this to distinguish repeated analyses of the same sample. | `RUN01` |
| 3 | `target_source` | Catalog that defines the target. Distinguishes records from sources such as STRchive and TRExplorer. | `STRchive` |
| 4 | `target_region_id` | Catalog identifier of the target interval. Use together with target_source. | `HD_HTT` |
| 5 | `motif_ref_forward` | General raw_unit expressed on the forward reference strand. Reverse-complemented for reverse alignments, without rotating the unit. | `CAG` |
| 6 | `read_id` | Identifier from the original FASTQ. A read may contribute multiple events. | `R001` |
| 7 | `evidence_id` | Identifier of the candidate on this read. Within the same run and sample, match it to the tables of measurements that passed quality checks, review candidates and long repeats. | `EV01` |
| 8 | `multi_cohort` | Copy of cohort for review. GT50 means interruptions exceed half the span, LE50 means they occupy at most half, and NO_EXACT indicates no resolved outer length. | `GT50` |
| 9 | `raw_unit` | Unit used for general counting in original read orientation. The independent FASTQ screen defines its unit separately. | `CAG` |
| 10 | `run_units` | Largest number of consecutive complete general units between the two flanks. Separate runs are never summed. | `12` |
| 11 | `native_bp` | Length of the general between-flank run in bases, equal to run_units times the length of raw_unit. The positions and count are checked against the original FASTQ. | `36` |
| 12 | `native_link` | Relationship of the longest general run to upstream segments. ONE_PART indicates overlap with exactly one segment per run. Complete containment is unnecessary. | `ONE_PART` |
| 13 | `native_end` | Result of rechecking the ends of a general run that passed quality checks. BOTH_ENDS_SEEN indicates that both ends were observed and the recheck preserved count and position. | `BOTH_ENDS_SEEN` |
| 14 | `decision` | General classification. PASS_STANDARD and PASS_SHORT use standard and short flanks, respectively. REVIEW means further inspection, UNRESOLVED means no resolved measurement, and NOT_SELECTED means outside the measurement set. | `PASS_SHORT` |
| 15 | `count_once` | Set to 1 for a row counted once after passing the general quality checks, 0 for held or duplicate rows, and a period when ineligible. Additional review preserves this field. | `1` |
| 16 | `long_list` | Set to 1 if long_repeats.tsv contains the same evidence_id. Check the quality assessment separately. | `0` |
| 17 | `flag_n` | Number of complete copies displayed in the long-repeat list. Check flag_evidence for exploratory values. | `44` |
| 18 | `flag_bp` | Length in bases of the run selected for the long-repeat list. Equals flag_n times the length of flag_read_unit. Tied runs are never added together. | `132` |
| 19 | `display_link` | Relationship of the displayed run to upstream segments. ELSEWHERE indicates no overlap with the outer span. ABSENT indicates no displayed interval. | `MULTIPLE_PARTS` |
| 20 | `review_reasons_added` | Additional inspection reasons separated by vertical bars. A period indicates none. CHECK_DISPLAY_POSITION alone does not trigger priority review of a general measurement that passed quality checks. | `OPPOSITE_TARGET_REVISIT` |
