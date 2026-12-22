# `report/measurements/shard_NNN/flanks_LOCAL_ONLY.tsv.gz`

[All tables](../index.md) · [Examples](../README.md)

This is a shard-level table. The sample totals are in `report/`. Some files precede the multi-segment checks and can have different columns from the merged outputs.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `run_id` | Analysis run identifier. Use it to separate similarly named reads from different runs. | `RUN01` |
| 2 | `sample_id` | Sample identifier. Include run_id when comparing samples with the same name across runs. | `S01` |
| 3 | `read_id` | Identifier from the original FASTQ header. Use the run and sample identifiers with it when combining results. | `R001` |
| 4 | `target_source` | Catalog defining this target. Use together with target_region_id. | `STRchive` |
| 5 | `target_region_id` | Identifier within the source catalog. HD_HTT identifies an interval and carries no diagnostic interpretation. | `HD_HTT` |
| 6 | `representative_locus_id` | Identifier of the representative locus selected upstream. Retained separately from the catalog entry identifier. | `L001` |
| 7 | `evidence_id` | Identifier linking one candidate to its measurement and recheck records. Include run, sample and read identifiers when joining tables. | `E001` |
| 8 | `repeat_event_id` | Identifier of the retained upstream repeat event. Use it to retrieve the component segments and interruptions. | `T001` |
| 9 | `caller_record_id` | Identifier linking the observation to the corresponding upstream general caller record. | `C001` |
| 10 | `strand` | Orientation of the selected genomic alignment. A minus sign calls for the reverse complement of the forward reference motif. Transcript orientation may differ. | `-` |
| 11 | `projection_id` | Identifier of the record mapping the genomic interval onto the read. Use it to locate the projection record. | `P001` |
| 12 | `catalog_motif_used` | True when the upstream caller used the catalog motif. General support requires true. | `true` |
| 13 | `projected_target_read_start` | Inclusive start of the registered interval projected onto the read. May differ from the measured start. | `133` |
| 14 | `projected_target_read_end` | Exclusive end of the projection on the read. A measured run can extend beyond this position. | `190` |
| 15 | `candidate_window_read_start` | Inclusive start of the search window on the original read. Interrupted repeats also undergo a search of the entire window. | `50` |
| 16 | `candidate_window_read_end` | Exclusive end of the search window on the original read. Complete copies continuing through a boundary can extend beyond the window. | `300` |
| 17 | `raw_tract_start` | Inclusive read start of the original repeat tract before flank-based remeasurement. | `100` |
| 18 | `raw_tract_end` | Exclusive read end of the original repeat tract before flank-based remeasurement. | `232` |
| 19 | `canonical_motif` | Lexicographically first sequence among all rotations of the motif and its reverse complement. This groups equivalent motifs. The actual counted sequence is raw_unit. | `AGC` |
| 20 | `oriented_motif` | Original caller motif in read orientation. It may differ from raw_unit if the general remeasurement changes the starting phase. | `GCT` |
| 21 | `compound_status` | Original repeat structure. SINGLE_MOTIF denotes one motif and INTERRUPTED_SINGLE_MOTIF a single motif with interruptions. | `INTERRUPTED_SINGLE_MOTIF` |
| 22 | `sizing_status` | Original sizing label. LOWER_BOUND_RIGHT_CENSORED indicates incomplete observation on the right. Remeasurement retains this label. | `LOWER_BOUND_RIGHT_CENSORED` |
| 23 | `lps_exact_sequence_bp` | Length in bp of the longest pure stretch identified upstream. Use the motif length to distinguish bases from whole-copy counts. | `132` |
| 24 | `target_chrom` | Reference chromosome for the registered interval on GRCh38. | `chr4` |
| 25 | `target_start` | First included reference position, using zero-based coordinates. | `3074876` |
| 26 | `target_end` | First excluded reference position. In the example, the interval spans 3,074,933 minus 3,074,876, or 57 bp. | `3074933` |
| 27 | `best_alignment_class` | Type of alignment selected for the projection. General measurements require primary to pass quality checks. | `primary` |
| 28 | `best_mapq` | Mapping quality of the selected alignment. Passing the general quality checks requires a value from 20 through 254. This score does not quantify repeat count accuracy. | `60` |
| 29 | `previous` | Historical comparison group. Normal runs report OTHER. | `OTHER` |
| 30 | `block_geometry` | Position of the target relative to the alignment block. SPLICE_EDGE indicates insufficient flanking sequence at an internal splice boundary. SUFFICIENT means at least 25 bp on each side. | `SPLICE_EDGE` |
| 31 | `unit_basis` | How the starting phase was chosen. REFERENCE_ROTATION indicates a rotation to match the start of a pure, whole-copy reference array. CALLER_ROTATION retains the upstream phase. | `REFERENCE_ROTATION` |
| 32 | `raw_unit` | Complete repeat unit used for general counting in the original FASTQ orientation. | `CTG` |
| 33 | `inner_left` | Set to 1 if an interrupted tract starts at the internal search limit and the outer window extends farther left. | `1` |
| 34 | `inner_right` | Set to 1 if an interrupted tract ends at the internal search limit and the outer window extends farther right. | `0` |
| 35 | `outer_left` | Set to 1 if the original tract starts at the left boundary of the search window. | `0` |
| 36 | `outer_right` | Set to 1 if the original tract ends at the right boundary of the search window. | `1` |
| 37 | `pilot_units` | Initial longest complete-copy count from the original tract before correcting the handling of internal search boundaries. | `41` |
| 38 | `inner_units` | Longest count starting within the original tract and following consecutive copies through recognized internal search boundaries. | `44` |
| 39 | `inner_start` | Inclusive read start of the unique longest run in the search corrected for internal boundaries. A dot indicates a tie or no run. | `100` |
| 40 | `inner_end` | Exclusive read end of the unique longest run in the search corrected for internal boundaries. A dot indicates a tie or no run. | `232` |
| 41 | `inner_ties` | Number of longest intervals in the search corrected for internal boundaries. One means a unique maximum, two or more indicate ties and zero indicates no candidate. | `1` |
| 42 | `inner_runs` | All longest runs in the search corrected for internal boundaries, including ties. Intervals use zero-based starts and exclusive ends. | `100-232` |
| 43 | `inner_projected_units` | Longest count overlapping the projection after correcting internal search boundaries. | `44` |
| 44 | `inner_projected_runs` | All longest intervals overlapping the projection after correcting internal search boundaries. | `100-232` |
| 45 | `inner_position_flag` | Comparison of the inner search maximum with the projection-overlapping maximum, using the position_flag rules. | `AGREE` |
| 46 | `screen_units` | Longest run in the general search. The search starts in the original tract for single motifs or the full candidate window for interrupted motifs and follows complete copies at the edges. A value may be available without a flank pair. | `44` |
| 47 | `screen_start` | Inclusive read start of the unique longest run in the overall search. A dot indicates a tie or no run. | `100` |
| 48 | `screen_end` | Exclusive read end of the unique longest run in the overall search. A dot indicates a tie or no run. | `232` |
| 49 | `screen_ties` | Number of longest intervals in the overall search. One means a unique maximum, two or more indicate ties and zero indicates no candidate. | `1` |
| 50 | `screen_runs` | All longest runs in the general search, expressed as zero-based intervals with exclusive ends. | `100-232` |
| 51 | `projected_units` | Longest run among those sharing at least one base with the projected target. The count includes the entire run, including copies outside the projection. | `44` |
| 52 | `projected_start` | Inclusive read start of the unique longest run in the search restricted to runs overlapping the projection by at least one base. A dot indicates a tie or no run. | `100` |
| 53 | `projected_end` | Exclusive read end of the unique longest run in the search restricted to runs overlapping the projection by at least one base. A dot indicates a tie or no run. | `232` |
| 54 | `projected_ties` | Number of longest intervals in the search restricted to runs overlapping the projection by at least one base. One means a unique maximum, two or more indicate ties and zero indicates no candidate. | `1` |
| 55 | `projected_runs` | All longest runs overlapping the projection. Each interval includes the entire run, including bases outside the projection. | `100-232` |
| 56 | `position_flag` | Comparison of the overall and projection-overlapping maxima. AGREE means both searches select the same unique interval. Flank support is evaluated separately. | `AGREE` |
| 57 | `needs_position_review` | Set to 1 for every position_flag except AGREE and NO_COMPLETE_UNIT, including ties and runs outside the projection. A zero alone cannot establish that the call passed quality checks. | `1` |
| 58 | `screen_overlaps_projection` | Set to 1 if the unique overall maximum overlaps the projection by at least one base. A dot indicates no unique position. | `1` |
| 59 | `detached` | Set to 1 if the unique overall maximum shares no bases with the original caller tract. Overlap with the projection is recorded separately. | `1` |
| 60 | `near_read_edge` | Set to 1 if less than one motif length separates either end of the unique overall maximum from the read end. | `1` |
| 61 | `flank_status` | Status of the retired fixed-marker test. This release reports NOT_REQUESTED. See std_pair_status and short_pair_status for current flank results. | `NOT_REQUESTED` |
| 62 | `flank_start` | Legacy fixed-marker start. Use gap_start for the current general interval. | `.` |
| 63 | `flank_end` | Legacy fixed-marker end. Use gap_end for the current general interval. | `.` |
| 64 | `flank_span_bp` | Retired fixed-marker interval length. Use gap_bp for the current distance between flanks. | `.` |
| 65 | `flank_longest_units` | Legacy field for the longest run between fixed markers. Unused in this release. Use run_units for general measurements. | `.` |
| 66 | `flank_total_units` | Retired total count between fixed markers. Adding counts on opposite sides of an interruption overestimates the longest consecutive run. | `.` |
| 67 | `flank_pure` | Legacy field for repeat purity between fixed markers. Use interval_kind for current measurements. | `.` |
| 68 | `qc` | Search warnings about location, boundaries or upstream sizing. CORE_NOT_POINT indicates a sizing class other than POINT. Even with OK, check decision before counting. | `CORE_NOT_POINT` |
| 69 | `weak_seed` | Set to 1 if any maximum across motif rotations extends outside the original window with fewer than two complete in-phase copies in the initial search interval. | `1` |
| 70 | `phase_disjoint` | Set to 1 if a different rotation gives a unique longest run sharing no bases with the original unique maximum. | `1` |
| 71 | `phase_review_changed` | Set to 1 if rotating the motif changes whether the run position requires review. | `1` |
| 72 | `phase_range_ge2` | Set to 1 if the largest and smallest longest-run counts across motif rotations differ by at least two copies. | `1` |
| 73 | `phase_max_units` | Largest observed count among the longest runs for all motif rotations. For the selected general count see run_units. | `45` |
| 74 | `support` | Flank-pair result before final adjudication. Distinguishes standard only, short only, both, conflicting boundaries, conflicting runs and neither. Read decision for the final status. | `SHORT_ONLY` |
| 75 | `opposite_pair` | Set to 1 when the reverse-complemented flanks in reverse order also form a pair on the read. Triggers a general review warning. | `1` |
| 76 | `gap_start` | First base after the left flank in original read coordinates, zero-based and inclusive. | `100` |
| 77 | `gap_end` | First base of the right flank in original read coordinates, zero-based and excluded from the gap. | `232` |
| 78 | `gap_bp` | Distance in bp between the inner flank boundaries, calculated as gap_end minus gap_start. Can include interruptions and partial units. | `132` |
| 79 | `run_units` | Largest number of consecutive complete copies between the selected flanks. Zero means no complete unit was found. A dot means no count was assigned. Check decision for the quality assessment. | `44` |
| 80 | `run_positions` | All longest intervals inside the flanks. With a 3 bp motif, the example represents two tied runs of eight units each. Keep the two counts separate. | `100-124;130-154` |
| 81 | `attribution` | General run assessment. UNIQUE_INSIDE requires one longest run of at least two copies, the same positions at both flank lengths and no complete continuation beyond the gap. The specified-motif table uses a different definition. | `UNIQUE_INSIDE` |
| 82 | `interval_kind` | CONTIGUOUS means the longest run fills the gap. PARTIAL_OR_INTERRUPTED allows partial units or interruptions. NO_UNIT means no complete copy. | `CONTIGUOUS` |
| 83 | `run_start` | Zero-based inclusive read start of the unique longest run between the selected flanks. | `100` |
| 84 | `run_end` | Exclusive read end of the unique longest run between the selected flanks. | `232` |
| 85 | `screen_relation` | Relation of the overall search maximum to the gap maximum. EXACT means one identical position. SHARED_BEST means at least one shared position among tied maxima. | `EXACT` |
| 86 | `projected_relation` | Relation of the projection-overlapping maximum to the gap maximum. INSIDE_OTHER indicates a different run inside the gap, CROSSES a boundary crossing, OUTSIDE no overlap and NO_RUN no run to compare. | `EXACT` |
| 87 | `run_touches_projection` | Set to 1 if the unique longest run between flanks overlaps the projection by at least one base. A dot indicates no unique position. | `1` |
| 88 | `std_pair_status` | For the standard flank test (100 and 50 bp), PAIRED means both widths placed the two flanks, each boundary differed by at most 2 bp between widths and both gaps contained only unambiguous bases. | `PAIRED` |
| 89 | `std_wide_status` | At 100 bp per flank in the standard test, PLACED means the two flanks enclose a positive interval overlapping the projection. WEAK and AMBIGUOUS denote poor or ambiguous matches, reported in left-to-right order. | `PLACED` |
| 90 | `std_narrow_status` | At 50 bp per flank in the standard test, PLACED means the two flanks enclose a positive interval overlapping the projection. WEAK and AMBIGUOUS denote poor or ambiguous matches, reported in left-to-right order. | `PLACED` |
| 91 | `std_wide_start` | Inclusive gap start on the read, immediately after the left 100 bp flank in the standard test. | `100` |
| 92 | `std_wide_end` | Exclusive gap end on the read, at the start of the right 100 bp flank in the standard test. | `232` |
| 93 | `std_narrow_start` | Inclusive gap start on the read, immediately after the left 50 bp flank in the standard test. | `100` |
| 94 | `std_narrow_end` | Exclusive gap end on the read, at the start of the right 50 bp flank in the standard test. | `232` |
| 95 | `std_wide_left_ed` | Minimum edit distance for the 100 bp left flank in the standard test. Counts substitutions, insertions and deletions. | `1` |
| 96 | `std_wide_right_ed` | Minimum edit distance for the 100 bp right flank in the standard test. Counts substitutions, insertions and deletions. | `0` |
| 97 | `std_narrow_left_ed` | Minimum edit distance for the 50 bp left flank in the standard test. Counts substitutions, insertions and deletions. | `1` |
| 98 | `std_narrow_right_ed` | Minimum edit distance for the 50 bp right flank in the standard test. Counts substitutions, insertions and deletions. | `0` |
| 99 | `std_gap_start` | The standard test uses the 100 bp boundaries here. First base after the left flank in original read coordinates, zero-based and inclusive. | `100` |
| 100 | `std_gap_end` | The standard test uses the 100 bp boundaries here. First base of the right flank in original read coordinates, zero-based and excluded from the gap. | `232` |
| 101 | `std_gap_bp` | The standard test uses the 100 bp boundaries here. Distance in bp between the inner flank boundaries, calculated as gap_end minus gap_start. Can include interruptions and partial units. | `132` |
| 102 | `std_run_units` | The standard test uses the 100 bp boundaries here. Largest number of consecutive complete copies between the selected flanks. Zero means no complete unit was found. A dot means no count was assigned. | `44` |
| 103 | `std_run_start` | The standard test uses the 100 bp boundaries here. Zero-based inclusive read start of the unique longest run between the selected flanks. | `100` |
| 104 | `std_run_end` | The standard test uses the 100 bp boundaries here. Exclusive read end of the unique longest run between the selected flanks. | `232` |
| 105 | `std_run_ties` | Number of longest positions within the gap defined by the longer flanks in the standard test (100 and 50 bp). One means a unique maximum. | `1` |
| 106 | `std_run_positions` | The standard test uses the 100 bp boundaries here. All longest intervals inside the flanks. With a 3 bp motif, the example represents two tied runs of eight units each. Keep the two counts separate. | `100-124;130-154` |
| 107 | `std_narrow_units` | Longest count between the shorter flanks in the standard test (100 and 50 bp). | `44` |
| 108 | `std_interval_kind` | The standard test uses the 100 bp boundaries here. CONTIGUOUS means the longest run fills the gap. PARTIAL_OR_INTERRUPTED allows partial units or interruptions. NO_UNIT means no complete copy. | `CONTIGUOUS` |
| 109 | `std_edge_continuation` | For the standard flank test (100 and 50 bp), 1 means at least one longest run between the longer flanks continues by a complete unit across a boundary. | `1` |
| 110 | `std_scale_same_runs` | For the standard flank test (100 and 50 bp), 1 means both flank widths yielded identical longest positions, including all ties. | `1` |
| 111 | `std_attribution` | The standard test uses the 100 bp boundaries here. UNIQUE_INSIDE requires one longest run of at least two copies, the same positions at both flank lengths and no complete continuation beyond the gap. The specified-motif table uses a different definition. | `UNIQUE_INSIDE` |
| 112 | `std_screen_relation` | The standard test uses the 100 bp boundaries here. Relation of the overall search maximum to the gap maximum. EXACT means one identical position. SHARED_BEST means at least one shared position among tied maxima. | `EXACT` |
| 113 | `std_projected_relation` | The standard test uses the 100 bp boundaries here. Relation of the projection-overlapping maximum to the gap maximum. INSIDE_OTHER indicates a different run inside the gap, CROSSES a boundary crossing, OUTSIDE no overlap and NO_RUN no run to compare. | `EXACT` |
| 114 | `std_core_ends` | For the standard flank test (100 and 50 bp), WITHIN5 means the original tract ends are each within 5 bp of the corresponding gap boundary. Larger deviations are OUT for outward, IN for inward or BOTH for both directions. | `WITHIN5` |
| 115 | `std_run_ends` | For the standard flank test (100 and 50 bp), WITHIN5 means the unique longest run ends are each within 5 bp of the corresponding gap boundary. NO_UNIQUE means there is no unique maximum. | `WITHIN5` |
| 116 | `std_run_touches_projection` | The standard test uses the 100 bp boundaries here. Set to 1 if the unique longest run between flanks overlaps the projection by at least one base. A dot indicates no unique position. | `1` |
| 117 | `std_core_start_delta` | Original tract start minus the gap start in bp for the standard test (100 and 50 bp). A negative value means the original tract extends farther left. | `-2` |
| 118 | `std_core_end_delta` | Original tract end minus the gap end in bp for the standard test (100 and 50 bp). A positive value means the original tract extends farther right. | `1` |
| 119 | `short_pair_status` | For the short flank test (25 and 20 bp), PAIRED means both widths placed the two flanks, each boundary differed by at most 2 bp between widths and both gaps contained only unambiguous bases. | `PAIRED` |
| 120 | `short_wide_status` | At 25 bp per flank in the short test, PLACED means the two flanks enclose a positive interval overlapping the projection. WEAK and AMBIGUOUS denote poor or ambiguous matches, reported in left-to-right order. | `PLACED` |
| 121 | `short_narrow_status` | At 20 bp per flank in the short test, PLACED means the two flanks enclose a positive interval overlapping the projection. WEAK and AMBIGUOUS denote poor or ambiguous matches, reported in left-to-right order. | `PLACED` |
| 122 | `short_wide_start` | Inclusive gap start on the read, immediately after the left 25 bp flank in the short test. | `100` |
| 123 | `short_wide_end` | Exclusive gap end on the read, at the start of the right 25 bp flank in the short test. | `232` |
| 124 | `short_narrow_start` | Inclusive gap start on the read, immediately after the left 20 bp flank in the short test. | `100` |
| 125 | `short_narrow_end` | Exclusive gap end on the read, at the start of the right 20 bp flank in the short test. | `232` |
| 126 | `short_wide_left_ed` | Minimum edit distance for the 25 bp left flank in the short test. Counts substitutions, insertions and deletions. | `1` |
| 127 | `short_wide_right_ed` | Minimum edit distance for the 25 bp right flank in the short test. Counts substitutions, insertions and deletions. | `0` |
| 128 | `short_narrow_left_ed` | Minimum edit distance for the 20 bp left flank in the short test. Counts substitutions, insertions and deletions. | `1` |
| 129 | `short_narrow_right_ed` | Minimum edit distance for the 20 bp right flank in the short test. Counts substitutions, insertions and deletions. | `0` |
| 130 | `short_gap_start` | The short test uses the 25 bp boundaries here. First base after the left flank in original read coordinates, zero-based and inclusive. | `100` |
| 131 | `short_gap_end` | The short test uses the 25 bp boundaries here. First base of the right flank in original read coordinates, zero-based and excluded from the gap. | `232` |
| 132 | `short_gap_bp` | The short test uses the 25 bp boundaries here. Distance in bp between the inner flank boundaries, calculated as gap_end minus gap_start. Can include interruptions and partial units. | `132` |
| 133 | `short_run_units` | The short test uses the 25 bp boundaries here. Largest number of consecutive complete copies between the selected flanks. Zero means no complete unit was found. A dot means no count was assigned. | `44` |
| 134 | `short_run_start` | The short test uses the 25 bp boundaries here. Zero-based inclusive read start of the unique longest run between the selected flanks. | `100` |
| 135 | `short_run_end` | The short test uses the 25 bp boundaries here. Exclusive read end of the unique longest run between the selected flanks. | `232` |
| 136 | `short_run_ties` | Number of longest positions within the gap defined by the longer flanks in the short test (25 and 20 bp). One means a unique maximum. | `1` |
| 137 | `short_run_positions` | The short test uses the 25 bp boundaries here. All longest intervals inside the flanks. With a 3 bp motif, the example represents two tied runs of eight units each. Keep the two counts separate. | `100-124;130-154` |
| 138 | `short_narrow_units` | Longest count between the shorter flanks in the short test (25 and 20 bp). | `44` |
| 139 | `short_interval_kind` | The short test uses the 25 bp boundaries here. CONTIGUOUS means the longest run fills the gap. PARTIAL_OR_INTERRUPTED allows partial units or interruptions. NO_UNIT means no complete copy. | `CONTIGUOUS` |
| 140 | `short_edge_continuation` | For the short flank test (25 and 20 bp), 1 means at least one longest run between the longer flanks continues by a complete unit across a boundary. | `1` |
| 141 | `short_scale_same_runs` | For the short flank test (25 and 20 bp), 1 means both flank widths yielded identical longest positions, including all ties. | `1` |
| 142 | `short_attribution` | The short test uses the 25 bp boundaries here. UNIQUE_INSIDE requires one longest run of at least two copies, the same positions at both flank lengths and no complete continuation beyond the gap. The specified-motif table uses a different definition. | `UNIQUE_INSIDE` |
| 143 | `short_screen_relation` | The short test uses the 25 bp boundaries here. Relation of the overall search maximum to the gap maximum. EXACT means one identical position. SHARED_BEST means at least one shared position among tied maxima. | `EXACT` |
| 144 | `short_projected_relation` | The short test uses the 25 bp boundaries here. Relation of the projection-overlapping maximum to the gap maximum. INSIDE_OTHER indicates a different run inside the gap, CROSSES a boundary crossing, OUTSIDE no overlap and NO_RUN no run to compare. | `EXACT` |
| 145 | `short_core_ends` | For the short flank test (25 and 20 bp), WITHIN5 means the original tract ends are each within 5 bp of the corresponding gap boundary. Larger deviations are OUT for outward, IN for inward or BOTH for both directions. | `WITHIN5` |
| 146 | `short_run_ends` | For the short flank test (25 and 20 bp), WITHIN5 means the unique longest run ends are each within 5 bp of the corresponding gap boundary. NO_UNIQUE means there is no unique maximum. | `WITHIN5` |
| 147 | `short_run_touches_projection` | The short test uses the 25 bp boundaries here. Set to 1 if the unique longest run between flanks overlaps the projection by at least one base. A dot indicates no unique position. | `1` |
| 148 | `short_core_start_delta` | Original tract start minus the gap start in bp for the short test (25 and 20 bp). A negative value means the original tract extends farther left. | `-2` |
| 149 | `short_core_end_delta` | Original tract end minus the gap end in bp for the short test (25 and 20 bp). A positive value means the original tract extends farther right. | `1` |
| 150 | `prior_comparison` | Comparison with previously stored flank boundaries. Ordinary reports omit this check and record NOT_TESTED. | `NOT_TESTED` |
| 151 | `other_locus` | Set to 1 if longest runs from distinct genomic intervals overlap on this read. Identical genomic intervals are excluded from this check. | `1` |
| 152 | `overlap_catalog` | Set to 1 when distinct catalog intervals overlap on the genome and their longest runs also overlap on this read. | `1` |
| 153 | `disjoint_catalog` | Set to 1 when nonoverlapping genomic targets have overlapping longest runs on the same read. | `1` |
| 154 | `decision` | General call status. STANDARD_SUPPORT and SHORT_SUPPORT indicate that the measurement passed quality checks using standard or short flanks. REVIEW requires inspection. UNRESOLVED means neither flank test established the interval. | `SHORT_SUPPORT` |
| 155 | `review_reasons` | General review flags separated by vertical bars. OVERLAPPING_CATALOG means that distinct overlapping catalog intervals also share repeat bases on the read. | `OVERLAPPING_CATALOG` |
| 156 | `dev3_decision` | Recorded before terminal rechecks and additional competition checks. General call status. STANDARD_SUPPORT and SHORT_SUPPORT indicate that the measurement passed quality checks using standard or short flanks. REVIEW requires inspection. UNRESOLVED means neither flank test established the interval. | `SHORT_SUPPORT` |
| 157 | `dev3_reasons` | Recorded before terminal rechecks and additional competition checks. General review flags separated by vertical bars. OVERLAPPING_CATALOG means that distinct overlapping catalog intervals also share repeat bases on the read. | `OVERLAPPING_CATALOG` |
| 158 | `dev3_support` | Recorded before terminal rechecks and additional competition checks. Flank-pair result before final adjudication. Distinguishes standard only, short only, both, conflicting boundaries, conflicting runs and neither. Read decision for the final status. | `SHORT_ONLY` |
| 159 | `dev3_short_status` | Recorded before terminal rechecks and additional competition checks. For the short flank test (25 and 20 bp), PAIRED means both widths placed the two flanks, each boundary differed by at most 2 bp between widths and both gaps contained only unambiguous bases. | `PAIRED` |
| 160 | `dev3_run_units` | Recorded before terminal rechecks and additional competition checks. Largest number of consecutive complete copies between the selected flanks. Zero means no complete unit was found. A dot means no count was assigned. Check decision for the quality assessment. | `44` |
| 161 | `dev3_run_positions` | Recorded before terminal rechecks and additional competition checks. All longest intervals inside the flanks. With a 3 bp motif, the example represents two tied runs of eight units each. Keep the two counts separate. | `100-124;130-154` |
| 162 | `terminal_side` | Side rechecked at an alignment end when the block supplied fewer than 25 bp on one side. UPSTREAM means lower reference coordinates, DOWNSTREAM higher coordinates and NONE no terminal recheck. | `UPSTREAM` |
| 163 | `profile_role` | Legacy general measurement label, currently GENERAL. See catalog_role for the role of the entry. | `GENERAL` |
| 164 | `full_unit_runs` | All continuous tracts of complete units in the gap, including shorter runs. Intervals have zero-based starts and exclusive ends. | `100-124;130-154` |
| 165 | `nonunit_bp` | Total bases between the flanks outside complete repeat units, including partial units at either end. | `6` |
| 166 | `intervening_bp` | Numbers of bases separating successive uninterrupted runs, listed in order and separated by commas. Overlapping runs have a separation of zero. | `6` |
| 167 | `projection_relation` | Relation of the unique longest run in the gap to the projection. CONTAINS covers the entire projection, PARTIAL overlaps part of it and DISJOINT shares no bases. TIED indicates multiple maxima. | `CONTAINS` |
| 168 | `htt_cag_units` | Retired HTT-specific count. Use specified_repeat_count in specified_motif_measurements.tsv.gz for the longest uninterrupted repeat count. | `.` |
| 169 | `htt_cag_runs` | Retired HTT-specific positions. Use specified_runs in the merged report for all tied positions. | `.` |
| 170 | `htt_comparison` | Retired HTT-specific comparison label. For current comparisons see profile_pair and profile_pair_extended. | `NOT_PAIRED` |
| 171 | `count_once` | Set to 1 for the representative general call that passed quality checks after deduplication. Zero can indicate failed checks or a suppressed duplicate. Report generation also checks conflicting rows at one target. | `1` |
| 172 | `profile_primary` | Retired primary-entry flag. This release writes 0. Identify the primary entry using catalog_role equal to PRIMARY. | `0` |
| 173 | `catalog_consistent_only` | Set to 1 for a PRIMARY row under review solely for catalog overlap when the harmonized count and all longest positions agree before extension and all rows in the group are measurable without a terminal recheck. This flag alone cannot establish that the call passed quality checks. | `1` |
| 174 | `measurement_class` | Upstream sizing category. EXACT_SPAN gives POINT. Any sizing label containing LOWER_BOUND gives LOWER_BOUND. Other labels give OTHER. Endpoint checks preserve this category. | `LOWER_BOUND` |
| 175 | `extended_start` | Inclusive read start after extending the unique longest run to the left. Unchanged if there are no additional copies on that side. | `97` |
| 176 | `extended_end` | Exclusive read end after extending the unique longest run to the right. Unchanged if there are no additional copies on that side. | `232` |
| 177 | `left_excess_bp` | Bases by which the extended run exceeds the left gap boundary. Partial copies at the boundary can make this value a nonmultiple of the unit length. | `3` |
| 178 | `right_excess_bp` | Bases by which the extended run exceeds the right gap boundary. | `0` |
| 179 | `extra_units` | Number of complete copies added by extension, calculated as extended_units minus run_units. | `1` |
| 180 | `extended_units` | Count after extending the unique longest run in both directions by consecutive complete units. This diagnostic count leaves run_units unchanged. | `45` |
| 181 | `read_edge` | A value of 1 means less than one unit length remains on at least one side of the extended run. Further copies may be unobservable. | `1` |
| 182 | `unresolved_reason` | Principal reason the short-flank test failed in an unresolved call. WIDE_ONE_WEAK means one 25 bp flank matched poorly. Other decisions carry NOT_UNRESOLVED. | `WIDE_ONE_WEAK` |
| 183 | `edge_class` | Side on which the unique longest run extends past a gap boundary. LEFT, RIGHT or BOTH indicates overhang. INSIDE means no overhang and NO_UNIQUE means no run suitable for extension. | `LEFT` |
| 184 | `edge_bucket` | Larger of the two boundary overhangs, grouped as 0, 1–5, 6–10, 11–25 or at least 26 bp. NONE means zero. UNAVAILABLE means no estimate. | `BP1_5` |
| 185 | `review_start` | Inclusive start between the flanks retained after the initial 20/18 bp check. | `100` |
| 186 | `review_end` | Exclusive end between the flanks retained after the initial 20/18 bp check. | `232` |
| 187 | `review_units` | Provisional count from the initial 20/18 bp check for a weak 25 bp flank on one side. Excluded from supported counts. | `44` |
| 188 | `review_run_positions` | Unique longest run from the initial 20/18 bp check. Removed if a different locus or strand competes for the same read bases. | `100-232` |
| 189 | `trial_status` | Result of the initial 20/18 bp recheck limited to selected weak-flank cases. PAIR20_18 supplies a provisional value. NOT_TARGETED means ineligible. See short20_status for the later check of all unresolved candidates. | `PAIR20_18` |
| 190 | `marker14_review` | Legacy review flag for fixed 14 bp markers. Always 0 in this version and unused in general decisions. | `0` |
| 191 | `marker14_subset` | Legacy eligibility flag for fixed 14 bp markers. Always 0 in this version. | `0` |
| 192 | `trial_competes` | Set to 1 when another locus or strand competes for the same bases as the preliminary 20/18 bp result and that result is withdrawn. | `1` |
| 193 | `pre_guard_decision` | General decision immediately before checking for competing flanks outside the selected interval. See decision for the final result. | `SHORT_SUPPORT` |
| 194 | `rival_pair` | Set to 1 if a competing pair outside the selected gap changes a supported call to REVIEW. See rival_class for the reason. | `1` |
| 195 | `rival_class` | RIVAL_FLANK_PAIR indicates another plausible pair of flanks and a repeat outside the selected gap. RIVAL_LOWER_IDENTITY indicates a match under a more permissive check. NONE means no rival detected or no test. | `RIVAL_FLANK_PAIR` |
| 196 | `catalog_role` | PRIMARY denotes the panel entry selected for comparison and REFERENCE a panel entry without a designated alternative. NESTED, COVERS and IDENTICAL describe the alternative interval relative to the panel entry. OTHER denotes other targets. | `PRIMARY` |
| 197 | `catalog_base` | Identifier of the corresponding panel entry for this target or comparator. A dot indicates no matching entry. | `HD_HTT` |
| 198 | `profile_read_unit` | Motif shared by the panel entry and comparator, in read orientation. It can differ from raw_unit. | `CTG` |
| 199 | `profile_bounded_n` | Longest count using the harmonized unit within the flanks of each catalog entry. | `44` |
| 200 | `profile_bounded_runs` | All longest intervals using the harmonized unit within each entry’s flanks. | `100-232` |
| 201 | `profile_extended_n` | Longest count after extending every run of the harmonized motif beyond the gap wherever complete copies continue. | `45` |
| 202 | `profile_extended_runs` | All longest positions after extending harmonized runs. A different run can become the longest. | `97-232` |
| 203 | `profile_pair` | Comparison of the count and all longest positions before extension on the PRIMARY row. SAME requires identical positive counts and positions. COUNT and POSITION indicate discrepancies. | `SAME` |
| 204 | `profile_pair_extended` | Comparison after extension on the PRIMARY row. NO_COMPARATOR means no measurable alternative and COMPARATOR_CONFLICT means the alternatives disagree. | `SAME` |
