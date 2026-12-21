# `report/measurements/shard_NNN/general_ends.tsv`

[All tables](../index.md) · [Examples](../README.md)

This is a shard-level table. The sample totals are in `report/`. Some files precede the multi-segment checks and can have different columns from the merged outputs.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `input_class` | Original length class for the general measurement. EXACT_SPAN maps to POINT. A minimum span maps to LOWER_BOUND. | `POINT` |
| 2 | `dev7_decision` | Legacy name for decision on a supported general row undergoing the repeat-end check in this shard. | `SHORT_SUPPORT` |
| 3 | `closed_status` | BOTH_ENDS_SEEN requires a unique run of at least two units, unchanged after extension and across all paired flank widths, with one readable noncontinuing unit length on each side. SCALE_CONFLICT indicates disagreement across widths. | `BOTH_ENDS_SEEN` |
| 4 | `gap_kind` | PURE means the longest run fills the entire gap. PARTIAL_OR_INTERRUPTED indicates partial units or interruptions. | `PURE` |
| 5 | `rows` | Number of rows in this shard with the same values in all preceding columns. Several rows can come from one read. | `3` |
