# Additional review flags for multi-segment events

This development utility adds reasons for inspection to the multi14.1 audit results. It preserves the original measurements, decisions, listings and counts. When the caller identifies several putative repeat segments in one event, the utility keeps their lengths separate.

## Existing fields

- `exact_repeat_bp` is the distance between the outer boundaries of an event when the upstream caller resolved both ends. It includes interruptions. A simple sum of segment lengths counts overlapping bases more than once. Use `union_bp` to count each covered base once.
- `native_bp` is the longest consecutive count of complete general units multiplied by the unit length. Use it to trace the continuous run evaluated in the general quality checks. `display_bp` is the length displayed in the long-repeat list. Do not count a displayed value with `flag_evidence=SCREEN_ONLY` or `REVIEW_ONLY` as a measurement that passed quality checks.
- `support_table` and `review_table` record membership in the respective tables before this additional review. An event can occur in both. `decision` records the original general assessment and `count_once` indicates whether the row contributes to the total that passed quality checks. Read `specified_count_once` and `specified_attribution` separately for the assessment of the specified motif.

## Additional fields

| Field | Condition for a value of 1 |
|---|---|
| `review_motif` | The same motif family occurs in distinct reverse-complement orientations even after allowing cyclic shifts. |
| `review_alignment` | Disjoint portions of a read align to the same reference base in the target on opposite strands. The check includes secondary and supplementary alignments. |
| `review_location` | The general run passed quality checks but failed the requirement to overlap exactly one original segment. |
| `review_boundary` | The general run passed the initial checks. Rechecking its ends did not yield `BOTH_ENDS_SEEN`. |
| `review_general_support` | The event appears in the table of general measurements that passed quality checks and meets at least one of the preceding criteria. |

`review_reasons_added` joins reasons with vertical bars. The first four criteria correspond to `MOTIF_REVERSED`, `OPPOSITE_TARGET_REVISIT`, `CHECK_SUPPORTED_POSITION` and `CHECK_SUPPORTED_ENDS`, respectively. `OPPOSITE_PARTS` records the stronger observation that separate, nonoverlapping original segments participate in the opposite-strand alignment. `CHECK_DISPLAY_POSITION` indicates that the interval displayed in the long-repeat list fails the one-segment overlap check. It cannot trigger additional review of a general support on its own.

Reversed motifs or opposite-strand alignments can suggest a fold-back event. Neither finding proves chimerism or a measurement error. Some motifs cannot distinguish orientation, and some alignments provide incomplete evidence. A clean flag set cannot establish the true locus or a biological expansion. A run can intersect multiple segments simply because the original segments overlap. Neither the interruption fraction nor the original outer span determines these flags. The utility leaves decisions for the specified motif unchanged.

## Run the standalone audit utility

Use Python 3.10 or later. Supply either a multi14.1 event table or its aggregate audit ZIP. The parent directory must exist. Choose an output directory that does not yet exist. From the repository root, run the following command with the input file in the current directory.

```bash
python3 -I -B src/rnatr_scout/multisegment_review.py multi_LOCAL_ONLY.tsv.gz --out review
```

For an individual event table, the utility creates three files in the new directory.

- `multi_LOCAL_ONLY.tsv.gz` preserves all input rows and adds the review fields.
- `support_review_LOCAL_ONLY.tsv.gz` contains the general supports selected for additional review.
- `review_counts.tsv` summarizes counts by group.

The first two files contain read identifiers and should remain private. Rows with `cohort=GT50` have interruptions covering more than half the resolved event span.

For an aggregate audit ZIP, the utility can trace only the available priority groups within GT50. These comprise events with general support, a passing quality assessment for the specified motif, a listing among long repeats or an original span of at least 1,000 bp. Each aggregate row may represent several events. Use the `events` column as the weight when counting. The utility writes `priority_counts.tsv` with the additional flags, `support_review_counts.tsv` for the general supports selected for review, and the grouped summary `review_counts.tsv`. Anonymized aggregates cannot recover individual read names or intervals.
