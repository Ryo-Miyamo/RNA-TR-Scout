# `report/read_links/shard_NNN/alignment_segments.tsv.gz`

[All tables](../index.md) · [Examples](../README.md)



Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `schema_version` | Schema version of the retained alignment table. | `0.3.0` |
| 2 | `run_id` | Run identifier. Keep records from different runs separate when joining tables. | `Run01` |
| 3 | `sample_id` | Sample identifier. Use it together with the run identifier. | `S01` |
| 4 | `read_id` | Original FASTQ read identifier. A read can have multiple alignments or candidate targets. | `R001` |
| 5 | `alignment_id` | Identifier for a single BAM alignment. Match to best_alignment_id in the projection table. | `A01` |
| 6 | `alignment_class` | Alignment class from the BAM record. Possible values are primary, secondary, supplementary and unmapped. | `primary` |
| 7 | `segment_index` | Zero-based order of the alignment records for this read. Segment numbers in repeat_segments are assigned separately. | `0` |
| 8 | `chrom` | Reference chromosome name. Missing for an unmapped record. | `chr4` |
| 9 | `ref_start` | Zero-based, inclusive start of the alignment on the reference genome. | `1000` |
| 10 | `ref_end` | Exclusive end of the alignment on the reference genome. Both N and D operations advance the reference position. | `1230` |
| 11 | `query_start` | Alignment start in the BAM query sequence. Use the projection table for original FASTQ coordinates, especially for reverse alignments, hard clips or omitted sequence. | `5` |
| 12 | `query_end` | Exclusive alignment end in the BAM query sequence. Use the projection table for original FASTQ coordinates. | `135` |
| 13 | `strand` | Alignment orientation relative to the reference genome. A minus sign indicates a reverse alignment. Transcriptional direction is a separate property. | `+` |
| 14 | `mapq` | BAM mapping quality. A value of 255 means unavailable. The default warning threshold is below 10. | `60` |
| 15 | `sam_flag` | Combined SAM flags. Bit 16 indicates a reverse alignment, 256 a secondary alignment and 2048 a supplementary alignment. | `16` |
| 16 | `cigar` | Alignment operations. The example has five soft-clipped bases on the left and a 100 bp reference skip between aligned stretches of 60 and 70 bp. | `5S60M100N70M` |
| 17 | `aligned_query_bp` | Aligned query length in bp from the BAM record. Includes insertions and excludes clips. Use particular care when the record omits the sequence. | `130` |
| 18 | `reference_span_bp` | Reference span in bp. Includes N and D operations and excludes insertions and clips. | `230` |
| 19 | `edit_distance_nm` | BAM NM tag. Counts differences such as substitutions, insertions and deletions relative to the genomic reference. Repeat-model differences are assessed separately. | `2` |
| 20 | `alignment_score_as` | BAM AS tag containing the alignment score assigned by the mapper. | `120` |
| 21 | `splice_junction_count` | Number of N operations in the CIGAR string. The optional splice analysis applies additional filters before accepting junctions. | `1` |
| 22 | `intron_bases` | Total number of reference bases skipped by CIGAR N operations. | `100` |
| 23 | `insertion_bases` | Total number of inserted bases relative to the reference, summed over CIGAR I operations. | `0` |
| 24 | `deletion_bases` | Total number of deleted bases relative to the reference, summed over CIGAR D operations. Excludes N operations. | `0` |
| 25 | `softclip_left_bp` | Length of the left terminal S operation in bp after any outer H. Uses CIGAR order on both strands. | `5` |
| 26 | `softclip_right_bp` | Length of the right terminal S operation in bp before any outer H. Derived from the CIGAR even when the BAM sequence is absent. | `0` |
| 27 | `hardclip_left_bp` | Left hard clip length in bp. Uses the leftmost H for forward alignments and the rightmost H for reverse alignments. | `0` |
| 28 | `hardclip_right_bp` | Right hard clip length in bp. Uses the rightmost H for forward alignments and the leftmost H for reverse alignments. | `0` |
| 29 | `ts_tag` | BAM ts tag for the estimated transcriptional strand, when present. | `+` |
| 30 | `sa_tag_present` | Whether the BAM record contains an SA tag describing supplementary alignments. | `false` |
| 31 | `cs_tag` | BAM cs tag describing matches and differences from the reference, when present. | `:60` |
| 32 | `md_tag` | BAM MD tag describing matches, substitutions and deletions. The example has 15 matches, a mismatch at a reference A and 14 more matches. | `15A14` |
| 33 | `is_chimeric_candidate` | True for a supplementary alignment or a record carrying an SA tag. This flags possible chimerism without establishing it. | `true` |
| 34 | `qc_status` | NOT_EVALUATED for unmapped reads. Secondary or supplementary alignments, low MAPQ (below 10 by default) or possible chimerism produce WARN. Other alignments receive PASS. | `WARN` |
| 35 | `qc_flags` | Alignment features and warnings. Splicing or clipping alone can appear even when qc_status is PASS. | `SPLICED;SOFTCLIPPED` |
