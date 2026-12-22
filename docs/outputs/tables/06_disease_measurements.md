# `report/specified_motif_measurements.tsv.gz`

[All tables](../index.md) · [Examples](../README.md)

Use `specified_repeat_count` for the longest uninterrupted repeat count for the specified motif. `run_units` retains the general count for comparison.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `run_id` | Identifier for the analysis run. Include this key when linking records so that repeated analyses remain separate. | `RUN01` |
| 2 | `sample_id` | Identifier for the sample. Summarize each locus separately for each sample. | `S01` |
| 3 | `read_id` | Read name from the original FASTQ. Use it to trace multiple candidate loci and repeat searches on the same read. | `R001` |
| 4 | `evidence_id` | Identifier for the candidate within a read. Join detailed records using this identifier together with run_id, sample_id and read_id. | `EV001` |
| 5 | `gene` | Gene associated with the panel entry. Use primary_id to distinguish multiple registered intervals for one gene. | `HTT` |
| 6 | `primary_id` | Identifier of the primary STRchive interval. This ID stays fixed when there are several comparison entries. | `HD_HTT` |
| 7 | `strand` | Orientation of the read alignment relative to the forward genomic strand. For a minus-strand alignment, count the reverse complement of the genomic motif in the original read. The direction of transcription is a separate property. | `-` |
| 8 | `native_motif` | General measurement unit expressed on the forward genomic strand. Its starting base may differ from the specified motif. | `CAG` |
| 9 | `decision` | General decision for this primary entry. PASS_STANDARD and PASS_SHORT indicate that the measurement passed quality checks. REVIEW calls for inspection. UNRESOLVED means that the measurement could not be established. | `REVIEW` |
| 10 | `count_once` | A value of 1 counts this read once in the general tally. Duplicate observations can have 0 even if they passed quality checks. Use specified_count_once for the specified motif. | `0` |
| 11 | `measurement_class` | Length classification inherited from the upstream caller. EXACT_SPAN maps to POINT, any sizing_status containing LOWER_BOUND maps to LOWER_BOUND, and all other values map to OTHER. Recounting both ends leaves this class unchanged. | `LOWER_BOUND` |
| 12 | `run_units` | Maximum number of uninterrupted complete copies of the general motif between the two flanks of the primary entry. Zero means no complete unit. A dot means no value. | `44` |
| 13 | `run_positions` | All positions attaining run_units. Intervals on the original read are zero-based and end-exclusive. Semicolons separate tied runs. | `9638-9770` |
| 14 | `review_reasons` | Reasons for reviewing the general measurement. The example indicates overlapping measured runs from different catalog entries. A vertical bar separates reasons. | `OVERLAPPING_CATALOG` |
| 15 | `specified_motif` | Motif specified by the panel on the forward genomic strand, including the specified starting base. | `CAG` |
| 16 | `specified_motif_tx` | Motif specified by the panel in the orientation of the registered transcript. It can differ from the forward genomic motif for a gene transcribed from the minus strand. | `CAG` |
| 17 | `specified_read_unit` | Unit specified by the panel and oriented to the original read. A forward CAG corresponds to CTG on a reverse alignment. A dot indicates an undefined unit. | `CTG` |
| 18 | `specified_repeat_count` | Longest uninterrupted repeat count. This is the maximum number of consecutive complete copies of the specified motif between the primary flanks. See specified_runs for all tied positions. Zero means no complete copy. A dot means no count is available. | `44` |
| 19 | `specified_runs` | All intervals giving specified_repeat_count on the original FASTQ read. The zero-based start is inclusive and the end exclusive. A span of 132 bp divided by 3 bp gives 44 copies. | `9638-9770` |
| 20 | `extended_n` | Largest copy count after extending each run across the boundaries while complete units continue without interruption. This check preserves the original reported count. | `44` |
| 21 | `extended_runs` | All positions of the longest runs of the specified motif after extension. Compare positions even if the maximum count is unchanged. | `9638-9770` |
| 22 | `specified_decision` | Quality assessment for the specified motif. PASS_STANDARD requires standard flanks. PASS_SHORT uses only the short flank pair. REVIEW indicates outstanding concerns and UNRESOLVED an indeterminate result. | `PASS_SHORT` |
| 23 | `specified_count_once` | A value of 1 counts the observation once among reads that passed quality checks for this panel interval. Keep it separate from general counts. Check attribution for additional locus verification. | `1` |
| 24 | `specified_reasons` | Unresolved issues affecting the count for the specified motif. The example indicates that the primary flanks could not define an interval. A vertical bar separates reasons. Separate fields retain resolved flags. | `NO_PRIMARY_GAP` |
| 25 | `resolution` | Comparison result. SAME indicates matching bounded and extended runs. ALT_EXTENDED indicates agreement after extending the comparator. SINGLE means no measurable comparator, CONFLICT a discrepancy and UNRESOLVED an indeterminate comparison. Check specified_decision separately. | `SAME` |
| 26 | `alternate_rows` | Number of comparison rows on this read. Includes entries with different boundaries and qualifying entries at identical coordinates. | `1` |
| 27 | `alternate_measured` | Number of comparison rows with a defined interval between flanks. A value of zero can occur even when comparison entries exist. | `1` |
| 28 | `alternate_ids` | IDs of comparison entries on this read, separated by vertical bars. | `TR:4-3074876-3074968:4-3074876-3074968-C` |
| 29 | `identical_ids` | IDs of comparison entries matching the primary chromosome, start and end. A dot indicates none. | `.` |
| 30 | `alternate_flags` | Union of general review flags on the comparison entries. The original flags remain visible after reconciliation. | `CHECK_MOTIF\|OVERLAPPING_CATALOG` |
| 31 | `other_genomic` | Other overlapping genomic entries outside the comparison group. IDENTICAL means equal coordinates, INSIDE lies within the primary interval, COVERS contains the primary interval and PARTIAL overlaps it partially. | `PARTIAL@TRExplorer:ID2` |
| 32 | `third_overlaps` | Additional entries whose observed runs overlap the primary or comparator evidence on this read. Includes entries at distant genomic loci. | `INSIDE@TRExplorer:ID2` |
| 33 | `unmeasured_neighbors` | Other genomic entries overlapping the primary interval without a demonstrably overlapping run or a measurable flank interval. These require review. | `TRExplorer:ID2` |
| 34 | `rival_recheck` | Check for a second pair of flanks surrounding the same unit outside the selected read interval. CLEAR means no competitor detected and NOT_RUN means the test was skipped. | `CLEAR` |
| 35 | `support` | Flank placement in the general analysis. BOTH indicates both length pairs, STANDARD_ONLY the 100 and 50 bp pair, and SHORT_ONLY the 25 and 20 bp pair. Conflicting or unresolved placements have separate codes. Read the final decision separately. | `SHORT_ONLY` |
| 36 | `flank_status` | Legacy field for a fixed sequence marker check. v0.6.0 leaves it at NOT_REQUESTED. Use support for the current paired-flank result. | `NOT_REQUESTED` |
| 37 | `flank_pure` | Legacy field for purity between fixed sequence markers. Unused in v0.6.0. Use pure_gap to assess the current interval. | `.` |
| 38 | `flank_longest_units` | Legacy field for the longest run between fixed sequence markers. Unused in v0.6.0. Use specified_repeat_count for the current bounded count. | `.` |
| 39 | `primary_resolved_flags` | Original flags on the primary entry cleared by recounting and competition checks when the count for the specified motif passed quality checks. | `OVERLAPPING_CATALOG` |
| 40 | `alternate_resolved_flags` | Original comparison flags cleared when the count for the specified motif met the quality criteria and resolution was SAME or ALT_EXTENDED. | `CHECK_MOTIF\|OVERLAPPING_CATALOG` |
| 41 | `alternate_details` | JSON array with each comparison ID, original flags, decision, unit and position. When measurable, it also includes counts and positions after recounting with the specified motif. An empty array means no comparison entry. | `[]` |
| 42 | `sizing_status` | Detailed upstream length classification. The example indicates a lower bound due to right censoring. EXACT_SPAN indicates that the upstream caller observed the full span. | `LOWER_BOUND_RIGHT_CENSORED` |
| 43 | `terminal_side` | Side examined in the terminal search. UPSTREAM indicates lower genomic coordinates and DOWNSTREAM higher coordinates. NONE indicates neither. | `UPSTREAM` |
| 44 | `run_check` | Test of the ends of the longest run of the specified motif. BOTH_ENDS_SEEN requires a unique run of at least two units, no change after extension, and enough unambiguous sequence to rule out one further copy on each side. | `BOTH_ENDS_SEEN` |
| 45 | `closed_n` | Longest uninterrupted repeat count for the specified motif, recorded only for BOTH_ENDS_SEEN. Locus attribution needs a separate check. | `44` |
| 46 | `closed_start` | Inclusive start of the run with both ends observed, measured from zero on the original read. | `9638` |
| 47 | `closed_end` | Exclusive end of the run with both ends observed on the original read. Subtract closed_start to obtain the length in bases. | `9770` |
| 48 | `pure_gap` | A value of 1 means the verified run fills the entire interval between flanks. Zero indicates additional sequence. A dot means the test was unavailable. | `1` |
| 49 | `geometry` | Check of the CIGAR, projection, primary alignment quality and neighboring alignments. CHIMERIC indicates a candidate flag or SA tag. It cannot establish molecular chimerism. | `CLEAR` |
| 50 | `placement` | Replays the positions and edit distances at each successful flank width. CLEAR requires identical inner boundaries and no opposite-orientation placement. | `CLEAR` |
| 51 | `terminal_check` | Reassessment of a held terminal candidate on a temporary copy. RECHECKED means the remaining checks passed with matching counts and positions. The original quality assessment is retained. | `RECHECKED` |
| 52 | `attribution` | Additional locus check. SUPPORTED_OBSERVED requires a passing quality assessment plus verified run ends, alignment and flank placement. TERMINAL_PROVISIONAL marks a provisional terminal result. HELD indicates insufficient evidence for attribution. | `SUPPORTED_OBSERVED` |
| 53 | `supported_observed_n` | Count recorded only for SUPPORTED_OBSERVED. Use measurement_class to separate point estimates from lower bounds. | `44` |
| 54 | `terminal_observed_n` | Provisional count after a terminal recheck resulting in TERMINAL_PROVISIONAL. Exclude it from the total that passed quality checks. | `44` |
| 55 | `trial_status` | General 20 and 18 bp flank search. PAIR20_18 gives provisional boundaries. TERMINAL_EXCLUDED indicates exclusion near an alignment end. See short20_status for the corresponding search with the specified motif. | `TERMINAL_EXCLUDED` |
| 56 | `short20_status` | Outcome of the 20 and 18 bp search for the specified motif. DIAGNOSTIC_ONLY gives a provisional result, ALIGNMENT_HOLD flags alignment concerns and CATALOG_CONFLICT indicates another overlapping entry. None automatically qualifies a result as passing. | `DIAGNOSTIC_ONLY` |
| 57 | `short20_n` | Longest run of at least two complete copies of the specified motif in the interval defined by identical inner boundaries at 20 and 18 bp. Review the flags before interpreting this provisional count. | `44` |
| 58 | `short20_runs` | All intervals giving short20_n on the original read, zero-based and end-exclusive. | `9738-9870` |
| 59 | `short20_geometry` | Alignment check for the provisional panel interval. CLEAR alone does not establish that the observation passed quality checks. | `CLEAR` |
| 60 | `short20_start` | Zero-based inclusive start of the provisional interval between flanks. This can differ from the start of the longest run. | `9738` |
| 61 | `short20_end` | Exclusive end of the provisional interval for the specified motif on the original read. | `9870` |
| 62 | `short20_marker` | Legacy fixed marker recheck field. Unused in v0.6.0. | `.` |
| 63 | `multisegment` | A value of 1 indicates an upstream event audited as several repeat segments. This flag does not count separate read alignments. | `1` |
| 64 | `multi_cohort` | Total interruption length relative to the original exact_repeat_bp. GT50 means greater than 50%, LE50 at most 50%, and NO_EXACT means the denominator is unavailable or zero. | `GT50` |
| 65 | `review_motif` | A value of 1 flags distinct reverse-complement motif orientations across segments after allowing cyclic rotations. | `1` |
| 66 | `review_alignment` | A value of 1 flags a separate opposite-strand alignment revisiting the same target. | `1` |
| 67 | `review_location` | A value of 1 flags a longest run that passed the general quality checks but could not be assigned to one component segment. | `1` |
| 68 | `review_boundary` | A value of 1 flags a longest run that passed the general quality checks but whose ends could not both be verified. | `1` |
| 69 | `review_general_support` | A value of 1 puts an observation that passed the general quality checks in the additional multisegment review for orientation, position or boundaries. This leaves the decision for the specified motif unchanged. | `1` |
| 70 | `review_reasons_added` | Additional reasons from the multisegment review. The example calls for checking the ends of a run that passed the general quality checks. May also include a warning specific to the position displayed in the long-repeat list. | `CHECK_SUPPORTED_ENDS` |
