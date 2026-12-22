# Trace a repeat count back to the core evidence

[Read the guide](README.md) · [Column dictionary](index.md)

Start in `report/` to interpret a repeat count. Use the five tables in `final/` to trace the candidate to its original sequence and see how the core caller measured it. If the same table is available as both a plain TSV and a gzip file, use one copy. Combining the two will double the counts.

## Follow one read through the five tables

The IDs and coordinates below are illustrative. Join rows within the same run and sample.

| Question | Table | What to look up |
|---|---|---|
| Which targets were candidates for read R001? | `read_evidence.tsv` | Filter on `read_id=R001`. Select the target of interest and record its `evidence_id`, here EV01. |
| Which measurements did the core caller try? | `general_repeat_calls.tsv` | Inspect all rows for EV01. Match `best_caller_record_id=C01` from the evidence table to `caller_record_id=C01` here. |
| What interval did the caller identify? | `repeat_events.tsv` | Match `best_repeat_event_id=E01` to `repeat_event_id=E01`. Filter on EV01 to see any additional events. |
| How many segments make up the event? | `repeat_segments.tsv` | Read every row for E01 in `segment_index` order. The `PRIMARY` row describes only the main segment. |
| Which bases interrupt the repeat? | `repeat_interruptions.tsv` | Find E01, then match the left and right segment indices to `segment_index` in the preceding table. The interruption table leaves `repeat_call_id` unset. |

### Example of an interrupted repeat

Suppose the core caller groups the following sequence into one event. The original read contains five CAG copies at `[500, 515)`, TTTT at `[515, 519)` and four CAG copies at `[519, 531)`. Coordinates start at zero and exclude the end position.

| Measurement | Value | Calculation |
|---|---:|---|
| Event span | 31 bp | 531 − 500. If both ends are resolved, `exact_repeat_bp` also reports 31. |
| Total length of the repeat segments | 27 bp | 15 + 12 |
| Interruption | 4 bp | TTTT counts as a single interruption. |
| Longest uninterrupted CAG run | 5 copies | The longer of the two runs contains five copies. |

With no insertions or deletions inside either segment, the model counts nine copies across the two segments. Only five occur consecutively. For an unusually long event span, also check `report/multisegment_review.tsv.gz`.

## How the core caller classifies and selects results

- **A completed call.** `integration_status=CALLED` means the caller returned a result. To receive `call_status=PASS`, the total motif path length across segments must be at least three times the primary motif length. In dev9 the positive alignment score already implies purity above 0.60. Purity excludes interruptions between segments, so a long interruption can coexist with high purity. Check the quality assessment separately in the report.
- **A bounded interval.** A passing call with `SPAN` coverage receives `EXACT_SPAN` when neither end is limited by the search window. The caller treats an end as close to the window edge if the distance is at most 3 bp or twice the primary motif length, whichever is greater. For CAG the threshold is 6 bp. Incomplete coverage or proximity to a projection window edge can leave a passing call with only a lower bound.
- **Competing calls.** Within one evidence record, the caller groups tracts that overlap by at least one base on the original read. This includes chains of overlaps. To choose a representative attempt, the caller compares execution status, PASS status, length classification, overlap with the projection, score per base, purity, MAPQ, target rank and projection ID, in that order.
- **Locus assignment.** The current core writes `assignment_status=assigned_unique` for compatibility with the schema. It does not test either flank for uniqueness. Use `report/` to assess measurement quality, competing candidates and locus attribution.

## Check alignment and sequence coordinates

In `report/read_links/shard_*/`, match `best_projection_id` from the evidence table to `projection_id` in the projection table. Then match `best_alignment_id` to `alignment_id` in the alignment table. The projection includes insertions placed inside the target or exactly on either boundary. A CIGAR `N` separates alignment blocks. A `D` remains inside a block and can create genomic overlap without corresponding read bases.

In `general_repeat_calls.tsv`, `read_start` and `read_end` are relative to the caller input. If the window starts at read position 400, the local interval `[100, 131)` corresponds to `[500, 531)` on the original read. Use `raw_tract_start` and `raw_tract_end` to look up that interval directly. Event, segment and interruption tables already use original read coordinates, so adding the window offset again would shift the result.
