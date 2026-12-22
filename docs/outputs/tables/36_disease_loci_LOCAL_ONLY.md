# `report/measurements/shard_NNN/disease_loci_LOCAL_ONLY.tsv`

[All tables](../index.md) · [Examples](../README.md)

This is a shard-level table. The sample totals are in `report/`. Some files precede the multi-segment checks and can have different columns from the merged outputs.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `run_id` | Analysis run identifier. Match this and sample_id across tables. | `Run01` |
| 2 | `sample_id` | Sample identifier. Use run_id to distinguish repeated analyses of the same sample. | `Sample01` |
| 3 | `target_source` | Catalog supplying the interval, either STRchive or TRExplorer. Use together with target_region_id. | `STRchive` |
| 4 | `target_region_id` | Interval identifier within the catalog. HD_HTT identifies the STRchive entry for HTT. In specified_motif_measurements.tsv.gz this maps to primary_id. | `HD_HTT` |
| 5 | `target_chrom` | GRCh38 chromosome or sequence name of the registered interval. | `chr4` |
| 6 | `target_start` | Zero-based inclusive start of the registered genomic interval, in bases. Read coordinates are reported separately. | `3074876` |
| 7 | `target_end` | Exclusive end of the registered genomic interval, in bases. The example spans 3,074,933 minus 3,074,876, or 57 bp. A repeat on a read can be longer. | `3074933` |
| 8 | `gene` | Gene assigned to the panel interval or its comparator. A dot indicates no linked gene label. One gene can have several registered intervals. | `HTT` |
| 9 | `disease_panel` | CATALOG80 identifies a panel interval, COMPARATOR an alternative registration, MISMATCH an ID with conflicting coordinates and a dot an unrelated entry. General rows can also carry CATALOG80. Check metric. | `CATALOG80` |
| 10 | `catalog_role` | PRIMARY identifies a panel interval with a registered comparator and REFERENCE the remaining panel intervals. Alternatives are NESTED inside the interval, COVERS if enclosing it, or IDENTICAL for equal coordinates. Other values are COORDINATE_MISMATCH and OTHER. | `PRIMARY` |
| 11 | `metric` | Measurement summarized within this shard. See report/locus_summary.tsv for the combined results. | `DISEASE_LONGEST_EXACT_IN_GAP` |
| 12 | `motif_ref_forward` | Repeat unit in the forward genomic orientation. General rows use the measured unit and rows for the specified motif use the designated unit. Reverse-strand reads can contain CTG for a CAG reference motif. Transcript orientation may differ. | `CAG` |
| 13 | `ref_exact_units` | Longest uninterrupted copy count in the reference. General rows scan the registered interval. Rows for the specified motif use the catalog value local_max_n. Interruptions and partial units can reduce the count. A dot means unavailable. | `19` |
| 14 | `observed` | Number of distinct reads with at least one candidate in this row, including those under review or unresolved. Alignments merely spanning the genomic interval may yield no candidate. | `238` |
| 15 | `measured` | Number of observed reads with a numeric run_units value in at least one general candidate or a numeric disease_n in a row for the specified motif. Includes zero and values under review. Excludes values obtained only on retry. | `203` |
| 16 | `supported` | Number of reads meeting the quality criteria for this metric before additional endpoint or attribution checks. Equals both standard plus short and point plus lower_bound. This is a technical classification. | `169` |
| 17 | `point` | Number of reads that passed quality checks and were classified as POINT because upstream sizing_status was EXACT_SPAN. Includes reads that may have failed additional checks. | `17` |
| 18 | `lower_bound` | Number of reads that passed quality checks and have LOWER_BOUND in the upstream sizing status. Interpret each as at least the observed copy count. Additional endpoint evidence preserves this classification. | `152` |
| 19 | `review` | Number of reads requiring review, including conflicting general candidates for the same read. Some may lack a numeric result. Review copies of measurements that passed quality checks do not inflate this count. | `34` |
| 20 | `unresolved` | Number of reads for which all general candidates in this group are UNRESOLVED or the decision for the specified motif is UNRESOLVED. A retry may provide a provisional value without changing the count. The repeat length remains unknown. | `35` |
| 21 | `duplicate_only` | Number of general reads with concordant candidates that meet the quality criteria but no representative with count_once=1 in this row. Do not add them to supported. Always zero for the panel metric. | `0` |
| 22 | `standard` | Number of supported reads classified as STANDARD_SUPPORT using 100 bp and 50 bp flanks. | `0` |
| 23 | `short` | Number of supported reads classified as SHORT_SUPPORT using 25 bp and 20 bp flanks. The repeat itself may be long. The 20/18 bp retry is counted separately. | `169` |
| 24 | `confirmed` | Number of reads that passed both quality and additional checks. General rows require closed_status=BOTH_ENDS_SEEN. Rows for the specified motif require attribution=SUPPORTED_OBSERVED after checking both ends, alignment and flank placement. Includes point estimates and lower bounds. | `165` |
| 25 | `confirmed_point` | Number of point estimates that passed both quality and additional checks. A subset of both point and confirmed. | `17` |
| 26 | `confirmed_lower_bound` | Number of lower bounds that passed both quality and additional checks. A subset of both lower_bound and confirmed. | `148` |
| 27 | `held` | Number of reads flagged EXTENSION_CHANGED when extension beyond a flank changed the count or the positions of the longest runs. For the general metric, only reads that passed quality checks qualify. Rows for the specified motif can include reads that did not pass. The attribution flag HELD measures a different condition. | `0` |
| 28 | `held_point` | Number of held reads whose original measurement class was POINT. | `0` |
| 29 | `held_lower_bound` | Number of held reads whose original measurement class was LOWER_BOUND. A held read for the specified motif classified as OTHER contributes to neither held_point nor held_lower_bound. | `0` |
| 30 | `dev9_numeric` | Number of unresolved reads yielding a numeric short20_n with 20 bp and 18 bp flanks, including provisional values with conflicting evidence. | `28` |
| 31 | `dev9_candidate` | Number of dev9_numeric reads with at least two units and short20_status=DIAGNOSTIC_ONLY. Retained for inspection outside the count of reads that passed quality checks. | `13` |
| 32 | `dev10_tested` | Number of unresolved reads selected for a retry using splice-aware flanks or one longer flank. Includes attempts that failed to place a flank or return a count. | `10` |
| 33 | `dev10_numeric` | Number of dev10_tested reads with at least two complete units inside the retry interval, from n for general rows or disease_trial_n for rows for the specified motif. Can overlap dev9_numeric. | `0` |
| 34 | `dev10_candidate` | Number of dev10_numeric reads with no numeric 20/18 bp result and a NEW_REVIEW outcome. The recount using the specified motif must also return MATCHES_NATIVE. The original decision remains unresolved. | `0` |
| 35 | `terminal_provisional` | Number of reads under review for the specified motif assigned TERMINAL_PROVISIONAL after rechecking a read end. A subset of review. Always zero for general rows. | `2` |
| 36 | `candidate_rows` | Candidate rows before grouping by read. Can exceed observed for the general metric. Rows for the specified motif have one candidate per read per interval. | `238` |
| 37 | `point_max` | Largest point estimate in repeat units among reads that passed quality checks. Excludes lower bounds and review calls. A dot means no qualifying value. | `42` |
| 38 | `lower_bound_max` | Largest lower bound in repeat units among reads that passed quality checks. A value of 83 indicates a read with at least 83 copies. The true maximum remains uncertain. A dot means no qualifying value. | `83` |
| 39 | `confirmed_max` | Largest copy count passing additional checks, including lower bounds. For point estimates alone, filter the read-level table for both the additional checks and POINT. A dot means no qualifying value. | `83` |
| 40 | `held_max` | Largest copy count before extension among reads counted in held. A dot means no qualifying value. | `.` |
| 41 | `held_after_max` | Largest copy count after extension among reads counted in held. A different read may supply held_max. A dot means no qualifying value. | `.` |
| 42 | `review_max` | Largest numeric run_units or disease_n among reads under review, including available values for conflicting candidates. A dot means none had a numeric value. | `71` |
| 43 | `dev9_numeric_max` | Largest short20_n from the 20/18 bp retry, including values held for conflicts. A dot means no qualifying value. | `70` |
| 44 | `dev9_candidate_max` | Largest short20_n among reads assigned DIAGNOSTIC_ONLY in the 20/18 bp retry. A dot means no qualifying value. | `65` |
| 45 | `dev10_numeric_max` | Largest count of at least two units inside the interval from a splice-aware or one-sided flank retry. Includes held candidates. A dot means no qualifying value. | `.` |
| 46 | `dev10_candidate_max` | Largest within-interval count among dev10_candidate reads. A dot means no qualifying value. | `.` |
| 47 | `terminal_provisional_max` | Largest provisional count for the specified motif after rechecking a read end. A dot means no qualifying value. | `38` |
