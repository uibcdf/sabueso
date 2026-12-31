# Quickstart

Use the development walkthrough for direct queries, molecular Cards and
shared Tiles. The public 0.14.0 package supports the separate protein
resolution and storage examples below.

For an offline example, [follow a protein question through its sources](protein_questions.md).
Read one tested form, inspect the two TIMs and reopen the exact comparison.

## Development walkthrough

### Your first Card

In a development notebook with network access, start with the UniProt
accession of *Trypanosoma cruzi* triosephosphate isomerase.

```python
import sabueso as sab

card = sab.get_card("P52270")
card
```

Read the identity, organism and canonical sequence length. Expand
**Browse properties** for the names and descriptions supported by this
type. In a terminal use `print(card)` and `card.list_properties()`.
Displaying a Card, Deck or Tile makes no source requests. A property
can be available for the type even when the Card lacks a value.

```python
sequence = card.get(canonical_sequence=True, output="both")
print(len(sequence.value), sequence.sources[0].record_id)

answer = card.get(binding_affinities=True, output="both")
print(answer.status, answer.explain()["summary"])
```

Stored site annotation counts refer to annotation records. Several
annotations can describe the same site, and the annotations may leave
the ligand unspecified. For a source marked `not queried`, inspect
`card.plan_enrichment(binding_affinities=True)` before requesting more data.
To try the whole example offline, open
{download}`the first look notebook <../../../examples/user_journeys/first_look.ipynb>`
inside the checkout. It uses the bundled records and connects the protein
to its deposited copies in 1TCD. The optional second part shows
[why a site filter can hide a Kd](bioactivities.md#did-the-site-filter-hide-a-measurement)
and how to recover the measurement and its citation.

### Locate the active residues in a MolSys

With MolSysMT and network access, ask for the active sites on each
protein copy in 1TCD.

```python
import molsysmt as msm

molsys = msm.convert("pdb_id:1TCD")
deck = sab.get_deck("pdb_id:1TCD")
sites = deck.proteins.site_table(molecular_system=molsys, site="active")
sites.placements()
```

The bundled 1TCD model has two copies. UniProt H96 maps to MolSysMT
groups 92 and 341, and E168 to groups 164 and 413. Use the
{download}`offline notebook <../../../examples/user_journeys/native_sites.ipynb>`
to verify the groups in MolSysMT, inspect the source and compare
[a model without the deposit](decks.md#reading-native-positions).

### From a direct query to a saved Deck

In a current editable checkout with MolSysMT, run this from the repository
root. The example uses the bundled public 1TCD data offline.

```bash
python -m examples.user_journeys.direct_to_deck
```

The two protein copies at molecule indices 0 and 1 both map to P52270.
The Deck has one protein Card with a 251-residue canonical sequence.
Its second Card represents water. In the preview, `[0]` and `[1]`
index `deck.cards`. The two deposited protein chains belong to the
first Card. A deposited chain count alone cannot establish the
biological assembly.
The experimental method belongs to the entry Tile. Reopening the Deck
recovers the detailed answer and the exact entry pin.

```{literalinclude} ../../../examples/user_journeys/direct_to_deck.py
:language: python
```

### Reuse responses when building a Deck

When the first answer leads to a broader question, use one retrieval
archive for both calls. This version uses the standard source clients.
Choose a freshness window for your project. The hour here is an example.

```python
from datetime import timedelta
import sabueso as sab

archive = sab.RetrievalArchive("responses.sqlite")
with archive.reusing(timedelta(hours=1)), sab.attribution() as run:
    indices, copies = sab.get(
        "1TCD",
        selection='molecule_type == "protein"',
        return_indices=True,
        canonical_sequence=True,
        output="both",
    )
    deck = sab.get_deck("pdb_id:1TCD")

for record in run.acquisitions:
    print(
        record["source"],
        record["operation"],
        record["access"],
        record["network_attempts"],
    )

store = sab.KnowledgeStore("knowledge.sqlite")
pin = store.save_deck(deck, "deposit")
original = store.load_deck(pin)
```

In the offline control with an empty archive, the first call requests
the model, entry and header from RCSB and P52270 from UniProt. The Deck
uses those four responses again. Each of its four operations reports
`reuse` and zero network attempts. A different query, expired response
or provider failure can change those counts. The example above this
section uses fixture clients that read files directly.

The same UniProt assertion supports both copies and the protein Card.
Each citation identifies its own capture. Keep the saved Deck pin for
exact reopening. To obtain new responses, open a `recording()` context
and build a new Deck. See [archive modes and failures](storage.md#what-was-downloaded).

Use `sab.list_properties(direct=True)` to discover which flags a direct
query accepts. Try [`sab.describe_property("reported_ligands")`](decks.md#how-can-i-get-a-property)
to inspect its sources and [explain an empty answer](bioactivities.md#why-is-the-ligand-list-empty).
See {doc}`direct_properties` for additional inputs and
{doc}`decks` to explore a captured subject.

For ligands, sites, mutations and enzyme activity,
[choose a protein table](bioactivities.md#choose-a-protein-table).
Print the table for a preview, open a full row by index and use
`rows.explain()` to check its scope and [find missing records](bioactivities.md#what-would-complete-this-comparison).

## Install

Sabueso is distributed through the `uibcdf` conda channel, for Python 3.11–3.14:

```bash
conda install -c uibcdf -c conda-forge 'sabueso>=0.10.0'
```

Published 0.14.0 has recorded Linux, Apple Silicon macOS (arm64) and Windows
qualification. Development after the 0.17.0 source tag uses local Linux
checks. Native Windows testing is deferred. macOS support is temporarily suspended
under [#194](https://github.com/uibcdf/sabueso/issues/194), reviewed before each
later release and restored only after qualification. Intel macOS remains outside
the supported matrix.

pandas is optional, for tables as DataFrames: `conda install -c conda-forge pandas`. To
work on Sabueso itself, see *Developers*.

## Resolve a protein

`sabueso.resolve` takes an identifier, or a name and an organism, and returns the card
with the resolution that explains it:

```python
import sabueso
from sabueso.resolver import EntityQuery

card, resolution = sabueso.resolve(
    EntityQuery(name="triosephosphate isomerase", organism=9606)
)
print(resolution.status, card.id)  # resolved sabueso:protein:uniprot:P60174
print(resolution.decision["rules"])  # why this entry: ['preference:prefer_reviewed@1']
for finding in resolution.decision["identity_audit"][:3]:
    print(finding["finding"], finding["refs"])  # entries that could be mistaken for it
```

If several entries match and no rule decides, the status is `ambiguous`: Sabueso never
picks one silently. See {doc}`resolving`.

## Ask for more knowledge

Options add knowledge from more sources. A profile names a versioned set of them:

```python
card, resolution = sabueso.resolve(
    "P60174",
    profile="structural_baseline@1",  # structures, interfaces, sites, ChEMBL
    taxonomy=True,
    predicted_structures=True,
)
print(card.quality["enrichments"])  # what each source added, or why it did not
```

## Read what the card knows

```python
card.get("names.canonical_name")  # {"value": ..., "source_assertion_ids": [...]}
sa_id = card.get("annotations.subunit")["source_assertion_ids"][0]
# who says it, from which release, with which evidence
card.source_assertion_store.get(sa_id)

card.knowledge_state()  # known, conflicting, not stated, not queried, unavailable
card.structures()  # experimental structures, with construct, mutations and state
card.oligomer()  # subunit, assemblies and interfaces
card.bioactivities()  # measurements, grouped across sources, with derived classes
card.literature()  # the publications behind the statements

rows = card.table("structures")  # any view as flat rows
df = sabueso.to_dataframe(rows)  # quantities stay quantities
```

## Compare two proteins

```python
from sabueso.core.deck import Deck

focus, _ = sabueso.resolve("P52270", structures="all")
other, _ = sabueso.resolve("P60174", structures="all")
diff = focus.compare_knowledge(other)  # what both state, what only one does
# structures side by side, by state
inventory = Deck([focus, other]).structure_inventory()
```

## Keep it, and cite it

```python
store = sabueso.KnowledgeStore("knowledge.db")
ref = store.save(card, note="baseline")
print(ref)  # sabueso:protein:uniprot:P60174@sha256:… names this exact state
same = store.load(ref)  # read back exactly, whatever happens to the card later
```

## Query a source directly

Every database module also returns its raw records, with the release and retrieval
date, without building a card:

```python
from sabueso.tools.db import uniprot

entry = uniprot.get_entry("P60174")
print(entry["version"], entry["retrieved_at"], entry["record"]["primaryAccession"])
```

## Next steps

- {doc}`concepts` for cards, SourceAssertions, conflicts and quantities.
- {doc}`structures`, {doc}`bioactivities` and {doc}`literature_and_curation` for what a
  protein card knows.
- The showcase notebook for a full worked example.
