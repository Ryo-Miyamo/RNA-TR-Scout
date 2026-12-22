# Reading the 0.6.1.dev3 validation report

> Historical build. [Dev4](VALIDATION_DEV4.md) enables short 20 bp flanks and consensus counting by default. The optional table remains diagnostic.

Start with **report/repeat_measurements.tsv.gz**. Each eligible read and catalog candidate keeps its run, sample, read and evidence IDs. A read can map to more than one candidate. Keep the catalog and target ID when grouping. The report is for research on observed sequences.

## Which measurement to use

1. Select the motif. A registered primary target uses the specified reference motif and the existing alternate-locus and competition checks. An unregistered target uses the general motif. Registered alternate intervals stay visible for comparison and cannot add a second point. A degenerate specified motif has no count.
2. Inspect the primary flank interval. The paired reference flanks are 100 and 50 bases per side or 25 and 20 bases per side. A confirmed point requires matching boundaries for every successful pair. Both flanks must be placed on the read. The mapper projection guides the search and may be shorter than an expanded repeat.
3. Within this interval, read `longest_exact` for the longest uninterrupted count and `main_copies` for the total over nonoverlapping blocks. `runs` retains all longest positions. `position_status=MULTIPLE` retains a numerical observation with every tied position for review. `gap_bp` includes interruptions. Its value can change even when the count does not.
4. Use `point_count_once=1` for the selected point distribution. `result=POINT` requires an existing QC pass, a single supported run of at least two units, unchanged count and positions upon checking the ends, unambiguous sequence on both sides, mutually consistent placements and valid primary alignment geometry covering the whole gap in one aligned block. The original sizing flag must be EXACT_SPAN or CONTEXT_LIMITED_LOWER_BOUND. A read-end censor, a terminal recheck, competing assignments, or an unresolved interval cannot be promoted. General duplicate candidates for the same read, target and oriented motif are held. The specified branch requires SUPPORTED_OBSERVED and successful replay of the reference-arm placements.
5. For other rows, inspect `result`, `reason`, `std_pair_status` and `short_pair_status` together. HELD can include a measured value. UNRESOLVED can include a diagnostic boundary suggestion. A dot indicates unavailable information. Zero copies in a measured interval is a numerical result.

## Caller interval and bounded sequence

The search engine and its raw calls stay reproducible. The reporting stage uses the original FASTQ sequence inside the paired flanks, independently of the original tract's alignment score. Original sizing and tract endpoints remain in the same row for audit. The signed left and right extras compare the original caller interval to the observed gap in raw read order. A positive value indicates extra bases. A negative value indicates an early stop. An original lower bound on the search interval does not establish a minimum copy count for the selected motif.

Raw coordinates are zero-based and half-open. Displayed structures and motif names use reference-forward orientation. The observed structure comes directly from the gap sequence. The mismatch and indel totals describe a minimum-edit fit to whole copies of the motif. Different optimal explanations may be equally good. Only shared totals are shown, and counts are omitted if more than 32 paths exist. General measurements skip the edit model when gap length multiplied by motif width exceeds 200,000. The observed structure and exact count are retained. The four detailed structure tables remain available for specified motifs.

## Boundary candidates

For unresolved rows with no primary interval, inspect `extension_status`. Where possible, reconstruct the projected span from the alignment and examine insertions one to three reference bases outside either endpoint. The insertion length limits the proposed extension. Require at least three consecutive motif units covering the added sequence, including a possible unit crossing the boundary, and two more complete units directly inside the projection. The alignment must pass the diagnostic checks, including local geometry, mapping quality, absence of clipping and nearby deletions or splice edges. `CONTINUES_BEYOND_LIMIT` indicates another matching unit past this limit.

Only CANDIDATE supplies proposed read coordinates. `extension_count_once` is always zero. A candidate does not replace the gap, supply an internal structure, change the QC tier, or enter the splice analysis. The optional `--review20` table is independent. Its rows may overlap these candidates.

## Summary and splice tables

In `locus_summary.tsv` and `specified_motif_panel.tsv`, use `bounded_point`, `bounded_point_median` and `bounded_point_max`. A dot on a nonselected metric prevents counting the same result in both branches. Historical summary fields containing point or lower_bound now carry the `caller_` prefix. They still partition the original QC passes by the upstream sizing label. A zero in caller_point can coexist with many verified bounded observations.

In `specified_motif_measurements.tsv.gz`, `specified_class` and `specified_basis` are the selected decision and its evidence. The original `measurement_class` remains an audit field in existing tables. The splice module consumes the verified specified class for dev3. Its independent alignment, transcript and junction filters remain in force. An eligible count alone does not demonstrate a splice junction. Legacy dev1 and dev2 reports follow their original rules.

## Scope

Generate a new report from the original retained core files or a new run. Old reports and the raw general caller tables are unchanged. The additional summary covers all eligible general and panel candidates. The splice module still uses the registered panel. Do not add primary, alternate, retry, review and diagnostic counts. Full-cohort runtime and disk use have not been measured for this validation build.
