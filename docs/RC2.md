# RNA-TR-Scout v0.6.0rc2

This is an unreleased research build. Keep read-level data private. The optional report measures RNA observations. It does not determine DNA genotypes, clinical status or the cause of a splice pattern.

## Start from BAM and the source FASTQ

Use a Linux source checkout with the dependencies and resources in the [main guide](../README.md). Set `PYTHONPATH` to this checkout if another version is installed. The report uses the pinned GRCh38 primary assembly FASTA and FAI under `refs/gencode_v50`. Use an unused directory on a local filesystem supporting locks, symbolic links and hard links.

```bash
export PYTHONPATH="$PWD/src"
python3 -B -m rnatr_scout version
python3 -B -m rnatr_scout run \
  --sample-id S1 --run-id S1_run1 --bam reads.sorted.bam \
  --fastq reads.fastq.gz --output-dir analysis_S1 \
  --with-report --output-mode compact --report-jobs 4
```

Omit `--bam` to use the mapping stage configured in the checkout. Keep the original BAM, FASTQ, index, reference, annotation and all core outputs. Without `--with-report` or `--output-mode`, the core command ends after generating its original outputs. The report is written to `analysis_S1/report`. Use `--resume` with the same parameters after interruption.

## Use a completed core directory

```bash
python3 -B -m rnatr_scout report \
  --core-dir analysis_S1 --out report_S1 --jobs 4 --output-mode compact \
  --fasta refs/gencode_v50/GRCh38.primary_assembly.genome.fa \
  --fai refs/gencode_v50/GRCh38.primary_assembly.genome.fa.fai
```

Both reference arguments can be omitted together when using the standard checkout. The directory needs `final` and the original `work/core` tree with the successful attempts. The report checks state files, manifests, partition and call digests, and read ID uniqueness. Keep the projection and alignment files from this run intact. They are fingerprinted when the report starts. The core manifest alone cannot establish their history. See the [single-shard example](RC1.md) for explicit inputs without the sharded directory. The same RC2 storage and restart rules apply to `measure-and-report`.

## Result files and restarts

- Start with `locus_summary.tsv`. Inspect `long_repeats.tsv`, `review_candidates.tsv.gz`, `multisegment_review.tsv.gz` and `additional_repeats.tsv.gz` even if a long repeat has no support. Review copies may duplicate a supported row. A direct-screen tract has no automatic locus assignment. A new direct screen reports unavailable mapping metadata as `NOT_ASSESSED`.
- The two modes share 16 report tables and `read_links/shard_NNN/`. Each shard contains the full general measurement table, projection table, unfiltered alignment table and a checksum manifest. Disease values and retries are in `disease_measurements.tsv.gz` and `disease_trials.tsv.gz` at report level. See [join keys](retention.md), [output interpretation](outputs/README.md), [decision rules](outputs/general.md), [field definitions](outputs/fields.tsv) and [multi-segment flags](multisegment_review.md).
- Full also retains per-shard measurement work products, logs and checksums under `measurements/`. Compact reduces storage for the report only. Neither mode deletes earlier core files or alters the original input tables.
- Completed reporting shards remain under `<out>.partial` until final validation. Repeat the command with `--resume` to reuse matching shards. The input hashes, mode and code must match. A completed destination is rechecked on resume and otherwise refused. A shard with no eligible measurement currently stops reporting. Use fewer shards for small data sets.
- The original soft-clip values of archived tables are retained, including any historical negative lengths. Recompute from CIGAR when inspecting those rows. The upstream corrections affect newly generated results.

## Scope of the checks

The retrospective 5,312,696-read run used archived inputs, including the original alignment choices. Across 144 shards the additional flags preserved 2,188,766 general support rows. Among 359 flagged support rows, 78 already appeared in the review output and 281 were added to it. A selected 1,556 bp outer span resolved to a 9 bp continuous run with review status. For an independent stage check, replaying assignment on five existing chromosome 4 HTT panels removed 4,252 negative soft-clip records. All 389,578 representative choices and ranks were retained. Fourteen rows gained a clipping flag. These are technical comparisons on the same reads.

In one 2,406-read HTT reporting test using archived measurements, both modes agreed on all 16 tables. All 21,169 measurement rows linked to projections and selected alignments. A forced interruption before merging resumed successfully. The test does not establish whole-genome sensitivity or production throughput. Fresh 100,000-read regression and full-scale regenerated validation remain pending. No new biological splice analysis is part of this release candidate.
