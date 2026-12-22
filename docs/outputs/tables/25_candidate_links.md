# `splice/candidate_links.tsv`

[All tables](../index.md) · [Examples](../README.md)

Optional downstream output. `splice/` stands for the chosen output directory.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `run_id` | Identifier for this run. | `RUN01` |
| 2 | `sample_id` | Sample identifier within the run. | `S01` |
| 3 | `read_id` | Original read identifier. Join the repeat and junction records using run_id, sample_id, read_id and primary_id together. | `R001` |
| 4 | `primary_id` | STRchive interval identifier. A gene can have multiple registered intervals. | `DM1_DMPK` |
| 5 | `gene` | Gene symbol for the registered interval. | `DMPK` |
| 6 | `specified_motif_tx` | Repeat unit in the direction of transcription, written with T. A period may indicate an unknown orientation. | `CTG` |
| 7 | `specified_repeat_count` | Longest uninterrupted repeat count. This is the maximum number of consecutive complete copies of the specified motif between the flanks. A period indicates no measurement. Numeric counts can still fail the splice analysis criteria. | `13` |
| 8 | `analysis_n` | Value of specified_repeat_count if the read–interval pair passes all pair-level checks. A period indicates exclusion. Check pass_joint separately for each junction. | `13` |
| 9 | `specified_decision` | Quality assessment for the specified motif. PASS_STANDARD and PASS_SHORT indicate that the measurement passed quality checks using standard and short flanks, respectively. REVIEW requires inspection and UNRESOLVED lacks a usable call. | `PASS_SHORT` |
| 10 | `attribution` | SUPPORTED_OBSERVED passes locus attribution. TERMINAL_PROVISIONAL indicates a provisional read-end result and HELD indicates unresolved attribution. | `SUPPORTED_OBSERVED` |
| 11 | `projection_id` | Identifier linking a genomic interval to its projection on the original read. | `P001` |
| 12 | `alignment_id` | Identifier of the alignment selected for this interval in the parent report. | `A001` |
| 13 | `chrom` | Chromosome of the selected alignment on GRCh38. | `chr19` |
| 14 | `mapq` | Mapping quality. The accepted range is 20–254. A missing value or 255 denotes unknown quality. | `60` |
| 15 | `transcript` | Reference transcript used to number exons. This identifier does not establish the full isoform of the read. | `ENST00000291270.9` |
| 16 | `tx_strand` | Direction of transcription. On the negative strand, transcription proceeds toward smaller genomic coordinates. | `-` |
| 17 | `order` | One-based junction number within this read and interval. Negative-strand transcripts follow decreasing genomic coordinates. An unknown orientation uses ascending order. | `2` |
| 18 | `left0` | Lower genomic boundary of the interval skipped by CIGAR N. The start is zero-based and inclusive. | `45771966` |
| 19 | `right0` | Upper genomic boundary of the skipped interval, exclusive. Subtract left0 from right0 for the number of skipped bases. | `45772640` |
| 20 | `donor0` | Donor boundary in transcriptional orientation. This is left0 on the positive strand and right0 on the negative strand. | `45772640` |
| 21 | `acceptor0` | Acceptor boundary in transcriptional orientation. This is right0 on the positive strand and left0 on the negative strand. | `45771966` |
| 22 | `donor_label` | Donor location on the reference transcript. E10 denotes the donor boundary of exon 10 and E10_INTERNAL a position within that exon. | `E10` |
| 23 | `acceptor_label` | Acceptor location on the reference transcript. I10 denotes a position within intron 10. OUTSIDE_REFERENCE lies beyond the reference transcript. | `I10` |
| 24 | `reference_event` | Position relative to the reference transcript. ADJACENT connects consecutive exons. SKIP omits intervening exons. OTHER covers other connections, OUTSIDE falls outside the reference span and NO_REFERENCE lacks a reference transcript. | `OTHER` |
| 25 | `skipped_exons` | Numbers of the skipped reference exons, separated by commas. A period applies to events other than SKIP. | `.` |
| 26 | `annotation` | Comparison with all transcripts of the gene in GENCODE v50. KNOWN is an annotated pair. NEW_ categories indicate an unannotated pair. OUTSIDE falls outside the gene span and UNKNOWN lacks an annotation assignment. | `NEW_ACCEPTOR` |
| 27 | `left_anchor` | Contiguous M or = bases immediately adjacent to N on the lower-coordinate side. At least 8 are required. | `12` |
| 28 | `right_anchor` | Contiguous M or = bases immediately adjacent to N on the higher-coordinate side. At least 8 are required. | `23` |
| 29 | `pair_flags` | Reasons for excluding the whole read–interval pair. A vertical bar separates multiple flags. A period indicates no pair-level exclusion. | `.` |
| 30 | `junction_flags` | Reasons for excluding this junction, such as short anchors or unavailable gene annotation. A period indicates no junction-level exclusion. | `.` |
| 31 | `pass_joint` | Equals 1 if both the read–interval pair and this junction pass all checks, otherwise 0. | `1` |
| 32 | `repeat_side` | Location of this junction relative to the registered repeat interval in transcriptional orientation. UPSTREAM precedes the repeat, DOWNSTREAM follows it, OVERLAP intersects it and UNKNOWN denotes an unknown direction. | `UPSTREAM` |
