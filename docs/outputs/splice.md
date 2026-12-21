# Linking repeat counts to splice junctions on the same read

[Read the guide](README.md) · [Column dictionary](index.md)

This optional analysis links disease-specific repeat measurements to the selected alignments at 80 registered intervals. The original calls and decisions stay unchanged. From the repository root, specify a completed report and a new directory for the results.

```bash
python3 -I -B extras/splice/report_cli.py --input rnatr_SAMPLE01/report --out splice_results --jobs 6
```

Keep `QC.json` and `read_links/` in the input report. Open `splice_results/review.html` locally. The output directory also contains seven tables. Keep tables with read identifiers private.

## How one read with two junctions appears across the tables

Suppose a read at one registered interval joins exon 4 to exon 6 and then exon 6 to exon 7. Both junctions pass the quality checks. The second junction is annotated.

| Table | Unit of observation | What this example contributes |
|---|---|---|
| `panel.tsv` | Counts for each of 80 intervals | One pair with a qualifying junction and one pair with a skip. These counts overlap. |
| `reads.tsv.gz` | One read and one interval | A single row with two junctions and one skip. |
| `junctions.tsv.gz` | One CIGAR N operation | Two rows, each with `pass_joint=1`. |
| `candidate_links.tsv` | Skips and unannotated junctions | Only the exon 4 to exon 6 junction. The table also retains candidates that fail quality checks. |
| `sites.tsv` | One distinct junction at one interval | Two coordinate pairs, each observed once. Another read at the same junction increases its count. |
| `skip_by_repeat.tsv` | One skip and one repeat count | The read contributes to the direct exon 4 to exon 6 path. The comparison path requires both 4 to 5 and 5 to 6 in sequence on one read. |
| `partners_by_repeat.tsv` | Partners sharing one annotated splice site at one repeat count | The table compares candidates with exactly one unannotated end. A previously unannotated combination of two known sites does not qualify as a candidate here. |

One read can occur at more than one interval. To trace a pair across tables, use `run_id`, `sample_id`, `read_id` and `primary_id` together. The `distinct_reads` field in `QC.json` counts each read once.

## Which junctions qualify?

1. **Check the repeat measurement.** Require technical support for the disease-specific count, `attribution=SUPPORTED_OBSERVED` and `measurement_class=POINT`. If no pair-level flags remain, `analysis_n` receives the value of `disease_n`. A numeric value can coexist with zero qualifying junctions.
2. **Check the sequence flanking each junction.** On each side of a CIGAR `N`, require at least eight consecutive bases in `M` or `=` operations immediately next to the junction. An `M` can include mismatches. For example, `8M90N12M` meets the length criterion. In `7M90N12M` the left anchor is too short. The deletion in `8M90D12M` produces no junction record.
3. **Check both levels.** A junction has `pass_joint=1` only when both `pair_flags` and `junction_flags` are `.`. A pair-level flag excludes every junction on that read for this interval. A junction-level flag applies only to its own junction.

### Reasons for exclusion

| Field | Flag | Meaning |
|---|---|---|
| `pair_flags` | `REPEAT_REVIEW`, `REPEAT_UNRESOLVED` | The disease-specific call needs review or is unresolved. |
| `pair_flags` | `ATTRIBUTION_HELD`, `NOT_POINT` | A technically supported call failed attribution, or the measurement is not a point estimate. |
| `pair_flags` | `NO_REFERENCE` | No reference transcript is available. This applies to MUC1, NUTM2B-AS1 and MIR7-2 in this panel. |
| `pair_flags` | `LOW_MAPQ`, `MAPQ_UNKNOWN` | MAPQ is below 20, missing or 255. The accepted range is 20–254. |
| `pair_flags` | `NON_PRIMARY`, `SA_TAG`, `CHIMERIC` | Secondary or supplementary alignment, an SA tag, or suspected chimerism. A flag alone cannot establish chimerism. |
| `pair_flags` | `SAM_QC_FAIL`, `DUPLICATE`, `UPSTREAM_QC`, `INCOMPLETE_QC` | SAM quality failure, duplicate flag, upstream QC other than PASS, or missing required alignment metadata. |
| `pair_flags` | `REPEAT_CLIPPED`, `TARGET_NOT_SPANNED`, `TARGET_INTERSECTS_N` | A measured repeat extends outside the aligned read segment, the alignment does not span the entire registered interval, or a CIGAR N overlaps the interval. |
| `junction_flags` | `SHORT_LEFT_ANCHOR`, `SHORT_RIGHT_ANCHOR` | Fewer than eight contiguous aligned bases immediately next to N on the lower- or higher-coordinate side. |
| `junction_flags` | `NOT_IN_GENE_MODEL` | The annotation is OUTSIDE or UNKNOWN. The analysis could not place the junction within the gene model. |

A vertical bar separates multiple flags. A read that skips the repeat itself cannot supply a paired count. These tables alone cannot estimate the frequency of that event or the effect of repeat length on splicing.

## Exon skipping and unannotated junctions

The `reference_event` column uses the reference transcript to number exons. A direct junction from exon 4 to exon 6 counts as `SKIP`. The `annotation` column checks the two boundaries against all transcripts of the same gene in GENCODE v50. If another transcript contains that exact junction, it is also `KNOWN`.

- `NEW_COMBINATION` means the donor and acceptor are each annotated, but the combination is absent.
- `NEW_ACCEPTOR` marks an unannotated acceptor only. `NEW_DONOR` marks an unannotated donor only. `NEW_BOTH` means neither site is annotated.
- Absence from the annotation alone cannot establish biological novelty or pathogenicity.

### Worked example from DMPK

In the RC6 analysis of ENCSR307SHM, 34 of 121 DMPK reads had technical support for the repeat count. Of these, 22 had point estimates that passed locus attribution. All 22 had at least one qualifying junction. All qualifying junctions were upstream of the repeat.

- **8 CTG units.** One read joined exon 4 directly to exon 6. One read supported both exon 4 to exon 5 and exon 5 to exon 6. The denominator for this path comparison is two. Reads supporting neither path remain in `other_or_incomplete`.
- **13 CTG units.** Two reads used the reference junction at a shared donor. One read connected that donor to an unannotated acceptor in intron 10. The denominator for this comparison is the three reads sharing this donor. DMPK lies on the negative strand, so the genomic coordinate decreases from donor 45,772,640 to acceptor 45,771,966. These are zero-based boundaries on GRCh38.

The comparisons use different denominators. Read coverage, expression and alignment quality can affect the observations. The data do not establish that repeat length caused a change in splicing.
