# RNA-TR-Scout 0.6.1.dev4

## Read the accepted count

Create a fresh report. Both changes apply automatically in compact and full reports, for general and specified motifs. No new flag is required. Filter `report/repeat_measurements.tsv.gz` on `accepted_count_once=1`. Read `accepted_count` and `accepted_runs`. Coordinates are zero-based, end-exclusive on the original read. Keep the sample, target, catalog and selected motif together.

| count_status | Count included | Meaning |
| --- | --- | --- |
| POINT | Yes | An accepted interval supports a unique longest run. |
| COUNT_ONLY | Yes | Every admissible boundary pair supports the same count and the same set of longest positions. Interval length and structure remain unknown. |
| HELD | No | A numerical result is available with review flags. |
| UNRESOLVED | No | No usable interval or eligible count-only rescue. Check reason, consensus_status and consensus_check. |

Use `accepted_reads`, `accepted_median` and `accepted_max` in the locus or panel summary. The accepted total equals `bounded_point + count_only`. The original interval-only fields, including `specified_class`, `specified_repeat_count`, `point_count_once`, `measured` and `qc_pass`, still describe the bounded analysis. They can show unresolved or missing values for a count-only rescue. A dot denotes missing or inapplicable information. Keep interval-specific analyses restricted to verified intervals.

## How a count qualifies

1. When 100 bp of reference sequence fit in the selected alignment block on both sides, retain the standard 100/50 bp search. The short search now uses the adjacent 20 bp on each side, with a maximum best edit distance of two per flank. Both legacy short-width fields record that one placement. The short search no longer requires 25 bp. The standard and short searches still check one another for disagreements.
2. For unresolved placements with ambiguous short flanks, retain all tied best endpoints and distant competitors more than five bases from the first best endpoint and within one extra edit. A valid interval has positive length and overlaps the projection. The narrowest and widest possible intervals must agree on the count and every tied position. Every candidate interval contains the narrowest and lies inside the widest, so agreement at both extremes proves agreement for every pair.
3. Require at least two complete consecutive copies, agreement with the projection and screening runs, observable run ends, adequate aligned sequence and no conflicting evidence. Preserve censoring, geometry, strand, catalog, competing-run and placement checks. Equal counts at different positions fail. `consensus_status=CONSENSUS20` alone is insufficient.
4. For an accepted rescue, keep `gap_start`, `gap_end`, `gap_bp`, structure and gap edit estimates missing. Record the endpoint sets and number of pairs. Count the run once. Optional `--review20` adds an audit table only. CIGAR extension hypotheses and optional review records never contribute extra counts.

The splice module reads the new acceptance fields and checks positional uniqueness and alignment compatibility. Use `analysis_n` for repeat-linked splice analysis. QC and summary files keep bounded points and count-only evidence separate. Earlier reports remain readable by the splice module.

## Verification scope

HTT synthetic replay uses 273 reads with saved projections and caller results. The 100-copy condition uses the saved minimap2 `-A 2` mapping. Check a report using `python3 -B validation/boundaries/verify_htt.py <report>`. The expected totals are 238 POINT, 15 COUNT_ONLY, 11 HELD and 9 UNRESOLVED. All 264 numeric counts and all tied positions match the design.

The paired real-read check used a single HTT target and 2,122 matched primary alignments. It measures the change in yield after projection. The reference-matching subset uses sequences from the same reads and cannot establish biological accuracy. See the aggregate validation table in the distribution for denominators and exclusions.
