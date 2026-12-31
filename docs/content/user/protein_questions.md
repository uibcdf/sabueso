# Follow a protein question through its sources

This guide uses the development checkout. Run the complete TcTIM and
human TIM example from the repository root with retained responses.

```bash
python -m examples.user_journeys.protein_questions
```

## Which measurements and sites belong to this ligand?

Start with a single source record. This direct call consults providers.
Use `output="both"` to see the exact source records and the limits of
the search. A direct molecular query returns one answer per selection.

```python
import sabueso as sab

(answer,) = sab.get(
    "P52270", ligand="chembl:CHEMBL1161789", ligand_measurements=True, output="both"
)
print(answer.status)
for row in answer.value or []:
    print(row["type"], row["molecule_ref"], row["document_record"])
```

To connect several records, use a small-molecule Card with source
assertions linking those records. The examples below reuse the
protein Card `tc` and the BTS Card `ligand` from the offline example.

```python
pair = tc.get(
    ligand=ligand,
    ligand_measurements=True,
    binding_affinities=True,
    binding_sites=True,
    enzyme_activity=True,
    output="both",
)
print(pair["binding_affinities"].explain())
rows = tc.ligand_table(ligand=ligand)
for row in rows:
    print(row["molecule_ref"], row["pubmed"], row["value"])
print(rows.explain()["assay_context"]["shared_values"])
```

The retained BTS example has two IC50 records citing PMID 35189560
and two site observations. The Kd in the full protein reading belongs
to a different ligand. The two IC50 rows stay available. A common
publication and value leave experimental independence unresolved.
When BindingDB states a ChEMBL import, the shared group records
`source_dependence="declared_import"`. Explicit copy relationships and
assay grouping remain independent fields.

A source reference alone selects that record. Add `ligand_deck=ligands`
to include verified aliases, or pass a supported small-molecule Card as
above. A chemical name, parent ID or matching fragment cannot supply the
link. Inspect `answer.binding["ligand_selection"]` for the original
indices, rejected conflicts, input coverage and identity support. The
citation indices address the returned values. A partial input can
still give useful rows.

For the whole protein, `tc.enzyme_activity_table()` retains source
passages about activity, oligomerization and stability beside the
experimental conditions. `variant_reference_ratio` is a dimensionless
quantity for an explicitly paired, comparable point measurement.
Inspect `ratio_status` for ranges, limits or a zero reference. A
whole-construct comparison cannot isolate an individual mutation.

## What other targets were tested?

Choose the scope explicitly for a captured Card.

```python
from sabueso.core.deck import Deck

proteins = Deck([tc, human])
targets = ligand.get(tested_targets=True, target_deck=proteins, output="both")
print(targets.coverage)
for target in targets.value or []:
    print(target["member_index"], target["target_ref"], target["measurements"])
```

Each protein has a coverage entry, even when it lacks observations.
For a verified ChEMBL form, use
`ligand.get(tested_targets=True, source_policy="acquire_missing", output="both")`
to consult ChEMBL. Unscoped local reads report `not_queried`. The direct
route `sab.get(molsys, tested_targets=True, output="both")` also accepts
a `smiles:` input and follows the exact PubChem and UniChem links. These
calls can transmit chemical identifiers or structures to providers.
Use captured Cards or [replay](quickstart.md#reuse-responses-when-building-a-deck)
for offline work.

For example, the following public form is available directly in ChEMBL.

```python
bts = sab.get_card("chembl:CHEMBL1161789", unichem=False)
targets = bts.get(tested_targets=True, source_policy="acquire_missing", output="both")
print([record["target_id"] for record in targets.value or []])
```

The archived ChEMBL 37 response lists CHEMBL2026 and CHEMBL5834.
The provider groups activities by ChEMBL target. A target can represent
a complex or another assay subject. Missing targets stay separate.
Check the tested form, original observation, document, missing context
and truncation before interpreting the result. Incomplete chemistry
can leave a native molecule unassigned. A documented entity assignment
can supply an exact identifier.

## How can I request less data?

A getter's `ligand` selects observations in the reading. Choose the
provider scope separately when building a Card. For example, request
the ChEMBL record of the tested form and one PubChem CID independently.

```python
card = sab.get_card(
    "P52270",
    chembl={"ligand_ref": "chembl:CHEMBL1161789", "endpoint": "IC50"},
    pubchem_bioassay={"ligand_ref": "pubchem:637760", "limit": 2},
)
for receipt in card.quality["enrichments"]:
    print(
        receipt["source"],
        receipt.get("matched_count"),
        receipt.get("total_count"),
        receipt.get("selection_truncated"),
    )
```

The two selectors describe separate requests. They imply no chemical
equivalence. ChEMBL counts the target and filters the requested activity
pages. PubChem supplies the target CSV first. Only the selected rows
need summaries and compound records. `deferred_copy_assays` lists any
assay pointers left for a separate, broader lookup. `truncated` refers
to the whole target and `selection_truncated` to the requested subset.
Keep the original Card when you need the broader reading later.

## Which local protein groups have reported observations?

With a 1TCD Deck, a MolSys and its original coordinate file, look up
two copies of the same reference position. Group indices refer to the
local molecular system.

```python
query = deck.query(molecular_system=molsys, coordinate_source=path)
for row in query.proteins.at_groups([92, 341]):
    if row["status"] == "mapped":
        print(row["molecule_index"], row["reference_position"])
        print(row["reported_sites"].value, row["interfaces"])
    else:
        print(row["status"], row["unmapped_proteins"])
```

In the retained model both groups map to His96. Order and repeated
requests survive. A site reported in another deposit stays on its
original structure. An overlapping annotation establishes no contact
in this model. To inspect an individual PISA interface, use
`interface.review_interface(annotations, residues, sequences, pdb_entry=entry, protein_card=tc)`
with the [EPPIC responses](sites_and_interfaces.md). The result retains
the assembly, the interface, verified pairs, unmatched rows, sites and
changes. Its overlaps index observations on the original Card axis.

## How can I reopen the comparison?

A KnowledgeQuery specifies the packet. Select additional property answers
to retain with it. The example keeps both protein Cards, the ligand
Deck and an independent PDB entry Tile in a single store transaction.

```python
question = sab.KnowledgeQuery(
    "P52270",
    "P60174",
    aspects=["ligand_sites", "bioactivities", "sequence_features"],
    constraints={"bioactivity_sources": ["ChEMBL", "BindingDB"]},
)
reading = question.capture(
    tc,
    human,
    ligand_deck=ligands,
    related_tiles=[entry],
    ligand_profiles=True,
    reported_sites=True,
    enzyme_activity=True,
    site_mutations=True,
    oligomeric_state=True,
)
store = sab.KnowledgeStore("tim.sqlite")
pin = reading.save(store, "tim-proteins")
saved = store.load_reading(pin)
print(saved.comparison["properties"])
print(saved.answers["subject"]["reported_sites"]["status"])
```

To store a focused reading, use
`question.capture(tc, human, ligand=ligand, ligand_measurements=True)`.
The small-molecule Card travels with the inputs. The selection is
available as `saved.ligand_ref` on reopening that reading and applies
only to the supplemental getter answers.

The original [packet](packets.md) keeps its own hash, facts, unknowns,
conflicts and provenance. Use `saved.attribution` and `saved.acquisitions`
for the available original execution records. Reading a saved result
creates no new acquisition. The Deck pin covers the whole reading,
including those records. Use the pin to reopen an earlier revision.

`saved.answers` preserves detailed answers in packet notation, including
quantities as `{value, unit}`. Use `saved.proteins["subject"].get(...)`
for live PyUnitWizard quantities under the installed reader.
`saved.ligand_deck` and `saved.tiles` reopen the supplied support.

`comparison["ligands"]` pairs profile indices only by verified full
chemical keys and retains unresolved indices per side. The two sequence
axes remain separate unless you supply a one-to-one `residue_map` to
`capture`. Supply only correspondences you have independently checked.
Sabueso checks indices and records the mapping basis. The typed
`card_diff` retains the complete comparison even when the selected
summary covers only a few properties.
