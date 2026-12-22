# `splice/panel.tsv`

[All tables](../index.md) · [Examples](../README.md)

Optional downstream output. `splice/` stands for the chosen output directory.

Columns follow the file order, starting at 1. Examples are independent values. Identifiers are illustrative.

| No. | Column | Definition and conditions | Example |
|---:|---|---|---|
| 1 | `primary_id` | STRchive interval identifier. A gene can have multiple registered intervals. | `DM1_DMPK` |
| 2 | `gene` | Gene symbol for the registered interval. | `DMPK` |
| 3 | `transcript` | Reference transcript used to number exons. This identifier does not establish the full isoform of the read. | `ENST00000291270.9` |
| 4 | `motif_tx` | Repeat unit in transcript orientation. Corresponds to specified_motif_tx in reads.tsv.gz. | `CTG` |
| 5 | `has_reference` | Equals 1 if the reference transcript exons are available. With 0, no junction at this interval qualifies for comparison. | `1` |
| 6 | `read_target_pairs` | Number of rows in specified_motif_measurements.tsv.gz for this interval. Each read contributes at most once per interval. | `121` |
| 7 | `numeric_qc_pass` | Number of pairs with a passing quality assessment in the parent report (specified_count_once equal to 1). | `34` |
| 8 | `observed_point` | Number of point estimates passing locus attribution. Excludes lower bounds. | `22` |
| 9 | `aligned_point` | Number of pairs with numeric analysis_n after reference and alignment checks. Pairs without a junction may qualify. | `22` |
| 10 | `with_N` | Number of pairs with at least one CIGAR N, including excluded pairs. | `84` |
| 11 | `with_pass_link` | Number of pairs with at least one qualifying junction. Multiple junctions on a read count once at this interval. | `22` |
| 12 | `with_pass_skip` | Number of pairs with a qualifying junction that skips an exon of the reference transcript. | `2` |
| 13 | `with_pass_skip_known` | Number of pairs with an annotated qualifying skip. A read can also contain an unannotated skip. | `1` |
| 14 | `with_pass_skip_unregistered` | Number of pairs with an unannotated qualifying skip. | `1` |
| 15 | `with_pass_unregistered` | Number of pairs with any qualifying NEW_ junction, including an unannotated combination of two known sites. | `2` |
| 16 | `with_pass_new_site` | Number of pairs with a qualifying junction whose donor, acceptor or both are absent from the annotation. NEW_COMBINATION alone does not qualify. | `1` |
| 17 | `no_N` | Number of pairs with no CIGAR N in the selected alignment. | `37` |
| 18 | `repeat_intersects_N` | Number of pairs where at least one CIGAR N overlaps the registered repeat interval by one or more bases. Excluded from paired analysis. | `21` |
| 19 | `with_pass_upstream_only` | Number of pairs with qualifying junctions only upstream of the repeat. | `22` |
| 20 | `with_pass_downstream_only` | Number of pairs with qualifying junctions only downstream of the repeat. | `0` |
| 21 | `with_pass_both` | Number of pairs with qualifying junctions on both sides of the repeat. | `0` |
