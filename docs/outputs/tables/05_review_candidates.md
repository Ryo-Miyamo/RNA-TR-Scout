# `report/review_candidates.tsv.gz`

[All tables](../index.md) · [Examples](../README.md)

General measurements. An observation that passed quality checks may reappear for inspection. Count it only once.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `sample_id` | Sample identifier. Include run_id when comparing samples with the same name across runs. | `S01` |
| 2 | `gene` | Gene symbol linked to the panel entry or its comparator. A dot indicates that no gene was assigned. | `HTT` |
| 3 | `target_source` | Catalog defining this target. Use together with target_region_id. | `STRchive` |
| 4 | `target_region_id` | Identifier within the source catalog. HD_HTT identifies an interval and carries no diagnostic interpretation. | `HD_HTT` |
| 5 | `target_chrom` | Reference chromosome for the registered interval on GRCh38. | `chr4` |
| 6 | `target_start` | First included reference position, using zero-based coordinates. | `3074876` |
| 7 | `target_end` | First excluded reference position. In the example, the interval spans 3,074,933 minus 3,074,876, or 57 bp. | `3074933` |
| 8 | `motif_ref_forward` | Unit used for general counting, written on the forward reference strand. For a reverse alignment, CTG in the read becomes CAG here. | `CAG` |
| 9 | `read_id` | Identifier from the original FASTQ header. Use the run and sample identifiers with it when combining results. | `R001` |
| 10 | `decision` | General call status. PASS_STANDARD and PASS_SHORT indicate that the measurement passed quality checks using standard or short flanks. REVIEW requires inspection. UNRESOLVED means neither flank test established the interval. | `PASS_SHORT` |
| 11 | `review_copy` | A value of 1 marks an observation that passed quality checks and is also listed for inspection. Count its evidence_id only once. | `1` |
| 12 | `measurement_class` | Upstream sizing category. EXACT_SPAN gives POINT. Any sizing label containing LOWER_BOUND gives LOWER_BOUND. Other labels give OTHER. Endpoint checks preserve this category. | `LOWER_BOUND` |
| 13 | `run_units` | Largest number of consecutive complete copies between the selected flanks. Zero means no complete unit was found. A dot means no count was assigned. Check decision for the quality assessment. | `44` |
| 14 | `extended_units` | Count after extending the unique longest run in both directions by consecutive complete units. This diagnostic count leaves run_units unchanged. | `45` |
| 15 | `screen_units` | Longest run in the general search. The search starts in the original tract for single motifs or the full candidate window for interrupted motifs and follows complete copies at the edges. A value may be available without a flank pair. | `44` |
| 16 | `projected_units` | Longest run among those sharing at least one base with the projected target. The count includes the entire run, including copies outside the projection. | `44` |
| 17 | `review_units` | Provisional count from the initial 20/18 bp check for a weak 25 bp flank on one side. Excluded from qc_pass. | `44` |
| 18 | `flank_longest_units` | Legacy field for the longest run between fixed markers. Unused in this release. Use run_units for general measurements. | `.` |
| 19 | `view_reason` | Reason for displaying the row, such as inconsistent measurements on one read or a position warning. Check the additional multi-segment flags separately. | `SAME_READ_CONFLICT` |
| 20 | `review_reasons` | General review flags separated by vertical bars. OVERLAPPING_CATALOG means that distinct overlapping catalog intervals also share repeat bases on the read. | `OVERLAPPING_CATALOG` |
| 21 | `unresolved_reason` | Principal reason the short-flank test failed in an unresolved call. WIDE_ONE_WEAK means one 25 bp flank matched poorly. Other decisions carry NOT_UNRESOLVED. | `WIDE_ONE_WEAK` |
| 22 | `gap_bp` | Distance in bp between the inner flank boundaries, calculated as gap_end minus gap_start. Can include interruptions and partial units. | `132` |
| 23 | `gap_start` | First base after the left flank in original read coordinates, zero-based and inclusive. | `100` |
| 24 | `gap_end` | First base of the right flank in original read coordinates, zero-based and excluded from the gap. | `232` |
| 25 | `run_positions` | All longest intervals inside the flanks. With a 3 bp motif, the example represents two tied runs of eight units each. Keep the two counts separate. | `100-124;130-154` |
| 26 | `extended_start` | Inclusive read start after extending the unique longest run to the left. Unchanged if there are no additional copies on that side. | `97` |
| 27 | `extended_end` | Exclusive read end after extending the unique longest run to the right. Unchanged if there are no additional copies on that side. | `232` |
| 28 | `extra_units` | Number of complete copies added by extension, calculated as extended_units minus run_units. | `1` |
| 29 | `left_excess_bp` | Bases by which the extended run exceeds the left gap boundary. Partial copies at the boundary can make this value a nonmultiple of the unit length. | `3` |
| 30 | `right_excess_bp` | Bases by which the extended run exceeds the right gap boundary. | `0` |
| 31 | `edge_bucket` | Larger of the two boundary overhangs, grouped as 0, 1–5, 6–10, 11–25 or at least 26 bp. NONE means zero. UNAVAILABLE means no estimate. | `BP1_5` |
| 32 | `read_edge` | A value of 1 means less than one unit length remains on at least one side of the extended run. Further copies may be unobservable. | `1` |
| 33 | `projected_target_read_start` | Inclusive start of the registered interval projected onto the read. May differ from the measured start. | `133` |
| 34 | `projected_target_read_end` | Exclusive end of the projection on the read. A measured run can extend beyond this position. | `190` |
| 35 | `screen_runs` | All longest runs in the general search, expressed as zero-based intervals with exclusive ends. | `100-232` |
| 36 | `projected_runs` | All longest runs overlapping the projection. Each interval includes the entire run, including bases outside the projection. | `100-232` |
| 37 | `position_flag` | Comparison of the overall and projection-overlapping maxima. AGREE means both searches select the same unique interval. Flank support is evaluated separately. | `AGREE` |
| 38 | `needs_position_review` | Set to 1 for every position_flag except AGREE and NO_COMPLETE_UNIT, including ties and runs outside the projection. A zero alone cannot establish that the call passed quality checks. | `1` |
| 39 | `catalog_consistent_only` | Set to 1 for a PRIMARY row under review solely for catalog overlap when the harmonized count and all longest positions agree before extension and all rows in the group are measurable without a terminal recheck. This flag alone cannot establish that the call passed quality checks. | `1` |
| 40 | `strand` | Orientation of the selected genomic alignment. A minus sign calls for the reverse complement of the forward reference motif. Transcript orientation may differ. | `-` |
| 41 | `raw_unit` | Complete repeat unit used for general counting in the original FASTQ orientation. | `CTG` |
| 42 | `unit_basis` | How the starting phase was chosen. REFERENCE_ROTATION indicates a rotation to match the start of a pure, whole-copy reference array. CALLER_ROTATION retains the upstream phase. | `REFERENCE_ROTATION` |
| 43 | `canonical_motif` | Lexicographically first sequence among all rotations of the motif and its reverse complement. This groups equivalent motifs. The actual counted sequence is raw_unit. | `AGC` |
| 44 | `count_once` | Set to 1 for the representative general call that passed quality checks after deduplication. Zero can indicate failed checks or a suppressed duplicate. Report generation also checks conflicting rows at one target. | `1` |
| 45 | `support` | Flank-pair result before final adjudication. Distinguishes standard only, short only, both, conflicting boundaries, conflicting runs and neither. Read decision for the final status. | `SHORT_ONLY` |
| 46 | `sizing_status` | Original sizing label. LOWER_BOUND_RIGHT_CENSORED indicates incomplete observation on the right. Remeasurement retains this label. | `LOWER_BOUND_RIGHT_CENSORED` |
| 47 | `interval_kind` | CONTIGUOUS means the longest run fills the gap. PARTIAL_OR_INTERRUPTED allows partial units or interruptions. NO_UNIT means no complete copy. | `CONTIGUOUS` |
| 48 | `trial_status` | Result of the initial 20/18 bp recheck limited to selected weak-flank cases. PAIR20_18 supplies a provisional value. NOT_TARGETED means ineligible. See short20_status for the later check of all unresolved candidates. | `PAIR20_18` |
| 49 | `review_start` | Inclusive start between the flanks retained after the initial 20/18 bp check. | `100` |
| 50 | `review_end` | Exclusive end between the flanks retained after the initial 20/18 bp check. | `232` |
| 51 | `review_run_positions` | Unique longest run from the initial 20/18 bp check. Removed if a different locus or strand competes for the same read bases. | `100-232` |
| 52 | `marker14_review` | Legacy review flag for fixed 14 bp markers. Always 0 in this version and unused in general decisions. | `0` |
| 53 | `marker14_subset` | Legacy eligibility flag for fixed 14 bp markers. Always 0 in this version. | `0` |
| 54 | `flank_status` | Status of the retired fixed-marker test. This release reports NOT_REQUESTED. See std_pair_status and short_pair_status for current flank results. | `NOT_REQUESTED` |
| 55 | `flank_pure` | Legacy field for repeat purity between fixed markers. Use interval_kind for current measurements. | `.` |
| 56 | `flank_start` | Legacy fixed-marker start. Use gap_start for the current general interval. | `.` |
| 57 | `flank_end` | Legacy fixed-marker end. Use gap_end for the current general interval. | `.` |
| 58 | `terminal_side` | Side rechecked at an alignment end when the block supplied fewer than 25 bp on one side. UPSTREAM means lower reference coordinates, DOWNSTREAM higher coordinates and NONE no terminal recheck. | `UPSTREAM` |
| 59 | `projection_relation` | Relation of the unique longest run in the gap to the projection. CONTAINS covers the entire projection, PARTIAL overlaps part of it and DISJOINT shares no bases. TIED indicates multiple maxima. | `CONTAINS` |
| 60 | `attribution` | General run assessment. UNIQUE_INSIDE requires one longest run of at least two copies, the same positions at both flank lengths and no complete continuation beyond the gap. The specified-motif table uses a different definition. | `UNIQUE_INSIDE` |
| 61 | `rival_class` | RIVAL_FLANK_PAIR indicates another plausible pair of flanks and a repeat outside the selected gap. RIVAL_LOWER_IDENTITY indicates a match under a more permissive check. NONE means no rival detected or no test. | `RIVAL_FLANK_PAIR` |
| 62 | `std_pair_status` | For the standard flank test (100 and 50 bp), PAIRED means both widths placed the two flanks, each boundary differed by at most 2 bp between widths and both gaps contained only unambiguous bases. | `PAIRED` |
| 63 | `short_pair_status` | For the short flank test (25 and 20 bp), PAIRED means both widths placed the two flanks, each boundary differed by at most 2 bp between widths and both gaps contained only unambiguous bases. | `PAIRED` |
| 64 | `block_geometry` | Position of the target relative to the alignment block. SPLICE_EDGE indicates insufficient flanking sequence at an internal splice boundary. SUFFICIENT means at least 25 bp on each side. | `SPLICE_EDGE` |
| 65 | `best_alignment_class` | Type of alignment selected for the projection. General measurements require primary to pass quality checks. | `primary` |
| 66 | `best_mapq` | Mapping quality of the selected alignment. Passing the general quality checks requires a value from 20 through 254. This score does not quantify repeat count accuracy. | `60` |
| 67 | `weak_seed` | Set to 1 if any maximum across motif rotations extends outside the original window with fewer than two complete in-phase copies in the initial search interval. | `1` |
| 68 | `phase_disjoint` | Set to 1 if a different rotation gives a unique longest run sharing no bases with the original unique maximum. | `1` |
| 69 | `phase_range_ge2` | Set to 1 if the largest and smallest longest-run counts across motif rotations differ by at least two copies. | `1` |
| 70 | `phase_review_changed` | Set to 1 if rotating the motif changes whether the run position requires review. | `1` |
| 71 | `profile_role` | Legacy general measurement label, currently GENERAL. See catalog_role for the role of the entry. | `GENERAL` |
| 72 | `htt_cag_units` | Retired HTT-specific count. Use specified_repeat_count in specified_motif_measurements.tsv.gz for the longest uninterrupted repeat count. | `.` |
| 73 | `htt_cag_runs` | Retired HTT-specific positions. Use specified_runs for the positions of all tied longest runs. | `.` |
| 74 | `htt_comparison` | Retired HTT-specific comparison label. For current comparisons see profile_pair and profile_pair_extended. | `NOT_PAIRED` |
| 75 | `catalog_role` | PRIMARY denotes the panel entry selected for comparison and REFERENCE a panel entry without a designated alternative. NESTED, COVERS and IDENTICAL describe the alternative interval relative to the panel entry. OTHER denotes other targets. | `PRIMARY` |
| 76 | `catalog_base` | Identifier of the corresponding panel entry for this target or comparator. A dot indicates no matching entry. | `HD_HTT` |
| 77 | `profile_read_unit` | Motif shared by the panel entry and comparator, in read orientation. It can differ from raw_unit. | `CTG` |
| 78 | `profile_bounded_n` | Longest count using the harmonized unit within the flanks of each catalog entry. | `44` |
| 79 | `profile_bounded_runs` | All longest intervals using the harmonized unit within each entry’s flanks. | `100-232` |
| 80 | `profile_extended_n` | Longest count after extending every run of the harmonized motif beyond the gap wherever complete copies continue. | `45` |
| 81 | `profile_extended_runs` | All longest positions after extending harmonized runs. A different run can become the longest. | `97-232` |
| 82 | `profile_pair` | Comparison of the count and all longest positions before extension on the PRIMARY row. SAME requires identical positive counts and positions. COUNT and POSITION indicate discrepancies. | `SAME` |
| 83 | `profile_pair_extended` | Comparison after extension on the PRIMARY row. NO_COMPARATOR means no measurable alternative and COMPARATOR_CONFLICT means the alternatives disagree. | `SAME` |
| 84 | `specified_panel` | CATALOG80 denotes a panel entry, COMPARATOR its designated alternative and MISMATCH a discrepancy between the identifier and coordinates. | `CATALOG80` |
| 85 | `qc` | Search warnings about location, boundaries or upstream sizing. CORE_NOT_POINT indicates a sizing class other than POINT. Even with OK, check decision before counting. | `CORE_NOT_POINT` |
| 86 | `run_id` | Analysis run identifier. Use it to separate similarly named reads from different runs. | `RUN01` |
| 87 | `caller_record_id` | Identifier linking the observation to the corresponding upstream general caller record. | `C001` |
| 88 | `evidence_id` | Identifier linking one candidate to its measurement and recheck records. Include run, sample and read identifiers when joining tables. | `E001` |
| 89 | `projection_id` | Identifier of the record mapping the genomic interval onto the read. Use it to locate the projection record. | `P001` |
| 90 | `multisegment` | Set to 1 if the original repeat event has multiple component intervals. Multiple alignments alone do not meet this definition. | `1` |
| 91 | `multi_cohort` | GT50 means the total interruption length exceeds half of exact_repeat_bp. LE50 means at most half. NO_EXACT means exact_repeat_bp was unavailable. | `GT50` |
| 92 | `review_motif` | Set to 1 when component motifs include distinguishable reverse complements after accounting for motif rotations. | `1` |
| 93 | `review_alignment` | Set to 1 when distinct opposite-strand alignments revisit the same target. | `1` |
| 94 | `review_location` | Set to 1 when the general run passes quality checks and overlaps either zero or multiple component intervals of the upstream event. | `1` |
| 95 | `review_boundary` | Set to 1 when the general measurement passed quality checks but lacks a BOTH_ENDS_SEEN result. | `1` |
| 96 | `review_general_support` | Set to 1 when a general result passed quality checks but warrants closer inspection for motif, alignment, position or boundary warnings. The original quality assessment is preserved. | `1` |
| 97 | `review_reasons_added` | Reasons added during multi-segment review. May include a warning about the displayed position alone. Read alongside review_reasons. | `MOTIF_REVERSED` |
