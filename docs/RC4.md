# v0.6.0rc4 · Common repeat measurement rules across loci

This prerelease build regenerates measurement tables from existing upstream calls, projections, alignments, FASTQ reads and reference sequences. The upstream workflow and catalog coordinates are unchanged from RC3.

## Three changes

1. **Paired flanks.** The software retrieves left and right flanks from the reference at every locus. It evaluates standard flanks at 100 and 50 bp and short flanks at 25 and 20 bp. Additional searches retain separate evidence labels. RC4 retired the fixed pair of 14 bp sequences specific to HTT from measurement, support vetoes and long-repeat listing. The previous method remains available for tests and external comparisons only. The retained `marker14` and `htt_cag` fields preserve table compatibility and have no role in decisions.
2. **Starting phase for general counts.** When the reference interval consists of at least two uninterrupted whole copies of the same unit, the software aligns the phase to the beginning of the registered interval. Only cyclic rotations of the original motif qualify. For example, a reference sequence of CAGCAGCAG and an upstream motif of AGC give CAG as the counting unit, or its reverse complement CTG on the reverse alignment. Partial copies, interruptions or a different unit preserve the original phase. The reference length sets no upper limit on the measured count. The `unit_basis` field records `REFERENCE_ROTATION` for reference-based rotation and `CALLER_ROTATION` for the original phase. Without a reference or explicit override, the standalone `complete-units` command uses the original unit.
3. **Cross-catalog comparisons.** The software reads a common `catalog_pairs.tsv` file and checks the assembly, entry IDs, coordinates and containment relationships. The rules cover identical intervals and containment in either direction. After orienting the disease-specific unit to the read, the software compares counts and all tied longest-run positions both within the interval and after extension. Nine loci had audited comparison entries in RC4. Coordinate overlap alone cannot establish equivalence. General measurements can proceed without a disease entry.

## Reading the results

Use `count_once` for general counts and `disease_count_once` for disease-specific counts. The latter depend on the registered measurement target and checks of competing observations and boundaries. The long-repeat list may include candidates under review or with unresolved measurements. Interpret `flag_n` using its unit, positions and evidence in `flag_read_unit`, `flag_runs` and `flag_evidence`. For example, a general count of AGC copies can differ from a disease-specific count of consecutive CAG copies. See the [column definitions](long_repeats_fields.tsv).

## Validation scope

Using the same inputs as RC3, we compared downstream measurements for 7,073 reads across five chromosome 4 groups related to HTT and a stratified subset of 1,284 HG002 reads. The HTT tests used chromosome 4 and the HG002 tests used saved reference fragments. Changing the motif phase can also change decisions for neighboring candidates on the same read. These tests do not establish upstream sensitivity, correct locus assignment or repeat-length accuracy against independent measurements. The full RC4 comparison of 5,312,696 reads was a separate step.

The RC4 measurement engine is `uniform-rc4`. Keep earlier measurement files separate from RC4 shards. Remeasure in a new output directory and retain completed RC3 tables for comparison.
