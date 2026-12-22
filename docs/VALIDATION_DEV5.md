# RNA-TR-Scout 0.6.1.dev5

## Verified runs after one-sided mapping

Long insertions may lead a mapper to align too few bases on one side of the reference repeat. For the projection settings used here, each side needs 30 aligned bases in a reference window of up to 100 bp. This check is distinct from the subsequent direct search for the two flanking sequences in the original read.

Dev5 allows `LOWER_BOUND_LEFT_CENSORED` and `LOWER_BOUND_RIGHT_CENSORED` observations to qualify for the longest uninterrupted count after a successful recheck. The upstream status, projection, approximate length, caller fields and core results are preserved. No extra flag is needed. Generate a fresh report in compact or full mode. The table schema remains `specified-motif-3`.

The existing tests for motif, quality, position, strand, projection, competing measurements and alignment block coverage continue to apply. An initially one-sided observation needs a sufficient block with no terminal retry and at least 20 readable A/C/G/T bases immediately outside each end of the candidate interval. The standard 100/50 bp check and the 20 bp placement retain their edit-distance rules. A 20 bp arm can tolerate up to two edits at its best placement. Both ends of the maximal run must be observable, including an adjacent complete unit of readable sequence on each side to test continuation. The run overlaps the projection and the interval lies within the aligned block. Unknown, low-confidence and bilaterally censored calls remain excluded.

| Output | Interpretation |
| --- | --- |
| `accepted_count_once=1` | Include the count once per target, motif and catalog. |
| `count_status=POINT` | Accepted with a measured interval and a unique maximum. |
| `count_status=COUNT_ONLY` | Multiple possible boundary pairs, all supporting the same count and set of positions. Context and block checks cover the union of all possibilities. Gap and structure stay missing. |
| `sizing_status` | Initial sizing evidence. A one-sided label plus an accepted count identifies a rescue. |
| `QC.json` → `bounded_measurements` | `recovered_points` and `recovered_count_only` are subsets of the accepted total. |
| `HELD` or `UNRESOLVED` | Exclude. See `reason` and `consensus_check` for details. |

Use `report/repeat_measurements.tsv.gz` to inspect results. The primary fields are `accepted_count` and `accepted_runs`. A point estimate of the longest uninterrupted run does not establish an exact length for the entire approximate caller tract, the full allele or an underlying DNA genotype. Adjacent blocks can complicate assignment of a designated repeat. Linkers and indels can shift interval ends even when the longest run is correct. For splice analysis use the bundled module and check `analysis_n` and `pass_joint`.

## Local checks

Use `python3 -B validation/boundaries/verify_htt.py REPORT` on the packaged 273-read replay. The separate 1,652-read test models short flanks, interrupted tracts, truncations, local indels and adjacent repeat blocks in both orientations. The two orientations of a given design are dependent. The distribution includes the scoring rules, raw synthetic sequences and selected-motif outputs.

For matching single-target HTT reports generated from the same input, use the supplied local reference with the original four-line FASTQ files. Each HTT read name must be unique across the inputs.

```bash
python3 -B validation/boundaries/compare_htt.py REPORT_DEV4 REPORT_DEV5 ../replay/data/chr4_HTT.fa READS.fastq.gz
```

The script independently scans both orientations for the appropriate motif without a projection window, compares all maximal-run coordinates and checks alternative exact markers when available. It emits aggregate counts only. A whole-read match checks sequence arithmetic. The 14 bp markers overlap the production arms. The additional 12 bp markers lie entirely outside the immediate 20 bp arms and are locally unique. All three methods share the same RNA read sequence. None supplies independent biological truth.
