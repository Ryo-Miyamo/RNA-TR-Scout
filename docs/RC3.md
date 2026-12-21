# RNA-TR-Scout v0.6.0rc3

RC3 changes how large merged core tables are validated. The [RC2 reporting commands](RC2.md#start-from-bam-and-the-source-fastq), measurement rules and [read retention](retention.md) are unchanged. Use a new core directory for a different release candidate. An existing RC2 run can be inspected separately.

## How to read long repeats

See the [65 columns in file order](long_repeats_fields.tsv) and [locus summaries](outputs/loci.md).

- Check `flag_source` and `flag_evidence` alongside `flag_n`. A displayed primary general gap with `count_once=1` or primary disease gap with `disease_count_once=1` receives `SUPPORTED_CALL`. A longer retry can appear without that support.
- `SHORT_SUPPORT` uses 25- and 20-base flanks after the standard 100- and 50-base pair failed to yield a stable result. All other support criteria still apply. The 20- and 18-base retry provides supplementary evidence.
- A 132-base CTG run overlapping a 57-base projection can still count as 44 copies. `AGREE` means that the wider search picked that same unique run. It cannot establish support on its own.
- Read `measurement_class` alongside the end checks and support flags. A missing value (`.`) differs from zero.

## Validation and resume

The original global validator materializes large tables in memory. This presents an avoidable risk when the core output contains tens of millions of candidates. For more than 100,000 primary reads across all partitions the core now invokes the previously evaluated Stage15B checks for the merged package. Smaller runs retain the earlier global validator. This threshold selects a validation algorithm only.

1. Preserve disjoint read partitions. Validate each complete unit with the pinned v0.4.2 package validator. Core tables must precede locus aggregation.
2. Merge the five tables in their specified key order. Reject duplicate merge keys and verify each shard stream against its recorded SHA-256. Match the hashes and counts of the merged streams to the package manifest.
3. Use external sorting to confirm that the five primary identifiers are unique across all units. Check row totals, file sizes, raw hashes and agreement of the compressed and plain content.
4. On resume with a published package, revalidate the units and reconstruct the ordered digest of their union. Refuse a package that differs from this union even when its own manifest is internally consistent.

The validation method is recorded in `final/validation_summary.tsv`. The bounded method relies on GNU sort, awk, uniq and wc on Linux. Provide sufficient disk space for external sorting. Peak memory still depends on the largest shard. A manually selected single large shard can exhaust memory during per-unit checks. The default resource planner increases the shard count with input size.

## Evidence at candidate preparation

- RC2 fresh BAM and FASTQ replay of 100,000 ENCSR307SHM reads on 12 shards matched all five uncompressed core table digests and all 64 tracked reporting counters. No negative terminal soft clips or missing or discordant CIGAR-derived clip lengths were observed in the check of 181,223 mapped alignments. The historical summary had 44,708 negative right clips.
- The archived 144-shard handoff verified 434 data files at the byte level. It did not repeat the row audit of all 5,312,696 reads.
- RC3 passed a small forced bounded run and restart on 120 HTT-associated reads in three shards. This test lowered the routing threshold and redirected the GNU time executable in an isolated checkout. A separate 1,000-read HTT result passed validation with the bounded method. Duplicate IDs across shards, altered input streams and an inconsistent merged artifact were rejected in tests.
- A fresh 5,312,696-read replay is pending. No speed, peak memory or sensitivity claim follows from the small tests. Reprocessing the existing alignments does not test remapping.
