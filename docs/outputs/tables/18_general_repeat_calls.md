# `final/general_repeat_calls.tsv`

[All tables](../index.md) · [Examples](../README.md)

The plain and gzip versions share the same columns.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `schema_version` | Version of the table schema. The software version is recorded separately. | `0.4.2` |
| 2 | `run_id` | Run identifier. Keep records from different runs separate when joining tables. | `Run01` |
| 3 | `sample_id` | Sample identifier. Use it together with the run identifier. | `S01` |
| 4 | `caller_record_id` | Identifier for an attempt in general_repeat_calls. Even a skipped attempt receives an ID. | `C01` |
| 5 | `evidence_id` | Key shared by all five core tables for the same run, read, target interval and representative locus. | `EV01` |
| 6 | `materialization_status` | Outcome of grouping attempts into events. RETAINED_PRIMARY_EVENT and RETAINED_ADDITIONAL_EVENT denote retained calls. COMPETING_OVERLAPPING_ATTEMPT marks a competing call, CALLED_NOT_RETAINED a discarded result and NOT_CALLED an attempt without a result. | `RETAINED_PRIMARY_EVENT` |
| 7 | `repeat_event_id` | Identifier of an event formed by grouping overlapping tracts on the original read within one evidence record. Use it to find segments and interruptions. | `E01` |
| 8 | `primary_repeat_call_id` | ID of the main segment. Match to repeat_call_id in repeat_segments. This can be missing for competing attempts. | `Sg01` |
| 9 | `projection_id` | ID of the projection from genomic coordinates to the read. Joins the projection table to the core attempt. | `P01` |
| 10 | `read_id` | Original FASTQ read identifier. A read can have multiple alignments or candidate targets. | `R001` |
| 11 | `target_region_id` | Catalog identifier for the target interval. Another catalog may contain a nearby or overlapping entry. | `T01` |
| 12 | `target_source` | Catalog that supplied the target, such as STRchive or TRExplorer. | `STRchive` |
| 13 | `region_type` | Catalog region type. TR denotes a tandem repeat and VC denotes a variation cluster. | `TR` |
| 14 | `representative_locus_id` | Representative locus for this target. Corresponds to locus_id in the other core tables. | `L01` |
| 15 | `assignment_rank` | Candidate rank within the read, starting at 1. Ranking considers target overlap, distance, alignment class, MAPQ and total soft clipping. | `1` |
| 16 | `read_candidate_target_count` | Total number of candidate targets for the read, including targets without a measurement or support. | `3` |
| 17 | `scan_priority` | Priority assigned before scanning. The example denotes a group of directly overlapping targets. The report assesses support separately. | `P2_OTHER_EXACT` |
| 18 | `scan_strategy` | Planned search method, such as a simple periodic, multiple-motif or long-unit scan. Check integration_status for unsupported methods. | `SIMPLE_PERIODIC_SCAN` |
| 19 | `geometry_class` | Relationship between target and alignment. BOTH_FLANKS_PROJECTABLE means a target projection and at least 30 aligned bases on each genomic side under the defaults. Repeat presence still requires sequence evidence. | `BOTH_FLANKS_PROJECTABLE` |
| 20 | `potential_evidence_class` | Preliminary coverage category based on the alignment, such as two-sided, one-sided or unclassified. Assigned before repeat measurement. | `SPAN_POTENTIAL` |
| 21 | `strand` | Alignment orientation relative to the reference genome. A minus sign indicates a reverse alignment. Transcriptional direction is a separate property. | `+` |
| 22 | `best_mapq` | Mapping quality of the selected alignment. A value of 255 means quality is unavailable. | `60` |
| 23 | `catalog_motifs` | Comma-separated candidate motifs from the catalog. | `CAG` |
| 24 | `candidate_window_read_start` | Start of the search window on the original read. Normally 100 bp before the projected start, clipped to the read boundary. | `400` |
| 25 | `candidate_window_read_end` | Exclusive end of the search window on the original read. Normally 100 bp after the projected end, clipped to the read boundary. | `630` |
| 26 | `projected_target_read_start` | Start of the target interval projected onto the original read using the CIGAR string. The measured repeat may begin elsewhere. | `500` |
| 27 | `projected_target_read_end` | Exclusive end of the target projection on the original read. A repeat may extend beyond this position. | `530` |
| 28 | `integration_status` | CALLED means the caller returned a result. CALLER_ERROR indicates an execution error. NOT_ATTEMPTED labels cover missing projections, missing window sequences and unsupported methods. | `CALLED` |
| 29 | `caller_error` | Error message from the caller. Check integration_status even when this field is empty because the caller may have skipped the attempt. | `.` |
| 30 | `local_prior_start` | Projected target start relative to the input window. Subtract the window start from the projected start on the read. | `100` |
| 31 | `local_prior_end` | Projected target end relative to the input window. Subtract the window start from the projected end on the read. | `130` |
| 32 | `raw_prior_start` | Start of the projected interval used by the caller, in original read coordinates. | `500` |
| 33 | `raw_prior_end` | Exclusive end of the projected interval used by the caller, in original read coordinates. | `530` |
| 34 | `raw_tract_start` | Measured start on the original read. Add read_start in this table to the window start. | `497` |
| 35 | `raw_tract_end` | Measured end on the original read. Add read_end in this table to the window start. | `530` |
| 36 | `caller_version` | Name and version of the core repeat caller. The software package has a separate version. | `rnatr_general_repeat_caller_ref_v0.4.1` |
| 37 | `call_status` | Core assessment. PASS requires a total motif_path_bp of at least three times the primary motif length and purity of at least 0.55. Otherwise the result is LOW_CONFIDENCE. | `PASS` |
| 38 | `canonical_motif` | Lexicographically smallest rotation of the shortest repeat unit or its reverse complement. The read may start at a different phase. | `AGC` |
| 39 | `oriented_motif` | Motif in the orientation and phase selected for the read. | `CAG` |
| 40 | `motif_source` | Motif source. CATALOG indicates a registered motif. DENOVO_CONTEXT and DENOVO_RESIDUAL indicate candidates inferred from surrounding or residual sequence, respectively. | `CATALOG` |
| 41 | `read_start` | Start relative to the caller input. If the window starts at 400, a value of 97 gives position 497 on the read. | `97` |
| 42 | `read_end` | Exclusive end relative to the caller input. If the window starts at 400, a value of 130 gives position 530 on the read. | `130` |
| 43 | `repeat_bp_observed` | Span in bp from the first segment start to the last segment end, including intervening interruptions. | `30` |
| 44 | `motif_path_bp` | Bases traversed in the motif model. Counts matches, mismatches and deletions, excluding insertions in the read. | `30` |
| 45 | `repeat_units_path` | Model path length divided by the primary motif length. For multiple motifs this cannot be interpreted as a count of uninterrupted copies. | `10` |
| 46 | `score` | Sum of alignment scores for all component segments against the repeat model. | `60` |
| 47 | `score_per_read_bp` | Score divided by the observed span in bp. At event level the denominator includes interruptions. | `2` |
| 48 | `matches` | Bases matching the repeat model. Genomic alignment statistics are recorded separately. | `30` |
| 49 | `mismatches` | Bases that differ from the repeat model. | `0` |
| 50 | `insertions` | Extra bases in the read relative to the repeat model. | `0` |
| 51 | `deletions` | Bases missing from the read relative to the repeat model. | `0` |
| 52 | `purity` | Matches divided by the sum of matches, mismatches, insertions and deletions. Excludes interruptions between segments. | `1` |
| 53 | `prior_start` | Projected start within the sequence used by the caller. Usually identical to local_prior_start for a window. | `100` |
| 54 | `prior_end` | Projected end within the sequence used by the caller. Usually identical to local_prior_end for a window. | `130` |
| 55 | `prior_span_bp` | Length in bp of the projected interval, calculated as prior_end minus prior_start. | `30` |
| 56 | `left_extension_bp` | Bases extending to the left of the projected start. Zero if the measured tract does not extend past that boundary. | `3` |
| 57 | `right_extension_bp` | Bases extending to the right of the projected end. Zero if the measured tract does not extend past that boundary. | `0` |
| 58 | `catalog_motif_used` | True if any segment uses a canonical motif found in the target catalog entry. | `true` |
| 59 | `lps_exact_sequence_bp` | Longest uninterrupted sequence matching a motif exactly within any segment, in bp. Includes partial units at the ends. | `30` |
| 60 | `lps_inferred_bp` | Observed length in bp of the longest segment modeled as continuous. It can include mismatches. | `30` |
| 61 | `lps_status` | Identifier of the method for computing the longest periodic sequence. It carries no read-level quality decision. | `IMPLEMENTED_REFERENCE_V0.3.0` |
| 62 | `compound_status` | SINGLE_MOTIF indicates one motif, INTERRUPTED_SINGLE_MOTIF indicates a gap between segments of that motif, and COMPOUND indicates multiple distinct motifs. | `INTERRUPTED_SINGLE_MOTIF` |
| 63 | `repeat_segment_count` | Number of segments making up the repeat tract. One segment may contain many copies. | `1` |
| 64 | `distinct_motif_count` | Number of distinct canonical motifs in the segments. An interrupted repeat can have fewer motifs than segments. | `1` |
| 65 | `interruption_count` | Number of positive-length gaps between component segments. Zero can also indicate that no event was retained. | `1` |
| 66 | `repeat_segments_json` | JSON array of component motifs, window positions and scores. For original read coordinates, use repeat_segments. | `[…]` |
| 67 | `interruption_segments_json` | JSON array of gaps between segments in window coordinates. An empty array means no recorded interruptions. | `[]` |
| 68 | `evidence_geometry` | Coverage supplied to the caller. SPAN covers both ends, CENSORED labels indicate incomplete ends, and UNKNOWN indicates uncertain coverage. | `SPAN` |
| 69 | `sequence_context` | Sequence analyzed by the core caller. PROJECTION_WINDOW denotes a window around the projected target and FULL_READ denotes the entire read. | `PROJECTION_WINDOW` |
| 70 | `sizing_status` | EXACT_SPAN requires PASS, both flanks and no window-edge limitation. Incomplete coverage or limited context yields a lower bound for a passing call. A low-confidence result yields LOW_CONFIDENCE. | `EXACT_SPAN` |
| 71 | `exact_repeat_bp` | Full length in bp when the caller identified both boundaries. May include interruptions, so it can exceed the longest uninterrupted repeat. | `30` |
| 72 | `lower_bound_bp` | Minimum observed span in bp. For EXACT_SPAN this equals the measured length. | `30` |
| 73 | `interval_lower_bp` | Lower endpoint of the length interval in bp. Retains the observed minimum when a passing call has only a lower bound. | `30` |
| 74 | `interval_upper_bp` | Upper endpoint of the length interval in bp. Missing if only the lower bound is available. | `30` |
| 75 | `left_boundary_status` | Evidence for the left boundary. Possible states reflect a sequence boundary, censored alignment, proximity to the window edge or low confidence. | `SEQUENCE_BOUNDED` |
| 76 | `right_boundary_status` | Evidence for the right boundary. CONTEXT_EDGE means the tract approaches the window edge and may extend beyond it. | `CONTEXT_EDGE` |
| 77 | `context_limited` | True when either end lies within max(3, twice the primary motif length) bp of the projection window edge. The sequence may extend beyond the window. | `false` |
| 78 | `touches_left_sequence_edge` | True if the tract begins within max(3, twice the primary motif length) bp of the start of the input sequence. | `false` |
| 79 | `touches_right_sequence_edge` | True if the tract ends within max(3, twice the primary motif length) bp of the end of the input sequence. | `false` |
| 80 | `prior_overlap_bp` | Overlap in bp between the measured repeat interval and the projected target. | `30` |
| 81 | `alternative_canonical_motif` | Canonical motif of the second-ranked hypothesis. Missing when the caller ranked only one motif. | `AAG` |
| 82 | `alternative_score` | Ranking score of the second hypothesis. The caller scores motif selection separately from alignment of the full repeat tract. | `24.5` |
| 83 | `primary_minus_alternative_score` | Top ranking score minus the second ranking score. A smaller difference indicates closer competition. | `43` |
| 84 | `hypothesis_count` | Number of motif hypotheses ranked at this target. Several hypotheses can describe the same locus. | `2` |
| 85 | `note` | Notes from the caller. The example describes how the projected interval guided boundary selection. | `Prior-anchored…` |
