# `report/measurements/shard_NNN/raw_repeats_LOCAL_ONLY.tsv.gz`

[All tables](../index.md) · [Examples](../README.md)

This is a shard-level table. The sample totals are in `report/`. Some files precede the multi-segment checks and can have different columns from the merged outputs.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `read_number` | One-based position of the read in the input FASTQ for its shard. With multiple shards, a zero-based shard column follows observation. Read numbers restart in each shard. | `12` |
| 2 | `read_id` | First token after @ in the FASTQ header. One read may contain several repeat tracts. | `R001` |
| 3 | `a` | First base of the periodic tract in the original FASTQ orientation, counting from zero. | `100` |
| 4 | `b` | Exclusive end of the periodic tract. The length b − a includes any partial final unit. | `233` |
| 5 | `period` | Length in bases of the shortest repeating unit. The screen tests periods 2–6. CAGCAG has period 3. | `3` |
| 6 | `family` | Lexicographically smallest rotation of the unit or its reverse complement. CAG, AGC and CTG therefore belong to the same family. | `AGC` |
| 7 | `raw_unit` | First complete unit starting at a in the original read orientation. Its phase or orientation may differ from the catalog motif. | `CAG` |
| 8 | `units` | Number of consecutive complete copies, calculated by integer division of bp by period. The screen requires units × period ≥ 90 bp. | `44` |
| 9 | `extra` | Bases left in the partial final unit, calculated as the remainder of bp divided by period. These bases do not increase units. | `1` |
| 10 | `bp` | Total tract length in bases, equal to units × period + extra. In the long-repeat list, flag_bp counts only complete copies. | `133` |
| 11 | `q_mean` | Arithmetic mean of the Phred+33 base quality scores across this tract after subtracting 33, rounded to two decimal places. No quality cutoff is applied here. | `24.83` |
| 12 | `observation` | Always SCREEN_ONLY before comparison with the merged list of long repeats. | `SCREEN_ONLY` |
