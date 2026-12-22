# RNA-TR-Scout

**RNA repeat analysis software for long-read RNA sequencing (RNA-seq).** RNA-TR-Scout measures tandem repeats in individual Oxford Nanopore cDNA reads, screens for candidate repeat expansions and links repeat counts to splice junctions on the same read.

[Install](#install) · [Run an analysis](#run-an-analysis) · [Dev10 results](#example-results-from-dev10) · [v0.6.0 results](#example-results-from-v060) · [Output guide](docs/outputs/Quickstart.md) · [Full validation](docs/release/VALIDATION_v0.6.0.md) · [Cite](#cite-rna-tr-scout)

**Validation build 0.6.1.dev10** · [Count rules and validation](docs/VALIDATION_DEV10.md) · [Full dev9 comparison](docs/VALIDATION_DEV10.md#full-encsr307shm-comparison) · [Changes](CHANGELOG.md) · [Caller purity and repeat composition](docs/VALIDATION_DEV9.md) · [Boundary review](docs/VALIDATION_DEV8.md)

## What can I study?

| Research question | Where to start |
|---|---|
| How many consecutive copies of a motif does each read contain? | [Repeat measurements](docs/outputs/general.md) use the sequences on both sides of the repeat to locate its boundaries. |
| Which predefined motifs can I measure in my sample? | The [specified-motif panel](docs/outputs/disease.md) covers 80 STRchive intervals. Check the final count and interval status separately. |
| What if the repeat is missing from the catalog? | [Direct FASTQ screening](docs/outputs/multi.md) finds long, uninterrupted repeat tracts even in unmapped reads. Their genomic origin remains unassigned. |
| Which splice junctions occur on reads with a given repeat count? | [Optional splice analysis](extras/splice/README.md) pairs measurements with upstream and downstream junctions for the specified-motif panel. |

## Example results from dev10

Using the same saved mapping and caller results for 5,312,696 ENCSR307SHM reads, dev10 accepted 1,631,652 of 8,189,502 candidate records (19.92%). The 18,229 additional counts relative to dev9 came from 5,299 left-edge recoveries and 12,930 verified ties. Each previously accepted count retained its value and positions. [Scope and limitations](docs/VALIDATION_DEV10.md#full-encsr307shm-comparison)

## Example results from v0.6.0

**Explore the [80-interval results table](docs/release/ENCSR307SHM_v0.6.0_panel.tsv) without installing the software.** These examples come from the public [ENCODE human brain RNA dataset ENCSR307SHM](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE340067).

| Gene | Motif in transcript | Reads with a candidate | With a numerical count | Passing v0.6.0 quality criteria | With a qualifying count and splice junction |
|---|---|---:|---:|---:|---:|
| HTT | CAG | 17 | 10 | 9 | 4 |
| ATXN2 | CAG | 82 | 43 | 23 | 18 |
| DMPK | CTG | 121 | 40 | 34 | 22 |

For **HTT**, four of the nine supported measurements were point estimates and five were lower bounds. Only point estimates can enter the splice analysis. The four qualifying reads each had at least one downstream junction. These observations describe this library and do not establish a DNA genotype or a clinical diagnosis.

[Version 0.6.0](https://github.com/Ryo-Miyamo/RNA-TR-Scout/releases/tag/v0.6.0) processed **5,312,696 reads in 73 min 43 s** from an existing splice-aware BAM and its original FASTQ. This included candidate generation, compact reporting and optional splice analysis. Mapping time was excluded. See [performance, comparison with RC6 and limitations](docs/release/VALIDATION_v0.6.0.md).

## Install

The tested setup uses **Linux x86-64**, Git, Python 3, Mamba or Conda, and network access for the initial resource download. The standard workflow uses GRCh38, GENCODE v50 and a compact catalog derived from TRExplorer and STRchive.

For the published v0.6.0 release, clone the tagged source. The v0.6.0 example table uses that release. The setup script checks the checkout, creates an isolated environment and installs or verifies the reference and catalog files.

```bash
git clone --branch v0.6.0 https://github.com/Ryo-Miyamo/RNA-TR-Scout.git
cd RNA-TR-Scout
python3 scripts/rnatr_setup_source_checkout_v0.1.1.py
```

Activate the environment with Mamba or replace `mamba` with `conda` below.

```bash
mamba activate ~/.local/share/rnatr-scout/envs/source-checkout-v0.1
rnatr-scout resources-status
rnatr-scout system-info
```

For libraries of several million reads, plan for fast local SSD storage and substantial space for intermediate files. The [full run](docs/release/VALIDATION_v0.6.0.md#time-memory-and-disk-space) used a 24-logical-CPU machine with 123 GiB of RAM and reached a sampled workspace size of 171.32 GiB. Allow extra space for inputs, references and mapping. See the [user guide](docs/USER_GUIDE.md) for resource planning and troubleshooting.

For a dev10 Git checkout, run the source setup in its own environment with `--env-prefix "$HOME/.local/share/rnatr-scout/envs/dev10"`. Activate that prefix for the commands below. Create a new report directory for each version.

## Run an analysis

Use a private data directory outside the checkout. Replace the sample names and paths below with your own. Choose **one** input mode and a new output directory for each run.

### Start from FASTQ

RNA-TR-Scout maps the reads with splice-aware minimap2 before measuring repeats.

```bash
rnatr-scout run \
  --fastq sample.fastq.gz \
  --sample-id SAMPLE01 \
  --with-report --output-mode compact \
  --output-dir rnatr_SAMPLE01
```

### Start from an existing BAM and the original FASTQ

Use a compatible, coordinate-sorted, splice-aware genome alignment. The FASTQ supplies the original sequence for repeat measurement. The files must contain the same reads with matching identifiers. If the mapping history is uncertain, start from FASTQ.

```bash
rnatr-scout run \
  --bam sample.sorted.bam \
  --fastq sample.fastq.gz \
  --sample-id SAMPLE01 \
  --with-report --output-mode compact \
  --output-dir rnatr_SAMPLE01
```

### Read the results

In dev10, open **`rnatr_SAMPLE01/report/repeat_measurements.tsv.gz`** for one selected motif per candidate. Use `accepted_count_once=1` to summarize accepted counts. For analyses that require a unique measured interval, select `result=POINT`. The 20 bp short-flank and consensus checks run by default.

| File in `report/` | What to look for |
|---|---|
| `repeat_measurements.tsv.gz` | Accepted counts and runs, reasons for review, boundary flags and [gap composition](docs/VALIDATION_DEV9.md). |
| `structure/read_structure.tsv` | [Observed and modeled structures](extras/repeat_structure/README.md) for panel loci. |
| `locus_summary.tsv` | Counts by interval and measurement method. |
| `specified_motif_panel.tsv` | All 80 intervals, including those requiring manual assessment or lacking an eligible candidate. |
| `qc_pass_repeats.tsv.gz` | General measurements that passed their quality checks. Use `specified_motif_measurements.tsv.gz` for panel calls. |
| `long_repeats.tsv` | [Long candidates](docs/outputs/long.md), including those still under review. Check the evidence behind the displayed count. |
| `review_candidates.tsv.gz` | Reasons for review. Some rows are inspection copies of supported observations. |
| `additional_repeats.tsv.gz` | Exact FASTQ tracts without a matching displayed run in the long-repeat list. |

**Count uninterrupted copies.** Eight CAG copies followed by one CAA and another eight CAG copies yield a longest CAG run of eight at two positions. Dev10 can accept a verified tie once as `TIED_MAXIMA` and records both positions in `accepted_runs`. Use `position_status=UNIQUE` if you need a single position. A verified one-base discrepancy at the left flank can qualify as `LEFT_EDGE_1BP`. Both paths yield `COUNT_ONLY`. A lower bound gives the minimum observed count. A missing value (`.`) cannot establish a normal repeat length or absence of expression.

[Worked examples](docs/outputs/README.md) · [Table definitions](docs/outputs/index.md) · [Column dictionary](docs/outputs/fields.tsv) · [Download the v0.6.0 offline guide](https://github.com/Ryo-Miyamo/RNA-TR-Scout/releases/download/v0.6.0/RNA-TR-Scout-v0.6.0-guide.html)

### Link repeats to splice junctions

From the repository root, replace the paths below with the completed report and a new output directory. Keep the report's `QC.json` and `read_links/` intact.

```bash
python3 -I -B extras/splice/report_cli.py \
  --input /path/to/rnatr_SAMPLE01/report \
  --out /path/to/splice_results --jobs 6
```

Open `splice_results/review.html` locally. The [splice guide](docs/outputs/splice.md) explains how to interpret exon skipping and junctions absent from the annotation. A repeat and a junction on one read do not establish that the repeat caused the splice pattern.

## Other workflows

- **Screen FASTQ alone** with [`rnatr-scout scan-raw`](docs/scan_raw.md). The screen looks for exact repeats with a fundamental period of 2–6 bases spanning at least 90 bp in complete copies.
- **Map reads only** with `rnatr-scout map --fastq sample.fastq.gz --output-bam sample.sorted.bam --sample-id SAMPLE01`.
- **Inspect the core output** in `<output-dir>/final/`. The [five core tables](docs/outputs/core.md) record read evidence, repeat calls, events, segments and interruptions. Omit both report flags to run the core workflow alone.
- **Resume an interrupted run** with the same inputs, checkout, parameters and output directory plus `--resume`. See the [user guide](docs/USER_GUIDE.md) and [read linkage guide](docs/retention.md). Keep read-level files private.

## Scope and limitations

The tested workflow uses Oxford Nanopore cDNA. Direct RNA sequencing, PacBio Iso-Seq and Kinnex are outside the validated setup. Expression, transcript coverage, sequencing errors and mapping ambiguity affect which repeats can be measured. Complex, sequence-variable repeats can remain unresolved. The long-repeat list is a screen for follow-up and includes observations that require further review.

## Cite RNA-TR-Scout

If you use RNA-TR-Scout, cite the software and report the version used. The [citation metadata](CITATION.cff) describes the published v0.6.0 release. For this validation build, include version 0.6.1.dev10 and the commit you used.

> Miyamoto R. RNA-TR-Scout: long-read RNA tandem-repeat evidence caller. Version 0.6.0. 2026. [GitHub release](https://github.com/Ryo-Miyamo/RNA-TR-Scout/releases/tag/v0.6.0).

## License and development

RNA-TR-Scout source code is available under the [BSD 3-Clause License](LICENSE). Copyright © 2026 Ryosuke Miyamoto. Third-party software, references and catalog data retain their [upstream terms](THIRD_PARTY_NOTICES.md).

[Catalog resources](docs/catalog_resources/BUILDING_AND_UPDATING_CATALOGS.md) · [Development guide](DEVELOPMENT.md) · [Changelog](CHANGELOG.md) · [Development history](docs/history/DEVELOPMENT_HISTORY_v0.5.0.md)

Use the documented `rnatr-scout` commands for routine analysis. Stage-numbered scripts under `scripts/` are kept for development and reproducibility.
