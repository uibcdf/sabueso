# Sabueso — Public API

## Ask about a protein and one tested form

Use the [protein questions guide](../docs/content/user/protein_questions.md)
and [executable example](../examples/user_journeys/protein_questions.py).
`ligand` applies to the four relevant Card tables and the corresponding
getter properties. Discover them with `describe_property` and check
`optional_inputs`. On a reusable query, supply the ligand, molecular
system, source policy or target Deck when binding the query.

`proteins.at_groups` preserves requested local order and gaps.
`Tile.review_interface` requires the selected PISA Tile, exact parent
entry, checked protein and the three original EPPIC responses.
`KnowledgeQuery.capture` composes locally on UniProt Cards. Each role's
detailed answers use packet notation. `reading.save(store, name)`
returns a Deck pin for `store.load_reading(pin)`. An ordinary packet
continues to use `store.save_packet` and `store.load_packet`.

`capture(deck=...)` accepts a mixed inventory. Inspect `input_deck`,
`role_indices` and `groups` on the result. The optional `ligand_deck`
and independent `tiles` keep their own scope. Reopen a property with
`reading.get(role="subject", ligand_profiles=True, output="both")`.
`list_properties()` lists the captured names. `summary()` shows status
and counts by role. Its `packet_query` describes the original packet.
`missing_inputs` lists missing capture prerequisites per saved view.
An empty list says nothing about source coverage or the result.
The comparison's endpoint indices point into
the captured profiles. `source_assertion(source_citation)` follows
an original citation. A form-restricted `reading.assays()` can offer a
wider local query in `rows.explain()["next_steps"]` for another retained
profile with the same verified PMID and endpoint. The option preserves the
protein role and omits the form and text filters. `terms(use)` separates packet support, molecular
Cards and original assertions. For an authorized transfer, retain
the result of `reading.to_jsonl(path)` separately. It equals
`reading.snapshot_id()`. Pass it as `expected_digest` to
`store.import_reading(path, deck_name, expected_digest=...)`. The
returned pin works with `load_reading`.

To [complete a reading](../docs/content/user/protein_questions.md#how-can-i-fill-in-missing-ligand-identities)
that includes ligand profiles, start with `reading.plan_ligand_deck()`.
Check `coverage`, `records`, `records_by_source`, `acquire` and
`deferred`. `reading.enrich_ligand_deck(plan=plan)` returns a
separate ligand Deck. It can use the same ChEMBL, CCD, UniChem,
BRENDA and SABIO-RK clients as the Card route.
`updated = reading.with_ligand_deck(support)` applies a Deck locally.
`updated.ligand_changes` identifies the preceding snapshot, both
denominators and changed provider references by role. Save both
revisions for later review. Only typed readings support this workflow.

## Compare assay sequences with a deposited protein

Use `reading.assay_constructs(pdb_entry, **filters)` with a retained
entry Tile and the filters of `assay_variants()`. Read
`deposited_chains` and each chain's `deposited_sites`. The full
construct report is in `rows.explain()["inputs"]` by protein role.
See the [3TCT example](../examples/user_journeys/ttr_constructs.py).

## Check assay variants

Call `reading.assay_variants(**filters)` with the filters accepted by
`reading.assays()`. Capture `ligand_profiles` and `canonical_sequence`.
Include `sequence_changes` for matching annotations. Inspect the
`status`, original `variant_sequence`, `chains` and `changes` per row.
See the [TTR example](../examples/user_journeys/ttr_variants.py) for
the scope of the numbering and the exact source records.

## Inspect assays across saved protein roles

Use `reading.assays(ligand_ref=..., endpoint=...)` on a typed
`ligand_profiles` capture. See the [TIM walkthrough](../docs/content/user/protein_questions.md#which-records-support-the-same-endpoint-on-two-proteins).
The default includes all captured roles. Each row carries its original
measurement, direct citations and separate profile support. Follow
`other_role` into the opposite role by profile and measurement index.
The full key and endpoint establish the scope of each pointer.
`rows.explain()["inputs"]` reports counts and possible source overlap
within each protein. Use `reading.source_assertion(citation)` to
read a retained statement.

## Inspect one protein position on each copy

Use `card.proteins.at_positions(positions)`, the corresponding Deck
method or a bound query. The [guide](../docs/content/user/protein_questions.md#where-is-a-reference-residue-in-each-copy)
shows how to use `"active"` and explicit one-based positions.
The table retains complete observations behind `summary()`. Each
observation points to the original answer through its property,
item index and citations. `group_indices()` returns only verified
local placements or the requested occurrences saved with a reading.
`query.proteins.at_groups(indices)` reads in the reverse direction.

A typed reading supports `reading.at_positions(positions, role=...)`
with the captured canonical sequence. It indexes only retained
positional properties and supported interface relationships. Read
each side independently or call `reading.paired_positions()` after
supplying `residue_map` during capture. The [comparison example](../examples/user_journeys/protein_positions.py)
checks the original wording behind a reported change.

## Find and read a protein table

See [Choose a protein table](../docs/content/user/bioactivities.md#choose-a-protein-table).
For these five properties, `describe_property(name)["table"]` returns
the Card method and its filter names. These tables share the
`ProteinTable` list interface. Index, iterate or export one for complete
rows. `summary()` returns a detached list with adaptive display columns.
`explain()` returns a detached description of the original inputs,
filters, match count, gaps and any supported reason for an empty result.
Keep the original detailed answer for nested records and source locators.
Consumers requiring an exact built-in list can call `list(rows)`.

### Site placements by input

Call `rows.placements()` on a [site table](../docs/content/user/bioactivities.md#filter-the-site-table)
to expand the original filtered selection locally. The detached table
uses `site_placement_table@1`. Its explanation keeps the `reported_sites`
property, original filters and inputs, with `view="site_placements"`.
The match count covers placement rows, including unresolved positions.

- `input_index` follows the original answer column, including repeats.
  `site_index` addresses the unfiltered observations within that answer.
- Only `placed` rows have a `group_index`. Keep `status`, `reason` and
  the separate [residue axes](../docs/content/user/decks.md#reading-native-positions)
  when exporting. The entry, Card and Tile references, file hash and
  assertion IDs identify the captured sources where available.
- A Card without native input yields no placement rows. Unassigned
  copies remain visible under `explain()["inputs"]`. The `native`
  section on each protein input and on `answer.explain()` records
  assignments, candidate scope and coordinate checks under
  `native_protein_context@1`. Keep `answer.binding` for the full checks.

### Reviewing assays across sources

For a single captured input with direct assays, both ligand tables
offer [assay context](../docs/content/user/bioactivities.md#do-two-sources-describe-the-same-ic50)
under `rows.explain()["assay_context"]`. Counts cover the original
filtered rows. `supported_pmids` counts distinct source-backed article
IDs. `shared_values` preserves row positions and relationship IDs.
It does not change `group`, `copy` or any chemical identity.
The [reader](SOURCE_ACCESS.md#chembl-activity-conditions) retains the
separate measurement and assay assertions for inspection.

### Observations excluded by site

When the site condition removes observations, both ligand tables
include `site_filter` in `rows.explain()` under `ligand_site_filter@1`.
The field is absent if the condition removes nothing.

- `before` counts rows satisfying all other filters. Subtract the
  outer `matched` count to get the total in `excluded_by_status`.
- `examples` contains the first three excluded rows at most, in table
  order. These detached rows keep the original source and capture
  references. Table summaries and assay reviews use selected rows only.
- `filters_without_site` reproduces the comparison before the site
  condition on the [same detailed answer](../docs/content/user/bioactivities.md#did-the-site-filter-hide-a-measurement).
- `same_capture` identifies a common subject, ligand Deck and native
  scope across inputs. For different captures inspect each entry in
  `inputs` separately. A shared accession alone is insufficient.

### Planning from a result

See [the affinity example](../examples/user_journeys/affinity_sites.py).
`PropertyAnswer.explain()` and `ProteinTable.explain()` return a
`next_steps` list. The former describes one cell. The latter considers
its original filters. Each suggestion identifies the protein pin, ligand
Deck snapshot if present, zero-based input positions and a local Card
planning method with its keyword options. Repeated copies of one capture
share a suggestion. Inspect the record IDs grouped by provider in
`records` for a chemical comparison.

Use `plan_enrichment(**step["options"])` to check applicable protein
sources and term restrictions. Use
`plan_ligand_deck(ligand_deck=ligands, **step["options"])` for the
current tested forms and site inventory. The suggestion itself cannot
be passed as the reviewed plan. A direct endpoint, an exact member
reference or a site filter can narrow guidance. Native presence filters
and individual kinetic and role rows do not trigger chemical plans.

For the [PDB entry check](../docs/content/user/bioactivities.md#which-pdb-entries-were-checked)
inspect `rows.explain()["inputs"]` on either ligand table. When available,
`pdb_entry_scope` lists each UniProt cross-reference, RCSB response
status, nonpolymer codes and original assertion IDs. The same scope
is on the detailed answer's `binding`. An empty linked-site filter
can suggest a local `plan_enrichment` for the remaining entry IDs.
The plan leaves the caller in control of the actual request.

### Planning from a small-molecule answer

On [a compound Card](../docs/content/user/decks.md#what-would-complete-a-compound-reading)
or one detailed Deck cell, `next_steps` uses the `subject_ref` of that
Card. A `plan_enrichment` step offers property or provider options.
For [solubility](../docs/content/user/decks.md#read-small-molecule-solubility),
the plan targets `pubchem_cid` when applicable. Its `read_options`
preserve the original question for the resulting Card. With the CID
available, a `get` step requests an explicit client through `required_inputs`.
Use `bigsoldb_client` for the measured fraction or derived concentration,
`sampl7_client` for `intrinsic_solubility` or
[`chemical_stability`](../docs/content/user/decks.md#how-much-compound-remained-in-buffer)
and `openadmet_client` for `kinetic_solubility`,
[Caco-2 permeability, efflux and the free fraction](../docs/content/user/decks.md#compare-free-fractions-by-matrix) or
[`microsomal_clearance`](../docs/content/user/decks.md#compare-clearance-by-species).
The latter retains an optional `assay_species` filter when suggesting a
retry. Pass the client alongside the returned `options`.
The [source readers](SOURCE_ACCESS.md#solubility-tables) also take the
original challenge compound IDs independently of a Card.
To inspect compound records across assay definitions use the
[ChEMBL and PubChem readers](SOURCE_ACCESS.md#compound-observations).
No step retains clients, starts requests or promises coverage.

For [experimental octanol/water readings](../docs/content/user/decks.md#compare-logd-at-a-given-ph)
the required input is `partition_client`. The `logd` follow-up preserves
`ph`. The `partition_coefficients` follow-up covers both species across
all source rows. [`pka`](../docs/content/user/decks.md#read-reported-pka-values)
retains the original pKa references for this table. Ask for `output="both"`
to inspect its `coverage[0]["reporting"]` on a supported result.
The same flag accepts [SAMPL7](SOURCE_ACCESS.md#sampl7-pka) via
`sampl7_client`, alone or with `partition_client`. Discover both
through `sab.describe_property("pka")["client_options"]`. The singular
`client` and the first suggested read retain the original route.
`Card.small_molecules` shares the Deck and bound query
shortcuts, returning a single cell like `Card.get`. The
[direct lookup](../docs/content/user/direct_properties.md#experimental-distribution-and-partition)
retains the molecular input axis.

## Change the source scope of one Card

[Enrich and prune a protein Card](../docs/content/user/resolving.md#enrich-and-prune-a-protein-card)
and [enrich a small molecule](../docs/content/user/resolving.md#enrich-a-small-molecule)
cover `Card.plan_enrichment`, `Card.enrich`, `Card.prune` and `Card.refresh`.
The first three require a current UniProt protein reference or a
source-supported standard InChIKey on a small-molecule Card. A refresh
rebuilds from the recorded source requests under the existing
`refresh_card` contract. Keep the returned Card from every change.

## Molecular inventories and source Tiles

- [Binding sites](../docs/content/user/bioactivities.md#read-binding-sites-by-source)
  expose one observation per source grouping through `binding_sites`.
  Read `positions` on the verified reference and `residues` on the provider
  axis. `interface_mutations` exposes SKEMPI rows and derived binding changes.
  [Site mutations](../docs/content/user/bioactivities.md#which-reported-changes-overlap-a-site)
  associate a reported change with overlapping observations through
  `site_mutations`. All three use the protein property API.
  [Mutation tables](../docs/content/user/bioactivities.md#filter-the-mutation-table)
  project the detailed reading through `sabueso.mutation_table`,
  `Card.mutation_table`, `Card.table("site_mutations")` or
  `proteins.mutation_table` on a Card, Deck or bound query.
  Select a verified reference position and read the original topic passages
  alongside the complete annotation and its citations.

- [Reported sites](../docs/content/user/bioactivities.md#filter-the-site-table)
  use `reported_sites=True` and `proteins.reported_sites()`. Each source
  definition retains its own grouping, residue axis and ligand record.
  Project a detailed reading with `sabueso.site_table` or use
  `Card.site_table`, `Card.table("reported_sites")` or `proteins.site_table`.
  Verified deposited instances expose the entry citation and copy ID.
  The existing `binding_sites` property retains its binding-only scope.
- [Ligand profiles](../docs/content/user/bioactivities.md#read-one-profile-per-ligand)
  use `ligand_profiles=True` and `proteins.ligand_profiles()` on captured
  subjects. `sabueso.get` supports the same flag on identified proteins.
  Inspect each section's status and the detailed answer's
  `binding["gaps"]`. Direct PDB input reuses the identified entry.
  The optional `ligand_deck` supports cross-record comparisons.
  Selected SABIO-RK experiments add [kinetic occurrences](../docs/content/user/bioactivities.md#identify-the-participant-behind-a-kinetic-constant)
  to profiles, including chemical participants with no assigned constant.
  A reviewed site claim remains local to its capture.
- [Ligand profile tables](../docs/content/user/bioactivities.md#filter-the-ligand-profile-table)
  use `Card.ligand_profile_table`, `Card.table("ligand_profiles")` or
  `proteins.ligand_profile_table`. Use `sabueso.ligand_profile_table`
  on a detailed reading to filter it repeatedly. Each row retains the
  original observation and the index of its complete profile.
  Use `review_assays(assay_description=..., assay_variant=...)` for a
  literal substring and an exact label. Read shared values with their
  original record IDs in `rows.explain()["assay_context"]`.
  For direct protein reports pass `store` to `sab.get` to retain
  the precise protein Card. Save the supplied ligand Deck by name.
- [Site effects](../docs/content/user/bioactivities.md#which-paper-reports-an-effect-at-a-deposited-site)
  use `card.get(site_effects=True)` and the corresponding protein shortcuts
  on captured Cards and Decks. `Card.add_site_effect` records a located
  statement from the deposit's primary publication or a paper cited by
  [selected records](../docs/content/user/bioactivities.md#link-a-passage-to-a-measurement-or-change).
  Use `measurement_ref` with `ligand_deck`, `mutation_ref` or both.
  This local property requires explicit entry selection and has no direct lookup.
- [Functional effects](../docs/content/user/bioactivities.md#what-effects-are-reported-for-changes-and-ligands)
  use the [property census](../docs/content/user/bioactivities.md#ask-for-one-property-or-several)
  across `card.get`, `deck.get`, bound queries and `sabueso.get`.
  The same names are available on `card.proteins` and `deck.proteins`.
  `functional_effects=True` preserves the complete local report.
  [Ligand effects](../docs/content/user/bioactivities.md#what-was-measured-for-a-reported-inhibitor-or-activator)
  expose a separate reading through `ligand_effects=True`. Each row retains an
  explicit role, the measurements linked to that declaration and any
  independently supported sites for the same ligand.
  See the [source schedule](../docs/content/user/direct_properties.md#ask-for-reported-effects-by-accession)
  for direct queries.
- [Enzyme activity](../docs/content/user/bioactivities.md#filter-enzyme-activity-records)
  combines activity statements, declared roles, experiments and reviewed
  comparisons through `enzyme_activity=True` and `proteins.enzyme_activity()`.
  Use `sabueso.enzyme_activity_table` on detailed answers, or call
  `Card.enzyme_activity_table`, `Card.table("enzyme_activity")` or
  `proteins.enzyme_activity_table`. The optional `category` filter operates
  on local observations. The original answers retain section coverage,
  citations, variables and placements for each selected copy.
- [SIGNOR relations](../docs/content/user/bioactivities.md#who-regulates-the-activity-of-this-protein)
  use `signor=True` on a UniProt Card. Read `regulatory_relations` or
  `activity_regulators` through `get` or `proteins`. Both properties
  use the same explicit request in direct queries and incremental
  enrichment. The activity table accepts `category="activity_regulator"`.
- [Active and binding sites](../docs/content/user/sites_and_interfaces.md#which-sites-ligands-and-changes-are-reported-for-a-protein)
  are separate positional properties. Use `annotated_active_sites=True`
  or `deck.proteins.annotated_active_sites()` for catalytic annotations.
- `sabueso.get(molecular_system, **properties)` accepts the flags in
  `sabueso.list_properties(direct=True)`. Use `card_type=` to limit that
  tuple by family and `include_aliases=True` to list alternate spellings.
  Use `output="both"` for source-bearing answers and `return_indices=True`
  for molecular positions. [Direct reads](../docs/content/user/direct_properties.md)
- `sabueso.query(subject)` and `subject.query()` bind supplied captures.
  The default `sabueso.list_properties()` groups the full captured census
  by Card and Tile type. [Property census](../docs/content/user/decks.md)
- [Binding native copies](../docs/content/user/decks.md#recognize-copies-from-a-captured-compound)
  preserves repeated indices. Use `output="both"` for the supplied
  assignment, verified source references, comparison rule or missing
  support. Use `return_indices=True` with a family shortcut to identify
  the selected copies.

- `sabueso.get_protein_card_from_fasta(fasta, *, record_id, source_ref, taxon_id,
  source_release=None, artifact_sha256=None, expected_record_sha256=None,
  expected_sequence_sha256=None)` builds one source-scoped protein Card offline.
  Use `card.get(supplied_sequence=True)` and `card.get(taxon_id=True)`.
  [Source and digest contract](../docs/content/user/resolving.md#a-protein-card-from-a-supplied-fasta-record)
- `sabueso.get_card(query, **options)` builds one molecular Card using `resolve`.
  Pass an identifier such as `P52270`, an `EntityQuery`, or `name=` and `organism=`.
  The last form searches UniProt's protein names, including indexed short names,
  within the supplied scientific name or NCBI taxonomy ID. Resolution errors
  retain the status, decision and candidates in `error.extra["resolution"]`.
  `rhea=True` requests [linked reactions](../docs/content/user/bioactivities.md#which-compounds-participate-in-the-reactions-of-this-protein).
  Use `card.enrich(reaction_participants=True)` for incremental acquisition,
  `card.get(reaction_participants=True)` or `deck.proteins.reaction_participants()`
  for local reading and `sabueso.get("P52270", reaction_participants=True)`
  for a direct query.
  Ask for [`reaction_ligand_links`](../docs/content/user/bioactivities.md#which-reaction-participants-have-reported-sites-or-measurements)
  on the same surfaces to include sites and measurements. Supply
  `ligand_deck=` to the getter for cross-database identities.
  `sabio_rk=True` requests [kinetic experiments](../docs/content/user/bioactivities.md#which-kinetic-parameters-were-measured-for-each-construct).
  Use `card.get(enzyme_kinetics=True)`, `deck.proteins.enzyme_kinetics()`
  or `sabueso.get("uniprot_id:P52270", enzyme_kinetics=True)`.
  Review HITS terms before requesting SABIO-RK.
  `clinvar_records="VCV000012470.2"` requests one [versioned allele](../docs/content/user/bioactivities.md#which-canonical-position-corresponds-to-the-reported-variant).
  Read `card.get(variant_references=True)` or `deck.proteins.variant_references()`.
  Curated kinetic pairs carry a separate `variant_correspondence` reading.
  `q_biolip=True` requests [assembly sites](../docs/content/user/bioactivities.md#which-assembly-sites-does-q-biolip-report).
  Read `card.get(q_biolip_sites=True)`, `deck.proteins.q_biolip_sites()`
  or `sabueso.get("uniprot_id:P52270", q_biolip_sites=True)`.
  `sabueso.tools.db.q_biolip.get_sites("1SUX")` scopes results to that PDB.
  `road=True` requests [ROAD sites](../docs/content/user/bioactivities.md#which-ligand-instances-and-residues-does-road-report).
  Read `card.get(road_sites=True)`, `deck.proteins.road_sites()` or
  `sabueso.get("uniprot_id:P52270", road_sites=True)`.
  `brenda=True` explicitly requests [enzyme modulators](../docs/content/user/bioactivities.md#which-inhibitors-or-activators-does-brenda-report)
  for the resolved accession. Read `card.get(enzyme_modulators=True)` locally
  or use `sabueso.get("uniprot_id:P52270", enzyme_modulators=True)` directly.
  A synonym-capable `brenda_client=` or `SABUESO_BRENDA_SYNONYM_INDEX` enables exact
  BRENDA synonym lookup for bare names and after a scoped UniProt no-match.
  [BRENDA index setup](../docs/content/user/resolving.md#optional-enzyme-synonyms-from-brenda)
  With the development Recorda per-call API, `return_recorda=True` adds a scoped
  operation record with the Card pin and resolution summary to the native value.
  [Recording a Card lookup](../docs/content/user/resolving.md#record-a-card-lookup)
- `sabueso.get_deck(pdb_accession_or_molsys)` returns a molecular Deck.
  A PDB input captures its deposited inventory and its entry Tile. A native
  MolSys captures the represented entities. Use `Deck.explore()` to read
  each occurrence and `Deck.tile()` to reopen the stored origin.
  `member.pdb_entry()` and `member.open().pdb_entry()` follow the same
  captured occurrence, returning its PDB Tile or `None` if absent.
  See [Deck navigation](../docs/content/user/decks.md#building-a-deck-and-saying-why).
  An acquired
  RCSB entry can also be supplied directly. The native route accepts
  `sequence_references=` as a mapping from accession to `sequence` and
  `source`, with optional `record` and `version`. An explicit
  `uniparc_client=` or `pubchem_client=` enables the respective lookup.
  Use `entity_assignments=` for independently stated molecular identities.
  `Deck.candidate_card(ref)` reopens the exact Card captured during a compound
  comparison when an occurrence reports a `candidate_card_ref`.
- `sabueso.get_tile(query)` opens one PDB entry, MONDO disease, publication
  or clinical study. A captured ChEMBL target result obtained through
  `chembl.get_target_assay_records()` can open an assay or linked publication
  with `source_result=`.
  Pass an existing Tile or a saved Tile reference with `store=` for exact
  offline reopening. `KnowledgeStore.save_tile()` returns that reference.
  Legacy disease Cards can be passed directly to `get_tile()`.
- `entry.assembly(assembly_id)` opens one assembly from a captured PDB
  entry Tile. Its own pin retains the parent entry pin, declared revision,
  generator rows and operator records.
- `entry.assembly(assembly_id, pisa=True).interface(interface_id)` selects
  one PDBePISA record as a Tile of kind `interface`. The
  [interface example](../docs/content/user/sites_and_interfaces.md#keep-one-interface-as-a-tile)
  covers the seven getter properties, source scope and independent reopening.
  The interface keeps the original assembly pin and an outgoing
  `interface_of` relationship. Selection performs no further acquisition.
  [Differing PISA IDs](../docs/content/user/sites_and_interfaces.md#read-the-two-pdbepisa-assembly-identifiers)
  remain available as `assembly_id` and `reported_assembly_id` in
  `pisa_summary`. For a verified differing pair the interface context
  also carries the latter and the binding rule.
- [`interface.eppic_candidates(eppic_annotations)`](../docs/content/user/sites_and_interfaces.md#look-for-eppic-candidates-for-a-pisa-interface)
  checks a supplied EPPIC annotation bundle for the same PDB entry. The
  result keeps the PISA pin, EPPIC component hashes, native method calls
  and cluster memberships separate. It leaves both inputs unchanged.
- [`interface.compare_eppic_residues`](../docs/content/user/sites_and_interfaces.md#compare-burial-by-residue-on-the-canonical-sequence)
  compares the explicitly selected residue response against the original
  entry Tile and UniProt Card. Supply the separate `eppic.get_sequences`
  envelope. The comparison makes no source requests.
- `Tile.save_reading(path, related_tiles=())` writes an Explorer workspace
  rooted at the Tile. Supply captured destinations for its outgoing links.
  The workspace pins the original Tile, the supplied captures and the exact
  citation occurrence when a linked publication is open. Open it offline
  using `python -m sabueso.explorer --reading PATH`.
- `Card.pdb_entries(related_tiles=())` lists captured associations and the
  sources each association cites. A supplied matching Tile adds its exact
  pin. Open an associated entry with `get_tile()`.
- [`sabueso.find_molecules(molecular_system, selection, *, structure_ref=None, output="value", resolver=None, rcsb_client=None, pubchem_client=None, skip_digestion=False, return_recorda=False)`](../docs/content/user/sites_and_interfaces.md#find-whole-molecules-on-the-loaded-system)
  returns unique whole-molecule indices in native order. Use `output="both"`
  to inspect each selector, including missing members of a partial union.
  Local names and single-group CCD codes select labelled components.
  A compound Card can verify an explicit native graph. With `structure_ref`,
  it can also check an intact original copy against the entry and CCD.
  Inspect `deposited_matches` for the component and remaining chemical gap.
- `Card.find_in(molecular_system, oligomeric_state=None)` locates verified
  native molecule groups for a UniProt protein Card. `output="both"` retains the
  coordinate comparison, assembly operators, source citations and coverage.
  `match_by="sequence"` compares local copies with the Card's canonical sequence.
  `match_by="auto"` checks deposition first and keeps the sequence result separate
  from a competing deposited accession. Set `sequence_criteria=` to adjust the
  identity, query coverage and reference coverage fractions.
  `return_recorda=True` pairs any native output with a scoped operation record
  that includes the scientific outcome and the evidence used by the match.
  [Molecule extraction example](../docs/content/user/sites_and_interfaces.md#find-the-represented-copies-and-assemblies-in-a-molsys)
- `sabueso.expand_associations(card, predicates)` builds molecular Cards
  within the requested scope and returns supported links for related Tiles.
- `sabueso.tools.db.rcsb.explore_entry()` reads the source resource hierarchy.
  `rcsb.get_deposited_entities()` reads the inventory from an accession or
  from that captured resource. [Source contract](SOURCE_ACCESS.md#public-exploration-of-a-source-result-planned)
- `Card.assembly_candidates()` reads biological assembly occurrences, target
  alignment and ligand membership for the entries linked to the exact Card.
- `Card.compare_constructs(pdb_entry, *, structure_references=None,
  molecular_system=None, coordinate_source=None, operation_budget=100000)`
  checks local correspondence by chain and assembly occurrence for an exact
  UniProt or RefSeq Card. [Examples and range semantics](../docs/content/user/structures.md#compare-a-deposited-construct-with-a-protein-card)
- `Card.predicted_structures(include_confidence=True)` gives versioned links
  when the stored record names the confidence artifacts.
  `sabueso.get_prediction_confidence()` captures one supplied model in a Tile
  with `plddt()`, `pae()` and `interface_confidence()`.
  [Development API walkthrough](../docs/content/user/structures.md#read-local-and-interface-confidence-for-an-exact-model)

This document records the public surface of release 0.14.0 and explicitly labelled
future development additions. Anything not listed here, or not exported by `sabueso`, is internal.
Tools, views, stores and source access check their arguments through ArgDigest.
Plain accessors (`get`, `set`, `sort`…) do not, and fail loudly on wrong types
(`ARGUMENT_CONTRACTS.md` lists which is which). The user guide (`docs/`) shows how
to use them. Development entries do not establish public delivery, automatic card
enrichment or live-service qualification.

For contributor context and current qualification, read [ONBOARDING](ONBOARDING.md)
and [CHECKPOINT](CHECKPOINT.md). The development additions below do not establish
published delivery; the [entry-point reference](#entry-point) follows them.

Development disease `Card.explore().view("associations")` and
`answer("retained_associations")` share a captured result with
`explorer.access.select("associations")`. Supply molecular context through
`related_cards`; exploration acquires nothing. Original association directions,
indication and condition occurrences retain role-bound sources and exact
MONDO/MedGen identifier paths. Typed selection and original source/back navigation
are available. Definition, hierarchy and identity remain separate. This is
scoped source knowledge, not diagnosis, target validity, causality or efficacy.
The [disease association contract](pending_proposals/card_disease_association_exploration.md)
and [selected 1,031-case receipt](evidence/disease_association_live_checkpoint_20261108.json)
own the local scope, including complete 43-case copied receiving.
[CHECKPOINT](CHECKPOINT.md) owns current source qualification and next actions.
The immutable SDK227 original now precedes the working independent @27/@28 reader.
Human views, exact executed machine requests and retained details can preserve
original sources, values, input pins and actual navigation origins; unexecuted
requests report `not_saved`. Repeated source-role references remain separate
occurrences. Literal source reading acquires no new knowledge, and explicit
clinical/classification/activity questions preserve their original return context.
Earlier formats and scientific defaults retain their meanings. Installed/hosted,
scientific and human acceptance remain separate from local development gates.

Development small-molecule `Card.explore().view("clinical")` and
`answer("clinical_context")` share retained native `Card.clinical()` knowledge
with `explorer.access.select("clinical")`. The
[clinical contract](pending_proposals/card_clinical_exploration.md) distinguishes
ChEMBL molecule/indication phases, individual cited-trial occurrences and fetched
registry contexts, with role-bound support and exact source/back navigation.
Projection, typed equality, exact membership and scalar null-last ordering are
available; registry phase lists support exact equality. Native source/query states
remain visible. This development adapter performs no acquisition or efficacy
inference. The [576-case selected source checkpoint](evidence/clinical_live_checkpoint_20261108.json)
and all 40 copied clinical cases pass. The clean SDK224 producer and its
[genuine LIVE original](evidence/clinical_live_original_20261108.json) precede the
independent @25/@26 clinical saved reader. Human views, machine selections and
detail can now be saved in the development implementation. Independent reading
preserves original native values, source roles, typed requests and initiating
question/back context. Scientific saved selection reopens exact retained
requests; an unexecuted request returns `not_saved`. Frozen literal navigation
can inspect retained source/indication/registry JSON without a new source call.
Earlier formats keep their meaning. Full original corpus controls explicitly
lift byte limits; ordinary calls retain production limits. See
the [805-case selected receipt](evidence/clinical_saved_checkpoint_20261108.json)
for complete 91-case copied receiving and diagnostic artifact resource scope.
[CHECKPOINT](CHECKPOINT.md) owns current qualification.
Public package delivery, hosted and scientific/researcher acceptance remain open.

Development small-molecule `Card.explore().answer("classification")` (also
`view("classification")`) presents source-bound chemical classes and roles,
direct/inherited/unknown assignments, original support and back navigation.
The same capture supports `explorer.access.select("chemical_classification")`
with typed boolean/null category filters, projection, exact members, ordering
and bounded pages. It does not infer target activity or therapeutic effect.
Chemical-profile saving now has an explicit original-reading candidate @15, with
separate shared representation @16, now [locally verified at `0f197e5`](evidence/chemical_saved_checkpoint_20261106.json).
Earlier original sessions remain supported; exact-final-source hosted, installed
and scientific/researcher acceptance remain separate and open.
See [the contract and walkthrough](pending_proposals/chemical_classification_exploration.md).

Development generic `CardItem.related()` with multiple distinct source references
uses [shared complete support](pending_proposals/shared_link_support.md): every
source destination stays present, while a `retained_link_support@1` membership
points to its complete original basis through a typed `support_location`. Humans
keep source opening, original field `explain()` and return navigation; agents can
read the complete basis directly through Card access. Sessions using this policy
have independent format @11 reading; previous original formats stay supported.

New activity and ligand views, explanations, comparisons and tables use
`target_scope_rule="bioactivity_target_scope@2"`. A declared copy needs a
unique direct original on the same protein. A known molecule with only
excluded activity has status `outside_scope`. The explanation preserves
both assignments and source references. Use `include_indirect=True` to
inspect all retained rows or explicit @1 for the previous filter.
See [the contract](pending_bugs/bioactivity_target_scope.md).

`Card.bioactivities()` and `Card.explain_bioactivity(molecule_ref)` use
`bioactivity_class@4` and `measurement_identity@2`. The default activity
explanation is @4. Ligand explanations use @6 with the default investigation
flags. New packets use `packet_aspects@18`, inheriting target scope @2
from @17 and the AlphaFold range interpretation from @16. Mappings through
@17 retain their original grouping. The development [live activity explorer](pending_proposals/card_bioactivity_exploration.md)
now shares molecule, group and original source-record results with compact agent
selection and complete publication context. Original saved reading is implemented
with separate frozen predicates and exact retained requests; its original
SDK200 @17/@18 receiving is recorded in the checkpoint. New LIVE activity or
literature saves use SDK202 @19/@20; their full local receiving is recorded below.
Broader activity/literature and independent
scientific/researcher acceptance remain pending. See
[the scoped correction](pending_bugs/bioactivity_interpretation.md).

Development: molecule `activity_context` / `measured_targets` has working
@21/@22 reading/resaving over the original retained results. Human and agent catalogs
identify retained activity and finite saved requests; support/save capabilities
use the actual recorded source history. A new nonempty display whose operation
closure was not retained reports unavailable support and refuses saving.
Human saving with production byte limits and machine-first saving pass their
focused checkpoint. Complete historical/multi-focal original-file receiving now
passes all 44 cases; all 54 copied molecule cases also pass. The complete local
checkpoint covers 9,786 distinct offline cases on its recorded source. New LIVE
navigation now uses `molecule_activity_root_selection_exact_origin@1`; new LIVE
molecule saving now uses the independent logical @23 binding, with optional
shared representation @24. Its exact originating-node manifest binds each return
to the retained initiating instance and typed request. Public human/machine saves
and mixed target activity pass the 69-case LIVE gate. All 24 complete-file cases
and the full copied LIVE consumer also pass. Complete copied exact-origin
receiving passes all 254 cases against the two genuine clean SDK218 originals;
the selected checkpoint covers 901 distinct cases. Complete composed offline
qualification now passes all 10,050 discovered cases; exact scope and source
epochs are recorded in CHECKPOINT. Older @21/@22 files retain their original numeric policy and
resaving format. Installed/hosted/human
acceptance remains open. See [the current state](CHECKPOINT.md) and
[profile contract](pending_proposals/card_molecule_activity_exploration.md).
The @21 binding preserves incoming questions across explicit source-backed
protein/molecule crossings. An inherited question requires its original verified
link panel, selected exact capture and unchanged scope. Equal assay/citation
labels are distinguished by their retained destination locations.

Development: the [shared publication catalog](pending_proposals/card_literature_exploration.md)
uses `card.explore().view("literature")` or `answer("publications")` across Card
natures. `options={"publication_ref": "pubmed:20889239"}` selects an exact retained
publication; `card.access().select("literature", fields=[...], where={...})`
provides the matching compact typed access. Publication opening preserves the
complete original explanation, including all 459 links of the public control.
Related navigation exposes the original relationships, source statements and
locators with a return path. Native publication states remain separate from
source/query coverage; absent links do not establish article absence.

The current native literature summary preserves scalar `False`, `0` and `0.0`
without changing the original assertions. The historical SDK200 predicates retain
their original meaning. The live shared catalog passes its owning 35-case local
gate; broader historical and copied receiving retain their own checkpoint scope.
The clean LIVE producer is `1145ea3` / SDK202; its complete original was captured
and verified before independent saved-reader implementation. The new reader is
integrated under semantic format @19, with separate optional value sharing
@20. It also owns SDK202 activity bibliography under Bio-v2; old @17/@18 resaves
retain Bio-v1. Saved requests must match retained original options, projections, typed
filters, exact members and ordering; unretained requests return `not_saved`.
Scientific results and original support are validated by frozen predicates, never
replaced by current scientific interpretation. The selected checkpoint passes
with its declared per-phase source epochs; copied literature receiving passes all
48 overlapping child cases. The [full local composition](evidence/literature_saved_checkpoint_20261107.json)
passes 9,466 distinct cases, with exact source hashes and separate hosted,
installed-artifact and independent human gates.
Existing saved formats @1–@18 remain fixed.

Development: the [molecule activity-context profile](pending_proposals/card_molecule_activity_exploration.md)
uses `molecule.explore(related_cards=[target])`, followed by
`view("activity_context")` or `answer("measured_targets")`. Only explicit
source-stated identity edges join the focal molecule to the native activities of
those supplied protein captures. Target rows open native groups, then original
source records; `explain()` and `related()` retain both Card pins, identity and
activity support, assay/citation context and the complete target publication.
An explicit target-Card crossing starts fresh questions on the protein; the
molecule return route preserves the original display selection.

`explorer.access.select("activity_context", fields=[...], where={...},
order_by=...)` uses the same captured result. Options reuse the native activity
policies and add an exact `target_card_ref`; that pin selects the group grain,
and `measurement_ref` selects the record grain within its exact membership.
Multiple source aliases retain their native members without choosing a best
class or scalar. Explicit units are required for quantity selection; percentage
and concentration are not interchangeable. Successfully queried zero matches,
unqueried sources, failed sources and missing identity/context remain distinct.
The supplied contexts establish neither global target coverage nor efficacy,
selectivity or independent experiments. Saving this new profile remains
unavailable until a clean LIVE producer has supplied genuine original controls
for a separately versioned independent reader. Historical formats remain fixed;
old sessions report this new interpretation as `not_saved`. The
[selected local checkpoint](evidence/molecule_activity_live_checkpoint_20261107.json)
passes 1,133 distinct cases; independent saved, hosted/artifact and human/scientific
qualification retain their separate boundaries.

Record membership uses literal source objects within the selected explicit
identities. Native copy groups and parent-molecule keys retain their complete
context, including other records, without extending chemical identity. Broader
or multi-alias summary cells report `not_applicable`; drill-down reaches the
included source records and their original measurements, and source focus is
preserved even when native keys are parent-normalized. See the
[membership correction](pending_bugs/molecule_activity_identity_membership.md).

Native ligand crossings are cached by the exact focal molecule capture, supplied
target capture, ordered input occurrences and scientific policies. Explicit
source-relationship navigation and candidate selection can change the focal
capture while retaining the supplied context. Repeated crossings preserve each
capture's own native payload and wrapper pin, including separate snapshots with
one Card ID; target activity evaluation remains shared. See the
[cross-focal cache correction](pending_bugs/molecule_activity_cross_focal_cache.md).

Display filters on `measurement` accept PyUnitWizard quantities or explicit
value/unit nodes. The generated navigation request stores a serializable
value/unit node for a PyUnitWizard operand; existing JSON-node scalar types and
units are preserved. Filtering keeps source, publication, native crossing and
back routes in the original scientific scope. See the
[quantity display correction](pending_bugs/molecule_activity_quantity_display.md).

The default `measurement_rule="measurement_identity@2"` is shared by
`bioactivities`, `explain_measurement`, `explain_bioactivity`, `ligands`,
`explain_ligand`, `compare_ligands` and applicable tables. Explicit @1 retains
the earlier grouping and copy-only fallback. Declared copies require unique
original selectors. Numeric matches stay possible correspondence with
explicit missing or differing context. Copy-only groups have no original
voter and stay inconclusive. Saved activity questions on either subject
inherit their root's grouping and target scope. Explicit requests still
require an exact saved match. See [the decision](pending_proposals/measurement_correspondence_review_20261104.md#review-record)
and [user explanation](../docs/content/user/bioactivities.md#are-these-independent-results).

Development quaternary interpretation and original saved reading (#148):
`card.explore().answer("quaternary_interpretation")` and `view(...)` expose
interface classifications and individual interface/family comparisons with
readable reasons, full native results and original input navigation.
`explorer.access.select("quaternary_interpretation", fields=..., where=...,
item_refs=..., order_by=...)` shares the result and supports bounded pages with
mandatory scientific scope and complete source membership. Human views and exact
agent selections support `save(...)` / `sabueso.read_exploration(...)` under the
explicit @4 format, with original findings, sources and navigation independently
verified. Unretained requests and older files without this topic return
`not_saved`; reading never substitutes a current interpretation. See the [scope](pending_proposals/card_quaternary_interpretation.md)
and [examples](../docs/content/user/card_exploration.md#interpret-interfaces-and-compare-family-sites).

Development quaternary source exploration (#148):
`card.explore().view("quaternary_structure")` and
`answer("quaternary_structure")` present original subunit fields, individual
structure-local assemblies and interface relationships. Select by `kind`,
`structure_ref`, `assembly_id` or `partner_ref`; inspect sources and
`structure_context` destinations through `item.related()`. Full raw values,
field/relationship support and original saved reading are retained. Agent
processing uses `rows()` / bounded literal reads over typed locations; a named
compact scientific selector is not implemented by this source pane. See the
[scope](pending_proposals/card_quaternary_source_exploration.md) and
[public examples](../docs/content/user/card_exploration.md#explore-subunits-assemblies-and-interfaces).

Predicted-model items now offer `related()` navigation to experimental structures
on their source-bound original whole reference, with checksum/input admission,
explicit unavailable scope and inert original saved reading. See the
[model-to-reference navigation](pending_proposals/card_model_structural_navigation.md).

## Development recovery after 0.13.0

This historical section records the recovery delivered in 0.14.0 (#134).
Native routes retain their individual fixture, terms and live-access limits.

`sabueso.tools.sources.get_catalog()` reads detached, packaged registry metadata
without source access. Its `capabilities` inventory names native function/client
declarations, declared card contributions and reviewed new fixture delivery under
`source_capability_inventory@1`. This development surface does not assess live
health, consumer acceptance or scientific completeness; absence of a declared
enricher also does not characterize established bespoke card routes.

The [development native-source API](sources/DEVELOPMENT_API.md) lists recovered
`get_*` functions, independent mapping subjects and their exact scientific scope.
These are standalone unless a card contribution is explicitly declared. Supplied
snapshots, sequence/isoform candidates, notebook reports and residue views retain
their separate public interfaces below and in the user guide. Source `in_use` does
not promise card enrichment, live availability or public-package delivery.

## Entry point

- Since 0.13.0: `sabueso.extract_literature_mentions(text, identifier, publication, locator)`
  runs `literal_uniprot_mention@1` on supplied text with an explicit canonical UniProt
  accession and publication reference. It returns detached per-occurrence
  `source_assertions`, supported `relationships` and original `extraction_trace` with
  portable Ackredit attribution. Explicit namespace/official URL, case-sensitive
  token boundaries and Unicode offsets are required. It makes no card intake,
  curation, identity merge, article fetch or biological inference (#92).

- `sabueso.resolve(query, entity_type=None, profile=None, curations=None, extractions=None, **options)`
  returns `(card | None, resolution)`.
  - Since 0.13.0: `extractions` accepts an `ExtractionStore` or its path. It explicitly
    applies original literal-rule results for the exact UniProt subject and records
    reuse. It does not execute extraction; fragment terms remain unknown.
  - `query` is an identifier (UniProt accession, `pdb_id:`, `pubchem:`, `chembl:`,
    `pdb.ligand:`, `chebi:`, `inchikey:`, a structure (`smiles:`, `inchi:`, matched by PubChem,
    #93), a disease id: `mondo:`, `doid:`, `orphanet:`, `omim:`,
    `mesh:`, `efo:`… (#90)) or an `EntityQuery(name=..., organism=...,
    include_subtaxa=...)`. `entity_type` is `protein`, `small_molecule` or `disease`.
    PDB entry queries accept `pdb:` and `pdbid:` as input aliases and return `pdb:<id>` references.
  - Options go to the card tool. For proteins:
    - `structures`, `interfaces`, `ligand_sites`, `family_sites`;
    - `chembl`, `bindingdb` (`{"cutoff", "limit"}`), `pubchem_bioassay` (`True` or
      `{"limit"}`), `string`;
    - `predicted_structures`, `taxonomy`, `ncbi_gene`;
    - `phi_base` (pathogen phenotypes, #83), `diseases`, `open_targets` and
      `orphadata` (disease associations, #82), `reactome` (pathways, #83), `clinvar`
      and `gnomad` (variants, #83), `skempi` (interface mutations, #83), `klifs`
      (kinase classification, structures and pocket, #83), `gpcrdb` (GPCR numbering
      and structure states, #83), `sabdab` (antibody complexes, #83), `oma` (orthologs, #83), `uniref` (sequence
      clusters, #103),
      `medgen` and `disease_identity` (identity of the card's diseases through MedGen
      and MONDO, #90), `europepmc` (publications whose text states the accession,
      #92);
      `europepmc={"article_ids": "PMC:PMC12400196"}` instead adds located accession
      mentions from explicit articles, with native locators and per-occurrence support
      (since 0.12.0). One MED/PMC id or a non-empty list is accepted; `limit` is not
      accepted with `article_ids`. It does not read names or scientific claims.
      Direct UniProt mentions remain `mentioned_in`. PDB mentions supported by
      source-stated structural associations add derived `structure_mentioned_in`
      relationships and conditional `literature().publications[].structure_mentions`,
      with both identity and occurrence support retained (since 0.12.0).
    - each source's `*_client`, and `resolver`.
  - For small molecules: `unichem`, `pubchem`, `chebi` (#83), `indications` and
    `trials` (#81).
    An explicit ChEBI identifier anchors a Card directly when the requested
    entry states a standard InChIKey. A secondary ID needs confirmation
    on the returned primary entry. See [Rhea](SOURCE_ACCESS.md#rhea-reactions).
    Optional ChEBI enrichment retains native name and formula as independent
    SourceAssertions; names and formulas do not establish chemical identity.
  - For diseases: `mondo_client`.
  - Every card tool takes `terms` (`"commercial"` or `"non_commercial"`): only sources
    whose stated terms allow that use are asked (#94).
  - An option the tool does not take is refused, never ignored.
- `sabueso.resolve_protein_card`, `sabueso.resolve_molecule_card`: the card tools behind
  `resolve`; diseases through `sabueso.resolve_disease_card` (#90).
- `Card.acquisition_trace`, `EntityResolution.acquisition_trace` and
  `KnowledgePacket.acquisition_trace` (since 0.12.0, #108): detached runtime source
  events for declared built-in UniProt/Europe PMC/RCSB boundaries. Resolution failures
  returning no card retain their trace; escaping exceptions also carry it.
  `knowledge_packet` retains its intake, while composition from existing cards
  creates no new acquisition trace. Independent copies preserve original versions,
  routes, response identities, empty answers and failures. Saved scientific payloads
  return `None`; retain original JSON sidecars. Other sources/custom clients are
  explicitly unobserved. `SOURCE_ACCESS.md` defines the coverage and local formats.
  Since 0.13.0, chemical identity access adds CCD batches and both UniChem lookup
  methods, alongside ChEMBL/PubChem/BindingDB observation. `resolve_molecule_card`
  retains card/resolution traces; `ligand_deck` exposes `Deck.acquisition_trace`,
  including its native snapshot id, output card pins and input protein pin.
  The trace is detached from deck metadata/hashes. Saved or ordinarily derived
  decks have no new trace; preserve original sidecars explicitly.
  Development NCBI Taxonomy online/fixture `taxa` and public `get_taxon` now retain
  original batch/query/response identities, missing or unavailable scope and
  failure/reuse/replay observation. `get_taxon` adds a detached `acquisition_trace`
  envelope; native records and card serialization remain unchanged. A fixture
  omitted locally is unavailable, not source-stated absence. API route version
  and taxonomy record revision remain distinct; unreported revisions stay unknown.
  An unavailable organism fixture produces a connector failure and card knowledge
  state `unavailable`; a source-stated empty online answer remains not found.
  Since 0.13.0, PDBe-KB ligand-site and interface-residue access also retains
  separate aggregate query traces, native structural references and unknown versions.
  Listed providers/structures do not claim additional direct source access.
  Since 0.13.0, AlphaFold DB `prediction` access keeps native model identities,
  per-model versions, declared tool/provider/URL context and original source receipts.
  It downloads no linked artifact and claims no local model-generation execution.
  Since 0.13.0, InterPro `site_residues` access retains native signature/site context,
  header/fixture releases, original archive receipts, empty and failed outcomes.
  It runs no alignment/InterProScan and claims no direct member-database access.
  Development MONDO `term`/`equivalent` access retains normalized queries, native
  OBO versions, original index/file origins, memory/archive reuse and bibliography.
  `tools.db.mondo.get_term` adds the usual detached envelope trace; direct
  `resolve_disease_card` retains its card/resolution traces. Scientific retrieval
  times now preserve the original response and invalid documents are connector
  failures (#123). No card field/schema or signature changes are introduced.
  Development Open Targets `associations`/`targets` and Orphadata
  `associations`/`genes` also retain native query/page/file versions, original
  retrieval/reuse, scoped absence/failures and resource citations (#108/#124).
  Their public association envelopes add detached acquisition traces.
- Development DISEASES `associations`, ClinVar `variants` and MedGen `concepts`
  retain detached channel/page/identity acquisition records, including original
  version/time origins, reuse, caps and completed subsets on failure (#108/#125).
  Their public source envelopes add `acquisition_trace`. Native protocol omissions,
  invalid summaries and ambiguous/capped MedGen identity are connector failures;
  missing fixtures are unavailable. Valid scientific records and signatures stay
  fixed. Resource citations do not replace underlying study/submission metadata.
- Development GTEx `tissues` and public `tools.db.gtex.get_tissues` retain detached
  acquisition traces and portable resource credit (#108). Requested dataset labels
  remain separate from unknown native revisions; returned row counts are separate
  from card-selected terms and do not prove full-dataset coverage. Missing local
  files raise `ConnectorError` with `unavailable` observation. Blocked prerequisites
  create no GTEx operation; original sidecars and exact pins have an inert reader.
  Successful scientific returns and source assertion identities remain unchanged.
  See [the GTEx scope](pending_proposals/gtex_observation.md).
- Development UniRef `clusters`/`members` retain detached `UniProt` acquisition
  records; public `tools.db.uniref.get_clusters` attaches its trace. Individual
  page releases, continuation, received/kept counts and partial failures remain
  explicit; client version labels do not prove coherent pages. Missing fixtures
  raise `ConnectorError` with an unavailable observation. Successful scientific
  returns and pins stay fixed. Online members allow at most 100 logical pages,
  including empty pages; repeated request URLs or an exhausted page budget raise
  `ConnectorError` without returning partial knowledge. The 5,000-member ceiling
  remains successful explicit truncation. See [the UniRef scope](pending_proposals/uniref_observation.md)
  and [pagination policy](archive/uniref_pagination.md).
- Development OMA `xrefs`/`protein`/`orthologs` retain detached OMA observations;
  entry-name `accessions` is a separate UniProt operation. Public
  `tools.db.oma.get_orthologs` attaches its trace. Revision gaps, unasked continuation,
  received/client-selected counts and partial batch failure remain explicit. Missing
  local files are unavailable; failed name resolution installs no partial ortholog
  support. Normal scientific values and pins stay fixed.
  [Scope](pending_proposals/oma_observation.md).
- Development gnomAD `variants`/`transcript_variants`/`consequences`/`pext`
  retain GraphQL request/response scope under `gnomAD`; public `get_variants`,
  `get_transcript_variants` and `get_pext` attach their traces. Client dataset/GTEx
  labels never become native revisions. Received/client/card counts, null aliases,
  partial failures and unavailable local inputs remain distinct. Missing upstream
  gene identity is unqueried before client construction (#141). Normal supplied-gene
  scientific pins stay fixed. [Scope](pending_proposals/gnomad_observation.md).
- `sabueso.ambiguity_deck(resolution)`: the candidates of an ambiguous resolution as a
  Deck.
- `sabueso.resolve_disease_card(identifier)`, `sabueso.disease_targets(disease,
  limit=50)` and `sabueso.disease_drugs(disease, limit=50)`: a disease card, and decks
  of its targets and of the drugs whose indications name it (#90).
  Development after 0.13.0 (#91): rules `disease_targets@2` / `disease_drugs@2`
  additionally pin native membership assertions, source row order, original MONDO
  input and member identity, including exclusions. `Deck.explain` exposes original
  `disease_deck_explanation@1` support or explicit gaps. Saving/exporting the deck
  preserves its embedded scientific support. `Deck.terms` includes embedded sources;
  `Deck.admissible` now uses development `disease_deck_admission@1`: whole embedded
  support must allow the use; unknown/restricted members are excluded with historical
  references. Finer filtering by terms of use remains #29 work. No signature changes
  or complete source-observation/bibliography guarantees are introduced.
  The local #126 correction rejects another candidate's valid native basis when
  the actual member's bound identifier assertions do not state that candidate.
  Development (#108): both disease builders expose `Deck.acquisition_trace`
  with executing version/times, original disease input/support pins, final
  deck/member pins, rule/limit, source outcomes and exclusions. Reading stored
  payloads creates no new trace or credit; retain original sidecars.
- `sabueso.ligand_deck(protein_card, ...)`: the small-molecule cards of a protein's
  ligands and measured molecules. Use [`ligand_refs`](../docs/content/user/bioactivities.md#build-cards-for-selected-ligands)
  for exact tested ChEMBL forms, BindingDB monomers, eligible CCD
  components and [BRENDA compounds](../docs/content/user/bioactivities.md#check-the-chemical-identity-of-a-brenda-role)
  from verified protein roles. Each selected monomer requests a UniChem
  source lookup. Each selected BRENDA ID uses the same structure lookup as
  `sabueso.tools.db.brenda.get_compound("80996")`.
  A verified participant such as `sabio_rk.compound:27` requests
  `sabueso.tools.db.sabio_rk.get_compound("27")`. Explicit `pubchem=True`
  enables the [cited CID check](SOURCE_ACCESS.md#select-a-sabio-rk-compound).
- `sabueso.enrich_ligand_deck(protein_card, ligand_deck, ...)` and
  `protein_card.enrich_ligand_deck(ligand_deck, ...)` return a new Deck
  with the [selected missing identities](../docs/content/user/bioactivities.md#enrich-an-existing-ligand-deck).
  Supply BRENDA or SABIO-RK references in a separate supplement per provider without a tested-form
  plan or endpoint. Inspect the outcomes of each supplement in `meta["operations"]`.
  `Deck.acquisition_traces` gives the available runtime sidecars in order.
- `sabueso.expand(card, predicate, limit=50, options=None, terms=None)`: a deck of the
  cards of the entities a card relates to by a predicate, or several
  (`relationship_expansion@1`, #91). Also `Card.expand` and `Deck.expand`.

## Knowledge packets (prototype, #71; contract in uibcdf/moli#22)

- `KnowledgePacket.attribution` (since 0.12.0, #108) automatically retains a detached
  composition record outside the scientific payload and hashes. Its accessor returns
  an independent copy; payload-only saved readers return `None` and add no credit.
  Save the original JSON sidecar alongside the scientific packet.
  `sabueso.attribution()` yields an `AttributionRun`; its
  `records` accessor returns detached JSON records for completed packet composition.
  Its separate `acquisitions` accessor retains observed source operations, including
  failures. Collection is optional; runtime attachment is automatic.
  Development (#108): `operations` separately retains the execution of
  `sequence_differences`, `variant_tissue_usage` and `isoform_tissue_usage` called
  inside this explicit context (`sabueso.comparative_operation@2`). Exact pins,
  original rules/parameters, result digests and input-field support survive as
  application-owned sidecars. Plain views and all explanations remain inert;
  missing bibliography stays separate from scientific support gaps. No card,
  query or packet payload is changed. See [scope](pending_proposals/comparative_operations.md).
  Since 0.13.0, `literature` separately collects original literal-extraction execution
  and intake/reuse events, including stored-support-only refresh gaps.
  Applications own Ackredit sessions. The required lazy adapter preserves per-result
  reused resources and contributes to enclosing captures/workflows; provider failures
  preserves knowledge and host records. Records carry source-record versions and
  exact support pins, separately from packets/terms. Acquisition uses the separate
  bounded source adapter described above. Ackredit is required in runtime
  metadata/recipe; public Ackredit 0.9.0 satisfies the qualified API floor.
  See the user attribution page and
  `examples/ackredit_pilot/`.

- `sabueso.KnowledgeQuery(subject, comparator=None, aspects=None, constraints=None,
  detail="full")`: `to_dict()`, `from_dict(data)`, `options()`. `detail="index"` gives,
  per aspect, what the cards hold and the reference of every item, without values
  (`packet_index@1`, #88).
- `sabueso.knowledge_packet(knowledge_query, store=None, packet_name=None, note=None,
  curations=None, **clients)` resolves, composes, and optionally stores.
- `sabueso.compose_packet(knowledge_query, subject, comparator=None)` composes from
  existing cards.
  In published `packet_aspects@6`, the literature aspect includes direct UniProt
  mentions and derived PDB mention context in both the index and unknowns. Automatic
  `knowledge_packet` acquisition requests bibliography only (`europepmc={}`);
  located annotations enter via explicit article intake on prebuilt cards, then
  `compose_packet`. The index cites separate relationships and names the structure
  mention rule; it does not copy fragments. Earlier packets keep their stored mapping.
- `KnowledgePacket`: `entities`, `facts`, `conflicts`, `unknowns`, `provenance`,
  `query`, `ref`, `format`, `detail`; `snapshot_id()`, `content_id()`,
  `same_knowledge(other)` (None across formats, aspect mappings and levels of detail),
  `cite(role, item_id)`, `item(role, item_id, store)`, `to_dict()`.
  `terms(use, store)` reads exact saved card pins and reports represented statement
  support, conflicts and stored dependencies (`packet_terms@1`, since 0.12.0).
  Full and index support `packet_aspects@6` through `@18`. The @6 mapping
  reconstructs historical disease grouping @2. Mapping @7 retains
  coverage @1 and grouping @3. Other mappings need an adapter.
  It uses the current packaged terms registry with review dates, without changing
  packet hashes/payloads or reconstructing a historical terms-registry snapshot.

## Card

- **Development literal access (#148).** `access(related_cards=())` captures
  detached validated Card data. The returned `CardAccess` provides `catalog`,
  `read`, `selection`, `export_card`, `root_location`, `context`, `profile` and
  `capabilities`. `AccessSelection.page(limit=32, max_bytes=65536, cursor=None)`
  returns bounded canonical-JSON data, explicit item/value completeness and
  snapshot/session-bound continuation. This first slice offers literal content
  only; the [structural continuation](pending_proposals/card_structures_exploration.md)
  now adds `select("structures", fields=None, where=None, item_refs=None,
  order_by=None, options=None)` and
  `explain(item_ref)` over the same capture. Literal and original structural
  selections share portable saved reading with exact retained requests and fresh
  local cursors. Typed AND equalities, exact result membership and scalar ordering
  retain full underlying support and inspectable exclusions. Missing variants are
  `not_saved`; broader scientific topics and per-cell support conformance remain pending.
  See [structural selection](pending_proposals/card_agent_selection.md).
  See [saved scientific scope](pending_proposals/card_saved_science.md).
  Current small-molecule catalogs also expose `chemical_identity` and
  `property_context` literal descriptors (`molecule_literal_topics@1`) with typed
  original data/support locations. They advertise `read`, not `select`; current
  discovery on a saved capture leaves its original catalog observation unchanged.
- **Development human exploration (#148).** `explore(related_cards=())` returns
  `CardExplorer`: `overview`, `topics`, `questions`, `inspect(field_path=None,
  locator=None)`, `search(text)`, `view(topic)` and `answer(question, options=None)`. `explorer.access` shares its
  exact capture. Read-only `CardView`/`CardItems`/`CardItem`/`Cell` provide complete
  literal inspection, original support, selected-item navigation and bounded safe
  text/HTML previews. Literal selection uses `label`/`kind`;
  `overview().orientation` supplies current curated protein/molecule/disease
  opening fields with exact original value/support/source-version/quality locations.
  It is detached presentation under `card_orientation@1`, with explicit unknown
  states, not new knowledge or a saved-wire change. Other views return `None`.
  See the [orientation contract](pending_proposals/card_orientation.md).
  `view("structures", options=None)` adds typed protein inventory columns, original
  explanations, exclusions and source scope. Resolution sorting takes `unit=None`.
  Protein `overview()` now opens readable scientific routes; `view("function")`
  shows retained field values with direct original assertions through `explain()`.
  `questions()` advertises `function` and `region_coverage`; the latter requires
  explicit canonical `sequence_ref` and `region` options before using the existing
  structural result. `CardView.request` retains the effective question binding.
  See the [protein journey](pending_proposals/card_protein_exploration.md).
  Molecule `chemistry`/`properties` and disease `definition`/`classification`/`identity`
  now have distinct field/relationship views and their initial question aliases.
  Molecule field panels expose detached `chemical_reading` under
  `chemical_context_reading@1`: original representations/native parent and formal
  charge declarations, selected property records with units, exact original
  support/locations and field-scoped source method/determination metadata.
  Unknowns stay explicit; no chemical interpretation or new assertion is inferred.
  Other views return `None`. See the
  [chemical-context contract](pending_proposals/card_chemical_context_reading.md).
  New sessions record their default context-presentation policies. Historical
  default wording survives reading and resaving; explicit detached current
  readings remain available on the original capture. See the
  [compatibility contract](pending_proposals/card_orientation.md#historical-presentation-and-resaving).
  `view("coverage")` shares the existing knowledge-state result and lazy exact scoped
  explanations; `view("quality")` retains raw quality records. All new item payloads
  are readable through the same bounded literal access. The specialized machine
  selector supports structures and `ligand_site_comparisons`. `view("ligand_site_comparisons")` and
  its question alias add native comparisons with original input links and separate
  structural instance/assembly contexts. Unknown comparisons are not negative
  overlaps. The comparison selector shares result/item IDs with the human pane, with exact
  textual equality, membership, ordering and bounded projected pages. Its default
  columns are `ligand_ref`, `comparison_status` and native `site_class`; comparison
  scope and original support remain mandatory. Comparison item support uses
  `ligand_site_support_membership@1`: complete source IDs/states plus one captured
  `source_store_location`, with the original full closure at `support_location`.
  A present source is addressed by appending `Record(id)` to that store path.
  The pane and its machine selections now save through explicit exploration @3,
  with original scientific/source/navigation verification and exact retained
  machine-request lookup. Older @1/@2 meanings stay unchanged; unvisited variants
  remain `not_saved`. See [original comparison reading](pending_proposals/card_saved_ligand_site_comparisons.md). See
  [comparison exploration](pending_proposals/card_ligand_site_comparisons.md).
  See the [nature continuation](pending_proposals/card_nature_exploration.md).
  `item.related()` now returns declared source/subject/object/entity links;
  `link.open()` or `links.follow(item_ref)` opens an exact retained destination.
  Supplied Cards switch to their own profile; missing context has `explorer=None`,
  and multiple supported captures require explicit candidate selection. Every
  transition retains its originating detail and selected view. See the
  [contextual navigation scope](pending_proposals/card_context_navigation.md).
  Experimental structure items and literal `has_structure` declaration/qualifier
  items also offer original `structure_context`, `ligand_context`,
  `assembly_context`, `chain_context` and `numbering_context` destinations. Field
  links preserve exact relationship scope and explicit missing/null/empty/malformed
  states; they do not establish ligand/assembly correspondence. See
  [original structure context](pending_proposals/card_structure_context_navigation.md).
  Supported literal/field and initial scientific views and `AccessSelection`s offer
  `save(path, overwrite=False)`, reopened as a saved `CardView` through
  `sabueso.read_exploration(path, expected_digest=None)`. Captured values, units,
  original support, selections and navigation remain bound to verified inputs.
  `view.validation` reports the actual verification scope; `explorer.start_new()`
  explicitly starts a new local interpretation. Original structures, canonical
  region answers and coverage use frozen historical verification without ordinary
  scientific readers. See the [scientific persistence scope](pending_proposals/card_saved_science.md).
- **Read.** `get(field_path)`, `extract(field_paths)`, `list_fields()`,
  `quantity(field_path)`, `quantity_columns(template)`,
  `relationships(predicate=None, object_ref=None)`.
- **Views.** Each derives knowledge with a named rule:
  - `structures(include_fragments=False, region=None)` and `predicted_structures()`;
  - `oligomer(*, agreement_rule="interface_site_agreement@3")` (development; published 0.14.0 used `@2`) and `ligand_sites()`;
  - `interface_mutations()` (SKEMPI, with ΔΔG under `binding_ddg@1`, #83);
  - `variant_tissue_usage(threshold=0.1, *, usage_rule="pext_at_variant@2")`
    and `isoform_tissue_usage(threshold=0.1, *, usage_rule="isoform_exon_usage@3")`
    derive tissue pext from explicit equal genomic scopes (#138). All overlapping
    records must state the same tissue value; bases count once and missing/conflicting
    coverage is separate. Means use resolved bases per tissue. Explicit
    `usage_rule="pext_at_variant@1"` / `"isoform_exon_usage@2"` retain published
    historical behavior. With `gtex=True`, each tissue retains its UBERON/EFO term
    under `gtex_tissue_key@1`; shared ontology terms never merge tissues;
  - Development `explain_sequence_differences(other)`,
    `explain_variant_tissue_usage(threshold=0.1, *, usage_rule="pext_at_variant@2")`
    and `explain_isoform_tissue_usage(threshold=0.1, *, usage_rule="isoform_exon_usage@3")`
    retain the selected versioned views plus
    exact input pins, selected/alternative assertions, locators, rule parameters,
    source labels and gaps. Their explanation rules are respectively
    `sequence_differences_explanation@1`, `variant_tissue_usage_explanation@2`
    and `isoform_tissue_usage_explanation@2`; explicit legacy usage rules retain
    historical explanation `@1`. Cutoffs are finite dimensionless
    numbers in [0, 1]. They neither acquire data nor reconstruct attribution.
    Equal sequence positions establish no residue correspondence or identity.
    Tissue views report genomic scope, rejected inputs and per-tissue coverage;
    they make no pathogenicity or source-completeness claim.
  - `sequence_differences(other)` (the positions where two equal-length sequences
    differ, nothing aligned, `equal_length_positions@1`, #103);
  - `diseases(grouping_rule="disease_grouping@3")` (development: stored identity
    paths plus identifier-scoped coverage, #144). Explicit `@1` and `@2` retain
    historical lookup/path behavior; published 0.14.0 defaults to `@2`;
  - `terms(use)` (what the sources state about a use of the card's knowledge,
    `terms_propagation@1`, #29; also `Deck.terms(use)` and `Deck.admissible(use)`);
  - `bioactivities(include_indirect=False, thresholds=None)`;
  - `ligands(deck, ...)` and `compare_ligands(deck, other, other_deck, ...)`;
    since 0.13.0, keyword-only `counting_rule="ligand_measurement_count@2"` counts
    distinct included groups across matched molecule items; explicit `@1` retains
    the published source-record counter. `bioactivity.records` reports distinct
    included source relationships under either rule. `measurement_counting` records
    the rule, original input pins and counting bases (per side for comparisons);
  - `literature()` and `claims(topic=None)`;
  - `clinical()` (molecules: indications and trials, #81);
  - Development `chemical_classification()` reads source-bound chemical classes
    and direct/inherited roles with original field membership, source observations,
    identity basis, conflicts and explicit unknowns (`chemical_classification_context@1`).
    Its [rich molecule-profile continuation](pending_proposals/chemical_classification_exploration.md)
    remains required; this native reader is not the complete human panel;
  - `knowledge_state()`;
  - `annotation_support(field_path)` for [typed support and shared dependencies](../docs/content/user/sites_and_interfaces.md#which-statements-share-a-source-or-a-rule)
    on the exact stored Card. Preserves each assertion, scope and conflict offline.
  - `acquisition()` (how the card's statements entered: database, curation,
    extraction, #92);
  - `entities()` and `entity(ref)`;
  - `compare(other, fields=None)` and `compare_knowledge(other, residue_map=None, *, comparison_rule="card_knowledge_diff@2")`.
    Knowledge comparisons require two molecular Cards of the same declared
    type. Residue maps require proteins. New comparisons retain typed values
    and all competing candidates.
    Pass `comparison_rule="card_knowledge_diff@1"` to request the legacy format.
    See the [result migration guide](../docs/content/user/concepts.md#comparing-two-cards).
- **Tables.** `table(view, **options)` gives flat rows; `sabueso.to_dataframe(rows,
  units=None)` needs pandas.
- **Literal extraction (since 0.13.0).**
  - Since 0.13.0, `Card.add_literature_extraction(extraction)` preserves delivered
    literal-rule support and returns a detached reuse event. An older card must be
    explicitly migrated first; different subjects and inconsistent support are refused.
    `Card.literature_intake_traces` returns copies of original runtime events and is
    empty for payload-only readers. Unknown fragment terms cannot enter a terms-profile
    card. `ExtractionStore(path).save(extraction)` preserves the exact original result;
    `records()` reads without credit and `apply(card)` explicitly reuses matching
    records. Neither API uses `CurationStore`.
- **Curation.**
  - `add_literature_assertion(field_path, value, publication, curator, ...)`;
  - `add_literature_relationship(...)`;
  - `add_literature_bioactivity(...)`;
  - `add_literature_engagement(...)`;
  - `add_literature_claim(topic, text, publication, curator, ...)`.
- **Identity and references.** `id`, `snapshot_id()`, `pinned_ref()`.
- **Serialization.**
  - `to_dict()`, `to_json(path)`, `to_sqlite(path, ...)`;
  - `Card.from_dict(data)`, `Card.from_json(path)`, `Card.from_sqlite(path, ...)`.
- **Provenance.** `explain(source_assertion_ids)`: each SourceAssertion's field,
  subject, source, record, version, retrieval and asserted value (#91).
  `explain_literature(publication_ref)` explains the publication's links and both
  legs of structural mention context, with pinned references, qualifier alternatives
  and recorded unlinked PDB mentions (`literature_explanation@1`, since 0.12.0).
  Missing links are `not_on_card`; missing stored support is `partial`.
  Since 0.13.0, `explain_disease(disease_ref)` explains a MONDO disease group at the
  exact card pin (`disease_group_explanation@3` in development; `@2` in 0.14.0),
  following stored association and
  selected annotation-member support, MedGen/MONDO identity and hierarchy steps.
  Stored alternatives/conflicts and whole-card ungrouped context remain visible;
  missing support is `partial`; contradictory targets are ungrouped. Keyword-only
  `grouping_rule="disease_grouping@1"` explicitly uses the historical view and
  `disease_group_explanation@1`, including its exposed lookup ambiguity. No source
  is asked. Explicit grouping `@2` keeps explanation `@2`; development `@3` adds
  `coverage_context` at the exact card pin with original enrichment indexes.
  `MONDO:<seven-digit id>` and `mondo:MONDO:<seven-digit id>`
  select groups, never names or cross-ontology aliases.
  Since 0.13.0, `explain_knowledge_state(knowledge_area=None, knowledge_source=None)`
  explains all state rows or an exact area/source selection at the current or
  loaded historical card pin (`knowledge_state_explanation@1`). Selected fields,
  alternatives/conflicts and counted UniProt relationships have original support;
  absence/curation coverage and matched enrichment reports are classification
  inputs, not negative assertions. Report locators use the pin, field path and
  index; load that card to read them. Related scientific knowledge is separate
  context with per-request membership explicitly `not_recorded`.
  Missing support is `partial`, including fields/relationships whose source can
  no longer be identified. A missing row is `not_on_card`, never evidence of absence.
  No source is asked, mappings rerun, card changed or execution credit added.
  Since 0.13.0, `explain_measurement(measurement_ref)` selects an exact native `REL_`
  record or `MG_` group at this card pin. The current default uses
  `measurement_group_explanation@2`, with explicit measurement @1 for @1 replay. It
  retains actual grouping joins, publication/molecule keys, precision quantities,
  provenance selectors, ambiguity, unresolved-copy and review diagnostics.
  Since 0.13.0, `explain_bioactivity(molecule_ref, include_indirect=False, thresholds=None)`
  selects the exact namespaced item key returned by `bioactivities()`
  (original @1, current default @4). Pass the same options as the explained view. Each
  group retains included records, voters, voter classes and abstention reasons.
  Strongest-class selection and discordance remain explicit. Original measurement
  units, ranges, single-point concentrations, thresholds and consistency checks survive.
  Both readers retain exact relationship/assertion pins and original source versions.
  Whole-card grouping/glossary inputs are separate context because candidate
  uniqueness depends on them. Stored identity records have card/field/key locators,
  never invented SourceAssertion membership or identity paths. Missing input support
  is `partial`; a missing item is `not_on_card`, never inactivity. These readers fetch
  nothing, change no card or credit and do not resolve aliases or explain ligand
  deck/site aggregation. The existing scientific rules and stored schema are unchanged.
  Since 0.13.0, `explain_ligand_site(ligand_site_ref)` selects the native `REL_` id
  from `ligand_sites()`. The 0.16.0 default uses `ligand_site_explanation@2`
  with `ligand_investigation_flag@1`. It retains the actual
  `annotated_site_overlap@3` result with explicit canonical/uncomputed scope, selected annotation fields, alternatives,
  conflicts, original support, numbering and stored structural-instance context.
  No stored annotation/overlap is not external absence; absent instance data keeps
  `spans_chains=None`, and source relevance statements remain separate.
  Development `explain_oligomer(*, agreement_rule="interface_site_agreement@3")`
  returns `oligomer_explanation@3`, the complete matching current `oligomer()` view:
  all source-bound structure declarations, exact original family indices, every
  focal self-interface/family pair and their actual source/coordinate inputs.
  Foreign subjects, uncertain endpoints, missing/invalid/conflicting coverage and
  source/coordinate gaps remain explicit. No structure is silently selected by PDB
  label and no first homomeric interface replaces other declared comparisons.
  Source aggregates are not assigned to physical assemblies; biological relevance,
  geometry and sequence revision agreement are not inferred. RCSB record subjects
  retain their native structure-to-protein basis. Original field alternatives,
  source records, pinned locators and stored request/quality context remain available.
  Existing `@1`/`@2` and their explanations are frozen for explicit historical
  reproduction; published 0.14.0 used default `@2`. Card schema and stored source
  knowledge are unchanged. See [the correction](pending_bugs/quaternary_interpretation_scope.md).
  Since 0.13.0, `explain_ligand(molecule_ref, deck, include_indirect=False, thresholds=None, *, counting_rule="ligand_measurement_count@2")`
  selects the exact SmallMoleculeCard id from `ligands(deck)`
  (`ligand_deck_explanation@2`). Protein and molecule inputs keep distinct pins.
  Actual identity links, class selection, names, measured groups, sites, structure
  flags and deck membership remain visible. Duplicate deck members are retained
  as multiple `items` with partial status, never selected by snapshot/order.
  The 0.16.0 default groups retained entity flags with `ligand_investigation_flag@1`
  and names the crossing explanation `ligand_deck_explanation@6`. Select the
  instance rule `ligand_investigation_flag@2` explicitly when reading native scores.
  The deck's native snapshot id and metadata locate its supplied contents; they
  are not invented KnowledgeStore deck references. Load a saved named/pinned deck
  separately for historical reads. Missing support is partial, missing items are
  not absence, and readers acquire nothing or add credit.
  The #118 correction counts distinct included group ids in `bioactivity.measurements`
  and source relationship ids in `bioactivity.records`. Crossing inputs retain both
  sorted id lists, including groups spanning matched molecule/parent items.
  Explicit `counting_rule="ligand_measurement_count@1"` reproduces the published
  numeric counter, including at historical pins; it still adds the new `records`
  field and counting metadata. Neither historical views nor saved cards are rewritten.
  The explanation records its selected count policy alongside nested support;
  measurement identity, class/voter, assay-scope and site policies are unchanged.
  Under explicit measurement @1, a later provenance or statement join
  removes the `original_not_on_card` singleton diagnostic (#117). Under @2
  a numeric match cannot resolve a missing pointer. Both readings retain
  the original `copy_of` in pinned support. Missing local context leaves
  external coverage unknown.
- **Other.** `to_deck()`, `expand(predicate, ...)` (see `sabueso.expand`).

## Deck

- **Build.** `Deck(cards)`, `add(card, basis=None)`, `extend(cards)`,
  `exclude(candidate, reason, by=None)`, `basis(card_id)`.
- **Explain.** `explain(card_id)`: why a card is in the deck, or why it was left out,
  and the operations that produced the deck (#91).
  With `structure_ref="pdb:1SUX"` and the keyword options of `structure_inventory`,
  explains that protein's inventory item, its group or exclusion, named rules and
  relationship-level SourceAssertion support for all group members. Card and item
  references are pinned; no source is asked (`structure_inventory_explanation@4`).
  `relationship_id=None` reports ambiguity and every original candidate when a PDB
  names multiple retained relationships. Pass the exact id to inspect one declaration;
  foreign/missing ids never fall back to another record. Group support follows exact
  original row/state membership, with each relationship retained once. Frozen @1
  @2 and @3 saved explanations keep their original rules; see the
  [scope correction](pending_bugs/structure_relationship_scope.md).
  Exact unplaced declarations return `status="unplaced"`, their admission basis and
  original support, without a focal item/group. Inventory `@3` and Card structures
  retain them separately under `unplaced`; their admission scopes declarations,
  without certifying coordinate mapping. Protein Card ids must be distinct. See
  [declaration admission](pending_bugs/experimental_structure_admission.md).
  `experimental_structure_coordinates@1` separately checks original canonical
  support and source-declared experimental axes. Unknown scope preserves the
  declaration but leaves sequence comparisons, residue projections and complete
  chains uncomputed; `coordinate_scope` records the precise reason and source ids.
  See [coordinate admission](pending_bugs/experimental_structure_coordinates.md).
- **Derive.** Each derived deck records the operation that produced it:
  - `filter(predicate)`, `sort(key, reverse=False)`;
  - `intersect(other)`, `difference(other)`;
  - `in_lineage(taxon)`;
  - `group_by(field_path)`, `group_by_rank(rank)`;
  - `expand(predicate, limit=50, options=None, terms=None)` (#91).
- **Views.**
  - `identity_audit()`;
  - `structure_inventory(regions=None, include_fragments=False, group_by=None,
    residue_maps=None, reference=None)`;
  - `unique_names(return_cards=False)`;
  - `summarize(fields)`, `compare(other, key_fields)`, `map(fn)`.
- **Identity and serialization.**
  - `ids()`, `snapshot_id()`, `to_list()`;
  - `to_jsonl(path)`, `to_sqlite(path, ...)`;
  - `Deck.from_jsonl(path)`, `Deck.from_sqlite(path, ...)`.

## Stores

- `sabueso.KnowledgeStore(path)`:
  - `save(card, note=None)` and `save_tile(tile)` return pinned references.
    `load(ref)` reads a Card or a typed Tile reference, and `load_tile(ref)`
    reads a Tile directly;
  - `history(card_id)`, `card_ids()`;
  - `source_assertion(ref)`, `relationship(ref)`, `relationships(object_ref=None,
    predicate=None, subject_ref=None, all_revisions=False)`;
  - `save_deck(deck, deck_name, note=None)`, `load_deck(name_or_ref)`,
    `deck_history(name)`, `deck_names()`;
  - `save_packet(packet, packet_name, note=None)`, `load_packet(name_or_ref)`,
    `packet_history(name)`, `packet_names()`;
  - `import_card_table(path, table="cards")`;
  - `as_of(ref, when)` and `revision_as_of(ref, when)`: the card, deck or packet as
    stored by a date, or None; `changed_since(ref, when)` for a card or a packet (#91).
  - `compare_property(card_id, property_name, *, before=None, after=None)`
    compares one registered Card property across the last two saves or
    selected revisions. Each side preserves its local revision, pin, status,
    value, coverage, selection rule, alternatives and exact source references.
    Read `value_changed`, `coverage_changed`, `assertions_changed` and
    `assertion_changes` separately. See the
    [example and semantics](../docs/content/user/storage.md#comparing-one-property-across-saves)
    for missing sides, unknowns and retrieval times (Forgejo #14).
- `sabueso.RetrievalArchive(path)` (#100), three contexts: `recording()` (every answer
  a source client receives is archived), `reusing(max_age)` (answers archived within a
  `datetime.timedelta` are reused except transient server errors 500, 502, 503
  and 504), `replaying(of=None)` (the
  network is never asked; `of` a card replays its build). A card built inside lists
  its answers in `quality.retrievals`. Also `get(ref)`, `find(method, url,
  request_body, max_age=None)`, `sources()` (answers per source, with what their
  licence allows: `sabueso.core.terms.retention`), `stats()`. `NotArchivedError` when a
  replay meets a request the archive does not hold. `Card.explain` links a statement to
  the answers its source gave the build.
- `sabueso.mirrors` (#100): `install(source, release="latest", mirror_dir=None,
  from_file=None, md5=None)`, `status(mirror_dir=None, check=False)`, `update(source,
  policy="manual"|"notify"|"auto", keep=2)`, `remove(source, release)`,
  `using(mirror_dir=None, mode="mirror_first"|"offline", releases=None)`. Sources:
  `bindingdb`. `OfflineError` when a request is made offline.
- `sabueso.CurationStore(path)`: `save(card)`, `apply(card)`, `records()`,
  `retract(source_assertion_id, reason, curator)`, `entities_named(name)`.
- `sabueso.migrate_card(data, store=None)` and `sabueso.refresh_card(card,
  curations=None, store=None, **options)`.
  Development refresh restores declared source/data requests and their saved
  parameters, including failed/unqueried requests. Explicit options override them;
  `None` disables dictionary options and `False` disables flags. Conflicting or
  missing essential known-route parameters raise `StorageError` before acquisition
  unless overridden. `quality.migration[-1].request_restoration` reports the
  restoration basis, unrecorded historical parameters and unsupported selectors.
  Unsupported routes are reported and omitted; refresh does not claim complete
  source portfolio replay. `store=` saves the original and refreshed states.
- Files: `save_card_json`, `save_card_sqlite`, `save_deck_jsonl`, `save_deck_sqlite`.

## Cross-source history

- `sabueso.tools.history.compare_reference(accession, pdb_id, *, before,
  after, history_revision=None, uniprot_client=None, rcsb_client=None)`
  compares the two ends of a UniProt–PDB reference independently.
  [Example](../docs/content/user/storage.md#which-source-changed-a-protein-reference)

## Source access (`sabueso.tools.db`)

Raw records in a provenance envelope, one client per source (`SOURCE_ACCESS.md`):

- `uniprot.get_entry`, `rcsb.get_entry`, `pdb_ccd.get_components`;
- `rcsb.get_entry_versions(identifier, client=None)` lists archived PDBML
  header filenames by version. `rcsb.get_entry_version(identifier, pdb_revision,
  client=None, *, expected_sha256=None)` verifies one exact header.
  [Usage and limits](../docs/content/user/storage.md#reading-an-exact-pdb-revision)
- `rcsb.get_entry_as_of(identifier, as_of, *, history_revision=None,
  include_entry=True, client=None)` selects a model revision by release
  day and reports the availability of that header separately.
  [Example](../docs/content/user/storage.md#which-pdb-revision-was-recorded-by-a-given-date)
- `rcsb.compare_annotation(identifier, "reference_segments", *, accession,
  before, after, history_revision=None, client=None)` compares the
  declared PDB alignments for one base UniProt accession.
  [Example and coverage](../docs/content/user/storage.md#comparing-pdb-reference-segments-between-two-days)
- `uniprot.get_entry_versions(identifier, client=None)` returns the native
  UniSave index and ordered history. `uniprot.get_entry_as_of(identifier,
  as_of, *, include_entry=True, client=None)` selects by first release day
  and verifies the corresponding flat file when requested.
  [Example](../docs/content/user/storage.md#which-uniprotkb-entry-was-recorded-by-a-given-date)
- `uniprot.compare_annotation(identifier, annotation, *, before, after,
  pdb_id=None, client=None)` compares one UniSave value across two release
  days. Select `canonical_sequence` or `pdb_chains` for a single PDB code.
  [Example and unknown results](../docs/content/user/storage.md#comparing-a-uniprot-annotation-between-two-days)
- `uniprot.get_entry_version(identifier, entry_version, client=None)` reads
  an exact UniSave flat file. `uniprot.explore_entry` and
  `uniprot.get_canonical_sequence` accept the same explicit version by
  keyword. [Example with a saved assertion](../docs/content/user/storage.md#following-a-saved-sequence-to-a-uniprotkb-entry-version)
- `pdbe_kb.get_ligand_sites`, `pdbe_kb.get_interface_residues`;
- `interpro.get_site_residues`, `alphafold.get_prediction`;
- `chembl.get_bioactivities`, `chembl.get_molecules`;
- `bindingdb.get_affinities`, `pubchem.get_compound`, `pubchem_bioassay.get_assays`;
- `openplbind.get_selected_affinity(pdb_id, client=...)` reads a pinned local
  OpenPLBind v2 release. Pass `openplbind.SnapshotOpenPLBindClient(training_manifest,
  structure_index, catalog)` with the three original file paths. The
  [OpenPLBind intake guide](pending_proposals/openplbind_source_assessment.md#offline-lookup)
  shows the return contract and the optional SourceAssertion mapping.
- `unichem.get_compound`, `stringdb.get_partners`;
- `ncbi_taxonomy.get_taxon`, `ncbi_gene.get_gene`;
- `skempi.get_mutations`, `mondo.get_term`, `medgen.get_concepts`;
- `europepmc.get_mentions(identifier, limit=5000)` and
  `europepmc.get_annotations(article_ids)`: bibliography by explicit accession, or
  located accession annotations for explicit MED/PMC articles. The latter returns
  source-native sections, providers, tags and quote fragments without enriching cards
  or extracting scientific claims; article terms govern fragment storage (#92);
- `gnomad.get_variants`, `gnomad.get_transcript_variants`, `klifs.get_kinases`,
  `klifs.get_structures`, `gpcrdb.get_receptor`, `sabdab.get_complexes`, `oma.get_orthologs`, `uniref.get_clusters`.

Sources with live and fixture access provide an `Online<Source>Client` and a `Fixture<Source>Client`. The legacy
`create_*_card_*` builders are deprecated and will be removed before 1.0.

## Errors

Defined in `sabueso/core/errors.py`:
- `SabuesoError`, the base;
- `ResolverError`, `SchemaError`, `StorageError`, `ConnectorError`;
- `RecordNotFoundError`;
- `MissingKeyError`, for a source that answers only with a personal key (#86);
- `ArgumentError`, a `ValueError` for refused arguments.

Diagnostics are SMonitor signals with stable codes (`DIAGNOSTICS.md`).

## Stability

- The package is pre-1.0. A breaking change is announced in the release notes, and
  deprecated names are kept until 1.0 when possible.
- Stored cards follow the card schema's versioning policy (`SCHEMA.md`), and older
  cards are read or migrated (`migrate_card`).
- The reference forms are provisional until uibcdf/moli#3 (#53).

## Explicit abstract acquisition (development)

`sabueso.tools.db.europepmc.get_abstract(identifier, client=None)` returns
the optional native abstract on every matching article and a separate
acquisition trace. See [text states and terms](../docs/content/user/literature_and_curation.md#read-an-abstract-from-europe-pmc).
The operation has no Card or ExtractionStore intake. Existing bibliography
and literal extraction APIs remain separate.

## Explicit article metadata (since 0.13.0, #92/#108)

`tools.db.europepmc.get_article(identifier, client=None)` returns the standard source
envelope for pubmed:/pmc:/doi: identifiers, with a detached acquisition trace. Its core
bibliographic projection excludes abstract/full text, preserves native identifiers,
author records, journal/pages/dates and licence declarations, and exposes matching
alternatives/truncation. `extract_literature_mentions(..., article_metadata=envelope)`
explicitly binds one complete source-stated publication identity with separate database
support under `article_metadata_binding@1`. Original fragment assertions/rule/unknown
rights stay unchanged. ExtractionStore, intake and refresh preserve original support;
literature views/explanations and exact packet support retain alternatives/citations.
`Card.terms` and pinned packet terms expose optional `declared_article_terms`; neither
the native licence literal nor an open-access flag grants supplied-fragment rights.

## Development ClinicalTrials.gov reference access (#108/#127)

`sabueso.tools.db.clinicaltrials.get_study_references(identifiers, client=None)`
accepts one NCT id or a nonempty list through ArgDigest and returns the standard
source envelope (`kind: study_references`, `record: {studies, missing}`). Online and
fixture clients expose `study_references(nct_ids)`. Native reference modules are
returned independently of clinical card fields. Both existing study lookup and
this explicit lookup attach original acquisition/portable attribution sidecars;
no linked target is consulted. Explicit Europe PMC article access can enrich the
enclosing workflow bibliography, retaining collective authors as literal CSL names.
This recovered API is delivered in 0.14.0 (#134), with exact-source and installed
Conda qualification. The historical section anchor remains stable. Native access
remains separate from card enrichment, complete private-consumer acceptance and
current live provider health.

## Development bound native originals

`SnapshotAlphaFillClient`, `SnapshotGlyGenClient`, `SnapshotSIFTSClient` and
`SnapshotLigysisClient` accept `(path, *, source_metadata, expected_sha256=None)`
for the existing public `get_*` reader's `client` argument. They cover metadata,
protein detail, mappings, result-page HTML and structure-mapping JSON respectively.
All support gzip. Source, kind, normalized exact query and unknown scientific
revision are checked before file access; the native reader fixes JSON/HTML format
and validates native identity/shape before output. Declared time/terms are caller
context, not independently observed retrieval or permission. Original file hash
covers compressed bytes before decoding. These clients add no automatic card
admission, schema/enricher, cross-source identity join or provider adoption.

### Native UniProt annotation extension (development 0.3.13)

Existing protein card construction/refresh now retains five additional native text
kinds and eight positional feature kinds, including domains, under the published
0.3.13 schema (release 0.14.0). Public signatures and acquisition routes do not change.
`Card.get_residue` preserves source endpoint modifiers and rejects known UniProt
sequence-revision mismatches for placement; retained original features and ECO
support remain available. Source cautions and similarity do not create quality or
identity findings. Migration records the optional refresh gaps. See `SCHEMA.md`,
`FIELD_PATHS.md` and `tests/core/test_uniprot_domain_recovery_offline.py`.

### Development variant and isoform tissue context

Protein explorers now offer `view("variants", options={"mode": "variants"})`
and mode `isoforms`, plus questions `variant_tissue_context` and
`isoform_tissue_context`. The dimensionless `threshold` defaults to 0.1.
Compact-agent `access.select("variants", ...)` shares the captured scoped native
result and supports typed equality, projection, exact members and scalar order.
Full native values/explanations and source/input/quality links retain original
genomic, transcript/CDS and per-tissue uncertainty. See the
[profile](pending_proposals/card_variant_tissue_exploration.md) for exact scope.
The working source enables human, machine and detail saving with independent
logical @29 / shared @30 reading over the preserved SDK230 original. Saved
scientific access reopens exact retained requests and typed options; an unexecuted
request remains `not_saved`. Source reading uses retained data without acquisition.
Complete original-file and copied receiving pass their selected local checkpoint;
[CHECKPOINT](CHECKPOINT.md) owns actual qualification and acceptance limits. Earlier saved menus and interpretations retain their
original meaning. This is development source, not a published release or
scientific/human acceptance.


### Development: natural variants and mutagenesis

For a captured protein Card, `explorer.view("sequence_changes")` and
`explorer.answer("sequence_changes")` share their result and item references with
`explorer.access.select("sequence_changes")`. The LIVE projection retains one
Card annotation occurrence per row, its exact source membership, original axis,
substitution alternatives and the stated missing/deletion flag. Natural variation,
experimental mutagenesis and population genomic variants remain separate scopes.

Use `where={"feature_type": "natural_variant"}` or `"mutagenesis"`, exact
`item_refs`, unique declared `fields`, and scalar `order_by` columns. Positions
require positive integers, `missing` requires a boolean, alternatives require an
original text list, and null remains explicit. Alternatives support exact list
equality and cannot be sorted. Missing/malformed values, source conflicts and
multiple native source contexts retain their distinct meaning. Full mandatory
interpretation accompanies compact values or is deferred with them atomically.

Human `open()`, `explain()` and `related()` retain original source records and
reuse the existing source-bound structural question without an implicit reader.
Original saving is explicitly unavailable pending clean producer capture and
independent saved receiving; unrelated literal saving and Card export remain
available. See the [profile](pending_proposals/card_sequence_change_exploration.md)
and [CHECKPOINT](CHECKPOINT.md) for current qualification. This is development
source; installed/hosted and independent scientific/researcher acceptance remain open.
