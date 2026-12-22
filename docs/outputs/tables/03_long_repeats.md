# `report/long_repeats.tsv`

[All tables](../index.md) · [Examples](../README.md)

Read `flag_n` with `flag_source` and `flag_evidence` to check whether the displayed count passed quality checks.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `gene` | Gene associated with the catalog interval. The label alone does not establish the origin of the read. | `HTT` |
| 2 | `target_source` | Catalog that defines this target. Combine it with target_region_id to identify the entry. | `STRchive` |
| 3 | `target_region_id` | Identifier within the source catalog. For example, HD_HTT labels an HTT interval and carries no diagnosis for the sample. | `HD_HTT` |
| 4 | `target_chrom` | Reference chromosome in GRCh38. For example, chr4 denotes chromosome 4. | `chr4` |
| 5 | `target_start` | Zero-based, inclusive start of the target on the reference genome. Read coordinates appear in flag_runs. | `3074876` |
| 6 | `target_end` | Exclusive end of the genomic target. Subtract target_start to obtain the length of the catalog interval in bp. | `3074933` |
| 7 | `flag_bp` | Length of one displayed uninterrupted run in bp. Multiply flag_n by the length of flag_read_unit. Interruptions and separate runs are excluded. | `132` |
| 8 | `flag_n` | Number of complete consecutive copies in the displayed run. The list can include observations that did not pass quality checks. Check flag_source and flag_evidence before counting a result. | `44` |
| 9 | `flag_read_unit` | Motif as it appears in the original read. A reference CAG motif appears as CTG in a reverse alignment. | `CTG` |
| 10 | `flag_source` | Method that supplied the displayed value. For example, SPECIFIED_GAP gives the longest uninterrupted repeat count for the specified motif between the flanks. Other sources include extensions, retries and sequence screens. | `SPECIFIED_GAP` |
| 11 | `flag_runs` | Locations of the displayed run on the original read. Each interval includes its zero-based start and excludes its end. Multiple locations separated by semicolons indicate tied runs from that source. Each has the stated length. | `9638-9770` |
| 12 | `flag_evidence` | QC_PASS requires SPECIFIED_GAP with specified_count_once=1 or NATIVE_GAP with count_once=1. REVIEW_ONLY marks an uncounted result between flanks. DIAGNOSTIC identifies a supplementary measurement and SCREEN_ONLY a sequence screen. | `QC_PASS` |
| 13 | `shared_read_span` | Whether another listed catalog entry uses at least one of the same read bases. NONE means no such entry. OVERLAPPING and DISTINCT describe overlapping and disjoint genomic targets, respectively. Both labels can occur. | `OVERLAPPING` |
| 14 | `overlapping_targets` | Number of other distinct catalog and interval ID pairs that share bases with the displayed run on this read. This count is limited to entries on the long-repeat list. | `1` |
| 15 | `best_alignment_class` | Alignment selected for this target. Possible values are primary, secondary and supplementary. A primary alignment can coexist with other alignments. | `primary` |
| 16 | `best_mapq` | Mapping quality of the selected alignment. To pass quality checks for the specified motif, a read requires a primary alignment with MAPQ from 20 through 254. MAPQ measures placement confidence, independently of repeat counts and base qualities. | `60` |
| 17 | `decision` | General assessment. PASS_STANDARD uses the 100 and 50 bp flank pair. PASS_SHORT uses the 25 and 20 bp pair when only that pair qualifies. REVIEW requires inspection. UNRESOLVED means the interval could not be established. | `REVIEW` |
| 18 | `count_once` | A value of 1 counts this read once in the general tally. Rows passing quality checks with the same read, genomic interval, strand, canonical motif and run positions count only once. Zero includes withheld calls and suppressed duplicates. | `0` |
| 19 | `specified_decision` | Assessment after recounting with the specified motif. Passing requires a primary alignment with MAPQ 20–254, a unique run of at least two units, stable count and position across flank widths and extension, and no remaining conflicts. PASS_SHORT uses only the 25 and 20 bp pair. | `PASS_SHORT` |
| 20 | `specified_count_once` | A value of 1 includes the row in the number of reads that passed quality checks for the specified motif. If count_once is also 1, the same read contributes to two separate summaries. Never add those counts to obtain a read total. | `1` |
| 21 | `measurement_class` | Length classification inherited from the upstream sizing_status. POINT denotes a point estimate and LOWER_BOUND a minimum span. The later test for complete run ends is separate. | `LOWER_BOUND` |
| 22 | `raw_unit` | Complete motif used for general counting, in original read orientation. The displayed flag_read_unit can differ when a different measurement supplies the listed value. | `CTG` |
| 23 | `run_units` | Longest uninterrupted run of complete general motif copies between the flanks. Its count can differ from specified_repeat_count if the two motifs start at different phases. | `44` |
| 24 | `extended_units` | Longest general copy count after following uninterrupted copies of the same motif beyond the inner flank boundaries. | `44` |
| 25 | `review_units` | Supplementary general count retained when 18 bp flanks reproduce the interval obtained with 20 bp flanks and further position and boundary checks pass. | `65` |
| 26 | `screen_units` | Longest run found by the general screen, including uninterrupted extensions beyond the search window. No overlap with the projected target is required, so a neighboring repeat may supply this count. | `44` |
| 27 | `projected_units` | Longest run sharing at least one read base with the projected target. The count includes the entire run, including any copies outside the projection. | `44` |
| 28 | `short20_n` | General count from the 20 and 18 bp flank retry. PASS_SHORT uses a different pair of flank lengths, 25 and 20 bp. | `44` |
| 29 | `short20_extended_n` | Longest general count after extending uninterrupted copies beyond the interval identified by the 20 and 18 bp retry. | `44` |
| 30 | `short20_status` | Outcome of the general 20 and 18 bp retry or reason for withholding it. CATALOG_CONFLICT indicates unresolved competition with another catalog target. | `DIAGNOSTIC_ONLY` |
| 31 | `retry_method` | SPLICE reconstructs flanks across splice junctions using the alignment. ONE_WEAK increases the length of the weaker flank and repeats the placement check. | `SPLICE` |
| 32 | `retry_n` | Supplementary general count inside the interval recovered by SPLICE or ONE_WEAK. | `70` |
| 33 | `retry_extended_n` | Longest general count after following uninterrupted copies beyond the recovered interval. | `70` |
| 34 | `retry_outcome` | Outcome of SPLICE or ONE_WEAK. NEW_REVIEW marks a new candidate for inspection. SHORT_BLOCK means the available alignment block was too short for the required flanks. | `CHIMERIC` |
| 35 | `specified_motif` | Motif specified by the panel on the forward genomic strand. Counting uses its reverse complement on a reverse alignment. | `CAG` |
| 36 | `specified_read_unit` | Motif specified by the panel, oriented to match the original read sequence. | `CTG` |
| 37 | `specified_repeat_count` | Longest uninterrupted repeat count. This is the maximum number of consecutive complete copies of the specified motif between the flanks. An interruption starts a new run. | `44` |
| 38 | `specified_extended_n` | Longest uninterrupted repeat count for the specified motif after extending each complete run between the flanks in both directions while the motif continues. Additional tied positions can appear even if the maximum count stays the same. | `44` |
| 39 | `specified_short20_n` | Supplementary count of the specified motif within the interval recovered with 20 and 18 bp flanks. | `44` |
| 40 | `specified_short20_extended_n` | Longest uninterrupted repeat count for the specified motif after extension beyond the interval recovered with 20 and 18 bp flanks. | `44` |
| 41 | `specified_retry_n` | Longest uninterrupted repeat count for the specified motif inside the interval recovered by SPLICE or ONE_WEAK. | `31` |
| 42 | `specified_retry_extended_n` | Longest uninterrupted repeat count after extending runs of the specified motif beyond the interval recovered by SPLICE or ONE_WEAK. | `32` |
| 43 | `specified_retry_check` | Check of the recount using the specified motif. EXTENDS indicates a change in count or position after extension. MULTIPLE indicates a tie for the longest run within the interval. | `EXTENDS` |
| 44 | `marker_n` | Legacy field. Version 0.6.0 writes a dot at every locus. Fixed comparison markers no longer contribute to measurement or support. | `.` |
| 45 | `attribution` | SUPPORTED_OBSERVED requires a count for the specified motif that passed quality checks, evidence that neither end continues, consistent alignment geometry and exact reproduction of both flank boundaries. HELD means the checks were incomplete or failed. TERMINAL_PROVISIONAL denotes a provisional observation near a read end. | `SUPPORTED_OBSERVED` |
| 46 | `split_class` | Assessment of split alignments. NO_SA indicates one primary alignment with no supplementary record, SA tag or chimerism flag among the records examined. The check excludes secondary alignments. Ordinary splice junctions may still be present. | `NO_SA` |
| 47 | `unresolved_reason` | Reason for an unresolved general result. NOT_UNRESOLVED means no such reason applies. A REVIEW row can carry this value. Read decision for the general classification. | `NOT_UNRESOLVED` |
| 48 | `review_reasons` | Reasons the general measurement did not pass, separated by vertical bars. SCALE_SENSITIVE indicates that the longest run changed across flank widths. OVERLAPPING_CATALOG flags overlapping catalog targets using the same read sequence. | `OVERLAPPING_CATALOG` |
| 49 | `specified_reasons` | Reasons the count for the specified motif did not pass quality checks. UNMEASURED_NEIGHBOR means that a potentially competing neighbor could not be measured. Actual competition remains uncertain. | `NO_PRIMARY_GAP` |
| 50 | `position_flag` | AGREE means the general screen found one longest run and it shares at least one base with the projected target. If the projection overlaps a 10-copy run but a separate 15-copy run is longest, the result is LONGEST_OUTSIDE_PRIOR. | `AGREE` |
| 51 | `native_end_check` | BOTH_ENDS_SEEN requires a unique general run of at least two units, at least one unit of unambiguous sequence on either side with no continuation, and stable count and location after extension and across paired flank widths. | `BOTH_ENDS_SEEN` |
| 52 | `trial_reasons` | Notes for each retry with the specified motif, including disagreements with the general count or location, ties and changes after extension. Semicolons separate methods. | `SHORT20=DIAGNOSTIC_ONLY` |
| 53 | `strand` | Alignment of the original read relative to the genome. A plus sign denotes the forward orientation and a minus sign the reverse complement. Transcriptional direction and antisense expression require other evidence. | `-` |
| 54 | `sample_id` | Sample or analysis panel identifier. The gene name is given separately in gene. | `SAMPLE01` |
| 55 | `run_id` | Identifier of the analysis run. It can have the same value as the sample identifier. | `RUN01` |
| 56 | `read_id` | Identifier shared by all candidate observations from the same read. | `R001` |
| 57 | `evidence_id` | Key used to match a particular candidate on the read across tables. | `EV01` |
| 58 | `multisegment` | A value of 1 means the original event contains multiple repeat segments. Its outer span may include intervening sequence and can exceed the uninterrupted repeat length. | `0` |
| 59 | `multi_cohort` | GT50 means interruptions account for more than half the original exact span. LE50 means at most half. NO_EXACT means the original event lacks an exact span for this classification. | `NO_EXACT` |
| 60 | `review_motif` | A value of 1 flags reverse-complement motifs that remain distinguishable after accounting for cyclic shifts. | `0` |
| 61 | `review_alignment` | A value of 1 indicates that separate parts of the read align on opposite strands to shared reference bases at the same target. The check includes secondary and supplementary alignments. | `0` |
| 62 | `review_location` | A value of 1 flags a general run that passed quality checks but overlaps zero or more than one of the original repeat segments. | `0` |
| 63 | `review_boundary` | A value of 1 flags a general run that passed quality checks but whose additional boundary check did not yield BOTH_ENDS_SEEN. | `0` |
| 64 | `review_general_support` | A value of 1 flags a general measurement that passed quality checks but has a motif, alignment, location or boundary warning. The original quality assessment is retained. | `0` |
| 65 | `review_reasons_added` | Additional review flags separated by vertical bars. CHECK_DISPLAY_POSITION alone concerns the displayed interval and does not trigger review_general_support. Motif reversal alone cannot establish chimerism. | `MOTIF_REVERSED` |
