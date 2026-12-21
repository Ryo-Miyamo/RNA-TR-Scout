# `final/repeat_segments.tsv`

[All tables](../index.md) · [Examples](../README.md)

The plain and gzip versions share the same columns.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `schema_version` | Version of the table schema. The software version is recorded separately. | `0.4.2` |
| 2 | `run_id` | Run identifier. Keep records from different runs separate when joining tables. | `Run01` |
| 3 | `sample_id` | Sample identifier. Use it together with the run identifier. | `S01` |
| 4 | `repeat_call_id` | Identifier of one component segment. Use repeat_event_id for the whole event. | `Sg01` |
| 5 | `evidence_id` | Key shared by all five core tables for the same run, read, target interval and representative locus. | `EV01` |
| 6 | `read_id` | Original FASTQ read identifier. A read can have multiple alignments or candidate targets. | `R001` |
| 7 | `locus_id` | Representative locus identifier. Matches representative_locus_id in general_repeat_calls. | `L01` |
| 8 | `segment_index` | Zero-based segment number within the event, ordered by position on the original read. | `0` |
| 9 | `motif` | Motif in the orientation and phase selected for the read. | `CAG` |
| 10 | `canonical_motif` | Lexicographically smallest rotation of the shortest repeat unit or its reverse complement. The read may start at a different phase. | `AGC` |
| 11 | `read_start` | Zero-based start on the original read. The interval includes this position. | `500` |
| 12 | `read_end` | Exclusive end on the original read. The interval stops before this position. | `530` |
| 13 | `repeat_bp` | Observed segment length in bp, calculated as read_end minus read_start. | `15` |
| 14 | `repeat_units_float` | Observed segment length divided by motif length. Insertions and deletions can make this differ from repeat_units_path. | `5` |
| 15 | `purity` | Matches divided by the sum of matches, mismatches, insertions and deletions. Excludes interruptions between segments. | `1` |
| 16 | `match_bp` | Bases matching the repeat model in this segment. | `15` |
| 17 | `mismatch_bp` | Bases that differ from the repeat model in this segment. | `0` |
| 18 | `insertion_bp` | Extra read bases relative to the repeat model in this segment. | `0` |
| 19 | `deletion_bp` | Bases missing from the read relative to the repeat model in this segment. | `0` |
| 20 | `interruption_count` | Number of interruptions adjacent to this segment. Both neighbors can count the same interruption. Use repeat_interruptions for totals. | `1` |
| 21 | `interruption_pattern` | Coordinates on the original read and sequence of adjacent interruptions. The same gap may appear in both neighboring segments. | `515-519:TTTT` |
| 22 | `left_boundary_confidence` | Confidence in the left boundary. The current caller leaves this unassessed. | `.` |
| 23 | `right_boundary_confidence` | Confidence in the right boundary. The current caller leaves this unassessed. | `.` |
| 24 | `call_method` | Core method that produced this segment. | `GENERAL_CALLER_NATIVE_V0.4.1` |
| 25 | `call_score` | Alignment score of this segment against the repeat model. | `30` |
| 26 | `call_status` | Decision for the entire core attempt that produced this segment. The segment inherits that decision. | `PASS` |
| 27 | `call_flags` | Flags from the selected attempt, such as multiple motifs or an interrupted repeat. | `COMPOUND_REPEAT` |
| 28 | `repeat_event_id` | Identifier of an event formed by grouping overlapping tracts on the original read within one evidence record. Use it to find segments and interruptions. | `E01` |
| 29 | `caller_record_id` | Identifier for an attempt in general_repeat_calls. Even a skipped attempt receives an ID. | `C01` |
| 30 | `segment_role` | PRIMARY marks the segment selected by score, observed length, purity and segment order, in that sequence. Other segments are labeled COMPONENT. | `PRIMARY` |
| 31 | `motif_source` | Motif source. CATALOG indicates a registered motif. DENOVO_CONTEXT and DENOVO_RESIDUAL indicate candidates inferred from surrounding or residual sequence, respectively. | `CATALOG` |
| 32 | `motif_path_bp` | Bases traversed in the motif model. Counts matches, mismatches and deletions, excluding insertions in the read. | `30` |
| 33 | `repeat_units_path` | Segment motif_path_bp divided by its motif length. The numerator counts deletions and excludes insertions. | `5` |
| 34 | `score_per_read_bp` | Segment score divided by its observed length in bp. | `2` |
| 35 | `left_boundary_status` | The first segment inherits the left boundary status of the event. All other segments have SEQUENCE_BOUNDED on this side. | `SEQUENCE_BOUNDED` |
| 36 | `right_boundary_status` | The last segment inherits the right boundary status of the event. All other segments have SEQUENCE_BOUNDED on this side. | `SEQUENCE_BOUNDED` |
| 37 | `touches_left_sequence_edge` | Only the first segment inherits the left edge flag of the event. All others have false. | `false` |
| 38 | `touches_right_sequence_edge` | Only the last segment inherits the right edge flag of the event. All others have false. | `false` |
