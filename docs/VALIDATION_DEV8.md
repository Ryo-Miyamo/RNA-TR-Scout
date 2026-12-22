# Inspecting one-base boundary ambiguity in 0.6.1.dev8

An accepted repeat count can have an uncertain sequence boundary. Inspect `structure_review` in `report/repeat_measurements.tsv.gz` for every target, or in `report/structure/read_structure.tsv` for panel rows. The flag is independent of `count_status`. It leaves the original gap, observed sequence, model edits, positions, accepted count and splice linkage intact. A held row remains held.

## Scope of the check

For a measured gap with a model edit distance, move one end at a time by a single base in either direction. Use the original motif phase. Consider a nonempty alternative consisting of whole units with substitutions allowed, requiring no insertion or deletion and costing exactly one fewer edit than the original gap. One changed base can lower the minimum distance to the set of perfect templates by at most one. Therefore this ungapped explanation is optimal, including when the original has many equivalent edit paths.

The score is the sum of the distances of the left 20 bp reference flank, the gap and the right 20 bp reference flank. The reference flanks stay fixed. Each flank is scored against the best sequence ending at its proposed boundary with free outer overhang. The ordinary short-flank limit is two edits per flank. This local comparison uses 20 bp even if longer flanks contributed to the original call. It does not rerun global placement, competition, alignment geometry or endpoint support for the alternative.

| structure_review | Meaning |
| --- | --- |
| BOUNDARY_1BP | The alternative costs no more overall, and both placements meet both local flank edit limits. |
| SCORE_ONLY_1BP | The same score test passes, but a flank exceeds two edits at one or both placements. |
| NO_FLAG | No qualifying alternative under this focused test. |
| NOT_ASSESSED | Required evidence was unavailable, for example no model distance, unusable local sequence, missing reference arms or a replay from an older report. |
| . | No measured gap, including COUNT_ONLY. |

`boundary_shift` is LEFT_IN, RIGHT_IN, LEFT_OUT or RIGHT_OUT in forward reference orientation. IN shortens the gap and OUT expands it. `flank_edits_before` and `flank_edits_after` describe the moved side. `total_edits_before` and `total_edits_after` include both flanks and the gap. If more than one end qualifies, lists follow the displayed shift order. In-limit alternatives take precedence. The `structure_review` object in QC.json tallies measured rows across all statuses, including held rows.

A one-base move can increase the best flank edit distance by at most one. Once the gap cost falls by one, the total will necessarily tie or improve. Thus a tie alone cannot identify the source of the extra base. A zero in `flank_edits_before` means that the moved flank matched perfectly in the reported placement. Inspect the observed sequence and the two costs before interpreting a model event. An alternative may change the uninterrupted count, especially for a held measurement. This screen does not cover multi-base shifts, cases requiring residual indels or all forms of uncertainty.

## Verification

- For HTT with 19 CAGs, the original 297M projection was held fixed. Among 870 single- or double-substitution designs in one of the nearest ten flanking bases on each side, all seven accepted 58 bp intervals were flagged and none of the 613 accepted 57 bp intervals were flagged. The clean control was separate and unflagged. Five 56 bp intervals were flagged and remained held. All 752 accepted counts and positions matched the design, including 132 count-only rescues.
- With fixed, known gap positions, all eight genuine terminal single-base insertion designs also triggered a warning. One of the two terminal deletions did. Four internal insertions, one internal deletion and the clean sequence did not. Reverse-complement checks matched. These are controls for the diagnostic, not estimates of sensitivity or specificity in real reads.
- Among 2,122 previously selected HTT cDNA reads, 23 of 1,467 accepted intervals had an in-limit alternative and seven had only an over-limit alternative. Another ten and three respectively occurred among 231 held intervals. The 48 count-only and 376 unresolved reads received no structural annotation. All pre-existing measurement fields were unchanged.
- Among 36 terminal single-base patterns previously selected from 7,825 historical HTT rows, all combined scores tied at the archived coordinates. The alternative met the local edit limits for 31 and exceeded them for five. The two cohorts overlap. These observations do not establish an error rate.

Use a fresh report output directory. Offline structure replay preserves the recorded diagnostic on dev8 reports. For earlier versions run the full report stage to evaluate the flag.
