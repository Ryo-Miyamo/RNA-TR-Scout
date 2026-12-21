# `final/repeat_events.tsv`

[All tables](../index.md) · [Examples](../README.md)

The plain and gzip versions share the same columns.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `schema_version` | Version of the table schema. The software version is recorded separately. | `0.4.2` |
| 2 | `run_id` | Run identifier. Keep records from different runs separate when joining tables. | `Run01` |
| 3 | `sample_id` | Sample identifier. Use it together with the run identifier. | `S01` |
| 4 | `repeat_event_id` | Identifier of an event formed by grouping overlapping tracts on the original read within one evidence record. Use it to find segments and interruptions. | `E01` |
| 5 | `evidence_id` | Key shared by all five core tables for the same run, read, target interval and representative locus. | `EV01` |
| 6 | `primary_caller_record_id` | Core attempt selected to represent this event. Match to caller_record_id in general_repeat_calls. | `C01` |
| 7 | `primary_repeat_call_id` | ID of the main segment. Match to repeat_call_id in repeat_segments. This can be missing for competing attempts. | `Sg01` |
| 8 | `read_id` | Original FASTQ read identifier. A read can have multiple alignments or candidate targets. | `R001` |
| 9 | `locus_id` | Representative locus identifier. Matches representative_locus_id in general_repeat_calls. | `L01` |
| 10 | `event_index` | Zero-based event number within an evidence record, ordered by position on the original read. | `0` |
| 11 | `read_start` | Zero-based start on the original read. The interval includes this position. | `500` |
| 12 | `read_end` | Exclusive end on the original read. The interval stops before this position. | `530` |
| 13 | `repeat_bp_observed` | Span in bp from the first segment start to the last segment end, including intervening interruptions. | `30` |
| 14 | `exact_repeat_bp` | Full length in bp when the caller identified both boundaries. May include interruptions, so it can exceed the longest uninterrupted repeat. | `30` |
| 15 | `repeat_bp_lower_bound` | Lower bound on the span in bp. A fully bounded event also has this field set to its measured length. Check sizing_status. | `30` |
| 16 | `repeat_bp_upper_bound` | Upper bound on the span in bp. Missing when only a minimum length is available. | `30` |
| 17 | `repeat_units_estimate` | Model-based copy count for an event with one canonical motif. Can be fractional. Missing for multiple canonical motifs. | `10` |
| 18 | `canonical_motif` | Lexicographically smallest rotation of the shortest repeat unit or its reverse complement. The read may start at a different phase. | `AGC` |
| 19 | `oriented_motif` | Motif in the orientation and phase selected for the read. | `CAG` |
| 20 | `motif_source` | Motif source. CATALOG indicates a registered motif. DENOVO_CONTEXT and DENOVO_RESIDUAL indicate candidates inferred from surrounding or residual sequence, respectively. | `CATALOG` |
| 21 | `compound_status` | SINGLE_MOTIF indicates one motif, INTERRUPTED_SINGLE_MOTIF indicates a gap between segments of that motif, and COMPOUND indicates multiple distinct motifs. | `INTERRUPTED_SINGLE_MOTIF` |
| 22 | `segment_count` | Number of component segments in this event. Count rows in repeat_segments with the same repeat_event_id. | `2` |
| 23 | `distinct_motif_count` | Number of distinct canonical motifs in the segments. An interrupted repeat can have fewer motifs than segments. | `1` |
| 24 | `interruption_count` | Number of positive-length gaps between component segments. Zero can also indicate that no event was retained. | `1` |
| 25 | `purity` | Matches divided by the sum of matches, mismatches, insertions and deletions. Excludes interruptions between segments. | `1` |
| 26 | `score` | Sum of alignment scores for all component segments against the repeat model. | `60` |
| 27 | `score_per_read_bp` | Score divided by the observed span in bp. At event level the denominator includes interruptions. | `2` |
| 28 | `lps_exact_sequence_bp` | Longest uninterrupted sequence matching a motif exactly within any segment, in bp. Includes partial units at the ends. | `30` |
| 29 | `lps_inferred_bp` | Observed length in bp of the longest segment modeled as continuous. It can include mismatches. | `30` |
| 30 | `lps_status` | Identifier of the method for computing the longest periodic sequence. It carries no read-level quality decision. | `IMPLEMENTED_REFERENCE_V0.3.0` |
| 31 | `evidence_class` | Extent of the observed event. SPAN indicates an exact_span with both ends covered. CENSORED labels indicate incomplete coverage at one or both ends. UNRESOLVED means the extent is unknown. | `SPAN` |
| 32 | `sizing_status` | Core length classification. exact_span gives the full interval length, lower_bound gives a minimum, no_call means no reliable length and not_attempted indicates no completed call. | `exact_span` |
| 33 | `caller_sizing_status` | Original length classification returned by the caller before it was summarized in sizing_status. | `EXACT_SPAN` |
| 34 | `call_status` | Core assessment. PASS requires a total motif_path_bp of at least three times the primary motif length and purity of at least 0.55. Otherwise the result is LOW_CONFIDENCE. | `PASS` |
| 35 | `caller_evidence_geometry` | Observed coverage supplied to the caller. SPAN covers both ends. LEFT_CENSORED, RIGHT_CENSORED and BOTH_CENSORED indicate missing ends. UNKNOWN indicates uncertain coverage. | `SPAN` |
| 36 | `sequence_context` | Sequence analyzed by the core caller. PROJECTION_WINDOW denotes a window around the projected target and FULL_READ denotes the entire read. | `PROJECTION_WINDOW` |
| 37 | `context_limited` | True when either end lies within max(3, twice the primary motif length) bp of the projection window edge. The sequence may extend beyond the window. | `false` |
| 38 | `prior_overlap_bp` | Overlap in bp between the measured repeat interval and the projected target. | `30` |
| 39 | `hypothesis_count` | Number of motif hypotheses ranked at this target. Several hypotheses can describe the same locus. | `2` |
| 40 | `alternative_canonical_motif` | Canonical motif of the second-ranked hypothesis. Missing when the caller ranked only one motif. | `AAG` |
| 41 | `alternative_score` | Ranking score of the second hypothesis. The caller scores motif selection separately from alignment of the full repeat tract. | `24.5` |
| 42 | `primary_minus_alternative_score` | Top ranking score minus the second ranking score. A smaller difference indicates closer competition. | `43` |
| 43 | `event_flags` | Event flags. The example indicates that multiple attempts competed for the same part of the read. | `OVERLAPPING_CALLER_ATTEMPTS` |
| 44 | `match_bp_total` | Total matching bases across the component segments. | `30` |
| 45 | `mismatch_bp_total` | Total mismatched bases across the component segments. | `1` |
| 46 | `insertion_bp_total` | Total inserted bases across the component segments. | `1` |
| 47 | `deletion_bp_total` | Total deleted bases across the component segments. | `0` |
| 48 | `interruption_bp_total` | Total bases in interruptions between segments. Insertions and deletions within segments are counted separately. | `4` |
| 49 | `mismatch_fraction` | Mismatches divided by the sum of matches, mismatches, insertions and deletions. The example is 1/32. | `0.03125` |
| 50 | `indel_fraction` | Insertions plus deletions divided by the sum of matches, mismatches, insertions and deletions. | `0.03125` |
| 51 | `edit_fraction` | Mismatches, insertions and deletions divided by the sum of all four alignment counts, including matches. The example is 2/32. | `0.0625` |
| 52 | `discordance_origin_status` | Whether the caller assessed a biological or technical origin for sequence differences. Currently unassessed. | `NOT_ASSESSED` |
| 53 | `discordance_origin_confidence` | Confidence in the inferred origin of differences. Currently unassessed. | `NOT_ASSESSED` |
| 54 | `discordance_origin_evidence_flags` | Evidence for the origin of sequence differences. Currently unset. | `.` |
| 55 | `discordance_model_id` | Identifier of the model used to infer the origin of differences. Currently unused. | `.` |
