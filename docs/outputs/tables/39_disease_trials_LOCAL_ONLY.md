# `report/measurements/shard_NNN/disease_trials_LOCAL_ONLY.tsv.gz`

[All tables](../index.md) · [Examples](../README.md)

This is a shard-level table. The sample totals are in `report/`. Some files precede the multi-segment checks and can have different columns from the merged outputs.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `run_id` | Identifier for the analysis run. Include this key when linking records so that repeated analyses remain separate. | `RUN01` |
| 2 | `sample_id` | Identifier for the sample. Summarize each locus separately for each sample. | `S01` |
| 3 | `read_id` | Read name from the original FASTQ. Use it to trace multiple candidate loci and repeat searches on the same read. | `R001` |
| 4 | `evidence_id` | Identifier for the candidate within a read. Join detailed records using this identifier together with run_id, sample_id and read_id. | `EV001` |
| 5 | `target_source` | Catalog of the primary interval. This table covers the STRchive entries in the panel. | `STRchive` |
| 6 | `target_region_id` | Catalog interval ID. Matches primary_id in this table. | `HD_HTT` |
| 7 | `strand` | Orientation of the read alignment relative to the forward genomic strand. For a minus-strand alignment, count the reverse complement of the genomic motif in the original read. The direction of transcription is a separate property. | `-` |
| 8 | `gene` | Gene associated with the panel entry. Use primary_id to distinguish multiple registered intervals for one gene. | `HTT` |
| 9 | `primary_id` | Identifier of the primary STRchive interval. This ID stays fixed when there are several comparison entries. | `HD_HTT` |
| 10 | `method` | SHORT20 uses 20 and 18 bp flanks. SPLICE reconstructs flanks across splice junctions. ONE_WEAK lengthens the weaker flank. One candidate can have several trial rows. | `SHORT20` |
| 11 | `outcome` | Result of this search method. Counts with warnings remain visible. For SHORT20, this is the short20_status for the specified motif. | `DIAGNOSTIC_ONLY` |
| 12 | `gap_a` | Inclusive start of the trial interval between flanks, measured from zero on the original read. | `9738` |
| 13 | `gap_b` | Exclusive end of the trial interval between flanks on the original read. | `9870` |
| 14 | `decision` | General decision for this primary entry. STANDARD_SUPPORT and SHORT_SUPPORT indicate that the measurement passed quality checks. REVIEW calls for inspection. UNRESOLVED means that the measurement could not be established. | `REVIEW` |
| 15 | `count_once` | A value of 1 counts this read once in the general tally. Duplicate observations can have 0 even if they passed quality checks. Use disease_count_once for the specified motif. | `0` |
| 16 | `review_reasons` | Reasons for reviewing the general measurement. The example indicates overlapping measured runs from different catalog entries. A vertical bar separates reasons. | `OVERLAPPING_CATALOG` |
| 17 | `trial_status` | General 20 and 18 bp flank search. PAIR20_18 gives provisional boundaries. TERMINAL_EXCLUDED indicates exclusion near an alignment end. See short20_status for the corresponding search with the specified motif. | `TERMINAL_EXCLUDED` |
| 18 | `disease_decision` | Quality assessment for the specified motif. STANDARD_SUPPORT requires standard flanks. SHORT_SUPPORT uses only the short flank pair. REVIEW indicates outstanding concerns and UNRESOLVED an indeterminate result. | `SHORT_SUPPORT` |
| 19 | `disease_count_once` | A value of 1 counts the observation once among reads that passed quality checks for this panel interval. Keep it separate from general counts. Check attribution for additional locus verification. | `1` |
| 20 | `disease_reasons` | Unresolved issues affecting the count for the specified motif. The example indicates that the primary flanks could not define an interval. A vertical bar separates reasons. Separate fields retain resolved flags. | `NO_PRIMARY_GAP` |
| 21 | `short20_status` | Outcome of the 20 and 18 bp search for the specified motif. DIAGNOSTIC_ONLY gives a provisional result, ALIGNMENT_HOLD flags alignment concerns and CATALOG_CONFLICT indicates another overlapping entry. None automatically qualifies a result as passing. | `DIAGNOSTIC_ONLY` |
| 22 | `short20_geometry` | Alignment check for the provisional panel interval. CLEAR alone does not establish that the observation passed quality checks. | `CLEAR` |
| 23 | `short20_marker` | Legacy fixed marker recheck field. Unused in v0.6.0. | `.` |
| 24 | `split_class` | Relationship between the chosen interval and other primary or supplementary alignments. NO_SA indicates a single primary alignment without split alignment warnings. | `NO_SA` |
| 25 | `split_overlap` | Overlap of other primary or supplementary alignments with the repeat and up to 20 bases on each side. REPEAT_ONLY indicates only the repeat and FLANK_ONLY only the flanks. | `NONE` |
| 26 | `boundary_source` | Source of the interval for checking split alignments. The first unique interval in the order CLOSED, TRIAL20 and NATIVE_TRIAL is used. NO_UNIQUE indicates none was available. | `TRIAL20` |
| 27 | `native_short20_status` | Short-flank status from the earlier general search associated with SPLICE or ONE_WEAK. A dot is used for SHORT20 rows. | `NO_PAIR_20` |
| 28 | `trial_split_class` | Classification of other alignments for the SPLICE or ONE_WEAK trial interval. FLANK_CONFLICT indicates that a flank overlaps an alignment in another orientation or at another locus. | `FLANK_CONFLICT` |
| 29 | `trial_split_overlap` | Region overlapped by other primary or supplementary alignments in this trial. Its boundaries can differ from those selected for the assessment of the specified motif. | `REPEAT_ONLY` |
| 30 | `saved_native_trial_n` | Original general count saved by SPLICE or ONE_WEAK. Counts below two are omitted. A dot also appears for SHORT20. | `16` |
| 31 | `raw_unit` | General unit in original read orientation. Its starting phase can differ from the specified unit. | `CTG` |
| 32 | `native_trial_n` | Longest consecutive copy count after recounting the general motif in the trial interval. Includes zero and one. | `44` |
| 33 | `native_trial_runs` | All positions of the longest general runs in the trial interval. Coordinates are zero-based and end-exclusive on the original read. | `9738-9870` |
| 34 | `native_trial_extended_n` | Maximum consecutive copy count including complete general units continuing uninterrupted beyond the trial boundaries. | `44` |
| 35 | `native_trial_extended_runs` | All positions of the longest general runs after extension on the original read, zero-based and end-exclusive. | `9738-9870` |
| 36 | `disease_motif` | Motif specified by the panel on the forward genomic strand, including the specified starting base. | `CAG` |
| 37 | `disease_read_unit` | Unit specified by the panel and oriented to the original read. A forward CAG corresponds to CTG on a reverse alignment. A dot indicates an undefined unit. | `CTG` |
| 38 | `disease_trial_n` | Longest uninterrupted repeat count for the specified motif in the trial interval. Zero means no complete unit. A dot can indicate that the motif is undefined. | `44` |
| 39 | `disease_trial_runs` | All positions of the longest runs of the specified motif in the trial interval, zero-based and end-exclusive on the original read. | `9738-9870` |
| 40 | `disease_trial_ties` | Number of positions tied for the longest run of the specified motif inside the interval. One indicates a unique position, two or more a tie, and zero no complete unit. | `1` |
| 41 | `disease_trial_extended_n` | Maximum copy count after extending each uninterrupted run of the specified motif across the trial boundaries and then comparing lengths. | `44` |
| 42 | `disease_trial_extended_runs` | All positions of the longest runs of the specified motif after extension, zero-based and end-exclusive on the original read. | `9738-9870` |
| 43 | `disease_trial_extended_ties` | Number of positions attaining the maximum count after extension for the specified motif. A run shorter than the maximum before extension may now tie for the longest run. | `1` |
| 44 | `disease_trial_extension` | A value of 1 indicates that extension changed the count or any tied position of the longest run of the specified motif. Zero means no change. | `0` |
| 45 | `disease_trial_check` | FEWER_THAN_TWO indicates fewer than two copies, MULTIPLE a tie and EXTENDS a change on extension. Otherwise MATCHES_NATIVE or DIFFERENT indicates whether the bounded position matches the general result. | `MATCHES_NATIVE` |
| 46 | `native_comparison` | Comparison of bounded runs of the specified and general motifs. COUNT means different counts, BOTH_ZERO means both zero, POSITION indicates equal counts at different positions, and SAME indicates matching counts and positions. | `SAME` |
| 47 | `native_extended_comparison` | Comparison after extension of the runs of the specified and general motifs. COUNT means different counts, BOTH_ZERO means both zero, POSITION indicates equal counts at different positions, and SAME indicates matching counts and positions. | `SAME` |
| 48 | `trial_reasons` | Trial outcome and warnings separated by vertical bars. EXTENDS indicates a change on extension. NATIVE_POSITION indicates a position difference from the general run. | `DIAGNOSTIC_ONLY` |
| 49 | `adoption` | Always NEVER. A trial cannot change the original decision or the number of reads that passed quality checks, even when a provisional count is available. | `NEVER` |
