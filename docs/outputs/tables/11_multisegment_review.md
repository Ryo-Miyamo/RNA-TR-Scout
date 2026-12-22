# `report/multisegment_review.tsv.gz`

[All tables](../index.md) · [Examples](../README.md)



Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `run_id` | Identifies the analysis run. Use this to distinguish repeated analyses of the same sample. | `RUN01` |
| 2 | `sample_id` | Sample identifier. Keep samples separate when combining reports. | `S01` |
| 3 | `read_id` | Identifier from the original FASTQ. A read may contribute multiple events. | `R001` |
| 4 | `evidence_id` | Identifier of the candidate on this read. Within the same run and sample, match it to the tables of measurements that passed quality checks, review candidates and long repeats. | `EV01` |
| 5 | `repeat_event_id` | Identifier of the retained upstream event. Links to repeat_events.tsv and repeat_segments.tsv. | `RE01` |
| 6 | `caller_record_id` | Upstream call selected for the event. Links to the corresponding record in general_repeat_calls.tsv. | `CALL01` |
| 7 | `representative_locus_id` | Representative locus selected upstream. Its boundaries may differ from those of the registered target. | `4-3074876-3074968-C` |
| 8 | `target_region_id` | Catalog identifier of the target interval. Use together with target_source. | `HD_HTT` |
| 9 | `target_source` | Catalog that defines the target. Distinguishes records from sources such as STRchive and TRExplorer. | `STRchive` |
| 10 | `strand` | Alignment orientation relative to the reference genome. Read coordinates remain in the original FASTQ orientation on either strand. | `+` |
| 11 | `call_status` | Upstream call classification. A PASS event may later fail quality criteria for the general or specified motif. | `PASS` |
| 12 | `compound_status` | Upstream repeat structure. SINGLE_MOTIF indicates one family, INTERRUPTED_SINGLE_MOTIF indicates one family with interruptions, and COMPOUND indicates multiple families. | `INTERRUPTED_SINGLE_MOTIF` |
| 13 | `canonical_motif` | Representative upstream motif normalized over cyclic rotations and reverse complements. See motifs for the units in read orientation. | `AGC` |
| 14 | `exact_repeat_bp` | Outer span in bases when the upstream caller resolved both ends. Includes intervening sequence. A period indicates that the span was not resolved, for example in a lower-bound call. | `180` |
| 15 | `sizing_status` | Upstream size classification. EXACT_SPAN indicates resolved outer boundaries. Labels containing LOWER_BOUND identify a limiting condition such as a censored end or a search-window edge. | `EXACT_SPAN` |
| 16 | `lps_exact_sequence_bp` | Longest stretch in any upstream segment matching its periodic sequence exactly, in bases. May include part of a unit. | `36` |
| 17 | `purity` | Total matches divided by the sum of matches, mismatches, insertions and deletions across component segments. Intersegment gaps are excluded, so high purity can coexist with a long interruption. | `1.0` |
| 18 | `cohort` | With numeric exact_repeat_bp, GT50 means that gaps occupy over half the span and LE50 means at most half. NO_EXACT means no exact span. This category alone leaves the quality assessment unchanged. | `GT50` |
| 19 | `start` | First base of the first upstream segment in the original read, counting from zero. | `100` |
| 20 | `end` | Exclusive end of the last upstream segment in the original read. | `280` |
| 21 | `span_bp` | Observed outer span in bases, end − start, including interruptions. Available even when exact_repeat_bp is missing. | `180` |
| 22 | `gap_bp` | Bases between the outer ends that are outside all component segments. Equals span_bp − union_bp. | `114` |
| 23 | `max_gap_bp` | Largest gap between component segments in bases. Zero if no gap exists. | `114` |
| 24 | `segment_sum_bp` | Sum of the individual segment lengths in bases. Counts overlapping bases more than once. | `66` |
| 25 | `union_bp` | Number of bases covered by at least one segment, counting overlaps once. This measure can span several separate runs. | `66` |
| 26 | `overlap_bp` | Excess bases counted due to overlapping segments. Equals segment_sum_bp − union_bp. | `0` |
| 27 | `max_segment_bp` | Length of the longest component segment in bases. May include mismatches or insertions. | `36` |
| 28 | `flip_rc` | Set to 1 if two distinct observed units are exact reverse complements without rotation. They need not be adjacent. | `0` |
| 29 | `flip_adjacent` | Set to 1 if two consecutive segments have distinct units that are exact reverse complements without rotation. | `0` |
| 30 | `flip_phase` | Set to 1 if the segments contain a reverse-complement pair whose two orientations remain distinguishable after allowing cyclic rotation. | `0` |
| 31 | `strand_ambiguous` | Set to 1 when any unit is a rotation of its own reverse complement. For example, AT cannot distinguish strand. | `0` |
| 32 | `distinct_motifs` | Set to 1 for at least two distinct strings in motifs. A shift in phase alone can suffice. | `0` |
| 33 | `mixed_families` | Set to 1 if more than one motif family remains after normalizing rotations and reverse complements. | `0` |
| 34 | `shard` | Zero-based index of the shard that processed this event. Use it to locate retained per-shard tables. | `0` |
| 35 | `read_length` | Length of the original FASTQ read in bases, including clipped sequence. | `1000` |
| 36 | `target_basis` | Source of target coordinates. REGISTERED uses the registered target, REPRESENTATIVE uses a representative locus matching the projection, and PROJECTED uses the target coordinates from the projection table. | `REGISTERED` |
| 37 | `target_chrom` | Name of the target reference sequence. Alignment checks treat chr4 and 4 as equivalent, and chrM and MT as equivalent. | `chr4` |
| 38 | `target_start` | Zero-based inclusive start of the target on the reference genome. | `3074876` |
| 39 | `target_end` | Exclusive end of the target on the reference genome. Target width in bases is target_end − target_start. | `3074933` |
| 40 | `segment_count` | Number of component segments retained in one upstream event. At least two in this table. | `2` |
| 41 | `parts` | Segment intervals in original read orientation, separated by semicolons. Starts are zero-based and ends are exclusive. | `100-136;250-280` |
| 42 | `motifs` | Unit sequences in original read orientation, in the same order as parts. | `CAG;CAG` |
| 43 | `gaps` | Intervals between the outer boundaries that no segment covers, in original read coordinates. A period means no gap. | `136-250` |
| 44 | `gate` | Eligibility for general measurement. ELIGIBLE requires a retained PASS event of a single motif family with a matching valid unit. OTHER_STRUCTURE indicates a complex structure and UNIT_EXCLUDED a failed unit check. See decision for the quality assessment. | `ELIGIBLE` |
| 45 | `support_table` | Set to 1 if this candidate appears in the table of general measurements that passed quality checks. Check specified_count_once separately for the specified motif. | `1` |
| 46 | `review_table` | Set to 1 if this candidate was already in the review table before the multi-segment checks. A zero can still result in a new inspection copy in the final review table. | `0` |
| 47 | `long_list` | Set to 1 if long_repeats.tsv contains the same evidence_id. Check the quality assessment separately. | `0` |
| 48 | `decision` | General classification. PASS_STANDARD and PASS_SHORT use standard and short flanks, respectively. REVIEW means further inspection, UNRESOLVED means no resolved measurement, and NOT_SELECTED means outside the measurement set. | `PASS_SHORT` |
| 49 | `count_once` | Set to 1 for a row counted once after passing the general quality checks, 0 for held or duplicate rows, and a period when ineligible. Additional review preserves this field. | `1` |
| 50 | `in_specified` | Set to 1 if a row in specified_motif_measurements.tsv.gz exists for the candidate, even when measurement failed or the observation was held. | `1` |
| 51 | `native_end` | Result of rechecking the ends of a general run that passed quality checks. BOTH_ENDS_SEEN indicates that both ends were observed and the recheck preserved count and position. | `BOTH_ENDS_SEEN` |
| 52 | `specified_attribution` | Additional locus checks for the specified motif. SUPPORTED_OBSERVED requires checks of both run ends, alignment and flank placement. HELD indicates insufficient evidence for attribution. | `SUPPORTED_OBSERVED` |
| 53 | `specified_confirmed` | Set to 1 only when specified_attribution is SUPPORTED_OBSERVED. Check measurement_class to distinguish point estimates from lower bounds. | `1` |
| 54 | `native_confirmed` | Set to 1 only when native_end is BOTH_ENDS_SEEN. Locus attribution for the specified motif is checked separately. | `1` |
| 55 | `raw_unit` | Unit used for general counting in original read orientation. The independent FASTQ screen defines its unit separately. | `CAG` |
| 56 | `run_units` | Largest number of consecutive complete general units between the two flanks. Separate runs are never summed. | `12` |
| 57 | `run_positions` | All positions of the longest general run in original read coordinates. Ties are separated by semicolons. Ends are exclusive. | `100-136` |
| 58 | `measurement_class` | Size category inherited from upstream. POINT indicates a point estimate and LOWER_BOUND a lower bound. Quality is assessed separately. | `POINT` |
| 59 | `screen_units` | Longest uninterrupted general run in the search region, in copies, without requiring overlap with the projected interval. May include a neighboring repeat. | `12` |
| 60 | `screen_runs` | Original read coordinates of all runs attaining screen_units. Ties are separated by semicolons. | `100-136` |
| 61 | `projected_units` | Longest run in copies among those overlapping the projected interval by at least one base. Includes copies extending beyond the projection. | `12` |
| 62 | `position_flag` | AGREE indicates a unique longest general screening run that overlaps the projected interval. Flank placement and support require additional checks. | `AGREE` |
| 63 | `unresolved_reason` | Reason for an unresolved general measurement. NOT_UNRESOLVED simply means the decision differs from UNRESOLVED and can occur with REVIEW. | `NOT_UNRESOLVED` |
| 64 | `review_reasons` | Reasons for holding the general call, separated by vertical bars. SCALE_SENSITIVE means the longest run changed with flank width. | `SCALE_SENSITIVE` |
| 65 | `catalog_role` | Role in cross-catalog comparison. PRIMARY denotes a panel entry used as the comparison baseline. | `PRIMARY` |
| 66 | `gap_start` | Zero-based start of the general measurement interval between the flanks on the read. Separate from interruptions recorded in gaps. | `100` |
| 67 | `gap_end` | First base of the right flank on the read. This base is outside the general measurement interval. | `280` |
| 68 | `extended_units` | Longest general run in copies after following contiguous complete units beyond the boundaries of the measurement interval. | `12` |
| 69 | `best_alignment_class` | Selected alignment category. Values include primary, secondary and supplementary. | `primary` |
| 70 | `best_mapq` | Mapping quality of the selected alignment. A value of 255 means unavailable. Base quality is assessed separately. | `60` |
| 71 | `specified_decision` | Quality assessment for the specified motif. May differ from decision. PASS_SHORT indicates that the measurement passed with the 25 and 20 bp flank pair. | `PASS_SHORT` |
| 72 | `specified_count_once` | Set to 1 when included in the number of reads that passed quality checks for the specified motif. If count_once is also 1, the same read appears in both totals. | `1` |
| 73 | `specified_repeat_count` | Longest uninterrupted repeat count. This is the maximum number of consecutive complete copies of the specified motif between the flanks. See specified_extended_n for the value after extension. | `12` |
| 74 | `specified_read_unit` | Motif specified by the panel, oriented to the original read. A reference CAG becomes CTG for a reverse alignment. | `CAG` |
| 75 | `specified_runs` | All positions of the longest run of the specified motif in original read coordinates, with exclusive ends. | `100-136` |
| 76 | `specified_reasons` | Reasons for holding the count for the specified motif. UNMEASURED_NEIGHBOR indicates that a potentially competing neighboring entry could not be measured. | `UNMEASURED_NEIGHBOR` |
| 77 | `flag_bp` | Length in bases of the run selected for the long-repeat list. Equals flag_n times the length of flag_read_unit. Tied runs are never added together. | `132` |
| 78 | `flag_n` | Number of complete copies displayed in the long-repeat list. Check flag_evidence for exploratory values. | `44` |
| 79 | `flag_source` | Method that provided the displayed value. SPECIFIED_GAP gives the longest uninterrupted repeat count for the specified motif between the flanks. | `SPECIFIED_GAP` |
| 80 | `flag_read_unit` | Unit selected for display in original read orientation. May differ from the general raw_unit. | `CTG` |
| 81 | `flag_runs` | All positions attaining the displayed length in the original read, with exclusive ends. Ties are separated by semicolons. | `100-232` |
| 82 | `flag_evidence` | Basis of the displayed value. QC_PASS denotes a counted between-flank measurement, REVIEW_ONLY an uncounted between-flank measurement, DIAGNOSTIC an auxiliary value, and SCREEN_ONLY a screening result. | `QC_PASS` |
| 83 | `shared_read_span` | Other listed targets using the same read bases. OVERLAPPING indicates overlapping genomic entries and DISTINCT indicates separate genomic intervals. NONE means no shared interval. | `OVERLAPPING` |
| 84 | `short20_n` | Exploratory copy count from the general retry using 20 bp flanks. Distinct from PASS_SHORT with 25 and 20 bp flanks. | `12` |
| 85 | `short20_status` | Outcome or reason for holding the general short-flank retry. NO_PAIR_20 means that the 20 bp flanks could not be placed on both sides. | `NO_PAIR_20` |
| 86 | `method` | Additional general search method. SPLICE reconstructs flanks across a junction. ONE_WEAK lengthens the flank on one side. | `SPLICE` |
| 87 | `outcome` | Result of the additional search. NEW_REVIEW records an additional candidate for inspection without changing the original quality assessment. | `NEW_REVIEW` |
| 88 | `split_class` | Split-alignment check for the additional search. NO_SA indicates no supplementary alignment, SA tag or related warning in this check. Ordinary splicing is assessed separately. | `NO_SA` |
| 89 | `retry_n` | Longest general run in copies between the newly placed flanks during the additional search. A period indicates no reported value. | `12` |
| 90 | `specified_extended_n` | Maximum number of consecutive complete copies of the specified motif after extending runs beyond both flank boundaries where possible. | `12` |
| 91 | `native_bp` | Length of the general between-flank run in bases, equal to run_units times the length of raw_unit. The positions and count are checked against the original FASTQ. | `36` |
| 92 | `native_link` | Relationship of the longest general run to upstream segments. ONE_PART indicates overlap with exactly one segment per run. Complete containment is unnecessary. | `ONE_PART` |
| 93 | `screen_bp` | Length in bases of the longest general screening run, equal to screen_units times the length of raw_unit. | `36` |
| 94 | `screen_link` | Relationship of the longest screening run to upstream segments. IN_GAP indicates overlap with the outer span but no component segment. | `ONE_PART` |
| 95 | `specified_bp` | Length in bases of the longest run of the specified motif between the flanks, equal to specified_repeat_count times the length of specified_read_unit. | `36` |
| 96 | `specified_link` | How the longest run of the specified motif overlaps upstream segments. MULTIPLE_PARTS indicates overlap with multiple segments. | `ONE_PART` |
| 97 | `display_bp` | Length of the displayed run in bases after checking its unit and copy count against the original FASTQ. Equals flag_bp when listed. | `132` |
| 98 | `display_link` | Relationship of the displayed run to upstream segments. ELSEWHERE indicates no overlap with the outer span. ABSENT indicates no displayed interval. | `MULTIPLE_PARTS` |
| 99 | `other_long_same_read` | Number of other long-list rows on the same read with different evidence IDs. Several rows can refer to the same locus. | `2` |
| 100 | `other_long_on_parts` | Number of these other rows with any displayed interval overlapping any component segment of the current event by at least one base. | `1` |
| 101 | `other_long_same_target` | Number of these other rows with the same target source and target interval ID, regardless of overlap on the read. | `0` |
| 102 | `raw_checked` | Set to 0 in v0.6.0 because this audit does not match events to the direct screening table. Individual run sequences are checked against FASTQ separately. | `0` |
| 103 | `raw_hits_parts` | Reserved count of directly screened tracts overlapping component segments. A period means unassessed in v0.6.0 and cannot be interpreted as zero. | `.` |
| 104 | `raw_hits_span` | Reserved count of directly screened tracts overlapping the outer span. Unassessed in v0.6.0. Check raw_repeats.tsv.gz separately. | `.` |
| 105 | `aln_n` | Total alignment records examined for the read, including unmapped, secondary and supplementary records. | `3` |
| 106 | `aln_mapped_n` | Number of alignment records with the SAM unmapped flag clear, before checking CIGAR consistency. | `3` |
| 107 | `aln_bad_n` | Number of records with invalid CIGAR syntax, inconsistent strand and flag, invalid reference coordinates or other decoding errors. | `0` |
| 108 | `aln_partial_n` | Number of records where the CIGAR-derived reference end or full read length disagrees with the recorded coordinates or original read length. | `0` |
| 109 | `aln_has_sa` | Set to 1 if any alignment record contains an SA tag for supplementary alignment information. | `1` |
| 110 | `aln_has_chimera` | Set to 1 if any alignment record carries a possible chimera flag. This is a warning only. | `1` |
| 111 | `aln_primary_max_i_bp` | Largest single CIGAR insertion (I) in a valid primary alignment across the whole read, in bases. | `45` |
| 112 | `aln_primary_part_i_bp` | Largest overlap in bases of any one primary-alignment insertion with any one component segment. | `24` |
| 113 | `aln_supp_contig` | Set to 1 for at least one valid supplementary alignment on the target chromosome, even outside the target interval. | `1` |
| 114 | `aln_opp_contig` | Set to 1 for a valid pair of opposite-strand alignments on the target chromosome. Secondary alignments are included. | `1` |
| 115 | `aln_opp_supp_contig` | Set to 1 if at least one member of an opposite-strand pair on the target chromosome is supplementary. | `1` |
| 116 | `aln_opp_span_target` | Set to 1 when both reference spans in an opposite-strand pair overlap the target. This includes overlap through a reference skip (N) or deletion (D) alone. | `1` |
| 117 | `aln_opp_paired_target` | Set to 1 when each alignment in an opposite-strand pair pairs at least one read base to the target through CIGAR M, = or X. | `1` |
| 118 | `aln_opp_shared_ref` | Set to 1 when the opposite-strand alignments pair read bases to at least one shared target reference position. The bases need not match. | `1` |
| 119 | `aln_opp_distinct_target` | Set to 1 when the opposite-strand pair shares a target reference position and the corresponding target envelopes on the original read are disjoint. | `1` |
| 120 | `aln_opp_distinct_parts` | Set to 1 when the target envelopes are disjoint and separate, nonoverlapping component segments align to the same target base on opposite strands. | `1` |
| 121 | `aln_opp_supp_distinct_parts` | Set to 1 if at least one member of the pair establishing aln_opp_distinct_parts is supplementary. | `1` |
| 122 | `aln_status` | OK requires one primary alignment, valid coordinates and components, and no bad or partial records. PARTIAL indicates incomplete checks, NO_ALIGNMENT no mapped records, and UNCHECKED no usable alignment. Check this before interpreting a zero. | `OK` |
| 123 | `review_geometry` | Set to 1 if flip_phase or aln_opp_distinct_target is 1, regardless of the general quality assessment. | `1` |
| 124 | `equal_span_display` | Set to 1 when the displayed length equals the original outer span. The comparison uses lengths alone, so coordinates may differ. | `0` |
| 125 | `equal_span_supported` | Set to 1 when the supported native_bp or the counted specified_bp equals the original outer span. Only lengths are compared. | `0` |
| 126 | `multisegment` | Set to 1 when the original retained event has multiple segments. Always 1 in this table. | `1` |
| 127 | `multi_cohort` | Copy of cohort for review. GT50 means interruptions exceed half the span, LE50 means they occupy at most half, and NO_EXACT indicates no resolved outer length. | `GT50` |
| 128 | `review_motif` | Same value as flip_phase. Set to 1 when distinguishable reverse-complement orientations occur after allowing for phase. | `1` |
| 129 | `review_alignment` | Same value as aln_opp_distinct_target. Set to 1 when disjoint read regions align to the same target base in opposite orientations. | `1` |
| 130 | `review_location` | Set to 1 for a row that passed the general quality checks if native_link differs from ONE_PART. Check for a displaced run or overlap with multiple components. | `0` |
| 131 | `review_boundary` | Set to 1 for a row that passed the general quality checks if native_end differs from BOTH_ENDS_SEEN. Check both ends of the run. | `0` |
| 132 | `review_general_support` | Set to 1 for a row that passed the general quality checks if any of review_motif, review_alignment, review_location or review_boundary is 1. Adds the row to priority review and preserves its original quality assessment. | `1` |
| 133 | `review_reasons_added` | Additional inspection reasons separated by vertical bars. A period indicates none. CHECK_DISPLAY_POSITION alone does not trigger priority review of a general measurement that passed quality checks. | `OPPOSITE_TARGET_REVISIT` |
