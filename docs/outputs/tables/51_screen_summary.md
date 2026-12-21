# `report/measurements/shard_NNN/screen_summary.tsv`

[All tables](../index.md) · [Examples](../README.md)

This is a shard-level table. The sample totals are in `report/`. Some files precede the multi-segment checks and can have different columns from the merged outputs.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `period` | Length in bases of the shortest repeating unit. The screen tests periods 2–6. CAGCAG has period 3. | `3` |
| 2 | `length` | Length bin for a directly screened tract, including partial units. A tract of 90–179 bp receives 90_TO_179 and one of at least 180 bp receives 180_PLUS. | `180_PLUS` |
| 3 | `rows` | Number of rows in this shard with the same values in all preceding columns. Several rows can come from one read. | `3` |
