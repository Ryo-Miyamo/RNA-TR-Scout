# RNA-TR-Scout v0.6.0 report validation

The full-data comparison used the frozen RC6 engine. The downstream run reused the same upstream candidates, projections and alignments as RC4 and read the original FASTQ from ENCSR307SHM. It covered 5,312,696 reads in 144 shards. All nine checks passed. This was a paired regression test within one library. The comparison cannot estimate detection sensitivity, independent length accuracy or the number of missed expansions.

[80-interval table](ENCSR307SHM_rc6_panel.tsv) · [How to read the report](../RC6_results.md) · [Catalog rules](../RC6.md)

## Full comparison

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

## Screens and caveats

- Direct FASTQ screening found 26,241 exact tracts in 7,133 reads, using fundamental periods of 2–6 bases and at least 90 bp in complete copies. Of these tracts, 434 matched the long list and 25,807 entered the additional list, including 23,702 with period 2. Genomic origin is unassessed in this screen. These tracts do not establish novel loci or pathological expansions.
- Among 34,809 multi-segment events, 2,863 had interruption length exceeding half the legacy exact repeat length. Of these, 79 with general technical support were flagged for further review, including four also listed among long repeats. A review flag preserves the underlying measurement. The counts alone cannot identify biological interruptions or fold-back reads.
- The [previous comparison](../RC6_results.md) describes two reads lost from the RC3 list after a phase change in RC4. RC4–RC6 identity does not reverse that limitation.

## Resource use and version scope

With 12 workers in compact mode, downstream processing took 1,031.337 s and the entire validation task took 1,064.511 s. Neither interval includes remapping or upstream candidate generation. The sampled process-tree RSS peaked at 6.29 GiB (2 s interval). Output storage peaked at 13.35 GiB (15 s interval) and ended at 6.70 GiB, including retained read links. Inputs, references and the saved core were outside the disk measurement. Brief peaks may have escaped sampling.

The v0.6.0 source retains the RC6 measurement engine. A 238-read chromosome 4 test used a reduced reference in a local harness. Compared with RC6, 15 of the 16 merged tables, all three retained input tables and all seven optional splice tables matched after decompression. The remaining table, `disease_panel.tsv`, changed only the `region_ja` header to `region` and the language of its labels. All other columns matched for all 80 intervals. A comparison against the previous full-mode v0.6.0 preparation also matched all 22 shard tables. This subset exercise did not repeat the full-library run. Full-library splice results are outside this comparison.

Report fingerprints change with source revisions. Keep earlier completed reports intact. Use a new output directory for this build and do not resume a partial run made with a different source fingerprint.

| Report version | Source fingerprint |
|---|---|
| 0.6.0rc6 | `2ec277619e42c7890a996d811e9a76ecc4cfa783a311320b7a07327aa68c1062` |
| 0.6.0 | `28f07da498eb618cf4e7a19ec7cc998ac95fa56e758bd4ebf9a5ef74511a6e48` |
