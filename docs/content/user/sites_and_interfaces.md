# Sites and interfaces

Start with [local groups and their annotations](protein_questions.md#which-local-protein-groups-have-reported-observations)
to read both copies of a protein or review a PISA interface with EPPIC.

Where ligands bind and where chains meet, as the sources state it: PDBe-KB from the
protein's structures, UniProt and InterPro from its sequence, and RCSB from each
structure's assemblies. Sabueso does not compute contacts from coordinates; that is
modelling.

## Which sites, ligands and changes are reported for a protein?

For a [table of site observations](bioactivities.md#filter-the-site-table),
use `card.site_table()` or `deck.proteins.site_table()`. For the catalytic
annotations alone, select `site="active"`. For the full source records
read `card.get(reported_sites=True, output="both")`.

For one row per chemical identity or unresolved record, see the
[ligand and activity report](bioactivities.md#which-ligands-have-a-reported-site-activity-or-affinity).

Start with the protein's annotations. Ask explicitly for PDBe-KB ligand
sites if you also want ligands observed in deposited structures.

```python
import sabueso as sab

card = sab.get_card("P52270", ligand_sites=True)
facts = card.get(
    annotated_binding_sites=True,
    annotated_active_sites=True,
    sequence_changes=True,
    catalytic_activity=True,
    output="both",
)
for key in ("annotated_binding_sites", "annotated_active_sites", "sequence_changes"):
    answer = facts[key]
    print(key, answer.status)
    for item in answer.value or []:
        annotation = item["annotation"]
        print(
            item["positions"], annotation.get("ligand"), annotation.get("description")
        )
print(facts["catalytic_activity"].value)
for site in card.ligand_sites()["items"]:
    print(site["ligand_ref"], site["positions"], site["site_class"])
```

In the retained [P52270 record](https://www.uniprot.org/uniprotkb/P52270/entry),
UniProt names the ligand at positions 12 and 14 as “substrate”. It assigns
His96 the role of electrophile and Glu168 the role of proton acceptor.
These are canonical positions. A catalytic annotation alone leaves the
full extent of the pocket unspecified. The PDBe-KB capture includes BTS at
71, 75 and 102 and sulfate at several positions including 14. These
observations span deposits and describe contacts. To establish inhibition or
activation, look for an explicit functional statement or an assay measuring
the reaction of interest.

`sequence_changes` retains the original descriptions of variants and
experimental mutagenesis. Use `item["kind"]` to distinguish them, and
`answer.sources` with `item_indices` for the supporting records. A
`not_stated` result for TcTIM only describes the consulted annotations.
There is no automatic classification of the effect on enzyme activity.
Use the [mutation table](bioactivities.md#filter-the-mutation-table) to
select reported changes by overlapping site or by a mention of activity.

## Ligand binding sites (PDBe-KB)

PDBe-KB states, for each ligand seen in a protein's structures, the residues it contacts,
in UniProt numbering. Sabueso records them as `has_ligand_site` relationships and puts
them next to the sites UniProt annotates:

```python
import sabueso

card, _ = sabueso.resolve_protein_card(
    "P52270", structures=["1SUX"], ligand_sites=True, family_sites=True
)
view = card.ligand_sites()

# UniProt active and binding sites (with ECO codes) and InterPro family sites
for site in view["annotated_sites"]:
    print(site["kind"], site["source"], site["description"], site["positions"])

for item in view["items"]:
    print(
        item["ligand_ref"], item["positions"], item["site_class"], item["spans_chains"]
    )
print(view["classification"])  # rule annotated_site_overlap@3
```

- `family_sites=True` adds the sites InterPro member databases place on the protein's
  own sequence (e.g. CDD catalytic triad, substrate binding site, dimer interface).
- `site_class` is derived by Sabueso: an exact residue match against the annotated sites,
  and each overlap names the annotation and its source. `no_annotated_overlap` does not
  mean the ligand binds elsewhere; proximity over coordinates is not computed (see
  uibcdf/sabueso#30).
- Comparison first checks the canonical sequence, original source support and exact
  coordinate scope (`ligand_site_coordinate_scope@1`). Unknown, foreign, uncertain,
  conflicting or unsupported coordinates stay visible in `recorded_annotation`,
  `recorded_residues` and the corresponding `scope` / `comparison` reason.
  `comparison_not_computed` is not a negative overlap. A positive can be `partial`
  when other annotations could not be compared; a negative requires every retained
  annotation to be comparable. Unstated sequence revisions remain explicit and do
  not establish revision agreement. This compares source-declared numbering, not
  atomic contacts or proximity. `no_annotated_sites` only describes this Card.
- `spans_chains` says whether one ligand instance contacts more than one chain. It is
  read from RCSB per-instance contacts of the structures the card holds, and it is `None`
  when none are available. PDBe-KB aggregates ligand copies, so its chains cannot answer
  this.
- `is_solvent` and `significance` are PDBe-KB's own descriptors. The PDB flag
  `subject_of_investigation` is shown next to them; neither overrides the other.

Clients: `sabueso.tools.db.pdbe_kb.OnlinePDBeKBClient` and `FixturePDBeKBClient`.
PDBe-KB data is CC BY 4.0; cite the PDBe-KB consortium paper.

In 0.16.0, `ligand_investigation_flag@1` groups retained entity declarations
independently of order. A supported positive yields `True`. `False` requires
all retained declarations to be explicitly negative and supported. Other
retained groups are unknown. `investigation_flags` gives the original sources,
conflicts and unknown inputs. Select `investigation_flag_rule="ligand_investigation_flag@2"`
to inspect retained RCSB validation scores per instance. An explicit `None`
selects the legacy projection from 0.15.0. Saved readings replay the original
rule. [Sabueso #125](https://git.uibcdf.org/MolI/sabueso/issues/125)

## Read a supplied Foldseek interface result

The [Foldseek catalogue](https://search.foldseek.com/api/databases) lists
the available databases. Sabueso only requests that public catalogue.
Use a saved web response you are authorized to read. The original JSON
can contain query sequences and coordinates. Keep it in authorized storage.

```python
from pathlib import Path
from sabueso.tools.db import foldseek

catalog = foldseek.get_interface_databases()
for db in catalog["databases"]:
    print(db["path"], db.get("version"), db["available"], db["clustered"])

# Supply the database snapshot corresponding to the saved search.
report = foldseek.get_interface_results(
    Path("interface-result.json").read_bytes(),
    query_ref="my-study:interface-1",
    catalog=catalog,
)
for group in report["results"]:
    for hit in group["alignments"]:
        print(hit["assignment_id"], hit["target_link"])
        print(hit["query"]["interface_tm_score"], hit["target"]["interface_tm_score"])
```

The caller declares the query reference and the catalogue snapshot.
A fresh catalogue can differ from the one used in a past search. Save
the entire catalogue envelope for later readings. Use
`foldseek.FixtureFoldseekClient(catalog_bytes)` to read local catalogue
bytes, or record and replay the GET with a RetrievalArchive. Both functions
accept `expected_sha256` for the original payload. Keep the result bytes,
`report["reading_sha256"]` and both input identities together.
`receipt["text"].encode("utf-8")` recovers the original bytes of either
successful reading.

Use the web JSON from `/result/{ticket}/{entry}` with type
`interfacesearch`. The separate interface download returns a CIF.
Local command-line output has a different format. The web mapping has
been tested with synthetic JSON based on the public server code.
A permitted original web search result is still needed for confirmation.

An alignment keeps its native labels and axes. The two TM-scores use
different normalizations. Rank, coverage and interface LDDT stay unknown
unless explicitly supplied. Inspect `record` for the original values.
An empty `alignments` array can mean `no_matches` in one returned
database. A missing array or an unfinished answer yields `incomplete`.
A service failure raises a connector error. A clustered search cannot
establish exhaustive coverage.

A recognizable target label can name a deposition, an assembly or a
versioned prediction. The label alone leaves symmetry copies unresolved.
For example, a hit on 5ZFX needs an assembly label to distinguish the two
assemblies. A chain A label on 1TPD cannot identify which occurrence
participates. Similarity alone establishes neither biological identity
nor recurrence of an interface.

## Oligomer and interfaces

### Read the reported state, assemblies and interfaces

```python
import sabueso as sab

card, _ = sab.resolve_protein_card("P52270", structures=["1TCD"], interfaces=True)
known = card.get(
    oligomeric_state=True, biological_assemblies=True, interfaces=True, output="both"
)

indices, by_copy = sab.get(
    "pdb_id:1TCD",
    selection='molecule_type == "protein"',
    oligomeric_state=True,
    biological_assemblies=True,
    interfaces=True,
    return_indices=True,
    output="both",
)
```

`oligomeric_state` keeps each original protein subunit statement. A recognized
standalone term such as `Homodimer` supplies the normalized state, subunit count
and composition through `literal_oligomeric_state@1`. Qualified or unfamiliar
text remains readable with the normalized fields unset. An unqualified
`Dimer` supplies a count of two and leaves composition unspecified.
`deck.proteins.oligomeric_state()`, `.biological_assemblies()` and
`.interfaces()` offer the same captured properties.

The Card returns its captured PDB assembly declarations and PDBe-KB's
partner-specific residue records. A direct PDB lookup verifies each molecule's
original label asym ID for the assembly list, and keeps PDBe-KB residues linked
to that entry. An independent native system requires a verified original
coordinate source to identify a deposited assembly. A bare UniProt accession
can read the protein state and partner residues. The assembly lookup remains
unqueried until a specific PDB context is supplied.

### Which statements share a source or a rule?

Use a literal field path on the captured Card. This call needs no network.
The same method works for other fields such as `annotations.catalytic_activity`.

```python
report = card.annotation_support("annotations.subunit")
print(report["status"], report["gaps"])
for item in report["declarations"]:
    print(item["value"], item["basis"], item["support_status"])
    print(item["dependency_keys"], item["molecules"])
    for row in item["source_assertions"]:
        print(row["source_assertion_ref"], row["version"], row["evidence"])
```

Each index refers to the original field. Read each assertion's `molecule`
restriction before applying a statement to an isoform. A repeated value with
several possible assertion assignments leaves an explicit gap. Inspect
`other_assertions`, `conflicts` and `alternatives` alongside the selected rows.
`status` describes the field, including `not_queried`, `not_stated`,
`unknown_coverage` or `conflicting`. Even a known statement can have
`support_status="missing"` when the source supplies no ECO attribution.

`annotation_support@1` records the following bounded interpretation of
[UniProt evidence codes](https://www.uniprot.org/help/evidences) under
`annotation_eco_basis@1`. The [UniProt ECO table](https://www.ebi.ac.uk/drupal_legacy_assets/groups/uniprot/posters/michele_biocuration2016.pdf)
describes the distinction between manual and automatic assertions.

| Source attribution | `basis` |
| --- | --- |
| ECO:0000256 | `automatic` |
| ECO:0000269 | `experimental` |
| ECO:0000250, ECO:0000255, ECO:0000305 | `inference` |
| Multiple distinct classified bases | `mixed` |
| No recognized code | `unknown` |

Unmapped ECO rows remain available verbatim. The support status is
`classified` for a fully mapped set, `partial` for both mapped and unknown
or missing support, and `unknown` for unmapped codes alone. A paper ID alone
cannot supply an experimental basis. A shared key such as
`ARBA:ARBA00011738` or `pubmed:18562316` identifies a common dependency.
Local reference numbers such as `Ref.1` stay local. Different keys cannot
establish independent observations. No score or model decision is implied.

### Find whole molecules on the loaded system

`sab.find_molecules` returns zero-based molecule indices in source order.
Use it to combine local selections with names from a deposited inventory or
copies verified against a protein or small-molecule Card. The caller decides which molecules
to keep and whether to extract them together.

```python
import molsysmt as msm
import sabueso as sab

system = msm.convert("temp_data/rcsb_structural_context/coordinates/1sux.bcif.gz")
indices = sab.find_molecules(system, ["proteins", "pdb.ligand:BTS"])
assert indices == [0, 1, 9]
```

| Selector | What Sabueso looks up |
| --- | --- |
| `9`, `[9, 0]`, `"waters"` | Molecule indices or types in the loaded MolSys |
| `'group_name == "SER"'` | Whole molecules containing a match to the MolSysMT expression |
| `"pdb.ligand:SER"` | A separate single-group component with code SER |
| `"BTS"`, `"name:Sulfate Ion"` | A name or code, or a literal name |
| `"uniprot:P52270"`, `"uniprot_id:P52270"` or a protein Card | Copies verified by `Card.find_in` |
| A small-molecule Card | Copies matching a supported chemical graph in that capture |
| `"pubchem:2519"` | Copies matching the isomeric graph of the requested PubChem record |

Use `msm:` to force expression interpretation. Supplying `structure_ref="pdb_id:1SUX"`
enables a deposited component inventory for code and name lookup. Citations
support the inventory declarations. A match by label alone cannot verify
chemical identity or prove the origin of the coordinates. A UniProt identifier
requires Card resolution. Provide `resolver` and `rcsb_client` for offline sources.
Use `Card.find_in` directly when the grouping of copies into assemblies matters.
The prefixes `pdb:` and `pdbid:` also work for `structure_ref`. Stored references
retain the spelling `pdb:1SUX`.

Use a captured compound Card for a local check. An explicit `pubchem:`
selector requests that CID through `pubchem_client` or the default client.
It sends no molecular coordinates or input descriptors.

```python
caffeine = msm.convert(msm.systems["caffeine"]["caffeine.sdf"])
pair = msm.merge([caffeine, caffeine], keep_ids=False)
card = sab.get_card("pubchem:2519", unichem=False)
answer = sab.find_molecules(pair, card, output="both")
assert answer.value == [0, 1]
selector = answer.binding["selectors"][0]
print(selector["match"]["rule"], selector["card_ref"])
```

The chemical check covers whole small molecules and copies of unknown
type. It needs explicit bond orders, formal charges and intact connectivity.
A checked graph that differs from the reference is a nonmatch. When some
copies match and others cannot be checked, the result is `partial`. Inspect
the selector's `gaps` for each unresolved molecule index and reason.

### Which copy corresponds to a deposited ligand?

In the original 1SUX model above, the code `"pdb.ligand:BTS"` selects
molecule 9. The native graph alone leaves the BTS Card `unresolved`.
Supply the PDB entry explicitly to check its declaration for this copy.

```python
bts = sab.get_card("pdb.ligand:BTS", unichem=False)
answer = sab.find_molecules(system, bts, structure_ref="pdb_id:1SUX", output="both")
assert answer.value == [9]
match = answer.binding["selectors"][0]["deposited_matches"][0]
print(match["label_asym_id"], match["auth_asym_id"], match["auth_seq_id"])
print(match["chemical_check"])
```

The entry assigns BTS to instance J, chain B in the author's numbering,
residue 401. Sabueso verifies the original single model and revision,
then checks the whole component against its atom and bond tables and
the Card's CCD record. The match retains the model hash and both source
references. The value `insufficient_chemical_state` still describes the
native graph. The CCD formula and identifier describe the reference
component. Protonation in the deposited coordinates remains unknown.

This route requires an intact copy on the original coordinate axis.
A local chemistry change disqualifies the affected copy. An isolated
fragment, changed positions or alternate sites can prevent verification.
See also [reading the component from a
Deck](decks.md#recognize-copies-from-a-captured-compound).

`None` requests nothing. A failed explicit selector raises `ArgumentError` in
the default value mode, including when another selector succeeded. Inspect
`output="both"` before using a partial result.

```python
answer = sab.find_molecules(system, ["proteins", "pdb.ligand:SER"], output="both")
assert answer.status == "partial"
assert answer.binding["selectors"][1]["status"] == "absent"
```

An integer vector is one native selector. Each selector records its basis, matching indices and links into
`answer.sources`. Use `output="source"` for citations alone. Local selections
have no source assertions. With `return_recorda=True`, the operation keeps
counts and bounded samples of the result and its sources.

### How can I check repeated ligands and missing stereochemistry?

For a metal complex or a missing stereo assignment, ask the CCD client
for the original definition of the component you want to check. The
following example uses the public 4HHB capture from the checkout.

```python
import molsysmt as msm
import sabueso as sab
from sabueso.tools.db import pdb_ccd, rcsb

ccd = pdb_ccd.FixtureCCDClient("temp_data", definitions=["HEM"])
pdb = rcsb.FixtureRCSBClient("temp_data")
heme = sab.get_card("pdb.ligand:HEM", ccd_client=ccd, unichem=False)
hb = msm.convert("temp_data/coordinates/4hhb.bcif.gz")
found = sab.find_molecules(
    hb, heme, structure_ref="pdb_id:4HHB", rcsb_client=pdb, output="both"
)
assert found.value == [4, 6, 7, 9]
copies = found.binding["selectors"][0]["deposited_matches"]
for copy in copies:
    print(copy["molecule_index"], copy["label_asym_id"], copy["auth_asym_id"])
```

The four copies map to labels E, G, H and J on author chains A, B, C
and D. Each match retains its own `external_connections` to the protein.
`unknown_ccd_charges` includes FE. The two sources flag different atoms
and bonds as aromatic. Inspect `aromaticity_differences` for their names.

To distinguish a different graph from an incomplete comparison, inspect
the selector for the compound Card.

```python
selector = found.binding["selectors"][0]
for check in selector["chemical_checks"]:
    print(check["molecule_index"], check["matched"], check["recognition_basis"])
for gap in selector.get("gaps", []):
    print(gap["molecule_index"], gap["reason"], gap.get("component_rejection"))
```

`matched` is `True` for a match, `False` for a different verified graph
and `None` when the comparison could not decide. For example, if you
change a formal charge on copy 6 and repeat the search against 4HHB,
the other three copies still match. The result is `partial` and the gap
for label G names `formal_charge` in `component_rejection["fields"]`.
Alternate sites, missing heavy atoms and unsupported external bonds
have separate reasons.

For online use, pass `pdb_ccd.OnlineCCDClient(definitions=["G3P"])` as
`ccd_client` to `sab.get_card`, `sab.get_deck` or `sab.get`. For example,
read the deposited G3P reference directly from 6TIM.

```python
ccd = pdb_ccd.OnlineCCDClient(definitions=["G3P"])
(answer,) = sab.get("6TIM", ccd_client=ccd, selection=[2], inchikey=True, output="both")
match = answer.binding["deposited_component"]
print(answer.value, match["template"]["atom_stereo"])
# AWUCVROLDVIAJX-GSVOUGTGSA-N {'C2': 'R'}
```

Both files declare R at C2. The loaded molecular system lacks that
assignment. The result describes the deposited component and leaves
the input unchanged. In both examples `projection_agrees` is false and
`chemical_check` remains `insufficient_chemical_state`. Sabueso requires
agreement on every named atom, element, bond order and stereo declaration
and retains the CCD file hash in `ccd_definition_sha256`.

The client requests one additional CIF per requested and returned code
in `definitions` within a batch. Omitting `definitions` keeps the ordinary
lookup. A saved Card retains the statements needed for offline checks.

### Why did a particular copy stay unassigned?

The same CCD code can occur in different contexts. For example, in
[1U19](https://www.rcsb.org/structure/1U19) four PLM copies have a
covalent link to the protein. Two others lack the oxygen atoms O1 and O2
in the deposited coordinates. You can inspect these observations directly
using the original files in the checkout.

```python
import sabueso as sab
from sabueso.tools.db import rcsb

archive = "temp_data/rcsb_ligand_limits"
linked, incomplete = sab.get(
    "pdb_id:1U19",
    rcsb_client=rcsb.FixtureRCSBClient(archive),
    selection=[14, 16],
    inchikey=True,
    output="both",
)
link = linked.binding["component_rejection"]["external_connections"][0]
print(link["id"], link["conn_type_id"])  # covale5 covale
print(incomplete.binding["component_rejection"]["atoms"])  # ['O1', 'O2']
```

Both values are `None`. The original `struct_conn` row names the linked
atoms. The missing-atom list describes the difference from the template.
Neither observation establishes the identity of an intact free compound.

For a compound Card passed to `sab.find_molecules` with `structure_ref`
and `output="both"`, read the selector's `reason_molecule_index` to
locate the copy behind a reported gap. The first gap for the requested
CCD component takes priority. The `gaps` list still follows molecule
order. In the PLM example the summary refers to index 14 even though
an unrelated copy at index 13 also has incomplete chemistry.

In [4W55](https://www.rcsb.org/structure/4W55), the corresponding
`component_rejection["alternate_ids"]` for 3H0 lists both A and B.
The independent EPE copy remains identifiable.

### Find the represented copies and assemblies in a MolSys

```python
import molsysmt as msm
import sabueso as sab

card = sab.get_card(name="TIM", organism=5693)
molsys = msm.convert("pdb_id:1TCD")
copies = card.find_in(molsys)  # [[0], [1]]
dimers = card.find_in(molsys, oligomeric_state="homodimer")  # [[0, 1]]
one_dimer = msm.extract(molsys, element="molecule", selection=dimers[0])
```

`find_in` compares the loaded single-model MolSys against deposited coordinates
for entries associated with the Card. An exact match supports the chain-to-
molecule correspondence. Grouping also uses the matched entry's assembly
generators and operators. The result lists zero-based indices in MolSysMT's
molecule order and omits waters and other nonpolymer molecules from the groups.
For alternate locations, correspondence checks the observation currently
represented at each atom site against its original deposited coordinates.

```python
answer = card.find_in(molsys, oligomeric_state="homodimer", output="both")
print(answer.status, answer.value, answer.sources)
print(answer.binding["assemblies"][0]["members"])
```

The detailed answer distinguishes `absent` after evaluation, `unresolved`
when correspondence is insufficient, `conflicting` declarations and
`requires_generation` when a verified deposited model lacks a required
symmetry-generated occurrence. It includes chain labels, operator IDs and
citations for supported declarations. Use MolSysMT to generate the missing
copies. Assembly-expanded, edited or reordered inputs whose coordinates and
topology fail verification return an unresolved result.

Sabueso checks up to 12 associated PDB entries by default. A higher `limit` can
extend that search. When the entry is known, `structure_ref="pdb:1TCD"` limits
the comparison to that entry. Supply `rcsb_client=` to read a local archive.

With the development Recorda per-call API, the match and its operation record
can be returned together in any output mode.

```python
dimers, match = card.find_in(molsys, oligomeric_state="homodimer", return_recorda=True)
recorded = match.operations[0]["outputs"]["match"]
print(recorded["status"], recorded["groups"])
```

The record retains the Card pin, scientific status, methods attempted and
selection rule, together with a bounded sample of native index groups and
supporting source references. `output="both"` gives the complete match answer.
An unresolved match can complete successfully with an empty group list and
an `unresolved` scientific status in the journal. A raised provider exception
marks the operation as failed and propagates to the caller.

### Which 2V5B assembly can I extract from the deposited model?

The [2V5B entry](https://www.rcsb.org/structure/2V5B) lists two alternatives
for the same protein. To see which copies have coordinates in your MolSys,
ask about each state using the same Card and model.

```python
import molsysmt as msm
import sabueso as sab

model = msm.convert("pdb_id:2V5B")
card = sab.get_card("P52270")
options = {"structure_ref": "pdb:2V5B", "output": "both"}
monomer = card.find_in(model, oligomeric_state="monomer", **options)
dimer = card.find_in(model, oligomeric_state="homodimer", **options)
print(monomer.status, monomer.value)  # found [[0]]
print(dimer.status, dimer.value)  # requires_generation []
for assembly in dimer.binding["assemblies"]:
    for member in assembly["members"]:
        print(
            assembly["assembly_id"],
            member["label_asym_id"],
            member["operator_ids"],
            member["molecule_index"],
            member["status"],
        )
```

| Assembly ID | Source | Protein copies in the deposited MolSys |
| --- | --- | --- |
| 2 | Authors, monomer | Operation 1 places chain A at molecule index 0. |
| 1 | PQS, homodimer | Operation 1 gives the same index 0. Operation 2 requires a symmetry copy and has no native index. |

Both generators also list label asym ID B. The deposited inventory identifies
B as water. Only A counts toward the protein stoichiometry. The empty dimer
result means there is no complete group of native indices to extract.

Here the archive and RCSB identify the same accession and give different
residue spans. Each deposited span fits within the corresponding RCSB span
at the same offset. Inspect `dimer.binding["accession_coverage"]["A"]` for
both declarations. The `molecule_only` scope supports counting copies.
Locating a canonical residue requires its own coordinate correspondence.

### Locate 2V5B sites across two reference intervals

Use the original BinaryCIF for both the whole model and the fragment.
The example uses the archived revision 1.5. Keep the file available
when reopening the Deck.

```python
source = "2v5b.bcif.gz"
model = msm.convert(source)
deck = sab.get_deck("2V5B")
fragment = msm.extract(model, element="group", selection=list(range(79, 84)))
for system in (model, fragment):
    table = deck.proteins.site_table(molecular_system=system, coordinate_source=source)
    for row in table.placements():
        print(row["residue_label"], row["status"], row["group_index"])
```

The deposited UniProt intervals 1–68 and 84–251 fit the RCSB intervals
1–71 and 80–251 at the same offsets. The deposited sequence and the
Card agree within the shorter intervals. The separate PDB segment at
construct positions 69–76 leaves reference positions 69–83 unmapped.
The deposited modification identifies CYS as the parent of CSO.
Positions 1–2 and 16–20 lack coordinates. Of the 236 shared positions,
229 have observed groups.

The full model gives zero-based groups 9, 11, 81 and 153 for N12, K14,
H96 and E168. The fragment gives H96 at local group 2 and marks the
other three sites `outside_fragment`. A fragment containing alternate
locations remains unresolved. Use `row["construct_assertion_ids"]` and
`row["card_assertion_ids"]` to inspect the two sets of declarations.

### Compare local sequences when the origin is unknown

See [locating binding sites in an extracted fragment](#locate-binding-sites-in-an-extracted-fragment)
when you have the original coordinate file.

`match_by="deposited"` is the default for `find_in`. Use `match_by="sequence"`
to compare each observed protein or peptide with the Card's captured canonical
sequence using MolSysMT. The comparison uses the loaded system and the Card,
so it also works offline with an extracted chain. A compatible copy can share
its observed sequence with several accessions.

```python
answer = card.find_in(molsys, match_by="sequence", output="both")
print(answer.value, answer.status)
copies = answer.binding["sequence"]["copies"]
placements = copies[0]["placements"]

variants = card.find_in(
    molsys,
    match_by="sequence",
    sequence_criteria={"min_identity": 0.98, "min_query_coverage": 0.98},
)
```

The default criteria require 100% identity among aligned residue pairs, 100%
observed-sequence coverage and at least 90% reference coverage. Coverage is the
number of aligned residue pairs divided by the length of the respective
sequence. A 20-residue exact fragment of a 251-residue reference therefore has
100% observed coverage and 20/251 reference coverage. Override any threshold
with `min_identity`, `min_query_coverage` or `min_reference_coverage` in
`sequence_criteria`. The detailed answer includes both coverages, gaps,
substitutions, alignment counts and the canonical sequence citation and version.
When several alignments are optimal, its metrics describe one alignment and
`placement_status="ambiguous"` leaves group-to-reference positions unresolved.
Unambiguous positions are one-based in the canonical sequence.

`match_by="auto"` checks deposited correspondence first and offers a separate
sequence comparison when more support is needed. A conflicting accession from
a verified deposit stays visible alongside the sequence result. An oligomer
request still requires a verified assembly. With only compatible sequences,
`output="both"` exposes the copies in `binding["sequence"]` and the assembly
value is empty.

### Locate binding sites in an extracted fragment

Supply the original coordinate file with the fragment to read the UniProt
annotations on its local group axis. This example uses the deposited 1TCD
model at revision 1.4. The five groups come from chain B.

```python
import molsysmt as msm
import sabueso as sab

source = "1tcd.bcif.gz"
model = msm.convert(source)
fragment = msm.extract(model, element="group", selection=list(range(254, 259)))
(answer,) = sab.get(
    fragment, coordinate_source=source, annotated_binding_sites=True, output="both"
)
for site in answer.value:
    for placement in site["placements"]:
        print(
            placement["reference_position"],
            placement["status"],
            placement["group_index"],
        )
# 12 placed 3
# 14 outside_fragment None
```

With an existing 1TCD Deck, use
`deck.proteins.annotated_binding_sites(molecular_system=fragment, coordinate_source=source, output="both")`.
This also works after reopening the Deck from JSONL. Each source citation identifies
the UniProt record and the annotations it supports. The coordinate binding identifies
the parent molecule, original group range, PDB entry revision, Tile and file digest.

Position 12 is on the canonical protein. Group 3 is its zero-based index in
this fragment, and group 257 is its index in the original system. Position 14
has coordinates on the deposited chain outside this fragment. `unrepresented`
means the verified chain has no mapped group for the position. `outside_selection`
means a subsequent selection omitted a group that the fragment contains.

Sabueso verifies a contiguous run of complete deposited groups from one protein
chain in a single-model file without alternate locations. The atom IDs, elements,
names, topology and coordinates must match the extraction from that file. Edited
or partial residues require another basis for placement. The deposited assembly
describes the parent entry. To check which copies form a represented oligomer,
use `Card.find_in` on the molecular system of interest.

### Open the detailed PISA report for an assembly

```python
declaration = next(
    row
    for row in known["biological_assemblies"].value
    if row["structure_ref"] == "pdb:1TCD"
)
entry = sab.get_tile(declaration["structure_ref"])
assembly = entry.assembly(declaration["id"], pisa=True)
report = assembly.get(pisa_summary=True, interfaces=True, output="both")

interface = report["interfaces"].value[0]
print(interface["chains"], interface["interface_area"])
print(interface["contact_counts"])
print(interface["contacts"]["hydrogen_bonds"][0])
```

The assembly Tile keeps the RCSB declaration and the original PDBePISA
responses under their respective citations. Interface rows carry source
contact types, both atom identifiers and distances as PyUnitWizard quantities.
The `reported` field keeps the native contact and residue arrays, including
the original author, label and UniProt numbering. The exact report reopens from
the saved Tile or from an entry reading saved with that assembly. PDBe-KB's
protein-level interface records and PISA's assembly-specific contact records
have their own scopes and citations. [PDBe PISA-lite API](https://www.ebi.ac.uk/pdbe/news/improved-macromolecular-interactions-data-pisa-lite)

The PISA response states its method version in the assembly summary. The
coordinate revision comes from the captured RCSB declaration. The binding
checks the requested assembly, the stated polymer count and original chain
labels when present.

The detailed capture reads the declared interface count and each numbered
interface from the explicit assembly. If a required response is unavailable
or its identifiers conflict, the acquisition raises a source error. For
source-only reads use `pdbe_pisa.get_assembly` and `pdbe_pisa.get_interface`
in `sabueso.tools.db`.

### Read the two PDBePISA assembly identifiers

In 5ZFX both PISA-lite reports contain `assembly.id="1"`. The outer
`assembly_id` selects the deposited assembly. Read the two numbers separately.

```python
import sabueso as sab

entry = sab.get_tile("pdb_id:5ZFX")
assembly = entry.assembly("2", pisa=True)
summary = assembly.get(pisa_summary=True, output="both")
print(summary.value["assembly_id"], summary.value["reported_assembly_id"])  # 2 1
print(summary.value["composition"])  # CD
interface = assembly.interface(1)
print(interface.get(interface_context=True)["binding_rule"])
print(interface.get(interface_area=True))
```

The [first report](https://www.ebi.ac.uk/pdbe/api/pisa/interfaces/5zfx/1)
describes A/B. The [second report](https://www.ebi.ac.uk/pdbe/api/pisa/interfaces/5zfx/2)
describes C/D. Each numbers its interface 1. For differing identifiers,
`pisa_identity_dimer_binding@1` covers the observed PISA 2.0 case with inner
ID 1, two protein chains, a plain two-letter composition and one interface.
It checks a single identity operation, one occurrence of each chain and
agreement across participants, author chains and both asym labels in the
contacts. The original values and citations survive reopening.

When this check cannot establish the association, the assembly request
raises `ConnectorError`. Its `extra` includes the two IDs and the reason.
The standalone source functions still let you read valid reports separately.

### Keep one interface as a Tile

Start with a PDB entry and explicitly request the PISA report for the
assembly of interest. Select an interface by its **PDBePISA number**.
Selection and subsequent queries use the captured records offline.

```python
import sabueso as sab

entry = sab.get_tile("pdb_id:1TCD")
assembly = entry.assembly("1", pisa=True)
interface = assembly.interface(1)
print(interface.get(interface_participants=True))
print(interface.get(interface_area=True))
print(interface.get(contact_counts=True))

buried = interface.get(buried_residues=True, output="both")
print(buried.selection_rule, buried.sources)
for row in buried.value:
    print(
        row["chain_id"],
        row["author_residue_id"],
        row["insertion_code"],
        row["residue_name"],
        row["buried_surface_area"],
    )
```

For 1TCD revision 1.4, assembly 1, the captured PISA 2.0 report gives
1482.22 Å² for interface 1 between A and B. The original 19 hydrogen bonds
and 4 salt bridges are available through `interface.get(contacts=True)`.
Each pair has two atom records and a distance. An area belongs to the
interface as a whole. A distance belongs to one particular pair.

`residue_surfaces=True` returns all 248 and 249 surface rows for A and B.
The rule `positive_pisa_residue_burial@1` selects rows with strictly positive
reported burial, 40 on A and 37 on B. This is one geometric definition.
Membership in a particular contact category is a separate question.
Residue rows keep author numbers, insertion codes and label positions.
Incomplete parallel columns yield `unavailable` with `output="both"`.

```python
store = sab.KnowledgeStore("interfaces.sqlite")
ref = store.save_tile(interface)
saved = sab.get_tile(ref, store=store)
print(saved.get(interface_context=True))
saved.save_reading("interface.sabueso", related_tiles=[assembly])
```

The Tile retains the RCSB assembly declaration, the PDBePISA summary and
the selected report. Supply the original assembly when saving a reading
to open it from the interface in Explorer. Without that destination the
link opens the retained statements. A new capture of the same assembly
has to match the original pin. An interface number in EPPIC has its own
scope. Equal numbers alone establish no correspondence.

### Look for EPPIC candidates for a PISA interface

For an interface between two different protein chains in the asymmetric
unit, ask which EPPIC reports describe a compatible pair of copies.
Read the precomputed annotations explicitly. The comparison then runs
offline, including on a reopened PISA Tile.

```python
from sabueso.tools.db import eppic

annotations = eppic.get_annotations("1TCD")
result = interface.eppic_candidates(annotations)
print(result["status"], result["pisa"]["chains"], result["pisa"]["area"])
for candidate in result["candidates"]:
    print(candidate["interface_id"], candidate["chains"], candidate["area"])
    print([s["callName"] for s in candidate["scores"] if s["method"] == "eppic"])
    print([a["assembly_id"] for a in candidate["cluster_assemblies"]])
```

In the 1TCD control, PISA lists A then B. EPPIC lists B then A in
interface 1, so `pisa_sides` is `[1, 0]`. These are zero-based positions
in the PISA participant list. EPPIC reports about 1485.17 Å² and calls
that interface `bio`. Its cluster occurs in EPPIC assembly 2. The PISA
report belongs to deposited assembly 1. Each service numbers its own
objects. The two areas are separate PyUnitWizard quantities.

The comparison checks the assembly generator, identity operator, contact
chain labels and EPPIC copy information. An operator that moves one
chain to a neighbouring cell changes the pair, even when the chain
names stay the same. See `result["excluded"]` for individual reasons.

| Status | Meaning |
| --- | --- |
| `candidate` | One report passes the copy checks. |
| `ambiguous` | Several reports pass. All remain available in source order. |
| `no_candidate` | No returned interface passed all checks. |
| `unavailable` | The input lacks the required context or lies outside this rule's scope. |

The comparison leaves coordinate revision agreement unverified. It does
not assert identical contacts, map residues or choose a biological assembly.
To inspect a particular EPPIC report, pass its own ID to
`eppic.get_interface_residues("1TCD", candidate["interface_id"])`.
That separate request returns native EPPIC residue serials.

### Compare burial by residue on the canonical sequence

Keep the original entry Tile from which the interface was selected. The
sequence request reads a precomputed EPPIC record by PDB ID. The example
requires one compatible candidate. If several are returned, inspect them
and pass the EPPIC interface ID of interest explicitly.

```python
import sabueso as sab
from sabueso.tools.db import eppic

card = sab.get_card("P52270")
entry = sab.get_tile("pdb_id:1TCD")
interface = entry.assembly("1", pisa=True).interface(1)
annotations = eppic.get_annotations("1TCD")
(candidate,) = interface.eppic_candidates(annotations)["candidates"]
residues = eppic.get_interface_residues("1TCD", candidate["interface_id"])
sequences = eppic.get_sequences("1TCD")
comparison = interface.compare_eppic_residues(
    annotations, residues, sequences, pdb_entry=entry, protein_card=card
)
print(comparison["status"], comparison["reason"])
for chain in comparison["chains"]:
    print(chain["chain_id"], chain["positive_burial"], len(chain["unmatched"]))
    for pair in chain["matched"]:
        if pair["position"] in (12, 14, 96, 168):
            print(pair["position"], pair["residue"], pair["positive_burial"])
```

For 1TCD the comparison paired 248 rows on A and 249 on B. Both reports
give positive buried areas at the same 40 positions on A and 37 on B,
including 12, 14 and 96. Both report zero at 168. The individual areas in
`pair["pisa"]["buried_surface_area"]` and
`pair["eppic"]["buried_surface_area"]` are PyUnitWizard quantities.
Agreement on positive burial leaves the magnitudes, atomic contacts,
input coordinate revisions and effects on catalysis separate.

`pisa_eppic_reference_residues@1` requires a verified deposited construct
and a matching EPPIC sequence cluster with an explicit UniProt mapping.
It compares each copy independently. The PISA label, author position and
insertion code and the EPPIC side and serial stay available in each pair.
A position counts from one on the Card. The four counts cover only matched
pairs. A chain with no verified pair returns `None` for the counts.
`unmatched` keeps the individual rows and reasons, including missing or
ambiguous numbering. Check for `partial` or `unavailable` before using the
counts. Reuse the three captured EPPIC responses to rerun this comparison
offline, including after reopening the original Tiles and Card.

### Inspect the full captured view

The examples below describe development behavior planned for 0.15.0: default
`interface_site_agreement@3` and `oligomer_explanation@3`. Published 0.14.0 uses
`@2`; explicit historical readers remain available as described below.

`card.oligomer()` puts together what sources state about a protein's quaternary
structure:

```python
card, _ = sabueso.resolve_protein_card(
    "P52270", structures="all", interfaces=True, family_sites=True
)
view = card.oligomer()

print(view["subunit"])  # Original subunit text and complete supporting source IDs
for entry in view["assemblies"]:  # RCSB biological assemblies, per structure
    print(entry["structure_ref"], entry["relationship_id"], entry["declaration_state"])
    if isinstance(entry["assemblies"], list):
        print(
            [
                a.get("oligomeric_state")
                for a in entry["assemblies"]
                if isinstance(a, dict)
            ]
        )
print(
    view["without_assembly_data"]
)  # structures without a retained assembly declaration

for interface in view["interfaces"]:  # PDBe-KB interface residues, per partner
    print(interface["partner_ref"], interface["class"], interface["positions"])
    print(interface["coordinate_scope"])
    print(interface["basis"])  # why, structure by structure

for row in view["agreement"]:  # family dimer interface vs observed interface
    print(row["family_site"], row["both"], row["family_only"], row["observed_only"])
```

- `interfaces=True` adds `has_interface_with` relationships from PDBe-KB.
- Each partner's `class` is derived by Sabueso (`interface_partner_class@2` in development):
  - `homomeric`: an admitted source interface whose two references name the same entry;
  - `heteromeric`: seen in a structure where the protein is neither a fragment nor a
    chimera with that partner;
  - `chimera`: the entity maps to both proteins, so the "partner" is the protein itself.
    For example, 3Q37 is a TcTIM/TbTIM chimera;
  - `fragment_complex`: the protein appears only as a peptide, for example a TIM peptide
    presented by HLA-DR;
  - `undetermined`: identity, source or structural context is missing, invalid or conflicting.
    Inspect its original classification inputs and reasons.
- Interfaces are not computed from coordinates; that is modelling (uibcdf/sabueso#30).

### Explain the stored oligomer view (since 0.13.0)

```python
explanation = card.explain_oligomer()
assert explanation["view"] == card.oligomer()
print(explanation["card_ref"], explanation["status"], explanation["gaps"])
for row in explanation["interfaces"]:
    print(row["item"]["class"], row["classification_inputs"])
    for support in row["interface"]["source_assertions"]:
        print(support["source_assertion_ref"], support["source"], support["version"])
```

Development behavior (planned 0.15.0) uses `oligomer_explanation@3`,
`interface_partner_class@2` and default `interface_site_agreement@3`. Each
structure declaration and original family index is preserved. Distinct declarations
with the same PDB label stay distinct; conflicting structure context does not
silently select the last one. Missing coverage does not establish a non-fragment
complex. An interface for another subject cannot become a focal self-interface.

The explanation keeps complete original relationships, source assertions,
selected and alternative field support, assembly methods, qualifiers, locators
and stored quality/request records. RCSB statements whose subject is the structure
are admitted only with their explicit native structure-to-focal-protein binding.
Relationship support does not reconstruct unrecorded per-qualifier mapping lineage.
Family signatures and assembly methods describe retained source information;
they are not locally executed analyses.

Every focal self-interface/family-annotation pair is compared separately after
source-bound canonical coordinate admission. Missing/foreign support, uncertain
endpoints, invalid/out-of-range positions, conflicting coordinates or incompatible
stated sequence revisions remain `not_computed`. Unstated revision agreement is
explicit. A partial result preserves qualified positives and uncomputed pairs.
`None` denotes an uncomputed residue set; an empty list is a computed empty set.
Neither means that an external source has no information. Source aggregates are
not projected into physical assembly occurrences or used to infer biological
relevance, affinity or geometry.

Published 0.14.0 used default `@2`. Both original interpretations remain available
explicitly for historical reproduction, including their original limitations:

```python
legacy = card.oligomer(agreement_rule="interface_site_agreement@2")
why_legacy = card.explain_oligomer(agreement_rule="interface_site_agreement@2")
assert why_legacy["view"] == legacy
```

Use explicit `@1` for the earlier integer-only interpretation. Original versions
are preserved; choosing them does not apply the corrected admission rules.

The same method works on `store.load(pin)`: later acquisition cannot rewrite
historical assertion/relationship references. Readers change no card, make no
source call and add no Ackredit credit. Keep original operation/attribution
sidecars separately when a workflow needs execution history and citation credit.
New full/index packets use `packet_aspects@18` (inheriting @14's structure scope and quaternary mapping `@12`), name agreement `@3` and include
its canonical reference and structure dependencies. Existing saved packets retain
their original rule, facts and hashes. The stored Card schema is unchanged.

## Interface mutations (SKEMPI 2.0)

SKEMPI 2.0 curates, from publications, how mutations at the interface of a complex of
known structure change its binding: the affinities of mutant and wild type, and, where
measured, kinetics and thermodynamics.

```{note}
Interface mutations are on main, not yet in a release (card schema 0.3.7).
```

```python
import sabueso

# Barnase, with its complex with barstar
card, _ = sabueso.resolve("P00648", structures=["1BRS"], skempi=True)
view = card.interface_mutations()
for item in view["items"]:
    for m in item["mutations"]:
        where = m.get("location", {}).get("start", m.get("not_placed"))
        print(
            item["structure"],
            m["original"],
            m["author_residue"],
            m["change"],
            m["on"],
            where,
        )
    print(item["affinity"], item.get("ddg"), item.get("method"), item.get("reference"))
print(view["rule"]["rule"])  # binding_ddg@1
```

- **Joined through stated identity.** A SKEMPI row joins the card only when UniProt
  states that one of the chains of its PDB entry is this protein. The protein names SKEMPI
  writes are kept as text, never used to join.
- **Placed through stated numbering.** SKEMPI writes mutations in the entry's author
  numbering (barnase's Lys 27 is UniProt's 74). A mutation is placed in UniProt numbering
  only through the author numbering RCSB states for that chain, so ask for the
  structures (`structures=[...]` or `"all"`), and only when its residue matches.
  Otherwise `not_placed` says why: `partner_chain` (the mutation is on the partner),
  `structure_not_loaded`, `author_residue_not_mapped` or `residue_mismatch`.
- **Quantities as stated.** Affinities are in molar, kinetics in 1/(M·s) and 1/s, ΔH in
  kcal/mol, ΔS in cal/(mol·K) and temperatures in kelvin. A bound (`>1E-04`) keeps its
  relation, "n.b." is `mutant_no_binding`, and SKEMPI's assumed 298 K is flagged
  (`temperature_assumed`).
- **ΔΔG is derived, never stored.** The view computes ΔΔG = R·T·ln(K_mutant /
  K_wild_type) under the rule `binding_ddg@1`. A bound gives a bound (`ddg_relation`),
  and when ΔΔG cannot be derived, `ddg_basis` says why.
