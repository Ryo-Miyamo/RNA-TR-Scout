# RNA-TR-Scout v0.6.0 validation on 5,312,696 RNA reads

The [public v0.6.0 release](https://github.com/Ryo-Miyamo/RNA-TR-Scout/releases/tag/v0.6.0) completed a full run on ENCSR307SHM, including optional splice analysis. All **94 report metrics and 59 splice metrics** matched the release candidate (RC6). This within-library comparison tests software reproducibility. It does not establish detection sensitivity, accuracy against an independent repeat-length standard or clinical performance.

[Browse the 80 intervals](ENCSR307SHM_v0.6.0_panel.tsv) · [Read the results](../outputs/Quickstart.md) · [Time and storage](#time-memory-and-disk-space) · [Earlier validation](#earlier-validation)

## Data and analysis

- **Input.** One human brain long-read RNA-seq library from [ENCODE ENCSR307SHM](https://www.encodeproject.org/experiments/ENCSR307SHM/) ([GEO GSE340067](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE340067)), original Oxford Nanopore cDNA [FASTQ ENCFF260PGB](https://www.encodeproject.org/files/ENCFF260PGB/) and an existing coordinate-sorted BAM with splice-aware minimap2 alignments to GRCh38. The annotation was GENCODE v50.
- **Version.** The 22 December 2026 run used commit [`2875f85ee4c4dfa6514fb8a9bc66684272ddcc87`](https://github.com/Ryo-Miyamo/RNA-TR-Scout/commit/2875f85ee4c4dfa6514fb8a9bc66684272ddcc87). Input identity checks passed. The run regenerated the core tables in a new directory, generated a compact report and ran the [splice module](../../extras/splice/README.md). It did not reuse prior calls, remap reads or resume an earlier run.
- **Counting.** A single read can contribute to multiple intervals and to both the general and disease-specific analyses. Keep the two analyses separate. A repeat count refers to the longest uninterrupted run of complete copies of the selected motif between the flanks. Lower bounds remain separate from point estimates.

## General repeat analysis

| Output | Count | Unit |
|---|---:|---|
| Input | 5,312,696 | Reads |
| Core repeat calls, including attempts without a measurement | 20,656,258 | Candidate rows |
| Eligible for general remeasurement | 8,189,502 | Candidate rows |
| Technical support | 2,195,281 | Observations |
| Supported point estimates | 2,045,564 | Observations |
| Supported lower bounds | 149,717 | Observations |
| General locus summary | 325,306 | Groups by catalog interval, motif and metric |

The review table includes 163,628 inspection copies of supported observations. Another 78 rows were suppressed during grouping. Adding the support and review table sizes would overcount candidates. See [general measurement rules](../outputs/general.md).

## Disease panel and splice junctions

Of 80 STRchive intervals, 19 required manual assessment. Of the 61 eligible for automated measurement, 45 yielded candidates and 16 yielded none. Neither a missing candidate nor a manual assessment flag establishes a normal repeat length.

The rows below are successive subsets. Counts in the last column are intervals with at least one qualifying pair at each step.

| Step | Read–interval pairs | Intervals |
|---|---:|---:|
| Eligible candidate present | 2,574 | 45 |
| Numerical measurement | 709 | 33 |
| Technical support | 486 | 27 |
| Also passed locus attribution checks | 333 | 25 |
| Point estimate after attribution | 304 | 23 |
| Passed alignment checks for splice analysis | 280 | 22 |
| At least one qualifying junction on the same read | 195 | 18 |

Of the 709 numerical measurements, 223 required review. Another 1,865 pairs were unresolved. The 486 technically supported pairs included 271 standard-flank and 215 short-flank calls. Among all supported pairs, 453 were point estimates and 33 were lower bounds. After the additional locus attribution checks, 304 point estimates and 29 lower bounds remained. The other 153 supported pairs were held at the attribution step. See [disease-specific rules](../outputs/disease.md).

Among the 195 linked pairs, qualifying junctions occurred upstream only in 43, downstream only in 137 and on both sides in 15, in transcriptional orientation. There were 1,189 qualifying observations at 240 distinct junctions. Fifteen pairs showed candidate exon skipping relative to a designated transcript. Sixteen contained a junction absent from the GENCODE v50 transcripts of the same gene. These categories can overlap. These observations do not establish a causal effect of repeat length on splicing. See [junction definitions](../outputs/splice.md).

### Reading the interval table

The [aggregate TSV](ENCSR307SHM_v0.6.0_panel.tsv) joins the disease and splice summaries by registered interval. It contains no read identifiers. Coordinates are zero-based with the end excluded. A dot means unavailable or inapplicable. A zero is an observed count of zero.

| Columns | Interpretation |
|---|---|
| `target_region_id`, `panel_status` | Use the interval identifier as the key. An interval with no eligible candidate is distinct from one requiring manual assessment. |
| `motif_ref_forward`, `motif_tx` | Unit on the forward genomic strand and in transcript orientation, respectively. |
| `read_target_pairs`, `numeric`, `review`, `unresolved` | Numerical results include supported measurements and those under review. Unresolved pairs lack a numerical result in this dataset. |
| `technically_supported`, `supported_point`, `supported_lower_bound` | Technical support before the additional locus attribution checks. The median and maxima in the last measurement columns use this group, with lower bounds reported separately. |
| `attributed`, `attribution_held` | Technically supported pairs that passed or were held during locus attribution. `attributed_point` and `attributed_lower_bound` partition the passing group. |
| `aligned_point`, `linked_pairs` | Attributed point estimates passing alignment checks, then those with at least one qualifying junction. The three direction columns partition the linked pairs. |
| `pairs_with_skip`, `pairs_with_unregistered_junction` | Overlapping subsets of linked pairs. These are pair counts, not counts of distinct junctions. |
| `RC6_comparison_after_translation` | Comparison of the original disease panel rows after translating the region labels. Splice tables were checked separately. |

## Long-repeat and FASTQ screens

- The [long-repeat list](../outputs/long.md) contained **151,860 rows on 128,601 reads**. A candidate needed at least two complete consecutive copies and either 30 or more copies or a length of at least 90 bp. Of the displayed runs, 64,096 had at least 60 copies. Across all lengths, 4,370 displayed values came from supported calls. Other displayed values included screening and review observations. These counts do not establish DNA repeat lengths.
- The [catalog-independent FASTQ screen](../outputs/multi.md) identified **26,241 exact tracts in 7,133 reads** with a fundamental period of 2–6 bases and at least 90 bp in complete copies. Of these, 434 matched a displayed run in the long-repeat list. The remaining 25,807 included 23,702 dinucleotide tracts. This screen alone does not assign a locus or establish an expansion.
- Of 34,809 multi-segment events, 2,863 had interruptions occupying more than half the original event span. Among these, 79 supported general observations were flagged for inspection, including four in the long-repeat list. An interruption flag alone cannot distinguish a biological interruption from a sequencing or alignment artifact.

## Time, memory and disk space

The x86-64 machine had 24 logical CPUs and 123 GiB RAM. The core plan used 144 partitions with up to 12 concurrent jobs and two caller workers per job. The compact report used 12 workers and the splice module used six.

| Stage | Elapsed time (s) |
|---|---:|
| Core processing from BAM and FASTQ | 3,365.093 |
| Compact report | 1,048.881 |
| Optional splice analysis | 9.392 |
| **Three stages combined** | **4,423.366** |
| Entire validation including input checks, extra audits and RC6 comparison | 4,488.022 |

The three analysis stages took **73 min 43 s**, excluding mapping. The last row includes these stages. This was one uninterrupted run.

| Resource | GiB | Scope |
|---|---:|---|
| Highest sampled resident memory | 40.45 | Process tree, sampled every 2 s |
| Highest sampled disk allocation | 171.32 | Validation workspace, sampled every 15 s |
| Final logical file size | 164.15 | Analysis and splice directories, including intermediate files |
| Compact report and splice results | 6.70 | Subset of the preceding row, including retained read links |

Brief peaks may escape sampling, and shared memory pages can count more than once. Input and reference files need separate space. Compact mode controls report storage. It retains intermediate core files for reproducibility and restart.

## Comparison with the earlier run

| Check | Result |
|---|---|
| Five newly generated core tables | Row counts and SHA-256 digests matched the RC3 core baseline used for RC6. |
| 16 merged report tables | 15 matched exactly. In `disease_panel.tsv`, only the `region_ja` header and seven region labels were translated into English. All 80 rows matched after translation. |
| Retained intermediate tables | All 432 pairs across 144 partitions matched after decompression. The compressed alignment and projection files differed. |
| Optional splice analysis | The same splice module processed both reports. All seven decoded tables matched. The four archived RC6 aggregate tables also matched. |
| Clipping audit | No negative clipping lengths, missing clipping lengths or CIGAR discrepancies were found in the fresh alignment audit. |

The [earlier RC6 panel](ENCSR307SHM_rc6_panel.tsv) remains available. The [validation history](../RC6_results.md) records two reads lost from the RC3 long-repeat list after a phase change in RC4. Agreement with RC6 does not address that earlier change.

## Earlier validation

The [validation record bundled with the v0.6.0 tag](https://github.com/Ryo-Miyamo/RNA-TR-Scout/blob/v0.6.0/docs/release/VALIDATION_v0.6.0.md) documents the RC4–RC6 comparison and the initial 238-read release check. The full release run above was completed after publication of the tag. The historical timings below apply only to the earlier downstream comparison.

<details>
<summary>RC4 and RC6 results, initial subset test and source fingerprints</summary>

The earlier comparison used the frozen RC6 engine. The downstream run reused the same upstream candidates, projections and alignments as RC4 and read the original FASTQ from ENCSR307SHM. It covered 5,312,696 reads in 144 shards. All nine checks passed. This was a paired regression test within one library. The comparison cannot estimate detection sensitivity, independent length accuracy or the number of missed expansions.

[80-interval table](ENCSR307SHM_rc6_panel.tsv) · [How to read the report](../RC6_results.md) · [Catalog rules](../RC6.md)

### Full comparison

| Measure | RC4 | RC6 |
|---|---:|---:|
| Eligible general candidate rows | 8,189,502 | 8,189,502 |
| General technical support | 2,195,281 | 2,195,281 |
| Long-repeat rows | 151,860 | 151,860 |
| Distinct reads in the long-repeat list | 128,601 | 128,601 |
| Disease read–target pairs | 2,574 | 2,574 |
| Technical support for disease-specific counts | 446 | 486 |
| Of these, passed additional locus attribution | 295 | 333 |
| Review | 263 | 223 |
| Unresolved | 1,865 | 1,865 |

The general comparison verified the same keys and nine fields per candidate. These were `count_once`, `decision`, `run_units`, `run_positions`, `raw_unit`, `screen_units`, `projected_units`, `position_flag` and `extended_units`. Catalog annotations may differ. The complete long-repeat tables had identical SHA-256 digests. The list included 64,096 rows with at least 60 displayed units. These are observations in reads and include calls without technical support. They cannot establish a DNA repeat length.

Of 80 STRchive intervals, 19 required manual assessment and 16 eligible intervals yielded no candidate. The remaining 45 had candidates, 27 had technical support and 25 had at least one supported pair passing attribution. Counts refer to intervals. Separately, catalog comparison selected 31 alternative entries at 27 intervals using common rules across loci. Same-coordinate entries were assessed separately. A missing candidate provides no evidence of a normal repeat length.

RC6 preserved all 709 measurable disease counts and positions. Forty pairs gained support and none lost support. All gains had fewer than 30 units. Of those 40, 38 also passed attribution. The 486 supported pairs included 271 standard and 215 short-flank calls. The 333 passing attribution comprised 304 point estimates and 29 lower bounds. All 153 remaining supported pairs had a possible chimerism flag. This flag does not establish molecular chimerism. The 153 belong to the technical support group and must not be added to the 223 review pairs. Disease-specific and general counts can overlap.

### Screens and caveats

- Direct FASTQ screening found 26,241 exact tracts in 7,133 reads, using fundamental periods of 2–6 bases and at least 90 bp in complete copies. Of these tracts, 434 matched the long list and 25,807 entered the additional list, including 23,702 with period 2. Genomic origin is unassessed in this screen. These tracts do not establish novel loci or pathological expansions.
- Among 34,809 multi-segment events, 2,863 had interruption length exceeding half the legacy exact repeat length. Of these, 79 with general technical support were flagged for further review, including four also listed among long repeats. A review flag preserves the underlying measurement. The counts alone cannot identify biological interruptions or fold-back reads.
- The [previous comparison](../RC6_results.md) describes two reads lost from the RC3 list after a phase change in RC4. RC4–RC6 identity does not reverse that limitation.

### Resource use and version scope

With 12 workers in compact mode, downstream processing took 1,031.337 s and the entire validation task took 1,064.511 s. Neither interval includes remapping or upstream candidate generation. The sampled process-tree RSS peaked at 6.29 GiB (2 s interval). Output storage peaked at 13.35 GiB (15 s interval) and ended at 6.70 GiB, including retained read links. Inputs, references and the saved core were outside the disk measurement. Brief peaks may have escaped sampling.

The v0.6.0 source retains the RC6 measurement engine. A 238-read chromosome 4 test used a reduced reference in a local harness. Compared with RC6, 15 of the 16 merged tables, all three retained input tables and all seven optional splice tables matched after decompression. The remaining table, `disease_panel.tsv`, changed only the `region_ja` header to `region` and the language of its labels. All other columns matched for all 80 intervals. A comparison against the previous full-mode v0.6.0 preparation also matched all 22 shard tables. This subset exercise did not repeat the full-library run. The subset comparison excluded full-library splice results.

Report fingerprints change with source revisions. Keep earlier completed reports intact. Use a new output directory for each build and do not resume a partial run made with a different source fingerprint.

| Report version | Source fingerprint |
|---|---|
| 0.6.0rc6 | `2ec277619e42c7890a996d811e9a76ecc4cfa783a311320b7a07327aa68c1062` |
| 0.6.0 | `28f07da498eb618cf4e7a19ec7cc998ac95fa56e758bd4ebf9a5ef74511a6e48` |

</details>
