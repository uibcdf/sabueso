---
summary: Build Decks from PDB entry declarations or the entities in a native MolSys.
issue: https://git.uibcdf.org/MolI/sabueso/issues/156
status: open
opened: 2026-12-05
verification: inspected
area: [public-api, source-access, deck, interoperability]
---

# Decks from PDB entries and MolSys

The proposed public entry point supports these calls.

```python
deck = sab.get_deck("pdb_id:1TCD")
deck = sab.get_deck("1TCD")

molsys = msm.convert("1TCD")
deck = sab.get_deck(molsys)
```

The text route describes the named PDB entry and its declared entities. The
MolSys route describes the entities represented in the supplied topology.
Both return one Deck occurrence per captured entity. Two Decks can contain the
same molecules and still differ in origin, observations and supporting sources.
When both routes resolve an entity to the same molecule, they use the same
Card ID. Each Deck pins the Card revision supported by its own capture.

In the [Card, Deck and Tile design](card_deck_tile_transition.md), the PDB
entry is a Tile. It can be opened directly or through each associated Card.
Only the molecular entities represented in the input count toward Deck membership.

## Result contract

- A successful build returns a `Deck`. Every captured entity has a Card and an
  inventory row with its native declarations, resolution outcome and reasons.
  A Card can use a local subject when external resolution is unavailable.
  An empty captured inventory yields an empty Deck.
- Refuse malformed or unsupported input before acquisition. For a valid text
  query, preserve `RecordNotFoundError` and `ConnectorError` when the entry
  itself cannot be read. Record failures of individual Card resolutions on
  their inventory rows and retain the successful members.
- The default PDB call asks for all deposited molecular entities. Report
  whether the inventory is complete, and the source and scope behind that
  assessment. When only part of the inventory can be recovered, return the
  captured members and the reason. An empty category is source-stated absence
  only when the source enumerates it.

## Shared Cards and structural context

Start with the usual molecular builder and source profile for the resolved
identifier. In `get_deck("1TCD")`, the requested deposit is already a source
for the build. Use its captured declarations wherever their subject and scope
support them. Preserve each original assertion and its source locator,
including corroborating or conflicting statements. The example below uses
the [frozen UniProt record](../../temp_data/P52270.json), the
[frozen RCSB entry](../../temp_data/rcsb_structural_context/rcsb/1TCD.json)
and the [observations from the supplied MolSys](#2-build-a-deck-from-the-supplied-molsys).

| Where the information belongs | Example in the two readings of 1TCD |
| --- | --- |
| Molecular Card | UniProt supplies the 251-residue canonical sequence and seven PDB references for `P52270`. A deposit can contribute a fact about that same molecule or add support to an existing Card field or relationship. |
| PDB entry Tile | The method (X-ray diffraction) and resolution (1.83 Å) describe the experiment. The PDB Deck retains the requested Tile at the revision it read. |
| Protein–entry relationship | RCSB maps deposited entity 1, chains A and B, to UniProt positions 3–251. Retain the participating chains, range and original assertion on that association. Make them available when reading the protein from the PDB Deck. |
| Deck occurrence | The PDB occurrence points to the deposit and its entity with a declared 249-residue construct. The MolSys occurrence records the represented entity and the observed chains (248 residues in A, 249 in B). Its deposit of origin is unspecified. |

Both resolved protein Cards have ID `sabueso:protein:uniprot:P52270`.
Identical Card content produces the same `pinned_ref()`. Adding a supported
molecular value or a new source assertion to the Card produces a different
pin for that ID, even when the selected value agrees. Additional information
held solely on the Tile or occurrence can enrich the Deck reading while the
Card pin stays the same. [Card snapshot semantics](../../sabueso/core/snapshot.py)

Other PDB entries, diseases and molecular partners stay as references until
requested or needed by a query. Opening `1TCD` later through a resolved
protein in a MolSys Deck supplies a source for that later reading. The saved
Deck still identifies the supplied object as its input and reopens its original
member pins. [When to open an association](card_deck_tile_transition.md#when-to-open-a-related-card-or-tile)

The [entity resolver decision](../archive/entity_resolver.md#decisions-2026-09-23)
established the PDB record's own subject and its relationships.
[Sabueso #2](https://git.uibcdf.org/MolI/sabueso/issues/2) tracks the history
of access to that record across molecular Cards.

## 1. Implement the text route in Sabueso

1. After the public RCSB reader and in-memory Tile, add `get_deck()` as a
   thin dispatcher. Reuse the PDB query prefixes and the resolver's current
   four-character lookup grammar (`[0-9][A-Za-z0-9]{3}`, full match).
   `pdb_id:` is the explicit form. `pdb:` and `pdbid:` are aliases, and a
   bare classic PDB accession is recognized here.
   Normalize all four spellings to the same entry before acquisition. Record
   the route and use the existing `pdb:<accession>` reference for its result.
   Give the Deck input its own argument contract so `resolve()` retains its
   existing query domain. Test a mixed-case ID, a malformed prefix that
   triggers zero requests, and the existing valid lookup of an absent
   `pdb:0ZZZ`. Dispatch text before importing MolSysMT. Register MolSysMT
   with DepDigest for the native branch and test the text route with that
   import blocked. The initial PDB input selects the deposited entry. An
   assembly declaration can be read without changing the membership scope.
2. Obtain one logical entry capture through the public RCSB module. Reuse its
   GraphQL record for the Tile, entity mappings and Card builders. When this
   projection omits deposited categories, use the same module's header reader
   to complete the inventory as described below. Both the focused getter and
   the explorer of the full source result call this parser. Keep a receipt
   and native locators for each contributing record.
3. Resolve the source-declared protein accessions and CCD codes through the
   shared Card builders. For each resolved subject, combine its normal sources
   with applicable statements from the already captured entry before pinning
   its Card. Reuse that revision across occurrences of the same subject.
   Link each occurrence to its own deposited entity and chain mapping. Several
   chains of one entity share an occurrence. Two distinct deposited constructs can
   reference the same captured Card from separate occurrences and retain
   both declarations. Build a local Card for captured entities without a
   resolved match, including solvent when covered. Deliver the shared local
   molecular Card representation here, since the first PDB example already
   needs a water Card. Preserve its declared kind and native entity identifier.
   A chimeric construct mapped only by segment receives one local Card with
   all reported ranges and candidates. A source assignment covering the whole
   construct can resolve it to a canonical subject.
   An external identity requires a source-supported link to the declared entity.

### Obtain the deposited inventory

Read the PDBML header from `https://files.rcsb.org/download/<id>-noatom.xml.gz`
through the shared source transport. The Python standard library can decompress
it and read the XML categories. Apply byte limits to the downloaded and
expanded input. Record the source, entry ID, revision and original digest.
Use `entity` for membership, `struct_asym` for label asym IDs,
`entity_poly` and `pdbx_entity_nonpoly` for declared types and component IDs.
Read the applicable polymer, nonpolymer or branched scheme for author labels
where supplied. Repeated instance rows are grouped under their native entity.
Order numeric entity IDs numerically and retain their source spelling.
[RCSB file download service](https://www.rcsb.org/docs/programmatic-access/file-download-services)

Compare the entry ID and latest `pdbx_audit_revision_history` with the
captured GraphQL `rcsb_accession_info` before combining them. Check the
entity IDs and mappings they both report. A missing or conflicting revision,
inconsistent rows or an unavailable header leaves the captured GraphQL
members available with an explicit coverage gap. An archived result reopens
without fetching a newer revision.

The 2026-12-06 review read both public headers in memory with the Python
standard library. Both had zero atom-site rows.

| Entry and revision | Declared entities | SHA-256 of the observed gzip |
| --- | --- | --- |
| `1TCD` 1.4 | Entity 1 is polymer (A/B), entity 2 is water (C/D). | `28cd76d180497dda04406810b9e4f0573d58ffffe5fd93b1479ab0fba2b7e7b7` |
| `4HHB` 4.3 | Two polymers, HEM, PO4 and water. Entity 3 is HEM with label asym IDs E/G/H/J. | `b22f48ba37662d76cb5065283b79fb711e8cf6d0a865d5aec68d2039488d08d7` |

For the implementation, freeze the matched headers and the
complementary `4HHB` source records with their original digests and
[fixture notices](../../temp_data/NOTICE.md). For `1TCD` use the
[revision-bearing GraphQL fixture](../../temp_data/rcsb_structural_context/rcsb/1TCD.json)
and compare the result with the independent [BinaryCIF capture](../../temp_data/rcsb_structural_context/capture.json).

### Build and pin a local molecular Card

Reuse `build_card_from_mapping(..., card_id=...)` for a molecule whose
canonical identity is unresolved. Scope the local subject to the input
capture and native entity key. For a PDB entry use its normalized accession
and matched revision or captured record identity. For a native object assign
the capture an identifier once and persist it with its observations. Entity
names, sequences, filenames and mutable array positions cannot identify an
independent capture. When a native ID is missing or repeated, distinguish
the original rows inside that capture and record the ambiguity.

Keep the native kind and literal declarations with their sources. Use the
aggregator's `entity_subjects` check for molecular fields. A deposit or
construct assertion can support a relationship while retaining its native
subject. Check the local water Card in the [aggregator](../../sabueso/core/aggregator.py),
the normal Card reader and the store. Schema 0.3.14 already has a frozen
Card. Any extension to its fields or kind vocabulary goes through the next
unpublished schema, migration, shape and field-path documentation under the
[schema policy](../SCHEMA.md). Repeat the original capture after reopening,
the four PDB spellings on fixed inputs, and two unrelated native captures
whose entities share a name.

## 2. Build a Deck from the supplied MolSys

1. Accept one native `MolSys` with a topology through the optional integration.
   Use `msm.get(..., element="entity")` to capture native entity IDs, names,
   types and represented chain and molecule instances. Retain the supplied
   group names and the chain IDs and names. For proteins, use the MolSysMT
   sequence projection on each represented chain and record the versioned
   derivation from its ordered groups. The result describes the observed
   sequence of that chain. The object is the input for this route.
2. Resolve identity with the available descriptors and supporting records.
   Names, component labels and observed sequences can seed lookups. Use
   `sabueso.tools.sequence.find_protein_candidates()` for exact sequence
   candidates. Qualify a candidate search for partial chain sequences as a
   separate case. Attach an external identity only when a source supports its
   correspondence to the local subject. A resolved identity selects the
   canonical Card ID. Pin the revision built from the available molecular
   sources. The Deck occurrence holds the observed sequences and has an
   unspecified deposit of origin.
3. When identity resolution is inconclusive, build a local Card with a stable
   reference scoped to the capture and its native entity key. Support literal
   fields with SourceAssertions citing the captured topology and retain the
   candidate outcomes. Reuse the local Card representation from the text
   route. Retain the native molecule type for water, lipids and other
   components under the normal Card schema policy.

An offline probe ran the public conversion and selection routes on editable
MolSysMT `1fc0497e9` in `MolI_dev@3.14`. The `1TCD` input was byte-identical to
the [frozen BinaryCIF](../../temp_data/rcsb_structural_context/capture.json).
The object exposes entity 1, triosephosphate isomerase, with protein chains A
and B and observed sequences of 248 and 249 residues. Entity 2 is water
(`HOH`) with label IDs C and D and author labels A and B. Extraction by
`chain_id == 'B'` retains entity 1 and chain B and renumbers its chain index.
Extraction by `chain_name == 'B'` retains the water chain with label ID D as well.

The frozen `P52270` Card stores the 251-residue canonical sequence and seven
UniProt PDB cross-references, including `1TCD`. The frozen RCSB entry explicitly
associates deposited entity 1 with `P52270`. Its declared alignment starts at
UniProt position 3 and spans 249 positions. This supplies the identity basis
for the text route. The chain sequences extracted from the native object both
have different lengths from that canonical sequence. An offline check with
`resolve("P52270")` reproduced the same pin twice using UniProt. Adding
`structures=["1TCD"]` kept the Card ID and gave its existing `has_structure`
link both UniProt and RCSB support. That additional assertion changed the
Card pin. [Current relationship mapping test](../../tests/core/test_structures_offline.py)

For the native identity test, construct the object first, then give Sabueso
only that object. Its entity table supplies ID, name and type. The protein
name in this example is `TRIOSEPHOSPHATE ISOMERASE`. Check the molecular
identity step with the deposited mappings and input filename unavailable.
Record the independent source statement if a molecular identity is resolved.
In its absence the expected result is a local protein Card. A single
candidate, even an exact full sequence match, does not establish identity
under the existing sequence contract. The positive test must exercise
resolution from the input. Calling the two Card builders with a preselected
accession tests only reuse of the canonical snapshot.
[Sequence candidate contract](../../sabueso/tools/sequence.py)

## Identifying molecules when the entity name is missing

An entity name is an optional search clue. Start from the selected entity in
the supplied object. Keep its native ID, represented chains or molecular
instances, and the scope of the observations. A candidate report should say
which references were searched, what matched, what differed and why a
canonical Card could be assigned. Source records support what the reference
says. An alignment or a descriptor computed from the input is a derived
comparison. An unresolved entity still has a local molecular Card.

### Responsibilities of Sabueso and MolSysMT

MolSysMT owns the observations and comparisons that can be made on supplied
molecular systems. The native Deck builder reads entity and chain IDs, types,
names and ordered groups through its public API. It uses MolSysMT to project
and align chain sequences, inspect the selected chemical state, and export a
represented ligand to RDKit. Given two fully described chemical graphs,
`msm.chemical_states.get_atom_correspondences()` can compare them and return
candidate atom maps with the scope of the comparison. [MolSysMT atom correspondences](https://git.uibcdf.org/MolI/molsysmt/src/commit/1fc0497e97b3995a206c7fab6a416b84784938eb/molsysmt/chemical_states/get_atom_correspondences.py)

Sabueso owns the step from those observations to a scientific record. It
chooses the reference collection and query, evaluates candidates, and records
which source supports an assignment to the local entity. For a protein it
can compare the observed chains with UniProt references. For a ligand it can
compare the supported chemical form with a CCD or PubChem record. The Deck
occurrence retains the observations, comparison rule, alternatives and basis
for choosing a canonical Card or keeping a local Card. A PDB ID on a reference
protein belongs among that Card's known entries. A Deck built from a named
PDB entry records that deposit as its origin. A Deck built from the supplied
MolSys leaves the deposit of origin unspecified.

### Protein sequences

1. Extract the observed sequence for each protein chain. Retain its residue
   numbering, gaps, unknown or modified groups and the sequence projection
   used. Compare chains separately so a missing residue on one chain stays
   visible. Use a taxon, accession or isoform only if its origin is known.
2. For an exact full sequence, reuse Sabueso's `find_protein_candidates()`.
   It looks up the checksum in UniParc, compares the full strings in the
   archive and current UniProtKB records, and reports alternatives and search
   limits. Its present scope covers canonical sequences. Several records,
   including proteins from different organisms, can have the same sequence.
   [Sabueso implementation](../../sabueso/tools/sequence.py) · [UniParc](https://www.uniprot.org/help/uniparc)
3. For incomplete chains, search for exact stretches and align the candidates.
   MolSysMT exposes `get_sequence_alignment()` and `get_sequence_identity()`
   under `msm.topology`. The Biopython aligner used here allows free terminal
   gaps. MolSysMT's identity percentage uses the query length. Report matched
   residues, substitutions, gaps, and coverage of both query and reference.
   Retain alternative placements if they change an assignment. For a larger
   versioned FASTA collection, MMseqs2 or BLASTp can retrieve candidates for
   that comparison. [MolSysMT alignment](https://git.uibcdf.org/MolI/molsysmt/src/commit/1fc0497e97b3995a206c7fab6a416b84784938eb/molsysmt/topology/get_sequence_alignment.py) · [Biopython](https://biopython.org/docs/latest/Tutorial/chapter_pairwise.html) · [MMseqs2](https://github.com/soedinglab/MMseqs2)
4. Two public services answer different questions. BLAST against UniProtKB
   retrieves protein sequence records and can be restricted to reviewed
   Swiss-Prot. RCSB PDB sequence search uses MMseqs2 and can return deposited
   polymer entities when scoped to experimental entries. SIFTS supplies
   residue-level UniProt mappings for known PDB entries. A mapping found on a
   search hit describes that hit. The input MolSys keeps its own provenance.
   [UniProt BLAST](https://www.ebi.ac.uk/training/online/courses/uniprot-exploring-protein-sequence-and-functional-info/how-to-use-uniprot-tools-clone/blast-sequence-similarity-searching/) · [RCSB Search API](https://search.rcsb.org/) · [SIFTS mappings](https://www.ebi.ac.uk/pdbe/docs/sifts/quick.html)

**Offline check.** We removed the entity names from the public `1TCD` MolSys.
For each observed chain we searched all 13 top-level `temp_data/*.json`
UniProt records with a primary accession matching the filename and a sequence.
The comparison received only the chain sequence. We ranked the existing
MolSysMT alignments by identical residues divided by query length, then by
paired residues divided by reference length. Both references below are 251
residues long. `P52270` was the only reference in that set to contain each
entire observed chain as a contiguous string.

| Observed chain | Match to `P52270` | Canonical range and coverage | Next candidate, `Q4DV43` |
| --- | --- | --- | --- |
| A | 248 of 248 identical | 4–251, 98.8% | 244 of 248 identical |
| B | 249 of 249 identical | 3–251, 99.2% | 245 of 249 identical |

This corroborates `P52270` within the 13 examined records. The two chains
cover overlapping portions of the same protein. The control records `P60174`
and `P60175` have identical full sequences and different source taxa. A
sequence match alone would leave that choice open. An independent molecular
assignment tied to the input can resolve the canonical Card. [Frozen entry](../../temp_data/rcsb_structural_context/capture.json) · [Ambiguity control](../../tests/tools/test_sequence_candidates_offline.py)

When both a name and an organism are available for the input entity, Sabueso
also has a source-backed name-and-taxon route. With the observed enzyme name,
an independently supplied TaxID `5693` and preference policy disabled, the
frozen UniProt query for that exact taxon resolves `P52270`. Including
subtaxa returns both `P52270` and `Q4DV43` as candidates. Retain the taxon's
origin and the chosen scope. A taxon read from a sequence hit is a property
of the hit. [Name-and-organism resolver cases](../../tests/core/test_entity_resolver_offline.py)

### Small-molecule graphs

1. Select the whole molecular entity. Read the elements, connectivity, bond
   orders, formal charges, isotopes and stereochemistry available from the
   topology and its chemical state. Preserve disconnected fragments, any
   covalent links across the selection and the hydrogen or protonation
   information supplied. A declared CCD code supplies a candidate even when
   the entity name is blank. A generic residue label or coordinates with
   missing bond orders leave the chemical assignment open.
2. With sufficient chemistry, use the public MolSysMT conversions from
   native MolSys through `rdkit.Mol` to `string:smiles`. MolSysMT owns
   descriptor calculation and validates the declared graph and stereo.
   The native exporter requires a chemical state. Qualify the reference state first.
   For any other state, verify that the exported graph corresponds to the
   state recorded on the occurrence. For each feature that distinguishes
   the candidates, record its value and whether its origin is declared,
   inferred or unknown. Keep the assignment open when it depends on a
   distinction the input cannot support.
   The full Standard InChIKey can index a local CCD capture. Compare the
   source's full InChI or chemical graph at the same level of detail.
   Connectivity alone leaves stereoisomers together. Standard InChI also
   normalizes some tautomers, so retain the supplied chemical state on the
   occurrence. When stereochemistry is unspecified, a source may identify a
   compound at that level. Assignment of a specific enantiomer needs its
   own support. [MolSysMT exporter](https://git.uibcdf.org/MolI/molsysmt/src/commit/1fc0497e97b3995a206c7fab6a416b84784938eb/molsysmt/form/molsysmt_MolSys/to_rdkit_Mol.py) · [wwPDB Chemical Component Dictionary](https://www.wwpdb.org/data/ccd) · [InChI interpretation](https://www.inchi-trust.org/technical-faq/)
3. Sabueso already resolves `smiles:` and `inchi:` through PubChem's
   structure-to-CID lookup. It reads the returned compound and builds a Card
   at its source-stated standard InChIKey. UniChem can link that identity to
   records such as ChEMBL and PDB CCD. PubChem also offers explicit identity
   modes for connectivity, stereo and isotopes. RCSB can return chemical
   component definitions for a SMILES or InChI search. Even its
   `graph-exact` mode can include substructure matches. Fingerprint scores
   and substructure hits belong in the candidate list. Verify the complete
   relevant representation before assigning a Card. [Sabueso resolver](../../sabueso/tools/card/small_molecule.py) · [PubChem PUG REST](https://pubchem.ncbi.nlm.nih.gov/pcfe/docs/markdown/pug-rest.md) · [UniChem](https://www.ebi.ac.uk/unichem/) · [RCSB chemical matching](https://search.rcsb.org/)

**Offline check.** We converted the two lactic acid enantiomers and a third
input with unspecified stereochemistry to native MolSys objects, erased their
entity names, then exported them to RDKit. All three had formula `C3H6O3` and
the same connectivity block. Their three full InChIKeys were distinct and
survived the round trip. In a separate control, a native object built from
the public CCD descriptor for `BTS` matched only `BTS` in the frozen
`BTS`, `PGA`, `SO4` dictionary. A native round trip from the saved PubChem
InChI also reproduced the descriptor that `sab.resolve()` resolved to the
Card for CID `5978`. These controls test transport and source-backed lookup
from fully described inputs. [CCD input](../../temp_data/pdb_ccd/BTS.json) · [PubChem responses](../../temp_data/pubchem/structures.json) · [Structure resolution cases](../../tests/core/test_structure_input_offline.py)

**Bond orders in a native object.** Use
`msm.physchem.get_chemical_readiness()` on the same atom selection and
chemical state as the comparison. It reports stored values, their coverage
and any bonds crossing the selection. In an offline check using MolSysMT's
public caffeine SDF, all 21 single and four double bonds survived conversion
to a native MolSys and matched the file by atom pair. The report marked all
25 connections as explicit and the origin of all 25 order values as
`unassessed`. If a choice between records depends on a bond order with
unknown support, keep its stored value on the occurrence and
return the candidates with that reason. MolSysMT owns the request to expose
the origin when its reader or producer knows it. The PDB builder, protein
comparisons and ligand cases with independent support can proceed now.
[MolSysMT readiness report](https://git.uibcdf.org/MolI/molsysmt/issues/197) · [MolSysMT bond-order request #718](https://git.uibcdf.org/MolI/molsysmt/issues/718)

The Deck builder retains the full input and reference isomeric SMILES in
`native_pubchem_isomeric_smiles@1`, with the exact source assertions when
there is a single source-backed candidate. The three lactic acid inputs
produce three distinct queries. Removing a single order stops the lookup
and preserves the partial chemistry on the occurrence. The complete CID
`5978` example compares equal to the PubChem reference, with a local Card
until an independently supported assignment is supplied. The reader can
open the exact retained PubChem Card via `Deck.candidate_card(ref)` even
after saving and reopening the Deck with its original local member.
[Native acceptance cases](../../tests/core/test_tile_transition_acceptance_offline.py)

**Implementation order.** First expose the local sequence comparisons and
chemical matches on the corresponding Deck occurrence, with a named rule,
source versions, returned alternatives and the reason for the resolution.
Let a reader open a candidate's canonical Card while retaining the original
local Deck occurrence. Exercise complete, ambiguous and insufficient inputs.
Then qualify an optional larger search against a versioned shared index or a caller-selected
remote service. A network request transmits the sequence or chemical
descriptor, so record the selected provider and query scope. Indexes used by
the team belong in the [shared development data](../README.md#shared-development-data).
The `sequence_references=` input already accepts a caller-supplied catalogue.
Each comparison keeps the count and digest of the catalogue, the source record
and version when supplied, and separate query and reference coverage.
The checks above used public fixtures with socket connections disabled,
Python 3.14.10, Biopython 1.88 and RDKit 2026.09.2. MolSysMT classifies the
`biopython.Seq` conversion used here as Tier 2. BLAST+ and MMseqs2 were
absent from the checked environment's executable search path.

## Deck membership and persistence

Give the Deck an explicit entity-inventory kind and bind the versioned
inventory to the ordered member pins of the original Deck. Keep the source
support and resolution outcome on each row, with an original member position
and Card pin for each built Card. Those links belong to the original capture
because `Deck.meta["membership"]` is keyed by Card ID and generic
`Deck.filter()` and `Deck.sort()` can change positions. A derived Deck retains
the inventory and links as original provenance. Carry the selected original
positions through those operations, including when two occurrences have the
same pin. Expose the corresponding entity row through
`deck.explore().overview().items()[i].context` for the new inventory kind.
Its original position, native entity key, instance IDs, Card pin, resolution
and supporting source references must survive a reorder and offline reopen.
Preserve the existing ID-based membership view for older Decks. Verify the
entity-to-member binding on build and on reopen through JSONL, SQLite and
the independent saved-Deck reader. Keep the supporting source or topology capture in the saved
payload. The acquisition trace records the incoming request and runtime access.

## Acceptance

| Case | Expected result |
| --- | --- |
| `pdb_id:1TCD`, `1TCD`, `pdb:1TCD` and `pdbid:1TCD` with the same frozen inputs | Identical entity inventory, Card pins and occurrence order. The Card for entity 1 holds the 251-residue canonical sequence of `P52270`. The Deck presents the requested `1TCD` context with chains A and B alongside it. The aliases use the same entry acquisition. Run with network access disabled and MolSysMT unavailable. |
| Follow a member's PDB reference | Build the `1TCD` Deck and list the seven PDB references on its protein Card. Verify that the entry reader was called only for `1TCD`. Open `1SUX` explicitly and verify that it is the only additional entry read. The original Deck still contains the protein and water. [Frozen 1SUX entry](../../temp_data/rcsb/1SUX.json) |
| Default 1TCD call, then missing or mismatched supplementary metadata | The unqualified call with revision 1.4 fixtures returns entity 1 (protein, label chains A/B) and entity 2 (water, C/D). Both water chain labels belong to the same occurrence. With only the frozen GraphQL answer available, retain the protein and mark the missing coverage. Repeat with a mismatched revision and report the conflict while keeping the observed inventory. |
| Public complex with several polymer entities and a ligand | Qualify 4HHB with revision-matched inputs for the alpha (`P69905`, A/C) and beta (`P68871`, B/D) entities, HEM, phosphate and water. Expect five occurrences. Keep HEM's label asym IDs and author labels distinct. Verify that assembly declarations leave the deposited scope intact. Freeze the source revision and Card-supporting responses before treating the case as qualified. [RCSB 4HHB](https://www.rcsb.org/structure/4HHB) |
| Unresolved component, ambiguous mapping and repeated Card pin | Make the fixture resolver fail on a declared component of the multi-entity capture and check that it has a local Card with its declared fields and resolution outcome. Exercise a chimeric entity with multiple accessions, using the frozen 6LI0 entry as a candidate. Check two original occurrences for two constructs pointing to one canonical Card. |
| Full 1TCD MolSys and an extracted chain | The full object produces two Cards, one for protein entity 1 and one for water entity 2. Retain both observed protein sequences. Extract B by label ID and verify that the new Deck contains just the protein Card with chain B and its 249 observed residues. Use the actual `msm.convert("1TCD")` route with the frozen download supplied offline. |
| Native identity with and without an independent molecular assignment | With only the partial chains and no independent assignment, expect a local Card with candidates and both chain observations. When a source independently identifies the input entity as `P52270`, expect the same Card ID and 251-residue canonical sequence as on the PDB route. Verify both outcomes after offline reopening. |
| Molecular fact and construct label | Use a controlled fixture that assigns a synonym to the resolved molecule and a separate label to the experimental construct. Verify that the Card gains the synonym with its source locator and that the construct label remains scoped to the deposited entity. |
| Same molecule, different source support | Compare the two resolved protein occurrences. With identical molecular Card content, expect equal Card pins and distinct Deck origins. Exercise the named-entry build with RCSB corroborating the Card's existing UniProt link to `1TCD`. Expect two supporting sources, the same Card ID and a different Card pin from the UniProt-only build. Keep the experimental resolution on the Tile and the mapped residues on the association. Reopen both original revisions offline. |
| Open `1TCD` later from the native Deck | Start from the resolved protein's seven UniProt references. Open only `1TCD` and inspect the deposited mapping. Verify that the native Deck still has an unspecified deposit of origin and its original member pins after save and reopen. |
| Unnamed small molecule in a MolSys | Exercise the normal Deck builder on the complete CID `5978` control with its supported input descriptor and recover the source-backed Card. Distinguish the two lactic acid enantiomers from unspecified stereo, then repeat with missing bond orders or a cut covalent link. Preserve the native scope and report the missing chemistry before assigning an exact form. |
| Stored bond order with unknown origin | Give the builder a bare MolSys and two reference records whose assignment depends on that order. Keep the local Card, both candidates, the stored value and its unknown origin after reopening. Once MolSysMT #718 supplies a public route, repeat the caffeine SDF control and verify each declared order on its original atom pair. |
| MolSys constructed in memory | Build the Deck from the supplied topology with network access disabled. Keep separate Cards for distinct native entities with the same names or sequences. |
| Malformed input, missing entry, individual resolver failure or ambiguous identity | Test input, source and entity outcomes separately. A native Card retains its local fields when external identity is unresolved. The text route reports conflicts in its source mappings. |
| Save and reopen an original and inspect a filtered or reordered Deck | Restore the exact inventory, Card pins and original occurrence links with acquisition disabled. Refuse an inconsistent entity-to-member association. Display original positions as original provenance in a derived Deck. |

Publish the two-call example in the [Deck user guide](../../docs/content/user/decks.md)
with its scope check. The same input string establishes a shared *requested*
accession. To verify a common deposit revision, retain the original record
actually passed to MolSysMT (or its acquisition receipt) and compare its
entry ID and source-declared revision with those on the PDB Deck. Reuse the
[structural context example](../../examples/user_journeys/structural_context.py)
and its [matched, missing and mismatched revision cases](../../tests/core/test_structural_context_journey_offline.py).
When only the resulting MolSys is available, report the deposit as
unspecified. The original coordinate data and assembly construction belong
to MolSysMT.
[Sabueso #156](https://git.uibcdf.org/MolI/sabueso/issues/156) ·
[MolSysMT #717](https://git.uibcdf.org/MolI/molsysmt/issues/717) ·
[1TCD capture](../../temp_data/rcsb_structural_context/capture.json) ·
[Structural correspondence](structural_journey_acceptance_20261104.md#public-tctim-correspondence-journey--2026-11-05-utc)
