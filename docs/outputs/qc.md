# Finding and checking the output files

[Read the guide](README.md) · [Column dictionary](index.md)

## Choose the correct directory

| Location | Contents |
|---|---|
| `final/` | Five upstream tables covering original candidates, measurement attempts, repeat segments and interruptions. |
| `report/` | Sixteen standard tables combining all shards. They report general and disease-specific decisions, direct FASTQ screening and review results. |
| `report/read_links/shard_NNN/` | Three tables per shard retained in both modes. These link reads, candidates and alignments. |
| `report/measurements/shard_NNN/` | Twenty-two additional tables per shard in `full` mode. These include intermediate results and tables produced before final checks. |
| `splice/` | A placeholder for the optional splice output directory. It contains seven tables and an HTML report. |

`shard_NNN` represents a directory such as `shard_000`. The three tables in `read_links` remain available in `compact` mode. In `full` mode, avoid adding values from a shard to the merged table with the same name. For example, `report/locus_summary.tsv` has 52 columns and combines the final results. Its counterpart inside each shard under `measurements` has 45 columns and summarizes an intermediate stage of the general analysis. When compressed and uncompressed copies coexist, read only one copy.

## Trace the decision for read A

1. Record `run_id`, `sample_id`, `read_id` and `evidence_id` from the long-repeat list. A single read can have multiple candidates. Joining on `read_id` alone can mix registrations.
2. Match these four columns in `disease_measurements.tsv.gz`, `review_candidates.tsv.gz` and the shard's `flanks_LOCAL_ONLY.tsv.gz`. For read A, `short_wide_start` and `short_narrow_start` are both 9638. Both corresponding end coordinates are 9770.
3. Within the same shard, match the first three IDs and `projection_id` in `read_target_projection.v0.3.3.tsv.gz`. Then match the same three IDs and join `best_alignment_id` to `alignment_id` in `alignment_segments.tsv.gz`. Inspect the CIGAR string of the selected alignment.
4. To see all alignments for the read, select every row matching the same three IDs in `alignment_segments.tsv.gz`. Three alignments of one read still represent one read.

## Check QC.json and table headers

- Verify that `complete` is `true`. Check `version`, `source`, `output_mode` and `shards` for software version, provenance, storage mode and shard count. A `.partial` directory holds work in progress.
- `views.reads` counts input reads and `views.eligible` counts general candidate rows. Reconcile the general support and review tables using `supported + review - review_copies + suppressed = eligible`. The `review_copies` count covers rows listed twice for inspection. The `suppressed` count covers rows omitted as separate entries, for example because of duplication.
- `loci` summarizes loci and `raw` summarizes direct FASTQ screening. The `files` section records merged output sizes and digests. The `read_links_sha256` field identifies the retained table index. The `full_manifests` field records shard manifest digests in full mode. The fields `original_fields_verified` and `support_changed` refer to preservation of original columns and support decisions during the additional review step. They do not compare software versions.
- The optional splice output has its own `QC.json`. Match `upstream_version` and `upstream_code` to the main report's `version` and `source.code`. The `pairs` section counts read–interval pairs, `events` counts junction observations and `distinct_reads` counts unique reads. A single read can carry several warning flags.

From the source root, run the following command for an existing report. It checks column names, order and shard structure, including whether a `shard` column is expected for the observed shard count. Row values and measurement accuracy are outside its scope. Supply the actual directory path if you usually access it through a symbolic link.

```bash
python3 -I -B docs/outputs/check_headers.py --report rnatr_SAMPLE01/report
```

Optionally add `--final rnatr_SAMPLE01/final` and `--splice splice_results` for existing outputs. Keep input data, tables containing read identifiers and personal analysis paths out of Git. Preserve the source FASTQ, BAM, references and working directory for future verification.

## Reading earlier reports

The English release calls the annotation column in `disease_panel.tsv` `region`. Older builds used `region_ja`. Update scripts that select this column or match its labels. The header checker here expects the English release schema. Keep earlier reports and their QC records intact. Start a separate output directory if running another build.
