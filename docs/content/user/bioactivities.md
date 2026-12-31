# Bioactivities of a protein

## Choose a protein table

Start with a protein Card in the development checkout. Each table reads
the captured observations. Printing a table previews up to five rows.

| Question | Start here | Go deeper |
| --- | --- | --- |
| Which records concern one tested form? | `card.ligand_table(ligand=ligand)` | [Select a ligand and inspect its papers](protein_questions.md#which-measurements-and-sites-belong-to-this-ligand) |
| Which ligands have sites, reported roles or measurements? | `card.ligand_profile_table()` | [Ligand profiles and source records](#filter-the-ligand-profile-table) |
| Which tested forms have a Kd or Ki? | `card.ligand_table(endpoint="affinity")` | [Assays, molecular copies and contacts](#filter-the-ligand-table) |
| Which residues define the active site? | `card.site_table(site="active")` | [Source definitions and residue numbering](#filter-the-site-table) |
| Which changes mention activity? | `card.mutation_table(effect="activity")` | [Full descriptions and site overlaps](#filter-the-mutation-table) |
| What evidence accompanies an inhibitor role? | `card.enzyme_activity_table(category="inhibitor")` | [Roles, assays and experimental conditions](#filter-enzyme-activity-records) |

Use `rows.summary()` for a compact copy of **every** selected row, in
order and with units. Use `rows[i]` to read all fields of row `i`.
For the complete table pass `rows` directly to `sab.to_dataframe`.
For the original records and citations, keep the detailed answer.

```python
import sabueso as sab

answer = card.get(ligand_profiles=True, output="both")
rows = sab.ligand_profile_table(answer)
print(rows)
if rows:
    first = rows[0]
    profile = answer.value[first["profile_index"]]
    print(profile["records"], profile["status"])
    print(first["source_assertion_ids"])
print(rows.explain()["inputs"])
```

For observations spread across several databases, pass a
[ligand Deck](#plan-a-ligand-deck-before-fetching-records) to
`card.get` to check chemical identity. The same tables are available
through `deck.proteins`. To choose what to collect next, inspect
[`rows.explain()["next_steps"]`](#what-would-complete-this-comparison).
Use [`describe_property`](decks.md#how-can-i-get-a-property) for the
general source catalogue.

## Ask for one property or several

Use the same names on a Card, on a Deck and in a direct query. A Card
reads its current capture. Choose the sources when you build it or
[enrich and prune the Card later](resolving.md#enrich-and-prune-a-protein-card).

```python
import sabueso as sab

card = sab.get_card("P52270", chembl={}, bindingdb={}, brenda=True, ligand_sites=True)
inhibitors = card.get(inhibitors=True)
activators = card.proteins.activators()
columns = card.get(
    reported_ligands=True,
    binding_affinities=True,
    ligand_measurements=True,
    mutation_effects=True,
    catalytic_activity=True,
)
for reading in columns["binding_affinities"] or []:
    print(
        reading["molecule_ref"],
        reading["type"],
        reading["relation"],
        reading["normalized"],
    )
```

| Property | What one row describes |
| --- | --- |
| [`enzyme_activity`](#filter-enzyme-activity-records) | One regulatory statement, declared role, activity mention, kinetic experiment, curated comparison or reviewed site record. |
| [`regulatory_relations`](#who-regulates-the-activity-of-this-protein) | One SIGNOR relation involving the protein as regulator, target or both. |
| [`activity_regulators`](#who-regulates-the-activity-of-this-protein) | One SIGNOR statement that explicitly increases or decreases the protein's activity in its taxon. |
| `ligand_effects` | One declared role with its own experimental context and any independently linked ligand sites. |
| `inhibitors`, `activators` | One explicit declaration by ChEMBL, BRENDA or a captured SABIO-RK reaction participant. The count is a count of declarations. |
| `reported_ligands` | One form in the ligand inventory, with its records, identity support, site status, measurements and actions. A role without a chemical identity link remains in its own source. |
| [`ligand_profiles`](#read-one-profile-per-ligand) | One supported chemical identity or separate source record, with sites, assays, roles, entry measurements, reviewed site effects and the status of each section. |
| `ligand_measurements` | One direct-target assay record, including unquantified results, the tested form and the publication when available. |
| `ligand_site_links` | One tested ChEMBL or BindingDB record with its measurements and independently reported sites for the same chemical form. |
| `binding_affinities` | The Kd and Ki subset of those records. Keep the endpoint, relation, units and assay together. An IC50 remains in `ligand_measurements`. |
| `binding_sites` | One annotation, provider site, aggregate, engagement or deposited contact instance, with ligand and residue context. |
| [`reported_sites`](#filter-the-site-table) | One binding, active or family site observation with its original record and verified canonical residue labels when available. |
| `site_effects` | One deposited ligand instance with its primary citation and reviewed effects. A passage can also link an [exact measurement or change](#link-a-passage-to-a-measurement-or-change). Unresolved claims remain separate. |
| [`deposited_ligand_measurements`](#measurements-relayed-by-a-pdb-entry) | One annotation per original RCSB row, with its provider, endpoint, quantity and independent contact instances of the same component. |
| `site_mutations` | One reported change, its full description and any binding, active or family sites sharing verified positions. |
| `interface_mutations` | One SKEMPI comparison of a mutation set with a reference in a specific complex. |
| `variant_references` | One selected ClinVar allele with its aliases, cited observations and any verified canonical UniProt feature. |
| `reaction_participants` | One compound occurrence on a Rhea reaction side, with the UniProt reference for this protein. |
| `reaction_ligand_links` | One reaction occurrence with independently supported binding sites and direct measurements for the same compound. |
| `kinetic_participants` | One kinetic experiment with its complete construct, conditions and links between parameters and reaction participants. Look here for a Ki from SABIO-RK. |
| `mutation_effects` | One natural variant or experimental change with its complete description, including null and conditional statements. A change can lack an effect description. |
| `activity_regulation`, `catalytic_activity` | One regulatory statement or reaction annotation. |

Use `output="both"` to check source coverage, status and citations.
For each list, `citation.item_indices` gives the supported rows.
A requested source may have failed or be missing from an archive.
A partial list can still contain useful observations. A source outside
the requested scope remains `not_queried`.

For the combined functional report, `card.get(functional_effects=True)` returns
the same dictionary as `card.functional_effects()`. This includes the
source coverage, conflicts, exclusions, rules and indexes. To supply
additional identity links use `ligand_deck=molecules` on the getter, or
bind the Deck once with `query = card.query(ligand_deck=molecules)`.
Then `query.proteins.inhibitors()` and `query.proteins.reported_ligands()`
share the captured inventory. Citations from a ligand Card retain its
own capture reference.

## Filter enzyme activity records

To ask how a protein's activity is reported to change, start with the
source statements. For example, read the inhibitors of TcTIM and follow
each result back to the experiment or the enzyme record.

```python
import sabueso as sab

card = sab.get_card("P52270").enrich(enzyme_activity=True)
answer = card.proteins.enzyme_activity(output="both")
print(answer.status, answer.binding["activity_sections"])

for row in sab.enzyme_activity_table(answer, category="inhibitor"):
    print(row["source"], row["molecule_ref"] or row["name"])
    print(row["endpoint"], row["relation"], row["value"], row["pubmed"])
    index = row["activity_index"]
    record = answer.value[index]
    print(record["effect_scope"], record["conditions"])
    print([s for s in answer.sources if index in s.item_indices])
```

For just the rows use `card.enzyme_activity_table()` or
`card.table("enzyme_activity", category="inhibitor")`. On an existing
Card, `card.get(enzyme_activity=True)` and `card.proteins.enzyme_activity()`
read only the captured data. For a [direct query](direct_properties.md#ask-for-reported-effects-by-accession)
use `sab.get("P52270", enzyme_activity=True, output="both")[0]`.

| `category` | How to interpret a table row |
| --- | --- |
| `inhibitor`, `activator` | A declared role. A ChEMBL assay may have a result, a BRENDA enzyme record may have only the role, and a SABIO-RK reaction may name a participant. `shared_pubmed` lists references shared with an enzyme record. |
| `regulation` | UniProt's complete regulatory statement, including any qualifications. |
| `activity_regulator` | A [SIGNOR statement](#who-regulates-the-activity-of-this-protein) about protein activity. Check `regulator_id`, `effect`, `mechanism`, `direct` and `publication_pointer`. |
| `mutation` | A complete change annotation that mentions activity. Read `description` for negative and conditional statements. Use the [mutation table](#filter-the-mutation-table) to check positional overlap. |
| `kinetics` | A constant that has no unique link to a declared inhibitor or activator, or an experiment without constants. Inspect `composition`, `construct`, `substrates`, `temperature`, `ph` and `buffer`. |
| `comparison` | A [curated pair](#compare-two-source-linked-catalytic-measurements) with separate `reference_value` and `variant_value` for the whole constructs. |
| `site_effect` | A reviewed passage about one [deposited ligand instance](#which-paper-reports-an-effect-at-a-deposited-site). Check `measurement_ref`, `mutation_ref` and `publication` for the individual passage. `deposit_publication` identifies the structure paper. |

Omit `category` to see all rows. Check `status` and `reason` for
unresolved claims. A missing value can also mean that a source states
only a role, or that its unit could not be interpreted. Use `result_status`
and `reported_unit` to distinguish these cases. Counts describe source
records and measurements. A compound can have several of each.
An IC50 remains an IC50. Use `ligand_measurements` for measurements
without an explicit role, including BindingDB records.

For [SABIO-RK experiments](#which-kinetic-parameters-were-measured-for-each-construct),
review the [HITS terms](https://sabiork.h-its.org/ui/terms) first. For
eligible non-commercial use, set `terms="non_commercial"` when calling
`sab.get_card`. Later, call `card = card.enrich(sabio_rk=True)` and
repeat the reading. Enrichment respects the original Card's terms profile.
A constant linked to an inhibitor or activator
appears once under that role. The full experiment keeps all constants,
variables and components. Neither a shared paper nor a similar measurement
creates a comparison.

Use `deck.proteins.enzyme_activity_table(molecular_system=molsys)` to
retain the selected `protein_indices` without counting a source result
again for each copy. In a detailed reading, `source_property` and
`source_index` identify the original observation. Check
`answer.binding["activity_sections"]` for each section's status and
counts, and `answer.coverage` for the individual sources. A section that
was never queried can be empty even when the rest of the answer is known.

## Who regulates the activity of this protein?

Ask for `activity_regulators` to find the regulators that
[SIGNOR](https://signor.uniroma2.it/) reports for a protein. For
example, inspect the small molecules reported for human AKT1.

```python
import sabueso as sab

card = sab.get_card("P31749", signor=True)
answer = card.proteins.activity_regulators(output="both")
print(answer.status)
for row in answer.value or []:
    regulator = row["regulator"]
    if regulator["type"] == "smallmolecule":
        print(regulator["id"], row["effect"], row["mechanism"])
        print(row["direct"], row["relation_id"], row["publication_pointer"])
```

For the same reading use `card.get(activity_regulators=True)` or
`deck.proteins.activity_regulators()`. A direct request returns one
cell per selected molecule. To inspect both directions in one request,
use the following call.

```python
columns = sab.get(
    "uniprot_id:P31749",
    regulatory_relations=True,
    activity_regulators=True,
    output="both",
)
all_relations = columns["regulatory_relations"][0]
incoming = columns["activity_regulators"][0]
```

The complete reading retains the named regulator and target, the
protein's `query_role` (`regulator`, `target` or `both`), and the
original `taxon_id`. The activity subset requires the protein on the
target side, a matching taxon and the exact SIGNOR effect
`up-regulates activity` or `down-regulates activity`. It includes
indirect statements. Select `row["direct"] is True` for the source's
direct subset. A missing flag gives `None`.

Inspect `row["regulator"]["complex_id"]` and `row["target"]["complex_id"]`
for the complexes named alongside each participant. For example,
SIGNOR-217869 names MTOR (`P42345`) and gives `SIGNOR-C2` as its
complex. The flat table keeps both `regulator_id` and `regulator_complex`.
The detailed reading keeps modification sequences, cell and tissue context.

In the archived AKT1 response, 45 of 456 relations pass these checks.
Three rows for PIP3 (`CHEBI:16618`) cite three different publications.
SIGNOR gives relocalization as the mechanism. These statements alone
establish neither physical binding nor a change in a catalytic constant.
Reported residues and motifs stay on the source's axis. For human TIM
(`P60174`), the captured SRC relation concerns protein quantity.
The activity subset is empty and the full reading keeps all three rows.

On an existing Card, `card = card.enrich(activity_regulators=True)`
acquires both readings. Use `card.enzyme_activity_table(category="activity_regulator")`
for the matching statements. The corresponding
`card = card.prune(activity_regulators=True)` releases that request.
SIGNOR remains optional when asking for `enzyme_activity` alone.
UniProt's `activity_regulation` keeps its own statements.

The supported request taxa are human, mouse and rat. For TcTIM
(`P52270`), inspect `answer.explain()["request_gaps"]` after requesting
SIGNOR. The source is outside scope and the getter returns
`not_queried`. An empty valid response or an empty subset gives
`not_stated`. Check `regulatory_relations` for rows in another taxon,
in vitro or without a stated taxon. A failed lookup gives `unavailable`.

The examples select and reorganize data from SIGNOR and its contributing
curators under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Publication rights remain separate.

## Why is the ligand list empty?

Start with the UniProt Card and inspect the captured answer before
choosing whether to request more data.

```python
card = sab.get_card("P52270")
answer = card.get(reported_ligands=True, output="both")
why = answer.explain()
print(why["summary"])
print(why["coverage_by_state"], why["cited_sources"])
print(why["unchecked_in_enrichment"], why["separate_options"])

options = card.describe_property("reported_ligands")["enrichment"]
plan = card.plan_enrichment(**options)
print(plan["retained"], plan["sources"], plan["blocked"])
```

In the TcTIM reference capture, UniProt names “substrate” at positions
12 and 14. Neither annotation identifies a specific ligand. The list
is empty with status `not_stated` and reason
`binding_annotations_without_ligand_identity`. The annotations are
available through `card.get(annotated_binding_sites=True)`.

The plan covers ChEMBL, BindingDB and PDBe-KB. UniChem can supply identity
links for BindingDB. Two other unchecked areas require separate choices.
Use `structures=["1SUX"]` to select a deposit for enrichment or
`pubchem_bioassay=True` when building the Card to include PubChem assays.
To request the planned scope and repeat the read, run the following.

```python
richer = card.enrich(**options)
updated = richer.proteins.reported_ligands(output="both")
print(updated.explain()["unchecked_outside_enrichment"])
```

Coverage refers to areas checked for this property. A source can appear
in several states across different areas. `cited_sources` lists only
providers supporting the returned cell. `request_gaps` records matched
unsuccessful requests, including missing replay records and exclusions
by the terms profile. Each `coverage_index` points into `answer.coverage`.
An unchecked area alone cannot establish that a request was attempted.

The same distinction applies to affinities. In the BindingDB-only TcTIM
control, `ligand_measurements` returns 17 IC50 records. The empty
`binding_affinities` answer explains that none reports Kd or Ki.

## Which compounds does UniProt reference for a reaction?

```python
import sabueso as sab

reactions = sab.get("P52270", catalytic_activity=True)[0]
for reaction in reactions or []:
    print(reaction["reaction"], reaction["rhea_id"])
    for ref in reaction.get("cross_references", []):
        print(ref["database"], ref["id"])
    for entry in reaction.get("physiological_reactions", []):
        print(entry["direction"], entry.get("cross_reference"), entry.get("eco"))
```

The captured [TcTIM entry](https://www.uniprot.org/uniprotkb/P52270/entry)
references `RHEA:18585`, `CHEBI:57642` and `CHEBI:59776`. The order of
these references tells us nothing about which side of the reaction a
compound appears on. A reaction reference alone cannot establish binding
at a particular site or an inhibitory effect.

Use `card.proteins.catalytic_activity(output="both")` for local values
and citations. For human TIM (P60174), the same reaction has two
physiological directions in the captured entry. Each direction carries
its own reference and qualifiers. Keep these distinct from the support
for the overall reaction. A missing `physiological_reactions` key leaves
direction unknown. Cards built before this addition may lack both
lists. Rebuild from UniProt to obtain the current annotations.

## Which compounds participate in the reactions of this protein?

Start with a protein Card and ask for the reaction participants when
you need them. Only the enrichment step contacts Rhea.

```python
import sabueso as sab

base = sab.get_card("P52270")
card = base.enrich(reaction_participants=True)
answer = card.proteins.reaction_participants(output="both")
print(answer.status)
for part in answer.value or []:
    print(
        part["rhea_id"],
        part["side"],
        part["stoichiometry"],
        part["name"],
        part["molecule_ref"],
        part["role"],
    )

assert card.get(reaction_participants=True) == answer.value
light = card.prune(reaction_participants=True)
```

For a new Card, `sab.get_card("P52270", rhea=True)` requests the same
source at construction time. Use `prune(rhea=True)` to remove that
source. For an existing Deck, `deck.proteins.reaction_participants()`
reads each protein locally. For a direct lookup without keeping a Card,
use `sab.get("P52270", reaction_participants=True)[0]`.

Each row cites the UniProt comment and the Rhea record. The
`reference` field distinguishes the main `reaction` from an explicitly
linked `physiological_reaction`. These can describe the same compounds.
For example, in the human TIM capture, 18585 gives two rows and
18586 and 18587 give two rows each with opposite roles. Use
`part["reference"] == "reaction"` to list the sides once per main
annotation. Inspect `eco` on the directional rows for support specific
to that direction.

The TcTIM capture gives only the two main rows shown below. Both
have `role=None`. Missing or ambiguous parent references leave the
source unqueried. A failed lookup can leave a partial answer. Repeating
`enrich(reaction_participants=True)` retries missing responses and
keeps the successful ones. Reading this property never opens ChEBI
Cards or assigns binding sites, affinities or inhibition.

## Which side of the reaction contains each compound?

Ask Rhea for one of the reaction IDs from the Card. This makes one
explicit source request. Use the master reaction for the two sides or
a specific directional identifier for the substrate and product roles.

```python
import sabueso as sab
from sabueso.tools.db import rhea

card = sab.get_card("P52270")
annotation = card.proteins.catalytic_activity()[0]
result = rhea.get_reaction(annotation["rhea_id"])
reaction = result["reaction"]
if reaction is not None:
    print(reaction["equation"], reaction["direction"])
    for part in reaction["participants"]:
        print(part["side"], part["stoichiometry"], part["name"], part["role"])
```

[RHEA:18585](https://www.rhea-db.org/rhea/18585) has these participants.
The ChEBI references in the captured UniProt entry happen to be in the
opposite order.

| Side | Participant | ChEBI | Coefficient |
| --- | --- | --- | --- |
| Left | D-glyceraldehyde 3-phosphate | CHEBI:59776 | 1 |
| Right | Dihydroxyacetone phosphate | CHEBI:57642 | 1 |

The [Rhea direction convention](https://www.rhea-db.org/help/reaction-side-direction)
leaves `role` unset for an undefined or bidirectional reaction. Read
`rhea.get_reaction("RHEA:18586")` for the left-to-right record or
`rhea.get_reaction("RHEA:18587")` for the reverse. Either lookup describes
the requested reaction. It does not establish physiological direction in
*T. cruzi*. For a protein-specific statement, inspect that protein's
`physiological_reactions` and their citations.

### Open a participant Card on demand

```python
left = next(p for p in reaction["participants"] if p["side"] == "left")
if left["molecule_ref"]:
    compound = sab.get_card(left["molecule_ref"], unichem=False)
    print(compound.id, compound.get(chebi_id=True))
```

This example selects the sole left-hand participant of 18585.
`unichem=False` limits resolution to ChEBI. Generic macromolecular
participants have no small-molecule reference. A ChEBI class without
a standard InChIKey cannot supply a molecular Card. Use
`sab.resolve(ref, unichem=False)` to inspect unsuccessful resolutions.

Read `location` on each occurrence of a transported compound. Symbolic
coefficients such as `n` remain symbolic. The response retains the native
record, its SHA-256, release when stated, SourceAssertion and acquisition
trace. An empty search gives `reaction=None`. Incomplete or contradictory
records raise a source error. These explicit requests leave the protein
Card unchanged.

## Which reaction participants have reported sites or measurements?

Use `reaction_ligand_links` to read the reaction side, sites and direct
assays together. The lighter `reaction_participants` query above is enough
if you only want the reaction itself.

```python
import sabueso as sab

base = sab.get_card("P52270")
card = base.enrich(reaction_ligand_links=True)
answer = card.proteins.reaction_ligand_links(output="both")
for part in answer.value or []:
    print(part["name"], part["site_status"], part["measurement_status"])
    for site in part["binding_sites"]:
        print(site["source"], site["positions"], site["link_basis"])
    for assay in part["ligand_measurements"]:
        print(assay["source"], assay["type"], assay["relation"], assay["normalized"])
```

Enrichment requests Rhea, PDBe-KB, ChEMBL and BindingDB. To look up
the same property directly, use `sab.get("P52270", reaction_ligand_links=True)[0]`.
On an existing Card or Deck, the getter reads only the retained sources.
Use `card.prune(reaction_ligand_links=True)` to remove this request.
Independent requests for the same sources survive.

A UniProt binding site can name exactly the ChEBI record on the reaction
side. For example, the O75716 capture connects ATP (CHEBI:30616) in
RHEA:17989 to positions 26–34 and 49. To check other databases, supply
molecular Cards that support the same full standard InChIKey for both
records. This example explicitly requests ChEBI and UniChem for one
participant and then repeats the local reading.

```python
from sabueso.core.deck import Deck

compound = sab.get_card("chebi:59776", unichem=True)
identities = Deck([compound])
answer = card.get(reaction_ligand_links=True, ligand_deck=identities, output="both")
print(answer.status, answer.coverage)
```

You can also pass `ligand_deck=identities` to `sab.get` or use
`deck.query(ligand_deck=identities).proteins.reaction_ligand_links()`.
Inspect `identity["support"]` on each participant and `answer.sources`
for the supporting Cards and assertions. A shared name, the assay
parent or a partial key cannot establish the link.

In the TcTIM capture, UniProt calls the ligand “substrate” at positions
12 and 14. Neither annotation identifies the compound. We checked the
256 tested ChEMBL forms, 16 BindingDB monomers and six PDBe-KB components
against both reaction participants and the conjugate acids
[CHEBI:29052](https://www.ebi.ac.uk/chebi/CHEBI:29052) and
[CHEBI:16108](https://www.ebi.ac.uk/chebi/CHEBI:16108). None of those
four structures matched. This comparison covers the retained direct assays
and structural observations. Kinetic experiments have a separate scope.

`not_linked` means that the available records do not support a match.
`not_queried` means that the relevant source was never requested.
Check coverage for unavailable or partial results. A conflicting
identity or an unverified observation leaves the disputed link out.
Generic participants without a compound identifier keep their place
with `no_molecule_ref`.

`link_scope="ligand_only"` keeps the assays separate from the sites.
A measurement for the same compound does not establish where it bound.
Read the endpoint, relation, units and any reported action separately.
For kinetic constants tied to an experimental construct, use
`kinetic_participants`.

## Filter the site table

Use `reported_sites` to see which sites a protein has, which ligands
the sources name and which residues they report. Select one category
with `site="active"`, `site="binding"` or `site="family"`. Each observation
keeps the grouping chosen by its source.

```python
import sabueso as sab

card = sab.get_card("P52270")
for row in card.site_table(site="active"):
    print(row["residue_labels"], row["description"], row["source"])

rich = card.enrich(reported_sites=True, structures=["1SUX"], family_sites=True)
answer = rich.get(reported_sites=True, output="both")
print(answer.status, answer.explain()["coverage_by_state"])
for row in sab.site_table(answer, position=71, ligand_ref="pdb.ligand:BTS"):
    print(row["source"], row["kind"], row["residue_labels"], row["structures"])
    index = row["site_index"]
    print(answer.value[index]["residues"])
    print([s for s in answer.sources if index in s.item_indices])
```

In the TcTIM fixtures the UniProt active-site annotations describe H96
and E168. The InterPro family annotation for a catalytic triad also
includes K14. Keeping those definitions separate lets you inspect their
different scopes. A generic UniProt substrate label has no compound
identifier. Human hexokinase 2 retains both ATP labels under `chebi:30616`.

The filters intersect. `position=71` selects the **whole observation**
containing canonical position 71, using one-based UniProt numbering.
Both the PDBe-KB aggregate and the RCSB instance of BTS in 1SUX retain
R71, F75 and Y102. The two records can describe the same physical site.
Use `ligand_ref` for the exact record cited by the site, such as
`pdb.ligand:BTS`, `chebi:30616` or a curated `inchikey:…`. The separate
`identity_ref` can change when a ligand Deck supplies identity links.
For assays on the tested form, use [ligand site links](#which-tested-ligands-have-a-reported-binding-site).

For a verified deposited instance with one supporting assertion,
`source_ref` locates that assertion in the knowledge store. Use
`site_index` on the same reading to inspect the individual contacts.
For example, after saving `rich` in `store` with `store.save(rich)`:

```python
for row in sab.site_table(answer, ligand_ref="pdb.ligand:BTS"):
    if row["source_ref"]:
        fact = store.source_assertion(row["source_ref"])
        site = answer.value[row["site_index"]]
        print(fact["source"]["record_id"], row["asym_id"], site["residues"])
```

The 1SUX BTS instance has asym ID J. The aggregate has no single
instance locator. In 3TCT the tafamidis copies C and D share one
assertion. Keep the ligand asym ID with the assertion reference.

| Table columns | Scope |
| --- | --- |
| `positions`, `residue_labels` | Verified canonical positions and one-letter amino acid labels. Unplaced observations remain visible in the unfiltered reading. |
| `pdb_residues` | PDB numbering from ROAD or Q-BioLiP, including insertion codes. Check the detailed record for any additional provider numbering. |
| `contact_seq_ids` | RCSB chain and polymer sequence index of each reported contact. |
| `placed_protein_indices` | Selected protein copies on which every canonical position could be placed. |
| `contact_groups` | Verified contacts in the selected deposit, as molecule index and group index pairs. |
| `ligand_indices` | Ligand molecules verified independently against the model with the supplied ligand Deck. |

For a captured Deck use `deck.proteins.site_table(molecular_system=molsys)`.
The table counts a source observation once across copies. Call
`rows.placements()` to [locate each residue](decks.md#reading-native-positions).
For the path back to the source, keep the original detailed answers.

```python
answers = deck.proteins.reported_sites(molecular_system=molsys, output="both")
rows = sab.site_table(answers, site="active")
for p in rows.placements():
    answer = answers[p["input_index"]]
    observation = answer.value[p["site_index"]]
    print(p["group_index"], p["status"], observation["source_assertion_ids"])
```

The same projection accepts detailed `sab.get(..., reported_sites=True,
output="both")` results. `input_index` follows the requested order,
including repeats. `site_index` refers to the complete site list before
filtering. A position filter retains every residue of the matching site.
Check `rows.explain()["inputs"]` for copies with no resolved observations.
Mapping R71, F75 and Y102 on 1TCD
does not place the ligand from 1SUX in 1TCD. See the
[copy and contact checks](#where-are-these-sites-in-my-system).

`card.table("reported_sites")` and `card.proteins.site_table()` also
read a captured Card. For a direct lookup use
`sab.get("P52270", reported_sites=True, output="both")` and pass its
result to `sab.site_table`. The direct flag requests UniProt and PDBe-KB.
Select deposits, family annotations or other providers explicitly.
Inspect `support_status` before using an observation. A failed check
leaves the record available for review and removes its position and
ligand matches. An empty filter result describes only the checked scope.

## Read binding sites by source

Start with an accession for UniProt annotations and PDBe-KB aggregates.
Select deposits explicitly when you also want individual ligand contacts.

```python
basic = sab.get("P52270", binding_sites=True)[0]
card = sab.get_card("P52270", ligand_sites=True, structures=["1SUX"])
sites = card.proteins.binding_sites()
for site in sites or []:
    print(
        site["source"],
        site["structures"],
        site["ligand"],
        site["positions"],
        site["chains"],
    )
answer = card.get(binding_sites=True, output="both")
```

Each row represents one source observation. The same ligand can occur
several times, including on different chains. A PDBe-KB aggregate may
cover several deposits. Look at `kind`, `structures`, `residues` and
`source_assertion_ids` before counting sites. A generic substrate annotation
can have no specific compound. An RCSB `instance` identifies the ligand by
`comp_id` and `asym_id`. Only verified deposited contacts supply canonical
positions. Check `contact_status` on those rows. `sequence_versions` and
`reference_assertion_ids` identify the canonical reference used for placement.
On a PDBe-KB aggregate, `recorded_residues` preserves the original spans
even when canonical placement fails.

For additional sources, build the Card with `road=True` or `q_biolip=True`.
Their rows keep `site_id`, the available `assembly_id` and the original
`record`. Read `residues` in the source numbering. Their `positions` are
`None` because a matching residue number alone gives no canonical mapping.
Use `annotated_active_sites` for the catalytic annotations themselves.
`overlaps` lists shared positions with comparable active or family sites.
Read `overlap_status` to distinguish `computed`, `partial` and `not_computed`.

With a loaded system, `deck.proteins.binding_sites(molecular_system=molsys)`
returns one list per selected protein copy. A placement locates a reported
position on the sequence of that copy. It leaves occupancy unresolved.
For an RCSB instance, [check the contacts on each copy](#where-are-these-sites-in-my-system)
separately.

To include assay context, request `ligand_measurements=True` alongside
`binding_sites=True` in a direct query, or use a Card with those assays.
A ligand Deck can supply additional identity links. Each linked measurement
keeps its own support. The scope `ligand_only` means that the assay concerns
that ligand. Assigning a measurement to this particular site would require
a separate source statement.

## Measurements relayed by a PDB entry

If you already know the entry, open its Tile to read each annotation once.
For [1SUX](https://www.rcsb.org/structure/1SUX), RCSB names BindingDB
as the provider for BTS. The first two columns below identify the entry
and component. Each contact instance keeps its own chains and residues.

```python
import sabueso as sab

tile = sab.get_tile("1SUX")
answer = tile.get(deposited_ligand_measurements=True, output="both")
for row in answer.value or []:
    print(row["structure_ref"], row["ligand_ref"], row["provider"])
    print(row["endpoint"], row["relation"], row["quantity"])
    for instance in row["contact_instances"]:
        contacts = [
            (c["chain"], c["residue"], c["uniprot"], c["position"])
            for c in instance["contacts"]
        ]
        print(instance["asym_id"], contacts)
```

The December 2026 reading gave IC50 of 33,000 nM (33 µM) with no
comparison symbol. Instance J contacts Arg71 and Phe75 on chain A and
Tyr102 on chain B. The measurement applies to the entry and component.
The annotation gives no assay ID, specific protein chain or causal site.
Use [reviewed site effects](#which-paper-reports-an-effect-at-a-deposited-site)
for a claim about a particular site. IC50 and Kd answer different questions.

To compare several deposits on a protein, select them when creating or
enriching the Card. A Card getter only reads its retained entries.

```python
card = sab.get_card("P52270", structures=["1TCD", "1SUX"])
answer = card.get(deposited_ligand_measurements=True, output="both")
print(answer.explain()["coverage_by_state"])
rows = card.proteins.deposited_ligand_measurements()
deck = sab.get_deck("1SUX")
by_protein = deck.proteins.deposited_ligand_measurements()
```

1TCD has no annotation in this response (`not_stated`). With an older
capture the field can be `not_queried`. An unavailable entry or unsupported
measurement may leave a partial answer. Check `answer.coverage` and
`row["contact_status"]`. Multiple copies of a ligand share a single
annotation within the entry. The provider link, native row index and
RCSB assertion travel with it. The direct [ligand measurements](#which-ligands-have-a-reported-site-activity-or-affinity)
keep their own records. Adding a relayed value to those counts can count
the same experiment twice.

## Read the context of reported mutations

```python
changes = sab.get("P60174", mutation_effects=True)[0]
for change in changes or []:
    index = change["description_topics"]["part_indices"]
    if index.get("stability"):
        print(change["positions"], change["annotation"]["description"])

complex_card = sab.get_card("P00648", skempi=True, structures=["1BRS"])
comparisons = complex_card.get(interface_mutations=True, output="both")
```

`description_topics` indexes literal mentions of `activity`, `binding`,
`expression`, `oligomerization` and `stability` in `description_parts`.
Indices start at zero. One part can have several topics. `unindexed` keeps
the remaining indices. Read the complete description for negations,
conditions and combined changes. For example, the activity index for
P60174 position 105 includes a statement of no effect.

### Filter the mutation table

Use a protein Card to get one row per reported change. Start with the
captured statements and add sources only when you need more site data.

```python
import sabueso as sab

card = sab.get_card("P52789")
all_changes = card.mutation_table()
at_binding_sites = card.mutation_table(site="binding")
activity_mentions = card.mutation_table(effect="activity")

for row in card.mutation_table(site="binding", effect="activity"):
    print(row["original"], row["positions"], row["alternatives"])
    print(row["ligand_names"], row["description"], row["pubmed"])
```

In the retained human hexokinase 2 entry, 16 changes give three mentions
of activity. Two of these overlap binding sites, at positions 209 and 657.
Each overlaps two ligand annotations. The table keeps each change once,
including all its alternatives, conditions and references.

| Filter | Meaning |
| --- | --- |
| `site="binding"` | Shares a verified position with a reported binding site. A source can use a generic ligand name. |
| `site="active"` | Shares a verified position with an active site. |
| `site="family"` | Shares a verified position with a family annotation. |
| `position=105` | Includes this one-based position on the verified reference. |
| `effect` | Selects a literal mention of `activity`, `binding`, `expression`, `oligomerization` or `stability` in the description. |

Use `site="binding"` for location and `effect="binding"` for wording.
Combining filters requires both. Always read `description` for the full
statement. A mention may describe a null effect or depend on conditions.
The human TIM entry illustrates this distinction.

```python
human = sab.get("P60174", site_mutations=True, output="both")[0]
for row in sab.mutation_table(human, position=105, effect="activity"):
    print(row["description"], row["pubmed"])
    print(row["activity_text"], row["oligomerization_text"], row["stability_text"])
    change = human.value[row["change_index"]]
    print(change["support"])
```

For E105D, the text includes a statement of no effect on activity,
changed homodimerization and temperature-dependent homodimer stability
affecting activity. The three columns repeat the original passages
under each topic they mention. The complete feature carries the citations.

The direct getter can acquire site records. Filtering the same answer
again makes no requests. `sab.mutation_table` also accepts the full
answer column from one query. With a captured Card, use
`card.table("site_mutations", site="active")` or
`card.proteins.mutation_table(site="active")` for the same selection.
Pass an existing `ligand_deck` to include its chemical identities.

- `positions` gives verified canonical positions as text. A missing
  value leaves the original bounds and modifiers in the source columns.
  Check `comparison_status` and `comparison_reason` before interpreting
  empty site columns. An empty table may reflect incomplete coverage.
- `change_index` is the zero-based index within that protein's detailed
  reading. Use it to recover the individual sites and their ligands.
  Each summary column lists distinct values independently. Keep the
  source assertions for the change, sites and identities separate.
- `deck.proteins.mutation_table(molecular_system=molsys)` keeps selected
  copies in `protein_indices`. Only copies with every position placed
  appear in `placed_protein_indices`. Inspect the detailed
  [site comparison](#which-reported-changes-overlap-a-site) for each copy.

### Read interface measurements

`interface_mutations` returns SKEMPI comparisons for the complete mutation
set and complex partners. Each row keeps `publication_ref`, the affinities,
temperature and any bounds. `ddg_rule` identifies a derived ΔΔG, and
`ddg_basis` explains unavailable results. The scope is complex binding.
A change in catalytic activity needs independent support.
The direct query `sab.get("P00648", interface_mutations=True)` reads
SKEMPI without loading deposits for residue mapping.

## Which reported changes overlap a site?

Use `site_mutations` to read each change beside the sites it overlaps.
For a first look at human hexokinase 2, UniProt alone has both kinds
of annotation.

```python
import sabueso as sab

card = sab.get_card("P52789")
answer = card.get(site_mutations=True, output="both")
for change in answer.value or []:
    for site in change["binding_sites"]:
        print(site["matched"], site["ligand"], change["annotation"].get("description"))
    for site in change["functional_sites"]:
        print(site["matched"], site["kind"], site["description"])
```

In the captured entry, the changes at positions 209 and 657 each have a
description of decreased hexokinase activity. Each position also has separate
annotations for D-glucose and D-glucose 6-phosphate. The activity statement
applies to the reported change. A shared position alone cannot tell us how
the change affects binding of either ligand.

For human TIM, include PDBe-KB in the direct query. An existing Card can
add the same source with `card = card.enrich(site_mutations=True)`.

```python
human = sab.get("P60174", site_mutations=True, output="both")[0]
for row in human.value or []:
    print(row["positions"], row["site_comparison"]["status"])
    for site in row["binding_sites"]:
        print(site["ligand_ref"], site["structures"], site["matched"])
```

- `positions` on the change and on each site retain their own spans.
  `matched` gives their intersection. `functional_sites` holds active and
  family annotations even where a ligand is unknown.
- `site_comparison.status` describes the retained observations. With
  `computed`, empty lists mean no shared position among the sites compared.
  `partial` leaves some sites unplaced. For `not_computed`, inspect
  `reason`. The original change stays in `annotation` even when its
  positions cannot be verified. Check `answer.coverage` for missing sources.
- A matched binding site can include `ligand_measurements` when assays
  are available for that ligand. Their scope remains `ligand_only`.
  Keep the individual assay and endpoint when reading a value.
- `card.proteins.site_mutations()` reads the same local rows.
  `deck.proteins.site_mutations(molecular_system=molsys)` adds placements
  for each change and for its linked binding sites in the selected protein
  copies. Each site's `matched` positions identify the overlap with the change.

## Which ligands have a reported site, activity or affinity?

### Read one profile per ligand

Start with the protein Card. The first call reads its retained data.
Use `enrich` if you want to add the assay sources, PDBe-KB, BRENDA and
one selected deposit. The original Card stays unchanged.

```python
import sabueso as sab

card = sab.get_card("P52270")
initial = card.proteins.ligand_profiles(output="both")
print(initial.explain())

rich = card.enrich(ligand_profiles=True, structures=["1SUX"])
for row in rich.get(ligand_profiles=True) or []:
    print(row["records"], row["names"], row["status"])
    for m in row["binding_affinities"]:
        print(m["type"], m["relation"], m["normalized"], m["assay"])
```

Different identifiers stay separate until a ligand Deck supports the
same full standard InChIKey for each record. Select just the records
you need. For example, the [offline TcTIM walkthrough](https://git.uibcdf.org/MolI/sabueso/src/branch/main/examples/user_journeys/reported_sites.py)
starts with these three identifiers.

```python
chosen = sab.ligand_deck(
    rich, ligand_refs=["pdb.ligand:BTS", "chembl:CHEMBL1161789", "bindingdb:50597989"]
)
answer = rich.proteins.ligand_profiles(ligand_deck=chosen, output="both")
for i, row in enumerate(answer.value or []):
    if "pdb.ligand:BTS" not in row["records"]:
        continue
    for site in row["binding_sites"]:
        print(site["source"], site["kind"], site["residue_labels"])
    for m in row["ligand_measurements"]:
        print(m["source"], m["type"], m["relation"], m["normalized"])
    for m in row["deposited_ligand_measurements"]:
        print(m["structure_ref"], m["provider"], m["endpoint"], m["quantity"])
    for effect in row["ligand_effects"]:
        print(effect["role"], effect["source"], effect["effect_scope"])
    print(row["status"], [s for s in answer.sources if i in s.item_indices])
```

In the saved example, PDBe-KB and 1SUX both report R71, F75 and Y102
for BTS. ChEMBL and BindingDB each report an IC50 of 33 µM. Only the
ChEMBL assay declares inhibition. The 1SUX entry also relays the
BindingDB value. Counting that relay as another direct assay would
overstate the result. The BTS profile has no Kd or Ki and no reviewed
assignment of inhibition to the contact instance. With this selection,
BRENDA compound 80996 retains its own row despite its matching name
and publication.

To check whether that inhibitor is BTS, add its BRENDA compound record.
The protein Card must already contain the corresponding enzyme role.

```python
linked = rich.enrich_ligand_deck(chosen, ligand_refs="brenda.compound:80996")
profiles = rich.proteins.ligand_profiles(ligand_deck=linked)
bts = next(row for row in profiles if "pdb.ligand:BTS" in row["records"])
print(bts["records"])
for effect in bts["ligand_effects"]:
    print(effect["source"], effect["role"], effect["measurements"])
```

In the captured [BRENDA graph](https://sparql.dsmz.de/brenda), compound
80996 has one structure, 127532. Its full standard InChIKey matches BTS,
CHEMBL1161789 and BindingDB monomer 50597989. The updated profile keeps
both inhibitor declarations. BRENDA supplies the role and a shared
reference to [PMID 15321726](https://pubmed.ncbi.nlm.nih.gov/15321726/).
The two assay records cite [PMID 35189560](https://pubmed.ncbi.nlm.nih.gov/35189560/).
The BRENDA role has an empty measurement list. In
`rich.proteins.ligand_effects(ligand_deck=linked)`, the sites beside
that role have `site_scope="ligand_only"`.

| Section | What it answers |
| --- | --- |
| `binding_sites` | Which independent annotations, aggregates, contacts or provider sites identify this record? Check the original residues when canonical labels are missing. |
| `ligand_measurements` | What did each direct ChEMBL or BindingDB assay report? Each record retains its tested form, endpoint, limits, result status and source. |
| `binding_affinities` | Which of those records report a Kd or Ki endpoint? Read the relation and result status before using a quantity. This subset repeats records from the preceding section. |
| `deposited_ligand_measurements` | What did an entry relay for this component? The provider, quantity and contacts retain entry scope. |
| `ligand_effects` | Which sources explicitly identify an inhibitor or activator? BRENDA roles and optional SABIO-RK roles keep their own compound IDs. Kinetic constants stay with their reaction participant. |
| [`kinetic_participants`](#identify-the-participant-behind-a-kinetic-constant) | With SABIO-RK selected, which experiments name this compound and which constants refer to this occurrence? Check the construct, direction and experimental conditions. |
| `site_effects` | Which reviewed passages identify a specific deposited instance? Inspect each passage's claim and any linked measurement or change. |

`row["status"]` describes each section. A value of `reported` means
there is a supported record. `not_queried`, `unavailable` and `partial`
describe coverage. `not_stated` refers to the checked records.
`unresolved_identity`, `conflicting_identity` and `unverified` leave
the comparison open. `not_linked` means no match among comparable
records. A verified instance can be `not_curated`. None of these
gaps establishes absence of binding or an effect.

Check `answer.binding["gaps"]` for omitted observations and
`answer.explain()` for provider coverage. For example, the two TcTIM
UniProt annotations labelled “substrate” remain accessible through
`reported_sites` without assigning a molecular identity. Use
`reported_ligands` for the broader inventory, including deposited
components without a site or measurement. Use
[`ligand_site_links`](#which-tested-ligands-have-a-reported-binding-site)
for a comparison starting at each tested record. A Deck returns one
list per selected protein via `deck.proteins.ligand_profiles()`.

### Filter the ligand profile table

Start with the enriched Card and ligand Deck above. To see what each
source says about BTS, use its exact PDB component reference. The
table reads the retained profiles locally.

```python
rows = rich.ligand_profile_table(
    ligand_deck=linked, ligand_ref="pdb.ligand:BTS", site="linked"
)
for r in rows:
    print(
        r["category"],
        r["source"],
        r["molecule_ref"],
        r["role"],
        r["endpoint"],
        r["relation"],
        r["value"],
        r["site_residues"],
    )
```

The [offline example](https://git.uibcdf.org/MolI/sabueso/src/branch/main/examples/user_journeys/reported_sites.py)
returns four rows. ChEMBL and BindingDB each supply an assay. RCSB PDB
relays the BindingDB result. BRENDA declares inhibition and supplies
no measurement. To export only the two assay values, filter the same
reading by category and endpoint.

```python
answer = rich.get(ligand_profiles=True, ligand_deck=linked, output="both")
assays = sab.ligand_profile_table(
    answer, ligand_ref="pdb.ligand:BTS", category="assay", endpoint="IC50"
)
if assays:
    print(sab.to_dataframe(assays, units={"value": "micromolar"}))
    profile = answer.value[assays[0]["profile_index"]]
    for site in profile["binding_sites"]:
        print(site["source"], site["kind"], site["residue_labels"])
```

An empty table keeps the reason for the selection. Try these filters
on the same detailed BTS answer from the offline example.

```python
for filters in (
    {"endpoint": "affinity"},
    {"category": "kinetics"},
    {"endpoint": "IC-50"},
):
    rows = sab.ligand_profile_table(answer, ligand_ref="pdb.ligand:BTS", **filters)
    why = rows.explain()
    print(why["reason"], why["summary"], why["suggestions"])
```

The direct assays state no Kd or Ki (`not_stated`). The example left
SABIO-RK unqueried (`not_queried`). The last filter suggests the exact
label `IC50` (`label_mismatch`) and leaves the selection empty.
If a request was recorded but the source remained unchecked
(`request_gap`), inspect `request_gaps` in each input for details.
Check `why["inputs"]` for partial coverage, failed requests and
unassigned copies, even when other rows matched. The explanation always
describes the original selection. Slicing the list or calling `list(rows)`
keeps the selected records and drops the table methods.

The filters combine by intersection. Omit any filter to keep all its values.

| Filter | What it selects |
| --- | --- |
| `ligand_ref` | One profile by its full `inchikey:` reference or an exact member such as `bindingdb:50597989`. Each observation keeps its own `molecule_ref`. Names and conflicting keys cannot join records. |
| `category` | `assay` for direct ChEMBL or BindingDB observations, `deposit` for entry annotations, `kinetics` for SABIO-RK participants, `role` for BRENDA declarations or `site_only` for a profile containing only site information. |
| `endpoint` | An exact, case-sensitive label such as `IC50`, `Kd`, `Ki`, `Km` or `kcat/Km` across sources. The groups `affinity` (Kd and Ki), `inhibition_assays` (IC50 and Inhibition) and `other` (unclassified endpoints) apply only to direct assays. |
| `construct` | The exact SABIO-RK construct label, for example `Wildtype` or `Mutant`. Check `construct_description`, `entry_id` and conditions before comparing experiments. |
| `composition` | `single_accession`, `mixed_complex` or `unresolved` for the experimental enzyme. A single accession can occur in multiple copies. |
| `site` | `linked` if there is a supported site for the ligand, `not_linked` if comparable records yielded no match, or `unresolved` otherwise. Check `site_status` for the reason. |

Read `site_count` as the number of source descriptions, which can cover
the same residues. The site columns summarize a ligand's independent
observations. Assigning an effect to a particular site requires a
[reviewed passage](#which-paper-reports-an-effect-at-a-deposited-site).
The observation, chemical match and site each have their own support in
`source_assertion_ids`, `identity_assertion_ids` and `site_assertion_ids`.
An empty selection can reflect an unchecked source. Inspect
`answer.explain()` and `answer.binding["gaps"]` for coverage.

Use `rich.table("ligand_profiles", ...)` or
`deck.proteins.ligand_profile_table(...)` for the same filters. Repeated
protein copies share the observation rows and appear in `protein_indices`.
Use the [direct assay table](#filter-the-ligand-table) to select verified
ligand copies or atom contacts in a molecular system.

### Read the broader ligand inventory

Choose the sources when building the protein Card. The optional ligand
Deck supplies additional chemical identities. Building it can request many
records. The report itself reads only retained data.

```python
import sabueso as sab

card = sab.get_card(
    "P52270",
    ligand_sites=True,
    family_sites=True,
    structures=["1SUX"],
    chembl={},
)
molecules = sab.ligand_deck(card, structure_ligands="all")
report = card.ligand_report(molecules)
by_ref = {item["ligand_ref"]: item for item in report["items"]}

for site in report["annotated_sites"]:
    print(site["source"], site["kind"], site["description"], site["positions"])
for item in report["items"]:
    for site in item["sites"]:
        print(item["records"], site["structures"], site["positions"], site["instances"])
inhibitors = [by_ref[ref] for ref in report["by_action"].get("INHIBITOR", [])]
for ref in report["by_endpoint"].get("Kd", []):
    ligand = by_ref[ref]
    for m in ligand["measurements"]:
        if m["type"] == "Kd":
            print(ligand["names"], m["relation"], m["normalized"])
            print(m["assay_record"], m["document_record"], ligand["site_status"])
```

### Which tested ligands have a reported binding site?

For one row per measurement, [filter the ligand table](#filter-the-ligand-table).
To see each site's own residues and sources, use the detailed reading below.

Start with an enriched protein and choose the chemical records to compare.
For example, check the two assay records and the deposited component BTS
in the TcTIM example.

```python
card = sab.get_card("P52270", ligand_sites=True, chembl={}, bindingdb={})
chosen = sab.ligand_deck(
    card,
    ligand_refs=["chembl:CHEMBL1161789", "bindingdb:50597989", "pdb.ligand:BTS"],
    structure_ligands="all",
)
answer = card.get(ligand_site_links=True, ligand_deck=chosen, output="both")
for row in answer.value or []:
    if row["binding_sites"]:
        print(row["molecule_ref"], row["site_status"])
        for site in row["binding_sites"]:
            print(site["source"], site["ligand_ref"], site["positions"])
        for assay in row["ligand_measurements"]:
            print(assay["type"], assay["normalized"])
```

In the saved data both rows link to BTS. PDBe-KB reports positions 71, 75
and 102. Both records cite PMID 35189560 and give an IC50 of 33 µM.
Treat them as two database records. They do not establish independent
experiments, a dissociation constant or the site responsible for inhibition.
`link_scope="ligand_only"` identifies what the match supports.

Use `reported_ligands` for a wider inventory. Here each row keeps the
original tested record. A parent compound, a matching name or a partial
InChIKey cannot supply the link. A small selection leaves other rows
unresolved. Check `answer.status`, `answer.coverage` and `answer.binding`
before interpreting a gap. `not_linked` only applies to the comparable
sites in this reading. Generic annotations remain in `binding_sites`.

### What would complete this comparison?

Suppose you want the ligands with a Kd or Ki and a reported binding
site. Ask the same question at each stage. Here `ligands` is your
current ligand Deck, or `None` if you have none yet.

```python
rows = card.ligand_profile_table(
    ligand_deck=ligands, endpoint="affinity", site="linked"
)
why = rows.explain()
print(why["summary"])
for step in why["next_steps"]:
    print(step["method"], step["sources"], step["options"])
    if step["method"] == "plan_enrichment":
        plan = card.plan_enrichment(**step["options"])
        print(plan["acquire"], plan["blocked"])
    elif step["method"] == "plan_ligand_deck":
        print(step["records"])
        plan = card.plan_ligand_deck(ligand_deck=ligands, **step["options"])
        print(plan["missing_tested_refs"], plan["missing_site_refs"])
```

These previews read local data. The [offline TcTIM example](https://git.uibcdf.org/MolI/sabueso/src/branch/main/examples/user_journeys/affinity_sites.py)
shows how the explanation changes as the comparison grows.

| Current capture | Explanation | Next action after reviewing the plan |
| --- | --- | --- |
| UniProt only | The relevant sources are unchecked. | Use `card = card.enrich(**step["options"])`. Repeat the question on the new Card. |
| Assays and sites, only BTS identified | `unresolved_identity` for the single Kd. ChEMBL can identify CHEMBL567076. PDB CCD can identify GOL, HEX, PEG, PGE and SO4. | Use `ligands = card.enrich_ligand_deck(ligands, plan=plan)` on the matching Deck. |
| The seven chemical records checked | `not_linked` among the compared site records. The summary gives the number of PDB responses available. | Inspect the proposed PDB IDs. Request their entry details explicitly if useful. |
| All seven PDB responses retained | The six reported nonpolymer components have different identities from the ligand with a Kd. | Omit `site="linked"` to inspect the 10.4 µM Kd, its conditions and citation. |

For a first Deck, review [the acquisition below](#plan-a-ligand-deck-before-fetching-records).
For a column of answers, use `input_indices`, `subject_ref` and
`ligand_deck_snapshot` to match each step to its own inputs. Replan
after any change. An empty `next_steps` means there is no automatic
suggestion. Check request gaps, conflicting identities and source limits
before interpreting an empty table. If `why.get("filter_conflict")` is
true, read `why["summary"]` and revise the incompatible filters first.

### Did the site filter hide a measurement?

Keep the detailed answer so you can change just one condition locally.
The selected table can be empty even when a source reports a Kd.

```python
answer = card.get(ligand_profiles=True, ligand_deck=ligands, output="both")
rows = sab.ligand_profile_table(answer, endpoint="affinity", site="linked")
print(rows)
comparison = rows.explain().get("site_filter")
if comparison:
    print(comparison["before"], comparison["excluded_by_status"])
    assays = sab.ligand_profile_table(answer, **comparison["filters_without_site"])
    print(assays.review_assays())
```

The [TcTIM walkthrough](https://git.uibcdf.org/MolI/sabueso/src/branch/main/examples/user_journeys/first_look.ipynb)
recovers a Kd of 10.4 µM for CHEMBL567076 (PMID 19733070). The original
selection still has zero rows. Before checking the chemical identities,
the comparison is unresolved. Afterwards, none of the compared site
records links to this ligand. A different capture could cover more sites.

Both ligand tables give this comparison whenever the site condition
removes rows. `before` counts observations after the other filters.
Several can describe the same ligand or publication. Inspect up to
three excluded rows in `comparison["examples"]`, including units and
source references. To read the full set, reuse the same answer and
the returned filters as above. This requires no new source requests.

### Which PDB entries were checked?

An empty selection with `site="linked"` can hide an affinity measurement.
First check the ligand's identity and the scope of the site comparison.
For the same protein Card and ligand Deck, both `ligand_profile_table`
and `ligand_table` can show the PDB coverage.

```python
rows = card.ligand_profile_table(ligand_deck=ligands, endpoint="Kd", site="linked")
why = rows.explain()
print(why["summary"])
for subject in why["inputs"]:
    scope = subject.get("pdb_entry_scope", {})
    for entry in scope.get("entries", []):
        print(entry["pdb_id"], entry["component_status"], entry["component_ids"])

for step in why["next_steps"]:
    if "structures" in step["options"]:
        plan = card.plan_enrichment(**step["options"])
        print(plan["acquire"], plan["blocked"])
```

The preview uses retained records only. For example, after reading 1SUX
and checking the chemical identities, six of the seven UniProt-listed
entries remain to be requested. After reviewing the plan, use
`card = card.enrich(**step["options"])` for that step and repeat the
question. Check new chemical records if the entry inventory grows.

Each entry lists its supporting `source_assertion_ids`. A response
can supply codes (`reported`), a null field (`stated_null`) or an empty
list (`empty`). An older capture may lack that original field
(`not_retained`). For `unavailable`, inspect `request_status` to distinguish
a failed lookup from a missing record. Only `not_requested` entries
are suggested. A compromised or ambiguous record is `unverified`.
The codes cover all listed nonpolymer components, including additives.
Their presence alone establishes neither a contact nor an assay site.

### Plan a ligand Deck before fetching records

Start with an enriched protein Card. To check whether the ligands
with affinity measurements have a reported site, preview the missing
chemical records locally. Planning uses only the supplied Cards.

```python
plan = card.plan_ligand_deck(endpoint="affinity")
print(plan["records_by_source"])
print(plan["missing_tested_refs"])
print(plan["missing_site_refs"])
```

In the saved TcTIM example, the full comparison starts with 278
references. The affinity question needs just seven. ChEMBL supplies
the exact tested form CHEMBL567076. PDB CCD supplies the six components
BTS, GOL, HEX, PEG, PGE and SO4 for the site records. The counts refer
to records. A provider can retrieve several in one request. Each
selected BindingDB monomer uses a UniChem lookup.

After inspecting the plan, request its selection explicitly on the
same Card. The guard prevents a default request when the plan has
nothing to fetch.

```python
if plan["acquire"] is not None:
    ligands = sab.ligand_deck(card, **plan["acquire"])
    checked = card.proteins.ligand_site_links(ligand_deck=ligands, output="both")
    print(sab.plan_ligand_deck(checked, endpoint="affinity")["site_status_counts"])
    for row in sab.ligand_table(checked, endpoint="affinity"):
        print(row["molecule_ref"], row["type"], row["normalized"], row["site_status"])
```

The saved Kd of 10.4 µM has no linked site among the six checked
components. The plan reports `compared` for this question while
`reading_status` remains `partial` for the protein as a whole.

Use `ligand_refs="bindingdb:50597989"` to focus on an exact tested
record. The planner adds any missing site components needed to compare
it. Omit both filters to consider all supported measurements. See
[endpoint choices](#filter-the-ligand-table) for narrower selections.

| Plan status | How to read it |
| --- | --- |
| `needs_records` | Inspect `pending` by tested form and `acquire` for the proposed selection. The sources may still fail to establish identity. |
| `compared` | The selected measurements have a supported link or no link in the comparable set. Check `site_status_counts` for counts by tested record. |
| `review` | Inspect `unmatched_site_status`, `conflicting_refs`, `unverified_site_refs` and `other_unresolved_refs`. Some records require separate input, such as a ChEBI Card. |
| `no_measurements` | Check the filters, `reading_status`, `coverage` and `request_gaps`. An unchecked or unavailable source leaves the question open. |

If the protein lacks a usable site record, check
`card.plan_enrichment(ligand_site_links=True)` before requesting additional
protein data. Select individual deposits separately for contact instances.
The detailed answer still lists all `missing_ligand_refs` in its binding.

### Enrich an existing ligand Deck

Start with the small `chosen` Deck [built for this protein](#which-tested-ligands-have-a-reported-binding-site).
To check affinity, keep its chemical identities and request only the
missing records. The original protein Card and ligand Deck stay unchanged.

```python
combined = card.enrich_ligand_deck(chosen, endpoint="affinity")
for row in card.ligand_table(ligand_deck=combined, endpoint="affinity"):
    print(row["molecule_ref"], row["normalized"], row["site_status"])
```

In the saved TcTIM example BTS already has chemical support. Sabueso
requests one ChEMBL record and five CCD components. The resulting Deck
has seven Cards. Repeating the same call on `combined` makes no requests
and keeps its snapshot ID.

To review the cost first, use this equivalent workflow on `chosen`.

```python
plan = card.plan_ligand_deck(ligand_deck=chosen, endpoint="affinity")
print(plan["records_by_source"])
combined = sab.enrich_ligand_deck(card, chosen, plan=plan)
remaining = card.plan_ligand_deck(ligand_deck=combined, endpoint="affinity")
print(remaining["status"], remaining["acquire"])
```

Pass an endpoint, exact tested `ligand_refs`, or both. To consider
**all** measurements, first review a plan made without filters, then
pass that plan alone. Sabueso checks the plan against the current
protein and Deck before consulting a source. After changing either
input, plan again. Keep the protein revision used for any explicit
ligand selection.

For [BRENDA compounds](#check-the-chemical-identity-of-a-brenda-role)
or [SABIO-RK participants](#identify-the-participant-behind-a-kinetic-constant),
pass exact references from one provider per supplement. An endpoint
filter or a tested-form plan would require an assay. The supplement
skips compound records that already have verified identity support.

When a new record supports the same standard InChIKey, its assertions
join the existing Card at the same index. Distinct molecules append
to the Deck. Individual assay records remain separate. A missing
record, a failed request or an unresolved identity can leave a gap.
Retry on the returned Deck to reuse successful lookups.

Inspect the initial selection and source outcomes in `chosen.meta`.
Each attempted supplement adds an operation, even if it returned no
usable records. Its `changes` list gives the member index and the
previous, acquired and resulting Card references.

```python
for step in combined.meta.get("operations", []):
    if step["operation"] == "enrich_ligand_deck":
        details = step["parameters"]
        print(details["selection"]["records"], details["sources"])
        print(details["unanchored"], details["changes"])
```

The operations survive saving and reopening. To retain the actual
source accesses, save `combined.acquisition_traces` separately as JSON.
It includes only the runtime traces available in memory. Reopening a
saved Deck starts with an empty trace list.

### Filter the ligand table

Use the protein Card and ligand Deck above to ask which measurements
have a site for the tested form. For affinity constants alone, start
with the protein Card. This makes no requests for chemical records.

```python
for row in card.table("ligand_site_links", endpoint="affinity"):
    print(row["molecule_ref"], row["type"], row["relation"], row["normalized"])

rows = card.proteins.ligand_table(ligand_deck=chosen, endpoint="IC50", site="linked")
if rows:
    df = sab.to_dataframe(rows, units={"normalized": "micromolar"})
    print(
        df[
            [
                "molecule_ref",
                "relation",
                "normalized [micromolar]",
                "site_ligand_refs",
                "site_positions",
                "pubmed",
            ]
        ]
    )
```

The saved TcTIM example gives two IC50 records of 33 µM linked to BTS.
CHEMBL567076 has both a Kd of 10.4 µM and an IC50 of 6.5 µM. Only its
Kd enters the affinity filter. With the small Deck above its site
comparison is unresolved. With the complete saved set of chemical
records its status is `not_linked`.

The [offline TcTIM example](https://git.uibcdf.org/MolI/sabueso/src/branch/main/examples/user_journeys/tctim_ligands.py)
exports the comparison to HTML and TSV. The initial ligand Deck leaves
17 tested forms unresolved. The supplemented Deck verifies both BTS
records independently. Only ChEMBL labels its record as an inhibitor.
The grouped `ligand_report` retains the molecular inventory. Use
`ligand_site_links` for the status of an individual tested record.

Combine any of these filters. Omit a filter to keep all its outcomes.

| Argument | Selection |
| --- | --- |
| `endpoint` | `"Kd"`, `"Ki"`, `"IC50"`, `"EC50"` or `"Inhibition"` selects the exact type. `"other"` retains other types with their original name. |
| `endpoint="affinity"` | Kd and Ki, as in `binding_affinities`. |
| `endpoint="inhibition_assays"` | IC50 and single-point Inhibition, including undetermined results. Only `reported_action` conveys an explicit assay action. |
| `site` | `"linked"` requires at least one supported site. `"not_linked"` requires a comparable set with no link. `"unresolved"` keeps the remaining cases. See `site_status` for the specific outcome. |
| `presence` | With a [molecular system](#which-ligand-copy-in-my-model-matches-a-tested-compound), `"verified"` requires a matching ligand copy and `"contact"` also requires a deposited contact to a selected protein copy. `"unverified"` means the check yielded no verified copy. `"not_checked"` includes Card-only readings. Neither establishes absence. |

Reuse one detailed reading to compare several selections locally.
The same function accepts the `ligand_site_links` answer from
`sab.get(..., output="both")` or a column of such answers.

```python
reading = card.proteins.ligand_site_links(ligand_deck=chosen, output="both")
affinities = sab.ligand_table(reading, endpoint="affinity")
pending = sab.ligand_table(reading, site="unresolved")
print(reading.status, reading.reason)
```

To retain the precise protein Card behind a direct report, pass an
existing knowledge store or its path. Save a supplied ligand Deck
under the name you want to use later.

```python
store = sab.KnowledgeStore("reading.sqlite")
deck_pin = store.save_deck(chosen, "ligands")
(answer,) = sab.get(
    "P52270", ligand_site_links=True, ligand_deck=chosen, output="both", store=store
)
protein = store.load(answer.subject_ref)
ligands = store.load_deck(deck_pin)
for row in sab.ligand_table(answer, endpoint="Kd"):
    if row["activity_assertion_id"]:
        source = store.source_assertion(
            f"{answer.subject_ref}#{row['activity_assertion_id']}"
        )
        print(row["pubmed"], source["source"]["name"])
```

The direct report's pin includes its own retrieval history. Use
that reference for the exact reading. A fresh acquisition can carry
the same measurement under a different Card pin.

Each row represents a supported source measurement. Check `result_status`
before counting quantified results. An undetermined result has no numeric
value. A measured zero retains its quantity. Keep `relation`,
`normalized_upper`, uncertainty and `test_concentration` with the reading.
Convert concentrations and percentages separately.

Both ligand tables and `review_assays()` expose `reported_value`,
`reported_unit` and `source_readout`. For a numeric reading outside
the supported conversions, `result_status` is `unsupported_unit`.
An absent unit stays `None`. For example, a free energy of −8.1
kcal/mol keeps its number, unit and citation. The normalized quantity
is empty. Use `normalized` in the tested-form table and `value` in
the profile table or assay review for the converted result.

`site_positions` lists the distinct reference positions across linked
sites. The detailed answer keeps the individual sites and their citations.
Use `reading.coverage` and `reading.binding` to investigate a gap. An
empty table can also mean that a source failed, was never requested or
supplied no verifiable measurements.

### Where are these sites in my system?

Pass the ligand Deck from the previous example to a protein query on
your molecular system. For the original 1TCD model you can start with
the matching PDB Deck.

```python
import molsysmt as msm

molsys = msm.convert("pdb_id:1TCD")
deck = sab.get_deck("1TCD").enrich(card_type="protein", ligand_site_links=True)
indices, copies = deck.proteins.ligand_site_links(
    molecular_system=molsys, ligand_deck=chosen, return_indices=True
)
for index, records in zip(indices, copies):
    for record in records or []:
        for site in record["binding_sites"]:
            if site["ligand_ref"] == "pdb.ligand:BTS":
                print(index, record["molecule_ref"], site["placements"])
```

The same positions are available through `sab.get("1TCD", ligand_site_links=True,
ligand_deck=chosen, selection=[0, 1])`. In the retained model, the three
canonical positions reported for BTS give these zero-based MolSysMT groups.

| UniProt position | Construct position | Group on molecule 0 (A) | Group on molecule 1 (B) |
| --- | --- | --- | --- |
| 71 | 69 | 67 | 316 |
| 75 | 73 | 71 | 320 |
| 102 | 100 | 98 | 347 |

These positions locate a site reported in 1SUX. To inspect the deposited
contacts themselves, request the original entry on the protein and use
the matching coordinates. Here `path` points to the local 1SUX BinaryCIF.

```python
path = "1sux.bcif.gz"
card = sab.get_card("P52270", structures=["1SUX"])
query = sab.query(
    cards=[card],
    tiles=[sab.get_tile("1SUX")],
    molecular_system=msm.convert(path, get_missing_bonds=False),
    coordinate_source=path,
)
for sites in query.proteins.binding_sites():
    for site in sites or []:
        if site["kind"] == "instance" and site["ligand"]["comp_id"] == "BTS":
            for item in site["contact_placements"]:
                if item["status"] == "placed":
                    contact = site["residues"][item["contact_index"]]
                    print(contact["chain"], contact["position"], item["group_index"])
```

For BTS instance J the 1SUX capture reports contacts at A71 and A75
(groups 69 and 73) and B102 (group 350). `placements` locates all three
sequence positions on each copy. `contact_placements` follows the individual
source contacts in `residues` order. Check `status` and `reason` before
using an index. A different entry, another copy, an unchecked chain or a
missing source revision leaves the corresponding contact unassigned.
Neither field measures a distance in your current coordinates.

The same distinction applies to deposited instances within
`ligand_site_links`, `ligand_effects`, `reaction_ligand_links`,
`site_mutations` and the verified rows of `site_effects`. A measurement
keeps its own experimental scope. For selection, fragments and missing
residues, see [reading native positions](decks.md#reading-native-positions).

### Do two sources describe the same IC50?

Start with the original measurements. A count of source rows can exceed
the number of experiments. With the protein Card and a ligand Deck,
inspect the measured form, parent, citation and assay side by side.

```python
rows = card.ligand_table(ligand_deck=ligands, endpoint="IC50")
context = rows.explain().get("assay_context", {})
for group in context.get("shared_values", []):
    print(group["pubmed"], group["identity"], group["shared_group"])
    print(group["declared_copy"], group["independence"], group["records"])
    for i in group["row_indices"]:
        r = rows[i]
        print(r["molecule_ref"], r["parent_ref"], r["normalized"])
        print(r["assay"], r["assay_description"])
        print(r["activity_time"], r["activity_time_status"])
```

The [offline TcTIM example](https://git.uibcdf.org/MolI/sabueso/src/branch/main/examples/user_journeys/tctim_ligands.py)
with `--assays` keeps 38 IC50 records, including one lower bound.
For 15 pairs the article, value and complete chemical key agree.
For two more pairs the keys differ. At 11 µM, the ChEMBL entry
includes iodide and points to a parent. BindingDB represents the
parent. At 13 µM the two structures differ at sulfur. Inspect the
[source comparison](https://git.uibcdf.org/MolI/sabueso/src/branch/main/devguide/GLOBAL_AUDIT_20261229.md#which-form-was-tested)
before pooling any records.

The comparison lists the source records and their assertion IDs.
The shared group flag describes the retained grouping. The candidate
screen uses direct equality rows and excludes designated copies.
For the 17 TcTIM comparisons the rows have distinct groups and no
declared copy. Their experimental independence remains unresolved.

Both ligand tables offer this explanation for direct assays in one
captured protein selection. `row_indices` refer to the original order.
Use `relationship_ids` after sorting. `same_anchor` and `different_anchors`
describe full chemical keys. `unresolved` means a key is uncertain or
missing. `multiple_candidates` leaves several forms unpaired. A common
value cannot establish a duplicate, a replication or comparable conditions.

The activity and the entire assay can have different metadata.
`activity_time` is a quantity taken from one explicit time condition on
the activity. Read `assay_description` to check what the time means.
The 11 and 13 µM entries both give two hours, with different descriptions
of the timed step. A missing time can mean an earlier capture omitted the
field (`not_retained`), the supplier returned no time in the list
(`not_stated`) or the source route lacks it (`not_supplied`).
The complete native statements remain accessible via
`activity_assertion_id` and `assay_assertion_id`.

For a single getter, read `m["assay_context"]` on a measurement from
`card.get(ligand_measurements=True)`. Keep `m["assay_record"]` and
`m["document_record"]` with it.

### Which Kd describes my ligand?

Consider human transthyretin (P02766) and tafamidis, component
[3MI in 3TCT](https://www.rcsb.org/structure/3TCT). For a protein Card
and ligand Deck covering this compound, read the profile once.

```python
profiles = card.get(ligand_profiles=True, ligand_deck=ligands, output="both")
kd = sab.ligand_profile_table(
    profiles, ligand_ref="pdb.ligand:3MI", category="assay", endpoint="Kd"
)
print(kd)
if kd:
    context = kd.explain()["assay_context"]
    print(context["variant_labels"], context["without_variant_label"])
    print(kd.review_assays(pubmed=27020050))
    print(kd.review_assays(pubmed=32124607))
    print(kd.review_assays(assay_description="amyloid beta"))
    print(kd.review_assays(assay_variant="V50M", assay_description="V30M"))
    print(card.site_table(ligand_ref="pdb.ligand:3MI"))
```

Use a literal, case-insensitive substring for `assay_description` and
an exact structured label for `assay_variant`. The two filters intersect.
The archived tafamidis reading gives two descriptions mentioning amyloid
beta and three V50M labels with V30M in the text. The preview reports
description and label coverage. Read each statement before interpreting it.

Start with `kd.review_assays()` if you have no article in mind.
The preview shows up to six observations, starting with paired
descriptions. Read the words inside ⟦ ⟧ in context. In the first paper
the wording changes from “first” to “second”. In the second, the
peptide fragments change. All four activities have the same ChEMBL
assay type B and direct target assignment. Those fields alone cannot
identify which molecules the Kd describes.

Both `ligand_table` and `ligand_profile_table` offer this review.
Only direct assay rows enter it. The optional PubMed filter requires
a supported citation. The comparison highlights literal changes between
two assays from one source for the same paper, target, tested record
and endpoint. BindingDB rows without descriptions remain separate.

```python
for observation in kd.review_assays(pubmed=27020050):
    original = kd[observation["row_index"]]
    print(observation["value"], observation["assay_description_status"])
    print(observation["assay_description"], original["source_assertion_ids"])
```

The full original text remains in `assay_description`. Keep
`relationship_id` to find the row after reordering the table.
If the value cannot be normalized, check `source_readout` for
the reported text and `result_status` for the limitation.
The review performs no network requests.

Both ligand tables include the available assay ID, variant label,
PubMed ID and site kinds in `.summary()`. The preview signals variant
labels even if they occur after the first five rows. Counts refer to
the original selection of direct assay rows. A missing label alone
cannot establish wild type. Check the original description for the
construct and any differences in residue numbering.

In the [recorded comparison](https://git.uibcdf.org/MolI/sabueso/src/branch/main/devguide/TTR_LIGANDS_20261229.md),
ChEMBL reports [9.3 nM](https://www.ebi.ac.uk/chembl/api/data/activity/16761942.json)
for the first site and [274 nM](https://www.ebi.ac.uk/chembl/api/data/activity/16761939.json)
for the second. Other Kd rows describe
[formation of a complex with an amyloid peptide](https://www.ebi.ac.uk/chembl/api/data/activity/19263640.json).
Check the measured interaction before combining any values. The
`site_count` of three counts one PDBe-KB aggregate and two deposited
ligand instances. These observations do not assign a Kd to a particular
copy. The [replay example](https://git.uibcdf.org/MolI/sabueso/src/branch/main/examples/user_journeys/ttr_ligands.py)
shows how to read the contacts separately.

### Which ligand copy in my model matches a tested compound?

Pass a `ligand_deck` with the exact tested records and independent CCD
Cards. Keep the protein selection narrow. The getter checks the matching
components in the whole original model and returns one answer per selected
protein, in selection order. This comparison uses MolSysMT and RDKit
locally. It makes no additional ligand requests.

For TcTIM, select 1SUX explicitly on the protein Card to include the
deposited contacts. Use the original local BinaryCIF for both readings.

```python
import molsysmt as msm
import sabueso as sab

path = "1sux.bcif.gz"
protein = sab.get_card(
    "P52270", structures=["1SUX"], ligand_sites=True, chembl={}, bindingdb={}
)
ligands = sab.ligand_deck(
    protein,
    ligand_refs=["chembl:CHEMBL1161789", "bindingdb:50597989", "pdb.ligand:BTS"],
)
query = sab.query(
    cards=[protein],
    tiles=[sab.get_tile("1SUX")],
    molecular_system=msm.convert(path, get_missing_bonds=False),
    coordinate_source=path,
    selection=[0, 1],
    ligand_deck=ligands,
)
for answer in query.proteins.ligand_site_links(output="both"):
    for row in answer.value or []:
        for copy in row["ligand_copies"]["matches"]:
            print(
                answer.binding["molecule_index"],
                row["molecule_ref"],
                copy["molecule_index"],
                copy["label_asym_id"],
                row["site_status"],
            )
            for assay in row["ligand_measurements"]:
                print(
                    assay["source"],
                    assay["type"],
                    assay["relation"],
                    assay["normalized"],
                    assay["document"],
                )
        for site in row["binding_sites"]:
            if site["kind"] == "instance" and site["ligand_copies"]["matches"]:
                print(
                    [
                        p["group_index"]
                        for p in site["contact_placements"]
                        if p["status"] == "placed"
                    ]
                )
```

In the archived model both records match **molecule 9**, BTS at label
asym ID J (author B 401). The two protein copies have different contacts.
Molecule 0 contributes groups 69 and 73, and molecule 1 contributes group 350.
Count an assay once when displaying it beside several protein copies.

For a compact view of the same query, use the [ligand table](#filter-the-ligand-table).

```python
for row in query.proteins.ligand_table(endpoint="IC50", presence="contact"):
    print(row["molecule_ref"], row["normalized"], row["contact_pairs"])
```

The two database records each appear once. `contact_pairs` gives
`0:9; 1:9` in this selection. Each pair names the protein and ligand
molecule indices in MolSysMT. Repeating a protein index leaves one pair
in first-seen order. `protein_indices` lists the selected protein copies
and `ligand_indices` lists verified chemical matches in the model. Only
`contact_pairs` requires a contact. For a Deck, pass `molecular_system`
and `ligand_deck` to `deck.proteins.ligand_table()`.

If you already have an enriched 1SUX Deck, you can use
`deck.proteins.ligand_site_links(molecular_system=molsys, ligand_deck=ligands)`.
After reopening the Deck from JSONL, pass `coordinate_source=path` again.

| Read | What a match establishes |
| --- | --- |
| `row["ligand_copies"]` on a tested form or a ChEMBL action in `ligand_effects` | `scope="chemical_form"` finds copies of that form in the model, even if the protein Card has no site record. |
| `site["ligand_copies"]` on a deposited contact instance | `scope="deposited_instance"` requires the exact component and label in the same entry revision and a source contact placed on this selected protein copy. |
| `row["site_status"]` and `row["binding_sites"]` | These describe the sites reported for that form. An aggregate site can supply positions without naming any one copy. |

Use `matches` for verified molecule indices. Inspect `status`, `reason` and
`rejected` when a check is incomplete. For example, `ccd_card_required`
means the supplied Cards lack an independently linked CCD record.
An empty match list leaves the presence of the compound unresolved.
The file hash, entry revision, Tile and molecular Card references accompany
each match. The detailed citations identify the corresponding outer rows.
Queries without a molecular system or without a ligand Deck omit this
comparison.

The three requested identifiers above leave the remaining records
unresolved. With the [full ligand Deck](#plan-a-ligand-deck-before-fetching-records),
the archived comparison covers 272 tested records. The only Kd belongs
to CHEMBL567076 (10.4 µM) and has no linked site in this reading.
The two records for BTS report IC50. A chemical match and a deposited
contact alone leave the mechanism of inhibition open.

### Build Cards for selected ligands

When the protein already holds the relevant ChEMBL and PDB records, request
only those records. The selection runs before the molecule lookups.

```python
chosen = sab.ligand_deck(card, ligand_refs=["pdb.ligand:BTS", "chembl:CHEMBL1161789"])
ligands = card.get(reported_ligands=True, ligand_deck=chosen, output="both")
bts = next(row for row in ligands.value if "pdb.ligand:BTS" in row["records"])
print(bts["site_status"], bts["reported_actions"])
```

This supplies identity links for selected ligands. The protein still reports
its other records. Use exact tested forms or their explicit parents, keeping
each record separate. The default structure filter still applies. Use
`structure_ligands="all"` to include other observed components. Unknown or
excluded references fail before lookup. See `chosen.meta["selection"]` for
the original protein pin and requested records.

For a BindingDB assay, select the monomer recorded in the measurement.
For example, the following query requests one monomer and a PDB component
on TcTIM. The two records share a standard InChIKey in the saved data.

```python
card = sab.get_card("P52270", bindingdb={}, ligand_sites=True)
chosen = sab.ligand_deck(
    card,
    ligand_refs=["bindingdb:50597989", "pdb.ligand:BTS"],
    structure_ligands="all",
)
print(chosen.meta["sources"], chosen.meta["unanchored"])
for compound in chosen.cards:
    print(compound.get(inchikey=True, output="both"))
```

Each explicit `bindingdb:<id>` requests a UniChem lookup by source
identifier. Repeated references share a request. `unichem=True` also
looks up any remaining full keys. Check the Deck metadata for
missing records, failed requests and ambiguous chemical assignments.
Without `ligand_refs`, the default Deck still uses ChEMBL parents
and eligible PDB components.

To select the exact tested forms from an enriched Card, read
`molecule_ref` from each measurement. This can involve many requests.

```python
measurements = card.proteins.ligand_measurements() or []
tested = sorted(
    {m["molecule_ref"] for m in measurements if m["source"] in {"ChEMBL", "BindingDB"}}
)
if tested:
    assayed = sab.ligand_deck(card, ligand_refs=tested)
```

Use `card.ligand_report()` to work with the protein's own identity links.
Add `bindingdb={}` to the protein request for another measurement source.
Inspect `coverage`, `identity_sources` and `excluded` before interpreting
a missing record.

| Question | Where to look |
| --- | --- |
| Which sites are annotated? | `annotated_sites` includes UniProt ligands, catalytic roles and optional InterPro family annotations. A generic substrate stays on its original annotation. |
| Which form was tested? | Each measurement keeps its exact `molecule_ref` and optional `parent_ref`. Parent grouping in the bioactivity summary can give a different count. |
| Where is a site reported? | `sites` holds PDBe-KB aggregates, `structures` holds RCSB instances, `annotations` holds exact ChEBI-linked annotations and `engagements` holds curated reports. `site_status` is `reported` for positions or `reported_unmapped` for a site without placed positions. |
| What if no site is linked? | `not_linked` means the search supplied sites but no link to this record. Other states include `not_queried`, `unavailable`, `partial`, `not_stated` and `conflicting_identity`. None establishes that a site is absent. |
| What does the action index cover? | Explicit ChEMBL action labels with support in the original activity. An IC50 or screen alone leaves the action unassigned. Check the variant, target and protocol in `assay_record`. |
| What does the endpoint index cover? | Quantified results. Kd is a dissociation constant, Ki an inhibition constant and IC50 an assay-dependent concentration. Keep the relation, range, uncertainty and units. Check `result_status` for unquantified records. |

In [1SUX](https://www.rcsb.org/structure/1SUX), BTS contacts Arg71 and
Phe75 on A and Tyr102 on B. The [original study](https://pubmed.ncbi.nlm.nih.gov/15321726/)
discusses inactivation at the dimer interface. ChEMBL activity 24815542
cites a [separate assay](https://pubmed.ncbi.nlm.nih.gov/35189560/)
reporting IC50 = 33 µM.

For methylbrevifolin carboxylate (CHEMBL567076), ChEMBL 37 records
Kd = 10.4 µM and IC50 = 6.5 µM in different assays. The
[publication](https://pubmed.ncbi.nlm.nih.gov/19733070/) describes a
docking model. The [entry check](#which-pdb-entries-were-checked) found
no matching nonpolymer component in the seven P52270 deposits.
The discussion of the articles here is a separate reading.
Sabueso does not mine the text automatically.

## What effects are reported for changes and ligands?

Request the properties of interest directly. The same names work as
shortcuts on `deck.proteins` for all protein Cards in a Deck.

```python
import sabueso as sab

card = sab.get_card("P52270", brenda=True, chembl={}, ligand_sites=True)
for role in card.proteins.inhibitors() or []:
    print(role["source"], role.get("name") or role.get("molecule_ref"))
    print(role["source_assertion_ids"])

human = sab.get_card("P60174")
for change in human.get(mutation_effects=True) or []:
    if 105 in (change["positions"] or []):
        print(change["annotation"]["substitution"])
        print(change["annotation"]["description"])
        print(change["support"])
```

The [human TIM record](https://www.uniprot.org/uniprotkb/P60174/entry)
describes both a lack of effect on activity and a temperature-dependent
effect involving the dimer. Read the complete feature. Its citations
apply to the annotation as a whole. `description_parts` separates clauses
for display. The report preserves experimental changes and natural
variants separately and leaves combined changes together.

To read only the regulatory statements, use
`card.get(activity_regulation=True, output="both")`,
`deck.proteins.activity_regulation()` or
`sab.get("uniprot_id:P52789", activity_regulation=True)`. Each item keeps
the original text, its molecule scope when supplied and the ECO references.
The report lists catalytic reactions separately in `catalytic_activity`.
A general regulatory comment can lack a specific reaction or compound link.

In the full report, `by_role` lists **declarations**, so two rows can refer to the same ligand.
Both `inhibitor` and `activator` retain their supporting assertion IDs.

| Source | How to inspect the context |
| --- | --- |
| ChEMBL | Find the `relationship_id` in an item's measurements. Check the tested form, assay, variant and document. Only a stated action supplies a role. |
| BRENDA | Read the matching `enzyme_id` and `role_id` in `enzyme_modulators`. Shared references and a missing compound name remain visible. |
| SABIO-RK | Use `entry_id` in `enzyme_kinetics`. Read the reaction participant at `participant_index` and the entry's parameters at `parameter_indices`. The indices start at zero. |

Inspect `conflicts` for differences between captured statements. A disputed
field can have `positions=None` while the original location remains
available in `annotation`.
Check `status` and `coverage` before interpreting empty lists. For
example, a source marked `not_queried` was outside this reading.
A reported site, an affinity or an IC50 alone never adds a role.
A role by itself leaves the magnitude and mechanism open.

## What was measured for a reported inhibitor or activator?

Ask for `ligand_effects` to read the experiment beside each explicit role.
For a quick lookup, use
`sab.get("P52270", ligand_effects=True, output="both")[0]`.
For repeated questions, keep the enriched Card and supply only the ligand
Cards needed to check chemical identity across sources.

```python
import sabueso as sab

card = sab.get_card("P52270").enrich(ligand_effects=True)
ligands = sab.ligand_deck(
    card,
    structure_ligands="all",
    ligand_refs=["pdb.ligand:BTS", "chembl:CHEMBL1161789"],
)
answer = card.get(ligand_effects=True, ligand_deck=ligands, output="both")
print(answer.status, answer.coverage)
for row in answer.value or []:
    print(row["role"], row["source"], row.get("name"), row["measurement_status"])
    if row.get("molecule_ref") == "chembl:CHEMBL1161789":
        print(row["assay"], row["conditions"], row.get("document"))
        for result in row["measurements"]:
            print(result["type"], result["relation"], result["value"])
        for site in row["binding_sites"]:
            print(site["source"], site["positions"])
```

The same reading is available through
`card.proteins.ligand_effects(ligand_deck=ligands)` and
`deck.proteins.ligand_effects(ligand_deck=ligands)`. A local reading
uses only the captured records. Each row keeps its own `role_assertion_id`.
Inspect `answer.sources` for the separate protein and ligand Card revisions.

In the TcTIM example, [ChEMBL activity 24815542](https://www.ebi.ac.uk/chembl/api/data/activity/24815542.json)
reports an IC50 of 33 µM in assay CHEMBL5138431. It describes the
assay conditions in text. The linked BTS record in PDBe-KB gives
positions 71, 75 and 102. With `site_scope="ligand_only"`, the records
refer to the same ligand. Whether those residues mediate the reported
inhibition remains open. An empty site list can mean that a chemical
link is missing. Check `site_status` and the sources queried.

| `effect_scope` | What supports the row |
| --- | --- |
| `assay_action` | ChEMBL declares an action on the tested form. The measurement belongs to that activity alone. Check the relation, upper bound, flags and the assay description. `assay_parameter_count` counts structured parameters when supplied. |
| `enzyme_role` | BRENDA supplies a role and any shared references. A name match cannot supply a measurement or site. |
| `reaction_participant` | SABIO-RK links a role to one participant in a particular construct and reaction. Only constants linked to that participant enter `measurements`. Concentration variables remain in `conditions`. |

SABIO-RK requires [explicit acquisition](direct_properties.md#ask-for-reported-effects-by-accession)
under its terms. If a measurement or site loses its support, check for
`unverified` or `partial` before using the surviving data. A linked assay
can lack a quantified result. Read its measurement status and text.
For other measurements of the same ligand, including BindingDB records,
request `ligand_measurements` separately. Use `binding_affinities` for
the Kd and Ki subset. An IC50 alone supplies neither constant.

## Which paper reports an effect at a deposited site?

Start with the deposits you want to inspect. `site_effects` reads one
row per ligand instance with a recorded contact. Each row gives the
primary publication of the deposit, the observed contacts and any
statements a curator has explicitly linked to the site.

```python
import sabueso as sab

card = sab.get_card("P52270", structures=["1TCD", "1SUX", "2OMA"])
answer = card.get(site_effects=True, output="both")
for site in answer.value or []:
    if site.get("ligand_ref") == "pdb.ligand:BTS":
        print(site["structure_ref"], site["asym_id"], site["positions"])
        print(site["publication_ref"], site["effect_status"], site["effects"])
```

For BTS this gives `pdb:1SUX`, label asym ID `J`, positions 71, 75 and
102 and [PubMed 15321726](https://pubmed.ncbi.nlm.nih.gov/15321726/).
In this paper the authors distinguish a molecule observed in the crystal
from their interpretation of binding during inactivation. The coordinates
alone cannot establish a mechanism or a functional stoichiometry. The
[IC50 assay](#what-was-measured-for-a-reported-inhibitor-or-activator)
comes from another publication.

Use `card.proteins.site_effects()` or `deck.proteins.site_effects()`
on previously captured Cards. These local getters do not search for
additional deposits or read article text. When a publication reference
is present you can explicitly request its bibliography with
`europepmc.get_article(site["publication_ref"])` from
[`sabueso.tools.db.europepmc`](literature_and_curation.md#explicit-article-bibliography-and-declared-terms-since-0-13-0).

To [read the native abstract](literature_and_curation.md#read-an-abstract-from-europe-pmc)
for a selected instance with a publication, use
`europepmc.get_abstract(site["publication_ref"])`. The citation alone
does not establish which instance or measurement the authors discuss.

- `answer.status` describes the site inventory. Inspect
  `answer.coverage[0]["deposits"]` for the coverage of individual
  entries. In this example RCSB reports no ligand neighbors for 1TCD.
  This says nothing about ligands in other entries.
- `effect_status="not_curated"` means that the Card has no reviewed
  statement attached to this instance. An explicit `no_effect` is a
  statement and must cite a passage.
- `effect_status="curated"` gives each recorded statement in `effects`,
  with the text, curator, publication and locator under `claim`.
  Preserve each statement's conditions. A site-level effect does not
  assign causality to each residue.
- `effect_status="unresolved"` signals unsupported context. If a stored
  claim loses its exact deposit, it remains in a separate row with
  `claim` and `reason`. Do not transfer it to a different capture by
  matching positions, title or compound name.

### Record a reviewed site effect

After reviewing the primary publication, use the following pattern
with your own reading. The call updates the current Card.

```python
def record_site_effect(card, *, effect, statement, curator, locator):
    return card.add_site_effect(
        pdb_id="1SUX",
        ligand_instance=("BTS", "J"),
        effect=effect,
        text=statement,
        publication="pubmed:15321726",
        curator=curator,
        locator=locator,
    )
```

Supply the CCD code and the case-sensitive **label asym ID** of the
ligand. The author chain of a protein cannot identify the ligand.
Choose `inhibition`, `inactivation`, `activation`, `conditional` or
`no_effect` only when the passage supports it. The caller is responsible
for that reading. Sabueso verifies the deposited instance, primary
citation and retained references. A [curation store](literature_and_curation.md#keep-curations-across-rebuilds)
can carry the statement to a rebuild. A change in the original deposit
requires review, even if the publication and positions still agree.

### Link a passage to a measurement or change

Start by checking the papers behind individual measurements. The two
TcTIM records below have the same PMID and IC50. They have distinct
`relationship_id` values. An exact match between chemical records still
leaves the site of action open.

```python
card = sab.get_card("P52270", structures=["1SUX"], chembl={}, bindingdb={})
ligands = sab.ligand_deck(
    card,
    ligand_refs=["pdb.ligand:BTS", "chembl:CHEMBL1161789", "bindingdb:50597989"],
)
for row in card.ligand_table(ligand_deck=ligands, site="linked"):
    print(row["relationship_id"], row["source"], row["pubmed"], row["normalized"])

review = card.get(site_effects=True, ligand_deck=ligands, output="both")
for site in review.value or []:
    if site.get("ligand_ref") == "pdb.ligand:BTS":
        print(site["publication_ref"], site["effect_status"], site["effects"])
```

The captured BTS case has no reviewed passage assigning either measurement
to the deposited site. To see a reviewed association on a Card, use
`card.enzyme_activity_table(category="site_effect", ligand_deck=ligands)`.
The table keeps `linked_value` separate from the assay's own `value` so a
citation never counts as another measurement. Use `claim_id` to find the
passage in the detailed reading.

Only record a link after reading a passage that explicitly ties the
selected observation to this ligand instance. The helper below leaves
the choice of paper, effect and exact record to the reader.

```python
def record_measurement_link(
    card, ligands, site, assay, *, effect, text, curator, locator
):
    return card.add_site_effect(
        pdb_id=site["structure_ref"].split(":", 1)[1],
        ligand_instance=(site["ligand_ref"].split(":", 1)[1], site["asym_id"]),
        measurement_ref=assay["relationship_id"],
        ligand_deck=ligands,
        publication="pubmed:" + assay["pubmed"],
        effect=effect,
        text=text,
        curator=curator,
        locator=locator,
    )
```

- For a measurement, select one original direct ChEMBL or BindingDB row.
  A ligand Deck must support both chemical records with a unique shared
  standard InChIKey. Use the paper's PMID or, for ChEMBL literature
  documents, the stated DOI. Older Cards without the original ChEMBL
  document identifiers need a fresh capture for this operation.
- For a mutation, pass `mutation_ref` with the single UniProt
  `source_assertion_ids` value from a row of `card.mutation_table()`.
  Supply a PMID cited for that feature. For a change alone, omit
  `measurement_ref` and `ligand_deck`. If you select both records, each
  must cite the same paper and the passage must relate them. Read
  `mutation_positions` separately from the contact `positions`.
- Reopen the same ligand Deck when reading a measurement link. In
  `site_effects`, each reviewed effect keeps its complete `claim` and the
  selected `measurement` or `mutation` when supplied. A missing Deck yields
  `ligand_deck_required`. If the source records or chemical support change,
  the unresolved passage stays separate for review. Check the answer's
  status before interpreting an empty list of effects.

## Compare two source-linked catalytic measurements

Read `card.get(catalytic_comparisons=True, output="both")` or
`deck.proteins.catalytic_comparisons()`. A shared paper, matching values
and identical conditions alone leave the comparison unassigned.
`no_explicit_pair` means the captured experiments have no curated link.

When a publication explicitly compares two retained SABIO-RK parameters,
a curator can record the comparison. The selectors below are illustrative
entry IDs and zero-based parameter indices. Replace them with the two
records, the source statement, its PubMed reference and exact locator.

```python
card.add_catalytic_comparison(
    reference_parameter=(reference_entry_id, 0),
    variant_parameter=(variant_entry_id, 0),
    text=statement,
    publication=publication_ref,
    curator=curator_name,
    locator=table_and_row,
)
```

Like other literature curation methods, this changes the current Card.
The getter verifies both original records again, checks the reported
reaction, construct composition, endpoint, units and conditions, and keeps
all three citations. The comparison applies to the whole construct.
A missing or altered source leaves the recorded claim unresolved.

The reader accepts turnover number (`kcat`), catalytic efficiency
(`kcat/Km`), maximum rate (`Vmax`) and specific enzyme activity
(`specific enz. activity`). It checks the physical dimension of each
measurement. The two records must also agree on the reported unit,
parameter name and parameter comment. Keep `conditions_scope` in view.
`sabio_rk_entry` means the conditions come from the whole database entry.
Check the article for the conditions that apply to an individual column.

### Example with human triosephosphate isomerase

[Orosz and colleagues, Table 1, page 3108](https://doi.org/10.1182/blood.V98.10.3106)
report specific activities of 8,000 and 2,400 U/mg for the recombinant
wild type and Phe240Leu variant. The [abstract](https://pubmed.ncbi.nlm.nih.gov/11698297/)
distinguishes the 30% relative activity of the isolated variant from
the activity in hemolysates. The comparison below concerns the isolated
proteins only. Review the [HITS terms](https://sabiork.h-its.org/ui/terms)
before requesting [SABIO-RK](https://doi.org/10.1093/nar/gkag1118).

```python
import sabueso as sab

human = sab.get_card("P60174", sabio_rk=True, terms="non_commercial")
experiments = human.proteins.kinetic_participants()
for item in experiments or []:
    if item["pubmed_id"] == "11698297":
        print(item["entry_id"], item["construct"], item["parameters"])
```

The reviewed entries were 26956 and 26957. Check the two original records
against the table and set `curator_name` to your own identifier before
recording this observation. Parameter 0 in each entry describes specific
activity. Parameter 1 describes catalytic efficiency.
Use the publication's own numbering for Phe240Leu. A matching protein
accession alone cannot project that name onto a sequence position.

```python
human.add_catalytic_comparison(
    reference_parameter=(26956, 0),
    variant_parameter=(26957, 0),
    text="Recombinant Phe240Leu TPI retained 30% of wild-type specific activity.",
    publication="pubmed:11698297",
    curator=curator_name,
    locator="Table 1, page 3108, wTPI and mTPI rows, specific activity column",
)
answer = human.get(catalytic_comparisons=True, output="both")
for pair in answer.value or []:
    if pair["status"] == "curated":
        print(pair["claim"]["text"])
        for side in ("reference", "variant"):
            print(side, pair[side]["parameter"]["start"])
```

The statement comes from the curator's reading of the paper. Sabueso
does not create a claim by dividing measurements or matching PubMed IDs.

### Which canonical position corresponds to the reported variant?

[ClinVar](https://www.ncbi.nlm.nih.gov/clinvar/RCV000013287/) lists
`F240L` as an alias for the allele named `p.Phe241Leu`. Its references
to `P60174#VAR_007541` and `rs121964847` agree with the natural variant
at position 241 of [human TIM in UniProt](https://www.uniprot.org/uniprotkb/P60174/entry).
Read the allele independently of the kinetic measurements.

```python
import sabueso as sab

card = sab.get_card("P60174", clinvar_records="VCV000012470.2")
for variant in card.proteins.variant_references() or []:
    print(variant["aliases"], variant.get("canonical_change"), variant["status"])
    # ['F240L'] F241L linked

answer = card.get(variant_references=True, output="both")
```

For the curated `human` Card above, keep both numbering systems on the
comparison and inspect the observations that support the correspondence.

```python
annotated = human.enrich(clinvar_records="VCV000012470.2")
for pair in annotated.proteins.catalytic_comparisons() or []:
    if pair["status"] == "curated":
        link = pair["variant_correspondence"]
        print(link["reported_change"], link.get("canonical_change"))
        print(link.get("observations"), link.get("expression_conflicts"))
```

The name and PubMed ID occur together in two observations of
`SCV000033534.4`. Each observation cites more than one paper. The
curator's table locator remains the source for the activity comparison.
The VCV also reports `P60174:p.Phe278Leu`. ClinVar flags this expression
as invalid on the linked record. Sabueso preserves it in
`expression_conflicts` and keeps transcript-specific names separate.
The correspondence applies to this allele only. An ambiguous alias,
insufficient support or a missing co-citation leaves the correspondence
`unresolved` while retaining the curated pair. With a molecular system,
check `placements` separately. A position on UniProt alone cannot identify
a group in a particular chain.

Select up to 20 distinct versioned VCV accessions per request. The
gene-wide `clinvar={}` option reads a separate summary. To inspect a single
XML record use `sabueso.tools.db.clinvar.get_variant_record("VCV000012470.2")`.
Credit ClinVar, National Library of Medicine. These records require
professional review for any clinical use.

## Which kinetic parameters were measured for each construct?

Review the [HITS terms](https://sabiork.h-its.org/ui/terms) before
requesting [SABIO-RK](https://doi.org/10.1093/nar/gkag1118). The source
is for internal non-commercial research and academic use. Cite SABIO-RK
and the original article.

```python
import sabueso as sab

card = sab.get_card("P52270", sabio_rk=True, terms="non_commercial")
answer = card.get(enzyme_kinetics=True, output="both")
print(answer.status)
for entry in answer.value or []:
    construct = entry["construct"]
    print(entry["entry_id"], entry["pubmed_id"], entry["reaction"]["equation"])
    print(construct["components"], construct["variant"], construct["description"])
    for parameter in entry["parameters"]:
        if parameter["role"] == "Constant":
            print(parameter["type"], parameter["species_key"], parameter["start"])
```

**Check the components even for a wild-type label.** The [P52270 search](https://sabiork.h-its.org/export-api/sabio/kinlaw-entry/json?q=UniprotID%3AP52270&pageSize=10)
includes three entries from [one study](https://pubmed.ncbi.nlm.nih.gov/12641463/).
Entry 3497 refers to a P52270 homodimer. Entry 3499 describes a mixed
complex containing P52270 and P04789. Both have the same wild-type
label. Entry 3500 describes a mutant construct with several changes.
The experiment measures the whole construct. The result leaves the
contribution of each substitution open.

`start`, `end` and `standard_deviation` are PyUnitWizard quantities
when reported with a recognized unit. The interval for a substrate
concentration can describe an experimental variable. Check `role`,
`type`, `species_key` and `conditions` before comparing entries.
`unquantified` means the parameter has no reported numbers.
`unit_unresolved` leaves the original values in the supporting record.
A Michaelis constant (Km) or a turnover number (kcat) alone cannot
establish a dissociation constant (Kd).

For a participant-specific reading, use the same enriched Card.

```python
for entry in card.proteins.kinetic_participants() or []:
    participants = entry["reaction"]["participants"]
    for p in entry["parameters"]:
        if p["participant_status"] == "linked":
            partner = participants[p["participant_index"]]
            print(
                entry["entry_id"],
                partner["name"],
                partner["role"],
                p["type"],
                p["start"],
            )
```

The original species reference must identify exactly one participant
of that entry by stoichiometry, name and role. Inspect `participant_status`
for an unstated key, an unsupported reference or record, an unmatched
key or an ambiguous match. The parameter remains on its experiment in
each case. Equal names across sources never join compounds here.

Use `deck.proteins.enzyme_kinetics()` on enriched Cards. For a direct
lookup, `sab.get("uniprot_id:P52270", enzyme_kinetics=True)[0]` requests
the same source. The direct lookup has no terms profile. For project
filtering, set `terms` when building the Card. The reader takes up to
100 entries per accession and marks a larger response as `partial`.
In `card.ligand_report()`, `enzyme_kinetics` retains these experiments
separately from compound activity and affinity indexes.

### Identify the participant behind a kinetic constant

Start with the [SABIO-RK experiments](#which-kinetic-parameters-were-measured-for-each-construct)
on the protein Card. The [HITS terms](https://sabiork.h-its.org/ui/terms)
also apply to the compound records. For internal non-commercial research,
the first read below gives the reported names, roles and constants without
looking up any compound structures.

```python
import sabueso as sab

card = sab.get_card("P52270", sabio_rk=True, terms="non_commercial")
for profile in card.proteins.ligand_profiles() or []:
    for participant in profile.get("kinetic_participants", []):
        print(participant["ligand_ref"], participant["name"], participant["role"])
        for result in participant["measurements"]:
            print(
                participant["entry_id"],
                participant["construct"]["composition"],
                result["type"],
                result["value"],
            )
```

In the TcTIM capture, [SABIO-RK](https://doi.org/10.1093/nar/gkag1118)
reports three Km observations on compound 27 in
[one study](https://pubmed.ncbi.nlm.nih.gov/12641463/). Inspect
`construct` and `conditions` before comparing them. The three entries
describe different constructs. Compound 28 appears as the product.
The unassigned turnover rates remain on the full experiments in
`card.proteins.kinetic_participants()`.

Use the [profile table](#filter-the-ligand-profile-table) to select the
substrate measurement before requesting any compound structures.

```python
for row in card.ligand_profile_table(
    ligand_ref="sabio_rk.compound:27",
    endpoint="Km",
    construct="Wildtype",
    composition="single_accession",
):
    print(row["entry_id"], row["value"], row["ph"], row["temperature"])
```

In this capture the selection gives entry 3497. Omitting `composition`
also admits the mixed complex in 3499. Entry 3500 carries the label
`Mutant`. Each assigned constant appears once. A participant without
one keeps a row with `result_status="no_linked_constant"` when the
endpoint filter is omitted.

To compare these participants with other ligand records, select the
IDs found above. Each selection requests the exact SABIO-RK compound.
Set `pubchem=True` to allow a second lookup by the single compound ID
that SABIO-RK cites when its own InChIKey is missing.

```python
refs = ["sabio_rk.compound:27", "sabio_rk.compound:28"]
ligands = sab.ligand_deck(card, ligand_refs=refs, pubchem=True)
answer = card.get(ligand_profiles=True, ligand_deck=ligands, output="both")
for profile in answer.value or []:
    print(profile["records"], profile["ligand_ref"], profile["identity"]["status"])
print(ligands.meta["unanchored"])
```

PubChem [CID 439168](https://pubchem.ncbi.nlm.nih.gov/compound/439168)
and [CID 668](https://pubchem.ncbi.nlm.nih.gov/compound/668)
each give the identical full standard InChI of their corresponding
participant in this example. The key comes from PubChem. A different
charge or stereochemical layer prevents the link. An unresolved participant
keeps its measurements under the original source ID. For an existing Deck
use `card.enrich_ligand_deck(ligands, ligand_refs=refs, pubchem=True)`.
This skips identities already verified on that Deck.

A reaction inhibitor can appear in both `ligand_effects` and
`kinetic_participants`. Count a parameter once by `entry_id` and
measurement `index`. These measurements keep their reaction context.
The `binding_affinities` section covers direct ChEMBL and BindingDB
assays. A matching molecule alone cannot locate the effect at a site.

## Which assembly sites does Q-BioLiP report?

For a **protein**, ask for `q_biolip_sites`. This reads all interactions
that [Q-BioLiP](https://yanglab.qd.sdu.edu.cn/Q-BioLiP/Search/) links
to assemblies with this single accession. Filter on `relevant` to see
the provider's selection while keeping the other observations available.

```python
import sabueso as sab

card = sab.get_card("P52270", q_biolip=True)
answer = card.get(q_biolip_sites=True, output="both")
print(answer.status)
for site in answer.value or []:
    if site["relevant"]:
        ligand = site["ligand"]
        print(
            site["pdb_id"],
            site["assembly_id"],
            site["site_id"],
            ligand["label"],
            ligand["chain"],
            ligand["number"],
        )
```

In the December 2026 P52270 capture, 4 of 27 interactions carry this
flag. HEX occurs three times in 1CI1, at B261, B262 and B263. BTS
occurs in 1SUX at B401, assembly 1, site BS06. Its `pdb_residues`
list contains Arg71 in A and Tyr102 in B. Keep the separate
`provider_residues` list on its own axis. Both lists describe a
source-defined site. Canonical positions require a verified mapping.

Use `deck.proteins.q_biolip_sites()` on enriched Cards or
`sab.get("uniprot_id:P52270", q_biolip_sites=True)[0]` for a direct
lookup. `sab.get("1TCD", q_biolip_sites=True)` repeats the protein's
answer for each protein copy. To restrict the question to **one PDB
entry**, use the source reader.

```python
from sabueso.tools.db import q_biolip

entry = q_biolip.get_sites("pdb_id:1SUX")
for site in entry["sites"]:
    print(site["record_id"], site["ligand"]["pdb_locator"], site["relevant"])
    original = entry["record"][site["row_index"]]
```

The 1TCD entry itself has one protein-only record and zero interactions
in this capture. The 1SUX entry has BTS and seven sulfate instances.
When a result names several protein accessions, the source reader
retains it. Protein answers mark coverage as `partial` if any
interaction could not be assigned to one accession.

In `card.ligand_report()`, look under each compound's `q_biolip_sites`.
Polymer ligands appear separately in `q_biolip_polymer_sites`.
`affinity_sources` identifies populated reference columns. Original
values are available in the cited rows. A relevance flag or an affinity
cross-reference alone cannot establish a measured affinity, activation
or inhibition.

## Which ligand instances and residues does ROAD report?

Use `road_sites` to ask about a protein's sites in the
[ROAD nonredundant table](https://github.com/WeiVen-Tee/ROAD-database/tree/7b22ebc2abc6b7cf2fbeea1a1a17f1178deca9d8/ROAD_DATA).
The first online request downloads a 14.5 MB CSV. Sabueso checks its
SHA-256 and selects an exact UniProt accession locally.

```python
import sabueso as sab

sites = sab.get("uniprot_id:P52270", road_sites=True)[0]
for site in sites or []:
    print(site["site_id"], site["site_category"], site["minimum_distance"])
    print(site["binding_residues"], site["functional_residues"])
```

To retain the rows and their sources, choose the enrichment when
building the Card. The following report also reads BRENDA roles and
PDBe-KB sites.

```python
card = sab.get_card("P52270", road=True, brenda=True, ligand_sites=True)
answer = card.get(road_sites=True, output="both")
print(answer.status, answer.sources)
report = card.ligand_report()
for item in report["items"]:
    for site in item["road_sites"]:
        print(item["records"], site["ligand"], site["source_assertion_ids"])
```

On a Deck of enriched Cards use `deck.proteins.road_sites()`. Asking
`sab.get("1TCD", road_sites=True)` looks up the proteins in 1TCD.
Their sites can come from other entries. Inspect `pdb_id` before
comparing a site to the coordinates you have open.

For TcTIM, `1SUX_B401BTS` identifies BTS on chain B at residue 401.
ROAD includes A71, A75 and B102 in the binding site. Its functional
residues are A96, A168, B96 and B168. The [ROAD method](https://doi.org/10.1002/pro.70845)
uses a 4.5 Å neighborhood around the ligand for site membership.
The shortest heavy-atom distance **between the two residue sets** is
6.62 Å, above ROAD's 5 Å threshold for the label `allosteric`.
This geometric label alone establishes neither inhibition nor affinity.
The definition and distance quantities are available on the returned site.

These residue numbers belong to the source PDB axes. Chain suffixes and
insertion codes matter. The table supplies no explicit assembly ID.
`sequence_mapping="not_projected"` leaves UniProt and molecular-system
positions open. A ROAD-only site gives `reported_unmapped` in the report.
An empty list means the pinned nonredundant table has no exact match.

## Which inhibitors or activators does BRENDA report?

Ask for the roles directly or retain them on a protein Card. Both routes
use the [public BRENDA graph](https://sparql.dsmz.de/brenda) and require
an exact UniProt accession. There is no database download or local index
to set up for this query.

```python
import sabueso as sab

roles = sab.get("uniprot_id:P52270", enzyme_modulators=True)[0]

card = sab.get_card("P52270", brenda=True)
answer = card.get(enzyme_modulators=True, output="both")
print(answer.status)
for role in answer.value or []:
    print(
        role["effect"],
        role["compound_id"],
        role["compound_name"],
        role["shared_references"],
    )
```

The P52270 control has four `inhibits` records. For compound 80996 (BTS),
the enzyme and inhibitor records both link to BRENDA reference 662625
([PMID 15321726](https://pubmed.ncbi.nlm.nih.gov/15321726/)). Each
`shared_references` entry is a lead for reading the paper. The graph
does not say which experiment supports a particular effect. A missing
label or the placeholder `more` gives `compound_name=None`. The original
label remains available through the item's source assertion.

Use `deck.proteins.enzyme_modulators()` on enriched Cards. Card and Deck
getters read retained data. With `brenda=True`, `card.ligand_report()`
includes a separate `enzyme_modulators` list with source assertion IDs.
Names alone cannot link a role to a tested chemical form, binding site
or affinity. The `by_action` index still covers explicit ChEMBL actions.
Inspect coverage before interpreting an empty list. The query keeps up
to 1,000 graph solutions, with a truncation flag if more are returned.
Several solutions can describe one role.

### Check the chemical identity of a BRENDA role

Use the compound ID from `enzyme_modulators`. The structure lookup
is optional and runs only for explicitly selected compounds. You can
include them in the initial Deck alongside eligible CCD components
and tested forms, or [add them later](#read-one-profile-per-ligand).

```python
card = sab.get_card("P52270", brenda=True, structures=["1SUX"])
chosen = sab.ligand_deck(card, ligand_refs=["pdb.ligand:BTS", "brenda.compound:80996"])
print(chosen.meta["sources"], chosen.meta["unanchored"])
for molecule in chosen.cards:
    print(molecule.get(inchikey=True, output="both"))
```

For a source-only query, use `from sabueso.tools.db import brenda`
and `brenda.get_compound("80996")`. Inspect
`response["record"]["results"]["bindings"]` on the returned response.
One query retrieves up to 100 structure and descriptor bindings plus a
row to detect truncation. A chemical link requires a complete answer,
one structure and one consistent pair of standard InChI and InChIKey
descriptors. Sabueso reads both from the source.

In the TcTIM capture, BRENDA compounds 107236, 1690 and 64951 link to
2, 18 and 2 structures respectively. Some of these lack descriptors.
Their roles stay visible under their native IDs. When requested, the
unresolved records and reasons appear in `chosen.meta["unanchored"]`
or in the supplement's operation parameters. An empty response and a
failed request have distinct statuses in `sources`.

## Read measured bioactivities

Measured bioactivities come from ChEMBL, BindingDB and PubChem BioAssay, and from papers
a curator reads ({doc}`literature_and_curation`).

ChEMBL activity records of a resolved protein become `has_bioactivity` relationships from
the protein to each tested molecule. Each source activity record is one relationship. It keeps
the measured value, the assay (including how ChEMBL assigned it to the target) and the
document it comes from:

```python
import sabueso

card, resolution = sabueso.resolve_protein_card("P52270", chembl={})
# Outcome: added / not_found / error, with the ChEMBL release and any truncation.
print(card.quality["enrichments"])

view = card.bioactivities()
for item in view["items"][:5]:
    print(item["molecule_ref"], item["class"], item["best_pchembl"], item["classes"])
print(view["documents"])  # included source records per document: source bias is visible
print(view["excluded"])  # e.g. assays assigned to the target by homology
print(view["classification"])  # rule bioactivity_class@4 and its thresholds
```

The classes (`active`, `weak`, `inactive`, `inconclusive`, `not_determined`,
`unclassified`) are derived by Sabueso from explicit thresholds. ChEMBL does not state
them. The thresholds are quantities: pass, for example,
`thresholds={"active_max": puw.quantity(1, "uM")}` or `thresholds={"active_max": "1 uM"}`
to change them (`active_max`, `weak_max`, `single_point_min`). A bare number is refused,
because its unit would be a guess. Pass `include_indirect=True` to include measurements
that ChEMBL assigned by homology.

Each measurement keeps ChEMBL's value and unit as stated (`value`, `units`). It also
carries `normalized`, a quantity in nanomolar (or percent), or None when ChEMBL's unit
cannot be normalized. Under the original @3 policy, an interpreted single-point
test concentration is returned as a quantity (`test_concentration`). The current
default policy leaves that interpretation uncomputed.

Two consistency checks add flags to a measurement. Both rules are listed in
`view["checks"]`:

- `pchembl_inconsistent`: ChEMBL's pChEMBL does not match -log10 of the normalized molar
  potency, to within 0.01. That is one unit of its second decimal; ChEMBL does not round
  half up.
- `scale_discrepancy:<orders>:<activity_id>`: another measurement of the same molecule,
  of the same type and with relation `=`, differs by exactly 3 or 6 orders of magnitude.
  This is the signature of a unit slip.

Neither check corrects a value; they point at the measurements to look at.

## Conservative interpretation (development default)

The default `bioactivity_class@4` policy requires every value permitted by a
measurement's relation or closed range to occupy the same configured band.
For example, with default thresholds, `IC50 >= 100 uM` is inconclusive because
100 µM is weak while larger values can be inactive. `IC50 > 100 uM` is inactive.
An upper bound inside the weak band is also inconclusive: it permits active values.
These classes describe concentration bands, not efficacy or selectivity.

```python
conservative = card.bioactivities()
for item in conservative["items"][:5]:
    for measurement in item["measurements"]:
        print(measurement["class"], measurement["interpretation"])
```

Single-point inhibition remains inconclusive under this policy. Its original
percentage, relation and assay support stay available; no potency bound or
compound concentration is inferred from assay prose. `test_concentration_state`
is `not_interpreted`, which does not mean the source lacks a stated concentration.
Uninterpreted uncertainty and approximate qualifiers also remain inconclusive.

Use the same `classification_rule` when calling `explain_bioactivity` for that
result. Omission uses @4; explicit `classification_rule="bioactivity_class@3"`
replays the original interpretation, including the known censoring and dose-role limitations in
[issue #184](https://github.com/uibcdf/sabueso/issues/184) and
[issue #185](https://github.com/uibcdf/sabueso/issues/185). Selecting @4 does not
change the original stored Card. Current ligand views/explanations share @4, and
new packets use mapping @18. Stored packets keep their original mapping and
interpretation; loading them does not recompute classes. `single_point_min` is
explicitly unused by @4. Independent scientific/researcher review and remaining
rich exploration integration are still in progress.

## Are these independent results?

A number repeated in two databases may describe one measurement or two
different experiments. The default `measurement_identity@2` joins a declared
copy to its original only when the retained link resolves unambiguously.
A shared publication and matching values can suggest a correspondence.
They do not establish a common origin or independent confirmation.

For a populated protein Card, inspect the possible matches and their support.

```python
view = card.bioactivities()
identity = view["measurement_identity"]
print(identity["counting"]["interpretation"])
print(identity["comparison_scope"]["interpretation"])
for pair in identity["possible_correspondences"][:3]:
    print(pair["interpretation"], pair["context"])
    support = card.explain_measurement(pair["records"][0])
    print(support["diagnostics"]["possible_correspondences"])
```

Each item's `measurement_count` counts groups included for that molecule.
A group can span multiple items. Adding their counts can count the same
group twice. The number of independent experiments remains unknown.

A group containing only copies has no original to supply a summary class.
Its class is `inconclusive` even when the individual record has a value
and a concentration band. A molecule with other groups can still have a
supported class. To inspect the distinction, include all retained records.

```python
wide = card.bioactivities(include_indirect=True)
for item in wide["items"]:
    if all(row["copy"] for row in item["measurements"]):
        why = card.explain_bioactivity(item["molecule_ref"], include_indirect=True)
        print(item["molecule_ref"], item["class"])
        for group in why["groups"]:
            print(group["basis"], group["voters"])
        for row in item["measurements"]:
            print(row["value"], row["units"], row["relation"], row["class"])
```

An ambiguous assay link stays unresolved even if a rounded number matches
one candidate. Inspect `identity["unresolved_copies"]` and `identity["ambiguous"]`
before interpreting missing context. Sabueso does not compare full protocols.

For the earlier grouping and copy-only fallback, use
`measurement_rule="measurement_identity@1"`. Pass the same rule to
`explain_measurement`, `explain_bioactivity`, `ligands`, `explain_ligand`,
`compare_ligands` and applicable tables. The concentration bands
(`classification_rule`) and direct-target filter are separate choices.

## Does a copied result belong in the direct-target answer?

New development queries use `bioactivity_target_scope@2`. A declared copy
needs a unique original with a direct assignment to this protein. An explicit
assignment on the copy must agree with it. A matching number or publication
cannot establish this link.

Inspect `excluded` to distinguish a disagreement
(`copy_and_original_assignments_differ`) from an unresolved original
(`original_not_resolved`). A missing original on the Card leaves the
target uncertain. Neither reason implies inactivity.

```python
direct = card.bioactivities()
for excluded in direct["excluded"][:5]:
    decision = excluded["target_scope"]
    print(excluded["activity_id"], decision["reason"], decision["interpretation"])
    print(decision["originals"])  # exact original records, assignments and support
    why = card.explain_bioactivity(excluded["summary_molecule_ref"])
    print(why["status"], why["records"])

# A deliberate broader answer includes all retained rows, with the same diagnostics.
all_retained = card.bioactivities(include_indirect=True)

# Reproduce both the original per-record filter and the original grouping.
legacy = card.bioactivities(
    target_scope_rule="bioactivity_target_scope@1",
    measurement_rule="measurement_identity@1",
)
```

A known item with no admitted records has explanation status `outside_scope`;
it is still on the Card. If that molecule also has admitted records, the explanation
describes the included summary and retains the excluded decisions. Neither answer
changes the raw mapped assignment or source measurement. Direct scope here means
retained source/mapping context, not independently validated experimental binding.
Different subjects or assignments remain explicit disagreements; missing original
context remains unknown. Equal numbers or publication references supply no target
identity.

Pass the same `target_scope_rule` to `ligands`, `explain_ligand`, `compare_ligands`
and activity/ligand tables. It can be combined with either `measurement_rule`.
`explain_measurement` inspects retained identity independently of this filter.
Activity exploration records the effective options in `view.context["options"]`.
On reopening, the saved activity root supplies its target scope and grouping. An
explicit request for a policy that was never saved returns `not_saved`.
For a session with several policies, pass the original options to select
the exact result. Packet mappings through @16 keep the original filter.
Mappings through @17 keep the earlier grouping.

## Explain a stored measurement or class (since 0.13.0)

Use an item key or measurement group from the view being explained:

```python
item = view["items"][0]
group = item["measurements"][0]["group"]
measurement_support = card.explain_measurement(group)
class_support = card.explain_bioactivity(item["molecule_ref"])
# Pass the same include_indirect/thresholds options if the view used custom ones.
print(measurement_support["joins"], measurement_support["diagnostics"])
print(class_support["groups"])  # actual voters and each group's class
```

These read-only explanations carry named rules and exact pinned relationship and
SourceAssertion references, retaining original source versions. Group joins expose
publication/molecule keys, coarser precision as quantities and declared-copy selectors.
Each group lists its original voters. Missing voters or disagreement within
a group makes that group inconclusive. Discordance across groups remains
visible beside the strongest class.

Whole-card candidate/glossary inputs are separate context. Stored identity metadata
has locators into the pinned card, without invented assertion membership. Missing
source support is `partial`; an unknown native key is `not_on_card`, never inactive.
Load an original card pin from `KnowledgeStore` to explain that version. The readers
fetch no source, change no card and add no execution credit. They explain measured
molecule items; ligand deck crossings and binding-site classes remain separate work.

Clients: `sabueso.tools.db.chembl.OnlineChEMBLClient` and `FixtureChEMBLClient`.

## Ligand decks

Each measured molecule, and each ligand that a structure of the protein was determined
to study, becomes a SmallMoleculeCard anchored at its standard InChIKey. When a structure ligand and
a measured molecule have the same InChIKey, they share one card:

```python
card, _ = sabueso.resolve_protein_card("P52270", structures=["1SUX"], chembl={})
deck = sabueso.ligand_deck(card)
print(deck.meta["sources"], deck.meta["notes"])

for item in card.ligands(deck)["items"][:5]:
    # label: the name, else the ChEMBL id, else the PDB code (label_source says which)
    print(item["label"], item["bioactivity"], item["structures_of_interest"])

# Two proteins side by side, e.g. a parasite enzyme and its human counterpart.
other, _ = sabueso.resolve_protein_card("P60174", chembl={})
comparison = card.compare_ligands(deck, other, sabueso.ligand_deck(other))
print(len(comparison["shared"]), comparison["shared"][0])
```

By default, the deck keeps only the structure ligands that the PDB declares subject of
investigation: declared by the depositor, or assigned by RCSB for older entries. The
others, mostly crystallisation additives and ions, are listed in
`deck.meta["excluded_structure_ligands"]`. Being left out does not mean irrelevant; a
catalytic metal may not be flagged. Pass `structure_ligands="all"` to keep every ligand. Resolve a single molecule with
`sabueso.resolve_molecule_card("pdb.ligand:BTS")` (or `chembl:<id>`, `inchikey:<key>`).

The 0.16.0 ligand crossing groups flags with `ligand_investigation_flag@1`.
`structures_of_interest` lists structures with a supported positive declaration
for the molecule's explicitly linked PDB components. `investigation_flags`
keeps conflicting negatives, unresolved inputs and exact source locations.
The [site comparison](sites_and_interfaces.md#ligand-binding-sites-pdbe-kb)
describes the rule and the explicit instance-score option.

The readers released in 0.13.0 explain that crossing and a stored site:

```python
item = card.ligands(deck)["items"][0]
support = card.explain_ligand(item["molecule_ref"], deck)
for explained in support["items"]:
    print(explained["identity"], explained["bioactivities"], explained["sites"])
sites = card.ligand_sites()["items"]
if sites:  # When the card also holds ligand-site statements.
    site_support = card.explain_ligand_site(sites[0]["relationship_id"])
```

Protein and molecule support keep distinct pins, original source versions and
actual identity, class and name choices. Deck membership and its snapshot describe
the supplied deck; load the original saved deck separately for historical reads.
Duplicate members are retained as multiple partial items. Since 0.13.0,
`bioactivity.measurements` counts distinct included measurement groups across all
matched molecule records; `bioactivity.records` counts included source records.
An original and its declared copy are one group and two records, even when they
appear in separate matched molecule items. Counts do not imply independent
experimental confirmation. The named default is `ligand_measurement_count@2` (#118).

Release 0.12.0 counts source records in `bioactivity.measurements`. To reproduce
that numeric policy in development, pass
`counting_rule="ligand_measurement_count@1"` to `ligands`, `compare_ligands` or
`explain_ligand`. Both policies retain the new `records` field and
`measurement_counting` metadata. With the default investigation rule the
explanation is `ligand_deck_explanation@6`. It lists exact counted group and
record IDs beside the pinned source support.
Load historical card/deck pins separately; the count policy is explicit and changes
no stored card, measurement grouping, class voters or attribution.

Site support retains selected annotated fields, alternatives/conflicts and stored
structure instances. No annotated overlap is not external absence or proof of
binding elsewhere. Missing instance data keeps `spans_chains=None`; relevance
statements from different sources remain separate. These readers fetch nothing,
change no cards/decks and add no execution credit.


## A second source: BindingDB

`sabueso.resolve(..., chembl={}, bindingdb={})` adds BindingDB's affinities for the
protein. Compare their reported values and publications with ChEMBL using
`view["measurement_identity"]["possible_correspondences"]`. A numeric match
alone leaves the groups separate. Each item lists `measurement_count`,
`record_count` and `sources`. Every record keeps its source context and `group`.

- The earlier `measurement_identity@1` can join statements that share
  a publication, anchored molecule, type, relation and value at the coarser
  stated precision. This can change group counts on the same Card.
- Up to 5000 records are asked by default, ordered by monomer id, type and value
  (`bindingdb_record_order@1`), and a cut is reported. `bindingdb={"limit": n}` asks
  for another number. Each kept monomer needs one UniChem lookup for its identity.

To read one tested form on EGFR, apply both filters before the limit.

```python
selection = {"ligand_ref": "bindingdb:50029668", "endpoint": "IC50"}
card = sab.get_card("P00533", bindingdb=selection)
rows = card.ligand_table(endpoint="IC50")
print(card.quality["enrichments"][-1])
```

The REST request still retrieves the target response. The selection
limits the records mapped and the identity lookups. `total_count`
describes the target, `matched_count` the selected records before the
limit, and `selection_truncated` any cut within that selection.
`truncated` still marks incomplete coverage of the target. The
archived example has 285 selected entries and 270 distinct relationships.
Use `sabueso.tools.db.bindingdb.get_affinities("P00533", **selection)`
to retain the source rows including repetitions.

## A third source: PubChem BioAssay

`sabueso.resolve(..., pubchem_bioassay=True)` (or `{"limit": n}`) adds the results
PubChem states for the protein, all fetched in one request. Up to 5000 rows are kept by
default: confirmatory rows with a value first, then other rows with a value, then rows
without one (`pubchem_row_order@1`), and a cut is reported. Most are copies of ChEMBL or BindingDB data, and PubChem says so: each
assay names its depositor and the depositor's assay id.

- A resolved `copy_of` links a copy to the original. The original supplies the
  summary vote. A missing comparison sign on a copy cannot turn a strict
  lower bound on the original into an equality.
- A copy whose original the card lacks leads to it: the ChEMBL assay it names is
  fetched from ChEMBL. This recovers measurements a truncated or target-based query
  missed.
- `card.explain_bioactivity(item_key)["measurement_identity"]["unresolved_copies"]`
  retains the pointers that could not be resolved on the stored Card. A
  missing local match leaves the external source's coverage unknown.
  Raw `copy_of` remains in pinned relationship support.
