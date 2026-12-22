# `splice/sites.tsv`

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
| 7 | `left0` | Lower genomic boundary of the interval skipped by CIGAR N. The start is zero-based and inclusive. | `45771966` |
| 8 | `right0` | Upper genomic boundary of the skipped interval, exclusive. Subtract left0 from right0 for the number of skipped bases. | `45772640` |
| 9 | `donor0` | Donor boundary in transcriptional orientation. This is left0 on the positive strand and right0 on the negative strand. | `45772640` |
| 10 | `acceptor0` | Acceptor boundary in transcriptional orientation. This is right0 on the positive strand and left0 on the negative strand. | `45771966` |
| 11 | `donor_label` | Donor location on the reference transcript. E10 denotes the donor boundary of exon 10 and E10_INTERNAL a position within that exon. | `E10` |
| 12 | `acceptor_label` | Acceptor location on the reference transcript. I10 denotes a position within intron 10. OUTSIDE_REFERENCE lies beyond the reference transcript. | `I10` |
| 13 | `reference_event` | Position relative to the reference transcript. ADJACENT connects consecutive exons. SKIP omits intervening exons. OTHER covers other connections, OUTSIDE falls outside the reference span and NO_REFERENCE lacks a reference transcript. | `OTHER` |
| 14 | `skipped_exons` | Numbers of the skipped reference exons, separated by commas. A period applies to events other than SKIP. | `.` |
| 15 | `annotation` | Comparison with all transcripts of the gene in GENCODE v50. KNOWN is an annotated pair. NEW_ categories indicate an unannotated pair. OUTSIDE falls outside the gene span and UNKNOWN lacks an annotation assignment. | `NEW_ACCEPTOR` |
| 16 | `all_pairs` | Number of pairs with this junction at this registered interval, including excluded pairs. | `1` |
| 17 | `pass_pairs` | Number of pairs for which this junction has pass_joint equal to 1. | `1` |
| 18 | `pass_n_counts` | Repeat count distribution among passing pairs. The example means one pair with 13 repeats. Semicolons separate groups and a period indicates none passed. | `13=1` |
