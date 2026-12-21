# Third-party notices

RNA-TR-Scout software source code is licensed under the BSD 3-Clause License; see [`LICENSE`](LICENSE).

That software license does **not** relicense third-party data, catalog source material, reference resources, or external software dependencies. Those materials remain subject to their own upstream terms.

## Catalog-source records carried in this repository

The compact RNA-TR-Scout tandem-repeat catalog is derived from upstream resources with separate terms and attribution requirements. The repository retains the relevant records under:

- `docs/catalog_resources/third_party/STRchive_ATTRIBUTION_CC_BY_4.0.txt`
- `docs/catalog_resources/third_party/TRExplorer_LICENSE_MIT.txt`

See `docs/catalog_resources/BUILDING_AND_UPDATING_CATALOGS.md` for the catalog provenance and rebuilding workflow.

## External runtime dependencies and reference resources

RNA-TR-Scout uses external software and reference resources, including conda/bioconda packages and GENCODE resources. They are not incorporated into the BSD-3-Clause grant for RNA-TR-Scout itself and remain governed by their respective upstream licenses or terms.

The release environment lock identifies the tested package builds; it is a reproducibility record, not a relicensing statement.

## Optional splice analysis

The panel files under `extras/splice/resources/` include a GENCODE v50 annotation subset and STRchive-derived interval metadata. See [resource provenance](extras/splice/resources/SOURCES.md) and the [attribution record](extras/splice/resources/STRchive_ATTRIBUTION_CC_BY_4.0.txt). Retain the source acknowledgments when using or distributing these resources.

## Reference flanks

The files `panel_arms.tsv` and `disease_arms.tsv` under `src/rnatr_scout/_measure/catalog/` include short flanking sequences from the human GRCh38 (hg38) reference assembly. For available fragments, the tables record sequence digests and query URLs from the [UCSC Genome Browser](https://genome.ucsc.edu/). These bases describe the public reference genome. No individual sequencing reads are distributed in these tables.
