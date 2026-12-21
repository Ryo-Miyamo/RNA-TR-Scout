# `report/locus_summary.tsv`

[All tables](../index.md) · [Examples](../README.md)

Select a `metric` before summarizing. The same read can occur in the general and disease-specific rows.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `sample_id` | Sample identifier. Use run_id to distinguish repeated analyses of the same sample. | `Sample01` |
| 2 | `gene` | Gene assigned to the disease interval or its comparator. A dot indicates no linked gene label. One gene can have several registered intervals. | `HTT` |
| 3 | `metric` | LONGEST_EXACT_IN_GAP uses the general motif. DISEASE_LONGEST_EXACT_IN_GAP uses the disease catalog motif. Each counts the longest uninterrupted run of complete copies between the flanks. Reads may contribute to both. | `DISEASE_LONGEST_EXACT_IN_GAP` |
| 4 | `motif_ref_forward` | Repeat unit in the forward genomic orientation. General rows use the measured unit and disease rows use the designated unit. Reverse-strand reads can contain CTG for a CAG reference motif. Transcript orientation may differ. | `CAG` |
| 5 | `target_source` | Catalog supplying the interval, either STRchive or TRExplorer. Use together with target_region_id. | `STRchive` |
| 6 | `target_region_id` | Interval identifier within the catalog. HD_HTT identifies the STRchive entry for HTT. In the disease measurement table this maps to primary_id. | `HD_HTT` |
| 7 | `target_chrom` | GRCh38 chromosome or sequence name of the registered interval. | `chr4` |
| 8 | `target_start` | Zero-based inclusive start of the registered genomic interval, in bases. Read coordinates are reported separately. | `3074876` |
| 9 | `target_end` | Exclusive end of the registered genomic interval, in bases. The example spans 3,074,933 minus 3,074,876, or 57 bp. A repeat on a read can be longer. | `3074933` |
| 10 | `ref_exact_units` | Longest uninterrupted copy count in the reference. General rows scan the registered interval. Disease rows use the catalog value local_max_n. Interruptions and partial units can reduce the count. A dot means unavailable. | `19` |
| 11 | `observed` | Number of distinct reads with at least one candidate in this row, including those under review or unresolved. Alignments merely spanning the genomic interval may yield no candidate. | `238` |
| 12 | `measured` | Number of observed reads with a numeric run_units value in at least one general candidate or a numeric disease_n in a disease row. Includes zero and values under review. Excludes values obtained only on retry. | `203` |
| 13 | `supported` | Number of reads accepted for this metric before additional endpoint or attribution checks. Equals both standard plus short and point plus lower_bound. This is a technical classification. | `169` |
| 14 | `point` | Number of supported reads classified as POINT because upstream sizing_status was EXACT_SPAN. Includes reads that may have failed additional checks. | `17` |
| 15 | `point_median` | Median repeat count among supported point estimates only. Uses the pooled frequency distribution across shards and averages the middle two values for an even sample size. A dot means no point estimates or no distribution. | `40` |
| 16 | `point_max` | Largest supported point estimate in repeat units. Excludes lower bounds and review calls. A dot means no qualifying value. | `42` |
| 17 | `lower_bound` | Number of supported reads with LOWER_BOUND in the upstream sizing status. Interpret each as at least the observed copy count. Additional endpoint evidence preserves this classification. | `152` |
| 18 | `lower_bound_max` | Largest supported lower bound in repeat units. A value of 83 indicates a read with at least 83 copies. The true maximum remains uncertain. A dot means no qualifying value. | `83` |
| 19 | `review` | Number of reads requiring review, including conflicting general candidates for the same read. Some may lack a numeric result. Review copies of supported measurements do not inflate this count. | `34` |
| 20 | `unresolved` | Number of reads for which all general candidates in this group are UNRESOLVED or the disease decision is UNRESOLVED. A retry may provide a provisional value without changing the count. The repeat length remains unknown. | `35` |
| 21 | `confirmed` | Number of supported reads passing additional checks. General rows require closed_status=BOTH_ENDS_SEEN. Disease rows require attribution=SUPPORTED_OBSERVED after checking both ends, alignment and flank placement. Includes point estimates and lower bounds. | `165` |
| 22 | `disease_panel` | CATALOG80 identifies a disease panel interval, COMPARATOR an alternative registration, MISMATCH an ID with conflicting coordinates and a dot an unrelated entry. General rows can also carry CATALOG80. Check metric. | `CATALOG80` |
| 23 | `run_id` | Analysis run identifier. Match this and sample_id across tables. | `Run01` |
| 24 | `catalog_role` | PRIMARY identifies a disease interval with a registered comparator and REFERENCE the remaining disease intervals. Alternatives are NESTED inside the interval, COVERS if enclosing it, or IDENTICAL for equal coordinates. Other values are COORDINATE_MISMATCH and OTHER. | `PRIMARY` |
| 25 | `duplicate_only` | Number of general reads with concordant support-eligible candidates but no representative with count_once=1 in this row. Do not add them to supported. Always zero for disease rows. | `0` |
| 26 | `standard` | Number of supported reads classified as STANDARD_SUPPORT using 100 bp and 50 bp flanks. | `0` |
| 27 | `short` | Number of supported reads classified as SHORT_SUPPORT using 25 bp and 20 bp flanks. The repeat itself may be long. The 20/18 bp retry is counted separately. | `169` |
| 28 | `confirmed_point` | Number of supported point estimates passing additional checks. A subset of both point and confirmed. | `17` |
| 29 | `confirmed_lower_bound` | Number of supported lower bounds passing additional checks. A subset of both lower_bound and confirmed. | `148` |
| 30 | `held` | Number of reads flagged EXTENSION_CHANGED when extension beyond a flank changed the count or the positions of the longest runs. Restricted to supported reads for the general metric. Disease rows can include unsupported reads. The attribution flag HELD measures a different condition. | `0` |
| 31 | `held_point` | Number of held reads whose original measurement class was POINT. | `0` |
| 32 | `held_lower_bound` | Number of held reads whose original measurement class was LOWER_BOUND. A held disease read classified as OTHER contributes to neither held_point nor held_lower_bound. | `0` |
| 33 | `dev9_numeric` | Number of unresolved reads yielding a numeric short20_n with 20 bp and 18 bp flanks, including provisional values with conflicting evidence. | `28` |
| 34 | `dev9_candidate` | Number of dev9_numeric reads with at least two units and short20_status=DIAGNOSTIC_ONLY. Retained for inspection outside the supported count. | `13` |
| 35 | `dev10_tested` | Number of unresolved reads selected for a retry using splice-aware flanks or one longer flank. Includes attempts that failed to place a flank or return a count. | `10` |
| 36 | `dev10_numeric` | Number of dev10_tested reads with at least two complete units inside the retry interval, from n for general rows or disease_trial_n for disease rows. Can overlap dev9_numeric. | `0` |
| 37 | `dev10_candidate` | Number of dev10_numeric reads with no numeric 20/18 bp result and a NEW_REVIEW outcome. The disease-specific recount must also return MATCHES_NATIVE. The original decision remains unresolved. | `0` |
| 38 | `terminal_provisional` | Number of disease reads under review assigned TERMINAL_PROVISIONAL after rechecking a read end. A subset of review. Always zero for general rows. | `2` |
| 39 | `candidate_rows` | Candidate rows before grouping by read. Can exceed observed for the general metric. Disease rows have one candidate per read per interval. | `238` |
| 40 | `confirmed_max` | Largest copy count passing additional checks, including lower bounds. For point estimates alone, filter the read-level table for both the additional checks and POINT. A dot means no qualifying value. | `83` |
| 41 | `held_max` | Largest copy count before extension among reads counted in held. A dot means no qualifying value. | `.` |
| 42 | `held_after_max` | Largest copy count after extension among reads counted in held. A different read may supply held_max. A dot means no qualifying value. | `.` |
| 43 | `review_max` | Largest numeric run_units or disease_n among reads under review, including available values for conflicting candidates. A dot means none had a numeric value. | `71` |
| 44 | `dev9_numeric_max` | Largest short20_n from the 20/18 bp retry, including values held for conflicts. A dot means no qualifying value. | `70` |
| 45 | `dev9_candidate_max` | Largest short20_n among reads assigned DIAGNOSTIC_ONLY in the 20/18 bp retry. A dot means no qualifying value. | `65` |
| 46 | `dev10_numeric_max` | Largest count of at least two units inside the interval from a splice-aware or one-sided flank retry. Includes held candidates. A dot means no qualifying value. | `.` |
| 47 | `dev10_candidate_max` | Largest within-interval count among dev10_candidate reads. A dot means no qualifying value. | `.` |
| 48 | `terminal_provisional_max` | Largest provisional disease count after rechecking a read end. A dot means no qualifying value. | `38` |
| 49 | `point_histogram` | Supported point estimates in ascending order as copies:reads. Frequencies sum to point. A dot means no point estimates or no distribution data. | `36:1,37:3,38:2,39:1,40:2,41:2,42:6` |
| 50 | `lower_bound_histogram` | Supported lower bounds in ascending order as minimum_copies:reads. Frequencies sum to lower_bound. A dot means no lower bounds or no distribution data. | `36:6,37:1,38:6,39:1,40:11,41:15,42:7,43:12,44:9,46:2,48:1,49:1,50:2,51:2,53:1,55:2,58:1,60:1,61:5,62:3,63:3,64:8,65:10,66:6,67:10,68:7,69:9,70:6,71:1,75:1,79:1,83:1` |
| 51 | `distribution_source` | SHARDS means the program pooled frequencies across shards. UNAVAILABLE means it could not reconstruct the distribution. The median and both histograms then show a dot even when counts and maxima are available. | `SHARDS` |
| 52 | `native_support_to_review` | Number of supported general observations flagged review_general_support=1 during multi-segment review. Inspect priority_review.tsv. They remain in supported. Disease rows show a dot. | `.` |
