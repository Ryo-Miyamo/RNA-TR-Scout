# RNA-TR-Scout v0.6.0rc6 results and validation scope

See the [full comparison of 5,312,696 reads](release/VALIDATION_v0.6.0.md) and the [80-interval summary](release/ENCSR307SHM_rc6_panel.tsv). This page explains how to read the outputs and reports the earlier comparison on a selected subset.

## Where to start

1. Open `locus_summary.tsv`. General and disease-specific measurements may use the same reads. Keep their counts separate.
2. Check `disease_panel.tsv` for all 80 registered intervals, including those without candidates. An interval without a candidate provides no evidence of normal repeat length or absent expression.
3. Inspect `long_repeats.tsv` for long tracts, including unsupported observations. Use the [65 column definitions](long_repeats_fields.tsv) to interpret copy count, repeat unit, position, evidence and decision together. General and disease-specific decisions may differ.
4. Check per-read measurements and locus attribution in `disease_measurements.tsv.gz`. Also inspect `review_candidates.tsv.gz` and `additional_repeats.tsv.gz`. The latter contains [direct FASTQ observations](scan_raw.md) whose genomic origin remains unassigned.

## Technical support and additional checks

- `disease_count_once=1` indicates inclusion in the disease-specific technical support count. Standard flanks use 100 and 50 bp. Short flanks use 25 and 20 bp. `SHORT_SUPPORT` describes flank length. A `SUPPORTED_CALL` label alone cannot establish a pathogenic expansion.
- Disease-specific `confirmed` counts observations with `attribution=SUPPORTED_OBSERVED` after checks of both repeat ends, alignment and flank placement. To restrict results to point estimates, also require `measurement_class=POINT`. Summarize `LOWER_BOUND` separately. Upstream lower-bound classifications persist even when both ends are subsequently observed.
- `attribution=HELD` indicates insufficient evidence or a failed additional check. For example, `CHIMERIC` flags possible chimerism based on alignment evidence. A technically supported read can fail attribution.
- In `locus_summary.tsv`, the point median, point maximum and distributions use technically supported rows and can include observations with attribution held. The `confirmed_max` field includes point estimates and lower bounds. The summary field `held` counts changes after extending a repeat beyond the flanks. It measures a different condition from the attribution flag `HELD`.

## Targeted comparison in ENCSR307SHM

We screened 8,189,502 RC4 general measurement rows from 5,312,696 reads. We selected 2,586 reads with disease-associated intervals or additional catalog comparators. Remeasuring this subset with RC4 reproduced all columns of the original general, disease and long-repeat rows. We also reproduced the RC5 aggregate counts. The RC6 values below come from the subset analysis.

| Disease-specific metric | RC4 | RC5 | RC6 |
|---|---:|---:|---:|
| Measurement rows | 2,574 | 2,574 | 2,574 |
| Technical support | 446 | 483 | 486 |
| Of these, passed additional checks | 295 | 330 | 333 |
| Review | 263 | 226 | 223 |
| Unresolved | 1,865 | 1,865 | 1,865 |

Of the [80 intervals](RC6_80.tsv), 45 had candidates, 27 had technical support and 25 had at least one observation passing additional checks. The number with candidates in this sample and the number with a containment relationship across catalogs are separate statistics.

RC6 gained 40 supported observations relative to RC4 across CSNK1E (24), ABCD3 (8), PPP2R2B (5), AFF3 (2) and ZFHX3 (1). Of these, 38 passed additional checks, including 30 point estimates and eight lower bounds. A `CHIMERIC` flag held attribution for the remaining CSNK1E observation with eight copies and ZFHX3 observation with seven. All 24 gains at CSNK1E relied on short flanks at the primary interval. They provide no independent confirmation from measuring both ends of the comparator.

Three C9orf72 observations moved to review in RC5 and regained support in RC6. Two had six copies and one had three copies of the designated motif. All three passed additional checks. The measured runs of the nested 11 bp motif did not overlap the disease-specific runs on these reads. See the [RC6 catalog rules](RC6.md).

For all 43 observations whose support changed across versions, a separate count between the same flanks in the original FASTQ reproduced the copy counts and all positions tied for the longest run. Among 15,386 general measurements on the selected reads, only catalog annotations changed. The support count remained 2,839. All columns matched for the 58 long-repeat rows from 40 reads. This regression test followed changes developed using the same sample. Independent length accuracy and sensitivity for detecting new candidates remain untested.

## Changes to the long-repeat list in earlier versions

The full RC3 to RC4 comparison found 29 reads newly listed and two no longer listed. Both losses were unresolved screening observations. Changing the starting phase of a 30 bp motif reduced the count from three complete copies (90 bp) to two (60 bp). This fell below the threshold of at least 30 copies or 90 bp. Direct FASTQ screening covers periods of 2–6 bases and cannot recover these 30 bp units. Another row changed from 30 to 29 copies of a dimer, but a different registration retained 30 copies at the same position.

For one other row, the displayed run shifted from 69 copies outside the projection to 56 overlapping it. The projection-overlapping count was 56 in both versions. Recounting at the earlier position also yielded 69 copies with the revised phase. Both versions classified the observation as unresolved on a supplementary alignment with MAPQ 1. When few complete units lie inside the search window, changing phase can affect which run the search reaches. The long-repeat list alone cannot establish or exclude an abnormal expansion.
