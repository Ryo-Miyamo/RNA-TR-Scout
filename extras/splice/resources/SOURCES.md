# Reference snapshots

- catalog80.tsv is the unmodified catalog from RNA-TR-Scout v0.6.0rc1, src/rnatr_scout/_measure/catalog/. See its STRchive attribution notice and the upstream BSD notice. The input and its transformed locus metadata remain attributed to their sources.
- gencode50.panel.gtf.gz contains the subset of GENCODE human release 50 primary assembly GTF used for this project. It includes the transcript and exon rows for the target genes and auxiliary gene and MANE data. Only transcripts and exons for the exact target gene and chromosome enter this add-on. Use the original annotation source when publishing. No reference nucleotide sequences are included.
- Source https://ftp.ebi.ac.uk/pub/databases/gencode/Gencode_human/release_50/gencode.v50.primary_assembly.annotation.gtf.gz
- Original compressed GTF SHA-256 89bbad69a8c89fee5fadec0a2f14a098752d27a4ef7f24e4de9bac681e1b18f4
- GENCODE project https://www.gencodegenes.org/human/
- The subset is not a transcriptome-wide reference. No assumption is made that absence in this release implies a novel biological event.
