---
summary: Assess OpenPLBind v2 assay provenance for three public PDB reference cases.
issue: https://git.uibcdf.org/MolI/sabueso/issues/151
status: closed
opened: 2026-12-05
closed: 2026-12-05
verification: measured
area: [source-access, bioactivity, interoperability]
---

# OpenPLBind v2 source assessment

OpenPLBind supplies the original assay link for 7U2Z that the exact ChEMBL,
BindingDB and RCSB affinity routes in this assessment did not supply. For
7QC5 and 7LA9 it adds the selected structural instance and evidence location
to measurements also curated by ChEMBL. The sample is the three public
references already selected by BindingMT. The versioned shared bundle
`sources/openplbind-v2-assessment-2026-12-05` holds the exact requests,
response fingerprints, matched identifiers and outcomes.
[Sabueso #151](https://git.uibcdf.org/MolI/sabueso/issues/151) ·
[BindingMT #100](https://git.uibcdf.org/MolI/bindingmt/issues/100)

## Release identity and publication lookup

OpenPLBind's `2021+ v2` catalogue declares a 2026-07-25 release. The December
5 capture joined 4,039 unique PDB IDs across the training manifest, structure
index and machine-readable catalogue. Every captured catalogue row has a DOI.
The catalogue supplies the DOI and component, the manifest supplies the selected
assay and literal value, and the structure index supplies the selected instance.
The catalogue's displayed value can use a different unit and omit uncertainty.
The three upstream files are small metadata downloads independent of the
coordinates archive. The matching DOI and RCSB primary citation were verified
for each sample case. [OpenPLBind downloads](https://scinetics.ai/OpenPLBind/)

| Release asset | Bytes | SHA-256 |
| --- | ---: | --- |
| [Training manifest](https://scinetics.ai/data/openplbind/v2/training_manifest.tsv) | 3,010,513 | `3e6554dbb4bb3cd7404815e514d06441ee4d8e6bfb37d5bdd179fa8808006af4` |
| [Structure index](https://scinetics.ai/data/openplbind/v2/structure_index.tsv) | 579,346 | `8997c8d119b6e4389ab2bda208ad1a716429439ef0960213f2cfccc72b98b274` |
| [Catalogue JSON](https://scinetics.ai/data/openplbind/v2/catalog.json) | 1,524,399 | `0d7c13535cb4eed049c3f7a49c70755f772b74476a3c0b7afbbff4bf8292e11c` |

## Case comparison

The instance keys below are component, author chain, label asym ID and author
residue number. Each exact key agrees with the RCSB instance endpoint. ChEMBL
37 was queried by publication DOI and full CCD InChIKey, then by the returned
document and molecule IDs. The BindingDB comparison uses its PDB-specific page.
These query scopes distinguish exact matches, empty results and incomplete
requests. The structural instance records a curator's link to a deposited
copy. The reported assay applies to its original experimental construct and
conditions. [RCSB Data API](https://data.rcsb.org/) ·
[ChEMBL Data API](https://chembl.gitbook.io/chembl-interface-documentation/web-services/chembl-data-web-services) ·
[BindingDB Web Services](https://www.bindingdb.org/rwd/bind/BindingDBRESTfulAPI.jsp)

| PDB and selected instance | Original measurement | Result against existing sources |
| --- | --- | --- |
| [7U2Z](https://www.rcsb.org/structure/7U2Z), `L7C / B / E / 401`, human GSK-3β (`P49841`) | G12, MST `Kd = 66.5 ± 31.8 µM`; Results and Figure 4. [Balboni et al.](https://doi.org/10.3390/ijms23073856) | The exact DOI, PMID and ligand-key ChEMBL queries returned empty. BindingDB's PDB-specific page returned two chloride (`CL`, `BDBM26979`) entries, also shown by RCSB under `CL`. They do not support an `L7C` measurement. The broad sequence-based BindingDB request exceeded the capture budget. [BindingDB PDB lookup](https://www.bindingdb.org/rwd/jsp/dbsearch/PrimarySearch_pdbids.jsp?pdbids_submit=Search&pdbids=7U2Z) |
| [7QC5](https://www.rcsb.org/structure/7QC5), `AQI / A / C / 201`, wild-type human transthyretin (`P02766`) | M-23, ITC `Kd = 6.2 nM`; Table 4. Figure 5A gives the two-site fit without cooperativity. [Pinheiro et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC9661476/) | [ChEMBL activity 24670679](https://www.ebi.ac.uk/chembl/api/data/activity/24670679.json), assay `CHEMBL5099649`, matches the DOI, compound, assay and value. [BindingDB reaction 51458213](https://www.bindingdb.org/rwd/jsp/dbsearch/PrimarySearch_ki.jsp?tag=rid&rid=51458213&PDB=7QC5) credits ChEMBL. RCSB credits BindingDB for its AQI annotation. Preserve this as one reported measurement with linked source records. |
| [7LA9](https://www.rcsb.org/structure/7LA9), `XR7 / C / R / 201`, human BRD4 first bromodomain (`O60885`) | NC-III-49-1, BromoScan `Kd = 0.095 ± 0.036 nM`; Table 1, BRD4-1 column. [Guan et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC11727429/) | [ChEMBL activity 24769776](https://www.ebi.ac.uk/chembl/api/data/activity/24769776.json), assay `CHEMBL5125910`, matches the BRD4-1 measurement. ChEMBL distinguishes six `Kd` rows for the same compound and paper, including other constructs. BindingDB's PDB-specific page reported no matched pair and the RCSB entry lacked an affinity annotation. [BindingDB PDB lookup](https://www.bindingdb.org/rwd/jsp/dbsearch/PrimarySearch_pdbids.jsp?pdbids_submit=Search&pdbids=7LA9) |

The 7U2Z article also reports G12's `IC50 = 15.25 ± 1.34 µM` by TR-FRET in
Figure 5b. That is a separate endpoint outside the selected MST `Kd`.
For 7LA9, BRD4-2, tandem BRD4 and BRDT rows stay bound to their own constructs,
and the cellular growth `IC50` is a separate endpoint. Preserve the reported
uncertainties for 7U2Z and 7LA9 alongside the original units and qualifier.
For 7QC5 the reported ITC result is tied to the fitting model in the article.
[GSK-3β study](https://doi.org/10.3390/ijms23073856) ·
[BRD4/BRDT study](https://doi.org/10.1021/acs.jmedchem.2c00453)

## Offline lookup

Supply the three original files listed above to read one explicit PDB ID.

```python
from sabueso.mappings.openplbind import map_selected_affinity
from sabueso.tools.db.openplbind import (
    SnapshotOpenPLBindClient,
    get_selected_affinity,
)

client = SnapshotOpenPLBindClient(
    "training_manifest.tsv", "structure_index.tsv", "catalog.json"
)
native = get_selected_affinity("7U2Z", client=client)
reading = map_selected_affinity(native)
instance = reading["source_assertion"]["asserted_value"]["ligand_instance"]
```

The native envelope retains the three source rows and a local receipt for
each original file. The reader checks byte size, SHA-256, catalogue release,
unique PDB IDs and matching membership. It then checks that the selected
annotation and one exact nonpolymer address agree across the files. The
address contains the component, author chain, label asym ID and author
residue number. The publisher's selection status survives, including a
resolved burial tie.

An ID absent from the three verified files raises `RecordNotFoundError`.
Missing files raise `NotArchivedError`. An unexpected file or revision raises
`OpenPLBindIntegrityError`. Duplicate IDs, inconsistent joins and records
without a single supported instance raise `OpenPLBindJoinError`.

The optional mapper returns a SourceAssertion scoped to the OpenPLBind
record and the publisher's normalized quantities. The assertion preserves
the literal measurement, qualifier and unit, the selected annotation and
assay context, and the publication DOI and evidence locator. For a simple
`value ± half-width` in a recognized concentration unit, the mapper also
returns the half-width in that unit. Complex uncertainty expressions survive
as literals. Publisher-labelled intervals retain both bounds.

The original-file qualification matched all three instance keys against
BindingMT's receiving receipt and checked 7U2Z against the retained mmCIF.
It also exercised a published interval, an absent ID, a changed original,
a missing original and an unsupported ligand address.
[Qualification receipt](../evidence/openplbind_v2_snapshot_20261205.json)

BindingMT independently received the same three addresses and their
provenance and passed four negative controls. The supplied construct literal
was `Na` for the three records and was retained as such.
[Sabueso #151](https://git.uibcdf.org/MolI/sabueso/issues/151) ·
[BindingMT #100](https://git.uibcdf.org/MolI/bindingmt/issues/100)

## Attribution and further intake

Card enrichment and cross-source measurement identity remain separate work.
The OpenPLBind curation, primary article, RCSB instance and any matching
curated activity each have their own provenance. A future cross-source intake
can link them when the evidence establishes one reported measurement.
[Sabueso source-access contract](../SOURCE_ACCESS.md)

The publisher advertises free use including commercial use and requests
citation. A separate named redistribution license for the OpenPLBind
metadata remains to be confirmed. The original PDB archive files use wwPDB's
CC0 terms. OpenPLBind's derived exports use their own declared preparation
scope. ChEMBL's attribution and share-alike terms apply to its data. The
assessment bundle retains source locators and fingerprints for follow-up
and leaves delivery of the upstream files to the original providers.
[OpenPLBind terms and citation](https://scinetics.ai/OpenPLBind/) ·
[wwPDB usage policy](https://www.wwpdb.org/about/usage-policies) ·
[ChEMBL data release](https://www.ebi.ac.uk/chembl/)
