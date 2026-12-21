# Complete-unit measurements

The `complete-units` command writes a separate table of exact runs from existing core calls and FASTQ reads. It leaves the core tables unchanged.

```bash
PYTHONPATH=src python -m rnatr_scout complete-units --calls RUN/final/general_repeat_calls.tsv.gz --fastq INPUT.fastq.gz --out NEW_FOLDER
```

## Selecting targets

Starting in 0.6.0rc4, an invocation without `--profiles` measures all eligible simple and interrupted single-motif calls. Older development builds selected one predefined target by default. The new default can therefore produce more rows. This change affects the standalone command. The main reporting workflow uses its own catalog settings.

| Options | Targets | Reading phase |
|---|---|---|
| None or `--all` | All eligible calls | Caller rotation |
| `--profiles units.tsv` | Listed targets only | Supplied unit |
| `--profiles units.tsv --all` | All eligible calls | Supplied unit for listed targets, caller rotation for other targets |

For a targeted run, write a tab-separated file with header `target_region_id` and `unit`. Give one primitive motif in reference-forward orientation per target. The script takes the reverse complement for a reverse-strand read. The motif must match the caller's canonical motif family. An explicitly requested incompatible unit is skipped and the summary counts the exclusion. Each row records its `unit_basis` as `USER_UNIT` or `CALLER_ROTATION`. The latter is an exploratory reading phase.

```text
target_region_id	unit
example_locus_1	CAG
example_locus_2	AAGGG
```

Replace example target identifiers with the IDs in the source calls. The command checks the source manifest and file digests. Use `--unbound` for a research extract missing its manifest. It cannot override a mismatched manifest.

## Output

Every output row retains the core identifiers, `sizing_status` and the original positions. Legacy `flank_status` is always `NOT_REQUESTED` and the other legacy `flank_*` fields are missing (`.`). The standalone measurement does not use fixed marker sequences. Use the regular `report` command for the common flanking-sequence checks.

All positions are zero-based, half-open coordinates on the original read. The initial candidate fields (`inner_runs`, `inner_units`) report complete units after continuation at reached limits, including active segmentation limits for interrupted events. Continuation follows the same phase until the first disagreement. The secondary screen (`screen_runs`, `screen_units`) searches the wider candidate window only for interrupted single-motif calls and may find a nearby unrelated tract. Both searches retain all co-longest intervals, encoded as start-end with semicolons between distinct maxima and a dot when absent.

For each search space, the software also selects the longest runs among tracts sharing at least one base with the projection. These fields are `inner_projected_runs` and `inner_projected_units` for the initial candidate and `projected_runs` and `projected_units` for the secondary screen. Overlapping tracts retain their full lengths. Zero in `projected_units` means no complete run met this overlap criterion. It does not imply a zero-length allele.

Position flags distinguish `AGREE`, `NO_COMPLETE_UNIT`, `LONGEST_OUTSIDE_PRIOR`, `TIE_ACROSS_PRIOR`, `MULTIPLE_BEST`, and `NO_UNIT_TOUCHES_PRIOR`. The last four are flagged for review. The `inner_position_flag` and `position_flag` columns describe the two search spaces separately. The `needs_position_review` field describes the screen. This command does not change the underlying core calls or infer genotype. Agreement alone cannot establish locus assignment.
