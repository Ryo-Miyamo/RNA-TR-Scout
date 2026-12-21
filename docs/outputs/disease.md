# Reading disease-specific repeat calls

[Read the guide](README.md) · [Column dictionary](index.md)

## Why do two reads with 44 copies count differently?

Match a row in the long-repeat list to `disease_measurements.tsv.gz` using the run, sample, read and evidence identifiers. These examples come from validation reads covering HTT. Both aligned to the minus strand. The forward genomic motif CAG therefore corresponds to CTG in the original reads. Each read contained 44 uninterrupted copies spanning 132 bases.

| Field or check | Read A | Read B |
|---|---|---|
| Position in the long-repeat list | 9638–9770 | 9738–9870 |
| General decision and original warning | REVIEW, OVERLAPPING_CATALOG | UNRESOLVED, TERMINAL_RECHECK |
| Primary disease count, `disease_n` | 44 | `.` |
| Additional search, `short20_n` | `.` | 44 |
| Disease decision and counting flag | SHORT_SUPPORT, 1 | UNRESOLVED, 0 |
| Additional locus check, `attribution` | SUPPORTED_OBSERVED | HELD |

**Count A once in the disease-specific lower-bound group.** The general analysis flagged an overlap because a second catalog entry also captured the repeat. Recounting with the disease-specific motif gave the same copy count and endpoints for both entries. The observation also passed the checks for competing repeats. Only the short paired flanks met the placement criteria. In the long-repeat list, `DISEASE_GAP` identifies the interval used for the primary disease count. `SUPPORTED_CALL` indicates technical support for that measurement.

**Keep B as a candidate for inspection.** The usual flank pairs could not define the primary interval, giving `disease_reasons=NO_PRIMARY_GAP`. A further search with 20 and 18 bp flanks found 44 copies. The long-repeat list labels the method `DISEASE_SHORT20` and the evidence `DIAGNOSTIC`. The latter identifies a provisional result for technical review and has no clinical diagnostic meaning.

Both reads have `position_flag=AGREE`. In each read, the unique longest run in the search and the unique longest run overlapping the projected interval by at least one base were at the same position. Flank placement is a separate test.

## How a disease-specific observation qualifies for support

1. **Orient the motif.** The primary STRchive entry specifies `disease_motif`. Orient it to the read to obtain `disease_read_unit`. A motif that cannot be specified using A, C, G and T alone yields `DEGENERATE_UNIT`. Missing primary flank boundaries yield `NO_PRIMARY_GAP`. If the general decision was already REVIEW in the latter case, the disease decision stays under review.
2. **Locate both flanks at two widths.** The standard search uses 100 bp and then 50 bp on each side. The short search uses 25 bp and then 20 bp. The edit distance allowed per flank is 10% of its length rounded down. A tied placement at another endpoint, or a placement more than 5 bases away and within one edit of the best score, makes placement ambiguous. Each inner endpoint must agree within 2 bases across widths. The interval between flanks must overlap the projection and contain unambiguous bases.
3. **Count complete copies.** Record the largest uninterrupted count between flanks and every position tied for the maximum. Eight CAG copies followed by one CAA and another eight CAG copies yield a longest run of eight at two positions. Automatic support requires a unique maximum of at least two copies, reproducibility across successful widths and unchanged count and position when the primary runs are extended beyond the boundaries. Zero means no complete unit in the interval. A dot indicates an unavailable measurement.
4. **Check position and orientation.** The primary entry requires a primary alignment with MAPQ 20–254, no dependency on a terminal search and no opposite-orientation flank pair. The general and disease motifs may use different cyclic rotations. The disease run must overlap both the projection and the general run, with space for at least one full unit on each side of the run. The screening result must agree in count and all positions. The software flags a count range of at least two copies across rotations, movement of a unique maximum to a disjoint position, changes in the need for position review, or extension outside the search window supported by fewer than two complete copies within the seed interval.
5. **Check competing observations.** In addition to the catalog comparisons below, the software looks outside the selected interval for another flank pair enclosing at least two consecutive copies of the same motif. A competing pair within the standard edit budget gives `RIVAL_FLANK_PAIR`. A second check for ungapped identity of at least 80% at both widths can give `RIVAL_LOWER_IDENTITY`. Both require review. Overlapping disease runs from separate disease entries on the same read give `DISEASE_COLLISION`.
6. **Assign the counting flag.** Outstanding concerns yield `REVIEW`. An indeterminate measurement generally yields `UNRESOLVED`. When all checks pass, a successful standard flank pair gives `STANDARD_SUPPORT`. Success only with the short pair gives `SHORT_SUPPORT`. Both set `disease_count_once=1`. The word SHORT refers to flank length.

## What catalog reconciliation resolves

Catalog entries represent genomic intervals. Several entries can identify the same repeat on one read. v0.6.0 applies the same rules to all 80 panel intervals. It selects 31 pairs at 27 intervals for recounting where one interval contains the other and the boundaries differ. For entries with identical coordinates, the software also checks orientation, motif, projection, flank interval, count and all read positions.

| resolution | Interpretation |
|---|---|
| SAME | Both bounded and extended comparison runs match the primary count and all positions after recounting with the disease motif. |
| ALT_EXTENDED | The comparator contains a unique shorter run of at least two copies inside the primary run. Extension restores full agreement. For example, seven copies in the comparator and eight in the primary interval become the same eight copies after extension. |
| SINGLE | No comparator has a measurable paired-flank interval. If a comparison candidate is present, additional checks cover the alignment, orientation, motif and screening positions. The primary measurement can qualify on its own. |
| CONFLICT | Counts or positions disagree, an overlap is unexplained, or a required comparison fails. |
| UNRESOLVED | The primary motif or interval could not be established for comparison. |

An overlapping run from a third entry on the read gives `OTHER_TARGET_HIT`. A genomically overlapping neighbor without a measurable interval can give `UNMEASURED_NEIGHBOR`. Both require review. Even SAME can coexist with a review decision when another warning remains. The original general warnings are preserved. The fields `primary_resolved_flags` and `alternate_resolved_flags` record those resolved during the disease assessment.

## Separate technical support, locus attribution and length interpretation

- For **technical support**, select `disease_count_once=1`.
- To require **additional locus verification**, also select `attribution=SUPPORTED_OBSERVED`. The sequence immediately before and after the longest run must be unambiguous for one full unit and show no further copy. The alignment and projection must pass their checks. Replaying every successful flank width must reproduce identical inner boundaries with no opposite-orientation placement. An SA tag, possible chimerism, hard clipping or another primary or supplementary alignment overlapping the interval can prevent attribution. Even if both ends are seen, `geometry=CHIMERIC` yields `HELD`. A terminal recheck that qualifies only for `TERMINAL_PROVISIONAL` supplies a provisional value.
- For a **distribution of point estimates** among these observations, also select `measurement_class=POINT`. These rows have upstream status `EXACT_SPAN`. Separate rows with `LOWER_BOUND`, including those affected by censoring on either side or proximity to the edge of the upstream projection window. The caller treats a distance of at most 3 bases or twice the primary motif length, whichever is greater, as close to a window edge. For read A, `BOTH_ENDS_SEEN` confirms both ends of the uninterrupted CTG run. Right censoring of the upstream repeat span keeps its count of 44 in the lower-bound group.

## Trace additional searches and changes in counting

`disease_trials.tsv.gz` recounts the same sequence with both motifs wherever an additional search found an interval. SHORT20 uses 20 and 18 bp flanks. SPLICE uses 25 and 20 bp flanks reconstructed across observed splice junctions. ONE_WEAK examines the weaker side at 50 and 35 bp or 40 and 30 bp, with 25 and 20 bp on the other side. Never sum multiple searches of one read as independent observations. All rows have `adoption=NEVER`.

`support_changes.tsv.gz` includes only rows whose counting flags differ between the general and disease-specific analyses **within one software version**. Read A is GAINED because the general flag is 0 and the disease flag is 1. The reverse is LOST. B has two zeros and is absent from this table. Comparing software versions requires the corresponding records from each version.
