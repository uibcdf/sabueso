# Finding reported ligands and interpreting their sites

Review for [#10](https://git.uibcdf.org/MolI/sabueso/issues/10) and
[#23](https://git.uibcdf.org/MolI/sabueso/issues/23), 2026-12-14 in Mexico City.
The [registry](../sources/registry.yaml) records adoption status. This review
proposes work for the [protein activity plan](protein_sites_and_activity.md).
See the [user guide](../../docs/content/user/bioactivities.md) for existing
Sabueso functionality. A successful provider query below does not enable
a new Card property.

## What one ligand can tell us

For [TcTIM](https://www.uniprot.org/uniprotkb/P52270/entry), starting at
[1TCD](https://www.rcsb.org/structure/1TCD) alone would miss the BTS complex.
The question about ligands of a protein spans multiple deposits and studies.
These observations concern BTS, also known as compound 8 in the original paper.

| Question | Answer and scope |
| --- | --- |
| What was observed? | [1SUX](https://www.rcsb.org/structure/1SUX) includes a BTS instance at the dimer interface, author chain B residue 401, label asym ID J. |
| Which residues belong to the site? | [PDBe interactions](https://www.ebi.ac.uk/pdbe/api/pdb/bound_molecule_interactions/1sux/bm8) involve Arg71 and Phe75 of A and Tyr102 of B. Keep two water contacts separate. [Q-BioLiP](https://yanglab.qd.sdu.edu.cn/Q-BioLiP/) BL554375, site BS06 in assembly 1, lists Arg71 and Tyr102. Both definitions survive. |
| How was the site classified? | [ROAD](https://github.com/WeiVen-Tee/ROAD-database/tree/7b22ebc2abc6b7cf2fbeea1a1a17f1178deca9d8/ROAD_DATA) identifies the same three protein residues as PDBe. Its minimum distance to its functional residue set is 6.62 Å, above its 5 Å threshold for the allosteric class. |
| What effect was reported? | [BRENDA 662625](https://www.brenda-enzymes.org/literature.php?e=5.3.1.1&r=662625) cites the [2004 study](https://pubmed.ncbi.nlm.nih.gov/15321726/). Its authors report loss of activity associated with perturbation of the interface. They distinguish one molecule seen in the crystal from the two binding events implicated in inactivation. |
| What was measured? | [ChEMBL activity 24815542](https://www.ebi.ac.uk/chembl/api/data/activity/24815542.json) reports IC50 of 33 µM for CHEMBL1161789. BindingDB 50597989 also reports 33 µM with the [2022 publication](https://pubmed.ncbi.nlm.nih.gov/35189560/). Neither row supplies a Kd. RCSB relays a BindingDB value. Keep its source attribution. |

The site classification, the effect reported in a paper and the quantitative
assay have different support. Preserve them separately even when the ligand
identity is exact. [The entry measurement reader](../SOURCE_ACCESS.md#rcsb-entry-measurements)
now retains the BindingDB attribution and component contacts for 1SUX.
For the converse case, [methylbrevifolin carboxylate](https://pubmed.ncbi.nlm.nih.gov/19733070/)
(CHEMBL567076) has a [Kd of 10.4 µM](https://www.ebi.ac.uk/chembl/api/data/activity/3011879.json)
and an [IC50 of 6.5 µM](https://www.ebi.ac.uk/chembl/api/data/activity/3011871.json)
in distinct assays. The captured structures provide no linked site for it.
A modeled pose in the literature needs its own qualification.

## Protein to tested compounds

The public readers below ran against the live services. The target is
[CHEMBL5834](https://www.ebi.ac.uk/chembl/api/data/target/CHEMBL5834.json).
Check the target and assay assignments on every refresh.

```python
from sabueso.tools.db import bindingdb, chembl, pubchem_bioassay

bdb = bindingdb.get_affinities("P52270")["record"]
activities = chembl.get_bioactivities("CHEMBL5834")["record"]["activities"]
assays = pubchem_bioassay.get_assays("P52270")["record"]
```

- [BindingDB](https://bindingdb.org/rest/getLigandsByUniprots?uniprot=P52270&cutoff=100000000&response=application%2Fjson)
  returned 17 IC50 measurements for 16 monomer identifiers from three
  publications. This request used the client's 100,000,000 nM cutoff and
  5,000-row limit. No Ki or Kd appeared in this response. Other targets can
  have different endpoints and coverage.
- [ChEMBL 37](https://www.ebi.ac.uk/chembl/api/data/activity.json?target_chembl_id=CHEMBL5834&limit=1000)
  returned 493 rows for 256 tested molecule identifiers. Of 471 inhibition
  entries, 185 were undetermined. The 21 IC50 entries cover 20 identifiers
  and include one lower bound. One entry measures Kd. The existing report
  retains nine tested forms with an explicit inhibitor action. A tested
  compound need not be a binder.
- [PubChem BioAssay](https://pubchem.ncbi.nlm.nih.gov/rest/pug/assay/target/accession/P52270/concise/CSV)
  returned 493 rows. All 13 assay summaries name ChEMBL as depositor and the
  set of source identifiers equals the 13 ChEMBL assay IDs. Compare original
  records before counting studies. Check other depositors on other targets.

The live BindingDB row multiset matched the [fixture](../../temp_data/bindingdb/P52270.json).
ChEMBL activity IDs, forms, endpoints, relations, values and units matched
the [separate offline TSV](../CHECKPOINT.md#tctim-ligands-and-activity).
For each BindingDB row in that TSV, look for a ChEMBL row with the same
endpoint, relation, value, unit and PMID. All 17 have a candidate. Requiring
the same `ligand` key leaves 15. BindingDB 50597991 and CHEMBL5198783 have
different chemical keys. BindingDB 50597994 corresponds to CHEMBL5221269,
the parent of CHEMBL5172018, which was the form tested. The
[December comparison](../CHECKPOINT.md#tctim-tested-forms-and-conjugate-acids)
now checks each of the 278 source identifiers, including the distinct
keys of 50597994 and CHEMBL5172018.

Treat these matches as a diagnostic. Under `measurement_identity@2` only
an explicit, resolved copy relationship joins records. The REST response
omits the acquisition source. For deeper comparisons use the existing
[BindingDB mirror](../../sabueso/tools/db/bindingdb_mirror.py) when supplied,
preserving the release, source, reactant set and original identifiers.
Keep the [terms for imported records](https://www.bindingdb.org/rwd/bind/info.jsp).

## Protein to sites, enzyme roles and reactions

1. [PDBe](https://www.ebi.ac.uk/pdbe/api/uniprot/ligands/P52270) lists BTS,
   SO4, HEX, PGE, PEG and GOL. The six direct interaction records have empty
   `acts_as` arrays. Follow [sites](https://www.ebi.ac.uk/pdbe/api/pdb/entry/binding_sites/1sux/1)
   and [bound molecules](https://www.ebi.ac.uk/pdbe/api/pdb/bound_molecules/1sux)
   to the exact instance. [Q-BioLiP](https://doi.org/10.1093/gpbjnl/qzae001)
   marked BTS relevant and seven sulfate instances in 1SUX irrelevant in
   its PDB ID export. Retain sulfate observations. Preserve source-specific
   membership and show any differences between sets.
   [LIGYSIS](https://www.compbio.dundee.ac.uk/ligysis/results/P52270/1)
   supplies three site clusters for segment 1. A cluster requires a supported
   mapping before attribution to a ligand instance.
2. The [UniProt reaction](https://www.uniprot.org/uniprotkb/P52270/entry)
   links to [Rhea 18585](https://www.rhea-db.org/rhea/18585). Retain the
   [reaction-level ChEBI references](../CHECKPOINT.md#uniprot-reaction-references)
   (57642 and 59776) with the reaction ID. The UniProt list gives
   neither a side for each compound nor a mapping to a bound PDB
   component. [Rhea](../CHECKPOINT.md#direct-rhea-and-chebi-lookup)
   now verifies sides from the graph and supplies roles on directional
   records only.
3. [BRENDA](https://sparql.dsmz.de/brenda) can answer a new question online
   without the full JSON download. The exploratory query below predates
   the [accession-specific reader](../sources/NATIVE_ACCESS_REFERENCE.md).
   It used the [public endpoint](https://sparql.dsmz.de/api/brenda)
   with `format=json`. Check for truncation before declaring coverage.

```sparql
SELECT DISTINCT ?enzyme ?role ?effect ?compound ?label WHERE {
  ?enzyme <https://purl.dsmz.de/schema/hasIdentifier> <http://purl.uniprot.org/uniprot/P52270> .
  ?role ?effect ?enzyme ;
        <https://purl.dsmz.de/schema/refersToCompound> ?compound .
  OPTIONAL { ?compound <http://www.w3.org/2000/01/rdf-schema#label> ?label }
}
ORDER BY ?role LIMIT 100
```

All four edges referred to enzyme 294748 via `inhibits`. Compounds 107236,
1690, 64951 and 80996 were DL-glycidol phosphate, S-methyl methanethiosulfonate,
bromohydroxyacetone phosphate and BTS respectively. The
[EC inhibitor table](https://www.brenda-enzymes.org/all_enzymes.php?ecno=5.3.1.1&table=Inhibitors)
had 49 T. cruzi rows including expanded detail. Only four showed P52270.
Keep the other 45 at the organism and enzyme-class scope. Names and counts
do not establish distinct chemical identities.

A second query counting distinct objects by predicate on each inhibitor
resource found 45 enzyme links and 49 reference links for 1690, versus one
of each for 80996. Joining every citation to every enzyme would create
unsupported attributions. Retain the role assertion and the actual scope
of its references. Require an explicit link for a paper-specific statement.

The [compound queries](../CHECKPOINT.md#brenda-compound-identities) add
the native structure links. Only 80996 supplies a unique structure with
standard descriptors among these four responses. Keep the complete set
of links before testing whether any record can be identified.

[SABIO-RK](https://doi.org/10.1093/nar/gkag1118) has a working
[OpenAPI document](https://sabiork.h-its.org/openapi/export-api.json).
The [P52270 export](https://sabiork.h-its.org/export-api/sabio/kinlaw-entry/json?q=UniprotID%3AP52270&pageSize=10)
returned three records from [one paper](https://pubmed.ncbi.nlm.nih.gov/12641463/).
3497 describes the wild-type homodimer, 3499 a mixed P52270/P04789 complex
and 3500 a mutant. The mixed record also carries a wild-type label. Read
the entire composition and construct description. The records include Km
and kcat, which answer a different question from Kd or Ki. Respect the
[HITS terms](https://sabiork.h-its.org/ui/terms).
The older service returned an HTML application page here. Check media type,
schema, pagination and accession before interpreting a result.

## Where the allostery resources fit

- **[ROAD](https://doi.org/10.1002/pro.70845)** now has a
  [versioned reader](../SOURCE_ACCESS.md#road-nonredundant-sites). Its [published CSV](https://github.com/WeiVen-Tee/ROAD-database/blob/7b22ebc2abc6b7cf2fbeea1a1a17f1178deca9d8/ROAD_DATA/nonredundant_sites_annotated_enriched.csv)
  contains 27,164 nonredundant site rows. Exact `uniprot_ac` P52270 yields
  `1SUX_B401BTS`. The [field definitions](https://github.com/WeiVen-Tee/ROAD-database/blob/7b22ebc2abc6b7cf2fbeea1a1a17f1178deca9d8/ROAD_DATA/nonredundant_sites_annotated_enriched_fields.txt)
  separate ligand contacts from mapped functional residues. Keep the
  ligand neighborhood (4.5 Å) distinct from the shortest heavy-atom
  distance between the two residue sets. The functional set here includes
  positions 96 and 168 on both chains in PDB numbering. Preserve the
  source label and method before any coordinate projection. Verify data
  terms separately from code licensing. No coordinate archive is required
  for the lookup.
- **[ASD](https://doi.org/10.1093/nar/gkad915)** could supply modulators,
  site annotations and reported mutations. Distinguish recorded sites
  from potential sites and keep versions per artifact. The
  [download conditions](https://mdl.shsmu.edu.cn/ASD/module/download/js/download.js)
  still require application and restrict third-party distribution.
  Revisit with an authorized input. Coverage of P52270 remains unknown.
- **[ASBench](https://doi.org/10.1093/bioinformatics/btv169)** supplies
  235 Core sites and a 147-site Core-Diversity subset derived from ASD.
  The [catalogue](https://mdl.shsmu.edu.cn/asbench/module/download/download.js)
  also states research-only and redistribution restrictions. Consider
  these sets and [AlloBench](https://doi.org/10.1021/acsomega.5c01263)
  for site recovery in AlloMT and mapped site comparison in BindingMT.
  Check for shared structures, families and training examples, including
  ASD ancestry, before calling a benchmark independent.
- **[PASSer](https://passer.smu.edu/tutorial/)** ranks FPocket candidates.
  AlloMT already considers it as a comparator. Its [API](https://passer.smu.edu/apis/)
  documents all chains by default. Confirm the actual assembly, chain
  labels, model, score semantics and pocket coverage on reception. The
  ranking model gives relevance scores. Keep predictions separate from
  measured ligand records. No remote prediction was requested.
- **[Enamine ALK-5](https://enamine.net/compound-libraries/targeted-libraries/kinase-library/allosteric-kinase-library)**
  contains 5,840 kinase-focused screening candidates selected using docking
  and visual review. Catalog membership gives no target-specific binding
  result. A licensed library could be an explicit modeling input for
  BindingMT. For reported kinase complexes Sabueso already reads
  [KLIFS](https://klifs.net/). TcTIM is an isomerase.

## December 15 coverage check

The three [OpenPLBind v2 files](openplbind_source_assessment.md#release-identity-and-publication-lookup)
matched their pinned hashes on a fresh download. The local reader verified
7QC5, 7U2Z and 7LA9. None of the seven PDB references on the P52270
fixture (1CI1, 1SUX, 1TCD, 2OMA, 2V5B, 3Q37 and 4HHP) had a selected row
in that edition. This finding only describes the queried release.

[PLBD](https://plbd.org/db/) distinguishes intrinsic binding parameters
and focuses on carbonic anhydrases and heat shock proteins. Keep its
quantities separate from assay values without matching experimental scope.
The [Guide to Pharmacology access policy](https://www.guidetopharmacology.org/gtopdbAccessPolicy.jsp)
requires registration and distinguishes commercial use. Retain its CC BY-SA
4.0 scope and attribution separately. No account or data request was made.
[IntEnzyDB](https://pmc.ncbi.nlm.nih.gov/articles/PMC10335264/) is a lead
for comparisons with matched substrate, pH and temperature. Its matching
criteria alone cannot establish an explicit comparator in a publication.

## Other sources worth comparing

These are screening recommendations from the documentation. No additional
P52270 measurements were established from this group.

| Need | Candidate and next check |
| --- | --- |
| Additional measured interactions | [Drug Target Commons](https://doi.org/10.1093/database/bay083) offers assay annotations. Its site timed out in this review. [PLBD](https://doi.org/10.1093/database/baad040) distinguishes intrinsic thermodynamic and kinetic quantities. Check target coverage and comparability of observables. |
| Curated pharmacology | [Guide to Pharmacology](https://www.guidetopharmacology.org/webServices.jsp) merits an authorized API comparison. Check target, complex and species scope. [DrugCentral](https://drugcentral.org/) is already available for its registered subset. |
| Experimental complex plus affinity | Prefer checking [OpenPLBind](https://scinetics.ai/OpenPLBind/) using the existing supplied-file reader. Check release, terms and exact instance for [PDBbind+](https://www.pdbbind-plus.org.cn/) and upstream attribution in [PLINDER](https://plinder-org.github.io/plinder/dataset.html). |
| Coverage audits | [Papyrus](https://doi.org/10.1186/s13321-022-00672-x) and [Probes & Drugs](https://www.probes-drugs.org/data_sources) combine upstream sources. [BioLiP3](https://pubmed.ncbi.nlm.nih.gov/42988745/) distinguishes experimental structures, computational models and literature intake. Preserve upstream lineage across all three. |
| Other molecular classes | Evaluate [GPCRdb](https://docs.gpcrdb.org/ligands.html) for receptor ligands and [R-BIND](https://pubmed.ncbi.nlm.nih.gov/35594415/) for small molecules interacting with RNA. Each needs its own target identity and activity controls. |

## Proposed implementation order

1. Implemented the [BRENDA accession query](../../tests/tools/test_brenda_modulators_offline.py).
   It retains unresolved compounds, role IDs, predicate, enzyme ID and
   references shared by enzyme and role. The species-only inventory
   stays outside this query. ChEMBL, BindingDB and PubChem retain
   independent chemical and measurement identities.
2. Implemented a versioned [ROAD reader](../../tests/tools/test_road_offline.py)
   for supplied and online tables. The [1SUX comparison](../CHECKPOINT.md#tctim-ligands-and-activity)
   uses the HTML locator alongside the Q-BioLiP CSV. The [Q-BioLiP reader](../../tests/tools/test_q_biolip_offline.py)
   checks both responses and retains the two residue axes. Ten original
   searches include repeated copies and multi-accession assemblies.
   A possible site Tile should keep a source ID,
   structure and assembly scope, ligand instance, residue axes, mapping
   status, definition, assertion IDs and release. Keep measured effects
   independently addressable.
3. Validated the [restricted SABIO-RK reader](../SOURCE_ACCESS.md#sabio-rk-kinetic-laws)
   against all three construct scopes. [Compound checks](../CHECKPOINT.md#sabio-rk-participant-identities)
   link each selected participant by native key or a cited CID with the
   identical standard InChI. Linking kinetic measurements to
   individual sequence changes still needs direct support. Keep failure,
   unqueried source, partial results, unlinked site and explicitly measured
   absence of an effect distinct. Require fixture and disconnected replay
   controls for each adopted reader. Bare getters must remain local.

For cross-component comparison, BindingMT can compare the mapped contacts
on 1SUX using explicit atom and residue definitions. AlloMT can compare
recovery of this region with `evaluate_site_recovery`. Mapping to 1TCD
requires verified correspondence for both chains. Avoid using the same
site both to select candidates and to validate the selection.

## Recheck identifiers

The source reads above used public identifiers. These digests identify
reviewed responses for comparison on refresh. They do not imply that
a provider will return byte-identical responses or grant redistribution.
The [existing shared capture](../README.md#shared-development-data) has
its own scope. It excludes the live BindingDB query in this review.

| Object | Digest |
| --- | --- |
| BindingDB REST response | SHA-256 `76d86a4f1629e4b15cd76c8cbaa1b2e7200cc1e37afd609c32fc7560c88f5dfb` |
| BRENDA SPARQL JSON | SHA-256 `ed039518f33266247f5b567f0c9c83742c1b4ca06a2096314cb027826c7a0a5f` |
| SABIO-RK JSON with pageSize 10 | SHA-256 `114db5f79179f34fdd02d2717c51c33921ef610dfd2743d4ceaf607a4bc2c889` |
| ROAD nonredundant site CSV | Git blob `692db72cbbcdfd7f44f0d2b0fa29bb10dd66164a` |
| Q-BioLiP CSV from PDB ID 1SUX | SHA-256 `548aff35f08d704258a78601f355a473d07775b4035a203b796d2b869e19ae88` |
| PDBe interactions for 1sux/bm8 | SHA-256 `9a93da201770abca6de230264165ac316ea36c28d1206687d87c11fd2b2ca4d1` |
