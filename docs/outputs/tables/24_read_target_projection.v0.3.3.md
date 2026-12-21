# `report/read_links/shard_NNN/read_target_projection.v0.3.3.tsv.gz`

[All tables](../index.md) · [Examples](../README.md)



Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `schema_version` | Schema version of the original projection table. The v0.3.3 in the filename identifies the processing version. | `0.3.0` |
| 2 | `run_id` | Run identifier. Keep records from different runs separate when joining tables. | `Run01` |
| 3 | `sample_id` | Sample identifier. Use it together with the run identifier. | `S01` |
| 4 | `projection_id` | ID of the projection from genomic coordinates to the read. Joins the projection table to the core attempt. | `P01` |
| 5 | `read_id` | Original FASTQ read identifier. A read can have multiple alignments or candidate targets. | `R001` |
| 6 | `read_length_bp` | Full length of the original read in bp, including sequence outside the search window. | `1000` |
| 7 | `mean_read_q` | Arithmetic mean of the per-base Phred quality scores in the FASTQ read. MAPQ measures alignment quality separately. | `23.5` |
| 8 | `target_region_id` | Catalog identifier for the target interval. Another catalog may contain a nearby or overlapping entry. | `T01` |
| 9 | `target_source` | Catalog that supplied the target, such as STRchive or TRExplorer. | `STRchive` |
| 10 | `region_type` | Catalog region type. TR denotes a tandem repeat and VC denotes a variation cluster. | `TR` |
| 11 | `analysis_mode` | Analysis approach specified for the target. copy_number_first prioritizes repeat counts and sequence_level prioritizes sequence structure. | `copy_number_first` |
| 12 | `representative_locus_id` | Representative locus for this target. Corresponds to locus_id in the other core tables. | `L01` |
| 13 | `assignment_rank` | Candidate rank within the read, starting at 1. Ranking considers target overlap, distance, alignment class, MAPQ and total soft clipping. | `1` |
| 14 | `read_candidate_target_count` | Total number of candidate targets for the read, including targets without a measurement or support. | `3` |
| 15 | `best_alignment_id` | Alignment ID used for this projection. Join to alignment_id in alignment_segments. | `A01` |
| 16 | `best_alignment_class` | Class of the selected alignment. Values include primary, secondary and supplementary. | `primary` |
| 17 | `best_mapq` | Mapping quality of the selected alignment. A value of 255 means quality is unavailable. | `60` |
| 18 | `strand` | Alignment orientation relative to the reference genome. A minus sign indicates a reverse alignment. Transcriptional direction is a separate property. | `+` |
| 19 | `target_chrom` | Reference chromosome of the catalog interval. | `chr4` |
| 20 | `target_start` | Zero-based, inclusive start of the genomic target. | `1050` |
| 21 | `target_end` | Exclusive end of the genomic target. | `1080` |
| 22 | `candidate_basis` | exact_overlap indicates an alignment block overlapping the target. proximal_within_padding denotes proximity alone. The default padding is 500 bp. | `exact_overlap` |
| 23 | `target_overlap_bp_reported` | Total overlap in bp across blocks of the selected alignment when the target candidate was generated. | `30` |
| 24 | `target_distance_bp_reported` | Smallest distance in bp from the target to any block of the selected alignment during candidate generation. | `0` |
| 25 | `selected_block_start` | Genomic start of the projection block. The pipeline splits at N and prefers greater overlap, then shorter distance, then a longer block. | `1000` |
| 26 | `selected_block_end` | Exclusive genomic end of the selected block. A D operation remains inside the block and an N operation separates blocks. | `1200` |
| 27 | `selected_block_overlap_bp` | Overlap in bp between this single block and the target. A deletion may leave part of the overlap without read bases. | `30` |
| 28 | `selected_block_distance_bp` | Distance in bp from this single block to the target. Zero indicates adjacent or overlapping intervals. | `0` |
| 29 | `genomic_left_anchor_bp` | Bases aligned within 100 bp to the genomic left of the target in the selected block. The default left anchor requires at least 30 aligned bases. | `50` |
| 30 | `genomic_right_anchor_bp` | Bases aligned within 100 bp to the genomic right of the target in the selected block. The default right anchor requires at least 30 aligned bases. | `100` |
| 31 | `genomic_left_softclip_bp` | Length of the soft clip at the genomic left in bp. On a reverse alignment this corresponds to the right end of the original read. | `5` |
| 32 | `genomic_right_softclip_bp` | Length of the soft clip at the genomic right in bp. On a reverse alignment this corresponds to the left end of the original read. | `0` |
| 33 | `projected_target_read_start` | Start of the target interval projected onto the original read using the CIGAR string. The measured repeat may begin elsewhere. | `500` |
| 34 | `projected_target_read_end` | Exclusive end of the target projection on the original read. A repeat may extend beyond this position. | `530` |
| 35 | `candidate_window_read_start` | Start of the search window on the original read. Normally 100 bp before the projected start, clipped to the read boundary. | `400` |
| 36 | `candidate_window_read_end` | Exclusive end of the search window on the original read. Normally 100 bp after the projected end, clipped to the read boundary. | `630` |
| 37 | `candidate_window_length_bp` | Length of the search window extracted from the original read in bp. Zero indicates that no window was obtained. | `230` |
| 38 | `geometry_class` | Relationship between target and alignment. BOTH_FLANKS_PROJECTABLE means a target projection and at least 30 aligned bases on each genomic side under the defaults. Repeat presence still requires sequence evidence. | `BOTH_FLANKS_PROJECTABLE` |
| 39 | `potential_evidence_class` | Preliminary coverage category based on the alignment, such as two-sided, one-sided or unclassified. Assigned before repeat measurement. | `SPAN_POTENTIAL` |
| 40 | `projection_status` | PASS for two projectable flanks, a single flank, a target-internal alignment or a proximal alignment with the appropriate soft clip. No block yields FAIL. Other cases yield WARN. | `PASS` |
| 41 | `projection_flags` | Flags for projection issues or features. The example indicates multiple candidate targets for the same read. | `MULTIPLE_TARGET_CANDIDATES` |
