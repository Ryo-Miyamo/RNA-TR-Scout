RNA-TR-Scout v0.6.0 adds read-level repeat measurements, locus summaries and a separate screen for long tandem repeats in long-read RNA sequencing data.

## What changed

- Measure uninterrupted runs between paired flanks and report general and disease-specific results separately. Distinguish point estimates from lower bounds, and inspect the reasons a candidate was held for review.
- Review all 80 registered disease-associated intervals, including intervals without eligible candidates. See long observations even when they lack technical support.
- Screen the original FASTQ for additional exact tracts with a fundamental period of 2–6 bases and at least 90 bp in complete copies. This screen does not assign genomic origin.
- Derive clipping coordinates from the CIGAR string. Flag multi-segment observations that need additional review.
- Keep read links in compact and full reports. The optional splice analysis links measurements and splice junctions on the same read without changing any repeat calls.

## Getting started

Use a fresh checkout of the v0.6.0 tag. Follow the [installation and run guide](https://github.com/Ryo-Miyamo/RNA-TR-Scout/blob/v0.6.0/README.md) and add `--with-report --output-mode compact` to a run. Start with `report/locus_summary.tsv`. Keep read-level files private.

- [Worked examples and interpretation](https://github.com/Ryo-Miyamo/RNA-TR-Scout/tree/v0.6.0/docs/outputs)
- [Column dictionary for 53 tables](https://github.com/Ryo-Miyamo/RNA-TR-Scout/blob/v0.6.0/docs/outputs/index.md)
- [Optional splice analysis](https://github.com/Ryo-Miyamo/RNA-TR-Scout/tree/v0.6.0/extras/splice)

The English disease panel uses the header `region` in place of the earlier `region_ja`. Keep completed reports. Use a new output directory when changing builds.

## Validation and limits

The frozen RC6 engine was evaluated on 5,312,696 reads from ENCSR307SHM in 144 shards using previously generated candidates and alignments. The release build was compared with RC6 on a 238-read chromosome 4 subset. The repeat measurements and decisions matched. See the [validation scope and results](https://github.com/Ryo-Miyamo/RNA-TR-Scout/blob/v0.6.0/docs/release/VALIDATION_v0.6.0.md).

The standard test configuration uses Oxford Nanopore cDNA, GRCh38, GENCODE v50 and Linux x86-64. These are within-library software checks. RNA observations alone cannot establish a DNA genotype or a clinical diagnosis.
