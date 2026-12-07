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
for member in deck.explore().overview().items():
    print(member.context["entity_occurrence"])
```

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
