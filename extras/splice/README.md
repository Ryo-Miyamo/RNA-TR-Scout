# Optional splice analysis for the 80-interval panel

Run from the repository root with Python 3.10 or later. This postprocessor reads a completed compact or full report and creates a separate output directory. It leaves all original measurements and decisions unchanged. The postprocessor verifies the version and source fingerprint against the current checkout. It also accepts archived v0.6.1.dev9, v0.6.1.dev8, v0.6.1.dev7, v0.6.1.dev6, v0.6.1.dev5, v0.6.1.dev4, v0.6.1.dev3, v0.6.1.dev2, v0.6.1.dev1, v0.6.0, RC6, RC4 and RC3 reports with their original fingerprints.

```bash
python3 -I -B extras/splice/report_cli.py --input rnatr_SAMPLE01/report --out splice_results --jobs 6
```

Open `splice_results/review.html` locally. The linked results are descriptive. Coverage, read length, expression, library preparation and mapping affect the number of observable junctions. An unannotated junction requires further review. A linked repeat count and splice event on the same read cannot establish causation. See [reference sources](resources/SOURCES.md).

For the test suite use `(cd extras/splice && python3 -B -m unittest discover -s tests)`.

## Inputs and scope

Keep the parent report's `QC.json` and `read_links/` intact. The analysis covers the 80 registered panel intervals. It reads `specified_motif_measurements.tsv.gz` or, for older reports, `disease_measurements.tsv.gz`, as recorded in `QC.json`. Optional review tables do not contribute repeat counts to the splice analysis.

The postprocessor checks file sizes, SHA-256 digests, column headers and required records across three retained tables. It uses the run, sample, read and evidence IDs to trace each measurement to a projection and its selected alignment. Duplicate panel observations across shards and missing links cause errors. The procedure does not reevaluate unrelated genome-wide calls.

## Reading the results

See the [worked junction example](../../docs/outputs/splice.md) and the [dictionary of all seven splice tables](../../docs/outputs/index.md#optional-splice-analysis).

- Start with `panel.tsv` for all 80 intervals and `sites.tsv` for counts by junction coordinates. Use `skip_by_repeat.tsv` to compare a skip and its complete reference path at each repeat count. Use `partners_by_repeat.tsv` to compare partners at a shared splice site. Different rows can include the same read.
- Keep the three read-level tables private. `reads.tsv.gz` covers all panel observations. `junctions.tsv.gz` records individual junctions. `candidate_links.tsv` selects exon skips and unannotated junctions, including observations that did not pass. Use `pass_joint=1` to restrict a comparison to qualifying observations.
- `specified_repeat_count` counts consecutive complete copies of the specified motif in the longest uninterrupted run within the measurement interval. `specified_runs` retains all positions tied for that maximum. Older reports use `disease_n` and `disease_runs` for these fields.
- `specified_decision` records the repeat QC result. `PASS_STANDARD` and `PASS_SHORT` identify measurements that passed using standard or short flanks. `numeric_qc_pass` in `panel.tsv` counts these read–interval pairs.
- In `reads.tsv.gz`, `measurement_class` and `sizing_status` describe the initial repeat tract. Starting with v0.6.1.dev3 (`specified-motif-2`), `specified_class` and `specified_basis` describe the longest uninterrupted run of the specified motif. A context-limited tract can contain a fully observed run. Older reports use the initial class for eligibility, recorded with `specified_basis=LEGACY_MEASUREMENT_CLASS`.
- `observed_point` counts read–interval pairs with a supported, observed run classified as `POINT`. Starting with dev3, a point requires the same count after checking both ends, unambiguous placement, verified alignment geometry and no terminal flag.
- Starting with v0.6.1.dev4 (`specified-motif-3`), the read and junction tables distinguish `count_status=COUNT_ONLY` from `POINT`. The original CONSENSUS20 path leaves the primary interval unresolved. The read table retains the original decision and records `accepted_count`, `accepted_runs`, `accepted_count_once`, `consensus_status` and `consensus_check`. Earlier reports show dots in the new fields.
- v0.6.1.dev5 through v0.6.1.dev9 retain the dev4 schema for the specified-motif table. Structure fields, the dev8 boundary review flag and the dev9 purity metrics have no effect on splice linkage, which still covers the 80 panel intervals. The initial tract can carry `LOWER_BOUND_LEFT_CENSORED` or `LOWER_BOUND_RIGHT_CENSORED` even when Scout subsequently verifies a complete uninterrupted run. A dev5 through dev9 report with `accepted_count_once=1` and `count_status=POINT` or `COUNT_ONLY` can supply such a run for splice analysis. The read table preserves the original `LOWER_BOUND` label and the censored side. All position, alignment and junction checks still apply. Archived dev4 reports retain their previous eligibility rules.
- `observed_count_only` counts accepted consensus results, including tied positions. For historical counts and ordinary CONSENSUS20, a tie yields `TIED_CONSENSUS_RUNS` and no linkage. For a dev10 `TIED_MAXIMA` count, all reported runs must be within the measured interval and the same aligned block covering the target. The repeat count is linked once. A `LEFT_EDGE_1BP` count requires a single run and no primary interval. `aligned_point` and `aligned_count_only` separately count the two groups that pass splice alignment checks. Their sum is the number of pairs with a usable `analysis_n`. Comparisons pool these counts and exclude reads that skip any part of the registered repeat interval.
- Only CIGAR `N` identifies a candidate junction. A deletion (`D`) does not count. Use the primary alignment with MAPQ 20–254 and at least eight contiguous `M` or `=` bases on each side of the junction. An `M` may include mismatches. The analysis also checks supplementary alignment tags, suspected chimerism, duplicates and quality flags.
- `repeat_side` places each junction upstream, downstream or overlapping the registered repeat in transcriptional orientation. UNKNOWN denotes an unknown direction. `pass_side` summarizes qualifying junctions only. One-sided coverage cannot establish what happened on the other side.

The analysis assesses skipping relative to the reference transcript and checks each junction against all transcripts of the same gene in GENCODE v50. MUC1, NUTM2B-AS1 and MIR7-2 lack designated reference transcripts and remain ineligible. An absent annotation alone cannot establish rarity, pathogenicity or novelty.
