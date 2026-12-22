# Changelog

This changelog summarizes the public RNA-TR-Scout release line. Detailed validation scope, exact evidence identities, and release-engineering records are retained under `docs/release/`, `metadata/ssot/`, and the linked Freeze/golden records.

## [0.6.1.dev10] — Validation build

- Accept a verified left-edge discrepancy or co-longest runs as one count per read and target. Preserve all tied positions. See the [rules and full ENCSR307SHM comparison](docs/VALIDATION_DEV10.md).
- Require every accepted tied run to lie within the same target alignment block for splice linkage. Retain compatibility with dev9 reports.
- Keep initial mapping, general caller scoring, primary intervals and structure estimates unchanged.

## [0.6.1.dev9] — Local validation build

- Append [caller purity, complete-motif coverage and gap identity](docs/VALIDATION_DEV9.md) to both measurement tables. Include bounds when optimal alignments differ.
- Remove the redundant final 0.55 caller purity test. Retain alignment scores, search windows, interruption logic and all dev8 acceptance and boundary rules.
- Support dev9 splice linking and offline structure replay. Preserve archived dev8 report support.

## [0.6.1.dev8] — Local validation build

- Append [one-base boundary review](docs/VALIDATION_DEV8.md) to both all-locus and panel structure summaries. Retain all original interval, count, quality and splice decisions.
- Distinguish alternative placements within the local flank edit limit from ties exceeding it. Preserve historical splice report support.

## [0.6.1.dev7] — Local validation build

- Append 12 [all-locus structure columns](docs/VALIDATION_DEV7.md) to the selected-motif table. Preserve the original 58 fields and all acceptance rules.
- Resolve transcript direction from registered targets and locally available exon annotations. Support an explicit GTF or BED12 input and include its fingerprint in report checks.
- Compute optimal copy limits with bounded memory for general intervals beyond the detailed alignment size limit. Keep the separate panel reports and historical splice input support.

## [0.6.1.dev6] — Local validation build

- Append [transcript-oriented structures, literal unit counts, residual lengths and optimal template copy limits](extras/repeat_structure/README.md) to the panel structure summary. Preserve all prior fields and the three detail tables.
- Keep dev5 selection and evidence rules. Retain dev5 report replay and splice input validation. Use a fresh directory for new reports.

## [0.6.1.dev5] — Local validation build

- Allow [independently verified runs](docs/VALIDATION_DEV5.md) after one-sided initial mapping for general and specified motifs, including boundary consensus. Preserve original sizing and all other review checks.
- Expose recovery totals in QC. Keep the dev4 measurement schema. Update splice linkage with version-specific evidence checks and retain support for historical reports.

## [0.6.1.dev4] — Local validation build

- Use one 20 bp short search per flank. Keep the standard 100/50 bp test where both flanks permit it.
- Include [count-only consensus](docs/VALIDATION_DEV4.md) in primary repeat counts by default. Preserve missing interval and structure fields. Keep optional diagnostics separate.
- Add acceptance fields, distinct consensus summaries and splice linkage checks. Use report schema `specified-motif-3` and a fresh output directory.

## [0.6.1.dev3] — Local validation build

- Add a [selected-motif report](docs/VALIDATION_DEV3.md) with bounded structures and repeat measurements for general and panel targets. Retain caller intervals and report diagnostic CIGAR extensions separately.
- Check both endpoints independently for context-limited searches. Preserve read censoring, ties, unresolved results and other holds. Use the verified specified class in splice linkage.
- Use report schema `specified-motif-2`. Summary fields for historical point and lower-bound strata now carry a `caller_` prefix. Start a fresh report directory.

## [0.6.1.dev2] — Local validation build

- Include [repeat structure](extras/repeat_structure/README.md) automatically for specified-motif measurements in both report modes. Collect sequence between the primary flanks while the original read is available.
- Record literal sequence blocks separately from periodic-model edits. Preserve alternative alignments and flag output truncated at 32 paths.
- Check IDs, coordinates, counts and all tied positions against primary measurements. Include the four structure files in resume checks. Keep dev1 report compatibility for separate replay and splice analysis.

## [0.6.1.dev1] — Local validation build

- Use [specified-motif measurements and QC decisions](docs/VALIDATION_20BP.md) in merged reports, summaries, newly generated splice tables and the output guide. Existing analysis files are left intact.
- Add optional `--review20` after projection. A candidate with several possible boundary pairs must agree on the longest uninterrupted repeat count and all tied positions. New candidates are kept separate from the primary tally.
- Include a repeatable 273-read HTT regression test with saved projections.

## [0.6.0] - 2026-12-22

- Add an [output guide](docs/outputs/README.md), [field dictionary](docs/outputs/index.md) and [offline HTML guide](docs/outputs/guide.html). Compared with the release candidates, the disease panel now uses the header `region` in place of `region_ja` and reports the annotations in English.
- Use the frozen RC6 measurement rules, with separate general and disease-specific decisions. See [validation on ENCSR307SHM](docs/release/VALIDATION_v0.6.0.md).
- Add a separate [splice analysis](extras/splice/README.md) for the 80-interval panel. This optional step reads completed reports and leaves their measurements unchanged.
- Retain compact and full report modes, direct FASTQ screening, and private read-level links. The original core-only workflow remains available.

## [0.6.0rc6] — Development history

- Apply the same read-level rules across loci. Use the reference rotation for pure whole-copy reference repeats and keep the catalog-independent screen separate.
- Build the comparison registry from all 80 disease intervals. Keep discordant nested units as competitors when the same-coordinate linked registration already matches the disease motif.
- Report technical support and additional read attribution separately. See [RC6 notes](docs/RC6_results.md) for the limits of the paired evaluation, including phase-dependent screening.

## [0.6.0rc3] — Development history

- Restore memory-bounded merged-package verification for large runs while retaining the frozen per-shard validator. Check all five sets of identifiers across partitions.
- Bind each merged input stream to its recorded digest and verify the ordered union again on resume. Record the validation method.
- Keep the RC2 scientific measurement code and report layout.

## [0.6.0rc2] — Development history

- Add optional reporting to the public run workflow and allow reporting from an existing validated sharded core. Preserve the original core output by default.
- Reconcile disjoint read sets, locus summaries, exact repeat screens and multi-segment review across shards.
- Keep a private, checksum-verified copy of every shard's measurements, target projections and all alignment rows in compact and full reports.
- Bind resumable reporting checkpoints to the source, reference, input files and mode. Check completed reports before reuse.

## [0.6.0rc1] — Development history

- Add one-shard measurement and reporting, separately reconciling native and disease profiles, point values and lower bounds.
- Append multi-segment caution indicators, preserve measured support decisions and make inspection copies identifiable.
- Retain unlisted exact 2–6 nt tracts in a separate screen. Reconcile against displayed 30–44-copy dimers as well as displayed tracts of at least 90 bp.
- Derive soft-clip coordinates from the CIGAR in the assignment and projection scripts. Previously archived selections remain unchanged.
- See [RC1](docs/RC1.md) for the limited test scope. Existing release records below still apply only to their stated versions.

## [0.5.0] - 2026-08-17

### Added

- Source-checkout setup and verification for the validated Linux x86-64 environment.
- Public `rnatr-scout run`, `map`, `resources-status`, and `system-info` workflows.
- Automatic checksum-verified GENCODE v50 reference bootstrap and compact GRCh38 repeat-catalog installation.
- CPU/RAM/tmp/free-space detection and conservative automatic Core resource planning.
- Restart/resume and completed-run second-resume no-op behavior.
- User, developer, and development-history navigation.
- BSD-3-Clause software license, `CITATION.cff`, third-party notices, and an explicit Linux-64 conda lock.

### Validated release scope

- Oxford Nanopore cDNA long-read RNA sequencing.
- GRCh38 / GENCODE v50.
- Linux x86-64.
- FASTQ-to-final and compatible mapped-BAM plus source-FASTQ workflows.
- Exact frozen five-table scientific parity on the validated fixtures, including independent second-host validation within the documented scope.

### Important scope limits

- RNA non-observation is not genomic absence.
- The current automatic caller does not completely measure every complex or sequence-variable repeat architecture.
- ONT direct RNA, PacBio Iso-Seq, PacBio Kinnex, and non-x86-64 systems are not yet standard validated profiles.
- Full-scale peak disk usage and a lower empirical full-scale CPU/RAM minimum remain unmeasured.
- Annotated Git tag, GitHub Release, public source assets, SHA-256 checksums, license, and citation binding were verified in the Stage16AR final release record.
