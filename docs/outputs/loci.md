# Reading locus summaries

**Dev5** · Read `accepted_reads`, `accepted_median` and `accepted_max` for the selected metric. Each accepted read contributes once. The total equals `bounded_point + count_only`. Use `bounded_point_median` and `bounded_point_max` for the subset with verified boundaries. Dots indicate unavailable or unselected metrics.

[Read the guide](README.md) · [Column dictionary](index.md)

The **longest uninterrupted repeat count** (`specified_repeat_count`) is the maximum number of consecutive complete copies of the specified motif in the measurement interval. If several runs tie for the maximum, `specified_runs` lists all their positions. In the locus summary, `SPECIFIED_LONGEST_EXACT_IN_GAP` uses the motif specified by the panel entry.

## Choose a summary table

- **Start with `locus_summary.tsv` for the sample overview.** Each row groups reads by sample, run, catalog, registered interval, forward motif and measurement method. General candidates can appear even when the gene field contains a dot.
- **Use `specified_motif_panel.tsv` to check all 80 STRchive intervals.** One gene can have several entries. Use `target_region_id` to distinguish them and `region` to see their catalog annotation. Where candidates exist, the values match the panel row in the locus summary.

| `panel_status` | Interpretation |
|---|---|
| `CANDIDATE_PRESENT` | At least one candidate qualified for measurement. It is possible that no read passed the quality checks. |
| `NO_ELIGIBLE_CANDIDATE` | The interval qualifies for automated processing, but this input yielded no eligible candidate. |
| `MANUAL_REVIEW` | The catalog definition requires separate assessment. The automated measurement excludes this interval. |

The last two states show dots in count and measurement fields. These states cannot establish absence of expression, normal repeat length or absence of a repeat. When a candidate is present, `qc_pass=0` means that no observed read passed primary interval QC. Check `count_only` for separately accepted consensus counts.

To reproduce the accepted distribution, select `accepted_count_once=1` and summarize `accepted_count` for one locus and motif in `repeat_measurements.tsv.gz`. Dev3 reported verified points only. Dev4 adds `COUNT_ONLY` when candidate intervals agree on the count and all longest positions. The `caller_` prefix identifies the earlier sizing groups.

## Historical HTT example from before dev4

The following examples use the earlier 25/20 bp short test and caller classifications. Dev5 uses one 20 bp placement per side. The legacy `short_wide_*` and `short_narrow_*` fields mirror this single test. The standard 100/50 bp test remains unchanged.

Column names below follow the historical output. The following values come from a chromosome 4 subset used in software testing. They describe that subset only and have no diagnostic interpretation.

### 1. Identify the repeat unit

The entry `target_region_id=HD_HTT` spans chr4 [3074876,3074933) on GRCh38. Coordinates start at zero and exclude the right endpoint. This 57 bp interval contains 19 consecutive reference copies of CAG. Reads can contain longer runs.

| `metric` | Longest uninterrupted run between flanks | Reads with candidates | Reads passing quality checks |
|---|---|---:|---:|
| `LONGEST_EXACT_IN_GAP` | Motif selected during general screening | 238 | 80 |
| `SPECIFIED_LONGEST_EXACT_IN_GAP` | Motif specified by the panel entry | 238 | 169 |

Both rows include the same reads. A catalog overlap may trigger review in the general analysis. Recounting with the designated motif and comparing the positions of the longest runs can resolve the ambiguity. **Do not add 80 and 169.** Different starting phases can also yield different counts at the same locus. For example, `CAGCAGCAG` has three complete copies of CAG and only two of AGC.

### 2. Check how many reads contributed

In the panel row, 203 of the 238 observed reads had a numeric measurement. Of these 203, 169 passed quality checks and 34 required review. The remaining 35 of the original 238 were unresolved. At other loci some reads under review may have no numeric value.

| Breakdown | Example |
|---|---|
| `observed = qc_pass + review + unresolved + duplicate_only` | 238 = 169 + 34 + 35 + 0 |
| By flank length, `qc_pass = standard + short` | 169 = 0 + 169 |
| By measurement class, `qc_pass = point + lower_bound` | 169 = 17 + 152 |
| After additional checks, `confirmed = confirmed_point + confirmed_lower_bound` | 165 = 17 + 148 |

The `short` group used 25 bp and 20 bp flanks. It includes a read with 83 copies. For the panel metric, `confirmed` requires checks of both repeat ends, the alignment and flank placement. For the general metric it requires both ends and agreement across applicable flank lengths.

### 3. Read the distribution and maxima

For the 17 point estimates, `point_histogram` is `36:1,37:3,38:2,39:1,40:2,41:2,42:6`. One read has 36 copies and six have 42. The ninth value in ascending order is 40, so `point_median=40` and `point_max=42`.

The same row shows `lower_bound_max=83` and `confirmed_max=83`. **The largest point estimate was 42 copies. A different read showed at least 83 copies and passed the additional checks.** Keep the lower bound out of the point-estimate median.

The point histogram and median include reads that passed the initial quality checks. To restrict the distribution to point estimates that passed those checks, select the same run and sample in `specified_motif_measurements.tsv.gz`. Require `primary_id=HD_HTT`, `specified_count_once=1`, `attribution=SUPPORTED_OBSERVED` and `measurement_class=POINT`, then summarize `specified_repeat_count`.

### 4. Inspect long candidates outside the set that passed quality checks

Here `review_max=71`. A short-flank retry returned values for 28 of the 35 unresolved reads. Thirteen qualified for further inspection. These reads remain outside the 169 reads that passed quality checks. Check positions and reasons in `long_repeats.tsv` and `specified_motif_trials.tsv.gz`. Review `additional_repeats.tsv.gz` for exact FASTQ tracts that lacked a match in the long-repeat list.

- `held` counts changes in copy number or position after extension beyond the flanks. The attribution flag `HELD` has a different meaning. Four of the 169 reads that passed quality checks failed additional checks, yet `held=0`.
- `candidate_rows` counts original candidate rows and `observed` counts distinct reads in this group. Summing across intervals or measurement methods can count the same read more than once.
- `distribution_source=UNAVAILABLE` indicates missing shard data for the distribution. The median and histograms show dots even if counts and maxima are available.
