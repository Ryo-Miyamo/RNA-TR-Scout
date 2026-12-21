# RNA-TR-Scout v0.6.0rc1

This is an **unreleased research build**. The historical v0.5.0 release and its evidence are preserved. An RC1 run does not constitute evidence of disease, a DNA genotype or a validated biological expansion. An unobserved RNA locus cannot be called negative.

## Entry points

Use a Linux source checkout with Python 3.10 or later. The post-caller workflow itself needs only the standard library. The upstream tools, reference and catalog prerequisites in the main README still apply to new core runs.

```bash
export PYTHONPATH="$PWD/src"
python3 -B -m rnatr_scout version
python3 -B -m rnatr_scout measure-and-report \
  --fastq reads.fastq.gz --calls general_repeat_calls.tsv.gz \
  --projection read_target_projection.v0.3.3.tsv.gz \
  --alignment alignment_segments.tsv.gz \
  --fasta GRCh38.primary_assembly.genome.fa \
  --fai GRCh38.primary_assembly.genome.fa.fai \
  --jobs 4 --output-mode compact --out report
```

Use a new output path on a local filesystem with symbolic and hard links. The six input paths must refer to the same sample, run, shard and pinned reference. Projection and alignment tables must be gzip compressed. The caller table uses the v0.5.0 schema 0.4.2. Reads must be complete four-line records with unique identifiers. FASTQ and calls accept plain or gzip files. Do not join shard-local projections to sample-wide reads. The adapter verifies the exact GRCh38 GENCODE v50 primary assembly FASTA and FAI. A shard without eligible measurements currently stops. For direct screening alone use [scan-raw](scan_raw.md).

The command processes **one shard**. It runs the dev12fix1 measurement code in isolated subprocesses, checks links back to alignments, annotates multi-segment calls and compares displayed repeat spans to an independent FASTQ screen. This entry point is separate from the original upstream command. The 144-shard retrospective audit uses a sample-specific launcher outside this source tree. Its original alignment-triage metadata and historical checks are unavailable for a new direct scan. New rows use NOT_ASSESSED where applicable. The release workflow for starting a multi-shard analysis from a fresh FASTQ still needs full-scale validation.

## Interpreting the tables

Start with [the output guide](outputs/README.md). Consult [the decision guide](outputs/general.md), [the field dictionary](outputs/fields.tsv) and [the review flags](multisegment_review.md). Keep read-level tables private. Never add counts across catalogs, alternative metrics or inspection copies. The native measurement retains the pre-existing HTT profile. The new inspection criteria apply across loci. Original support, stricter attribution and additional reasons for review remain separate fields.

Both modes include the same scientific tables. The compact mode drops temporary working files after checks and keeps the read-level results, retry, end and audit tables. Full also keeps the post-caller measurement directory, logs and measurement manifest. Neither mode deletes upstream files. QC.json records inputs, code fingerprints of the measurement stage, per-file hashes, mode, comparison counts and original intermediate soft-clip statistics. Re-run with a new target if interrupted. There is no new resume command for the post-caller stage. The older core workflow has separate restart rules.

Earlier archived core calls retain the original representative choices, including choices made with older soft-clip fields. The CIGAR-based fixes in 11b and 11d3 apply to new upstream processing. A successful retrospective audit does not validate regenerated candidate selection or new end-to-end timing.

## Validation scope

- HTT, five data groups. Rebuilt multi-segment summaries for 7,127 events and compared 125 shared fields with the preceding audit. No differences were observed. The four original views retained all original fields. There were 54,375 native supports, 6,123 long-list rows and 13,653 disease rows. The 22 new inspection copies did not change support totals.
- A separate screen of 14,722 HTT reads found 2,646 maximal exact tracts of primitive periods 2–6 with at least 90 bases in complete units. Of these, 2,445 contained a matching flag and 201 had no such match. These counts are not genotyping accuracy estimates.
- In one HTT shard of 2,406 reads, a restricted chromosome 4 test reference and validation flank resources reproduced 20 measured tables after decompression. Starting from the same measured shard, the compact and full exports agreed on all 16 shared result tables. The pinned whole-genome input path was not rerun in this check.
- A five-part test of the reporting stage verified merged table order, preservation of the original rows, and rejection of a deliberately inconsistent expected count. This test redistributed the existing HTT rows and did not generate new independent samples.
- New full-scale results, the end-to-end clean installation, and performance on a fresh whole-genome run are pending. No release tag or public upload is implied.

## Development

Run `python3 -B -m unittest discover -s tests/unit` with the repository src on PYTHONPATH and the standard test dependencies, including pysam. The isolated measurement modules retain upstream resource notices in the _measure subdirectory. The panel_input.tsv file is a derivative of the frozen STRchive snapshot, with manual review flags and English labels added by RNA-TR-Scout. See [attribution and license](catalog_resources/third_party/STRchive_ATTRIBUTION_CC_BY_4.0.txt).
