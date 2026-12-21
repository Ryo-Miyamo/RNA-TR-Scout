# Changelog

This changelog summarizes the public RNA-TR-Scout release line. Detailed validation scope, exact evidence identities, and release-engineering records are retained under `docs/release/`, `metadata/ssot/`, and the linked Freeze/golden records.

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
