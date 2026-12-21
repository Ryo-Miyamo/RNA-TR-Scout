# `final/read_evidence.tsv`

[All tables](../index.md) · [Examples](../README.md)

The plain and gzip versions share the same columns.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `schema_version` | Version of the table schema. The software version is recorded separately. | `0.4.2` |
| 2 | `run_id` | Run identifier. Keep records from different runs separate when joining tables. | `Run01` |
| 3 | `sample_id` | Sample identifier. Use it together with the run identifier. | `S01` |
| 4 | `evidence_id` | Key shared by all five core tables for the same run, read, target interval and representative locus. | `EV01` |
| 5 | `read_id` | Original FASTQ read identifier. A read can have multiple alignments or candidate targets. | `R001` |
| 6 | `read_length_bp` | Full length of the original read in bp, including sequence outside the search window. | `1000` |
| 7 | `mean_read_q` | Arithmetic mean of the per-base Phred quality scores in the FASTQ read. MAPQ measures alignment quality separately. | `23.5` |
| 8 | `target_region_id` | Catalog identifier for the target interval. Another catalog may contain a nearby or overlapping entry. | `T01` |
| 9 | `target_source` | Catalog that supplied the target, such as STRchive or TRExplorer. | `STRchive` |
| 10 | `region_type` | Catalog region type. TR denotes a tandem repeat and VC denotes a variation cluster. | `TR` |
| 11 | `analysis_mode` | Analysis approach specified for the target. copy_number_first prioritizes repeat counts and sequence_level prioritizes sequence structure. | `copy_number_first` |
| 12 | `locus_id` | Representative locus identifier. Matches representative_locus_id in general_repeat_calls. | `L01` |
| 13 | `motif` | Read-oriented motif of the selected event. If no event was retained, a single catalog motif can appear here instead. | `CAG` |
| 14 | `canonical_motif` | Lexicographically smallest rotation of the shortest repeat unit or its reverse complement. The read may start at a different phase. | `AGC` |
| 15 | `primary_alignment_id` | Alignment ID selected for the best projection. Check alignment_class_best for the actual alignment class. | `A01` |
| 16 | `assignment_status` | Fixed compatibility label for this catalog hypothesis. It does not establish that the read maps uniquely to this locus. | `assigned_unique` |
| 17 | `assignment_rank` | Candidate rank within the read, starting at 1. Ranking considers target overlap, distance, alignment class, MAPQ and total soft clipping. | `1` |
| 18 | `competing_locus_count` | Number of candidate targets for the read minus one. May include nearby or overlapping catalog entries. | `2` |
| 19 | `target_overlap_bp` | Overlap in bp between the selected genomic alignment block and the target. The overlap can include deletions. | `30` |
| 20 | `target_distance_bp` | Distance in bp between the selected block and the target. Zero means the intervals touch or overlap. | `0` |
| 21 | `mapq_best` | Mapping quality of the selected alignment. A value of 255 indicates unavailable quality. Repeat support is assessed separately. | `60` |
| 22 | `alignment_class_best` | Class of the selected alignment. Values include primary, secondary and supplementary. | `primary` |
| 23 | `strand` | Alignment orientation relative to the reference genome. A minus sign indicates a reverse alignment. Transcriptional direction is a separate property. | `+` |
| 24 | `left_flank_anchor_bp` | Aligned bases to the genomic left of the target, counted within 100 bp by default. The report stage uses separate flank lengths. | `100` |
| 25 | `right_flank_anchor_bp` | Aligned bases to the genomic right of the target, counted within 100 bp by default. | `100` |
| 26 | `left_flank_identity` | Sequence identity of the left flank. The current projection step leaves this field empty. | `.` |
| 27 | `right_flank_identity` | Sequence identity of the right flank. The current projection step leaves this field empty. | `.` |
| 28 | `left_flank_unique` | Whether the left flank is unique. The current projection step leaves this unassessed. A missing value does not mean false. | `.` |
| 29 | `right_flank_unique` | Whether the right flank is unique. The current projection step leaves this unassessed. A missing value does not mean false. | `.` |
| 30 | `evidence_class` | Extent of the observed event. SPAN indicates an exact_span with both ends covered. CENSORED labels indicate incomplete coverage at one or both ends. UNRESOLVED means the extent is unknown. | `SPAN` |
| 31 | `sizing_status` | Core length classification. exact_span gives the full interval length, lower_bound gives a minimum, no_call means no reliable length and not_attempted indicates no completed call. | `exact_span` |
| 32 | `repeat_call_count` | Number of component segments across all events for this evidence record. This counts repeat_segments rows. Each segment may contain many repeat copies. | `2` |
| 33 | `best_repeat_call_id` | ID of the main segment of the selected event. Match to repeat_call_id in repeat_segments. | `Sg01` |
| 34 | `repeat_bp_estimate` | Span in bp of the best event when the core caller could determine both ends. May include internal interruptions. | `30` |
| 35 | `repeat_bp_lower_bound` | Lower bound on the span in bp. A fully bounded event also has this field set to its measured length. Check sizing_status. | `30` |
| 36 | `repeat_bp_upper_bound` | Upper bound on the span in bp. Missing when only a minimum length is available. | `30` |
| 37 | `repeat_units_estimate` | Model-based copy count for an event with one canonical motif. Can be fractional. Missing for multiple canonical motifs. | `10` |
| 38 | `repeat_purity` | Matches divided by the sum of matches, mismatches, insertions and deletions for the best event. Excludes interruptions between segments. | `1` |
| 39 | `interruption_count` | Number of positive-length gaps between component segments. Zero can also indicate that no event was retained. | `1` |
| 40 | `molecule_cluster_id` | ID for grouping reads from the same molecule. The current core tables leave this field unset. | `.` |
| 41 | `confidence_label` | Core confidence label. CALLED with PASS yields MEDIUM. All other attempts yield LOW. These labels have no calibrated probability. | `MEDIUM` |
| 42 | `confidence_score` | Numerical confidence score. The current version leaves this field unset. | `.` |
| 43 | `qc_status` | Core quality status. A caller error yields FAIL. Skipped calls, low confidence or zero overlap with the projected target yield WARN. Other calls yield PASS. | `PASS` |
| 44 | `qc_flags` | Semicolon-separated flags for the best attempt, including proximity to the search window edge, low confidence and compound structure. | `CONTEXT_LIMITED` |
| 45 | `failure_code` | Reason for a missing or questionable measurement. The example indicates an unsupported search strategy. NONE means no listed reason applies. | `GENERAL_CALLER_UNSUPPORTED_STRATEGY` |
| 46 | `notes` | Identifier of the program that converted the core results into the five tables. | `rnatr_native_v041_to_evidence_v042_materializer_v0.1.2` |
| 47 | `best_projection_id` | Projection ID of the best attempt. Match to projection_id in the retained projection table. | `P01` |
| 48 | `best_caller_record_id` | ID of the best attempt. Match to caller_record_id in general_repeat_calls. | `C01` |
| 49 | `caller_attempt_count` | Number of attempt records for this evidence record, including skipped calls. | `1` |
| 50 | `caller_called_count` | Number of attempts with integration_status set to CALLED, including low-confidence results. | `1` |
| 51 | `caller_error_count` | Number of attempts marked as caller errors or containing an error message. | `0` |
| 52 | `repeat_event_count` | Number of events for this evidence record. Equals the number of matching repeat_events rows. | `1` |
| 53 | `best_repeat_event_id` | Best event ID. Match to repeat_event_id in repeat_events. | `E01` |
| 54 | `best_caller_version` | Version of the core repeat caller used for the selected attempt. | `rnatr_general_repeat_caller_ref_v0.4.1` |
| 55 | `best_caller_integration_status` | Execution status of the selected attempt. CALLED means the caller returned a result, which can have low confidence. | `CALLED` |
| 56 | `best_caller_call_status` | Assessment of the periodic sequence in the best attempt. See the core rules for PASS and LOW_CONFIDENCE. | `PASS` |
| 57 | `best_caller_sizing_status` | Original length classification for the best attempt. The label can indicate why the result is a lower bound, such as incomplete coverage or a window edge. | `EXACT_SPAN` |
| 58 | `motif_source` | Motif source. CATALOG indicates a registered motif. DENOVO_CONTEXT and DENOVO_RESIDUAL indicate candidates inferred from surrounding or residual sequence, respectively. | `CATALOG` |
| 59 | `compound_status` | SINGLE_MOTIF indicates one motif, INTERRUPTED_SINGLE_MOTIF indicates a gap between segments of that motif, and COMPOUND indicates multiple distinct motifs. | `INTERRUPTED_SINGLE_MOTIF` |
| 60 | `lps_exact_sequence_bp` | Longest uninterrupted sequence matching a motif exactly within any segment, in bp. Includes partial units at the ends. | `30` |
| 61 | `lps_inferred_bp` | Observed length in bp of the longest segment modeled as continuous. It can include mismatches. | `30` |
| 62 | `lps_status` | Identifier of the method for computing the longest periodic sequence. It carries no read-level quality decision. | `IMPLEMENTED_REFERENCE_V0.3.0` |
| 63 | `caller_evidence_geometry` | Observed coverage supplied to the caller. SPAN covers both ends. LEFT_CENSORED, RIGHT_CENSORED and BOTH_CENSORED indicate missing ends. UNKNOWN indicates uncertain coverage. | `SPAN` |
| 64 | `sequence_context` | Sequence analyzed by the core caller. PROJECTION_WINDOW denotes a window around the projected target and FULL_READ denotes the entire read. | `PROJECTION_WINDOW` |
| 65 | `context_limited` | True when either end lies within max(3, twice the primary motif length) bp of the projection window edge. The sequence may extend beyond the window. | `false` |
| 66 | `prior_overlap_bp` | Overlap in bp between the measured repeat interval and the projected target. | `30` |
| 67 | `hypothesis_count` | Number of motif hypotheses ranked at this target. Several hypotheses can describe the same locus. | `2` |
| 68 | `alternative_canonical_motif` | Canonical motif of the second-ranked hypothesis. Missing when the caller ranked only one motif. | `AAG` |
| 69 | `alternative_score` | Ranking score of the second hypothesis. The caller scores motif selection separately from alignment of the full repeat tract. | `24.5` |
| 70 | `primary_minus_alternative_score` | Top ranking score minus the second ranking score. A smaller difference indicates closer competition. | `43` |
| 71 | `left_flank_uniqueness_status` | Whether the left flank was tested for uniqueness. NOT_ASSESSED means no test was performed. | `NOT_ASSESSED` |
| 72 | `right_flank_uniqueness_status` | Whether the right flank was tested for uniqueness. NOT_ASSESSED means no test was performed. | `NOT_ASSESSED` |
