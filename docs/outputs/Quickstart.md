# Reading an RNA-TR-Scout v0.6.0 report

[Detailed guide](README.md) · [Column definitions and examples](fields.tsv)

## Start with the sample

Open `report/locus_summary.tsv`. Choose a sample, catalog interval, motif and `metric`. The general metric uses the motif selected during screening. The disease-specific metric uses the catalog’s specified motif. Both count the longest uninterrupted run of complete units between flanks. **The same read can contribute to both metrics. Never add their counts.**

- `observed` counts distinct reads with candidates in that row. `measured` counts reads with a numerical result, including values under review. `supported` counts accepted measurements.
- `confirmed` counts supported reads passing further checks. General measurements require evidence for both repeat ends. Disease-specific measurements also require alignment and flank placement checks.
- `point_median` and `point_max` summarize supported point estimates. `confirmed_max` can include lower bounds. A dot indicates an unavailable or inapplicable value. A numerical zero is a value.
- `disease_panel.tsv` lists all 80 registered intervals. Distinguish `MANUAL_REVIEW` from `NO_ELIGIBLE_CANDIDATE`. Neither establishes a normal repeat length.

## Why two reads with 44 copies can have different decisions

Open `long_repeats.tsv` for candidates with **at least two complete copies and either 30 or more copies or a length of at least 90 bp**, including unresolved observations. These HTT reads align in reverse orientation, so the reference motif CAG appears as CTG. Read coordinates are zero-based and exclude the end.

| Read | CTG run | Disease-specific interpretation |
|---|---|---|
| A | 44 copies, [9638, 9770) | Both short flank lengths placed the same boundaries. Catalog reconciliation resolved the overlap. `SHORT_SUPPORT` counts once for the disease metric. The general decision remains `REVIEW`. |
| B | 44 copies, [9738, 9870) | The right 25 bp flank did not meet the placement criteria. A 20/18 bp retry produced a `DIAGNOSTIC` observation. Both decisions remain `UNRESOLVED`. |
| C | 83 copies, [9680, 9929) | Both metrics support this run. The upstream right-censoring flag keeps it in `LOWER_BOUND` even though both ends were subsequently observed. |

Standard flanks use 100 and 50 bp on each side. Short flanks use 25 and 20 bp. `SHORT_SUPPORT` describes flank length. For disease-specific point estimates with additional locus checks, filter `disease_measurements.tsv.gz` for `disease_count_once=1`, `attribution=SUPPORTED_OBSERVED` and `measurement_class=POINT`. Summarize `disease_n`. RNA observations alone cannot establish a DNA genotype.

## Follow up exploratory findings

- `additional_repeats.tsv.gz` contains unmatched FASTQ tracts with a shortest period of 2–6 bases and at least 90 bp in complete units. Their genomic origin requires review.
- Keep `read_links/` private and intact. The optional splice step writes a separate `review.html`. Check `analysis_n` in `reads.tsv.gz` and `pass_joint=1` in `junctions.tsv.gz`. Multiple junctions can occur on one read. Co-occurrence alone cannot establish causation.
