---
summary: Plan the transition to molecular Cards, Decks of Cards and independently readable Tiles.
issue: https://git.uibcdf.org/MolI/sabueso/issues/156
status: open
opened: 2026-12-05
verification: inspected
area: [architecture, public-api, deck, storage, explorer]
---

# Card, Deck and Tile transition plan

The [vocabulary decision](../DECISIONS.md#cards-decks-and-tiles-2026-12-05)
reserves Cards for molecular entities and Decks for collections of their Cards.
A Tile describes another structured subject, such as a PDB entry or a disease.
It can be read directly. Several Cards can share a Tile and one Card can link
to several Tiles. Each type defines which source-supported facts it holds.

The first deliverable is a PDB Tile with a use in [the #156 Deck plan](pdb_entity_deck.md).
Two parts need separate qualification. Identifying a protein in a supplied
topology needs independent molecular support. Migrating disease navigation
affects references and files issued to existing users.

The [Tile candidate study](tile_candidates.md) identifies which subjects can
already be described from existing sources. The delivery sequence below starts
with the PDB entry and a molecular Deck even though other records are available.

For a new kind, start with the question a reader could ask of that subject on
its own. A Tile needs a source that identifies the subject, fields that describe
it, and a case where reopening the same record matters. Facts that depend on a
particular pairing belong on the association. For example, the experimental
method describes a PDB entry, the canonical sequence describes a protein, and
the range of that sequence seen in chain A describes their association.

## When to open a related Card or Tile

A protein Card retains the associations its sources supply. Each association
identifies the related subject and keeps the relationship, its qualifiers and
the supporting source statements. This applies equally to a PDB entry, a
disease, a ligand or an interacting protein. Listing those associations reads
the Card's capture and works offline, even when the related objects have never
been opened.

Open a related Card or Tile when the caller asks for it or when a query needs
facts that the current capture does not contain. Reuse a suitable captured
revision first and acquire missing data within the query's source policy.
Expansion stops at the subjects needed for that question. Saving and reopening
a reading preserves its links and the exact captures the reading used. A
subject known only by reference stays that way.

**Acceptance.** Build the protein Card from the frozen `P52270` UniProt record
and list its seven PDB IDs. Across both operations, expect zero calls to the
PDB entry reader and zero related Tiles built. Request a deposition field for
`1TCD` that is missing from the Card and verify that only `1TCD` is opened.
Repeat the query against that capture and expect zero further source calls.
For a protein with several molecular partners, check that listing them builds
zero partner Cards and that opening one ligand builds only its Card. Reopen
the saved reading offline and verify that the other targets still appear as
references. [Frozen protein record](../../temp_data/P52270.json)

## What can be reused and what changes

| Area | Finding in the current code | Impact |
| --- | --- | --- |
| Molecular Cards and Decks | Protein and small-molecule builders already produce Cards. A Deck retains ordered occurrences and their membership basis. Its snapshot covers the metadata and each member's exact Card revision. The constructor, `add()` and `extend()` accept arbitrary members and `cards` is a mutable list. | Reuse the builders and collection operations. Apply the molecular membership rule to new Decks and their edits. Keep historical Decks readable. [Deck](../../sabueso/core/deck.py) |
| PDB acquisition | The public RCSB reader returns the deposited record. The resolver already identifies `pdb:1TCD` and relates it to `P52270`. The current mapper puts entry-wide method and resolution alongside protein-specific ranges and coverage on each relationship. | A PDB Tile can reuse the captured entry. Put deposition facts on the Tile and keep the protein's participation on the relationship. The current protein view can continue to project both, including conflicting statements and their sources. [RCSB reader](../../sabueso/tools/db/rcsb.py) · [Mapper](../../sabueso/mappings/rcsb_structures.py) |
| Associations in either direction | Relationships already carry subject, predicate, object, qualifiers and support. The store can search by either endpoint among captured Card revisions. | Reuse the same supported relationship when navigating back. Define which stored or supplied revisions were searched. An empty local lookup says only what that capture contains. [Relationship store](../../sabueso/core/relationship_store.py) · [Knowledge store](../../sabueso/core/knowledge_store.py) |
| Disease resolution and navigation | The MONDO resolver builds a disease Card. `expand(protein, "associated_with")` can put diseases in a Deck. In the opposite direction, `disease_targets()` and `disease_drugs()` already return molecular members. These Decks embed the original disease Card and a separate Card revision carrying the source statements that justify membership. | Reuse MONDO equivalences and the target/drug membership rules. Introduce a Tile result for associated diseases and accept a disease Tile as the origin of a molecular Deck. Preserve the old expansion result, its order, exclusions and support when reading it. [Disease resolver](../../sabueso/tools/card/disease.py) · [Expansion](../../sabueso/tools/navigate.py) · [Membership support](../../sabueso/core/disease_deck_support.py) |
| Persistence and Explorer | `KnowledgeStore.load()` and the JSONL/SQLite Deck loaders reconstruct Cards. The Explorer capture factory checks for Card instances. Saved disease readings verify exact source items, revisions and the return to a Deck occurrence. | Add a versioned Tile representation, typed reads and an independent saved-reader path for new Tile navigation. Keep existing readers for issued Card and Deck references, even for a historical Deck made entirely of diseases. [Deck storage](../../sabueso/tools/deck/storage.py) · [Capture factory](../../sabueso/core/card_capture.py) · [Saved disease reading](../../tests/core/test_card_saved_disease_association_offline.py) |

## The first end-to-end case

Use one captured revision of `1TCD`. The Tile describes the deposit. The
`P52270` Card describes the protein and its canonical sequence. The relationship
identifies deposited entity 1, its chains A and B and their supported mapping.
An independent read can start at either end and trace the same relationship
to its sources. A reverse lookup preserves the direction of the original
statement. Test sharing on the existing `1KLG` fixture, whose deposited
record relates to four UniProt subjects. Keep each mapping in its own scope.
[PDB resolver cases](../../tests/core/test_entity_resolver_offline.py)

For new calls, `get_deck("pdb_id:1TCD")` would return molecular members and
record the entry Tile as the context of that inventory. A separate Tile lookup
would return the deposition itself. From a supplied MolSys, `get_deck(molsys)`
would retain the observed molecules and chains and leave the deposit of origin
unspecified. Water, ions and other molecular entities remain Card subjects even
when their external identities are unresolved. Establishing a canonical identity
from partial native chain sequences is a separate part of #156. When both
routes resolve the same molecule, they share its Card ID. The named deposit
can supply a molecular fact or corroborate an existing one. Including that
support in the Card yields a new revision. The method and resolution stay
on the entry Tile, and chain coverage stays on the association. Both are
available from the PDB Deck even when the molecular Card revisions coincide.
[Molecular identity and Card revisions](pdb_entity_deck.md#shared-cards-and-structural-context)
The first Python implementation will expose `get_tile()` and `card.pdb_entries()`.
Today `resolve("pdb_id:1TCD")` returns `(None, resolution)` with the entry
reference in the resolution. A separate Tile lookup lets existing callers
keep that return contract. [Public resolver](../../sabueso/tools/resolve.py)

In the frozen example the canonical protein has 251 residues. The supplied
MolSys contains 248 observed residues in chain A and 249 in chain B. When the
native route independently identifies the protein, its Card can list `1TCD`
among its known PDB entries. The occurrence still says that the input was a
MolSys. If identity remains ambiguous, a local Card represents the molecular
entity. Its Deck occurrence retains the two observed sequences and the
resolution outcome. The current `Card.structures()`
reads experimental associations, and `Card.predicted_structures()` reads
predicted models.
[Deck acceptance cases](pdb_entity_deck.md#acceptance) · [Card views](../../sabueso/core/card.py)

## Implementation order and acceptance

The development implementation ships the public `1TCD` header and REST
records alongside the GraphQL fixture, plus the matched `4HHB` inputs.
The new public APIs and retained Explorer journey run against these sources
with networking disabled. Native assignments use the order origin reported
by MolSysMT and separately verify the reference descriptor. The extended
catalogue continues one source or Tile kind at a time.
Sabueso #156 covers the PDB and native molecular inventories. Disease migration and
later Tile kinds have separate acceptance criteria.

Follow this order for the first working implementation. Each row produces
something a caller can use and has an observable completion condition.

| Step | Change and first check |
| --- | --- |
| 1a. RCSB source reader | Parse the original entry metadata once. A caller can retrieve its entity inventory directly or explore the same information in the hierarchical source result. Check native fields, source locations, acquisition counts and coverage. |
| 1b. PDB Tile in memory | Map the parsed source into a Tile and supported associations. Open the same entry directly and from a protein. Read the same facts and exact revision both ways. |
| 2a. PDB Deck | Freeze the matched inputs, then build `1TCD` and the multi-entity control. Check the local water Card, subject-specific enrichment, aliases and distinct occurrences. |
| 2b. MolSys Deck | Reuse the inventory and local Card from 2a. Deliver represented entities first, then independently supported identities and candidate handling. Exercise an extracted chain and a ligand with insufficient chemistry. |
| 3. Storage | Introduce the typed readers before enabling the new writers. Reopen the original Decks and required Tiles offline in a fresh store, including historical disease Cards and Decks. |
| 4–6. Consumers and other Tile kinds | Receive the PDB journey in Explorer, migrate disease workflows with their historical controls, then qualify further kinds one scientific workflow at a time. |

Storage and native-input work can start independently after 2a. Explorer's
PDB journey depends on the PDB builder and storage. The broader source API,
automatic assignment of an unnamed protein and the later Tile catalogue each
have their own acceptance cases.

### 1. Open a PDB Tile in Python

**1a. Read the source.** In `sabueso.tools.db.rcsb`, keep `get_entry()` and its
existing envelope. Add the focused inventory getter and hierarchical reader
described in the [public source exploration contract](../SOURCE_ACCESS.md#public-exploration-of-a-source-result-planned).
Allow opening an acquired result offline. Keep every returned native field
available, including fields that the Tile omits. Use the same parser for
online and fixture clients. Qualify the complete deposited inventory separately
from coverage of the whole RCSB resource. The GraphQL projection and archive
header exercise the first workflow. The full-resource check also accounts
for every other accessible section. Use the existing
[source envelope tests](../../tests/core/test_source_access_offline.py) and
[RCSB acquisition tests](../../tests/core/test_rcsb_acquisition_offline.py)
alongside the new public API cases.

**1b. Build the Tile.** Introduce a Tile type independent of Card. Give it a
kind, stable subject, versioned fields, source assertions and an exact capture
reference. Record the source revision when stated and retain a capture
identity even when the source revision is unknown.
Reuse the existing relationship, assertion and quantity machinery. Link the
subject IDs on the relationship and bind exact revisions at read or save time
so two linked objects can be captured without mutually dependent hashes.

Expose `sab.get_tile("pdb_id:1TCD")` returning a Tile directly. Expose
`card.pdb_entries()` returning the associations already captured on that
Card, each with its target subject, qualifiers and supporting references.
Pass `related_tiles=` to attach exact pins from the current reading.
Open an unmaterialized target by passing its
`pdb:<accession>` subject to `get_tile()`. Reuse the exact capture when one
is bound to the reading. Listing associations is offline. In milestone 2,
`sab.get_deck("pdb_id:1TCD")` returns the Deck directly. Export the entry
points from [Sabueso](../../sabueso/__init__.py) and exercise the default
calls there. Keep the source reader usable independently of both builders.
Keep the current `resolve()` return contract and the `structures()` view during
adoption. At the API boundary distinguish a missing entry, failed acquisition
and a known entry whose associated Card was outside the capture.

**Exit check.** Open `1TCD` directly and through `P52270` from the same
capture. Both routes give the same Tile pin, method and supporting sources.
Open `1KLG` through two of its four mapped UniProt subjects. They share the
deposit and retain their distinct ranges and roles, including fragment mappings.
Reading the reverse association preserves the original predicate and support.
Also open a deposit with no mapped UniProt subject. The current RCSB mapper
emits assertions inside its loop over UniProt accessions. A synthetic control
without those mappings retains method and resolution in the source response
and produces zero assertions through that mapper. The Tile reader must retain
the entry's supported facts and report an empty molecular lookup in the
searched scope. [RCSB mapping](../../sabueso/mappings/rcsb_structures.py)

### 2. Build the molecular Deck for #156

Deliver the text route first. Document `pdb_id:` as the canonical input prefix
and accept `pdb:` and `pdbid:` as compatibility aliases. Existing `pdb:`
subject references keep their issued identities. Use the PDB Tile from
milestone 1 as the captured origin of the Deck. Build one occurrence per
declared molecular entity, including water. `1TCD` requires a local water
Card and the entity-to-chain declarations from the deposit. The ordinary text
call should obtain those declarations when its first response has incomplete
coverage. If the supplementary source fails or its revision differs, return
the known members and identify the incomplete scope. Add the native MolSys
route using the supplied topology. Enforce the molecular membership
contract on Decks marked with the new inventory kind, including construction,
`add()`, `extend()` and edits through `cards`. Validate a batch before changing
the collection. An edit produces a derived membership. Preserve each retained
member's original occurrence and identify an added Card with its own basis.
Only source-declared entities belong to the original deposited inventory.
Historical Decks and the existing disease expansion retain their legacy
behavior during the transition.

For the native route, MolSysMT supplies the observations on each represented
entity and the operations to compare sequences or chemical graphs. Sabueso
queries reference sources, records the support for each candidate and decides
which molecular Card the Deck occurrence references. It keeps a local Card
when the observations leave several identities possible. The MolSysMT SDF
reader reports integer order values as explicit when the file declares them.
Observations with unknown order origins retain their values and candidates.
[Native identity responsibilities](pdb_entity_deck.md#responsibilities-of-sabueso-and-molsysmt) · [MolSysMT #718](https://git.uibcdf.org/MolI/molsysmt/issues/718)

**Exit check.** With the frozen input, `get_deck("pdb_id:1TCD")`,
`get_deck("1TCD")`, `get_deck("pdb:1TCD")` and `get_deck("pdbid:1TCD")`
must give the same two occurrences with the complete public fixtures. The
protein has chains A/B and water has C/D. Repeat with the complementary
record unavailable and verify the partial result. For
`get_deck(msm.convert("1TCD"))`, construct the object first and keep PDB
lookups disabled during the test of molecular identity. Verify both entities
and their observed chains. When an independent source identifies the input
entity, compare the two protein Card IDs. Verify equal pins for identical
Card content and a distinct pin when the named deposit adds source support
to the Card. Open its Tile later from the native Deck and verify that the
original input remains the MolSys. A single sequence candidate still leaves
local identity unresolved. Keep automatic identification of
`P52270` open until a test starting with that object demonstrates the
correspondence. For unnamed entities, the offline study demonstrates
chain-by-chain candidate ranking and a source-backed chemical lookup using
the existing MolSysMT, RDKit and Sabueso interfaces. [Native identity study](pdb_entity_deck.md#identifying-molecules-when-the-entity-name-is-missing) · [Full #156 cases](pdb_entity_deck.md#acceptance)

### 3. Persist and reopen exact captures

After milestone 1, define a versioned Tile record kind for the store and portable
exports. Exercise the Deck integrations as soon as the text builder is available.
Store each distinct Tile capture once per export and refer to it by pin from
associated occurrences. Treat storage of a Deck and its required captures as
one operation. A retry after interruption must yield one complete, readable
result. Stage a complete JSONL replacement before changing the destination.
Use one transaction for members, Tile snapshots and Deck metadata in SQLite.
Exercise both [portable formats](../../sabueso/tools/deck/storage.py), the
[versioned store](../../sabueso/core/knowledge_store.py) and the
[independent Deck reader](../../sabueso/core/deck_exploration_storage.py).
Keep header-free and format-1 Decks readable. Test an interrupted replacement
against a previously readable Deck.

Dispatch saved references by object kind before invoking the Card reader.
For the first Tile, use `sabueso:tile/pdb_entry/pdb:1TCD` with the existing
`@sha256:<digest>` pin convention. In the Tile payload the native subject
is still `pdb:1TCD`. The Card parser rejects both that Tile prefix and
the ambiguous spelling `sabueso:tile:pdb:1TCD`. The knowledge store routes a
typed Tile pin through its Tile reader. Hash the versioned Tile data, its native declarations and
source support. Keep runtime access history, reverse lookups and which Cards
the caller opened outside that hash. Exercise the reader with a historical
disease Card and a minimal Tile fixture for the same MONDO concept in one
store. Each pin must reopen the
correct kind and its own source items. Repeat with the disease Tile produced
in milestone 5. [Reference parser](../../sabueso/core/snapshot.py)

**Exit check.** Round-trip the Deck and its links through JSONL, SQLite and the
versioned knowledge store. Reopen offline after a newer Card or Tile is saved,
including after reordering or filtering the Deck. Verify the original pins,
occurrence positions, quantities and source assertions. Test two distinct
entity occurrences that share a Card pin. A selection retaining only the
second must reopen its own entity and chain scope. A missing or altered
required snapshot must be reported explicitly. An older reader encountering
a new format must report its supported scope. [Schema policy](../SCHEMA.md#versioning-policy-uibcdfsabueso42)

### 4. Receive the same objects in Explorer

Once the typed reader and the saved format work, let human and machine readers
start at a Tile or follow a Card association. Display the Tile's own fields
separately from the chains, ranges or other qualifiers on the selected link.
Offer a molecular Deck when the user asks for associated molecules. Show the
scope searched for the reverse lookup, including unresolved links.
Opening the source of a Tile field or association should lead to the same
captured resource, section and native row a Python caller can inspect through
the source module. Verify the return to the original occurrence offline.

**Exit check.** Open a Card → Tile → different Card journey on `1KLG`. Go Back
to the original Deck occurrence, save, close and reopen the journey offline
with the same support. Compare it with a direct Tile read of the same revision.
Keep a pre-Tile saved workspace in the same regression run.

The `1KLG` offline journey now uses two distinct deposited occurrences.
Chain A supports UniProt `P01903` over residues 29–205 and chain C supports
`P60174` over residues 23–37. Both visits expose the same pinned Tile and
the same native assertions as the direct Tile reader. The frozen RCSB
response lacks a matching archive header, so its inventory remains partial.
The [regression](../../tests/explorer/test_pdb_tile_journey_offline.py) saves
at either molecular Card overview and checks the exact return context and
the absence of further PDB acquisition after reopening.

Explorer's **Save Deck journey** at a PDB Deck member overview records the
active occurrence and its return point through the Tile, when present.
Its application state uses `sabueso.deck_application@3`. Earlier Deck
application formats remain readable. **Save reading** still captures an
individual Card reading. Linux Qt WebEngine 6.11.2 passed the chain A,
Tile sources and chain C route, followed by saving, reopening in a new
process, and going back through the same Tile to the original occurrence.

### 5. Migrate disease workflows

Reuse MONDO resolution for a disease Tile and accept it as input to
`disease_targets()` and `disease_drugs()`. Those operations still produce
molecular Decks. For Card → disease navigation, introduce a read of Tile
associations that preserves their references, qualifiers, exclusions and
support. Make this read available before moving callers of
`expand(protein, "associated_with")`, which can currently produce a Deck of
disease Cards. Include the original disease capture and the distinct support
used to justify each target or drug membership.

The current disease Deck accounts for the sources of the embedded origin and
membership support in `terms()` and `admissible()`. Include the Tile and its
support in those same operations after conversion. An export into a fresh
store must recover the original attributions, including a source present
only on the Tile. [Disease Deck compatibility cases](../../tests/core/test_disease_deck_support_offline.py)

**Exit check.** Read one disease through MONDO and a stated equivalent ID.
Exercise related-only and obsolete identifiers, the two molecular Decks and
their source explanations. Reopen a legacy disease Card, a disease-member
Deck and a saved disease reading at their old pins. Explicit conversion
produces separately citable Tiles and preserves the original material. Move
new writers after these checks and the existing public compatibility route
pass. [Existing membership support](../../sabueso/core/disease_deck_support.py)

The identifier routes of `disease_targets()` and `disease_drugs()` now
write molecular Decks with the pinned disease Tile. Their membership
explanations retain the Tile pin, the supporting disease input and the exact
native membership statements. An explicitly supplied historical Card can
still produce a Deck through the compatibility route. Converting that Card
to a Tile retains the original Card context so the same input remains
identifiable by its prior pin.

JSONL and SQLite preserve the origin Tile and its assertions through import
into a fresh store. The terms report and admission check consider assertions
held only by the Tile, including unused statements that an export would carry.
`KnowledgeStore.source_assertion()` resolves those statements under the exact
Tile pin. [Disease Tile export and admission regressions](../../tests/core/test_disease_deck_support_offline.py)

The `0.17.0` tag generated the public MONDO Card, disease-member Deck,
target and drug Decks, and source-linked Explorer workspace offline. The
development reader recovered the same pins, membership explanations, native
source panel and filtered association graph. Explicit conversion yielded a
separate Tile pin and the original definition remained readable under both
pins. The receipt and original bytes are under
`validation/disease-tile-legacy.TFNe8zxc` in the shared development data.

### 6. Add further kinds by scientific workflow

After the common Python and storage contracts pass, the first proposed
extension is publication → ChEMBL assay → molecular Card and exact return.
The next is clinical study → cited publication. These workflows motivate an
additional proposal to allow links directly between Tiles when a source states
the relationship. This retains a citation even if no molecular Card has yet
been resolved. Gene and taxon can then reuse the same public contracts.
A source-specific adapter qualifies its own
identity, supported fields, relationship scope and offline revision behavior.
The publication and assay work can proceed independently of legacy disease
conversion. The publication–assay case can be exercised against activity
`24815542`, assay `CHEMBL5138431`, document `CHEMBL5137001` and PMID
`35189560`. The activity names the assay and document, and the document
names the PMID. The captured assay record itself supplies no document ID.
Traverse those supported steps in either direction and show the activity
that connects them. Keep the measured value on the activity.
[Profiles and worked records](tile_candidates.md#subjects-definable-from-a-captured-context)

The captured ChEMBL publication and assay Tiles expose the same
`reported_in` relationship in its original direction. The supporting
activity locates both the assay and the document. A mismatched native
document ID prevents that link. Both Tiles and their exact SourceAssertions
can be read from a fresh store. The measurement stays in the native
activity row.

In the Explorer reading for the public BTS activity, the publication opens
the original assay. **Open retained molecule Card** uses the molecule
capture already bound to that activity. When the original Card overview is
retained in the trail, Explorer uses its exact view. Saving from the Card
keeps the selected Deck occurrence and its return through the assay,
publication and original activity.
[Explorer regression](../../tests/explorer/test_workspace_scope_offline.py)
Linux Qt WebEngine 6.11.2 passed the complete route across two processes,
including the return to the original activity row and its 33000 nanomolar
measurement. The shared `validation/publication-assay-card.2NLjWa2C`
directory retains both workspaces, exact view references and the controller.

The clinical study Tile accepts the native `nct:` reference and retains the
registry bibliography as returned. Each explicitly named PMID has its own
citation role, native position and SourceAssertion. Explorer can open
`NCT00123916` as a standalone Tile reading with a supplied Europe PMC
capture for `18585495`. The two other registry citations remain visible
with their original text. Repeated references to one article keep separate
positions and source statements.

Linux Qt WebEngine 6.11.2 reopened the saved workspace on the publication
and verified registry citation `BACKGROUND` at occurrence 0 before returning
to the exact study view. Both files, source pins and the controller are in
`validation/clinical-tile-citation.kqsApN6f` under the shared data root.
[Clinical Tile regressions](../../tests/explorer/test_clinical_tile_reading_offline.py)

### Choosing the next Tile after those workflows

The first choice among the five additional candidates is a **deposited
assembly declaration**. After the PDB entry reader can reopen a saved capture,
try opening each of the two declarations in `2V5B` from the same entry.
Both name chains A and B. A reader must be able to cite the first declaration,
open the second, and recover the first with its own operators and sources.
This is a concrete reason to promote an assembly already displayed on a PDB
entry to an independently readable Tile.

Implemented with `entry.assembly(assembly_id)` on a captured PDB entry Tile.
Both declarations of `2V5B` retain the original RCSB GraphQL rows from revision
1.5 and cite their own source assertions. Their generators both list A and B.
The expressions are `1,2` and `1`, respectively. The native operator table is
kept with each declaration. The parent archive header is unavailable in this
fixture, so the parent inventory is partial. A destination from a different
entry capture is refused when creating or reopening the workspace.

Linux Qt WebEngine 6.11.2 opened both declarations, saved from assembly 2,
reopened there and returned through the same entry to the original
assembly 1 view. The shared `validation/pdb-assembly-tiles.oFKRN9oV`
directory contains both workspaces, the two exact pins and the controller.
[Assembly Tile regressions](../../tests/explorer/test_pdb_assembly_tiles_offline.py)

The remaining four have different starting points. Choose the one that answers
the next scientific question. Each row in the
[additional candidate study](tile_candidates.md#five-additional-profiles)
gives the native key, the captured example and the acceptance case.

| Reader's question | Candidate and dependency |
| --- | --- |
| Which refinement stages did PDB-REDO report for this deposit? | A PDB-REDO record can follow the PDB entry once a saved Tile can bind both the refinement response and its input/software metadata. |
| What did IntAct record about these participants, and which paper does it cite? | An interaction record can follow the publication workflow once source-scoped participants and repeated rows survive a round trip. |
| Which tissue category does this measurement refer to in this dataset? | A GTEx tissue category can follow a gene or tissue-usage reading. The dataset and the native tissue ID must survive a shared ontology mapping. |
| Which designation did an agency record for this condition? | An EMA orphan designation can follow disease navigation. Qualify page identity and ambiguous designation-number lookups before linking a disease or molecular Card. |

The other surveyed kinds remain available for a future workflow. A candidate
enters an implementation milestone when there is a named reading to support,
an original the team can replay, and a test that distinguishes the subject from
a plausible but different one. An existing reader can deliver useful fields
on an association until a separate Tile meets these criteria.

## Compatibility and completion

The rollout is additive. Enable each new reader before its writer and
keep prior files readable if a new writer has to be withdrawn. Use focused
offline checks at each milestone and the full Linux offline suite at the
integrated code checkpoint. An installed cross-component consumer of a new
Tile reference would need its own receiving check when that contract is used.

**Completion criterion.** New molecular Deck constructors and edits reject Tile
members, including attempts through the exposed member list. New navigation
that encounters both kinds can return a molecular Deck and separately list
the Tile associations, with a common scope and explicit exclusions. Exercise
this with a mixed expansion and an empty one. Switch new examples and default
workflows once the new paths pass. Review the compatibility window before
retiring any legacy writer or method, including the `structures` table selector.
Existing disease-member files and their original source items must remain
readable without acquisition.

The development implementation covers the initial delivery sequence through
deposited assembly Tiles:

| Scope | Implementation and receiving |
| --- | --- |
| Source access and deposited inventory | The focused RCSB read and full entry reader agree on the frozen `1TCD` inventory. The source objects retain native fields and coverage. UniProt supports entry reading, canonical sequences and paginated search. |
| PDB and MolSys Decks | `1TCD` and `4HHB` cover the deposited inventories. A real MolSysMT conversion from the frozen `1TCD` coordinates covers represented entities. An independently supported molecular assignment shares the canonical Card ID. The optional sequence catalogue and chemical lookup report candidates and why an assignment remained open. |
| Deferred reading and persistence | Listing source relationships is offline. Opening one entry or expanding one ligand is scoped to the request. JSONL, SQLite and the knowledge store preserve exact captures. The interrupted replacement check leaves the previous Deck readable and retries cleanly. |
| Explorer and historical compatibility | Linux Qt receipts cover the PDB Deck journey, the publication–assay–Card journey, the clinical study citation and both `2V5B` assemblies. An offline receiver reopened the 0.17.0 disease Card, Decks and source-linked Explorer workspace. Existing disease references and expansion entry points remain readable. |

The native chemical comparison preserves the stored atom pairs, order values
and origin from MolSysMT. The original caffeine SDF verifies each declared
order in Sabueso. The frozen CID 5978 lookup exercises both resolution with
explicit orders and candidate retention when order origins are unknown.
[MolSysMT #718](https://git.uibcdf.org/MolI/molsysmt/issues/718) · [Native acceptance](../../tests/core/test_tile_transition_acceptance_offline.py)
The four later Tile profiles remain proposals with their own acceptance cases.
The [checkpoint](../CHECKPOINT.md) records integrated Linux qualification.

## Offline baseline

In a fresh SQLite store, a direct offline check resolved `P52270` with the
UniProt and RCSB fixture clients and `structures=["1TCD"]`. After saving that
Card, searching `KnowledgeStore.relationships()` from `uniprot:P52270` and
from `pdb:1TCD` returned the same `has_structure` row for this pair, including
its Card pin and relationship ID `REL_1212f902a1a1549c`. Both reads retained
chains A and B and the exact source statements from UniProt and RCSB PDB.
This verifies the existing basis for two-way navigation in a known capture.

The following selectors passed **17/17** on Linux with Python 3.14.10 in
`MolI_dev@3.14` at Sabueso `5dbc80376fa76ce5c7828340f44a41e2e1694c04`.
They exercise existing behavior. Two expected warnings record the deliberately
limited Open Targets and ClinVar inputs in the Explorer fixture.

```bash
python -m pytest -q -m "not online" --receptor=llm \
  tests/core/test_resolve_offline.py::test_a_pdb_entry_query_preserves_the_structure_reference \
  tests/core/test_entity_resolver_offline.py::test_pdb_complex_relates_every_protein_it_contains \
  tests/core/test_structures_offline.py::test_a10_uniprot_and_rcsb_agree_on_tcruzi_tim_1tcd \
  tests/core/test_disease_cards_offline.py::test_the_card_survives_storage_and_migration \
  tests/core/test_navigate_offline.py::test_related_entities_become_a_deck_with_their_statements \
  tests/core/test_disease_deck_support_offline.py::test_save_deck_alone_preserves_every_native_item_and_original_input_after_new_heads \
  tests/core/test_disease_deck_support_offline.py::test_export_keeps_support_and_can_be_imported_into_an_empty_store \
  tests/core/test_card_saved_disease_association_offline.py::test_disease_transport_resave_and_exact_original_graph \
  tests/explorer/test_disease_associations_offline.py::test_support_and_related_original_card_keep_exact_deck_entry
```
