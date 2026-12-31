# Read properties directly from molecular inputs

For the reverse direction from a small molecule or SMILES, see
[What other targets were tested?](protein_questions.md#what-other-targets-were-tested).

Use `sabueso.get` to ask for named properties of a molecular system or a source
record. The direct getter shares the property names and readers used by Cards
and Decks. It consults the sources needed for the requested properties.
List the supported flags before choosing an input. These calls perform no
source requests.

```python
import sabueso as sab

sab.list_properties(direct=True)
sab.list_properties(direct=True, card_type="protein", include_aliases=True)
sab.describe_property("binding_affinities")["direct_sources"]
sab.describe_property("solubility")["requirements"]
```

The full {doc}`Card and Tile census <decks>` also includes properties
available only on captured subjects. A flag's presence in the direct
census describes which calls are accepted. Availability of a value still
depends on identity, source access and scope.

## Proteins in a PDB entry

```python
import sabueso as sab

indices, columns = sab.get(
    "pdb_id:1TCD",
    selection='molecule_type == "protein"',
    uniprot_accession=True,
    canonical_sequence=True,
    return_indices=True,
)
assert indices == [0, 1]
assert columns["uniprot_accession"] == ["P52270", "P52270"]
assert all(len(sequence) == 251 for sequence in columns["canonical_sequence"])
```

`1TCD`, `pdb:1TCD` and `pdbid:1TCD` also work. Native selections use MolSysMT
indices and expressions. Each column follows the selected molecules in order,
including repeated indices. A selected molecule with no resolved value occupies
its own slot with `None`. A selection of zero molecules yields empty columns.
If Sabueso cannot obtain a required PDB model, the public source error explains why.
A residue selection on a UniProt accession also needs the entry's sequence.
An offline request or a missing archive record keeps its corresponding source error.
A whole-accession lookup has a known single slot and reports unqueried properties
with `not_queried` in detailed output.

```python
import molsysmt as msm

molsys = msm.convert("pdb_id:1TCD")
readings = sab.get(molsys, selection=[0, 1], canonical_sequence=True, output="both")
```

An independent native system contributes its observed molecular information.
If the system has an independently documented identity, pass
`entity_assignments=` keyed by native entity index. Each assignment supplies
`identifier`, `source`, `record` and `locator`. If you have the original
coordinate file, pass `coordinate_source=` to check the deposit and the
correspondence of the native copies. Matching a sequence yields candidates.
When a verified coordinate assignment and a supplied UniProt accession
disagree, the property stays `ambiguous` with reason `conflicting_assignments`.

For [measurements relayed by an entry](bioactivities.md#measurements-relayed-by-a-pdb-entry),
the direct getter follows the molecule order. Both protein copies in 1SUX
share one deposited context. Read `sab.get_tile("1SUX")` to inspect the
entry just once. A UniProt accession alone leaves this property unqueried.

```python
by_copy = sab.get(
    "1SUX", selection=[0, 1], deposited_ligand_measurements=True, output="both"
)
print(by_copy[0].value, by_copy[0].sources)
```

## Protein clues and sequences

```python
record = sab.get(
    hints={"name": "Triosephosphate isomerase, glycosomal", "taxon_id": 5693},
    uniprot_accession=True,
    output="both",
)
print(record.status, record.value)

from sabueso.tools.db import uniprot

sequence = uniprot.get_canonical_sequence("P60174")["record"]["value"]
(reading,) = sab.get(sequence, sequence_changes=True, output="both")
for candidate in reading.binding["candidates"]:
    print(candidate["record_id"], candidate["answer"].status)

(changes,) = sab.get("uniprot_id:P60174", sequence_changes=True)
```

Name and taxon clues alone return a single answer per property. A complete
UniProt search with one verified source-declared name and taxon can provide
the record. Sequence results retain the checked candidates and each
candidate's own annotations. Use `hints={"taxon_id": 9606}` to constrain a
sequence lookup. Natural variants and experimental mutagenesis keep their
original annotation types and reference positions.

MolSysMT detects the input form. Use `smiles:CCC` for propane or
`amino_acids_1:CCC` for Cys–Cys–Cys when the short text is ambiguous.

## Sites and activity on a protein

```python
facts = sab.get(
    "uniprot_id:P52270",
    annotated_binding_sites=True,
    annotated_active_sites=True,
    sequence_changes=True,
    catalytic_activity=True,
    output="both",
)
for field, (answer,) in facts.items():
    print(field, answer.status, answer.value, answer.sources)
```

For ligand identities and structural contacts, see
[sites and reported changes](sites_and_interfaces.md#which-sites-ligands-and-changes-are-reported-for-a-protein).
The reaction annotation describes the protein's activity. It does not
establish whether a ligand or a sequence change affects that activity.

### Ask for reported effects by accession

```python
inhibitors = sab.get("P52270", inhibitors=True)[0]
effects = sab.get("P60174", mutation_effects=True, output="both")[0]
print(effects.status, effects.sources)
```

The direct getter verifies the protein before expanding linked sources.
Several properties on the same accession reuse the same source reading
within the query, including repeated copies of that protein.

| Requested property | Sources beyond the UniProt record |
| --- | --- |
| `mutation_effects`, `catalytic_activity`, `activity_regulation` | None |
| `inhibitors`, `activators` | ChEMBL and BRENDA |
| [`enzyme_activity`](bioactivities.md#filter-enzyme-activity-records) | ChEMBL, BRENDA and PDBe-KB ligand sites. Add `kinetic_participants=True` for SABIO-RK or `activity_regulators=True` for SIGNOR. |
| [`regulatory_relations`, `activity_regulators`](bioactivities.md#who-regulates-the-activity-of-this-protein) | One SIGNOR lookup per identified protein for human, mouse or rat. Both properties share the response. |
| [`ligand_effects`](bioactivities.md#what-was-measured-for-a-reported-inhibitor-or-activator) | ChEMBL, BRENDA and PDBe-KB ligand sites |
| `ligand_measurements`, `binding_affinities` | ChEMBL and BindingDB, including UniChem lookups for BindingDB identities |
| `reported_ligands` | The assay sources above and PDBe-KB ligand sites |
| [`ligand_profiles`](bioactivities.md#read-one-profile-per-ligand) | PDBe-KB, ChEMBL, BindingDB, UniChem and BRENDA. A verified PDB input also supplies that entry's contacts and component measurements. |
| [`ligand_site_links`](bioactivities.md#which-tested-ligands-have-a-reported-binding-site) | ChEMBL, BindingDB, UniChem and PDBe-KB. Supply `ligand_deck` to compare exact tested forms with site records. |
| `functional_effects` | ChEMBL, BindingDB, UniChem, PDBe-KB and BRENDA |
| `binding_sites`, [`site_mutations`](bioactivities.md#which-reported-changes-overlap-a-site) | PDBe-KB. Add `road_sites` or `q_biolip_sites` for the corresponding provider rows and `ligand_measurements` for assay context. |
| [`reported_sites`](bioactivities.md#filter-the-site-table) | PDBe-KB alongside UniProt binding and catalytic annotations. Read an enriched Card to include InterPro or specific deposits. |
| `interface_mutations` | SKEMPI. Use an explicitly enriched Card for deposited residue mappings. |
| `reaction_participants` | [Rhea reactions and directions](bioactivities.md#which-compounds-participate-in-the-reactions-of-this-protein) explicitly linked by UniProt |
| [`reaction_ligand_links`](bioactivities.md#which-reaction-participants-have-reported-sites-or-measurements) | Rhea, PDBe-KB, ChEMBL and BindingDB. Pass `ligand_deck` for links across databases. |
| `kinetic_participants`, `enzyme_kinetics` | SABIO-RK, subject to the [HITS terms](https://sabiork.h-its.org/ui/terms) |

For example, `sab.get("1SUX", selection=[0, 1], ligand_profiles=True)`
reads the protein sources once and places contacts on each selected
copy. Pass `ligand_deck=` for exact links between records. An accession
alone leaves deposits unchecked. If you also ask for
`deposited_ligand_measurements`, the independent column cites the
entry Tile. The profile cites the protein Card's statement about the
same entry. Their assertion identifiers belong to different captures.

For a [filtered profile table](bioactivities.md#filter-the-ligand-profile-table),
keep the detailed answers from a single read. This projects a deposited
measurement once across both selected copies. The row keeps the indices
of the selected proteins and the name of the provider cited by the entry.

```python
profiles = sab.get("1SUX", selection=[0, 1], ligand_profiles=True, output="both")
rows = sab.ligand_profile_table(
    profiles, ligand_ref="pdb.ligand:BTS", category="deposit"
)
for row in rows:
    print(row["protein_indices"], row["provider"], row["endpoint"], row["value"])
```

For eligible non-commercial research, request the kinetic experiments
alongside the activity records in the same lookup. Each matched constant
appears once in the combined table. The complete experiment remains in
`columns["kinetic_participants"]`.

```python
columns = sab.get(
    "P52270", enzyme_activity=True, kinetic_participants=True, output="both"
)
rows = sab.enzyme_activity_table(columns["enzyme_activity"])
for row in rows:
    print(row["category"], row["endpoint"], row["value"], row["composition"])
```

`sab.to_dataframe(rows)` retains the quantities and source references.
Select a single endpoint before converting a column that mixes turnover
rates and concentrations.

```python
rates = [row for row in rows if row["endpoint"] == "kcat"]
if rates:
    frame = sab.to_dataframe(
        rates, units={"value": "1/second", "temperature": "kelvin"}
    )
    print(
        frame[["entry_id", "composition", "value [1/second]", "temperature [kelvin]"]]
    )
```

For [verified ligand copies](bioactivities.md#which-ligand-copy-in-my-model-matches-a-tested-compound),
include CCD Cards in `ligand_deck`. Request detailed answers to
[filter the ligand table](bioactivities.md#filter-the-ligand-table)
without repeating a measurement for each selected molecule.

```python
answers = sab.get(
    "1SUX", selection=[0, 1], ligand_site_links=True, ligand_deck=ligands, output="both"
)
for row in sab.ligand_table(answers, presence="verified"):
    print(row["molecule_ref"], row["type"], row["normalized"], row["ligand_indices"])
```

To [preview missing chemical records](bioactivities.md#plan-a-ligand-deck-before-fetching-records)
from these same answers, use `sab.plan_ligand_deck(answers, endpoint="affinity")`.
The result lists one plan per distinct capture with the contributing
`protein_indices`. A bound query also offers `query.proteins.plan_ligand_deck()`.
To [enrich an existing ligand Deck](bioactivities.md#enrich-an-existing-ligand-deck),
plan on the protein Card that supplies its chemical references. A native
reading may have a different capture or file scope.

For per-copy details, inspect `ligand_copies["matches"]` on each
tested form in an answer's `value`.
Direct lookup reads PDBe-KB sites. Select `structures=["1SUX"]` on the
protein Card to inspect the individual RCSB contacts in a bound query.

Read [site observations](bioactivities.md#read-binding-sites-by-source) and
[mutation comparisons](bioactivities.md#read-the-context-of-reported-mutations)
separately when you need these additional views.

To include [SABIO-RK participants](bioactivities.md#identify-the-participant-behind-a-kinetic-constant)
in a direct ligand profile or inhibitor query, explicitly
request `kinetic_participants=True` or `enzyme_kinetics=True` in the same
call. Check the terms first. A captured Card already containing kinetic
entries uses them locally. Compound lookups require separate selection
through `sab.ligand_deck`. For a narrower source selection, build the Card
with the desired sources and use its [property getters](bioactivities.md#ask-for-one-property-or-several).

## Protein names and annotations

Ask for multiple fields in one call. The two native copies in 1TCD share
the UniProt entry. The returned columns follow the requested copy order.

```python
info = sab.get(
    "1TCD",
    selection=[1, 0],
    name=True,
    organism=True,
    catalytic_activity=True,
    pdb_entries=True,
)
print(info["organism"][0])
print(info["pdb_entries"][0])
```

The PDB column contains entry references. Reading it leaves the linked
entries unopened. `subcellular_locations` and `isoforms` also use the
verified UniProt entry. For copy-specific site and variant placement,
see [reading native positions](decks.md#reading-native-positions).

## Chemical properties

A single PubChem compound record can supply several properties. For example,
read caffeine's formula, molecular weight and reported logP values together.

```python
caffeine = "smiles:Cn1c(=O)c2c(ncn2C)n(C)c1=O"
chemistry = sab.get(
    caffeine, name=True, molecular_formula=True, molecular_weight=True, logp=True
)
print(chemistry["name"][0], chemistry["molecular_weight"][0])
```

The same call accepts a native molecular system. Sabueso checks the chemical
representation, including charge, isotope and stereochemistry. Ask for
`pubchem_cid` to retrieve the verified identifier as text. The same record
can supply `inchi`, `inchikey`, `isomeric_smiles` and `connectivity_smiles`.
Use the isomeric representation when you need stereochemistry.

Native copies with type `unknown` need independent support. For automatic
recognition, Sabueso checks the explicit bond orders or supported aromatic
multiplicities and the formal charges
against a single PubChem record, allowing equivalent ordinary hydrogen
notation. A [captured Card or Deck](decks.md#recognize-copies-from-a-captured-compound)
can perform the same check offline.

For a deposited ligand, Sabueso can check the [original component
declaration](sites_and_interfaces.md#which-copy-corresponds-to-a-deposited-ligand).
Use the PDB identifier directly or pass the original coordinate file with
your native system.

```python
model = "temp_data/rcsb_structural_context/coordinates/1sux.bcif.gz"
system = msm.convert(model)
(key,) = sab.get(system, coordinate_source=model, selection=[9], inchikey=True)
assert [key] == sab.get("pdb_id:1SUX", selection=[9], inchikey=True)
assert key == "XBNHRNFODJOFRU-UHFFFAOYSA-N"
```

For an intact component identified this way, the CCD can supply
`inchikey`, `inchi`, `molecular_formula` and `molecular_weight` directly.
Asking for `pubchem_cid` as well requires a separate verified PubChem
record. Use `output="both"` to inspect each answer if that lookup fails.

If a preparation record already identifies a molecule, supply its
entity index and the exact source reference. For example, the deposited
HET record in 1SUX identifies BTS in chain B at position 401.

```python
from importlib.resources import as_file, files
import molsysmt as msm

with as_file(files("molsysmt.data.pdb").joinpath("1sux.pdb")) as path:
    molsys_1sux = msm.convert(str(path))
selection = 'group_name == "BTS" and chain_id == "B" and group_id == "401"'
(entity_index,) = msm.get(
    molsys_1sux, element="group", selection=selection, entity_index=True
)
assignments = {
    int(entity_index): dict(
        identifier="pdb.ligand:BTS",
        source="wwPDB",
        record="1SUX",
        locator="HET BTS B 401",
    )
}
answers = sab.get(
    molsys_1sux,
    selection=selection,
    entity_assignments=assignments,
    inchikey=True,
    molecular_formula=True,
    output="both",
)
```

The CCD record supplies the code-to-InChIKey link. An assignment of the
form `pubchem:2519` uses PubChem's link instead. Missing bond orders can
leave the graph check incomplete while the independent assignment still
identifies the molecule. Inspect `binding["chemical_check"]` in that case.
A contradictory graph, an invalid bond or a bond across the selected
molecule boundary prevents the assignment. A CCD code alone supplies no
PubChem CID for joining solubility measurements.

With `output="both"`, check the answer's status and value first. For a
native compound, `binding["recognition_basis"]` tells you which check
was possible under `compound_copy_recognition@1` (`recognition_rule`).
The choices are `native_graph`, `deposited_component`,
`explicit_assignment` and `unresolved`. A separate `rule` identifies
the graph or deposited component comparison when available.

If the local chemistry is incomplete and the original model reveals a
discrepancy, inspect `answer.reason` and
`answer.binding["component_rejection"]`. The supplied assignment stays
visible in `answer.binding["assignment"]` and the rejected copy stays
unassigned. See the [4HHB example](sites_and_interfaces.md#how-can-i-check-repeated-ligands-and-missing-stereochemistry).

Native protein assignments take a primary UniProt accession. Native compound
assignments take a positive `pubchem:` CID or a `pdb.ligand:` code.
An invalid or incompatible assignment leaves the property `unassigned`.
Inspect `answer.reason` for `unsupported_protein_assignment` or
`unsupported_compound_assignment`. The native Deck keeps that entity local
and records the same reason in its inventory. Neither path starts a fallback
structure search. An existing Card can also be selected by its exact
[captured identifier](decks.md#recognize-copies-from-a-captured-compound).

### Read a named ion or lipid

For molecules typed as `ion` or `lipid` by MolSysMT, supply an entity
assignment or request the independent CCD definition for a deposited
component. The original type remains in `binding["molecule_type"]`.
The named copy can then participate in `deck.small_molecules`.
Unassigned ions and lipids stay outside automatic compound searches.

For example, check the seven deposited sulfate copies in
[1SUX](https://www.rcsb.org/structure/1SUX) against the
[SO4 definition](https://www.rcsb.org/ligand/SO4).

```python
import sabueso as sab
from sabueso.tools.db import pdb_ccd

ccd = pdb_ccd.OnlineCCDClient(definitions=["SO4"])
answers = sab.get(
    "pdb_id:1SUX",
    selection=list(range(2, 9)),
    ccd_client=ccd,
    inchikey=True,
    output="both",
)
for answer in answers:
    print(
        answer.binding["molecule_index"], answer.value, answer.binding["chemical_check"]
    )
```

The key `QAOWNCQODCNURD-UHFFFAOYSA-L` describes the reference
component. The local formal charges remain missing. The binding retains
`insufficient_chemical_state` alongside the successful reference check.
Pass the same CCD client to `sab.get_deck("1SUX", ccd_client=ccd)` to
retain the comparison data for queries against the loaded model.

For a standalone topology, an independent assignment can supply an
identity even when the model lacks bond orders. The example below
assumes the caller has established that entity 0 represents
[POV](https://www.rcsb.org/ligand/POV).

```python
import molsysmt as msm

lipid = msm.convert(msm.systems["POPC"]["popc.psf"])
given = {
    0: dict(
        identifier="pdb.ligand:POV",
        source="input",
        record="example",
        locator="entity 0",
    )
}
deck = sab.get_deck(lipid, entity_assignments=given)
(answer,) = deck.small_molecules.inchikey(molecular_system=lipid, output="both")
print(answer.value, answer.binding["recognition_basis"])
# WTJKGGKOPKCXLL-PFDVCBLKSA-N explicit_assignment
```

An assignment records the caller's claim. The molecule name alone does
not establish identity. A contradictory original model or a complete
but different graph prevents the match.

### Physical properties

Molecular weight and topological polar surface area (`tpsa`) are PyUnitWizard
quantities. The hydrogen bond counts (`hydrogen_bond_donors` and
`hydrogen_bond_acceptors`) are integers. Both `logp` and `rotatable_bonds`
return lists of readings with a `value` and the `method` when stated.
These fields work independently of the optional BigSolDB snapshot.
When the snapshot is unconfigured, a combined request returns `not_queried`
for both solubility properties and preserves verified PubChem answers.

## Linked chemical records

All 23 small-molecule properties in the [census](decks.md#queryable-properties)
also work directly with a SMILES or a molecular system. Ask for the fields
you need. To inspect the ChEBI roles and the ChEMBL record of the compound
in the preceding example, use the same molecular input.

```python
linked = sab.get(
    caffeine,
    chembl_id=True,
    aromatic_rings=True,
    chebi_id=True,
    chemical_classes=True,
    chemical_roles=True,
    output="both",
)
for field, (answer,) in linked.items():
    print(field, answer.status, answer.value, answer.reason)
    link = (answer.binding or {}).get("chemical_link")
    if link:
        print(link["source"], link.get("identifiers"), link["inchikey"])
```

Sabueso follows UniChem links for the standard InChIKey stated by PubChem.
Only the requested databases are contacted. ChEMBL supplies its molecule
identifier and aromatic ring count. ChEBI supplies its accession, classes
and roles. Each target must confirm the identifier and the same standard
InChIKey. An explicitly confirmed secondary ChEBI accession returns its
primary accession.

When UniChem lists several distinct identifiers for one database, that
column is `ambiguous`. When it lists none, `unichem_link_not_stated`
describes the link coverage. The molecule could still have a record
elsewhere. One unavailable database leaves the other columns usable.
PubChem properties such as `rotatable_bonds` keep their original method
and value even if ChEMBL is also consulted.

Use `answer.sources` for the statements behind the value and
`answer.binding["chemical_link"]` for the identity checks and responses.
When ChEBI omits the relations needed for role assignment,
`assignment` is `not_stated`. Missing category flags return `None`.
[Reading a captured compound](decks.md#inspect-a-small-molecule) uses
only the records already on the Card.

## Experimental distribution and partition

Use the same [logD reader as a Card](decks.md#compare-logd-at-a-given-ph)
directly on a public SMILES. This example uses online PubChem identification
and the pinned experimental n-octanol/water table.

```python
import sabueso as sab
from sabueso.tools.db.partition_distribution import OnlinePartitionClient

result = sab.get(
    "smiles:CC(C)Cc1ccc(C(C)C(=O)O)cc1",
    logd=True,
    ph=7.4,
    pka=True,
    partition_coefficients=True,
    partition_client=OnlinePartitionClient(),
    output="both",
)
observations = result["logd"][0]
print(observations.status, observations.value)
print(result["pka"][0].explain()["summary"])
```

The first molecule retains both measurements at the chosen pH. The
`partition_coefficients` column keeps the neutral and ionized readings
across all rows. The [pKa reading](decks.md#read-reported-pka-values)
retains all four occurrences and their own references. The `ph` filter
requires `logd=True`. For offline inputs, provide a local `pubchem_client`
to `sab.get` for the input and to `SnapshotPartitionClient` for the source
SMILES. These can be two different strings for the same compound. To
repeat an online reading offline, capture both operations with
`RetrievalArchive`. The partition table stays unqueried without its client.

With a MolSysMT reader that records SMILES multiplicities (chemical
readiness rule 2), you can also ask about the converted system.

```python
import molsysmt as msm
import sabueso as sab
from sabueso.tools.db.partition_distribution import OnlinePartitionClient

model = msm.convert("smiles:CC(C)Cc1ccc(C(C)C(=O)O)cc1")
(answer,) = sab.get(
    model, pka=True, partition_client=OnlinePartitionClient(), output="both"
)
print(answer.status, answer.explain()["summary"])
```

Here the aromatic bonds are written in the input. The detailed result
records their origin under `answer.binding["chemistry"]`. If aromaticity
was inferred after parsing, or the reader lacks producer evidence, the
graph alone can leave the identity unresolved. For
`insufficient_chemical_state`, consult the original SMILES, an SDF
with explicit orders or an independently supported assignment.

## Read SAMPL7 pKa

Use the existing `pka` flag with a SAMPL7 client. This example reads
the same public compound as the stability example below.

```python
import sabueso as sab
from sabueso.tools.db import sampl7

(answer,) = sab.get(
    "smiles:CC(=O)NS(=O)(=O)CCc1ccccc1",
    pka=True,
    sampl7_client=sampl7.OnlineSAMPL7Client(),
    output="both",
)
print(answer.explain()["summary"])
for row in answer.value or []:
    if row["relation"] == ">":
        print(row["relation"], row["limit"])
    else:
        print(row["value"], row["uncertainty"], row["uncertainty_kind"])
```

For SM26 this gives 4.91 and a standard error of 0.01. Read
`answer.binding["sampl7_pka_identity"]` to inspect the deposited
structure check. The [source reader](decks.md#means-standard-errors-and-lower-bounds)
preserves both the challenge input and the experimental representation.
The latter can differ from the SMILES used for logP. A challenge
microstate ID alone cannot establish the site of ionization.

For a snapshot, add [pKa_experimental_values.csv](https://raw.githubusercontent.com/samplchallenges/SAMPL7/1.1/physical_property/pKa/analysis/macrostate_analysis/pKa_experimental_values.csv)
to the original three SAMPL7 files. The other properties still work
without this file. Pass both clients to `sab.get` to check both tables.
The `ph` argument filters logD alone.

## Chemical stability in buffer

Use `chemical_stability=True` with an explicit SAMPL7 client.
The returned percentage, time and concentration are PyUnitWizard
quantities. For a SMILES or a MolSys with a verified chemical
representation, inspect the answer for each input molecule.

```python
import sabueso as sab
from sabueso.tools.db import sampl7

answers = sab.get(
    "smiles:CC(=O)NS(=O)(=O)CCc1ccccc1",
    chemical_stability=True,
    sampl7_client=sampl7.OnlineSAMPL7Client(),
    output="both",
)
for answer in answers:
    print(answer.status, answer.explain()["summary"])
    for row in answer.value or []:
        print(row["value"], row["duration"], row["medium"], row["test_concentration"])
```

The [SM26 reading](decks.md#how-much-compound-remained-in-buffer)
has a citation for the percentage and another for the exposure conditions.
To check a source ID without a PubChem lookup, use
`entry = sampl7.get_chemical_stability("SM26")`. Inspect `entry["reading"]`,
the original CSV row in `entry["record"]` and its support in
`entry["assertion"]` and `entry["protocol_assertion"]`. A source ID
alone cannot assign a value to another molecule.

## Caco-2 transport and the free fraction

Use one query to see which [ExpansionRx](https://zenodo.org/records/21504733)
measurements exist for a molecule. A native `MolSys` works with the same
options as the SMILES below.

```python
import sabueso as sab
from sabueso.tools.db import openadmet

answers = sab.get(
    "smiles:COC(=O)c1nn(C(C)C)cc1N",
    caco2_permeability=True,
    caco2_efflux_ratio=True,
    fraction_unbound=True,
    openadmet_client=openadmet.OnlineOpenADMETClient(),
    output="both",
)
for name, (answer,) in answers.items():
    print(name, answer.status)
    for row in answer.value or []:
        print(row.get("matrix"), row["value"], row["relation"], row["limit"])
```

In row 318 (`E-0011890`), `31.75` in the original A to B column gives
**0.00003175 cm/s**. The efflux ratio is **0.86**. The three free
fraction cells are blank, so that answer has status `not_stated`.
To inspect the original row by its exact study ID, call
`openadmet.get_caco2_permeability("E-0011890")`. The other two
readers are `get_caco2_efflux_ratio` and `get_fraction_unbound`.

Use [a Card or Deck](decks.md#compare-free-fractions-by-matrix) to
repeat a reading. `output="both"` exposes the original text, citation,
matrix, unit and any strict bound. A value of zero and an upper bound
of less than zero have different meanings. The latter carries a review
flag and supplies no point estimate.

## Inspect experimental records by compound

When the question depends on assay conditions, start from the exact
tested ChEMBL ID or PubChem CID. These two requests are independent of
Card creation. Each returns the source record and an index of observations.

```python
from sabueso.tools.db import chembl, pubchem

batch = chembl.get_molecule_activities("CHEMBL1800159", limit=100)
print(batch["record"]["total_count"], batch["truncated"], batch["missing_context"])
for row in batch["observations"]:
    if row["standard_type"] == "LogD":
        activity = row["assertion"]["asserted_value"]
        print(row["activity_id"], row["target_id"], activity["standard_value"])
        print(activity["assay_description"])

record = pubchem.get_experimental_properties(2519)
for row in record["observations"]:
    if row["heading"] == "Solubility":
        fact = row["assertion"]["asserted_value"]
        print(row["quantity"], fact["information"], fact["reference"])
```

The ChEMBL example includes two logD values. Check the assay and document
before comparing them. The same compound can have results for several
targets. Check `target_id` and `target_organism` before associating a
measurement with a protein. Use `quantity` for a measured value with a
supported unit and `limit` for a bound. `standard_quantity` and
`standard_limit` refer to the standardized fields.

PubChem annotations can be text, ranges or numbers with missing units.
`quantity=None` leaves the complete annotation available. Check
`reference_status` and the contributor's terms before reusing it.
Only the Experimental Properties section is requested. A missing
section and a failed request have different exceptions.

## Liver microsomal clearance

Use `microsomal_clearance=True` for liver microsomal intrinsic clearance
(CLint). Choose `assay_species="human"`, `"rat"` or `"mouse"`. Omit
`assay_species` to read all three preparations. The filter applies only
to clearance when asking for several properties.

```python
import sabueso as sab
from sabueso.tools.db import openadmet

client = openadmet.OnlineOpenADMETClient()
smiles = "smiles:COc1ccc2oc3c(C)c4ccncc4cc3c2c1"
(answer,) = sab.get(
    smiles,
    microsomal_clearance=True,
    assay_species="human",
    openadmet_client=client,
    output="both",
)
print(answer.explain()["summary"])
for row in answer.value or []:
    print(row["species"], row["value"], row["relation"], row["limit"])
```

The same call accepts the native `MolSys` built from this SMILES.
[OpenADMET ExpansionRx v1](https://zenodo.org/records/21504733)
reports **112.1 mL/min/kg** for human liver microsomes in row 53
(`E-0010600`). The [Card and Deck example](decks.md#compare-clearance-by-species)
shows what happens when a species has no reported value.

If you already have the exact source ID, you can skip the PubChem
identity lookup and inspect the original measurements directly.

```python
from sabueso.tools.db import openadmet

entry = openadmet.get_microsomal_clearance("E-0017321")
for item, fact in zip(entry["readings"], entry["assertions"], strict=True):
    print(
        item["species"], item["reported_value"], fact["source_metadata"]["record_path"]
    )
```

The three cells report `< 4.5`, `103.4` and `> 793.6` mL/min/kg,
respectively. A threshold has `value=None`, a `relation` and a quantity
in `limit`. The original row stays in `entry["record"]` even if you
select one species. Use `entry["coverage"]` for missing cells and
indices of readings requiring review.

## Intrinsic estimates and kinetic limits

For [SAMPL7 1.1](https://doi.org/10.5281/zenodo.5637494), the authors
used the [general solubility equation](https://escholarship.org/content/qt3k75582x/qt3k75582x.pdf#page=38)
with melting point and logP. Sabueso reads the SAMPL7 estimate.
For SM28, the [release notes](https://github.com/samplchallenges/SAMPL7/blob/1.1/physical_property/experimental_data/README.md)
document a correction to the intrinsic solubility of compound 14.
The SM27 difference from [Table 1 of the author manuscript](https://escholarship.org/content/qt3k75582x/qt3k75582x.pdf#page=35)
remains unexplained. Keep the cited release with the value.

```python
import sabueso as sab
from sabueso.tools.db import sampl7

(answer,) = sab.get(
    "smiles:CC(=O)NS(=O)(=O)CCc1ccccc1",
    intrinsic_solubility=True,
    sampl7_client=sampl7.OnlineSAMPL7Client(),
    output="both",
)
print(answer.explain()["summary"])
for row in answer.value or []:
    print(row["compound_id"], row["value"], row["method"])
```

SM26 reports 0.0865 mol/L. For [kinetic solubility](decks.md#read-small-molecule-solubility)
use `kinetic_solubility=True` with `openadmet_client`. Each lookup checks the
input and the corresponding public source SMILES separately against
PubChem. A missing or ambiguous identity leaves candidate rows unassigned.

To inspect a source record by its own ID without asking PubChem, use
the source reader directly.

```python
from sabueso.tools.db import openadmet, sampl7

entry = openadmet.get_kinetic_solubility("E-0014104")
print(entry["reading"]["relation"], entry["reading"]["limit"])
print(sampl7.get_intrinsic_solubility("SM28")["record"])
```

`get_records()` on each module returns the full native tables and file
identities. For local reads, point `SnapshotSAMPL7Client` or
`SnapshotOpenADMETClient` at a directory with the original CSVs.
Supply a local `pubchem_client` to the snapshot for Card matching and to
`sab.get` for the input. Without the measurement client the property
stays unqueried. The `solvent` and `temperature` filters apply only to
BigSolDB. A pH stated for stability or distribution cannot qualify
solubility in these tables.

## Solubility measurements

Download the original `BigSolDBv2.0.csv` from the [BigSolDB 2.0 deposit](https://zenodo.org/records/15094979).
Supply its path to the mirror installer. Sabueso checks the published
snapshot against its pinned SHA-256.

```python
from sabueso import mirrors

mirrors.install("bigsoldb", mirror_dir="source-mirrors", from_file="BigSolDBv2.0.csv")
with mirrors.using("source-mirrors", releases={"bigsoldb": "2.0"}):
    (measurements,) = sab.get("smiles:Cn1c(=O)c2c(ncn2C)n(C)c1=O", solubility=True)
    caffeine = msm.convert(msm.systems["caffeine"]["caffeine.sdf"])
    (same_measurements,) = sab.get(caffeine, selection=[0], solubility=True)
```

The getter verifies the compound in PubChem before joining its CID to
BigSolDB. Use `solubility` for experimental solute mole fractions and
`molar_solubility` for the concentrations derived by BigSolDB. Each row
carries its solvent, publication, basis and measurement kind. Temperature
and value are PyUnitWizard quantities. Sabueso reads the concentration
from the original row and leaves missing concentrations unknown.

```python
with mirrors.using("source-mirrors", releases={"bigsoldb": "2.0"}):
    water = sab.get(
        caffeine,
        selection=[0],
        solubility=True,
        molar_solubility=True,
        solvent="water",
        temperature=("298 K", "298.15 K"),
        output="both",
    )
    for key in ("solubility", "molar_solubility"):
        answer = water[key][0]
        print(answer.status, answer.coverage[0].get("selection"))
        for citation in answer.sources:
            row = answer.value[citation.item_indices[0]]
            print(citation.locator, row["temperature"], row["value"])
```

Either filter is optional. Solvent names match the recorded label, ignoring
case and surrounding whitespace. Give one temperature with units for an
exact match, or two bounds for an inclusive range. Sabueso compares
temperatures in kelvin. It keeps every matching row in source order.
For caffeine in water, the interval above includes rows 26581 and 30310.
A request for exactly 298.15 K finds neither row.

With an existing Card, [inspect the next step](decks.md#read-small-molecule-solubility)
to check the CID requirement and repeat the read under the same conditions.

With complete coverage an empty match returns `[]` and `not_stated`.
The reason distinguishes `no_matching_conditions` from
`molar_concentration_not_stated` when every matching concentration is
missing. With some concentrations available, the answer is `partial` and
`coverage[0]["missing_molar_values"]` lists the omitted row locators.
Join the two readings by citation locator within a release. The two lists
can have different lengths. The original rows, including those outside the
filter and the source's LogS column, remain in `coverage[0]["source_rows"]`.

For a PDB input, Sabueso can read the Chemical Component Dictionary entry
for an explicitly deposited nonpolymer component. Its stereochemical
representation still has to agree with the PubChem record before a
measurement can be assigned to that chemical form.

## Output modes

`output="value"` returns values. `output="source"` returns their citations.
`output="both"` returns a `PropertyAnswer` in each slot with the value,
citations, status, coverage and molecular binding. With multiple property
flags, the return value is a dictionary keyed by canonical property name.
Use `answer.explain()` on an individual slot to see its status, reason,
cited sources and [remaining coverage](bioactivities.md#why-is-the-ligand-list-empty).
This step makes no source requests.
`return_indices=True` includes the molecular indices as the first item in
an `(indices, payload)` pair.

The [generated census](decks.md#queryable-properties) lists the direct flags
for each type. `name` applies to both proteins and small molecules.
The [oligomer and interfaces guide](sites_and_interfaces.md#oligomer-and-interfaces)
shows the distinct protein and deposited assembly scopes. The source
policies for offline mode and archive replay also govern direct lookups.
For a verified fragment, the positional properties distinguish sites inside
the fragment from sites represented elsewhere on its parent chain.
[1TCD fragment example](sites_and_interfaces.md#locate-binding-sites-in-an-extracted-fragment)
