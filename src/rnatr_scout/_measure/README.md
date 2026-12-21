# Single-shard repeat measurements

`adapter.py` takes v0.5.0-format calls from one shard, places flanks, applies the catalog-rc6 measurement rules and runs supplementary checks, including splice-aware retries. It lists long repeats without remapping or rebuilding the original calls. Multi-segment review, direct FASTQ comparison and the merge across shards happen later.

## Required inputs

- Use the complete directory on Linux with Python 3.10 or newer. The adapter works offline.
- Supply matching files from one sample, run and shard. Use the original FASTQ and `general_repeat_calls` (schema 0.4.2), each plain or gzip-compressed with extension `.gz`. Supply compressed `read_target_projection.v0.3.3` and `alignment_segments` tables. All four files must cover the same partition.
- Use the original uncompressed GENCODE v50 GRCh38 primary assembly FASTA and its FAI. Their bytes must match `FA_SHA` and `FAI_SHA` in `catalog/disease_arms.py`.
- An empty eligible set stops this adapter. A missing result cannot establish absence of a repeat.

## Example from this directory

```sh
python3 -I -B adapter.py \
  --fastq reads.fastq.gz --calls general_repeat_calls.tsv.gz \
  --projection read_target_projection.v0.3.3.tsv.gz \
  --alignment alignment_segments.tsv.gz \
  --fasta GRCh38.primary_assembly.genome.fa \
  --fai GRCh38.primary_assembly.genome.fa.fai \
  --dest measured_one_shard --jobs 4
```

Python callers can use `adapter.build(fastq, calls, projection, alignment, fasta, fai, dest, jobs=1)`. The adapter only reads the specified inputs and needs a new destination.

## Outputs

- `measurement.json` records SHA-256 digests, counts and checks. Runtime and memory usage vary.
- `assignment` in `base.json` includes checks for negative legacy soft clips. This step uses the CIGAR string to reconstruct blocks. It preserves earlier representative alignment choices.
- The shard-level `locus_summary.tsv` summarizes the general measurement. The merged report separates general and disease-specific metrics. See [catalog rules](../../../docs/RC6.md).
- `long_repeats.tsv` lists runs with at least two complete units and either at least 30 copies or at least 90 bp. Inspect the evidence before assigning a locus.
- Keep read identifiers private. Catalog attribution and terms are in `catalog/notices` and `core7/resources`.
