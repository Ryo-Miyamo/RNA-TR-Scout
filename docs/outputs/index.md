# Column dictionary by file

**dev10** · Start with [count and interval fields](../VALIDATION_DEV10.md) and the current [complete dictionary](fields.tsv). The per-table pages below describe earlier reports.

**[Repeat structure](../../extras/repeat_structure/README.md)** · Open `report/structure/read_structure.tsv` for the observed sequence and model estimates. The four structure tables are included automatically. [Column order](structure_headers.tsv)

[Worked examples](README.md) · [Full dictionary in TSV](fields.tsv) · [Additional table for `--review20`](../VALIDATION_20BP.md)

The **longest uninterrupted repeat count** (`specified_repeat_count`) is the maximum number of consecutive complete copies of the specified motif in the measurement interval. If several runs tie for the maximum, `specified_runs` lists all their positions. The [worked example](disease.md) explains how to interpret this count alongside the general result (`run_units`).

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

## Merged report

| File | Columns |
|---|---:|
| [`report/locus_summary.tsv`](tables/01_locus_summary.md) | 52 |
| [`report/specified_motif_panel.tsv`](tables/02_disease_panel.md) | 23 |
| [`report/long_repeats.tsv`](tables/03_long_repeats.md) | 65 |
| [`report/qc_pass_repeats.tsv.gz`](tables/04_supported_repeats.md) | 97 |
| [`report/review_candidates.tsv.gz`](tables/05_review_candidates.md) | 97 |
| [`report/specified_motif_measurements.tsv.gz`](tables/06_disease_measurements.md) | 70 |
| [`report/specified_motif_trials.tsv.gz`](tables/07_disease_trials.md) | 49 |
| [`report/support_changes.tsv.gz`](tables/08_support_changes.md) | 31 |
| [`report/raw_repeats.tsv.gz`](tables/09_raw_repeats.md) | 20 |
| [`report/additional_repeats.tsv.gz`](tables/10_additional_repeats.md) | 20 |
| [`report/multisegment_review.tsv.gz`](tables/11_multisegment_review.md) | 133 |
| [`report/priority_review.tsv`](tables/12_priority_review.md) | 20 |
| [`report/general_ends.tsv.gz`](tables/13_general_ends.md) | 16 |
| [`report/changed_ends.tsv.gz`](tables/14_changed_ends.md) | 19 |
| [`report/general_rescue.tsv.gz`](tables/15_general_rescue.md) | 21 |
| [`report/candidate_check.tsv.gz`](tables/16_candidate_check.md) | 23 |

## Core results

| File | Columns |
|---|---:|
| [`final/read_evidence.tsv`](tables/17_read_evidence.md) | 72 |
| [`final/general_repeat_calls.tsv`](tables/18_general_repeat_calls.md) | 85 |
| [`final/repeat_events.tsv`](tables/19_repeat_events.md) | 55 |
| [`final/repeat_segments.tsv`](tables/20_repeat_segments.md) | 38 |
| [`final/repeat_interruptions.tsv`](tables/21_repeat_interruptions.md) | 25 |

## Retained read links

| File | Columns |
|---|---:|
| [`report/read_links/shard_NNN/alignment_segments.tsv.gz`](tables/22_alignment_segments.md) | 35 |
| [`report/read_links/shard_NNN/flanks_LOCAL_ONLY.tsv.gz`](tables/23_flanks_LOCAL_ONLY.md) | 204 |
| [`report/read_links/shard_NNN/read_target_projection.v0.3.3.tsv.gz`](tables/24_read_target_projection.v0.3.3.md) | 41 |

## Optional splice analysis

| File | Columns |
|---|---:|
| [`splice/candidate_links.tsv`](tables/25_candidate_links.md) | 32 |
| [`splice/junctions.tsv.gz`](tables/26_junctions.md) | 32 |
| [`splice/panel.tsv`](tables/27_panel.md) | 21 |
| [`splice/partners_by_repeat.tsv`](tables/28_partners_by_repeat.md) | 17 |
| [`splice/reads.tsv.gz`](tables/29_reads.md) | 36 |
| [`splice/sites.tsv`](tables/30_sites.md) | 18 |
| [`splice/skip_by_repeat.tsv`](tables/31_skip_by_repeat.md) | 13 |

## Shard tables in full mode

| File | Columns |
|---|---:|
| [`report/measurements/shard_NNN/candidate_check.tsv`](tables/32_candidate_check.md) | 11 |
| [`report/measurements/shard_NNN/candidate_check_LOCAL_ONLY.tsv.gz`](tables/33_candidate_check_LOCAL_ONLY.md) | 23 |
| [`report/measurements/shard_NNN/changed_ends.tsv`](tables/34_changed_ends.md) | 11 |
| [`report/measurements/shard_NNN/changed_ends_LOCAL_ONLY.tsv.gz`](tables/35_changed_ends_LOCAL_ONLY.md) | 19 |
| [`report/measurements/shard_NNN/disease_loci_LOCAL_ONLY.tsv`](tables/36_disease_loci_LOCAL_ONLY.md) | 47 |
| [`report/measurements/shard_NNN/disease_split.tsv`](tables/37_disease_split.md) | 16 |
| [`report/measurements/shard_NNN/disease_split_LOCAL_ONLY.tsv.gz`](tables/38_disease_split_LOCAL_ONLY.md) | 22 |
| [`report/measurements/shard_NNN/disease_trials_LOCAL_ONLY.tsv.gz`](tables/39_disease_trials_LOCAL_ONLY.md) | 49 |
| [`report/measurements/shard_NNN/flanks_LOCAL_ONLY.tsv.gz`](tables/40_flanks_LOCAL_ONLY.md) | 204 |
| [`report/measurements/shard_NNN/general_ends.tsv`](tables/41_general_ends.md) | 5 |
| [`report/measurements/shard_NNN/general_ends_LOCAL_ONLY.tsv.gz`](tables/42_general_ends_LOCAL_ONLY.md) | 16 |
| [`report/measurements/shard_NNN/general_rescue_LOCAL_ONLY.tsv.gz`](tables/43_general_rescue_LOCAL_ONLY.md) | 21 |
| [`report/measurements/shard_NNN/impact.tsv`](tables/44_impact.md) | 16 |
| [`report/measurements/shard_NNN/locus_summary.tsv`](tables/45_locus_summary.md) | 45 |
| [`report/measurements/shard_NNN/long_repeats.tsv`](tables/46_long_repeats.md) | 57 |
| [`report/measurements/shard_NNN/native_loci_LOCAL_ONLY.tsv`](tables/47_native_loci_LOCAL_ONLY.md) | 47 |
| [`report/measurements/shard_NNN/observed_LOCAL_ONLY.tsv.gz`](tables/48_observed_LOCAL_ONLY.md) | 62 |
| [`report/measurements/shard_NNN/raw_repeats_LOCAL_ONLY.tsv.gz`](tables/49_raw_repeats_LOCAL_ONLY.md) | 12 |
| [`report/measurements/shard_NNN/review_candidates.tsv.gz`](tables/50_review_candidates.md) | 89 |
| [`report/measurements/shard_NNN/screen_summary.tsv`](tables/51_screen_summary.md) | 3 |
| [`report/measurements/shard_NNN/support_changes_LOCAL_ONLY.tsv.gz`](tables/52_support_changes_LOCAL_ONLY.md) | 31 |
| [`report/measurements/shard_NNN/supported_repeats.tsv.gz`](tables/53_supported_repeats.md) | 89 |
