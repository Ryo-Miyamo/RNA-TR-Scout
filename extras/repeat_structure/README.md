# Repeat structure within primary flanks

[Dev9](../../docs/VALIDATION_DEV9.md) appends the original caller purity, complete motif coverage and whole-gap identity with its minimum and maximum. Older reports and examples without caller data leave `caller_purity` missing.

See [one-base boundary review](../../docs/VALIDATION_DEV8.md) for the six columns appended in dev8. Older offline reports and synthetic gaps alone lack this diagnostic.

For both general and specified motifs use [the dev7 unified output](../../docs/VALIDATION_DEV7.md). This separate replay tool uses the registered panel and its catalog strand information.

RNA-TR-Scout 0.6.1.dev6 automatically writes `structure/read_structure.tsv` and three compressed detail tables under the report directory. Both compact and full modes use the original FASTQ during the measurement pass. No additional arguments are required. The primary counts, measurement classes and quality decisions are unchanged.

Read `observed_structure` first. For example, `(CAG)49-CAA-(CAG)50` has 300 bases, 99 complete CAG copies, one CAA and a longest uninterrupted count of 50. The periodic model interprets this sequence as one mismatch. This example uses only the measured interval between primary flanks. The general caller can extend into neighboring sequence and its own edit counts describe a different interval.

For a combined overview of general and panel targets, see [the dev3 report](../../docs/VALIDATION_DEV3.md).

## Additional summary fields in dev6

The first 39 columns retain their original order and meaning. These ten additional fields describe panel rows with a measured primary gap, including held measurements. For an accepted, bounded interval select `specified_count_once=1` and `interval_status=MEASURED` in this table. Keep the unified `repeat_measurements.tsv.gz` for counts that also include `COUNT_ONLY`. A unique 20 bp flank pair can already define a primary interval. A count shared by multiple candidate intervals supplies no unique sequence to annotate.

| Fields | Interpretation |
| --- | --- |
| `tx_strand`, `specified_motif_tx`, `observed_structure_tx` | Panel transcript strand, motif and observed structure in 5′ to 3′ transcript order, using T for thymine. The read mapping strand stays in `strand`. On negative-strand genes the reference-forward blocks are reverse complemented in reverse order. Raw read coordinates remain unchanged. |
| `unit_counts`, `unit_counts_tx` | Each resolved full-length word appears once with its count in reference or transcript orientation, respectively. The main motif comes first when present. A dot indicates no listed words or unavailable data. Check `overlap` and `interval_status`. |
| `residual_fragments_tx` | Entire unresolved fragments in transcript order, separated by commas. Braces in the structure show their positions. A dot means none listed. |
| `remainder_bp`, `unphased_bp` | Sum the length modulo the motif length separately for each residual fragment. This is the remainder. The rest of those fragments has no assigned frame. These two lengths sum to `partial_bp`. |
| `template_copies_min`, `template_copies_max` | Smallest and largest perfect-template copy counts tied at the minimum edit distance, including optimal paths beyond the 32 stored. These are model extrema. They convey neither a confidence level nor the longest observed run. |

A four-base fragment `{CAAT}` beside a triplet has one base of remainder and three unphased bases. The output leaves the four bases together. It cannot tell whether CAA or AAT is the triplet. The legacy `other_units` includes non-main triplets that may also have their own named columns. Use one consolidated count column to avoid counting the same triplet twice.

Transcript columns require a panel ID, gene, unambiguous reference motif and consistent transcript annotation. The read alignment strand alone cannot establish transcription direction. Missing intervals, ambiguous motif symbols and uncertain bases retain their existing status and receive no new measurements. Overlapping runs keep a literal sequence and omit the nonoverlapping counts. The two template limits can be equal even with many optimal edit paths.

## Replay or run a small example

For a completed dev1 through dev9 report, the separate script can still write uncompressed tables to a new directory. Run the following commands independently from this directory. The demo needs no external data.

```bash
python3 -B structure.py --demo --out demo
python3 -B structure.py --report /path/to/report --fastq /path/to/shard0.fastq.gz /path/to/shard1.fastq.gz --locus HD_HTT --out /path/to/structures
PYTHONPATH=../../src python3 -B -m unittest discover -s ../../tests/unit -p 'test_structure*.py'
python3 -B check_model.py
```

For replay, use one original FASTQ per shard, in shard order, with the same bytes as the report inputs. A single-shard report takes one FASTQ. Omit `--locus` for all panel entries. The tool checks file digests and joins the primary measurement with the retained flank record and original sequence. Use a new output directory outside the source report. Tables include read IDs and sequences and should be kept private.

## What the tables mean

The merged report compresses the last three TSV tables with gzip. The complete list of [column names](../../docs/outputs/structure_headers.tsv) follows the output order. In full mode, per-shard copies are intermediates. Never add them to the merged tables. When using `--review20`, a rescued count alone does not define a primary gap. Only primary intervals enter the structure analysis.


- `read_structure.tsv` retains one row per selected read and panel ID. Identify a row by run, sample, read, evidence and primary ID together. Select `specified_count_once=1` for the original QC tally. Keep point estimates and lower bounds separate. `NO_PRIMARY_INTERVAL` means no primary pair of boundaries was available. This includes count-only consensus and diagnostic-only results. A missing result is a dot. A zero is a measured zero.
- `observed_blocks.tsv` records literal sequence between flanks. Each MAIN block records the motif and number of complete consecutive copies. Other blocks store their full sequence. Concatenating these in order reconstructs the reference-forward gap. Coordinates are zero-based, end-exclusive. Read coordinates refer to the original FASTQ. Sequence and gap offsets are oriented to the forward reference, which can differ from transcript orientation. The order is reversed on minus-strand reads.
- `model_paths.tsv` lists minimum-edit explanations, with counts and compressed structure for each. `model_events.tsv` lists each maximal consecutive block of mismatches (X), insertions (I) or deletions (D) for that path. Join by the five keys and path number. Template offsets are coordinates in the inferred perfect repeat. For a deletion, the read position is a zero-width boundary. A path number is an identifier without a confidence interpretation.
- `QC.json` includes row counts, model ambiguity, digests and source information. The demo has no original quality decision.

## Literal counts

All exact main-motif runs are found in the primary interval, including tied maxima and potential overlaps. The count and every longest position must agree with the primary measurement. If runs overlap, the tool retains all positions and withholds the nonoverlapping totals. For disjoint runs, `main_copies` is the sum across all runs and `longest_exact` is their maximum. Complete intervening or edge fragments divisible by the motif length are split from their left edge into equal-length tokens. The CAG, CAA, CAT and CCG columns are available for triplets. Other complete tokens are listed in `other_units`. These are counts under this explicit segmentation, not all possible substring matches. A fragment of incompatible length is preserved as a whole in braces. Its full length contributes to `partial_bp`, and its contents are excluded from token counts. Inspect these fragments before interpreting a zero. The gap edge need not be a biological repeat boundary.

## Model-based estimates

The read gap is aligned end to end to zero or more copies of the specified motif in its catalog phase. Each substituted, inserted or deleted base costs one. Template length is free to vary in whole units. Consequently the template copy count is a fitted quantity. A gain or loss of a complete unit is indistinguishable from a different copy count without an external reference. A template mismatch can correspond to a different observed triplet, a sequencing error or another process. The model cannot establish biological origin.

For a unique optimal path, `model_structure` shows the observed sequence with inferred insertions such as `[+A]` and missing template bases such as `[-G]`. Substituted bases remain literal. For MULTIPLE optimal paths only counts common to all are shown on the summary row. Inspect each alternative separately. TRUNCATED means more than 32 paths. Only the first 32 are saved, and model component totals are withheld. Never sum paths across one read. The edit distance remains exact. Long or divergent intervals can have many equally good explanations. The model uses memory proportional to gap length times motif length.

The demo checks the five worked examples and adds a one-base deletion and an insertion with ambiguous position. The independent check compares the cyclic dynamic program against explicit global alignments for 2,272 short inputs. Correct optimization of this model does not validate inferred molecular events.
