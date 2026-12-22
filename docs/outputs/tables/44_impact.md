# `report/measurements/shard_NNN/impact.tsv`

[All tables](../index.md) · [Examples](../README.md)

This is a shard-level table. The sample totals are in `report/`. Some files precede the multi-segment checks and can have different columns from the merged outputs.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `target_source` | Catalog of the primary interval. This table covers the STRchive entries in the panel. | `STRchive` |
| 2 | `panel` | DISEASE if evaluated against a disease registration, GENERIC otherwise. | `GENERIC` |
| 3 | `gene` | Gene associated with the panel entry. Use primary_id to distinguish multiple registered intervals for one gene. | `HTT` |
| 4 | `primary_id` | Identifier of the primary STRchive interval. This ID stays fixed when there are several comparison entries. | `HD_HTT` |
| 5 | `motif_length_bin` | Length of the general raw_unit in bases, grouped into individual lengths 1 through 6, 7_12 or 13_PLUS. MISSING denotes unavailable data. | `3` |
| 6 | `native_length_bin` | Bounded general run_units grouped into 0, 1, 2_5, 6_9, 10_19, 20_29, 30_59 or 60_PLUS. MISSING denotes unavailable data. | `30_59` |
| 7 | `measurement_class` | Length classification inherited from the upstream caller. EXACT_SPAN maps to POINT, any sizing_status containing LOWER_BOUND maps to LOWER_BOUND, and all other values map to OTHER. Recounting both ends leaves this class unchanged. | `LOWER_BOUND` |
| 8 | `decision` | General decision for this primary entry. STANDARD_SUPPORT and SHORT_SUPPORT indicate that the measurement passed quality checks. REVIEW calls for inspection. UNRESOLVED means that the measurement could not be established. | `REVIEW` |
| 9 | `count_once` | A value of 1 counts this read once in the general tally. Duplicate observations can have 0 even if they passed quality checks. Use disease_count_once for the specified motif. | `0` |
| 10 | `disease_decision` | Quality assessment for the specified motif. STANDARD_SUPPORT requires standard flanks. SHORT_SUPPORT uses only the short flank pair. REVIEW indicates outstanding concerns and UNRESOLVED an indeterminate result. | `SHORT_SUPPORT` |
| 11 | `disease_count_once` | A value of 1 counts the observation once among reads that passed quality checks for this panel interval. Keep it separate from general counts. Check attribution for additional locus verification. | `1` |
| 12 | `change` | Compare tallies within this version. RETAINED enters both, NEITHER enters neither, GAINED enters only the tally for the specified motif and LOST enters only the general tally. General-only candidates fall outside the comparison. | `RETAINED` |
| 13 | `review_reasons` | Reasons for reviewing the general measurement. The example indicates overlapping measured runs from different catalog entries. A vertical bar separates reasons. This comparison table groups unrecognized reasons under OTHER_REASON. | `OVERLAPPING_CATALOG` |
| 14 | `disease_reasons` | Unresolved issues affecting the count for the specified motif. The example indicates that the primary flanks could not define an interval. A vertical bar separates reasons. Separate fields retain resolved flags. This comparison table groups unrecognized reasons under OTHER_REASON. | `NO_PRIMARY_GAP` |
| 15 | `resolution` | Comparison result. SAME indicates matching bounded and extended runs. ALT_EXTENDED indicates agreement after extending the comparator. SINGLE means no measurable comparator, CONFLICT a discrepancy and UNRESOLVED an indeterminate comparison. Check disease_decision separately. | `SAME` |
| 16 | `rows` | Number of rows in this shard with the same values in all preceding columns. Several rows can come from one read. | `3` |
