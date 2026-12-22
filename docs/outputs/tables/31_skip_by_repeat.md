# `splice/skip_by_repeat.tsv`

[All tables](../index.md) · [Examples](../README.md)

Optional downstream output. `splice/` stands for the chosen output directory.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `primary_id` | STRchive interval identifier. A gene can have multiple registered intervals. | `DM1_DMPK` |
| 2 | `gene` | Gene symbol for the registered interval. | `DMPK` |
| 3 | `transcript` | Reference transcript used to number exons. This identifier does not establish the full isoform of the read. | `ENST00000291270.9` |
| 4 | `motif_tx` | Repeat unit in transcript orientation. Corresponds to specified_motif_tx in reads.tsv.gz. | `CTG` |
| 5 | `donor_exon` | Number of the reference exon from which the skip starts. | `4` |
| 6 | `acceptor_exon` | Number of the reference exon reached by the skip. For a junction from exon 4 to exon 6, this is 6. | `6` |
| 7 | `skipped_exons` | Numbers of the skipped reference exons, separated by commas. A period applies to events other than SKIP. | `5` |
| 8 | `annotation` | Comparison with all transcripts of the gene in GENCODE v50. KNOWN is an annotated pair. NEW_ categories indicate an unannotated pair. OUTSIDE falls outside the gene span and UNKNOWN lacks an annotation assignment. | `NEW_COMBINATION` |
| 9 | `analysis_n` | Repeat count defining this comparison group. Includes only point estimates that passed the pair-level checks. | `8` |
| 10 | `skipped` | Number of pairs at this repeat count with direct evidence of the indicated skip. | `1` |
| 11 | `reference_path` | Number of pairs at this count with all intervening adjacent junctions passing in sequence on the same read. | `1` |
| 12 | `two_path_total` | Number of pairs showing either the skip or the complete reference path. Equals skipped plus reference_path. | `2` |
| 13 | `other_or_incomplete` | Remaining pairs with this analysis_n. An alternative path or incomplete coverage prevents confirmation of either comparison path. | `0` |
