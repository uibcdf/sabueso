---
summary: Identify Tile types Sabueso can define from existing readers, mappings and captured records.
issue: https://git.uibcdf.org/MolI/sabueso/issues/156
status: open
opened: 2026-12-06
verification: inspected
area: [architecture, source-access, public-api, explorer]
---

# Which Tiles can Sabueso define now?

The [transition plan](card_deck_tile_transition.md#implementation-order-and-acceptance)
starts with the PDB entry. The initial survey identified eleven profiles with a
direct lookup by subject and four with records retained inside another query.
A second pass adds five distinct subjects with captured examples. All twenty
are design candidates. The current public API returns the source records,
Cards or views described below.

We screened the public readers and the [registry](../sources/registry.yaml),
which lists 150 resources, including 84 in use at the inspected revision.
Some sources contribute only cross-references through another source. We
verified examples from both surveys offline. This study prioritizes subjects
with an independent scientific question and a demonstrable reading path.

## What qualifies a subject

A profile must specify what one Tile identifies, which native identifier and
revision support it, which fields belong to it and which facts depend on an
association. Each field retains its source assertions and applicable terms.
An assay result, for example, depends on the tested molecule, target, assay
and observation. Showing it from an assay Tile preserves all four.

Use a stable subject reference and a distinct pin for an exact captured
state. Store the provider release, record revision, retrieval time and capture
fingerprint in their respective roles. An unknown record revision can coexist
with a reproducible capture. Resolve aliases through source-stated identity.
Return the original candidates on ambiguity. A reverse link must identify
the scope searched and keep the original relationship direction and support.
A Tile may have no resolved molecular links in a particular capture.

## Directly addressable subjects

### Six general-purpose profiles

| Proposed kind | Subject and own fields | Molecular association and first acceptance case |
| --- | --- | --- |
| PDB entry | One deposition by PDB accession. Retain method, resolution with its unit, deposition metadata, declared entities, assemblies and citation in the acquired scope. Use an archive revision where supplied. | `1TCD` links to `P52270` through deposited entity 1, chains A/B and their mapping. Check the independently documented revision 1.4 separately from the GraphQL response. The same `1KLG` Tile serves several molecular Cards with different chain scopes. [Entry reader](../../sabueso/tools/db/rcsb.py) · [#156 fixtures and coverage](pdb_entity_deck.md#acceptance) |
| Disease | One MONDO concept. Retain names, definition, synonyms, parents, stated equivalences, other cross-references, obsolescence and ontology release. | `MONDO:0014221` and a source-stated equivalent reach the same disease. Association type and supporting source belong to the link with a protein or drug. Keep related IDs and replacement candidates explicit. [MONDO reader](../../sabueso/tools/db/mondo.py) · [Existing disease behavior](../../tests/core/test_disease_cards_offline.py) |
| Publication | One identified bibliographic work. Retain native identifiers, title, authors, journal, dates and declared licence. Bind another identifier only on an unambiguous supported match. | The Europe PMC record links PMID `40832834`, `PMC12400196` and DOI `10.1107/s2053230x25006454`. A PDB primary citation, an assay document and a text-mined mention are different relationships. Multiple matches and truncated results preserve the candidates. The service version belongs to the lookup. [Article reader](../../sabueso/tools/db/europepmc.py) · [Identity and citation cases](../../tests/core/test_article_metadata_offline.py) |
| Registered clinical study | One ClinicalTrials.gov study by NCT ID. Retain registered title, study type, status, phases, dated updates, interventions and cited references when available. | For `NCT00123916`, read the registry and its references separately. A ChEMBL indication can cite the trial. An intervention name alone does not identify a compound, and a citation alone does not establish an outcome. [Registry reader](../../sabueso/tools/db/clinicaltrials.py) · [Clinical relationships](../../sabueso/mappings/clinical.py) |
| Taxon | One NCBI Taxonomy node. Retain TaxID, scientific name, rank and stated lineage, with partial ancestor records where applicable. | `353153` is a strain with species ancestor `5693`. A protein's stated source organism links to the appropriate node. A strain and its species must open distinct Tiles. [Taxon reader](../../sabueso/tools/db/ncbi_taxonomy.py) · [Taxonomy cases](../../tests/core/test_ncbi_taxonomy_offline.py) |
| Gene locus record | One NCBI Gene record by GeneID. Retain symbol, locus tag, taxon, status and update date when stated. A DNA molecule remains a molecular Card. | GeneID `3550449` lists both `P52270` and `Q4DV43` as products. Following either link must preserve the two distinct protein identities. A shared symbol supplies no equivalence. [Gene reader](../../sabueso/tools/db/ncbi_gene.py) · [Product identity cases](../../tests/core/test_ncbi_gene_offline.py) |

### Five narrower profiles with an existing reader

These can use the same Tile contract when a user workflow needs them. Rights,
scientific coverage and identity apply to the selected source and record.

| Proposed kind | Direct fixture and own fields | Limit on the association |
| --- | --- | --- |
| Complex Portal declaration | `CPX-2158` describes one database declaration with its names, species and three participant occurrences, including native stoichiometry. | Link the declared participants with their roles. Keep repeated participants and distinguish the CPX declaration from a particular deposited assembly or a pairwise interaction. [Complex reader and participant cases](../../tests/tools/test_complex_portal_offline.py) |
| Enzyme class | BRENDA EC `5.3.1.1` provides the native EC URI, labels, names and descriptions. Keep repeated or conflicting RDF values and an unstated revision. | The class describes an enzymatic activity. Assignment of that activity to a protein needs its own support. [Class mapping](../../sabueso/mappings/brenda.py) · [EC cases](../../tests/tools/test_brenda_offline.py) |
| Classified domain record | CATH `1htiA00` on release route `v4_4_0` has native domain ID, classification, sequences and segments. Preserve the case of the chain and the requested release. | The deposited numbering and CATH sequence axes belong to the record. Projection onto a canonical protein requires a residue mapping. [Domain reader cases](../../tests/tools/test_cath_offline.py) |
| Proteomics dataset record | PRIDE `PXD013616` has project title, depositor metadata, methods, native licence and publication pointers. | A dataset can be opened before any Card is associated. A project-level disease, tissue or publication supplies no protein identification. [PRIDE mapping](../../sabueso/mappings/pride.py) · [Project fixture](../../tests/tools/test_pride_offline.py) |
| Cell model record | DepMap `ACH-000019` selects MCF7 from `Model.csv` in release 24Q4, article version 1. Use the mapped model fields and retain the release-artifact identity. | This row describes the cell model. A gene effect or treatment response needs a separately supported measurement involving that model. [Model mapping](../../sabueso/mappings/depmap.py) · [Release fixture](../../tests/tools/test_depmap_offline.py) |

## Subjects definable from a captured context

Each example has a native ID and enough material for a typed Tile from a
known capture. It can subsequently be opened by its stored pin. A fresh
lookup by native ID needs its own acquisition contract or a bound supplied
record. Scope and missing fields travel with the Tile.

| Proposed kind | What the capture supports today | What a broader lookup needs |
| --- | --- | --- |
| Biochemical assay | In the ChEMBL 37 capture for target `CHEMBL5834`, activity `24815542` names assay `CHEMBL5138431`, molecule `CHEMBL1161789` and document `CHEMBL5137001`. The document names PMID `35189560`. Retain assay organism and parameters as stated, target-assignment confidence on its association, and the measured value on the activity. | The client captures assay context with activities. The public `get_bioactivities()` projection exposes the activity rows. A direct assay lookup must bind the ID to the assay record type, even though molecules, assays and documents share the CHEMBL prefix. Keep a PubChem AID and any declared depositor copy explicitly related. [ChEMBL client](../../sabueso/tools/db/chembl.py) · [Assay capture](../../temp_data/chembl/CHEMBL5834.json) · [Explorer return journey](../../tests/explorer/test_workspace_scope_offline.py) |
| Pathway or reaction event | The Reactome mapping for `P60174` in release 97 identifies pathway `R-HSA-70171` and reaction `R-HSA-70454`. Preserve native event kind, name, species, inference flag and available pathway ancestors. | The reader starts from a protein. Only its observed participation is in scope. A complete participant list needs a direct event reader. WikiPathways WP IDs keep their source and revision when present. [Reactome mapping](../../sabueso/mappings/reactome.py) · [WikiPathways lookup](../../sabueso/tools/db/wikipathways.py) |
| Predicted model record | The AlphaFold DB response for `P52270` contains `AF-P52270-F1`, native model version 6 and the supplied range. Keep model identity, version, confidence summaries and links. | The current lookup is by protein accession. Bind the selected model and input sequence scope before opening a model-specific Tile. Coordinates and a PDB deposition have their own identities. [Prediction reader](../../sabueso/tools/db/alphafold.py) · [Per-model version cases](../../tests/core/test_alphafold_acquisition_offline.py) |
| Sequence cluster | UniRef identifies `UniRef90_P52270` in the protein's cluster response and has a client for cluster members. Retain level, source release, stated count and the retrieved membership scope. | A public cluster lookup must qualify one cluster's metadata, member pagination and truncation. Cluster membership supplies a relationship between records and never merges molecular Cards. [UniRef reader](../../sabueso/tools/db/uniref.py) · [Distinct protein cases](../../tests/core/test_uniref_offline.py) |

## Five additional profiles

These examples identify the smallest reusable subject and a test for opening
it independently. PDB-REDO can already be queried by deposit. The other four
can first be selected from an enclosing entry, query, release or export. A
stored Tile must say how its source was acquired and which part was selected.

| Proposed kind | Subject and fields the source supplies | First acceptance case |
| --- | --- | --- |
| Deposited assembly declaration | One assembly ID within a PDB entry, pinned with the parent revision. Retain the declared asym IDs, operator expressions and operators. The parent entry and the molecular participants can link to it within their stated scope. | On `2V5B` revision 1.5, assemblies `1` and `2` both list A and B. The first gives operator expression `1,2` and the second gives `1`. Reopen both independently and preserve exactly which was cited. Physical contacts would need separate support. [Native assembly cases](../../tests/core/test_rcsb_assembly_generation_offline.py) |
| PDB-REDO refinement record | One PDB-REDO record for a deposit, with the exact entry and versions responses bound together. Retain the factors at each refinement stage, the pipeline context and the reported input/software versions. | For `1CBS`, recover the deposited, baseline, restrained and final factors after reopening. Pipeline version `8.22` is stated. The databank record revision is unknown. The association with the PDB entry must preserve that distinction. [Source reader](../../sabueso/tools/db/pdb_redo.py) · [Stage mapping](../../sabueso/mappings/pdb_redo.py) |
| Curated interaction record | One source-assigned interaction accession. An IntAct MITAB page queried by protein supplies native interaction IDs, participant occurrences, interaction type, method, publication and any complex expansion or negation. Keep every supporting row and the page's coverage. | In the `P60174` capture, `intact:EBI-733619` cites PMID `16169070`. Recover the same source record from a participant and its publication when both links are known. Repeated rows retain their locators. Keep spoke-expanded observations at the scope stated by the source. [Interaction mapping](../../sabueso/mappings/intact.py) · [Occurrence cases](../../tests/tools/test_intact_offline.py) |
| Dataset tissue category | One GTEx `tissueSiteDetailId` in a named dataset. Retain the display name, broader tissue site, ontology ID and IRI as supplied. A measurement uses the category through its own supported association. | In `gtex_v10`, `Brain_Cerebellum` and `Brain_Cerebellar_Hemisphere` both map to `UBERON:0002037`. Save both categories and reopen the one originally used by the measurement. [GTEx reader](../../sabueso/tools/db/gtex.py) · [Distinct tissue cases](../../tests/core/test_gtex_offline.py) |
| Regulatory designation record | One agency's source page for an orphan designation. In the EMA export retain the native page URL, designation number, status, date, named substance and intended use as stated. A disease or molecular identity requires a supported mapping. | `EU/3/23/2858` selects two distinct EMA pages. A number lookup must return both candidates, and a page lookup must reopen the exact one. A withdrawn designation retains its own status. Marketing authorisation is a separate regulatory decision. [EMA mapping](../../sabueso/mappings/ema_orphan.py) · [Designation cases](../../tests/tools/test_ema_orphan_offline.py) |

## Subjects to revisit

- **Ontology terms and protein families.** GO and Rhea currently arrive through UniProt cross-references. The InterPro site reader starts from residues on a supplied protein, and the HPO reader returns gene annotations. Keep term IDs, names and assignments on supported links. A glossary Tile for a term or family needs a native definition and a versioned identity example. [Source registry](../sources/registry.yaml) · [InterPro reader](../../sabueso/tools/db/interpro.py) · [HPO reader](../../sabueso/tools/db/hpo.py)
- **Variants and sites.** A variation record, a genomic allele, a protein sequence change and a residue on a deposited chain can refer to different things. Choose one subject and its reference axis before exposing a general variant or site Tile. MetalPDB already offers a narrower native site record. Its original is a separate local qualification case. [ClinVar mapping](../../sabueso/mappings/clinvar.py) · [MetalPDB reader](../../sabueso/tools/db/metalpdb.py) · [Fixture delivery](../sources/fixture_delivery.json)
- **Assay target records.** A ChEMBL target accession belongs to a target assignment. Mapping that assignment to an individual protein needs its own support. Revisit a target-record Tile when a direct target definition and its components can be opened independently, including an indirect assignment. [Target scope](../pending_bugs/bioactivity_target_scope.md)
- **Measurements, source rows and classifications.** Keep a measured quantity, its unit, experimental scope and source row addressable under the existing measurement rules. Likewise, PDBe validation values can be read in the context of the relevant deposit. Promote a separate record when a workflow needs its own identity and revision. A small molecule's CCD, ChEMBL and PubChem identifiers can already support one molecular Card. [Measurement identity](assay_aware_measurement_correspondence.md) · [Molecule identity](../../sabueso/mappings/molecule_identity.py)

## Verification

On 2026-12-06, Python 3.14.10 in `MolI_dev@3.14` opened the eleven direct
examples with the repository fixture clients and socket connections disabled.
The same check followed the four context-bound examples and inspected their
native identifiers. Sabueso was editable at
`5dbc80376fa76ce5c7828340f44a41e2e1694c04`. The following existing offline
selectors passed **26/26**. The Explorer case intentionally retained one of
493 ChEMBL rows and emitted the corresponding coverage warning.

<details>
<summary>Reproduce the source and navigation checks</summary>

```bash
python -m pytest -q -m "not online" --receptor=llm \
  tests/core/test_entity_resolver_offline.py::test_pdb_complex_relates_every_protein_it_contains \
  tests/core/test_disease_cards_offline.py::test_a_related_xref_is_never_identity \
  tests/core/test_article_metadata_offline.py::test_source_stated_identity_queries_complete_citation_and_service_version \
  tests/core/test_article_metadata_offline.py::test_partial_and_multiple_matching_metadata_are_retained_but_not_bound \
  tests/core/test_clinicaltrials_acquisition_offline.py::test_real_public_references_then_explicit_article_metadata_preserve_workflow_bibliography \
  tests/core/test_ncbi_gene_offline.py::test_ncbi_gene_lists_both_entries_as_products_of_one_gene \
  tests/core/test_ncbi_taxonomy_offline.py::test_a_strain_and_its_species_are_related_exactly \
  tests/explorer/test_workspace_scope_offline.py::test_saved_publication_opens_exact_assay_and_returns_to_article \
  tests/core/test_pubchem_bioassay_offline.py::test_a_copy_never_votes_when_its_original_is_there \
  tests/core/test_reactome_offline.py::test_pathways_and_reactions_keep_reactomes_hierarchy \
  tests/tools/test_complex_portal_offline.py::test_native_complex_and_all_participants_keep_original_source_context \
  tests/tools/test_pride_offline.py::test_native_project_preserves_protocols_cv_terms_licence_and_all_original_context \
  tests/tools/test_brenda_offline.py::test_originals_keep_ec_identity_systematic_names_and_unknown_revision \
  tests/tools/test_cath_offline.py::test_full_native_domain_summary_retains_support_without_protein_identity \
  tests/tools/test_depmap_offline.py::test_full_original_public_release_hash_metadata_grant_and_mcf7_context \
  tests/core/test_alphafold_acquisition_offline.py::test_native_per_model_versions_and_missing_latest_version_are_not_inferred
```

</details>

For the five additional profiles, fixture readers opened `2V5B`, PDB-REDO
`1CBS`, the IntAct page for `P60174`, `gtex_v10` and the two EMA pages for
`EU/3/23/2858` in the same environment with socket connections disabled. The
check reproduced the identifiers, assembly operators, four refinement stages
and identity distinctions in the table. The selected repository-input tests
passed **10 cases**. Pytest skipped the two PDB-REDO cases because their
module also covers protected local originals. The full local-input preflight
requires originals absent from this checkout. The two repository-delivered
PDB-REDO responses and their mappings were checked directly. These checks
exercise existing source behavior. Tile construction and saved navigation are
the proposed implementation tests.
[Fixture delivery scopes](../sources/FIXTURE_DELIVERY.md)

<details>
<summary>Reproduce the second survey's test selection</summary>

```bash
python -m pytest -q -m "not online" --receptor=llm \
  tests/core/test_rcsb_assembly_generation_offline.py::test_native_parent_revision_order_and_support_survive_mapping \
  tests/core/test_rcsb_assembly_generation_offline.py::test_alternative_generators_are_not_resolved_from_descriptive_polymer_counts \
  tests/tools/test_structural_context_recovery_offline.py::test_pdb_redo_native_stages_versions_and_unknown_record_revision_are_detached \
  tests/tools/test_structural_context_recovery_offline.py::test_pdb_redo_null_zero_and_unstated_factors_remain_distinct \
  tests/tools/test_intact_offline.py::test_full_native_page_preserves_all_columns_and_distinct_interaction_semantics \
  tests/tools/test_intact_offline.py::test_self_interaction_and_repeated_native_record_occurrences_survive \
  tests/core/test_gtex_offline.py::test_get_tissues_returns_gtex_s_table \
  tests/core/test_gtex_offline.py::test_two_tissues_sharing_a_term_stay_two_tissues \
  tests/tools/test_ema_orphan_offline.py::test_full_native_export_retains_duplicates_dates_and_original_page_identity \
  tests/tools/test_ema_orphan_offline.py::test_withdrawn_designation_does_not_create_drug_or_protein_intervention
```

</details>
