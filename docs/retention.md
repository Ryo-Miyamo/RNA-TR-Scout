# Retaining read-level measurements and alignments

Each shard directory holds independent, byte-identical copies of three compressed tables for later splice analysis. The copies retain all rows regardless of support or alignment class. They include read identifiers. Keep the files in access-controlled storage.

| File | Retained information |
|---|---|
| `flanks_LOCAL_ONLY.tsv.gz` | General read-level candidates, including unresolved observations, both flanks, repeat positions and the distinction between point estimates and lower bounds |
| `read_target_projection.v0.3.3.tsv.gz` | Projected intervals, targets, selected alignment IDs and read lengths, including projections excluded from measurement |
| `alignment_segments.tsv.gz` | Primary, secondary, supplementary and unmapped records, including CIGAR, reference coordinates, SAM flags and MAPQ, regardless of SEQ availability |
| `manifest.json` | Shard index, join keys, compressed byte counts, SHA-256 digests for files and column headers, and optional audit counts |

## Join the tables

Within the same run and shard, use `run_id`, `sample_id` and `read_id` as the common key.

1. Add `evidence_id` to distinguish general measurement candidates. The same four columns link to `specified_motif_measurements.tsv.gz`. Keep the general count (`run_units`) separate from the longest uninterrupted repeat count for the specified motif (`specified_repeat_count`).
2. Add `projection_id` to the common key to join measurements to projections. Each measurement row has one matching projection.
3. Match the common key and join `best_alignment_id` in the projection table to `alignment_id` in the alignment table. Several projections can point to the same alignment.
4. To inspect all alignments for one read, select the common key and distinguish records by `alignment_id`. Count each measurement only once. Secondary and supplementary records belong to the same read.

Genomic and read coordinates are zero-based and exclude the right endpoint. A CIGAR `N` skips reference sequence. A `D` indicates a deletion. For reverse alignments, hard clipping or secondary records without SEQ, check the orientation against the original read length and CIGAR. Never derive coordinates directly from negative soft-clip lengths in legacy tables.

The alignment table omits the original read sequence. Retain the FASTQ, BAM, reference genome and gene annotation separately for sequence review. Calling exon skips or assessing unusual splice patterns requires an additional analysis.

## Verify a retained shard

`retention.retain` creates a new directory and compares source and retained file digests. It checks the three input records against `measurement.json` when available and records `NO_MEASUREMENT_MANIFEST` otherwise. The default verification compares compressed files and column names. To check individual rows, run the following in the analysis environment.

```python
from pathlib import Path
from rnatr_scout.retention import verify

report = verify(Path("report/read_links/shard_000"), audit=True)
print(report["audit"])
```

The audit reads every row of one shard and checks for duplicate measurements, valid projection and alignment links, strand, alignment class and MAPQ. It returns aggregate counts and leaves the stored files unchanged.
