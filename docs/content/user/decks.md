# Decks

A `Deck` is a collection of cards that a scientist can reproduce and cite. It records why
each card is in it, which candidates were left out, and how it was derived from another
deck.

## Building a deck, and saying why

Use the PDB accession to read the deposited entities and their Sabueso Cards.
The Deck retains the exact entry Tile and the supported mapping for each member.

```python
import sabueso as sab

deck = sab.get_deck("pdb_id:1TCD")
entry = deck.tile()
print(entry.fields["resolution"])
view = deck.explore().overview()
for member in view.items():
    print(member.context["entity_occurrence"])
    visit = member.open()
    deposit = visit.pdb_entry()
    if deposit is not None:
        print(deposit.subject_ref, deposit.revision)
    assert visit.back() is view
```

Both `member.pdb_entry()` and `visit.pdb_entry()` follow the exact Tile
reference recorded for that occurrence. This also works after saving and
reopening the Deck exploration. They return `None` when the occurrence has
no recorded deposit. For example, a protein in an in-memory system can have
several known PDB associations without identifying the origin of its coordinates.

The same accession can select the inputs for MolSysMT and Sabueso. If the
project needs to verify a shared deposit revision, retain the original file
or acquisition receipt used by MolSysMT and compare its accession and
declared revision with the Tile. A call with an in-memory system describes
its represented entities and keeps the deposit of origin unspecified.

```python
import molsysmt as msm

molsys = msm.convert("1TCD")
represented = sab.get_deck(molsys)
```

The deposited and represented Decks may have different member revisions.
When independent source support identifies the same molecule, its Card ID is
the same. The deposited entry can add a source statement to that Card. The
native occurrence retains the observed chains and its identity outcome.
Opening a captured Tile from a Deck works offline. Use
`card.pdb_entries()` to list a protein's known PDB associations, then
`sab.get_tile("pdb_id:1TCD")` to open an entry on demand.
Pass `card.pdb_entries(related_tiles=[entry])` to include a captured entry's
exact pin alongside the association. `sab.get_tile(entry)` reuses that capture.

For a native Deck you can supply `sequence_references=` to compare the observed
protein chains with a local collection. A chain match ranks candidates. Use
`entity_assignments=` when a source explicitly identifies a represented entity.
The Deck keeps the supporting record and the original native scope.
A compound comparison can also retain a candidate Card from its source. Open
the capture with `deck.candidate_card(pin)` using the occurrence's
`candidate_card_ref`. The original member and its resolution stay in the Deck.

Open a deposited assembly from its retained entry. Each assembly has its
own pin and preserves its native generator and operator records.

```python
entry = sab.get_tile("pdb_id:2V5B")
first = entry.assembly("1")
second = entry.assembly("2")
entry.save_reading("2v5b-assemblies.json.gz", related_tiles=[first, second])
```

Open that file with **Open reading…** in Explorer. Choose an assembly to
inspect its operator expression, then choose **View original assembly
declaration** for the exact source row.

## Read an exact RefSeq protein Card

```python
import sabueso as sab

card = sab.get_card("refseq:XP_628120.1")
sequence = card.get(canonical_sequence=True, output="both")
taxon_id = card.get(taxon_id=True)
accession = card.get(refseq_accession=True)
```

A bare accession.version works as well. `canonical_sequence` reads
the Card's primary sequence for that exact RefSeq version. NCBI's
annotation status remains visible in
`card.get("annotations.refseq_record_comment.value")`. The version
suffix selects a sequence. A supersession claim requires a provider
response about the record's lifecycle. When the provider declines the exact
lookup, `sab.resolve()` exposes `record_status` in the decision. Possible
outcomes include `missing`, `superseded`, `withdrawn` and `retrieval_failed`.

```python
entry = sab.get_tile("pdb_id:3KRS")
card = sab.get_card("refseq:XP_628120.1", pdb_entry=entry)
context = card.quality["refseq_pdb_context"]
```

The optional captured entry supplies the deposited chain and sequence
declarations. Sabueso compares declared constructs with RefSeq after
matching the recorded taxon and locus. The original UniProt accession
and any reported withdrawal stay in the context, with their own source
references. Molecular identity and template admission require their own evidence.

Use `RetrievalArchive.recording()` and `RetrievalArchive.replaying()`
around both calls for replay. For local tests, pass a `FixtureRefSeqClient`
as `refseq_client`, alongside fixture RCSB and UniProt clients.

### Find structural references without loading structures

Ask the exact RefSeq Card for a separate report when you need links.

```python
card = sab.get_card("refseq:XP_628120.1")
references = card.refseq_structure_references()
experimental = references["experimental"]
predicted = references["predicted"]
print(experimental["status"], [row["entry_ref"] for row in experimental["entries"]])
print(predicted["status"], predicted["model_status"])
```

For `XP_628120.1`, the December 2026 capture gives `acquired ['pdb:3KRS']`
and `absent not_queried`. NCBI links this version to MMDB 78490, which
lists 3KRS. UniProtKB returned no exact cross-reference. The prediction
service was never queried. This leaves model availability open.

Each entry has an `mmdb_id` and two `source_assertion_ids` pointing into
`experimental["source_assertions"]`. A link provides a lead for inspection.
Chain identity, sequence correspondence and template suitability need
separate checks. To fetch a PDB Tile, choose a row and call
`sab.get_tile(row["entry_ref"])`. The lookup leaves `card.pdb_entries()`
and the Card snapshot unchanged.

To check individual chains, use that same Card and its detached report.
If the Card already has a PDB context, reuse the exact Tile that supplied it.

```python
entry = sab.get_tile("3KRS")
comparison = card.compare_constructs(entry, structure_references=references)
for chain in comparison["chains"]:
    print(chain["label_asym_id"], chain["status"], chain.get("segments"))
for assembly in comparison["assemblies"]:
    print(assembly["target_copies"], assembly["ligands"]["status"])
```

In the 3KRS capture, both chains map construct positions 22–271 to
RefSeq positions 1–250. The MMDB link, source taxon, ordered locus and
complete deposited reference support the correspondence. The historical
UniProt identifier remains a deposit annotation. The assembly retains
all occurrences including sodium and UNX. See the [construct comparison](structures.md#compare-a-deposited-construct-with-a-protein-card)
for coordinate checks and the meaning of missing positions.

Inspect `predicted["pointers"]` for the matching UniProtKB records.
Sabueso asks AlphaFold DB for metadata, including complexes, only for
one unambiguous accession with an explicit matching AlphaFold DB link.
`predicted["models"]` keeps versioned candidates on their UniProt axes.
For example, the `NP_010335.1` control returned a monomer and a complex.
Model files require a separate request.

Check each branch's `status` before using its rows. `absent` applies only
to the checked scope. `ambiguous` retains alternatives. `partial` marks
incomplete coverage, including the limit of 100 MMDB summaries or
100 UniProtKB results. `unavailable` covers unsupported scope or missing
archived inputs. `retrieval_failed` reports a source or response error.

To repeat a specific lookup, save the input Card and keep the report
alongside the archive.

```python
store = sab.KnowledgeStore("cards.sqlite")
pin = store.save(card)
archive = sab.RetrievalArchive("references.sqlite")
with archive.recording():
    references = card.refseq_structure_references()
with archive.replaying(of=references["retrievals"]):
    replay = store.load(pin).refseq_structure_references()
assert replay["card_ref"] == references["card_ref"]
assert replay["experimental"] == references["experimental"]
assert replay["predicted"] == references["predicted"]
```

## Read molecular properties and their sources

Ask for a property by its public name. A Deck returns one cell per Card
occurrence. A single Card returns its value directly.

```python
sequences = deck.proteins.canonical_sequences()
protein = deck.cards[0]
sequence = protein.get(canonical_sequence=True)
sources = protein.get(canonical_sequence=True, output="source")
answer = protein.get(canonical_sequence=True, output="both")
print(len(sequence), sources[0].name, sources[0].record_id)
# 251 UniProt P52270
```

`output="value"` is the default. `output="source"` gives the citations
supporting the value. `output="both"` gives `answer.value`, `answer.sources`,
`answer.status` and any relevant alternatives, coverage or binding details.
A Card still supports literal reads such as `protein.get("sequence.primary.value")`.
Request two properties together to get named and aligned columns.

```python
report = deck.query().get(canonical_sequence=True, sequence_changes=True)
```

With MolSysMT, one cell corresponds to one native molecule. You can use
`selection='molecule_type == "protein"'` on the generic getter or use
`deck.proteins`. `card_type="protein"` limits the Cards eligible to supply
knowledge. A molecule whose identity is unresolved keeps its position with
value `None`. For a collection of annotations, `[]` indicates the scope was
consulted and has no retained annotations.

For 1TCD, the freshly built PDB Deck can supply the original model for
comparison. The getter checks the supplied model and the Deck's PDB entry
revision before applying the deposited PDB-to-UniProt correspondence.

```python
molsys = msm.convert("pdb_id:1TCD")
deck = sab.get_deck("pdb_id:1TCD")
scope = dict(molecular_system=molsys, selection='molecule_type == "protein"')
indices, readings = deck.query(**scope).get(
    canonical_sequence=True,
    annotated_binding_sites=True,
    return_indices=True,
    output="both",
)
sequence = readings["canonical_sequence"][0].value
sites = readings["annotated_binding_sites"][0].value
site_sources = readings["annotated_binding_sites"][0].sources
```

The matched 1TCD original gives indices `[0, 1]` and the same full canonical
sequence in both cells. The `deck.proteins.canonical_sequences(molecular_system=molsys)`
shortcut gives the same two sequences. `canonical_sequence()` is its singular
alias. Each site keeps its reference position and a verified placement also
carries its copy's zero-based `group_index`. Each citation's `item_indices`
identifies the sites it supports.

### Reading native positions

To locate the active residues on individual molecules, keep the site
table and expand its observations by copy. Use only placed indices in
a MolSysMT selection.

```python
sites = deck.proteins.site_table(molecular_system=molsys, site="active")
positions = sites.placements()
for p in positions:
    print(p["molecule_index"], p["residue_label"], p["group_index"], p["status"])

groups = [p["group_index"] for p in positions if p["status"] == "placed"]
if groups:
    print(msm.get(molsys, element="group", selection=groups, group_name=True))
```

In the original 1TCD model the two annotations give four placements.

| Molecule | PDB chain | UniProt | Construct position | MolSysMT group |
| --- | --- | --- | ---: | ---: |
| 0 | A | H96 | 94 | 92 |
| 0 | A | E168 | 166 | 164 |
| 1 | B | H96 | 94 | 341 |
| 1 | B | E168 | 166 | 413 |

Use the indices returned for your system. Extracting a fragment changes
the local indices. The [site table](bioactivities.md#filter-the-site-table)
keeps the original citation and status for each position, including
those without an assigned group.

`annotated_binding_sites`, `annotated_active_sites` and `sequence_changes` retain the reference
annotation for each copy. For a verified construct, read
`sites[0]["placements"][0]` for the first position in the first site.
`reference_position` and `construct_position` count from one.
`molecule_index`, `chain_index` and `group_index` count from zero.
For example, reference position 12 in 1TCD maps to construct position
10 on both chains and to native groups 8 and 257 respectively.

A position with `status="unrepresented"` can carry a more specific `reason`.

| Reason | Meaning |
| --- | --- |
| `unobserved_in_copy` | The construct includes the position and this copy lacks observed coordinates there. |
| `deleted_from_construct` | An explicit deposited deletion removes this reference position. |
| `outside_declared_mapping` | The verified segments leave this position unmapped. The sources establish no deletion there. |

For example, 1TCD includes reference position 3 in both constructs.
Chain A lacks coordinates for it. Chain B represents it at group 248.
A residue excluded by a selection keeps `outside_selection`. An observed
residue outside an extracted fragment keeps `outside_fragment`.
An ambiguous or unverified placement has no assigned group.
With `output="both"`, inspect
`readings["annotated_binding_sites"][0].binding["coordinate"]["construct"]`
when available for the per-copy ranges, the Card pin and the supporting
assertion IDs. The same placement fields are available through `sab.get`.

For [ligand queries](bioactivities.md#where-are-these-sites-in-my-system),
inspect each record's `binding_sites`. Each site keeps its own `placements`.
On an RCSB instance, `contact_placements` identifies the individual contacts
that the original deposit supports on this copy.

For a [partial reference](structures.md#compare-a-deposited-construct-with-a-protein-card),
inspect `construct["reference_interval"]` before interpreting missing
positions. In 1MO0, Q10657 position 1 is outside the declared mapping
on both chains. Position 2 maps to construct position 22 on both chains,
with coordinates only on A. Binding positions 10 and 12 and active
positions 94 and 164 have observed groups on both copies.

The automatic check covers matching single-model deposits with retained
coordinates and unambiguous source correspondence. The Deck keeps the model
for the current session. For a reopened Deck, pass the original file as
`coordinate_source`, or supply a source-backed entity assignment for the
molecular identity. If sequence is the available corroboration, the getter
keeps the slot `unassigned` and detailed output lists compatible Card pins
under `answer.binding["sequence_candidates"]`.

For a native protein, `answer.explain()["native"]` reports the molecule,
entity and available checks. Start with `answer.explain()["summary"]`
when a result is empty. A Deck built from `sab.get_deck(molsys)` can
hold a local entity with no verified accession. If your preparation
records identify it, pass the documented `entity_assignments` when
building the Deck. You can then read reference annotations. Their
positions stay `unmapped` until a residue correspondence is available.
To check an original file with a Deck, use the Deck containing the
matching PDB entry Tile.

An assignment in `entity_assignments` applies to the specified entity.
For example, identifying the water in 1TCD leaves both protein copies
mapped. Confirming the protein's accession keeps the residue positions
for each copy. If an explicit accession disagrees with the verified
coordinate assignment, the getter returns `None`. With `output="both"`
the answer has status `ambiguous`, reason `conflicting_assignments` and
both identifiers in `binding["assignment"]` and `binding["coordinate"]`.

A PDB Deck can still be built from captured records when its optional
coordinate file is unavailable. Check `answer.binding["coordinate_status"]`
after binding a native system. For example, `coordinate_reference_not_archived`
means the model was missing during replay. Pass the original local file
through `coordinate_source` to verify the copies without downloading it.

The {download}`offline molecular-system example <../../../examples/user_journeys/molecular_system_query.py>`
also reads the formula, InChIKey and molecular weight of the BTS ligand in
1SUX. Its explicit assignment uses `pdb.ligand:BTS` from the deposited ligand
record. The Card's CCD assertion links that code to its exact InChIKey.
With detailed output, `answer.binding["assignment_source_assertion_ids"]`
identifies the statements supporting the code-to-InChIKey match.
Run it from the development checkout with the public fixtures available.

To compare [tested compounds and their deposited copies](bioactivities.md#which-ligand-copy-in-my-model-matches-a-tested-compound),
pass a separate ligand Deck to `deck.proteins.ligand_site_links()` with
the molecular system. A protein-only selection still checks ligand partners
outside the selection. Their molecule indices refer to the full system.

Use `deck.proteins.ligand_profile_table(ligand_deck=ligands, site="linked")`
to [filter reported observations](bioactivities.md#filter-the-ligand-profile-table)
by ligand identity, measurement, construct and availability of a site.
On a query bound to a molecular system, use
`query.proteins.ligand_profile_table(endpoint="Kd")` to keep a single
observation for repeated copies of the same captured protein.

A PDB Tile has its own properties. For example,
`deck.tile().get(resolution=True, output="both")` returns the deposited
resolution quantities and their exact sources. Use
`sab.query(cards=[protein], tiles=[entry], molecular_system=molsys)` when
you have captured the objects separately.

### Queryable properties

A **queryable property** is a public name accepted by the scientific getter.
A **field path**, such as `sequence.primary.value`, addresses part of a stored
Card. Use `card.get(canonical_sequence=True)` to ask for the supported
property. A positional string such as `card.get("canonical_sequence")`
looks for a literal field of that name and can return `None` even when
the sequence is known.

Display a Card or Tile in Jupyter and expand **Browse properties**
to see the supported names and descriptions. The preview shows selected
records from this capture. For a Deck, use the bracketed position to
open a member with `deck.cards[0]`. The preview shows up to five members
in their current order. Use `deck.tile()` when an entry is linked.
See {doc}`quickstart` for a complete offline example.

Use `output="source"` for supporting citations or `output="both"` for
the value, citations and status. With a molecular system, a known protein
and its copies occupy distinct slots, while any unresolved copy retains
its slot with value `None`.

List the names that a Card or Tile type accepts before constructing an object.
The same census is available on a Card, Tile, Deck, bound query or molecular
family. Listing uses local type metadata.

```python
sab.list_properties(card_type="protein")
sab.list_properties(tile_type="pdb_entry")
sab.list_properties()  # Full census grouped by category and type.
sab.list_properties(direct=True)  # Only the names accepted by sab.get.
sab.list_properties(direct=True, card_type="protein", include_aliases=True)
deck.proteins.list_properties(include_aliases=True)
deck.tile().get(experimental_methods=True, output="both")  # Deposited 1TCD methods.
```

A single Card or Tile checks each requested name against its type. A Deck
or Tile collection keeps the positions of all its occurrences. Rows whose
types lack a requested property have value `None` and status
`not_applicable`. An empty Deck still accepts the molecular property names.
Multi-property output uses the canonical name for each column.

On a captured publication Tile, ask for title, journal and year with the
same keywords whether the Tile came from Europe PMC or through a ChEMBL assay.

```python
paper.get(title=True, journal=True, publication_year=True, output="both")
```

Journal text preserves the source's spelling or abbreviation. The publication
year is an integer. If one capture contains different supported values for a
property, the detailed result reports the alternatives with their citations.

For a peptide Deck built from a supplied MolSys, `observed_sequences` reads
the captured peptide chains with their input indices, labels and projection
rules. When querying by molecule, the original checked MolSys can supply
the local binding. A generic molecular Card exposes its captured
`entity_declaration` and any reported `component_id`.

Biological assembly properties use the deposited declaration. For example,
`deck.tile().assembly("1").get(assembly_details=True, output="both")`
reads its reported oligomeric details and their PDB citation.

Ask for molecular identity and PDB references with the same getter.

```python
deck.get(name=True, organism=True, canonical_sequence=True)
protein.get(pdb_entries=True, output="both")
entry.get(deposition_date=True, primary_citation=True, assembly_refs=True)
```

`pdb_entries` and `assembly_refs` return references from the capture.
Open the specific Tile when you need to read that entry or assembly.
`molecular_weight` returns a quantity in daltons. `isomeric_smiles` uses
the stored isomeric representation, which preserves the stereochemistry
declared by the source.

Quantities such as `tpsa`, `resolution` and `molecular_weight` use
PyUnitWizard in both value and detailed output. Counts such as
`hydrogen_bond_donors` and `hydrogen_bond_acceptors` return integers.
`logp` returns a list of dimensionless values with their reported methods.
With `output="both"`, each citation's `item_indices` shows which results
it supports.

```python
protein.get(uniprot_accession=True, catalytic_activity=True, isoforms=True)
compound.get(tpsa=True, logp=True, output="both")
```

Ask for [reported ligands and effects](bioactivities.md#ask-for-one-property-or-several)
on the same axis as the other molecular properties.

```python
changes = deck.proteins.mutation_effects()
reactions = deck.proteins.catalytic_activity()
inhibitors = deck.proteins.inhibitors(output="both")
```

These shortcuts also work on `card.proteins` for a single protein.
Use `deck.query(ligand_deck=molecules)` to reuse one captured Deck of
small-molecule identities across several queries.

`isoforms` returns the captured identifiers and sequence statuses.
Inspect the detailed status for entries that report no isoforms.

Disease synonyms retain their source type. `equivalent_ids` lists only
identifiers for which the source declares equivalence. Clinical study phases
retain their registry labels and order. `study_enrollment` returns the
reported participant count and enrollment type, for example
`{"count": 2854, "type": "ACTUAL"}`. When a capture has only part of this
record, the detailed answer reports partial coverage.

```python
disease.get(synonyms=True, equivalent_ids=True)
study.get(study_phases=True, study_enrollment=True, output="both")
```

### How can I get a property?

`describe_property` works wherever you can list properties. It reads the
local catalogue, even on an empty Deck. No records or clients are opened.

```python
info = sab.describe_property("reported_ligands")
print(info["direct"], info["direct_sources"])
print(info["enrichment"], info["enrichment_sources"])
print(info["additional_sources"], info["optional_inputs"])

deck.proteins.describe_property("canonical_sequences")["name"]  # canonical_sequence
deck.tile().describe_property("resolution")["requirements"]
sab.describe_property("interfaces", tile_type="pdb_assembly")["sources"]
```

Use `card_type=` or `tile_type=` to narrow a shared name. For example,
protein `interfaces` uses PDBe-KB. An assembly Tile reads PDBePISA records.
The dictionary also gives the description, aliases, shortcut, applicable
types and whether the reader supports positional placement.

For a [protein table](bioactivities.md#choose-a-protein-table),
`sab.describe_property("ligand_profiles")["table"]` gives the Card
method and its filters. A property without this view returns `None`
in that field.

1. **Read a capture.** Use `card.get(..., output="both")` and
   [`answer.explain()`](bioactivities.md#why-is-the-ligand-list-empty)
   to check what is present. The descriptor's `sources` field names typical
   providers. The actual citations are in `answer.sources`. On a protein
   answer, [`next_steps`](bioactivities.md#what-would-complete-this-comparison)
   offers local previews for the unchecked scope. The same field on a
   table takes its filters into account. A [compound answer](#what-would-complete-a-compound-reading)
   can suggest an identity lookup or a separate measurement input.
2. **Plan an extension.** If `info["enrichment"]` is a dictionary,
   pass it to `card.plan_enrichment(**info["enrichment"])` on the matching
   `enrichment_anchor`. Check `retained`, `acquire`, `sources` and `blocked`.
   For a Deck, select matching Cards with `card_type=` or `member_indices=`.
   Apply the plan with `enrich` to obtain a new revision.
3. **Check other inputs.** When `enrichment` is `None`, the getter flag itself
   cannot plan a source request. Check `requirements`, `client` and
   `additional_sources` for separate options. For example, a captured
   solubility read needs a PubChem CID and a BigSolDB client.

The tables below list the canonical flag first, followed by any aliases.
**Direct sources** shows the normal property route through `sab.get`.
Input identification may need other records. **Enrichment by flag** lists
the requested providers. Core means a UniProt Card already carries the
entry used by the reader. A dash means that route is unavailable.
Actual calls depend on the identity, retained records, source terms and
archive policy.

<!-- BEGIN GENERATED PROPERTY CENSUS -->

#### `protein` Cards

| Property | Default value per subject | Direct sources | Enrichment by flag | Shortcut |
| --- | --- | --- | --- | --- |
| `canonical_sequence`, `canonical_sequences` | Complete canonical amino acid sequence as a string. | UniProt | Core | `deck.proteins.canonical_sequences()` |
| `supplied_sequence` | Normalized amino acid sequence of the explicitly supplied FASTA record. | — | — |  |
| `annotated_binding_sites` | List of source-reported binding sites with native placements when verified. | UniProt | Core | `deck.proteins.annotated_binding_sites()` |
| `annotated_active_sites` | Source-reported catalytic residues and their roles, with native placements when verified. | UniProt | Core | `deck.proteins.annotated_active_sites()` |
| `sequence_changes` | List of reported natural variants and experimental mutagenesis, with native placements when verified. | UniProt | Core | `deck.proteins.sequence_changes()` |
| `name` | The preferred name of the molecular entity or disease in the capture. | UniProt | — |  |
| `organism` | The source-reported scientific name of the protein's organism. | UniProt | — |  |
| `taxon_id` | The reported NCBI taxonomy identifier as an integer. | UniProt | — |  |
| `pdb_entries` | List of retained PDB entry references with the sources for each association. | UniProt | — |  |
| `uniprot_accession` | The UniProt accession attached to the protein Card. | UniProt | — |  |
| `refseq_accession` | The exact RefSeq protein accession and version. | — | — |  |
| `q_biolip_sites` | Q-BioLiP assembly sites for one accession, with ligand instances, relevance and both residue axes. | UniProt, Q-BioLiP | Q-BioLiP | `deck.proteins.q_biolip_sites()` |
| `road_sites` | ROAD sites by ligand instance, with PDB residues, distance quantities and geometric class. | UniProt, ROAD | ROAD | `deck.proteins.road_sites()` |
| `reaction_participants` | Rhea participants per UniProt reaction reference, with side, stoichiometry and explicitly supported roles. | UniProt, Rhea | Rhea | `deck.proteins.reaction_participants()` |
| `reaction_ligand_links` | Reaction participants with independently reported sites and direct measurements linked by exact chemical identity. | UniProt, Rhea, PDBe-KB, ChEMBL, BindingDB, UniChem | Rhea, PDBe-KB, ChEMBL, BindingDB | `deck.proteins.reaction_ligand_links()` |
| `enzyme_kinetics` | SABIO-RK kinetic entries by construct, reaction and conditions, with quantities and publication IDs. | UniProt, SABIO-RK | SABIO-RK | `deck.proteins.enzyme_kinetics()` |
| `enzyme_modulators` | BRENDA inhibitor and activator records for this accession, with shared reference IDs. | UniProt, BRENDA | BRENDA | `deck.proteins.enzyme_modulators()` |
| `regulatory_relations` | SIGNOR relations in either direction, with the original participant and taxon contexts. | UniProt, SIGNOR | SIGNOR | `deck.proteins.regulatory_relations()` |
| `activity_regulators` | SIGNOR statements explicitly increasing or decreasing this protein's activity in its taxon. | UniProt, SIGNOR | SIGNOR | `deck.proteins.activity_regulators()` |
| `activity_regulation` | Reported regulation of protein activity, with the original wording, molecule scope and ECO references. | UniProt | Core | `deck.proteins.activity_regulation()` |
| `catalytic_activity` | List of reported catalytic reactions with EC numbers and Rhea identifiers when supplied. | UniProt | Core | `deck.proteins.catalytic_activity()` |
| `ligand_effects` | Declared ligand roles, their own measurements and conditions, independent sites and verified copies of tested compounds. | UniProt, PDBe-KB, ChEMBL, BRENDA | PDBe-KB, ChEMBL, BRENDA | `deck.proteins.ligand_effects()` |
| `inhibitors` | Explicit inhibitor declarations by source, with the original assay, role or kinetic participant reference. | UniProt, ChEMBL, BRENDA | ChEMBL, BRENDA | `deck.proteins.inhibitors()` |
| `activators` | Explicit activator declarations by source, with the original assay, role or kinetic participant reference. | UniProt, ChEMBL, BRENDA | ChEMBL, BRENDA | `deck.proteins.activators()` |
| `binding_sites` | Binding annotations and sites with separate placements for reference residues, reported contacts and verified ligand copies. | UniProt, PDBe-KB | PDBe-KB | `deck.proteins.binding_sites()` |
| `reported_sites` | Binding, active and family site observations with source ligands, canonical residue labels and separate native placements. | UniProt, PDBe-KB | PDBe-KB | `deck.proteins.reported_sites()` |
| `reported_ligands` | Reported ligand forms with names, identity support, sites, actions and measurements. | UniProt, PDBe-KB, ChEMBL, BindingDB, UniChem | PDBe-KB, ChEMBL, BindingDB | `deck.proteins.reported_ligands()` |
| `ligand_profiles` | Sites, direct assays, Kd and Ki, entry measurements, declared roles and reviewed site effects by exact ligand, with coverage gaps. | UniProt, PDBe-KB, ChEMBL, BindingDB, BRENDA, UniChem, RCSB PDB | PDBe-KB, ChEMBL, BindingDB, BRENDA | `deck.proteins.ligand_profiles()` |
| `ligand_site_links` | ChEMBL and BindingDB measurements per tested record, with sites, residue placements and verified copies of the exact chemical form. | UniProt, PDBe-KB, ChEMBL, BindingDB, UniChem | PDBe-KB, ChEMBL, BindingDB | `deck.proteins.ligand_site_links()` |
| `ligand_measurements` | Direct-target measurements by tested form and assay, retaining units, limits and documents. | UniProt, ChEMBL, BindingDB, UniChem | ChEMBL, BindingDB | `deck.proteins.ligand_measurements()` |
| `binding_affinities` | Kd and Ki assay records with distinct endpoint types, limits, quantities and sources. | UniProt, ChEMBL, BindingDB, UniChem | ChEMBL, BindingDB | `deck.proteins.binding_affinities()` |
| `mutation_effects` | Natural variants and experimental changes with full descriptions, clauses and feature-level support. | UniProt | Core | `deck.proteins.mutation_effects()` |
| `site_mutations` | Sequence changes with overlapping binding, active and family sites on the verified canonical sequence. | UniProt, PDBe-KB | PDBe-KB | `deck.proteins.site_mutations()` |
| `interface_mutations` | Paired SKEMPI binding measurements with the full mutation set, partner chains, conditions and supported positions. | UniProt, SKEMPI | SKEMPI | `deck.proteins.interface_mutations()` |
| `kinetic_participants` | Kinetic entries with links from parameters to reaction participants within each experimental construct. | UniProt, SABIO-RK | SABIO-RK | `deck.proteins.kinetic_participants()` |
| `variant_references` | Selected ClinVar VCV aliases, cited observations and verified UniProt feature positions. | — | — | `deck.proteins.variant_references()` |
| `site_effects` | Deposited ligand instances, their primary publications, reviewed effects with exact assay or change references and copy-specific contacts. | — | — | `deck.proteins.site_effects()` |
| `catalytic_comparisons` | Curated pairs of kinetic parameters with verified source support and matched reported contexts. | — | — | `deck.proteins.catalytic_comparisons()` |
| `enzyme_activity` | Regulation, explicit ligand roles, mutation mentions, kinetic experiments and curated comparisons with their own scope and support. | UniProt, PDBe-KB, ChEMBL, BRENDA | PDBe-KB, ChEMBL, BRENDA | `deck.proteins.enzyme_activity()` |
| `functional_effects` | Complete local effects report with scoped changes, roles, ligands, experiments, conflicts and coverage. | UniProt, PDBe-KB, ChEMBL, BindingDB, BRENDA, UniChem | PDBe-KB, ChEMBL, BindingDB, BRENDA | `deck.proteins.functional_effects()` |
| `subcellular_locations` | List of reported subcellular locations with any retained scope or topology. | UniProt | — |  |
| `isoforms` | List of reported isoform identifiers, sequence statuses and alternative sequence references. | UniProt | — |  |
| `oligomeric_state` | Reported protein subunit statements with exact recognized states and counts. | UniProt | — | `deck.proteins.oligomeric_state()` |
| `biological_assemblies` | Deposited assembly declarations with their structure identifiers and stoichiometry. | RCSB PDB | — | `deck.proteins.biological_assemblies()` |
| `deposited_ligand_measurements` | Measurements relayed by PDB entry and component, with independent contact instances and original providers. | RCSB PDB | — | `deck.proteins.deposited_ligand_measurements()` |
| `interfaces` | Source-reported partner residues for a protein or detailed PDBePISA interfaces for an assembly. | UniProt, PDBe-KB | PDBe-KB | `deck.proteins.interfaces()` |

#### `small_molecule` Cards

| Property | Default value per subject | Direct sources | Enrichment by flag | Shortcut |
| --- | --- | --- | --- | --- |
| `solubility` | List of experimental solute mole fractions with solvent, temperature and publication from a supplied BigSolDB 2.0 snapshot. | PubChem, BigSolDB | Supply `bigsoldb_client` | `deck.small_molecules.solubility(bigsoldb_client=client)` |
| `name` | The preferred name of the molecular entity or disease in the capture. | PubChem | — |  |
| `molecular_formula` | The reported molecular formula as text. | PubChem, PDB CCD | — | `deck.small_molecules.molecular_formula()` |
| `inchikey` | The reported InChIKey. | PubChem, PDB CCD | — | `deck.small_molecules.inchikey()` |
| `isomeric_smiles` | The SMILES from the stored isomeric representation field. | PubChem | — |  |
| `molecular_weight` | The reported molecular weight as a quantity in daltons. | PubChem, PDB CCD | — | `deck.small_molecules.molecular_weight()` |
| `tpsa` | The reported topological polar surface area as a quantity in square angstroms. | PubChem | — |  |
| `hydrogen_bond_donors` | The reported number of hydrogen-bond donors as an integer. | PubChem | — |  |
| `hydrogen_bond_acceptors` | The reported number of hydrogen-bond acceptors as an integer. | PubChem | — |  |
| `logp` | List of reported dimensionless logP values and their methods, with separate source support. | PubChem | — |  |
| `pubchem_cid` | The retained PubChem compound identifier as text. | PubChem | PubChem |  |
| `inchi` | The source-reported InChI representation. | PubChem, PDB CCD | — | `deck.small_molecules.inchi()` |
| `connectivity_smiles` | The source's connectivity SMILES, without stereochemical assignment. | PubChem | PubChem |  |
| `rotatable_bonds` | List of rotatable bond counts with the method for each count. | PubChem | — |  |
| `logd` | Reported n-octanol/water logD readings with pH, methods and reference codes. | PubChem, Zenodo 13208946 | Supply `partition_client` | `deck.small_molecules.logd(partition_client=client, ph=7.4)` |
| `partition_coefficients` | Reported n-octanol/water logPN and logPI for neutral and ionized species, respectively. | PubChem, Zenodo 13208946 | Supply `partition_client` | `deck.small_molecules.partition_coefficients(partition_client=client)` |
| `pka` | Reported pKa by source row with available labels, references, standard errors and strict limits. | PubChem, Zenodo 13208946, SAMPL7, Literature | Supply `partition_client` or `sampl7_client` | `deck.small_molecules.pka(partition_client=client)` |
| `intrinsic_solubility` | SAMPL7 intrinsic solubility estimates from the general solubility equation in mol/L. | PubChem, SAMPL7 | Supply `sampl7_client` | `deck.small_molecules.intrinsic_solubility(sampl7_client=client)` |
| `chemical_stability` | Percentage of test compound remaining in aqueous buffer, with exposure time and conditions. | PubChem, SAMPL7, Literature | Supply `sampl7_client` | `deck.small_molecules.chemical_stability(sampl7_client=client)` |
| `kinetic_solubility` | OpenADMET kinetic solubility measurements and strict limits in micromolar. | PubChem, OpenADMET ExpansionRx | Supply `openadmet_client` | `deck.small_molecules.kinetic_solubility(openadmet_client=client)` |
| `microsomal_clearance` | Liver microsomal intrinsic clearance (CLint) in mL/min/kg by assay species, with strict limits. | PubChem, OpenADMET ExpansionRx | Supply `openadmet_client` | `deck.small_molecules.microsomal_clearance(openadmet_client=client)` |
| `caco2_permeability` | Caco-2 apparent permeability A to B in cm/s with the original scale and strict limits. | PubChem, OpenADMET ExpansionRx | Supply `openadmet_client` | `deck.small_molecules.caco2_permeability(openadmet_client=client)` |
| `caco2_efflux_ratio` | Dimensionless Caco-2 efflux ratios and strict limits. | PubChem, OpenADMET ExpansionRx | Supply `openadmet_client` | `deck.small_molecules.caco2_efflux_ratio(openadmet_client=client)` |
| `fraction_unbound` | Percent unbound in mouse plasma, brain and gastrocnemius muscle, by matrix. | PubChem, OpenADMET ExpansionRx | Supply `openadmet_client` | `deck.small_molecules.fraction_unbound(openadmet_client=client)` |
| `molar_solubility` | Source-derived solute concentrations in mole per liter with original conditions and citations. | PubChem, BigSolDB | Supply `bigsoldb_client` | `deck.small_molecules.molar_solubility(bigsoldb_client=client)` |
| `tested_targets` | Targets with measurements of this exact tested form, grouped by target record. | PubChem, UniChem, ChEMBL | — | `deck.small_molecules.tested_targets(target_deck=proteins)` |
| `chembl_id` | The retained ChEMBL molecule identifier. | PubChem, UniChem, ChEMBL | ChEMBL |  |
| `aromatic_rings` | The reported aromatic ring count. | PubChem, UniChem, ChEMBL | ChEMBL |  |
| `chebi_id` | The retained ChEBI accession. | PubChem, UniChem, ChEBI | ChEBI |  |
| `chemical_classes` | ChEBI classes with verified membership for this chemical identity. | PubChem, UniChem, ChEBI | ChEBI |  |
| `chemical_roles` | ChEBI roles with reported categories and direct or inherited assignment when supported. | PubChem, UniChem, ChEBI | ChEBI |  |

#### `peptide` Cards

| Property | Default value per subject | Direct sources | Enrichment by flag | Shortcut |
| --- | --- | --- | --- | --- |
| `entity_declaration` | The captured entity declaration with its source identifiers and reported instances. | — | — |  |
| `observed_sequences` | List of observed peptide sequences with the input chain indices, labels and projection rules. | — | — |  |

#### `molecular_entity` Cards

| Property | Default value per subject | Direct sources | Enrichment by flag | Shortcut |
| --- | --- | --- | --- | --- |
| `entity_declaration` | The captured entity declaration with its source identifiers and reported instances. | — | — |  |
| `component_id` | The reported chemical component code when the declaration includes one. | — | — |  |

#### `pdb_entry` Tiles

| Property | Default value per subject | Sources |
| --- | --- | --- |
| `resolution` | List of deposited resolution quantities with units. | RCSB PDB |
| `experimental_methods` | List of experimental method names in deposited order. | RCSB PDB |
| `deposition_date` | The original PDB deposition date as an ISO calendar date. | RCSB PDB |
| `primary_citation` | The PDB entry's reported primary citation record, including identifiers and authors when supplied. | RCSB PDB |
| `assembly_refs` | List of unambiguous PDB assembly references in deposited order. | RCSB PDB |
| `biological_assemblies` | Deposited assembly declarations with their structure identifiers and stoichiometry. | RCSB PDB |
| `deposited_ligand_measurements` | Measurements relayed by PDB entry and component, with independent contact instances and original providers. | RCSB PDB |

#### `disease` Tiles

| Property | Default value per subject | Sources |
| --- | --- | --- |
| `name` | The preferred name of the molecular entity or disease in the capture. | MONDO |
| `definition` | The reported disease definition with its references when supplied. | MONDO |
| `synonyms` | List of reported disease synonyms with their original synonym types. | MONDO |
| `equivalent_ids` | List of identifiers the source declares equivalent to the disease. | MONDO |

#### `pdb_assembly` Tiles

| Property | Default value per subject | Sources |
| --- | --- | --- |
| `assembly_details` | The deposited assembly description and oligomeric details. | RCSB PDB |
| `assembly_generators` | The deposited generator records with chain lists and operator expressions. | RCSB PDB |
| `assembly_operators` | The deposited assembly operator records in source order. | RCSB PDB |
| `interfaces` | Source-reported partner residues for a protein or detailed PDBePISA interfaces for an assembly. | PDBePISA |
| `pisa_summary` | The captured PDBePISA assembly summary with computed surface area and interface count. | PDBePISA |

#### `interface` Tiles

| Property | Default value per subject | Sources |
| --- | --- | --- |
| `interface_context` | Source, PISA version, native interface ID and exact assembly capture. | PDBePISA |
| `interface_participants` | Both reported participants in source order, with molecule and chain identifiers. | PDBePISA |
| `interface_area` | PDBePISA area for the selected interface as a physical quantity. | PDBePISA |
| `contact_counts` | Reported contact counts by PDBePISA category, including zeros. | PDBePISA |
| `contacts` | Atom pairs and distance quantities by PDBePISA contact category. | PDBePISA |
| `residue_surfaces` | All reported participant residues with accessible and buried surface areas, including zero burial. | PDBePISA |
| `buried_residues` | Participant residues with strictly positive reported PDBePISA burial, in source order. | PDBePISA |

#### `prediction_confidence` Tiles

| Property | Default value per subject | Sources |
| --- | --- | --- |
| `global_confidence` | Global model confidence scores declared by the prediction artifacts. | AlphaFold DB, AlphaFold 3 |

#### `publication` Tiles

| Property | Default value per subject | Sources |
| --- | --- | --- |
| `title` | The reported article title or the registry's brief study title as text. | Europe PMC, ChEMBL |
| `journal` | The reported journal name or abbreviation as text. | Europe PMC, ChEMBL |
| `publication_year` | The reported publication year as an integer. | Europe PMC, ChEMBL |

#### `assay` Tiles

| Property | Default value per subject | Sources |
| --- | --- | --- |
| `assay_organism` | The organism named in the assay record. | ChEMBL |
| `assay_confidence_score` | The ChEMBL confidence score for the reported assay-to-target assignment. | ChEMBL |

#### `clinical_study` Tiles

| Property | Default value per subject | Sources |
| --- | --- | --- |
| `title` | The reported article title or the registry's brief study title as text. | ClinicalTrials.gov |
| `study_status` | The clinical registry's reported overall study status. | ClinicalTrials.gov |
| `study_conditions` | The clinical registry's reported conditions in source order. | ClinicalTrials.gov |
| `study_phases` | List of clinical study phases as reported by the registry. | ClinicalTrials.gov |
| `study_enrollment` | The reported participant count and enrollment type, such as actual or estimated. | ClinicalTrials.gov |

<!-- END GENERATED PROPERTY CENSUS -->

## Inspect a small molecule

A compound Card can retain identifiers from several sources. Ask for the
ones present in your capture and inspect the citations for each answer.

```python
identifiers = card.get(pubchem_cid=True, chembl_id=True, chebi_id=True, output="both")
counts = card.get(aromatic_rings=True, rotatable_bonds=True)
terms = card.get(chemical_classes=True, chemical_roles=True, output="both")
```

The rotatable bond count can differ by method. Each reading retains the
reported method when available. ChEBI terms require the original membership
and a verified link to the chemical identity of the Card. Roles retain
direct or inherited assignment when stated. Use
`card.chemical_classification()` to inspect unsupported memberships and
identity checks. Reading these Card fields does not fetch additional sources.
For direct retrieval from a molecular system or SMILES, see
[linked chemical records](direct_properties.md#linked-chemical-records).

### What would complete a compound reading?

Start with a minimal vincristine Card. Ask what chemical roles are
reported and inspect the next step before requesting more records.

```python
base = sab.get_card("chembl:CHEMBL90555", unichem=False)
answer = base.get(chemical_roles=True, output="both")
why = answer.explain()
print(why["summary"], why["request_gaps"])
for step in why["next_steps"]:
    if step["method"] == "plan_enrichment" and step["subject_ref"] == base.pinned_ref():
        plan = base.plan_enrichment(**step["options"])
        print(plan["sources"], plan["blocked"])
```

Here the plan checks UniChem for links and ChEBI for roles. To accept
that scope, call `rich = base.enrich(chemical_roles=True)`. The original
Card remains available. On `rich`, the next question about `pubchem_cid`
can reuse the retained UniChem response. A missing descriptor such as
`logp` on a CCD Card can suggest the provider option `pubchem=True`.
The suggestion respects the Card's terms and recorded lookups.
Inspect `request_gaps` for a failed request before deciding to retry.
An empty list of steps can also mean that no verified route is available.

The detailed answer is local. It never fetches the proposed records.
On a Deck, inspect each cell separately and use the Card matching
`subject_ref`. A direct lookup with `sab.get` has no retained Card to
extend. For logP, keep the value and method together. ChEMBL calculates
ALogP on the parent compound and PubChem reports XLogP3. These estimates
do not give a measured distribution coefficient at a particular pH.

## Recognize copies from a captured compound

A [MolSys converted from a SMILES](direct_properties.md#experimental-distribution-and-partition)
can supply explicit aromatic bond evidence even when some integer orders
are absent. Inspect `answer.binding["chemistry"]["bond_evidence"]` for
`bond_order` or `covalent_multiplicity`. If RDKit inferred aromaticity
and the submitted structure lacks independent support, a matching
PubChem record can remain a candidate in the inventory.

A native system can label a molecule `unknown` even when its SDF supplies
an explicit chemical graph. Sabueso compares that graph with the isomeric
SMILES in a captured PubChem record or the stereo descriptor in a PDB
Chemical Component Dictionary record. For example, read a Card
once, then query both copies of caffeine locally.

```python
import molsysmt as msm
import sabueso as sab

caffeine = msm.convert(msm.systems["caffeine"]["caffeine.sdf"])
pair = msm.merge([caffeine, caffeine], keep_ids=False)
card = sab.get_card("pubchem:2519", unichem=False)
indices, answers = card.get(
    molecular_system=pair,
    selection=[0, 1, 0],
    pubchem_cid=True,
    return_indices=True,
    output="both",
)
assert indices == [0, 1, 0]
assert [answer.value for answer in answers] == ["2519"] * 3
assert sab.find_molecules(pair, card) == [0, 1]
print(answers[0].binding["rule"], answers[0].binding["identity_assertion_ids"])
```

Use the same arguments with `deck.get` after saving and reopening a Deck.
The getter searches only the available Cards. Repetitions of one Card
pin share a result. Distinct matching pins leave the answer `ambiguous`.
An incomplete graph without an independent identity source leaves the slot
unassigned. Use `output="both"` to see the reason. The original molecular
type remains in `answer.binding["molecule_type"]`.

When you build a Deck from a MolSys, copies of one entity must support
a common identity. Query the same system with `output="both"` to see
why an entity stayed local. For example, if one copy has incomplete
chemistry, that copy reports `insufficient_chemical_state`. An intact
copy checked against the same source can report `other_copy_unverified`.
Read `answer.binding["inventory_reason"]` for the entity-level decision
and `answer.binding["chemical_check"]` for the individual copy. A MolSys
alone supplies no PDB origin for this check.

An explicit `pubchem:` or `pdb.ligand:` assignment checks the named source.
Automatic matching and an assignment by the Card's exact `inchikey:` anchor
require agreement among its verified graphs. A contradictory graph blocks
the match even when the key is an exact match. Inspect
`answer.binding["chemical_conflicts"]` when the reason is
`conflicting_source_chemical_representations`. Each entry retains the
Card pin and the original descriptors with their supporting assertion IDs.
See [whole-molecule selection](sites_and_interfaces.md#find-whole-molecules-on-the-loaded-system)
for the difference between a component label and a verified graph.

The PDB Deck can also check a [deposited component](sites_and_interfaces.md#which-copy-corresponds-to-a-deposited-ligand)
on its original coordinate axis. In the public 1SUX example, BTS is the
small molecule at index 9.

```python
model = "temp_data/rcsb_structural_context/coordinates/1sux.bcif.gz"
system = msm.convert(model)
deck = sab.get_deck("pdb_id:1SUX")
indices, keys = deck.small_molecules.inchikey(
    molecular_system=system, return_indices=True
)
assert indices == [9] and keys == ["XBNHRNFODJOFRU-UHFFFAOYSA-N"]
```

Use `deck.get(molecular_system=system, selection=[9], inchikey=True,
output="both")` to inspect `binding["deposited_component"]` and the
separate native `chemical_check`. When the Deck no longer holds the
coordinate bytes, for example after reopening JSONL, supply
`coordinate_source=model` to repeat the comparison locally. A captured
Card by itself needs the corresponding entry Tile for this check.

For [4HHB and 6TIM](sites_and_interfaces.md#how-can-i-check-repeated-ligands-and-missing-stereochemistry),
request the original CCD definition when building the Deck. For example,
`sab.get_deck("4HHB", ccd_client=pdb_ccd.OnlineCCDClient(definitions=["HEM"]))`
uses `pdb_ccd` from `sabueso.tools.db`. A resolved definition allows the Deck
to retain the coordinate reference even when UniProt is unavailable.

The `deck.small_molecules` shortcuts include native small molecules and
copies of type `unknown` with a supported compound match. Use `deck.get`
to retain every selected position, including unresolved copies.

## Compare logD at a given pH

For a small-molecule Card, choose the question first.

| Question | Getter | What to compare |
| --- | --- | --- |
| What distribution was reported at this pH? | `logd=True, ph=7.4` | Individual n-octanol/water observations, methods and reference codes |
| What partition values were reported for each species? | `partition_coefficients=True` | `logPN` for the neutral species and `logPI` for the ionized species |
| Which pKa values does the deposit list? | [`pka=True`](#read-reported-pka-values) | Source rows, acid/base labels and pKa references |
| What estimates are already on the Card? | `logp=True` | Calculated values by provider and method |

The first three questions need a separate measurement source. The following
example uses public ibuprofen CID 3672. The online reader downloads the
[August 2024 table](https://doi.org/10.5281/zenodo.13208946) and asks
PubChem to check matching public SMILES from that table.

```python
import sabueso as sab
from sabueso.tools.db import partition_distribution as partition

card = sab.get_card("pubchem:3672", unichem=False)
query = card.query(partition_client=partition.OnlinePartitionClient())
answer = query.get(logd=True, ph=7.4, output="both")
for citation in answer.sources:
    row = answer.value[citation.item_indices[0]]
    print(row["value"], row["method"], row["reference_codes"], citation.locator)
```

Row 30 reports 1.44 and leaves the method blank. Row 141 reports 1.07
by shake flask. Both give pH 7.40. The values and pH are dimensionless
PyUnitWizard quantities. Use `reported_value` and `reported_ph` for the
original text. Reference codes belong to the deposit. Repeated rows can
share a reference.

```python
all_four = query.small_molecules.logd()
two_at_lower_ph = query.small_molecules.logd(ph=(2.0, 4.5))
by_species = query.small_molecules.partition_coefficients()
print(answer.coverage[0]["selection"])
```

An interval includes both ends. The filter applies only to logD. Each
of the four rows also supplies a logPN and a logPI, each with its own
support. The query reuses the same release and identity checks. On an
unbound Card or Deck, pass `partition_client` to `get` or directly to
`small_molecules.logd` and `small_molecules.partition_coefficients`.

For local work, supply the original CSV and a client holding PubChem
structure replies. A local CSV alone lets you inspect the source.

```python
from sabueso.tools.db.pubchem import FixturePubChemClient

client = partition.SnapshotPartitionClient(
    "LOGD_DATABASE_AUG24.csv", pubchem_client=FixturePubChemClient("saved_responses")
)
original = partition.get_records(client=client)["record"]
print(original[29])
```

The [offline walkthrough](https://git.uibcdf.org/MolI/sabueso/src/branch/main/examples/user_journeys/molecule_properties.py)
uses the checkout's saved responses. To check a result, inspect
`answer.binding["partition_identity"]`. Sabueso requires a supported
PubChem CID, standard InChIKey and matching isomeric graph. PubChem must
return just that CID for the deposited SMILES. This cannot establish
unspecified sample form, temperature or uncertainty. With `output="both"`,
`coverage[0]["source_rows"]` retains the complete matched source rows
before filtering. When a candidate lacks confirmation, look under
`coverage[0]["unassigned"]` and check `answer.explain()`. An empty list
means the checked scope yielded no match. A missing client leaves the
value at `None`. The Card stays unchanged.

## Read reported pKa values

Use `pka=True` with `partition_client`, `sampl7_client` or both. Each
client selects its own source. With both clients, the partition rows
come first, followed by SAMPL7. Matching numbers keep separate citations.
For a Deck, use `deck.small_molecules.pka()` with the same clients.

Use the partition client to compare the pKa and logD columns of the
[Bertsch et al. deposit](https://doi.org/10.5281/zenodo.13208946).
The pH belongs to the logD experiment. It only filters that column.

```python
import sabueso as sab
from sabueso.tools.db.partition_distribution import OnlinePartitionClient

ibuprofen = sab.get_card("pubchem:3672", unichem=False)
q = ibuprofen.query(partition_client=OnlinePartitionClient())
results = q.get(pka=True, logd=True, ph=7.4, output="both")
answer = results["pka"]
print(answer.explain()["summary"])
for row in answer.value:
    print(row["row"], row["value"], row["type"], row["reference_codes"])
```

This returns four pKa rows and two logD rows. The pKa readings have
dimensionless PyUnitWizard values. `reported_value` preserves their
original spelling. To see repetitions together, read
`answer.coverage[0]["reporting"]["groups"]`.

| Reported pKa | Label | Reference codes | Original data rows |
| --- | --- | --- | --- |
| 4.91 | Acid | 1,6,16 | 30 |
| 5.2 | Acid | 1,6,16 | 139, 140, 141 |

Each row has a separate citation in `answer.sources`. The groups help
locate repeated text. These rows alone cannot establish the number of
independent measurements or assign a value to a particular ionization
step. The deposit leaves species, step, site, method, temperature,
solvent, ionic strength and uncertainty unspecified for pKa.

Use `q.small_molecules.pka()` for the original list. On a Card or Deck
pass `partition_client` to the shortcut. For example, check how the
labels change within the trimethoprim record.

```python
trimethoprim = sab.get_card("pubchem:5578", unichem=False)
answer = trimethoprim.small_molecules.pka(
    partition_client=OnlinePartitionClient(), output="both"
)
print(answer.explain()["summary"])
```

Row 63 labels 7.12 as `Acid`. Rows 67–69 use `Base` and leave the pKa
reference blank. Each keeps its own label and reference. Sabueso
reports the difference and leaves the dissociating species unknown.

### Means, standard errors and lower bounds

The [SAMPL7 macrostate table](https://github.com/samplchallenges/SAMPL7/blob/1.1/physical_property/pKa/analysis/macrostate_analysis/pKa_experimental_values.csv)
labels 20 means and their standard errors. The
[release table](https://github.com/samplchallenges/SAMPL7/blob/1.1/physical_property/experimental_data/Experimental_Properties_of_SAMPL7_Compounds.csv)
also reports two lower bounds. You can inspect any of these by the
original ID, even when PubChem cannot assign a CID.

```python
from sabueso.tools.db import sampl7

entry = sampl7.get_pka("SM28")
row = entry["reading"]
print(row["relation"], row["limit"])  # > 12
print(row["value"], row["uncertainty"])  # None None
```

For a Card, use `card.small_molecules.pka(sampl7_client=client)` or
`card.get(pka=True, sampl7_client=client)`. The [direct example](direct_properties.md#read-sampl7-pka)
uses the same client. SM26 has mean 4.91 and standard error 0.01.
Both quantities are dimensionless. The measured species, microscopic
transition and site remain unspecified. SM30 and SM39 have
`measurement_kind="extrapolated"`. The authors [extrapolated to zero
methanol](https://escholarship.org/content/qt3k75582x/qt3k75582x.pdf#page=20).

For combined queries, use `output="both"` and check `answer.coverage`.
Each source has its own status and indices into `answer.value`. If a
source fails, the other source's supported values remain available
with `status="partial"`. Check the query scope before comparing values.

## How much compound remained in buffer?

Ask for `chemical_stability` to see the fraction remaining at the
reported time. [SAMPL7 1.1](https://doi.org/10.5281/zenodo.5637494)
covers 22 compounds. The same client can read the intrinsic solubility
estimate in the same query.

```python
import sabueso as sab
from sabueso.tools.db import sampl7

card = sab.get_card("pubchem:14947392", unichem=False)
client = sampl7.OnlineSAMPL7Client()
answer = card.small_molecules.chemical_stability(sampl7_client=client, output="both")
print(answer.explain()["summary"])
for row in answer.value or []:
    print(row["value"], row["duration"], row["reported_temperature"])
for source in answer.sources:
    print(source.record_id, source.locator, source.item_indices)
```

For SM26, **91.4% remained after 5 hours**. The SAMPL7 column gives
nominal pH 7.4 in `ph`. The [published method](https://escholarship.org/content/qt3k75582x/qt3k75582x.pdf#page=19)
gives the buffer range 7.40–7.60 in `buffer_ph_range`. It specifies
simulated intestinal fluid without pancreatin and a test concentration
of 100 µM. The authors measured the change in LC/MS peak area at room
temperature. The numeric `temperature` and `uncertainty` remain unknown.
The two citations support one reading. A single time point cannot
establish a half-life or metabolic clearance.

For a Deck, use `deck.small_molecules.chemical_stability(sampl7_client=client)`.
If PubChem cannot confirm the assignment, inspect the candidate rows
under `answer.coverage[0]["unassigned"]` when present. You can also
[read the source by ID](direct_properties.md#chemical-stability-in-buffer).

## Compare free fractions by matrix

[ExpansionRx](https://zenodo.org/records/21504733) reports the percentage
of compound that remains **unbound** in mouse plasma, brain and
gastrocnemius muscle. Read the matrix alongside the quantity.

```python
import sabueso as sab
from sabueso.tools.db import openadmet

card = sab.get_card("pubchem:162755169", unichem=False)
query = card.query(openadmet_client=openadmet.OnlineOpenADMETClient())
free = query.small_molecules.fraction_unbound(output="both")
print(free.status, free.explain()["summary"])
for item in free.value or []:
    print(item["species"], item["matrix"], item["value"], item["limit"])

transport = query.get(caco2_permeability=True, caco2_efflux_ratio=True, output="both")
print(transport["caco2_permeability"].status)
```

For `E-0010600` the reported plasma result is 0.6% free (0.006 as a
fraction). Brain and muscle are blank, so `free.status` is `partial`.
Both measurements of transport are blank too. A Deck accepts the same
options through `deck.get` or `deck.small_molecules` and keeps one
result per selected Card. Each source measurement keeps its own locator.
See [the direct query](direct_properties.md#caco-2-transport-and-the-free-fraction)
for a compound with both transport measurements.

## Compare clearance by species

Read [OpenADMET ExpansionRx](https://zenodo.org/records/21504733)
liver microsomal intrinsic clearance with an explicit client. Binding
the query lets several questions reuse the same table and structure checks.

```python
import sabueso as sab
from sabueso.tools.db import openadmet

card = sab.get_card("pubchem:162755169", unichem=False)
client = openadmet.OnlineOpenADMETClient()
query = card.query(openadmet_client=client)
answer = query.get(microsomal_clearance=True, output="both")
print(answer.explain()["summary"])
print(answer.coverage[0]["missing_cells"])

human = query.small_molecules.microsomal_clearance(assay_species="human")
print(human[0]["value"])
```

For this Card the original compound is `E-0010600`. The selection
determines what counts as a complete answer.

| Requested species | Reported CLint in mL/min/kg | Status |
| --- | --- | --- |
| All three | Human 112.1, mouse 273.4, rat cell blank | `partial` |
| Human | 112.1 | `known` |
| Rat | No reading | `not_stated` |
| Mouse | 273.4 | `known` |

For a Deck use `deck.small_molecules.microsomal_clearance(openadmet_client=client)`.
Each list keeps source rows in order. Each observation has its own column
and citation. Use the [source reader](direct_properties.md#liver-microsomal-clearance)
for the original OpenADMET compound ID. For an offline query supply
`SnapshotOpenADMETClient` with the raw file and a PubChem structure client.

A reported zero is a numeric measurement. A strict bound keeps its
operator and quantity separately. The human and mouse cells for
`E-0017007` say `< 0.0`. Both readings carry a `review` flag because
that strict upper bound leaves no nonnegative value. The release
reports clearance per kilogram and leaves the scaling procedure
unspecified. A half-life or a [percentage remaining in buffer](#how-much-compound-remained-in-buffer)
requires separate evidence.

## Read small-molecule solubility

Choose the quantity first. The source and method affect what the number means.

| Question | Property | Source and interpretation |
| --- | --- | --- |
| What fraction of the solution is solute? | `solubility` | BigSolDB experimental mole fraction |
| Which concentration did the source derive? | `molar_solubility` | BigSolDB concentration in mol/L from that observation |
| What intrinsic solubility did the authors estimate? | `intrinsic_solubility` | SAMPL7 general solubility equation, mol/L |
| What did the kinetic assay report? | `kinetic_solubility` | OpenADMET raw concentration or strict limit, µM |

For example, the public compound below has a reported upper bound.

```python
import sabueso as sab
from sabueso.tools.db import openadmet

card = sab.get_card("pubchem:162755169", unichem=False)
client = openadmet.OnlineOpenADMETClient()
answer = card.get(kinetic_solubility=True, openadmet_client=client, output="both")
print(answer.explain()["summary"])
for row in answer.value or []:
    if row["limit"] is not None:
        print(row["relation"], row["limit"])
    else:
        print(row["value"])
```

The [raw OpenADMET table](https://doi.org/10.5281/zenodo.21504733)
gives `< 1.56` for E-0010600. The threshold is a PyUnitWizard quantity
in `limit`. The measured `value` is unknown. Find the original text in
`reported_value` and the full rows in `answer.coverage[0]["source_rows"]`.
Inspect `missing_value_rows` when a matched record has a blank cell.
Two matching source IDs can each carry their own record.

Use `deck.small_molecules.kinetic_solubility(openadmet_client=client)`
for several Cards. [Direct reads and source identifiers](direct_properties.md#intrinsic-estimates-and-kinetic-limits)
also work for an individual compound. The two extra sources require an
explicit client and leave the saved Card unchanged.

### BigSolDB conditions

Ask for the actual conditions even before supplying the snapshot.

```python
caffeine = sab.get_card("pubchem:2519", unichem=False)
pending = caffeine.get(
    solubility=True, solvent="water", temperature=("298 K", "298.15 K"), output="both"
)
print(pending.explain()["next_steps"])
```

If the CID is missing, follow the proposed `plan_enrichment` on
`pubchem_cid` first. On the enriched Card repeat the question using
`card.get(**step["read_options"])`. Conflicting CIDs require review
through `card.get(pubchem_cid=True, output="both").alternatives`.
Sabueso withholds the solubility lookup until the conflict is resolved.

Use a Card with a supported PubChem CID and the original
[BigSolDB 2.0 CSV](https://zenodo.org/records/15094979) as an explicit input.

```python
from sabueso.tools.db.bigsoldb import SnapshotBigSolDBClient

client = SnapshotBigSolDBClient("BigSolDBv2.0.csv")
(step,) = pending.explain()["next_steps"]
assert step["method"] == "get" and step["subject_ref"] == caffeine.pinned_ref()
water = caffeine.get(**step["options"], bigsoldb_client=client)
print(water.coverage, [s.locator for s in water.sources])
```

The `get` step keeps the original solvent and inclusive bounds. Its
`required_inputs` names the client you supply separately. For caffeine
this selects two rows out of 103. For several Cards, share the same
snapshot across the Deck.

```python
query = deck.query(bigsoldb_client=client)
answers = query.small_molecules.solubility(solvent="water", output="both")
concentrations = query.small_molecules.molar_solubility(
    solvent="water", temperature="298 K", output="both"
)
```

The query reads each PubChem CID once across both requests. The first
returns all experimental mole fractions in water. The second selects
only concentrations that BigSolDB derived for rows in water at 298 K.
Both preserve temperature, solvent, publication and the original CSV row
in each citation. Unavailable pH, form and method remain unknown. Use
`card.get(solubility=True, bigsoldb_client=client, solvent="water")` on one
compound. See [condition filters and missing concentrations](direct_properties.md#solubility-measurements).
The source module exposes `get_solubility(cid, client)` for the original rows.

## Keep Deck readings and membership

In Explorer, **Save Deck journey** on a PDB Deck member's overview keeps
that molecular occurrence and the return through its PDB Tile, if you
followed the Tile to get there. After reopening, use **Back** to return
through the Tile. Use **Save reading** for an individual Card reading.

```python
import sabueso
from sabueso.core.deck import Deck

deck = Deck([])
for accession in ("P52270", "Q4DV43"):
    card, resolution = sabueso.resolve(accession, taxonomy=True)
    deck.add(
        card,
        basis={
            "query": "TIM of trypanosomatids",
            "rules": resolution.decision["rules"],
        },
    )

deck.exclude(
    "sabueso:protein:uniprot:Q4DV43", reason="strain variant of P52270", by="curator"
)
print(deck.meta["membership"], deck.meta["excluded"])
```

- `add(card, basis=...)` records why a card belongs: a query, a rule, a curator
  (`meta["membership"]`).
- `exclude(candidate, reason, by=None)` leaves a candidate out, with its reason
  (`meta["excluded"]`). An exclusion needs a reason.
- `sabueso.ambiguity_deck(resolution)` turns the candidates of an ambiguous resolution
  into a deck, and `sabueso.ligand_deck(card)` builds the deck of a protein's ligands
  ({doc}`bioactivities`).

## Following relationships into a deck

`sabueso.expand_associations(card, predicate)` follows the requested molecular
relationships and lists supported links to related Tiles. Open a selected Tile
with `sabueso.get_tile(link["subject_ref"])`.

```python
associations = sabueso.expand_associations(
    card, ["associated_with", "has_bioactivity"], limit=20
)
molecules = associations["deck"]
disease_links = [link for link in associations["tiles"] if link["kind"] == "disease"]
```

- Each member's basis names the card it came from, and every relationship and
  SourceAssertion that brought it: source, record, version and retrieval time.
- Molecular references become one member when their sources state that they
  identify the same molecule. A disease link retains its source identifier
  and support. Opening it uses MONDO's stated equivalences, where available.
- What cannot be followed is excluded, with the reason:
  - `no_card_type`: Sabueso has no card for it, e.g. a Reactome pathway;
  - `not_resolved: <status>`: the resolution did not give a card;
  - `limit`: past the limit (50 by default). Each member is a whole card, so the limit
    keeps expansion affordable. The entities with the most statements are followed
    first, and a cut is reported.
- `options` passes resolve options per entity type:
  `{"protein": {...}, "small_molecule": {...}}`. `terms` builds every
  member under a terms profile ({doc}`terms`).
- A predicate outside the relationship vocabulary is refused.

Historical `expand()` workflows and saved Decks can also contain disease Cards.
For a new disease workflow, open a disease Tile with `get_tile()` and pass it to
`disease_targets()` or `disease_drugs()`.

## Explaining why

`deck.explain(card_id)` answers why a card is in a deck: its membership basis, the rule
and origin of the deck, and the operations that derived it. For a candidate that was
left out, it gives the exclusion and its reason. A card's SourceAssertions are traced
back with `card.explain(source_assertion_ids)`:

```python
if molecules.cards:
    why = molecules.explain(molecules.cards[0].id)
    ids = [a["id"] for s in why["basis"]["statements"] for a in s["source_assertions"]]
    card.explain(ids)
```

`deck.explain(card_id, structure_ref="pdb:1SUX", ...)` instead explains an item of the
structural inventory, including the pinned support of every member of its group. Pass
the same inventory options; see {doc}`structures`.

An id the card does not hold is reported as `found: False`, never dropped.

In the development rules `disease_targets@2` and `disease_drugs@2`, `explain()` also
reports the exact original disease identity and native association or indication
statements under `support`. This includes candidates excluded by a limit or whose
cards could not be built. Older decks remain readable and report support that was
not recorded; see {doc}`disease_association`.

For these development decks, `terms(use)` includes the members and all embedded
source context, including excluded candidates. Development `admissible(use)` uses
`disease_deck_admission@1`: all embedded context must allow the use, then whole
member cards are admitted only if their resolved knowledge and every stored native
statement allow it. Shared unknown/restricted terms refuse the operation; finer
filtering by terms of use is not implemented. See {doc}`terms` for the report and historical pins.

## Deriving decks

Each derived deck lists the operations that produced it in `meta["operations"]`. An
operation whose parameters cannot be recorded (a Python predicate) says so.

- `filter(predicate)` and `sort(field_path, reverse=False)`. Cards without a value go
  last.
- `intersect(other)` and `difference(other)`, by card id.
- `in_lineage(taxon)` keeps the cards whose organism is `taxon` or descends from it, by
  lineage name as UniProt states it (`"Trypanosomatida"`, `"Metazoa"`). Cards whose
  lineage is not stated are left out and listed in `meta["lineage_not_stated"]`: not
  stated is not "outside".
- `group_by(field_path)` groups cards by a resolved value, e.g. `annotations.taxon_id`.
- `group_by_rank(rank)` groups cards by genus, family or any NCBI rank. It needs cards
  built with `taxonomy=True`; cards without it are grouped under `None`. A misspelt rank
  is refused.

## Views across the deck

- **`identity_audit()`** reports redundant entries, strain variants, fragments and
  paralogs among the protein cards, each with its basis (rule
  `protein_identity_audit@1`). It never merges cards. When two entries state their gene
  in databases that do not overlap, the basis says `gene_loci: not_comparable`. A
  resolution by name can ask NCBI Gene to decide it: pass `ncbi_gene=True`
  ({doc}`resolving`).
- **`unique_names(return_cards=False)`** lists the distinct names the cards carry
  (canonical names, synonyms, abbreviations and gene names), as `numpy.unique` lists
  distinct values.
  - Spellings that differ only in case, spaces or hyphens are one name.
  - With `return_cards=True` it also gives, per name, the cards that carry it.
  - Names are shared on purpose: "TIM" abbreviates the enzyme's name, so every
    organism's triosephosphate isomerase carries it. A shared name never joins cards;
    accessions and gene loci identify an entry.
- **`structure_inventory(...)`** puts the proteins' structures side by side, grouped by
  state ({doc}`structures`).
- **`summarize(field_paths)`, `compare(other, key_fields)`, `map(fn)`**: tabular summaries
  and comparisons.

## Saving and citing a deck

```python
store = sabueso.KnowledgeStore("knowledge.db")
ref = store.save_deck(deck, "trypanosomatid_tims", note="first cohort")
print(ref)  # sabueso:deck:trypanosomatid_tims@sha256:… pins this exact revision
same = store.load_deck(ref)  # each card in the state it was saved in
```

Decks can also be written as JSONL or SQLite files (`deck.to_jsonl(path)`,
`deck.to_sqlite(path, ...)`, `Deck.from_jsonl(path)`, `Deck.from_sqlite(path, ...)`), which
keep the deck's meta. See {doc}`storage`.

Saving a development disease deck also saves its original input and the revision
holding its native support. The support revision can become the disease's latest
state; the original input remains available under its exact pin.
