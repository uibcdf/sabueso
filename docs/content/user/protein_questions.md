# Follow a protein question through its sources

This guide uses the development checkout. Run the complete TcTIM and
human TIM example from the repository root with retained responses.

```bash
python -m examples.user_journeys.protein_questions
```

## Three questions with the same inputs

With the shared Python review inputs, run this example from the checkout.
It checks the input hashes and pins, blocks socket connections and opens
the transferred reading in a second Python process.

```bash
python -m examples.user_journeys.python_review_routes
```

Use `tc`, `human`, `ligands`, `deposit`, `model` and `molsys` from the
supplied loader. The following are separate questions about that capture.

**Does BTS have a measured affinity?** The two IC50 records report 33 µM
and share PMID 35189560. The two site observations refer to 1SUX. The
instance record places BTS J against chains A and B. The affinity
search finds a Kd of 10.4 µM for CHEMBL567076. For BTS the affinity
selection is empty within this capture.

```python
bts = dict(ligand_ref="pdb.ligand:BTS", ligand_deck=ligands)
print(tc.ligand_profile_table(**bts, category="assay"))
print(tc.site_table(**bts))
print(tc.ligand_profile_table(**bts, endpoint="affinity").explain())
print(tc.ligand_profile_table(ligand_deck=ligands, endpoint="affinity"))
```

**Which groups can I select?** The protein Card alone leaves the
assignment open. The deposited Deck and the original file supply the
chain and residue mapping. Check the reverse mapping before using
the indices in MolSysMT.

```python
import molsysmt as msm

print(tc.proteins.at_positions("active", molecular_system=molsys).explain())
query = deposit.query(molecular_system=molsys, coordinate_source=model)
sites = query.proteins.at_positions("active")
groups = sites.group_indices()
print(groups, msm.get(molsys, element="group", selection=groups, group_name=True))
print(query.proteins.at_groups(groups))
```

The groups 92, 164, 341 and 413 map to H96 and E168 in each copy.
These indices belong to this molecular system.

**Which observations can I cite later?** Keep the digest separately.
Use a new output file and pass the digest to the receiving process.

```python
import sabueso as sab

reading = sab.KnowledgeQuery("P52270", "P60174", aspects=["identity"]).capture(
    tc,
    human,
    ligand_deck=ligands,
    canonical_sequence=True,
    reported_sites=True,
    ligand_profiles=True,
    sequence_changes=True,
)
digest = reading.to_jsonl("tim.jsonl")
print(digest)
```

```python
import sabueso as sab

store = sab.KnowledgeStore("receiver.sqlite")
ref = store.import_reading("tim.jsonl", "received", expected_digest=digest)
saved = store.load_reading(ref)
assert saved.snapshot_id() == digest
print(saved.summary()["missing_inputs"])
for role in ("subject", "comparator"):
    print(saved.at_positions("active", role=role))
rows = saved.assays(ligand_ref="pdb.ligand:BTS")
for row in rows:
    citation = next(
        c for c in row["sources"] if c.assertion_id == row["activity_assertion_id"]
    )
    print(row["normalized"], saved.source_assertion(citation))
print(rows.explain()["inputs"][0]["assay_context"]["shared_values"])
```

The human Card has H96 and E166. A shared residue label leaves
correspondence open. The paired view requires an explicit residue map.
The shared assay report records whether a source declared a copy and
whether experimental independence is known. Here independence is unresolved.

To check how many site records still need identity support, use
`plan = saved.plan_ligand_deck(ligand_scope="sites", limit=1)`.
Inspect `plan["counts"]`, `plan["acquire"]` and `plan["deferred"]` before
requesting anything. All six site records here have anchors, so the
request is `None`. An anchored ligand can still lack a site observation.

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

panel = Deck([ligand, human, tc])
targets = ligand.get(tested_targets=True, target_deck=panel, output="both")
print(targets.binding["target_scope"])
print(targets.coverage)
for target in targets.value or []:
    print(target["member_index"], target["target_ref"], target["measurements"])
```

Each protein occurrence has a coverage entry, even when it lacks
observations. Here human TIM retains index 1 and TcTIM retains index 2.
The excluded ligand at index 0 is listed under `excluded_members`.
A repeated protein appears at each of its original indices. A Deck
needs at least one protein to serve as a target panel.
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

```python
answer = card.get(ligand_measurements=True, output="both")
print(answer.explain()["summary"])
for gap in answer.request_gaps:
    if "selection" in gap:
        print(gap["source"], gap["selection"])
```

A complete selection can still cover one of 493 target records.
A limit of one on a selection with two matches leaves that selection
incomplete. A deferred original assay still needs a separate check.

## Where is a reference residue in each copy?

Start with a UniProt protein Card or a Deck. Reference positions start
at **1**. MolSysMT molecule, chain and group indices start at **0**.
Use `"active"` to discover the positions with a supported active-site
annotation. The selection is local and keeps each protein on its own
sequence. In a source checkout, load the bundled example inputs.

```python
from pathlib import Path

import sabueso as sab
from examples.user_journeys.protein_positions import inputs

deck, human, path = inputs(Path("temp_data"))
tc = deck.cards[0]
active = tc.proteins.at_positions("active")
print(active)
points = tc.proteins.at_positions([71, 96, 168])
for point in points:
    print(point["residue"], point["reference_position"], point["sites"])
    for observation in point["observations"]:
        print(observation["property"], observation["item_index"])
```

The table shows only a few columns. Use `points.summary()` for a
compact row per request, `points.explain()` for the selection and
`points[0]["observations"]` for the complete items and their citations.
The first position above carries a BTS observation in a Card with
PDBe-KB ligand sites. The observation records 1SUX as its source
structure. An assay linked by chemical identity has basis
`associated_binding_site`. The measurement retains its original
scope and units. A positional overlap alone cannot establish an
effect on activity.

To recover local indices, bind the 1TCD Deck to its molecular system
and the original file. This example requires MolSysMT.

```python
import molsysmt as msm

molsys = msm.convert(str(path))
query = deck.query(molecular_system=molsys, coordinate_source=path)
positions = query.proteins.at_positions("active")
indices = positions.group_indices()
if indices:
    names, copies = msm.get(
        molsys,
        element="group",
        selection=indices,
        group_name=True,
        molecule_index=True,
    )
    print(indices, names, copies)
```

| 1TCD molecule | His96 group | Glu168 group |
| ---: | ---: | ---: |
| 0 | 92 | 164 |
| 1 | 341 | 413 |

Rows follow the selected copy order and then the requested position
order, including repeats. A filtered selection, an extracted fragment
or a missing assignment can leave gaps. Inspect `status`, `reason`
and `coverage` before using `group_indices()`. Only verified placements
produce indices. A fragment can have different local indices for the
same reference residues. A protein with no supported active position
retains a row explaining the gap. Its activity remains an independent
question.

Run the complete example from a source checkout with
`python -m examples.user_journeys.protein_positions`. It uses retained
responses and coordinates with network access blocked.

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

To retain the original answers for these groups, capture them with the
inventory. Use local indices from the same model, including the order
returned by a MolSysMT selection.

```python
local = sab.KnowledgeQuery("P52270", aspects=["identity"]).capture(
    deck=deck,
    molecular_system=molsys,
    coordinate_source=path,
    group_indices=[341, 92, 341],
    canonical_sequence=True,
)
print(local.summary()["groups"])
for row in local.groups:
    if row["status"] == "mapped":
        print(row["role"], row["molecule_index"], row["reported_sites"].value)
```

The reading retains the observations and mapping context. Keep the
original coordinates separately for later calculations. Groups without
a verified map stay unassigned. A mapped group from a different protein
has status `outside_roles`. Group observations use the full protein
scope. Capture a focused `ligand=` question separately.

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
    deck=panel,
    ligand_deck=ligands,
    related_tiles=[entry],
    canonical_sequence=True,
    ligand_profiles=True,
    reported_sites=True,
    enzyme_activity=True,
    site_mutations=True,
    oligomeric_state=True,
)
store = sab.KnowledgeStore("tim.sqlite")
pin = reading.save(store, "tim-proteins")
saved = store.load_reading(pin)
print(saved.role_indices)
scope = saved.summary()
print(scope["packet_query"])
print(scope["missing_inputs"])
print(scope["properties"])
```

The packet query describes only the packet. A separately requested
property can include other sources. Check the property's coverage and
citations. An empty list in `missing_inputs` means that the capture
includes the required inputs for that view. A source may still leave
a measurement or assignment open. For multiple PDB entries, choose the
retained Tile explicitly with `pdb_entry`.

Pass the panel from the reverse lookup or give the two protein Cards
in query order. A panel must contain one exact Card state for each
UniProt role. Repeated copies of that state retain all their member
indices. If several revisions match, pass the intended Cards explicitly.
`saved.input_deck` restores the entire panel. Only `ligand_deck` supplies
the optional set of verified form links.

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
quantities as `{value, unit}`. New readings also retain the original
types. Use `saved.get` to reopen a captured value, its sources or a
complete answer without running the getter again.

```python
sites = saved.get(role="comparator", reported_sites=True)
profiles = saved.get(ligand_profiles=True, output="both")
rows = sab.ligand_profile_table(profiles, endpoint="IC50")
citation = saved.get(reported_sites=True, output="source")[0]
original = saved.source_assertion(citation)
print(len(sites), len(rows), original["source"])
```

`output="both"` keeps PyUnitWizard quantities, alternatives, coverage
and the citations needed by the tables. To ask a new question under
the installed reader, use `saved.proteins["subject"].get(...)`.
Legacy readings without type information retain their JSON answers.
`saved.ligand_deck` and `saved.tiles` reopen the supplied support.

`comparison["ligands"]` pairs profile indices only by verified full
chemical keys and retains unresolved indices per side. The two sequence
axes remain separate unless you supply a one-to-one `residue_map` to
`capture`. Supply only correspondences you have independently checked.
Sabueso checks indices and records the mapping basis. The typed
`card_diff` retains the complete comparison even when the selected
summary covers only a few properties.


## How do I compare annotations at two positions?

Capture the canonical sequence and the properties you want to inspect.
The following pairs select the two TIMs' active annotations for review.
They are examples of caller input. Sabueso performs no alignment or
validation of homology here.

```python
store = sab.KnowledgeStore("tim.sqlite")
comparison = sab.KnowledgeQuery("P52270", "P60174", aspects=["sequence_features"])
pair = comparison.capture(
    tc,
    human,
    canonical_sequence=True,
    reported_sites=True,
    site_mutations=True,
    enzyme_activity=True,
    interfaces=True,
    residue_map={96: 96, 168: 166},
)
pair_pin = pair.save(store, "tim-residues")
reopened = store.load_reading(pair_pin)
print(reopened.paired_positions())
```

Without a map, read each side independently with
`reopened.at_positions("active", role="comparator")` and the corresponding
subject call. A recorded group is a pointer into `reopened.groups`.
Its index belongs to the original model. Several captured occurrences
at one position stay in their original order. A missing group request
gives no information about whether a residue was present in the model.

To check the wording of a human TIM variant, follow its own source.
The position table retains the complete annotation, its original
item index and any separate activity observations.

```python
(point,) = reopened.at_positions(105, role="comparator")
for item in point["observations"]:
    if item["property"] == "site_mutations":
        change = item["value"]
        print(change["kind"], change["annotation"]["description"])
        for citation in item["sources"]:
            if citation.assertion_id in change["source_assertion_ids"]:
                print(reopened.source_assertion(citation)["asserted_value"])
```

Look at `point["coverage"]` to distinguish an uncaptured property
(`not_captured`), a source that was never consulted (`not_queried`)
and an observation that could not be assigned to the reference
(`unplaced_indices`). A missing overlap does not rule out a functional
effect.

## Which records support the same endpoint on two proteins?

Use a typed reading with `ligand_profiles=True`. The [offline TIM example](../../../examples/user_journeys/paired_assays.py)
supplies seven selected records. To inspect it from a source checkout,
run the following from the repository root.

```python
from pathlib import Path

from examples.user_journeys.paired_assays import capture

initial, reading = capture(Path("temp_data"))
rows = reading.assays(ligand_ref="chembl:CHEMBL258634", endpoint="IC50")
print(rows)
for row in rows:
    print(row["role"], row["molecule_ref"], row["source_readout"])
    print(row["assay_description"], row["activity_time_status"])
    for citation in row["sources"]:
        print(reading.source_assertion(citation)["id"])
```

One verified InChIKey connects the three tested records. The four
TcTIM rows give 3.5 µM and cite PMIDs 20889239 and 35189560.
The human TIM row gives 100 µM and cites PMID 23406473. Its tested
record is `bindingdb:246596`. These are reported values. Check the
assay design and construct before comparing activity. The ChEMBL
description for CHEMBL1641188 mentions two hours. The retained
activity has no structured time for that row.

Each `measurement` retains the full item, including original units,
limits, target and experiment. The two indices address the original
profile and measurement within the indicated role. `other_role`
contains pointers to the same form and endpoint in the other captured
protein, before filtering. An empty list means no such measurement
in that capture. `None` means the comparison is unavailable, for
example when the form lacks a unique supported key.

```python
print(rows[-1]["other_role"])
for scope in rows.explain()["inputs"]:
    print(scope["role"], scope["measurements"], scope["candidates"], scope["matched"])
    if scope["assay_context"]:
        print(scope["assay_context"]["shared_values"])

paper = reading.assays(ligand_ref="chembl:CHEMBL258634", pubmed=20889239)
print(paper.summary())
print(reading.assays(role="subject", endpoint="IC50", assay_description="after 2 hrs"))
```

The counts cover all retained measurements, those in the selected
profiles and those matching all filters. The overlap check runs within
each protein. A common PMID and value leave experimental independence
unresolved. A supported PMID, exact variant label or literal description
substring can narrow the selection. For a ligand with no measurements,
inspect `matching_profiles` and `coverage`. GOL has site observations
on both proteins in this example.

For BTS, `reading.assays(ligand_ref="pdb.ligand:BTS")` retrieves
the two IC50 records. Follow `sources` for the assay and
`profile_sources` for the broader chemical and site support.
The site observations belong to the ligand profile. Their presence
alone cannot place the measured interaction at a particular site.

### Does the same article report another form?

A form filter can hide a record with the same publication and endpoint.
Check `rows.explain()["next_steps"]` for a local query across the other
forms of that protein. Each option selects a verified PMID and endpoint.
It leaves the original selection intact and makes no request to a provider.

The complete TcTIM assay example uses the public fixtures in the checkout.

```python
from examples.user_journeys.tctim_ligands import assay_capture

tc, ligands, _ = assay_capture("temp_data")
reading = sab.KnowledgeQuery("P52270", aspects=["identity"]).capture(
    tc, ligand_deck=ligands, ligand_profiles=True
)
focused = reading.assays(ligand_ref="chembl:CHEMBL5198783", endpoint="IC50")
for step in focused.explain()["next_steps"]:
    paper = reading.assays(**step["options"])
    context = paper.explain()["inputs"][0]["assay_context"]
    for group in context["shared_values"]:
        if group["identity"] == "different_anchors":
            for index in group["row_indices"]:
                row = paper[index]
                print(row["molecule_ref"], row["anchors"], row["normalized"])
```

For PMID 35189560, ChEMBL activity 24815544 and BindingDB monomer
50597991 both give 13 µM. Their chemical keys differ. The 2010 source
has a separate PMID and supports the key of the BindingDB form.
Keep the two 2022 records distinct. A shared value and article leave
both the experimental relationship and the choice of structure open.

## Which protein variant does the assay describe?

Capture `ligand_profiles=True` and `canonical_sequence=True`. Include
`sequence_changes=True` to look up the corresponding annotations.
The local TTR example uses a retained archive. Run it from the
development checkout with the shared TTR data.

```python
from tempfile import TemporaryDirectory

from examples.user_journeys.ttr_variants import capture

with TemporaryDirectory() as directory:
    reading = capture(directory)
    rows = reading.assay_variants(ligand_ref="pdb.ligand:3MI", endpoint="Kd")
    print(rows.explain()["variant_statuses"])
    for row in rows:
        if row["status"] == "sequence_match":
            print(row["assay"], row["assay_variant"], row["chain_labels"])
            print(row["assay_description"])
            for change in row["changes"]:
                print(change["value"]["annotation"]["feature_id"])
                for citation in change["sources"]:
                    print(reading.source_assertion(citation)["id"])
```

The three structured V50M labels agree with the full sequence of the
ChEMBL assay record and the UniProt substitution VAR_007554. The
annotated chain spans residues 21–147. Position 50 on the full sequence
is position 30 in that chain. Each description contains V30M. One
also mentions a histidine tag. Use the original description when
reviewing the material tested.

The query checks a single substitution against the entire sequence.
Each row retains the provider record in `variant_sequence`, the
support for the chain interval in `chains` and the source references
for the matching changes. `assay_variant="V50M"` selects the exact
structured label. Use `assay_description="V30M"` to search literal
wording. An empty label leaves the experimental sequence unspecified.
Missing sequence fields, conflicting substitutions and unsupported
labels have separate statuses.

## Does the deposited chain carry the assay substitution?

Include the PDB entry Tile in `related_tiles` when capturing the
reading with `ligand_profiles=True` and `canonical_sequence=True`.
With the two TTR archives in the shared data directory, use the
following example from the source checkout.

```python
from tempfile import TemporaryDirectory

from examples.user_journeys.ttr_constructs import replay

with TemporaryDirectory() as directory:
    reading = replay(directory)
    rows = reading.assay_constructs(
        ligand_ref="pdb.ligand:3MI", endpoint="Kd", assay_variant="V50M"
    )
    print(rows)
    for chain in rows[0]["deposited_chains"]:
        print(chain["label_asym_id"], chain["differences"], chain["observed"])
        for link in chain["deposited_sites"]:
            site = rows[0]["binding_sites"][link["site_index"]]
            print(
                link["asym_id"], [site["residues"][i] for i in link["contact_indices"]]
            )
```

Here a single entry is available. With several entries, pass the
desired retained Tile as `pdb_entry`. The three assay records have
methionine at UniProt position 50. The two deposited chains have
valine at construct position 30. The deposited scheme records both
residues as observed. Each `differences` list covers the mapped
interval. Check `rows.explain()["inputs"][0]["construct_report"]`
for the source statements, unaligned regions and declared differences.

The site references describe the deposited instances. In 3TCT,
3MI C contacts chain A and 3MI D contacts chain B. Each instance
has nine reported contacts. The measurements retain their own assay
scope. A missing substitution produces `unverified_assay` and
keeps the available site observations.

## Which assays can I inspect side by side?

In a comparison with `ligand_profiles=True`, each verified form
has one group per reported endpoint. Use the pointers into the original
answers to recover each record and its qualifiers.

```python
for form in saved.comparison["ligands"]["profiles"]:
    for group in form["endpoints"]:
        print(form["anchor"], group["endpoint"], group["scope"])
        for pointer in group["subject"]:
            profile = profiles.value[pointer["profile_index"]]
            row = profile["ligand_measurements"][pointer["measurement_index"]]
            print(row["source"], row["relation"], row["normalized"])
```

Check `saved.summary()["properties"]` for `anchored_profiles` and
`unresolved_profiles`. The example supplies chemical support for BTS
only. One of 280 TcTIM profiles and none of 32 human TIM profiles have
an exact key in this reading. The human side cannot establish selectivity.

`subject_only` and `comparator_only` describe these captures.
`both` means the same form and endpoint were reported for both
proteins. Check the assay conditions, construct and possible common
source before drawing a comparison. The index keeps IC50, Ki and Kd
separate. Unlabelled measurements stay under `unknown_endpoint`.
Records without a unique chemical key remain under `unresolved`.

## How can I fill in missing ligand identities?

Start with a reading that includes `ligand_profiles=True`. Count the
original records and the observations they support before comparing
proteins. Planning reads the saved answers locally.

```python
plan = saved.plan_ligand_deck(limit=10)
for role, coverage in plan["coverage"].items():
    print(role, coverage["measurements"], coverage["sites"])
print(plan["counts"], plan["records_by_source"])
print(plan["acquire"], len(plan["deferred"]))
```

A ligand can have several measurements or appear in several sites.
The limit applies to distinct **provider records** across both roles.
Shared references come first. A provider may handle several records
in one request. For a single question, narrow the plan first.

```python
affinity = saved.plan_ligand_deck(
    role="subject", ligand_scope="tested", endpoint="affinity"
)
print(affinity["acquire"])
sites = saved.plan_ligand_deck(ligand_scope="sites")
print(sites["coverage"]["comparator"]["sites"])
```

The default `"tested_and_sites"` includes original ChEMBL forms,
BindingDB monomers and site components. An endpoint such as `"IC50"`
or `"affinity"` (Ki and Kd) filters measurements only. Choose
`ligand_scope="enzyme"` separately to inspect BRENDA compounds and
SABIO-RK participants. Check the source terms before acquiring records.

Only `enrich_ligand_deck` below may contact providers. It uses the
reviewed plan and returns a separate Deck. Each lookup uses the
record identifier. No protein sequence is sent. Reapplying the
chemical support to all captured roles is local.

```python
if plan["acquire"] is not None:
    support = saved.enrich_ligand_deck(plan=plan)
    updated = saved.with_ligand_deck(support)
    changes = updated.ligand_changes["roles"]["subject"]
    print(changes["before"]["measurements"], changes["after"]["measurements"])
    print(changes["changes"].keys())
    new_pin = updated.save(store, "tim-proteins")
    assert store.load_reading(pin).snapshot_id() == saved.snapshot_id()
    print(updated.plan_ligand_deck(limit=10)["acquire"])
```

Use the original molecular system and coordinate source again with
`with_ligand_deck` if the reading includes local groups. Follow a
change by provider reference. The profile index can move when two
records turn out to describe the same chemical form. A linked site
describes that form. The assay remains a measurement on the ligand
unless a source also identifies its site.

Inspect `plan["records"][ref]` for the role, row indices, keys and
previous unsuccessful lookup. A failed request (`error`), a missing
mapping (`not_found`) and an unresolved form (`unanchored`) stay
visible. To retry a particular reference after checking the source,
use `updated.plan_ligand_deck(ligand_refs=ref, retry=True)`.
Conflicting identities stay separate even with a retry.

From a source checkout, run the full offline example with
`python -m examples.user_journeys.ligand_coverage`. It starts with the
three records linked to BTS. The first pass covers 296 of 309 distinct
assay and site references. The second pass uses seven additional CCD
records and one ChEMBL form. Five human TIM BindingDB records still
lack a UniChem mapping in the capture. Their measurements remain
available. The separate enzyme pass leaves three BRENDA records with
more than one candidate structure.

## How can I move the reading to another workspace?

Review the intended use and the recipient's permissions first. A
reading contains the **entire** original Deck, its metadata and linked
Tiles, including Cards outside the two displayed roles.

```python
report = saved.terms("internal_research")
for scope in ("packet", "cards", "statements"):
    print(scope, report[scope]["restricted"], report[scope]["unknown"])
print(report["unassessed"])
```

The [terms report](terms.md) uses the current packaged registry. The
original attribution remains under `saved.attribution`. Check acquisition
traces, other metadata and permission to share the whole file separately.
For an authorized transfer, use a new file and retain the returned digest
independently of it.

```python
digest = saved.to_jsonl("tim-reading.jsonl")
receiver = sab.KnowledgeStore("receiver.sqlite")
ref = receiver.import_reading("tim-reading.jsonl", "received", expected_digest=digest)
received = receiver.load_reading(ref)
assert received.snapshot_id() == digest
```

The digest identifies the logical reading, including member order, answers,
types and original execution records. Verify it against a trusted copy.
Import checks the reading before saving a Deck revision and its member
Cards and Tiles. Use a separate store to keep another project's latest
revisions unchanged.
