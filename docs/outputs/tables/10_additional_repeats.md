# `report/additional_repeats.tsv.gz`

[All tables](../index.md) · [Examples](../README.md)

This order applies to multiple shards. Single-shard files omit `shard`. Later columns shift left by one.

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
| 12 | `observation` | LISTED if at least one displayed run in long_repeats.tsv matches this tract. ADDITIONAL if none match. This comparison establishes neither locus assignment nor a passing quality assessment. | `ADDITIONAL` |
| 13 | `shard` | Zero-based shard index, present only for multiple shards. For a single shard, subtract one from the positions of later columns. read_number starts at 1 within each shard. | `0` |
| 14 | `shown` | Number of displayed intervals on this read contained in the tract with matching family, orientation and phase. Equals shown_90bp + short_dimer_matches. Several catalog entries may match the same tract. | `0` |
| 15 | `primary` | Relationship to the primary alignment. The standard direct screen reports NOT_ASSESSED even for mapped reads. | `NOT_ASSESSED` |
| 16 | `review_order` | IN_EXISTING_LIST for a matched tract. The standard direct screen assigns NOT_ASSESSED to unmatched tracts. This field does not rank reliability. | `NOT_ASSESSED` |
| 17 | `shown_90bp` | Count of matching displayed intervals with flag_bp ≥ 90. Each tied interval is counted separately. | `0` |
| 18 | `observation_90bp` | LISTED when shown_90bp is positive, otherwise ADDITIONAL. Use observation for the classification that also considers shorter dinucleotide runs. | `ADDITIONAL` |
| 19 | `review_order_90bp` | Review category when matching only displayed runs of at least 90 bp. Typically IN_EXISTING_LIST for a match and NOT_ASSESSED otherwise. | `NOT_ASSESSED` |
| 20 | `short_dimer_matches` | Number of matching displayed dinucleotide runs of 30–44 copies (60–88 bp). The direct FASTQ screen still requires at least 90 bp of complete copies. | `0` |
