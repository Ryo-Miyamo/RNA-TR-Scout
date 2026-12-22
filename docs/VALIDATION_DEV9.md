# Caller purity and repeat composition in 0.6.1.dev9

Read `report/repeat_measurements.tsv.gz` for all eligible loci and
`report/structure/read_structure.tsv` for panel details. Five columns follow the dev8
columns. Values are fractions in [0,1]. A dot means unavailable.

| Column | Interpretation |
| --- | --- |
| `caller_purity` | Original core `purity` for the linked caller record. Matches divided by matches, mismatches, inserted bases and deleted bases combined across aligned segments. Unaligned interruptions are excluded. |
| `gap_motif_purity` | Number of observed bases covered by all complete exact copies of the selected motif divided by the observed length between flanks. Partial bases remain in the denominator. Overlapping matches leave this field unset. |
| `gap_base_identity` | Fraction of matching alignment columns in an optimal alignment of the full gap to a whole number of copies of the selected motif. Reported when all optimal identities agree. |
| `gap_base_identity_min`, `gap_base_identity_max` | Extremes over all minimum-edit paths, including paths beyond the display limit. These agree when the identity is unique. |

A primary gap is required for the last four columns. The measurement status
`MEASURED` includes intervals held for review. For interval analyses restricted to
accepted measurements, select `result=POINT`. A `COUNT_ONLY` result has no unique
primary interval. Caller purity can remain available on that row. Historical inputs
without core purity yield a dot in the first column. The original core header retains
`purity` for compatibility. The retained flank table appends its alias `caller_purity`.

## Calculation

For observed length N and minimum unit edit distance E, a path with D deleted bases
has N+D alignment columns, including inserted and deleted bases. The matching fraction
is (N+D−E)/(N+D). Deletion extrema are tracked independently from the template copy
extrema. The fixed phase, orientation and edit costs are shared with the dev8
structure model. A gap of (CAG)49-CAA-(CAG)50 has 99 intact CAG units covering
297/300 bases, 299/300 matching alignment columns and a longest run of 50.

The core alignment score is 2M−3E for M matches and E errors. A positive score
implies M/(M+E) > 0.60. The same inequality holds after summing positive segments.
The minimum path length handles empty calls. Both active implementations therefore
drop the redundant final 0.55 purity test. The separate interruption test, other
segment rules, scores and search windows stay unchanged. No new ratio filters reads.

## Validation and limits

The two caller implementations were compared with dev8 on 1,652 simulated HTT
reads with fixed projections and 122 additional cases. All returned fields agreed.
On 2,122 selected HTT records, all 76 original measurement columns and all 55
original structure columns were unchanged. The seven splice tables also agreed.
The real-data comparison reuses core calls and alignments. It tests preservation of
reported results and does not establish absolute biological accuracy.

For a synthetic CAG19 read the caller still spans 151 bp with 122/153 matching
columns. Both gap measures equal 1 across the 57 bp interval. This build retains
the original search extent. A boundary ambiguity can still change the sequence in
the gap. Read `structure_review` alongside these fractions.
