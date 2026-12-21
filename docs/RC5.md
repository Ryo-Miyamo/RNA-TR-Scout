# v0.6.0rc5 · Cross-catalog comparisons

This prerelease build examines all 80 disease-associated STRchive intervals using a common procedure to select TRExplorer entries with different boundaries. It uses neither an HTT-specific branch nor selection by previous support counts. The general screening workflow and [RC4 measurement rules](RC4.md) remain in place. Expanding the comparison set cannot recover loci absent from the upstream catalog.

## Selecting comparison entries

1. Enumerate TRExplorer tandem-repeat entries overlapping the STRchive interval on the same GRCh38 chromosome. Coordinates are zero-based, start-inclusive and end-exclusive. Entries with identical coordinates follow the existing procedure that also checks measurements and positions on the same read. Entries with only a partial overlap do not enter the comparison set.
2. Among entries with different boundaries and complete containment in either direction, choose the highest ratio of intersection length to union length. Keep all IDs sharing the selected coordinates. Exclude automatic comparisons when distinct coordinates tie for the highest ratio, several primary intervals select the same comparator, manual review is required or the motif is ambiguous.
3. Of 80 intervals, 45 had a containment candidate. RC5 used 33 pairs at 29 intervals for automatic comparison. These included all 13 pairs at nine intervals from RC4 and 20 new pairs at 20 additional intervals. The other 16 of the 45 intervals required manual review. All 35 intervals lacking a containment relationship with distinct boundaries remained in the measurement list. Across the entire panel, 19 intervals required manual review. The 45 intervals here result from coordinate comparisons. The number of intervals represented by reads in a sample is a separate statistic.

The [selection table for 80 intervals](catalog_coverage.tsv) and [all 121 overlapping pairs](catalog_overlap.tsv) document the decisions. In the coverage table, `manual` marks intervals requiring individual review, `best_rows` counts entries with the highest overlap ratio and `active_rows` counts registered comparisons. In the overlap table, `best` indicates coordinate-based selection and `active` indicates automatic comparison. For the subsequent release, see the changes described in [RC6](RC6.md).

For example, the 93 bp CSNK1E interval has an overlap ratio of 93/201 with an outer 201 bp entry and 28/93 with an inner 28 bp entry. The outer entry is the comparator. The inner entry remains in the competition check. A GCC repeat adjacent to ATXN7 overlaps by only 1 bp and is treated as a separate repeat. Some neighboring repeats can still lead to review.

## Decisions on individual reads

- Containment alone cannot establish that two entries represent the same observation. The software recounts the disease-specific motif in the orientation of the read, comparing consecutive copies and all tied longest-run positions. Cyclic rotations are allowed. If the comparator captures fewer complete copies, extension requires a unique seed of at least two copies and agreement after extension. Original measurements and warnings remain available.
- When both comparator flanks cannot be placed, the software checks orientation, primary alignment, MAPQ 20–254, terminal status and motif compatibility. Recounting the same unit must reproduce the count and unique position both in the comparator's full search and among runs overlapping its projection. Passing this check still gives a primary-only assessment (`SINGLE`). An unplaced comparator cannot confer support or clear an overlap warning. A mixture of measurable and unmeasurable comparators also requires review.
- `resolution` gives the comparison result. `disease_decision` incorporates the other warnings into the final decision. Count rows with `disease_count_once=1` for disease-specific technical support. Keep this count separate from general `count_once` totals. The long-repeat list retains candidates under review or with unresolved measurements.
- The measurement engine is `catalog-rc5`. Use a separate output directory to avoid mixing shards from different versions. The catalog comparison table is built once per release to avoid scanning the full catalog for each shard. To reproduce the build, place the two pinned catalog files in one directory and run the command below from the source root of the corresponding release. Add `--out new_directory` to write to a new folder.

```bash
python3 -I -B scripts/rnatr_build_catalog_pairs.py --catalog-dir /path/to/catalogs
```

## Validation at RC5

| Group and measure | RC4 | RC5 | Scope |
|---|---:|---:|---|
| HG002 subset of 1,284 reads, supported observations among 970 disease rows | 628 | 628 | All 20 decompressed tables matched, including 10,639 general rows |
| Five HTT groups, supported observations among 6,599 disease rows | 2,376 | 2,314 | 62 moved to review with counts and positions unchanged |
| Subset of 776 reads with at least 36 pure CAG copies in the primary analysis | 467 | 467 | No previously supported observation lost support |
| Subset of 116 reads with at least 60 pure CAG copies in the primary analysis | 73 | 73 | No previously supported observation lost support |

For HTT, we reran disease-specific decisions using the original FASTQ and saved candidates. All 62 affected observations had 3–22 copies. In 61 cases the comparator had a different unit, and one required a terminal recheck. A further 204 observations changed only in the comparison result and reasons. The pure CAG groups used alternative flanks on the same reads. These thresholds provide no DNA-confirmed length, clinical cutoff or estimate of detection sensitivity.

The evaluation groups above had no measured examples at the 20 additional intervals. We tested synthetic cases with matching and mismatching units in both orientations for all 33 pairs. The subsequent ENCSR307SHM evaluation was designed to extract relevant reads from all 144 shards and verify that the earlier output could be reproduced before evaluating the changes. This comparison excludes reads that never became upstream candidates in RC4.
