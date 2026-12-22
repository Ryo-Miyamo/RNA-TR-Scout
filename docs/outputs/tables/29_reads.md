# `splice/reads.tsv.gz`

[All tables](../index.md) · [Examples](../README.md)

Optional downstream output. `splice/` stands for the chosen output directory.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `run_id` | Identifier for this run. | `RUN01` |
| 2 | `sample_id` | Sample identifier within the run. | `S01` |
| 3 | `read_id` | Original read identifier. Join the repeat and junction records using run_id, sample_id, read_id and primary_id together. | `R001` |
| 4 | `strand` | Orientation of the read alignment relative to the genome. See tx_strand for the direction of transcription. | `-` |
| 5 | `evidence_id` | Evidence identifier in the parent report. Use it together with the run, sample and read identifiers. | `EV001` |
| 6 | `gene` | Gene symbol for the registered interval. | `DMPK` |
| 7 | `primary_id` | STRchive interval identifier. A gene can have multiple registered intervals. | `DM1_DMPK` |
| 8 | `specified_motif` | Specified repeat unit on the forward strand of the reference genome. | `CAG` |
| 9 | `specified_motif_tx` | Repeat unit in the direction of transcription, written with T. A period may indicate an unknown orientation. | `CTG` |
| 10 | `specified_read_unit` | Unit used to count repeats on the original read. On a reverse alignment, this is the reverse complement of specified_motif. | `CTG` |
| 11 | `specified_repeat_count` | Longest uninterrupted repeat count. This is the maximum number of consecutive complete copies of the specified motif between the flanks. A period indicates no measurement. Numeric counts can still fail the splice analysis criteria. | `13` |
| 12 | `specified_runs` | Positions of the longest runs on the original read, with a zero-based start and exclusive end. Semicolons separate ties. The example spans 39 bases. | `100-139` |
| 13 | `extended_n` | Count after extending the run through complete units beyond the flanks. Must equal specified_repeat_count when the count passes quality checks. | `13` |
| 14 | `specified_decision` | Quality assessment for the specified motif. PASS_STANDARD and PASS_SHORT indicate that the measurement passed quality checks using standard and short flanks, respectively. REVIEW requires inspection and UNRESOLVED lacks a usable call. | `PASS_SHORT` |
| 15 | `specified_count_once` | A value of 1 means that this pair passed the quality checks for the specified motif and contributes once to the parent report. REVIEW and UNRESOLVED have 0. Splice eligibility is assessed separately. | `1` |
| 16 | `attribution` | SUPPORTED_OBSERVED passes locus attribution. TERMINAL_PROVISIONAL indicates a provisional read-end result and HELD indicates unresolved attribution. | `SUPPORTED_OBSERVED` |
| 17 | `measurement_class` | Measurement type. Splice comparisons require a point estimate (POINT) and exclude lower bounds (LOWER_BOUND). | `POINT` |
| 18 | `specified_reasons` | Reasons behind specified_decision in the parent report. See pair_flags and junction_flags for splice exclusions. | `.` |
| 19 | `supported_observed_n` | Value of specified_repeat_count after quality and locus attribution checks. This value can be a lower bound. | `13` |
| 20 | `projection_id` | Identifier linking a genomic interval to its projection on the original read. | `P001` |
| 21 | `alignment_id` | Identifier of the alignment selected for this interval in the parent report. | `A001` |
| 22 | `chrom` | Chromosome of the selected alignment on GRCh38. | `chr19` |
| 23 | `mapq` | Mapping quality. The accepted range is 20–254. A missing value or 255 denotes unknown quality. | `60` |
| 24 | `transcript` | Reference transcript used to number exons. This identifier does not establish the full isoform of the read. | `ENST00000291270.9` |
| 25 | `tx_strand` | Direction of transcription. On the negative strand, transcription proceeds toward smaller genomic coordinates. | `-` |
| 26 | `analysis_n` | Value of specified_repeat_count if the read–interval pair passes all pair-level checks. A period indicates exclusion. Check pass_joint separately for each junction. | `13` |
| 27 | `pair_flags` | Reasons for excluding the whole read–interval pair. A vertical bar separates multiple flags. A period indicates no pair-level exclusion. | `.` |
| 28 | `n_junctions` | Number of CIGAR N operations in the selected alignment, including those excluded from comparisons. | `2` |
| 29 | `n_pass` | Number of junctions with pass_joint equal to 1 for this pair. | `2` |
| 30 | `n_skip` | Number of junctions that skip reference exons, including excluded observations. | `0` |
| 31 | `n_unregistered` | Number of junctions absent from the gene annotation, including excluded observations. | `1` |
| 32 | `junction_path` | Donor and acceptor labels for all junctions in transcription order, separated by semicolons. | `E9>E10;E10>I10` |
| 33 | `strict_skip` | Exon-skipping junctions that pass all checks. A period indicates none. | `.` |
| 34 | `strict_unregistered` | Labels and donor and acceptor boundaries of passing unannotated junctions. Semicolons separate multiple observations. | `E10>I10@45772640>45771966` |
| 35 | `junction_sides` | Positions of all junctions relative to the repeat, in junction_path order. Includes excluded observations. | `UPSTREAM;UPSTREAM` |
| 36 | `pass_side` | Passing junctions occur upstream only (UPSTREAM_ONLY), downstream only (DOWNSTREAM_ONLY) or on both sides (BOTH). A period indicates none passed. | `UPSTREAM_ONLY` |
