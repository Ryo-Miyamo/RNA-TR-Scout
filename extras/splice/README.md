# Optional splice analysis for the 80-interval panel

Run from the repository root with Python 3.10 or later. This postprocessor reads a completed compact or full report and creates a separate output directory. It leaves all original measurements and decisions unchanged. It accepts reports with matching version and source fingerprints for v0.6.0, RC6, RC4 and RC3.

```bash
python3 -I -B extras/splice/report_cli.py --input rnatr_SAMPLE01/report --out splice_results --jobs 6
```

Open `splice_results/review.html` locally. The linked results are descriptive. Coverage, read length, expression, library preparation and mapping affect the number of observable junctions. An unannotated junction requires further review. A linked repeat count and splice event on the same read cannot establish causation. See [reference sources](resources/SOURCES.md).

For the test suite use `(cd extras/splice && python3 -B -m unittest discover -s tests)`.

## Inputs and scope

Keep the parent report's `QC.json` and `read_links/` intact. The analysis reads them in place. It covers the 80 registered disease-associated intervals. It does not scan genome-wide splicing.

The postprocessor checks file sizes, SHA-256 digests, column headers and required records across three retained tables. It uses the run, sample, read and evidence IDs to trace each measurement to a projection and its selected alignment. Duplicate disease measurements across shards and missing links cause errors. The procedure does not reevaluate unrelated genome-wide calls.

## Reading the results

See the [worked junction example](../../docs/outputs/splice.md) and the [dictionary of all seven splice tables](../../docs/outputs/index.md#optional-splice-analysis).

- Start with `panel.tsv` for all 80 intervals and `sites.tsv` for counts by junction coordinates. Use `skip_by_repeat.tsv` to compare a skip and its complete reference path at each repeat count. Use `partners_by_repeat.tsv` to compare partners at a shared splice site. Different rows can include the same read.
- Keep the three read-level tables private. `reads.tsv.gz` covers all disease measurements. `junctions.tsv.gz` records individual junctions. `candidate_links.tsv` selects exon skips and unannotated junctions, including observations that did not pass. Use `pass_joint=1` to restrict a comparison to qualifying observations.
- `analysis_n` contains the longest uninterrupted count of complete disease-associated units (`disease_n`) when the measurement has technical support, both ends and locus attribution pass, the estimate is a point value, and the alignment checks pass. The comparison excludes lower bounds, missing measurements and reads that skip any of the registered repeat interval.
- Only CIGAR `N` identifies a candidate junction. A deletion (`D`) does not count. Use the primary alignment with MAPQ 20–254 and at least eight contiguous `M` or `=` bases on each side of the junction. An `M` may include mismatches. The analysis also checks supplementary alignment tags, suspected chimerism, duplicates and quality flags.
- `repeat_side` places each junction upstream, downstream or overlapping the registered repeat in transcriptional orientation. UNKNOWN denotes an unknown direction. `pass_side` summarizes qualifying junctions only. One-sided coverage cannot establish what happened on the other side.

The analysis assesses skipping relative to the reference transcript and checks each junction against all transcripts of the same gene in GENCODE v50. MUC1, NUTM2B-AS1 and MIR7-2 lack designated reference transcripts and remain ineligible. An absent annotation alone cannot establish rarity, pathogenicity or novelty.
