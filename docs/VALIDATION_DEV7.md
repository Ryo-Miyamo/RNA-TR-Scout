# All-locus structure reporting in 0.6.1.dev7

Use `report/repeat_measurements.tsv.gz` for both GENERAL and SPECIFIED rows. The first 58 columns retain the dev6 definitions and order. The [field dictionary](outputs/fields.tsv) describes the 12 appended columns. The report stage still emits one row per eligible read and candidate, including alternate intervals. An annotation never promotes a held observation.

For accepted intervals filter `count_status=POINT`. To include accepted counts without a unique interval, select `accepted_count_once=1`. A `COUNT_ONLY` row has no unique sequence and carries dots in all 12 new columns. A held row with a measured interval may display exploratory structure. Missing fields are dots.

## Observed sequence and template

- `unit_counts` lists each resolved word once, main motif first, in reference order. `residual_fragments` lists intact unresolved sequences in their order of appearance. A residual of length four next to a triplet contributes one to `remainder_bp` and three to `unphased_bp`. Sum the remainder separately for each fragment. The two totals add to the existing `partial_bp`. Overlapping exact matches retain literal structure and withhold nonoverlapping totals.
- `template_copies_min` and `template_copies_max` bound the number of whole template units across every optimal alignment to the periodic motif. Each substituted, inserted or deleted base costs one. The extrema include paths beyond the 32 saved explanations. A rolling dynamic program calculates the extrema even when the detailed alignment has `SIZE_LIMIT`. The two limits describe the fit of this model. They do not quantify sampling uncertainty or estimate a DNA allele.
- `longest_exact` is the observed longest uninterrupted run. For example, `(CAG)10-CAA-(CAG)3` has a longest run of 10, a total of 13 CAGs, one CAA, and 14 units in the best-fitting perfect template.
- The four detailed files under `structure/` remain panel-specific. Use the unified table for the new all-locus summaries. Original read coordinates and the discovery caller remain unchanged.

## Transcript direction

`tx_strand`, `motif_tx`, `observed_structure_tx`, `unit_counts_tx` and `residual_fragments_tx` show the same sequence in transcript order, using T. For negative strands, the program reverses block order and reverse-complements the sequence of every block. The mapping strand of a cDNA read cannot establish transcription direction.

| tx_source | Rule |
| --- | --- |
| PANEL | The registered primary definition has a transcript strand. |
| PANEL_ALTERNATE | A registered alternate matches a primary by catalog source, ID and coordinates. The selected motif is retained, even in a different phase. |
| EXON | For a locus without a registered strand, at least one stranded exon contains the entire reference interval and all such exons agree in direction. |
| CONFLICT | Both directions occur among the containing exons. |
| NO_EXON | No stranded exon in the supplied annotation spans this entire interval. |
| NO_ANNOTATION | No external exon annotation is in use and there is no registered strand. |
| COORDINATE_MISMATCH | A known ID failed the coordinate check. |

The reference interval is zero-based and half-open. A transcript span across an intron or a partial exon overlap alone cannot establish a strand for a general locus. Matching uses exact chromosome names. Unknown directions leave transcript columns missing. Registered panel directions take priority. A matching annotation describes a reference transcript and cannot independently prove which molecule generated a read.

### Annotation inputs and reproducibility

With the standard GRCh38 FASTA, the program automatically checks for the verified GENCODE v50 primary annotation GTF.gz alongside the FASTA and in the default installer cache under `~/.cache/rnatr-scout/gencode_v50/`. It then checks the verified `junctions/gencode.v50.multi_exon_transcripts.bed12` next to the FASTA. BED12 omits single-exon transcripts. Coverage and apparent conflicts depend on annotation completeness. No download is required. Without these files only catalog-linked strand information is available.

On `report`, `measure-and-report` or `run`, pass `--transcript-annotation /path/to/annotation.gtf.gz` to specify a local GTF or BED12 file, plain or gzip compressed. Supplying it to `run` also enables the report. For an explicit file, use the same assembly and chromosome naming as the reference. The optional input overrides automatic discovery. GTF coordinates are converted from one-based inclusive and BED12 blocks are used individually. The report indexes the exons once and shares the index across shards.

See `QC.json` under `source.transcript_annotation` for the selected source, format and file digest when applicable. The input content, format and selection mode are part of the checkpoint identity. Use a fresh output directory when changing annotation or program version.

## Checks in this build

- A synthetic 18-read regression comprised 16 reads from four unregistered loci and two from a registered alternate. All 58 prior fields matched dev6. The same exons in GTF and BED12 produced identical integrated tables. Direct global alignments to explicit templates confirmed all 18 copy limits. Tests included no annotation, ambiguous strands, two read directions and changed input on resume.
- On 2,122 previously selected HTT cDNA reads, all 58 prior fields matched. The remaining 16 main TSV files, four panel structure tables and seven splice tables were byte-identical. The 1,467 accepted intervals, 48 count-only rescues, 231 held and 376 unresolved rows were unchanged. See [the original selection](VALIDATION_DEV5.md). The 273-read HTT simulation preserved the same 58 fields in compact and full reports.
- These tests reuse supplied projections and caller outputs. Validation of general-locus behavior used synthetic data. A full production genome annotation and the 5.31-million-read cohort have not been benchmarked with this build.
