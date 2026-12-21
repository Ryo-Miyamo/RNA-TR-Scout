# `final/repeat_interruptions.tsv`

[All tables](../index.md) · [Examples](../README.md)

The plain and gzip versions share the same columns.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `schema_version` | Version of the table schema. The software version is recorded separately. | `0.4.2` |
| 2 | `run_id` | Run identifier. Keep records from different runs separate when joining tables. | `Run01` |
| 3 | `sample_id` | Sample identifier. Use it together with the run identifier. | `S01` |
| 4 | `interruption_id` | Unique interruption identifier. Use it to count each gap only once. | `Int01` |
| 5 | `caller_record_id` | Identifier for an attempt in general_repeat_calls. Even a skipped attempt receives an ID. | `C01` |
| 6 | `evidence_id` | Key shared by all five core tables for the same run, read, target interval and representative locus. | `EV01` |
| 7 | `repeat_event_id` | Identifier of an event formed by grouping overlapping tracts on the original read within one evidence record. Use it to find segments and interruptions. | `E01` |
| 8 | `repeat_call_id` | Unset because an interruption lies between segments. Join using repeat_event_id and the left and right segment numbers. | `.` |
| 9 | `read_id` | Original FASTQ read identifier. A read can have multiple alignments or candidate targets. | `R001` |
| 10 | `locus_id` | Representative locus identifier. Matches representative_locus_id in general_repeat_calls. | `L01` |
| 11 | `interruption_index` | Zero-based interruption number within the event. | `0` |
| 12 | `read_start` | Zero-based start on the original read. The interval includes this position. | `500` |
| 13 | `read_end` | Exclusive end on the original read. The interval stops before this position. | `530` |
| 14 | `interruption_bp` | Length of the intervening sequence in bp, calculated as read_end minus read_start. | `4` |
| 15 | `sequence` | Sequence on the read between adjacent repeat segments. | `TTTT` |
| 16 | `interruption_class` | MOTIF_SWITCH if the flanking segments have different canonical motifs. Otherwise SEQUENCE_INTERRUPTION. | `SEQUENCE_INTERRUPTION` |
| 17 | `left_repeat_segment_index` | Index of the segment ending immediately before this interruption. Match to segment_index within the same event. | `0` |
| 18 | `right_repeat_segment_index` | Index of the segment starting immediately after this interruption. Match to segment_index within the same event. | `1` |
| 19 | `source_json` | Original interruption record with window coordinates, length and sequence. The separate read_start and read_end fields use original read coordinates. | `{…}` |
| 20 | `notes` | Identifier of the program that converted the core results into the five tables. | `rnatr_native_v041_to_evidence_v042_materializer_v0.1.2` |
| 21 | `operation_class` | MOTIF_SWITCH if the flanking segments have different canonical motifs. Otherwise OTHER. The classification does not identify a cause. | `OTHER` |
| 22 | `discordance_origin_status` | Whether the caller assessed a biological or technical origin for sequence differences. Currently unassessed. | `NOT_ASSESSED` |
| 23 | `discordance_origin_confidence` | Confidence in the inferred origin of differences. Currently unassessed. | `NOT_ASSESSED` |
| 24 | `discordance_origin_evidence_flags` | Evidence for the origin of sequence differences. Currently unset. | `.` |
| 25 | `discordance_model_id` | Identifier of the model used to infer the origin of differences. Currently unused. | `.` |
