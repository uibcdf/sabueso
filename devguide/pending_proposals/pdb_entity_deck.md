---
summary: Build a Deck of source-linked molecular entities from a PDB accession or a native MolSys.
issue: https://git.uibcdf.org/MolI/sabueso/issues/156
status: open
opened: 2026-12-05
verification: inspected
area: [public-api, source-access, deck, interoperability]
---

# Decks of PDB entities

The proposed public entry point supports these calls.

```python
deck = sab.get_deck("pdb_id:1TCD")
deck = sab.get_deck("1TCD")

molsys = msm.convert("1TCD")
deck = sab.get_deck(molsys)
```

The text route describes the deposited entry. The MolSys route describes the
entities represented in the supplied object and records its selection or assembly
when the source establishes it. Both produce an ordered Deck of existing Cards
and an inventory covering every entity declared within the admitted scope.

## 1. Implement the text route in Sabueso

1. Add `get_deck()` as a thin dispatcher. Reuse the PDB query prefixes and the
   resolver's accession validation. `pdb_id:` is the explicit form. `pdb:` and
   `pdbid:` are aliases, and a bare classic PDB accession is recognized here.
   Normalize all four spellings to the same entry before acquisition. Record
   the route and use the existing `pdb:<accession>` reference for its result.
   Give the Deck input its own argument contract so `resolve()` retains its
   existing query domain. Keep MolSysMT optional through DepDigest.
2. Read the entry once through `rcsb.get_entry()`. Retain its revision, source
   receipt, and deposited scope. Build the inventory from native declarations
   and use entry, revision, `entity_id` and the instance IDs to identify each
   record. Order the inventory by its native identifiers for reproducible Deck
   membership. Preserve the author chain labels and label asym IDs as distinct
   fields. Inspect the coverage of each category. For solvent and other
   categories outside the GraphQL response, qualify a matching supplied PDB
   metadata input from `_entity` and `_struct_asym` and retain its receipt
   separately. Match revision and native IDs before combining the records.
3. Resolve the source-declared protein accessions and CCD codes through the
   existing protein and small-molecule Card builders. Begin with their identity
   sources and reuse each resolved Card within the call. Add one ordered Deck
   occurrence per resolved entity. Several chains of one entity share that
   occurrence. Two distinct deposited constructs can reference the same
   captured Card from separate occurrences and retain both declarations.
   Capture the candidates and the outcome for unresolved entities, including
   ambiguous mappings, unsupported components and failed source requests.
4. Give the Deck an explicit entity-inventory kind and keep its inventory in
   versioned metadata. Each row records source support, the resolution outcome
   and, where applicable, the position in the original Deck and the Card pin.
   `Deck.meta["membership"]` is keyed by Card ID, so the entity rows carry the
   occurrence-level links. Derived views keep the original inventory's scope
   when filtering or reordering.
   Verify the inventory, occurrence order and Card pins through JSONL, SQLite
   and the independent saved-Deck reader.

## 2. Receive the MolSys route with MolSysMT

1. Confirm the public MolSysMT surface for the origin of a deposited `MolSys`.
   The mmCIF converter on `1fc0497e9` retains entity and chain identifiers.
   The receiving step still needs a confirmed public binding for the entry
   accession and revision on the returned object. Confirm the existing
   MolSysMT interface or agree an owner-provided one. It must identify the
   source entry and revision, the entities and instances represented, and the
   mapping for any supported extraction or assembly operation. A declared
   assembly in the source catalogue is distinct from the scope selected by the
   caller.
2. Dispatch a single native `MolSys` through the optional integration. Read its
   represented entities and instances through MolSysMT's public API. Use the
   verified origin and mapping to select the corresponding PDB declarations,
   then reuse the text route's resolution and Deck composition. Record the
   observed scope and its correspondence basis. When the origin or mapping is
   unavailable, retain the observable local inventory and explain why each
   unresolved entity lacks a source-bound Card. A conflicting revision or
   ambiguous instance mapping prevents that source join.
3. Qualify the exact two-call workflow from `msm.convert("1TCD")`. Supply the
   frozen coordinate input at the acquisition boundary for the offline test,
   using the actual conversion route and its public origin interface. Also
   check a subset with one chain removed and a MolSys with unverified origin.
   The subset's inventory must represent its actual scope. MolSysMT owns
   coordinates and assembly construction. Sabueso owns the Deck and its
   source-backed resolutions.

## Acceptance

| Case | Expected result |
| --- | --- |
| `pdb_id:1TCD`, `1TCD`, `pdb:1TCD` and `pdbid:1TCD` with the same frozen inputs | Identical entity inventory, Card pins and occurrence order. One TcTIM Card (`P52270`) for entity 1 with chains A and B. The aliases use the same entry acquisition. |
| 1TCD with the matched BinaryCIF metadata and with GraphQL alone | Record the water entity when covered by the deposit metadata. The GraphQL-only run states the missing coverage. Use the frozen revision 1.4 files and their separate fingerprints. |
| Public complex with several protein identities and a ligand | Verify source mappings, repeated chain instances and at least one unresolved component. A separate test with two constructs pointing to one canonical Card verifies both original occurrences. |
| Full 1TCD MolSys and a verified subset | The full MolSys and text routes agree on the shared, source-bound inventory. The subset retains only represented instances, with its verified source mapping. |
| Malformed input, unverified origin, revision mismatch or ambiguous join | Refuse malformed inputs before contacting a source. Mark unverified local entities and record refusal of conflicting joins. |
| Save and reopen | Restore the exact entity inventory, Card pins and occurrence links with acquisition disabled. |

Deliver the text route and its offline tests first in Sabueso. Run the MolSys
receiving separately in `MolI_dev@3.14` using the supported MolSysMT origin
interface. Document the two-call workflow with the check for entry, revision
and scope agreement. The alias proposal in MolSysMT is tracked independently
of the origin interface.
[Sabueso #156](https://git.uibcdf.org/MolI/sabueso/issues/156) ·
[MolSysMT #717](https://git.uibcdf.org/MolI/molsysmt/issues/717) ·
[1TCD capture](../../temp_data/rcsb_structural_context/capture.json) ·
[Structural correspondence](structural_journey_acceptance_20261104.md#public-tctim-correspondence-journey--2026-11-05-utc)
