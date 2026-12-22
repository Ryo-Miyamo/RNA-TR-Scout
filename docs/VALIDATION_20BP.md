# Specified-motif measurements and 20 bp review

> Historical build. [Dev4](VALIDATION_DEV4.md) enables short 20 bp flanks and consensus counting by default. The optional table remains diagnostic.

**0.6.1.dev1 is a local validation build.** The longest uninterrupted repeat count is the maximum number of consecutive complete copies of the specified motif inside the measurement interval. The catalog specifies the motif. A run interrupted by a substitution may therefore have fewer copies than the original template. All tied positions are retained.

## Run the optional review

From an installed checkout with the standard resources, add `--review20` to `run`, `report` or `measure-and-report`. It enables reporting for `run`. A completed core run with its retained work directory can be reused in a new report directory.

```bash
rnatr-scout report --core-dir rnatr_SAMPLE01 --out report_review20 --review20
```

The standard report contains 16 tables. The option adds `repeat_count_review20.tsv.gz`. Both compact and full modes use the same review rule. Resume requires matching inputs, code, review option and output mode. Private intermediate tables and retained inputs preserve their original names. A comparison of the merged 16 tables with and without the option on the same 273 synthetic reads gave identical files.

## Output names

The following changes apply to the **merged** report, including runs without `--review20`. Existing files remain untouched. External scripts that consume the older names need to be updated.

| v0.6.0 | Validation build |
|---|---|
| `disease_measurements.tsv.gz` | `specified_motif_measurements.tsv.gz` |
| `disease_panel.tsv` | `specified_motif_panel.tsv` |
| `disease_trials.tsv.gz` | `specified_motif_trials.tsv.gz` |
| `supported_repeats.tsv.gz` | `qc_pass_repeats.tsv.gz` |
| `disease_n` | `specified_repeat_count` |
| Other field names beginning with `disease_` | Same suffix following `specified_` |
| `in_disease`, `supported` | `in_specified`, `qc_pass` |
| `DISEASE_…` in controlled labels | `SPECIFIED_…` |
| `STANDARD_SUPPORT`, `SHORT_SUPPORT` | `PASS_STANDARD`, `PASS_SHORT` |
| `SUPPORTED_CALL` in the long-repeat list | `QC_PASS` |

`PASS_STANDARD` indicates that the measurement met quality criteria using the 100/50 bp flank pair, including cases where both pairs passed. `PASS_SHORT` applies when only the 25/20 bp pair passed and other quality criteria were met. `REVIEW` and `UNRESOLVED` retain their meanings. Use `specified_count_once` to count observations once. `support` describes flank placement. `SUPPORTED_OBSERVED` describes locus attribution. These are separate checks.

The [QC guide](outputs/qc.md) covers the new summary keys. The splice add-on reads both old and new primary reports and writes the new terminology. Its new panel summary uses `numeric_qc_pass`. Neither the splice analysis nor the primary summaries include additional review candidates. See the [dictionary](outputs/index.md) for the 53 standard tables.

## Reading the additional table

Each row corresponds to one original read–panel pair. Use `run_id`, `sample_id`, `read_id`, `evidence_id` and `primary_id` together for joins. Inspect `gene`, `strand`, `specified_motif` (reference orientation) and `specified_read_unit` (read orientation).

| Columns | Meaning |
|---|---|
| `prior_decision`, `prior_count_once`, `prior_n`, `prior_runs` | Original quality decision, counting flag, count and tied positions |
| `result`, `units`, `runs` | New search outcome, count and all longest-run intervals. Zero means no complete copy in a uniquely defined interval. A dot means unavailable. |
| `possible_starts`, `possible_ends`, `candidate_pairs` | Lists of possible interval boundaries and number of combinations before filtering |
| `start`, `end` | Interval boundaries only for a unique placement. All coordinates are zero-based and end-exclusive on the original read. |
| `action` | `KEEP` preserves a concordant value. `KEEP_AND_FLAG` retains the prior result if the new search differs or fails. `REVIEW` indicates a new candidate. `NO_CALL` indicates no value in either analysis. |
| `review_count_once` | Always zero. Never add these rows to the primary totals. |

Eligible observations use the existing short-search eligibility and terminal recheck. The optional analysis requires a concrete motif and reference arms for the registered primary interval. It uses the adjacent 20 bp on each side and allows a best edit distance of at most two per side. Agreement with the 25 bp placement is unnecessary.

All equal-best endpoints are retained. A competitor one edit worse is also retained if it lies more than five bases from the first best endpoint in the search direction. Each possible interval must have positive length, overlap the projected target and contain only unambiguous bases. `UNIQUE20` denotes a unique placement. `CONSENSUS20` requires a positive count and identical positions for every longest run across all pairs. The software compares the innermost and outermost possible intervals. Both are candidates, and every other interval contains the inner one and lies inside the outer one. Equality of the two sets of maximal runs therefore covers every pair. The flanking boundaries remain ambiguous.

Missing results distinguish `NOT_ELIGIBLE`, `UNSPECIFIED_MOTIF`, `NO_REFERENCE`, `WEAK`, `INVALID_INTERVAL`, `UNCERTAIN_BASES`, `DIFFERENT_RUNS` and `NO_COMPLETE_COPY`. The last status applies to ambiguous placements with no complete copy. The older 20/18 bp trial fields are separate from this test.

## HTT checks

The [synthetic design](../validation/review20/htt_design.tsv) records 120 bp per flank, with one clean read and 30 single substitutions per category for each template length. The three categories are the middle third of the repeat, the first five flanking bases and an internal flank position. Saved local chr4 projections use default mapping for 19 and 60 copies and `-A 2` for 100. This comparison conditions on those projections. It does not estimate whole-genome mapping sensitivity.

| CAG copies | Reads | Prior values | Additional candidates | Count and all positions match | No call |
|---|---:|---:|---:|---:|---:|
| 19 | 91 | 83 | 5 | 88 | 3 |
| 60 | 91 | 83 | 5 | 88 | 3 |
| 100 | 91 | 83 | 5 | 88 | 3 |
| Total | 273 | 249 | 15 | 264 | 9 |

The expected count is computed inside the designed interval after substitution. Of 21 concordant ambiguous placements, six already had a primary value. All 15 additional values remain under review. Nine left-boundary substitutions gave different results across competing intervals. Of the 249 primary values, 238 passed the quality criteria and 11 were already under review. The reporting test used a local HTT reference fixture and saved mapping and caller data. The 16 original merged tables retained every value and row after accounting for the name changes.

```bash
PYTHONPATH=src python3 -B -m unittest discover -s tests/unit -p 'test_review20.py'
```

This test regenerates the 273 synthetic sequences from the design and the bundled reference arms, verifies their shared digest and evaluates the 20 bp logic. The reference segment uses GRCh38 chr4 [3074876, 3074933) with 120 bp on each side.

The same calculation was replayed on 13,653 previously projected HTT reads from SRR19026535, SRR19026537 and SRR19026538. The 7,825 existing measurements were retained. There were 2,059 new review candidates and 3,769 remaining without a result. Among 8,514 reads with a same-read 14 bp comparison, 6,823 had prior values and 8,268 had values after review, all concordant with that comparison. The 14 bp sequence is contained within the 20 bp flank. This is a consistency check and cannot establish accuracy. The other 614 new candidates lack this comparison.

An additional challenge on 8,446 eligible reads introduced one or two substitutions at positions 1–10 on one flank. With one substitution, all 7,697 returned counts and run positions agreed with the original interval. With two substitutions, 31 of 6,169 differed, including one of the 3,468 consensus results. In that case the altered downstream sequence extended the CAG run by one copy. These engineered changes illustrate why agreement among candidate intervals alone cannot establish the true boundary. Performance across all panel loci, the full transcriptome and unselected ONT reads remains to be evaluated.
