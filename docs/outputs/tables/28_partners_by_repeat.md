# `splice/partners_by_repeat.tsv`

[All tables](../index.md) · [Examples](../README.md)

Optional downstream output. `splice/` stands for the chosen output directory.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `primary_id` | STRchive interval identifier. A gene can have multiple registered intervals. | `DM1_DMPK` |
| 2 | `gene` | Gene symbol for the registered interval. | `DMPK` |
| 3 | `transcript` | Reference transcript used to number exons. This identifier does not establish the full isoform of the read. | `ENST00000291270.9` |
| 4 | `motif_tx` | Repeat unit in transcript orientation. Corresponds to specified_motif_tx in reads.tsv.gz. | `CTG` |
| 5 | `chrom` | Chromosome of the selected alignment on GRCh38. | `chr19` |
| 6 | `tx_strand` | Direction of transcription. On the negative strand, transcription proceeds toward smaller genomic coordinates. | `-` |
| 7 | `donor0` | Donor boundary in transcriptional orientation. This is left0 on the positive strand and right0 on the negative strand. | `45772640` |
| 8 | `acceptor0` | Acceptor boundary in transcriptional orientation. This is right0 on the positive strand and left0 on the negative strand. | `45771966` |
| 9 | `donor_label` | Donor location on the reference transcript. E10 denotes the donor boundary of exon 10 and E10_INTERNAL a position within that exon. | `E10` |
| 10 | `acceptor_label` | Acceptor location on the reference transcript. I10 denotes a position within intron 10. OUTSIDE_REFERENCE lies beyond the reference transcript. | `I10` |
| 11 | `annotation` | Comparison with all transcripts of the gene in GENCODE v50. KNOWN is an annotated pair. NEW_ categories indicate an unannotated pair. OUTSIDE falls outside the gene span and UNKNOWN lacks an annotation assignment. | `NEW_ACCEPTOR` |
| 12 | `shared_end` | Annotated boundary shared by the candidate junction and its alternatives. donor0 identifies a shared donor and acceptor0 a shared acceptor. | `donor0` |
| 13 | `analysis_n` | Repeat count defining this comparison group. Includes only point estimates that passed the pair-level checks. | `13` |
| 14 | `unregistered_site` | Number of pairs at this count with the specified qualifying junction. Exactly one end of the junction is unannotated. | `1` |
| 15 | `reference_junction` | Number of pairs at this repeat count with a qualifying junction between adjacent reference exons using the shared site. | `2` |
| 16 | `other_pass_junctions` | Number of pairs at this count with a qualifying junction at the shared site other than the candidate or reference junction. | `0` |
| 17 | `same_end_total` | Number of qualifying pairs at this repeat count using the shared site. Sum of the candidate, reference and other counts. | `3` |
