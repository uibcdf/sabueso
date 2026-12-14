# Read properties directly from molecular inputs

Use `sabueso.get` to ask for named properties of a molecular system or a source
record. The direct getter shares the property names and readers used by Cards
and Decks. It consults the sources needed for the requested properties.
List the supported flags before choosing an input. These calls perform no
source requests.

```python
import sabueso as sab

sab.list_properties(direct=True)
sab.list_properties(direct=True, card_type="protein", include_aliases=True)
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
representation, including charge, isotope and stereochemistry. Each logP
reading retains its method when stated. Molecular weight and topological
polar surface area (`tpsa`) are PyUnitWizard quantities. The record can also
supply `inchikey`, `isomeric_smiles`, `hydrogen_bond_donors` and
`hydrogen_bond_acceptors`. These fields work independently of the optional
BigSolDB snapshot. When the snapshot is unconfigured, a combined request
returns `not_queried` for solubility and preserves verified PubChem answers.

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
BigSolDB. The rows carry the reported solvent, publication, temperature
and solute mole fraction. The two quantities use PyUnitWizard. A fully
consulted dataset with zero rows for a verified compound gives an empty
list in that molecule's cell.

For a PDB input, Sabueso can read the Chemical Component Dictionary entry
for an explicitly deposited nonpolymer component. Its stereochemical
representation still has to agree with the PubChem record before a
measurement can be assigned to that chemical form.

## Output modes

`output="value"` returns values. `output="source"` returns their citations.
`output="both"` returns a `PropertyAnswer` in each slot with the value,
citations, status, coverage and molecular binding. With multiple property
flags, the return value is a dictionary keyed by canonical property name.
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
