# Molecular knowledge queries in Python

The development checkout now implements the captured Python getter/query
interface, native copy order, the initial deposited coordinate receiver, and
the PDB resolution Tile. The optional acquisition policy currently serves
that Tile property. Small-molecule solubility reads the supplied BigSolDB 2.0
snapshot by exact PubChem CID. The source's row numbers, temperature, solvent
and literature DOI accompany each measurement. [User guide](../docs/content/user/decks.md#read-molecular-properties-and-their-sources) · [BigSolDB release](https://zenodo.org/records/15094979)

The initial getter work started at Sabueso `d15c3b641519`. The development checkout also implements the **queryable property census**, scoped type checks, declared aliases, PDB experimental methods and publication metadata. Its four design decisions were agreed on 2026-12-07. [Census decisions and acceptance criteria](#queryable-property-census) · [User reference](../docs/content/user/decks.md#queryable-properties)

The direct getter implements `sab.get(molecular_system, ...)` for a researcher who has a molecular system or a few identifying clues. The five decisions and four acceptance cases below record the original public contract. [Direct molecular property lookup](#direct-molecular-property-lookup)

## The everyday calls

A researcher should be able to ask for a scientific property by name and get its value. They can ask the same question of a Deck or about the individual molecules in a MolSysMT system. Learning the Card schema, the source database and its record layout should be optional.

```python
deck = sab.get_deck("1TCD")
molsys = msm.convert("1TCD")

sequences = deck.proteins.canonical_sequences()
all_values = deck.get(molecular_system=molsys, canonical_sequence=True)
indices, sequences = deck.proteins.canonical_sequences(
    molecular_system=molsys, return_indices=True
)

protein = deck.cards[0]
sequence = protein.get(canonical_sequence=True)
sources = protein.get(canonical_sequence=True, output="source")
answer = protein.get(canonical_sequence=True, output="both")
assert answer.value == sequence
assert answer.sources == sources
citations = [(source.name, source.record_id) for source in sources]
```

For the captured 1TCD protein, the scalar is the complete 251-residue canonical sequence and the sequence citation identifies UniProt record `P52270`. Calls with a system return a slot for each selected molecule. A fresh PDB Deck can supply its recorded model to the [correspondence procedure](#linking-a-card-to-a-molecule), so both protein slots are filled when the independently loaded system matches the deposit.

## Which object owns the question?

| Call | Subjects and result |
| --- | --- |
| `deck.get(...)` | One result per ordered Deck occurrence. Repeated occurrences keep their own positions even when they point to the same Card revision. |
| `deck.proteins.canonical_sequences(...)` | Shortcut for the canonical sequence on the protein subset. The singular flag `canonical_sequence=True` names the property of one protein. |
| `deck.get(molecular_system=molsys, ...)` | One result per selected native molecule, in the order returned by MolSysMT. This also applies to the family shortcuts. |
| `card.get(canonical_sequence=True, ...)` | The property of one Card, returned directly. With a system, use the molecule axis and fill only the slots supported by this Card. |
| `tile.get(resolution=True, ...)` | Return the PDB entry's deposited resolution values, as quantities, with their original multiplicity. A Tile keeps its own subject. |
| `deck.query(...)`, `card.query(...)`, `tile.query(...)` | Bind the same inputs once, then ask several questions. A direct getter and its bound equivalent produce the same answer. |
| `sab.query(cards=[...], tiles=[...], ...)` | Combine supplied knowledge without building a new Deck. Explicit Card lists preserve order and repetition, even for a list of one. Supplied Tiles provide context through their declared relationships. |

**Compatibility.** Today `Card.get(field_path)` traverses the stored sections and returns the literal node or value, or `None` for a missing path. Preserve positional and keyword calls, including `card.get(field_path="sequence.primary")`, and the behavior used by `Card.extract()`, `Deck.summarize()` and historical readers. Add the scientific form by keyword. A call mixing a literal path with scientific flags or output options raises an argument error. Internal paths remain useful for inspection and exact schema work. Use named getters and tab completion in introductory examples. [Card implementation](../sabueso/core/card.py) · [API conventions](API_CONVENTIONS.md)

Expose both forms in type hints and `help()`. In dispatch, distinguish an omitted path from a supplied path and route literal reads directly to their existing implementation, before scientific argument digestion or snapshot construction. A scientific property can read different stored paths across Card versions or combine several assertions. Give it one stable public name across those representations. Cover that name with a fixture from each supported representation.

**Tile boundary.** Use `tile.get(resolution=True)` or `tile.query().get(resolution=True)` on a captured PDB entry. The 1TCD fixture contains one value of 1.83 angstrom in a list. The census validates a standalone Tile against its own kind. A collection supplied through `sab.query(tiles=[...])` accepts Tile properties and retains a `not_applicable` cell for each incompatible member in input order. In a molecular query a linked Tile can support a molecular answer. To read the Tile's own property, select that Tile explicitly. [Tile fields and source links](../sabueso/core/tile.py) · [PDB entry fields](../sabueso/tools/tile.py)

## Selection and copy order

Consider this native order, with molecule indices starting at zero.

| Molecule index | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Molecule | A | B | water | A | B | A | B |
| Canonical sequence, with both assignments | sA | sB | `None` | sA | sB | sA | sB |

```python
indices, values = deck.get(
    molecular_system=molsys,
    selection='molecule_type == "protein"',
    canonical_sequence=True,
    return_indices=True,
)
assert indices == [0, 1, 3, 4, 5, 6]
assert values == [sA, sB, sA, sB, sA, sB]
```

- **`selection` chooses molecules.** Start with native `molsysmt.MolSys`. Delegate to `msm.select(molsys, element="molecule", selection=...)`. Accept `"all"`, MolSysMT expressions with one flat selection, and flat native integer indices. Preserve the returned order and repetitions. An explicit empty index list selects zero molecules. Reject booleans passed as indices, out-of-range indices and nested or per-frame results. For a coordinate-dependent selection, supply a one-frame system or its preselected molecule indices in this first receiver. A native selection requires a system.
- **`card_type` chooses eligible Cards.** Without a system it filters Deck occurrences by their captured molecular type. With a system it restricts which Cards can supply values, while the native selection determines the slots. With `card_type="protein"` and the default selection, the example still has seven slots. Missing or ineligible knowledge leaves a slot in place.
- **A family shortcut combines the two choices.** Without a system, `deck.proteins` selects protein Cards. With a system, intersect the native protein indices with the supplied selection in that selection's original order. A native protein with an unresolved Card still appears. If B is unassigned, the six values above become `[sA, None, sA, None, sA, None]` with the same indices. Record the family vocabulary explicitly. For `proteins` both types are `protein`. For `small_molecules`, the Sabueso Card type is `small_molecule` and the MolSysMT molecule type is `small molecule`. Water, ions and peptides each keep their declared type. A generic local Card alone cannot establish small-molecule identity.
- **`return_indices=True`** returns `(molecule_indices, payload)`. The indices refer to this exact supplied system. A one-molecule selection still returns lists. An empty selection returns empty lists. Without a system this option raises an argument error. Deck member references remain available in the detailed answer.

## Values, sources and missing knowledge

Use one keyword on every scientific getter, family shortcut and bound query evaluation.

| `output` | Result for one property of one subject |
| --- | --- |
| `"value"` (default) | The scalar value, list of items, quantity or `None` defined for the property. A canonical sequence is an ordinary Python string. |
| `"source"` | A flat list of citations supporting the returned value or its returned items. Reading `.name` and `.record_id` suffices for everyday use. An explicit source assertion of an empty collection can support that value. An unanswered request has no supporting citations. |
| `"both"` | An answer with `.value`, `.sources` and `.status`. The first two members exactly reproduce the other modes on the same capture. The answer also exposes `.alternatives` with their own citations, `.coverage` by source and `.binding` for molecular assignments, plus subject and occurrence references. |

Build each citation from the exact input revision and SourceAssertion. The current `Card.explain()` exposes `source`, `record` and `id` as the public citation's `.name`, `.record_id` and `.assertion_id`. Preserve the original locator and revision where recorded. On an item-valued property link the citation to the item indices it supports. Whole-field support stays at field scope. Deduplicate by capture, assertion and scope in first supported-item order. Keep failed or empty retrieval receipts in `.coverage` and identity-assignment support in `.binding`. Preserve the selected node's supporters and the comparable or conflicting alternatives recorded by the aggregator. A dangling assertion reference in a verified capture raises an integrity error. A legacy capture with no recorded support reports the gap. [Card explanation](../sabueso/core/card.py) · [Field resolution](../sabueso/resolver/field_resolver.py) · [Knowledge states](../sabueso/core/knowledge_state.py)

For example, if two independent records support the same sequence, `output="value"` returns the string once and `output="source"` returns both citations. A caller can inspect `source.locator` or `source.assertion_id` for the original statement. For an unresolved conflict, `output="both"` exposes the supported alternatives and explains the empty scalar. Reading these modes from a capture performs zero source requests.

For a Deck, an explicit collection or a system, each output mode returns an aligned list of these cells. Multiple true flags return a dictionary keyed by the public property names. Each column uses the same row axis, including a selection with zero rows. A standalone Card or Tile returns one cell per requested field. This keeps `report["canonical_sequence"][i]` aligned with `report["annotated_binding_sites"][i]` in a Deck. `return_indices=True` wraps any of these system payloads in the same pair.

| Situation | Default value | What the detailed answer explains |
| --- | --- | --- |
| Protein identified, unique canonical sequence | `str` | Selected source statements and sequence version when supplied |
| Water row in a molecular collection asked for a protein sequence | `None` | Property inapplicable |
| Protein unassigned, ambiguous, or absent from the eligible Cards | `None` | Binding outcome, competing matches or exclusion by the Card filter |
| Complete consulted scope lists zero sites or changes | `[]` | Which source, record and scope established the empty result |
| Relevant source unqueried, failed, or with unknown coverage and zero retained items | `None` | Preserve the distinct coverage states |
| Known items with incomplete coverage | List of supported items | Partial result and uncovered scopes |
| Conflicting scalar with no unambiguous answer | `None` | Alternatives, assertions and any existing Card selection rule |

Tie each status to the scope of the question. Test `not_applicable`, `no_eligible_card`, `unassigned` and `ambiguous` at subject selection or binding. On an identified subject distinguish `known`, `not_stated`, `not_queried`, `unavailable`, `partial` and `conflicting`. Use `unknown_coverage` when the capture records no outcome for the requested scope. A legacy literal with unrecorded support yields `None` and `unavailable` with reason `support_not_recorded` on the scientific route. Only complete coverage of that property by the specified sources establishes a known empty list. A stored preferred scalar can coexist with a recorded disagreement. For the canonical-sequence getter, an outstanding conflict about that reference yields `None` and an empty support list. Keep the original preference, rule and competing assertions in the detailed answer. A record for another isoform keeps its own reference scope.

For an item-valued query the outer list on a collection or system indexes subjects. Three selected proteins A, B, A can therefore give `[[site_1, site_2], [], [site_1, site_2]]`. If B is unassigned, its cell is `None`. Use fresh or immutable item values so changing one returned copy cannot change its sibling or a captured input.

## Linking a Card to a molecule

1. Read the selected native molecule indices, native types and their entity membership through public MolSysMT calls. The existing native Deck builder already records `molecule_instances`, chain observations, occurrence positions and outcomes. Factor out the topology reads needed by both paths. Reading a supplied Deck should never need to invoke the full resolving Deck builder. Load MolSysMT through DepDigest only on the system route. [Entity intake](../sabueso/tools/deck/entity_inventory.py)
2. At native Deck construction, retain a runtime association with the supplied object and its scoped topology signature. Include ordered molecule/entity membership, types and, for placement, the chain/group memberships and labels the assignment uses. Validate that association on rebinding. A signature detects changed topology. Establish identity from a source-backed assignment or the original intake. For a reopened Deck, a copied MolSys or an extraction, require independently verified correspondence or a fresh assignment. Keep the runtime association outside serialized payloads and Card/Deck pins.
3. Accept `entity_assignments=` on direct and bound routes, reusing the existing format keyed by native **entity index** with `identifier`, `source`, `record` and `locator`. One source-backed assignment can serve its verified molecule instances. Repeated occurrences of the same eligible Card pin can share an intrinsic read. Keep all applicable member references and require copy-specific support for placement. With two different eligible pins for one identity and no basis to choose a revision, return `ambiguous`, even if their sequences happen to agree. The caller can supply a single pinned Card or a narrowed Deck. Candidate and similarity-only matches remain unassigned. [Assignment contract](../sabueso/_private/argdigest/argument/entity_assignments.py) · [Native and deposited Deck controls](../tests/core/test_pdb_entity_deck_offline.py)
4. For the PDB-to-MolSys route, propose `coordinate_source=` for the original local coordinate input explicitly associated by the caller with this system. For the first 1TCD receiver, verify the deposit accession and revision against the retained Tile, the source entity-to-UniProt declaration, the chain namespace, the represented model and the native topology correspondences. Preserve the file digest and original locators. A different revision, untraceable extraction, multiple admissible assignments or merely matching chain names leaves the affected binding unresolved. With only a molecular assignment, the canonical sequence can still be returned. Leave the deposit of origin unspecified on the MolSys. [Existing bounded 1TCD walkthrough](../examples/user_journeys/structural_context.py) · [Revision and correspondence regressions](../tests/core/test_structural_context_journey_offline.py)
5. Place positional annotations separately for each molecule. Match the declared reference sequence, version or supported sequence identity, canonical position, deposited entity/chain numbering, author insertion code where relevant and the native group in this copy. Preserve one-based reference positions and zero-based native `group_index`. A placed point carries both. A range carries the correspondence per reference position and any gaps. Keep the original annotation with an explicit placement state for unrepresented, ambiguous or unmapped residues. An expression selecting a chain or residue limits native placements to matching groups while the full canonical sequence and original annotations remain available. For explicit molecule indices derive group membership from those molecules. Never reinterpret a molecule index as a group index. Record a named, versioned rule for derived correspondences.

For each positional item expose `.placements` on system reads. Each entry identifies the reference position, native molecule and chain, `group_index` and placement status. A known point receives a native index only for a verified group inside the selected scope. Distinguish `unrepresented` (confirmed absent), `outside_selection`, `unmapped` and `ambiguous`. Keep the source annotation and its knowledge status in every case. In particular, an expression matching just two groups can select two whole molecules for sequence retrieval. Capture the matched group indices as well for placement, using the provider at the group level for expressions or the selected molecules' group memberships for integer selections.

If an independent assignment and coordinate input positively identify different molecules, mark the binding ambiguous. An incompatible entry revision prevents deposit-specific placement while an independent molecular assignment can still support its canonical sequence. An out-of-range native entity in an assignment is a request error. An older Deck without instance metadata can answer intrinsic questions and accept a fresh supported binding.

The PDB Deck builder attempts to retain one BinaryCIF model in memory for a
complete revised inventory with a resolved polymer. MolSysMT acquires the
original model. The capture permits 2 MiB of encoded bytes and the automatic
receiver admits up to 16 MiB of decoded BinaryCIF. This optional reference
belongs to the live Deck and its derived subsets. The original Cards, Tiles
and saved Deck store their existing knowledge pins. The automatic check adds
exact coordinate equality to the existing single-model, topology, atom and
source-declaration checks. It runs with captured inputs and records
`pdb_captured_coordinate_correspondence@1`. Explicit source and assignment
options still take their documented routes. An unresolved protein with an
exact sequence or contiguous fragment match can report the candidate Card,
its sequence assertion IDs and the observed and reference lengths under
`binding["sequence_candidates"]` in detailed output.

The following is the offline acceptance example for the coordinate receiver. The supplied file is the one used to build the MolSys. The Deck uses the matching frozen entry and UniProt responses.

```python
from pathlib import Path

from sabueso.tools.db import rcsb, uniprot

archive = Path("temp_data/rcsb_structural_context")
coordinate_file = archive / "coordinates" / "1tcd.bcif.gz"
molsys = msm.convert(str(coordinate_file))
deck = sab.get_deck(
    "1TCD",
    rcsb_client=rcsb.FixtureRCSBClient(archive),
    uniprot_client=uniprot.FixtureUniProtClient(archive.parent),
)
indices, copies = deck.proteins.canonical_sequences(
    molecular_system=molsys,
    coordinate_source=coordinate_file,
    return_indices=True,
    output="both",
)
assert indices == [0, 1]
assert copies[0].value == copies[1].value == deck.cards[0].get(canonical_sequence=True)
assert len(copies[0].value) == 251
assert all(any(s.record_id == "P52270" for s in copy.sources) for copy in copies)
```

Repeat this case with the fresh Deck and omit the file and assignments.
The Deck reference verifies the same two copies. Saving and reopening the Deck
preserves the two selected indices and leaves their slots unassigned with
sequence candidates. Supply the independent native entity assignment used by
the existing test to read the sequences with residue placement unmapped.
This fixture qualifies one deposit revision, assembly/model scope and receiver.

## Reusing a query

```python
q = deck.query(molecular_system=molsys, selection='chain_id == "A"')
sequences = q.proteins.canonical_sequences()
sites = q.proteins.annotated_binding_sites(output="both")
changes = q.get(sequence_changes=True)
```

Freeze Deck occurrences, subject revisions, native selections and placement inputs at query construction. Later evaluations read that capture, including after an in-place edit to the original. A new query gets the new indices. Keep caches local to the query. Share the intrinsic read by Card pin, property, options and source policy. Key placements additionally by native capture, selected groups and copy. Preserve row count even when many rows reuse one read. Anonymous Cards can use their captured snapshot and occurrence while reporting that a citable Card reference is unavailable. A one-shot request for a sequence needs only molecule/identity data and the scoped support checks. Reserve group placement and construction of citation objects for requests that consume them. Test reader call counts independently of elapsed time.

Binding accepts `molecular_system`, `selection`, `card_type`, `entity_assignments` and, once qualified, `coordinate_source`. Direct getters accept the same binding options. Bound getters take property flags or their named shortcut, `output` and `return_indices`. Changing a binding means constructing another query. The standalone `sab.query(query_input, ...)` delegates to a positional Deck, Card or Tile. Its collection form accepts `cards=` and `tiles=`. An explicitly supplied `cards=[]` selects the molecular axis, even when context Tiles are present. Without a system it yields empty columns. With a system it yields its selected slots and no eligible Cards. Omitting `cards` and supplying only Tiles selects the Tile axis. Refuse a molecular system on this last route, incompatible families or axes, or mixing a positional subject with collections. Raise for invalid requests before acquisition. Valid requests can return different coverage outcomes for individual cells. Keep existing accession-based `KnowledgeQuery` and `knowledge_packet()` calls compatible. [Current packet API](../sabueso/tools/packet.py)

Start with captured knowledge and offline source explanations. For a separately qualified extension, accept `source_policy="acquire_missing"` at binding or on a direct getter. The default is `"captured"` in all three output modes. Reuse a suitable captured revision first, bound expansion to the subject and dependencies of the question, and attach new results, revisions and receipts to that query. Memoize a completed acquisition outcome, including partial failure, once per source, subject, request options and input revision. Repeating the question or changing its output mode on that query reuses the same outcome. A new acquiring query can retry. Original pins and captured-only queries remain reproducible. [Existing expansion contract](pending_proposals/card_deck_tile_transition.md#when-to-open-a-related-card-or-tile)

## Queryable property census

The first census below records the original design. Use the
[generated reference](../docs/content/user/decks.md#how-can-i-get-a-property)
for current names and source routes. `describe_property` follows the same
scope as `list_properties`. Pass a non-null `enrichment` mapping to the
appropriate Card planner for the revision-specific cost. The
[answer explanation](DECISIONS.md#separate-property-routes-from-the-scope-of-one-answer-2026-12-26)
reports individual missed requests and unchecked areas.

### 1. Declare the properties of every Card and Tile type

The census belongs to the Sabueso API. Key each type by object category and type name. Give every supported type an entry, including types with an empty census. [Card types](../schemas/card_schema_0.3.15.yaml) · [Tile types](../sabueso/core/tile.py) · [Property registry](../sabueso/core/molecular_properties.py)

| Object | Type | Canonical property names |
| --- | --- | --- |
| Card | `protein` | `canonical_sequence`, `annotated_binding_sites`, `sequence_changes`, `name`, `organism`, `taxon_id`, `pdb_entries`, `uniprot_accession`, `catalytic_activity`, `subcellular_locations`, `isoforms` |
| Card | `small_molecule` | `solubility`, `name`, `molecular_formula`, `inchikey`, `isomeric_smiles`, `molecular_weight`, `tpsa`, `hydrogen_bond_donors`, `hydrogen_bond_acceptors`, `logp` |
| Card | `peptide` | `entity_declaration`, `observed_sequences` |
| Card | `molecular_entity` | `entity_declaration`, `component_id` |
| Tile | `pdb_entry` | `resolution`, `experimental_methods`, `deposition_date`, `primary_citation`, `assembly_refs` |
| Tile | `publication` | `title`, `journal`, `publication_year` |
| Tile | `pdb_assembly` | `assembly_details`, `assembly_generators`, `assembly_operators` |
| Tile | `disease` | `name`, `definition`, `synonyms`, `equivalent_ids` |
| Tile | `assay` | `assay_organism`, `assay_confidence_score` |
| Tile | `clinical_study` | `title`, `study_status`, `study_conditions`, `study_phases`, `study_enrollment` |

Each property declares its scientific meaning, applicable types, value shape per subject, units when relevant, and the reader that locates its supporting SourceAssertions and reports coverage. Record its accepted spellings and any family shortcut. Types may share a canonical name when the question and result contract agree. Each applicable type must have a reader and a public fixture that demonstrates the answer and its source. Candidate properties enter the public census when they meet those conditions. The registry also supplies the user-reference tables. Reopening a historical Card reads its original schema. A legacy disease Card keeps its literal fields and the disease Tile owns its own scientific census.

### 2. List what can be asked before reading a value

`sab.list_properties(card_type="protein")`, a protein Card's `list_properties()` and `deck.proteins.list_properties()` return the same ordered tuple of canonical names. The equivalent type selector for a Tile is `tile_type`. A known empty type returns `()`. The two selectors are mutually exclusive. With neither selector, `sab.list_properties()` returns the full census grouped first by `cards` or `tiles`, then by type, so the empty types are discoverable too.

`deck.list_properties()` returns the union across all molecular Card types, including on an empty Deck. A bound query lists the names accepted in its bound scope. An unrestricted Tile collection uses the Tile union. De-duplicate shared names in registry order, the same order used for output columns. Listing uses type metadata alone and makes zero source calls. The default lists each canonical property once. With `include_aliases=True`, append its accepted spellings directly after the canonical name in each tuple. The reference documents each alias beside its target and scope.

### 3. Validate requests against their declared scope

| Request | Behavior |
| --- | --- |
| Unknown type or property, including on an empty input | Raise an argument error and show valid names for that scope. Suggest a close spelling when appropriate. |
| Standalone Card or Tile, explicit `card_type` or family shortcut | Validate every supplied flag against that type. Reject the whole request before reading a property or contacting a source if any flag is invalid. A Card with a conflicting explicit `card_type` raises an argument error. A typed Deck filter with zero matches still accepts the properties of that type. |
| Unrestricted Deck or explicit collection, including a list of one | Accept the union for that category. Preserve order and duplicates. Each incompatible row has value `None` and status `not_applicable`. A valid request with zero rows returns empty columns. |
| Admitted property whose value is missing or disputed | Return the existing detailed coverage, conflict or binding outcome through `output="both"`. An eligible protein with an unknown sequence remains a valid subject of the question. |

With a MolSys, the selected molecule indices still determine the rows. A `card_type` filter limits the Cards that may supply values. A family shortcut also filters the native molecules by type. An attached Tile can support a molecular answer. The Tile axis serves questions about that Tile's own properties. [Selection and copy order](#selection-and-copy-order)

A named shortcut selects one property. On a Deck it accepts the binding and output options. On a bound query it accepts `output` and `return_indices`. Both forms reject an attempt to supply a property flag. Use the general getter for several properties at once.

**Names and aliases.** Accept exact canonical keywords and explicitly declared aliases in one pass. For the first census, admit `canonical_sequences=True` as a spelling of `canonical_sequence=True`. Return the canonical name in multi-property output and use it for cached reads. Reserve bare `sequence` because even a protein can have a canonical sequence, an isoform sequence and a sequence of residues represented in a deposited chain. A scientific `sequence=True` request should explain that distinction and point to `canonical_sequence` when applicable. The positional call `card.get("sequence")` still traverses the literal stored section.

Reject alias and canonical name supplied together, or two aliases for the same target, even for equal flags or a `False` flag. Validate scoped names and Boolean values before omitting `False` flags. Require at least one `True`. Keep aliases disjoint from option names and canonical names, and reject chains or overlapping declarations with conflicting targets. A spelling suggestion requires a new call from the user. For `card_type="protien"` suggest `protein`. Pass MolSysMT selection expressions to their own parser verbatim.

**Use of ArgDigest.** MolSysMT declares the canonical attribute vocabulary as a `Domain` and assigns it to `get` through a `FunctionContract`. Its `AliasTable` declarations come from the same versioned mapping exposed by `msm.attribute.get_argument_aliases()` and can depend on an explicit `element`. In an offline check of local MolSysMT `b2d1a95bd`, `atom_names=True` and atom-scoped `name=True` both produced the dictionary key `atom_name`. ArgDigest rejected `atom_nam` with a suggestion of `atom_name` and raised `ArgumentConsistencyError` for two names for the same target, including two `True` flags. [MolSysMT alias API](https://git.uibcdf.org/MolI/molsysmt/src/commit/e701c54bc66a90e430aacca1e87d523f347aefdb/molsysmt/attribute/get_argument_aliases.py) · [Attribute domain](https://git.uibcdf.org/MolI/molsysmt/src/commit/e701c54bc66a90e430aacca1e87d523f347aefdb/molsysmt/_private/argdigest/domain/attribute.py) · [Getter contract](https://git.uibcdf.org/MolI/molsysmt/src/commit/e701c54bc66a90e430aacca1e87d523f347aefdb/molsysmt/_private/argdigest/function/basic_attribute_functions.py)

MolSysMT's value digester for `element` accepted `"atoms"` and `"ATOM"` and rejected `"atmo"` when reading `atom_index`. Within a selection expression the quoted string is a comparison value. On the bundled 1TCD, `molecule_type == "protein"` selected indices `[0, 1]` and `molecule_type == "protien"` selected `[]`. Sabueso owns the finite type vocabulary in `card_type` and delegates selection syntax to MolSysMT. [Element value digester](https://git.uibcdf.org/MolI/molsysmt/src/commit/e701c54bc66a90e430aacca1e87d523f347aefdb/molsysmt/_private/argdigest/argument/element.py)

In Sabueso, derive the ArgDigest `Domain` and caller-scoped `AliasTable` declarations from Sabueso's own census. Register the scientific getter's `FunctionContract` and enable its tables through `NORMALIZATION_SOURCE` in the existing configuration. Route direct and bound scientific getters through this check after dispatching literal Card reads. Use dedicated value digesters for `card_type` and `tile_type`, with exact type names and hints from the census. Check applicability to the bound subject before evaluation. Preserve the public Sabueso argument error and its SMonitor diagnostic for existing invalid calls. Keep the Boolean Tile meaning of `resolution` scoped to the scientific getter. Sabueso evaluates copy assignment, source coverage and units. [Sabueso's ArgDigest configuration](../sabueso/_argdigest.py) · [Argument contracts](ARGUMENT_CONTRACTS.md)

### 4. Verify discovery, retrieval and extensions together

1. Register the ten types and five existing properties. Check the type lists against the Card schema and supported Tile kinds. Compare discovery, admitted names and the generated reference for every type, including the empty ones. Run `python -m tools.property_census --write` to refresh the user reference after changing the registry. Verify it with `python -m tools.property_census --check`.
2. Wire discovery, scoped admission and aliases to the common getter. Test each property on a suitable capture through direct and bound reads and each declared shortcut. Compare value, source and detailed results for the same scope. Exercise the safe plural alias, canonical output keys, collisions in both orders, invalid names and type hints, and refusal of bare `sequence=True`. Retain a test of the literal call on a historical Card.
3. Use 1TCD, a mixed Tile collection and empty inputs to check row order, duplicates, missing values, molecule indices and the two native filtering behaviors. Exercise a test property shared by two types and verify each subject's own sources. Count source calls during discovery and rejected multi-property requests, including with `source_policy="acquire_missing"`. Expect zero.
4. Add `experimental_methods` for a PDB entry as the first extension. Use the captured method strings in source order and cite the assertions for the entry's `methods` field. For 1TCD expect `["X-RAY DIFFRACTION"]`, with support from the retained RCSB PDB `exptl` field. A standalone publication Tile rejects the property. The getter reports unknown coverage on a PDB capture that lacks the field. The extension is complete when its declaration, reader and fixture tests suffice for all applicable entry points and the generated reference. [PDB entry mapping](../sabueso/tools/tile.py) · [Query tests](../tests/core/test_molecular_query_offline.py)
5. Read `title`, `journal` and `publication_year` from publication Tiles captured through Europe PMC and ChEMBL. Return literal text for titles and journal labels, and an integer for the year. The citations retain the original field paths, including the enclosing Europe PMC `journalInfo` field for a nested journal title. Compare the supported results within each capture. Matching values retain all citations, while differing values appear as cited alternatives. Verify both public fixtures, reopening, unknown coverage, malformed fields and a mixed collection. [Publication Tile readers](../sabueso/tools/_linked_tiles.py) · [Publication getter tests](../tests/core/test_molecular_query_offline.py)
6. Populate the six remaining types from retained declarations. Read the molecular declaration for the Card's own subject. Peptide sequences retain the named projection rule and chain context. A native query may use the original verified local association for those declaration properties. Read assembly members from the original deposited declaration, disease names and definitions from their captured fields, ChEMBL organism and assignment confidence from the assay record, and clinical titles, statuses and conditions from the matched protocol. Test both shared property names, reopening, missing data and the original source locators. [Property readers](../sabueso/core/molecular_properties.py) · [Query tests](../tests/core/test_molecular_query_offline.py)
7. Add molecular identity and deposited PDB references. Preserve the ordered Card and native molecule axes, and cite the stored fields and association statements that support each value. Return the recorded isomeric representation with its original support. Molecular weight uses daltons and accepts corroborating values under the stored stated-precision rule. PDB entry and assembly references are available without loading their Tiles. Verify the 1TCD capture and the PubChem fixtures with distinct and corroborated identifiers. [Query tests](../tests/core/test_molecular_query_offline.py)
8. Add UniProt accessions, catalytic activity, subcellular locations and isoforms, with supporting statements per list item. Their absence retains the captured coverage status. Add TPSA as a PyUnitWizard area in both value and detailed output. Keep donor and acceptor counts as integers. Expose the retained logP values by method with supporting citations per item, and report disagreement within a method when it occurs. Verify 1TCD native molecule order, the P60174 isoform declarations and the two logP methods in the captured PubChem and ChEMBL records. [Query tests](../tests/core/test_molecular_query_offline.py)
9. Add disease synonyms and equivalent identifiers, and clinical study phases and enrollment. Keep MONDO's original synonym types and use its equivalence field. Return the native phase labels and the reported enrollment count and type separately. A partial enrollment record retains its supported fields. Verify the MONDO capture for `ORPHA:868` and the ClinicalTrials.gov capture for `NCT00123916`. [Query tests](../tests/core/test_molecular_query_offline.py)

## Property implementation order

| Generic flag and shortcut | Scientific contract and starting implementation |
| --- | --- |
| `canonical_sequence=True` · `proteins.canonical_sequences()` | Read the source-supported canonical protein sequence from the retained reference Card. Carry the sequence version and accession when available. Observed chain sequences and deposited constructs have distinct meanings. [UniProt mapping](../sabueso/mappings/uniprot.py) |
| `annotated_binding_sites=True` · `proteins.annotated_binding_sites()` | Start with the retained binding-site annotations. The existing reader also handles active sites, family sites and ligand contacts. Select binding-site records with their ligand, reference positions, scope and support. Coordinate contacts remain a separate question. [Site reader](../sabueso/core/ligand_sites.py) |
| `sequence_changes=True` · `proteins.sequence_changes()` | Start with retained natural variants and experimental mutagenesis, preserving the class, original residue, alternatives, deletions, numbering and source support. Comparing a particular construct with its reference is a separate operation. [Current sequence-change reading](../docs/content/user/card_exploration.md#read-retained-natural-variants-and-mutagenesis-development) |
| `resolution=True` · `tile.get(resolution=True)` | First standalone Tile property. Preserve the sequence of deposited quantities, units and citations. Admit further Tile kinds when a concrete field and fixture establish their meaning. [PDB Tile acceptance](../tests/core/test_pdb_entity_deck_offline.py) |
| `solubility=True` · `small_molecules.solubility()` | A source-dependent follow-up. Identify and qualify a documented compound source with usable terms, measurements, original locators and a public fixture. Keep each value or reported range, unit, compound form, solvent, temperature, pH, method and measured/estimated status as supplied. Use PyUnitWizard for physical quantities, preserve verbatim qualitative statements, and retain contradictory records. Publish this flag after demonstrating acquisition, mapping, coverage and source explanations. [Source adoption](SOURCE_ACCESS.md) · [Field conventions](FIELD_PATHS.md) |

## Delivery and verification

Each increment has a separately testable exit. Implement the direct getters, family shortcuts and bound queries over one property definition and one result formatter. Each definition declares its name, supported subject types, multiplicity, extraction rule, support reader and coverage interpretation. Preserve autocomplete and useful signatures for implemented fields. ArgDigest validates public options and flags, SMonitor reports diagnostics, and scientific invariants also hold when digestion is skipped. Reject an unknown flag, an empty request, a non-boolean flag or an invalid output mode before reading sources.

Wire the methods on the existing [Deck](../sabueso/core/deck.py), [Card](../sabueso/core/card.py) and [Tile](../sabueso/core/tile.py) classes. Put the mixed-input constructor under `sabueso.tools` and export `query` at the [package entry point](../sabueso/__init__.py). Reuse Deck occurrence and pin validation. Capture each necessary input once for a bound query and keep occurrence order separately, avoiding full Deck serialization per copy. Keep the shared evaluator in `sabueso.core`, with optional MolSysMT calls at the native-input boundary. Add public argument contracts in the [existing digesters](../sabueso/_private/argdigest/argument/). Introduce a stored field or source-specific mapping when adopting a property that requires it, following the [schema policy](SCHEMA.md).

Three existing argument names need compatibility tests at the public entry points.

| Existing argument | How to integrate the new call |
| --- | --- |
| `field_path` accepts a restricted vocabulary for curation. The current literal `Card.get` accepts arbitrary stored paths. | Dispatch the legacy positional and `field_path=` forms before passing scientific options to a separately digested request. Test a stored path outside the curation vocabulary, a missing path, and rejection of mixed literal/scientific calls. [Field-path digester](../sabueso/_private/argdigest/argument/field_path.py) |
| `resolution` already denotes an `EntityResolution` in `ambiguity_deck()`. | Validate the scientific flag in the common Boolean property check. Test that `tile.get(resolution=True)` succeeds and that `ambiguity_deck(True)` still fails while a valid legacy resolution works. [Resolution digester](../sabueso/_private/argdigest/argument/resolution.py) |
| `subject` already normalizes a UniProt accession for knowledge packets. | Give the new constructor the parameter `query_input`. Test `sab.query(deck)`, `sab.query(cards=[card])` and the existing string-based `KnowledgeQuery(subject=...)` separately. [Subject digester](../sabueso/_private/argdigest/argument/subject.py) |

Only flags set to boolean `True` project columns. A recognized `False` omits that property. Reject a request with zero true flags, including on empty inputs. Return multiple properties keyed by name in the documented property order. Swapping keywords preserves the same columns and row order. An empty selection in a valid multi-property molecule query returns those named empty columns and, when requested, one empty index list.

| Increment | Implementation and exit criteria |
| --- | --- |
| 1. Captured Deck and Card | Implement `canonical_sequence`, the three output modes, the protein shortcut and the minimum bound query. Verify scalar vs collection, duplicates, empty Deck, ordered filtered occurrences and agreeing citations. Exercise a recorded conflict, a missing historical source record and an unrelated retrieval from the same database. Check the literal getter, extract/summarize, historical Card and legacy Deck. Prove zero network access and importability without MolSysMT. |
| 2. Native molecule axis | Implement selection, `card_type`, family intersection, indices and assignments. Run the seven-slot A/B/water example, the six-slot protein subset, unassigned B, repeated and reversed indices, empty and singleton selections. Compare with `msm.select`. Reorder the Deck independently of the system. Check repeated identical pins and competing revisions. Count one intrinsic read per distinct eligible revision, six protein slots and zero external fetches. Receive actual frozen 1TCD with the existing independent assignment, then omit it and retain the two unassigned protein slots. |
| 3. Multiple properties and reusable bindings | Add `sequence_changes` with source numbering, then request it alongside the canonical sequence. Implement named columns, mixed supplied Cards/Tiles and scoped caches. Check parity between short and generic calls, direct and bound queries, and each output mode. Evaluate another property after changing the original Deck or reordering a system. The old query must reproduce its capture and a fresh query must describe the new input. Reject stale bindings and retain duplicate member references. |
| 4. Residue questions | Add the annotated binding-site reader and per-copy group placement for both annotation properties. Use frozen 1TCD with a qualified coordinate file, then with the file absent, a mismatched revision and independent entity assignment only. Expect one canonical protein in the deposited Deck, two protein copies in the qualified system and the full 251-residue sequence in both, alongside the 248/249 observed chain lengths. Check an unrepresented position, insertions or numbering ambiguity, a selected chain, and two copies with different native group indices. Verify that an annotated site survives every placement failure. |
| 5a. Captured Tile pilot | Verify direct and bound PDB resolution, units, collection shapes, the legacy argument contract, exact sources after reopening and a mixed subject-axis error. This increment can ship on the existing offline Tile fixtures. |
| 5b. Optional source acquisition | A request in explicit acquisition mode may open its required Tile once. Repeat through all output modes and check source-call counts, a failed acquisition, partial coverage, retry in a new query and a read against the original pins. This is independent of the captured Tile pilot. |
| 6. Small-molecule measurements | Qualify the solubility source and selector together. Verify two measurements under different conditions, a missing qualifier, multiple citations, a compound with unqueried data and a Deck without eligible small molecules. Repeat all three output modes and preserve units through structured export. Scientific source coverage is the condition for shipping this property. |

Extend the existing [entity Deck](../tests/core/test_pdb_entity_deck_offline.py), [occurrence](../tests/core/test_deck_exploration_offline.py), [sequence change](../tests/core/test_card_sequence_changes_offline.py), [ligand site](../tests/core/test_ligand_sites_offline.py), [Tile](../tests/core/test_tile_transition_acceptance_offline.py) and [argument contract](../tests/core/test_argument_contracts_offline.py) controls where they own the behavior. Add focused public-entry tests for the new axis, output modes and equivalences. On Linux in editable `MolI_dev@3.14`, run the affected modules with `python -m pytest -m "not online" --receptor=llm`. Use a broader offline checkpoint when shared changes warrant it. Update the user guide with runnable examples and the API reference as each increment passes. [Test selection policy](TESTS.md)

**Implementation outcome.** All four Card types and six Tile kinds have queryable properties. The common getter also reads retained assembly declarations, independently of native coordinate placement. Further coordinate formats and assembly placements require their own source-to-copy correspondence cases. [Census delivery and verification](#4-verify-discovery-retrieval-and-extensions-together)

**Initial baseline checked on 2026-12-07.** With the Linux editable checkouts in `MolI_dev@3.14` (Sabueso `d15c3b641519`, MolSysMT `2f220165f72c`), the frozen 1TCD file yielded 167 native molecules, protein indices `[0, 1]`, an empty index vector for an empty selection, and `[1, 0, 1]` for those repeated indices. Selecting groups 0 and 248 yielded exactly those two groups and both molecules. The captured Card's literal sequence had length 251 and its explanation identified UniProt record `P52270`. The existing independent-assignment and coordinate-correspondence tests both passed. These measurements preceded the initial getter implementation.

## Direct molecular property lookup

**Implemented and qualified in the Linux development profile.** A researcher supplies a molecular system or identifying clues to `sab.get` and requests just the properties they need. Sabueso selects the sources needed for that question. The first delivery covers protein accessions, taxonomy, canonical sequences, reported sequence changes and small-molecule solubility. [User examples](../docs/content/user/direct_properties.md) · [Direct lookup acceptance](../tests/core/test_direct_property_lookup_offline.py)

### 1. Accept a molecular system or identifying clues

`molecular_system` is the optional first argument, also accepted by keyword. Delegate form detection to `msm.get_form()` and retain the original input for source correspondence. Start with native `MolSys`, PDB and UniProt accessions, single amino-acid sequences and single-compound SMILES. Accept one-letter sequences and standard three-letter sequences that MolSysMT can translate losslessly. If translation would drop a cap or change a modified group, retain the original groups and report the reason for skipping the exact-sequence search.

Use `pdb_id:1TCD` as the documented PDB spelling and accept `1TCD`, `pdb:1TCD` and `pdbid:1TCD`. Use the form selected by MolSysMT independently of the requested property. For overlapping text, the caller can specify `smiles:CCC` for propane or `amino_acids_1:CCC` for Cys–Cys–Cys. Track the provider's decision on bare `CCC` through its issue. [MolSysMT #719](https://git.uibcdf.org/MolI/molsysmt/issues/719)

Use the keyword-only `hints` mapping for identifying clues. The first protein search accepts a nonempty `name` and a positive integer `taxon_id` together when the system is omitted. With a system, either clue can narrow the protein candidates. Match the exact taxon and check the name against source-declared names. A clue contradicted by an established assignment leaves the selected molecule's cell in place with value `None`. Record the clue, the assignment and the reason in its binding. Validate unknown keys, invalid types, insufficient clues and property flags through the usual argument checks before acquisition. [Protein name and organism resolver](../sabueso/resolver/entity_resolver.py) · [Argument contracts](ARGUMENT_CONTRACTS.md)

```python
match = sab.get(
    hints={"name": "Triosephosphate isomerase, glycosomal", "taxon_id": 5693},
    uniprot_accession=True,
    taxon_id=True,
    output="both",
)
changes = sab.get(sequence, hints={"taxon_id": 9606}, sequence_changes=True)
```

`hints["taxon_id"]` constrains the search. The top-level `taxon_id=True` requests the taxon reported for each answer. For clues alone, use UniProt's paged search and check its coverage and each possible match. Compare the taxon ID and the source-declared full or alternative names, including short names. Ignore case and surrounding or repeated whitespace. Preserve punctuation and qualifiers. Reuse full entries returned by the search. If a search row omits the names, fetch its entry once. [Paged UniProt results](../sabueso/tools/db/uniprot.py)

A single verified exact match answers for that record when the search is complete and every possible match has been checked. Partial coverage, missing verification or multiple exact matches keep the result open. For example, the frozen search for `triosephosphate isomerase` in taxon `5693` returns only `P52270`. That wording yields a candidate. The record declares the full name used above. [TcTIM search](../temp_data/uniprot_search/triosephosphate_isomerase__5693.json) · [TcTIM source record](../temp_data/P52270.json)

### 2. Return one cell per selected molecule

For a molecular input, preserve the order, repeated indices and empty selections of `msm.select(..., element="molecule")`. One selected molecule gives a list of length one, even for a sequence or a SMILES. Each cell holds that property's value, so a compound with two measurements yields `[[measurement_a, measurement_b]]`. Sequence strings expose residue groups. When molecule indices or a native selection are needed, select on `msm.convert(sequence, to_form="molsysmt.Topology")`. This group-only topology supplies the single molecule index `[0]` without generating coordinates. An ordinary whole-sequence search can use the sequence directly.

A PDB accession uses the molecule order of the model MolSysMT loads for that accession. Read the coordinate input once for the topology and source correspondence. Retain the entry revision and model. Apply the chosen offline or replay policy to the coordinate download as well as the database clients. If the required topology cannot be obtained, propagate the public error for the cause (`NotArchivedError`, `OfflineError`, `RecordNotFoundError` or `ConnectorError`). A residue selection on a UniProt accession follows the same rule when it needs the source sequence. An empty selection has zero known indices. Once the selected indices are known, a missing property source affects only the cells that need it. [Selection and copy order](#selection-and-copy-order) · [Source errors](../sabueso/core/errors.py)

```python
indices, accessions = sab.get(
    "pdb_id:1TCD",
    selection='molecule_type == "protein"',
    uniprot_accession=True,
    return_indices=True,
)
assert indices == [0, 1]
assert accessions == ["P52270", "P52270"]
```

`return_indices=True` wraps the payload in `(molecule_indices, payload)`. Multiple properties give a dictionary of aligned columns keyed by canonical property name. A clues-only request has one search subject and returns one cell per property directly, or a dictionary of those cells. Native selections and `return_indices=True` require a molecular input. Match candidate and property results back to their original cell even after a failed lookup.

### 3. Keep candidate answers attached to their source records

Record the source declaration supporting a molecular assignment separately from the assertions supporting a property. For the PDB input above, the deposit supplies the protein-to-UniProt link and can support the accession even if the UniProt sequence read fails. Accessions declared for distinct segments of a chimera retain their ranges and leave the whole-molecule accession unresolved. [Molecular correspondence](#linking-a-card-to-a-molecule)

A native `MolSys` can carry the same observed sequence while its deposit of origin is unknown. Accept the existing `entity_assignments=` and verified `coordinate_source=` routes for native systems. A sequence search alone yields candidates. A negative exact search for an observed fragment covers only that submitted sequence. When aligning a fragment to supplied or clue-derived records, name the collection searched and retain the observed and reference lengths and aligned span. [Sequence candidate search](../docs/content/user/sequence_candidates.md)

For an open identity, the subject's value is `None` and its supporting citation list is empty. A native molecule supported only by sequence is `unassigned`. Competing assignments or multiple admissible records in a clues-only search are `ambiguous`. In `output="both"`, expose `answer.binding["candidates"]` in source order. Each entry identifies the source and record, the match basis, and an `answer` for the requested property **of that candidate**. Keep the search coverage, including unchecked records, separately from each candidate's property coverage. Read candidate annotations from records already checked. If an additional source would be needed, mark that candidate's property `not_queried` and allow an explicit follow-up such as `sab.get("uniprot_id:P60174", sequence_changes=True)`. [Property answer and citations](../sabueso/core/molecular_properties.py)

```python
(reading,) = sab.get(sequence, sequence_changes=True, output="both")
for candidate in reading.binding["candidates"]:
    print(candidate["record_id"], candidate["answer"].status, candidate["answer"].value)
```

Keep natural variants and experimental mutagenesis under their original kinds, accession, reference positions and citations. A placement on a native copy additionally requires a verified residue correspondence. A missing placement leaves the source annotation readable by reference position.

### 4. Return measurements for the identified chemical form

`sab.get(smiles, solubility=True)` reads reported measurements for the compound represented by the SMILES. `sab.get(molsys, selection=ligand_selection, solubility=True)` asks the same question for each selected molecule. Establish the measured chemical identity from the source structure match or a source-backed assignment. For a native graph, obtain each selected molecule's atoms through MolSysMT's public molecule membership and reuse the verified chemical-state and bond-order checks. A native type of `unknown` permits a compound lookup when its chemical graph is sufficiently specified. Keep the original native type and selection. [Native chemical identity](../sabueso/tools/deck/entity_inventory.py)

The caffeine SDF represents ordinary hydrogens explicitly. The BigSolDB record represents them implicitly. Give the comparison of these depictions its own rule version alongside `native_pubchem_isomeric_smiles@1`, retaining both original representations and the supporting PubChem record. Require the same isotope labels, connectivity, bond orders, charge, hydrogen counts, stereochemistry and components after normalizing redundant ordinary hydrogens. A salt, a different protonation state or an unspecified stereoisomer requires its own source support. An InChIKey alone is insufficient for this comparison.

For an original PDB input, the model can supply an explicit nonpolymer component declaration for a native copy. If its atom graph lacks chemical detail, read the declared component's stereochemical SMILES from the Chemical Component Dictionary, verify the deposited component code and formula, and compare that depiction against PubChem. Retain the component, native instance, file hash and revision in the binding. In 3PTB, CCD `BEN` expresses imine stereochemistry that PubChem CID `2332` leaves unspecified. The lookup preserves both descriptions and leaves the solubility unresolved.

The first source is BigSolDB 2.0, joined by a supported PubChem CID. Give a supplied `bigsoldb_client` precedence. For ordinary calls, connect the existing snapshot reader to the active `sabueso.mirrors.using(...)` context for an explicitly installed, checksum-verified CSV. With no configured source, return `None` and `not_queried`. [Local source policy](CACHE_POLICY.md) · [BigSolDB reader](../sabueso/tools/db/bigsoldb.py)

```python
(measurements,) = sab.get("smiles:Cn1c(=O)c2c(ncn2C)n(C)c1=O", solubility=True)
indices, by_ligand = sab.get(
    molecular_system=molsys,
    selection=ligand_selection,
    solubility=True,
    return_indices=True,
)
```

Return one item per original row, with its experimental solute mole fraction and temperature as PyUnitWizard quantities, solvent, publication and row citation. Preserve missing form, pH or method as unknown. Complete consultation for an identified compound with zero rows gives `[]` in that compound's cell. A failed read gives `unavailable`, and incomplete coverage stays `partial`. [Solubility properties and source coverage](../docs/content/user/decks.md#read-small-molecule-solubility)

### 5. Share property definitions and acquire only what the question needs

Declare direct acquisition on the existing property census and reuse its aliases, source parsers and property readers. The current routes follow the [generated property census](../docs/content/user/decks.md#queryable-properties).

| Requested properties | Inputs with a direct acquisition route | Source of the answer |
| --- | --- | --- |
| `uniprot_accession`, `taxon_id`, `canonical_sequence`, `annotated_binding_sites`, `sequence_changes`, `name`, `organism`, `pdb_entries`, `catalytic_activity`, `subcellular_locations`, `isoforms`, `oligomeric_state` | Protein molecules selected from a PDB entry or native system, a MolSysMT-recognized UniProt accession, a protein sequence, or protein name and taxon | The source-declared assignment can supply the accession. Use the verified UniProt record for taxonomy, the canonical sequence and typed annotations. A sequence-only candidate carries its own answers. |
| `biological_assemblies`, `interfaces` | Deposited assembly context or a supported protein identity for interface lookup | The deposited entry supplies assemblies. PDBe-KB supplies the protein interface records. |
| `name`, `molecular_formula`, `inchikey`, `isomeric_smiles`, `molecular_weight`, `tpsa`, `hydrogen_bond_donors`, `hydrogen_bond_acceptors`, `logp`, `pubchem_cid`, `inchi`, `connectivity_smiles`, `rotatable_bonds` | A verified compound from a native system, PDB component or SMILES | All requested fields use the same verified PubChem record. |
| `chembl_id`, `aromatic_rings` | A verified PubChem compound | One UniChem link to a ChEMBL record that confirms the same standard InChIKey. |
| `chebi_id`, `chemical_classes`, `chemical_roles` | A verified PubChem compound | A verified UniChem link to ChEBI. Use the captured classification rule for original memberships and role assignments. |
| `solubility`, `molar_solubility` | Compounds selected from a PDB entry or native system, or a single-compound SMILES | A verified compound identity supplies the PubChem CID. BigSolDB supplies the measured mole fractions, source-derived concentrations and conditions. Filter either column by solvent or temperature against one shared read per CID. |

Reject a property outside this direct census with `ArgumentError` before source access. For a supported property, a known incompatible molecule (such as water queried for a protein accession) gives `not_applicable` in its slot. Insufficient identity or chemical state leaves the value unresolved with its reason. Use the same `PropertyAnswer` and `SourceCitation` for direct and captured reads. With the same subject, source records, revisions and scope, both paths must agree on values, original citations, coverage and conflicts. Preserve acquisition and assignment history for the route actually used. [Property census](#queryable-property-census) · [Source access](SOURCE_ACCESS.md)

`output="value"` is the default. `output="source"` projects the citations, and `output="both"` includes the value, sources, status, alternatives, coverage and binding. Output mode changes presentation. Plan the same source operations in each mode, reuse an acquisition across repeated copies and requested properties within the call, and perform placement separately for each copy. Use focused source readers without constructing a full Deck or expanding associated Cards and Tiles. Honour the configured online, offline or replay policy. When a recording lacks an answer, retain `not_queried` and its reason. [Access and replay policy](CACHE_POLICY.md)

### Implementation order and acceptance

| Step | Observable outcome at `sab.get` |
| --- | --- |
| 1. Form dispatch, selections and protein identity | Compare the four 1TCD spellings against `msm.select` and the deposited UniProt link. Expect `[0, 1]`, two `P52270` cells and 251 reference residues for each copy. Repeat with reversed, repeated and empty indices. Read an independent `MolSys` with and without an assignment. Reuse the mixed A/B/water/A/B/A/B case to check copy order, two distinct protein reads and the water slot. Exercise `CCC` and both prefixes against `msm.get_form()`. [1TCD regression](../tests/core/test_molecular_system_query_journey_offline.py) · [Mixed-system control](../tests/core/test_molecular_query_offline.py) |
| 2. Protein clues and annotations | Exercise the exact TcTIM name, the broader search term, a taxon filter on a sequence and a truncated search with one exact hit. Capture the exact-name query before using it as a positive offline case. Verify one- and three-letter inputs and a projection that loses residue information. The frozen HsTIM sequence finds `P60175`, `P60174` and `V9HWK1` with partial coverage. Compare each candidate's changes and citations with its own entry. [Candidate cases](../tests/tools/test_sequence_candidates_offline.py) · [Annotation cases](../tests/core/test_card_sequence_changes_offline.py) |
| 3. SMILES to measurements | Freeze genuine PubChem structure-match and compound responses for the caffeine lookup used by both chemical input routes. Resolve the SMILES to CID `2519` and return one molecular cell with all 103 recorded BigSolDB measurements. Compare rows 3812 and 3813 in ethanol at 293.2 and 298.2 K, and the water measurement at row 26581. Exercise the configured snapshot, explicit client, absent configuration, unreadable snapshot and complete zero-row lookup. [Caffeine fixture](../temp_data/bigsoldb/caffeine_2_0.json) |
| 4. Selected ligand in a native system | Use the public MolSysMT caffeine SDF, select molecule `[0]` and verify its 24 atoms, including explicit hydrogens, with no residue groups. Expect the same CID and measurement rows as in step 3. Repeat with insufficient bond-order provenance and isotope, charge or stereo mismatches. Expect an unresolved cell, its reason and zero BigSolDB requests for that molecule. [Native chemical-state controls](../tests/core/test_tile_transition_acceptance_offline.py) |

For each step compare the three output modes under identical frozen inputs, count distinct source requests and run with network access disabled. Exercise a missing coordinate input during replay and a known PDB accession link alongside an unavailable sequence. Check that a failure for one molecule preserves a successful neighbour, two properties can share a source read, and an unsupported flag causes zero requests. For direct citations, pin the original source capture or dataset revision and row. Check parity with the captured getter wherever both have the same supporting records. Publish runnable user documentation for each route once its focused offline checks pass. [Test selection policy](TESTS.md)

The closeout checks compare all three projections and their source requests across the four stages. Card and Deck comparisons use the same source records and check values, citations, coverage, status and alternatives. The two caffeine identity routes share one BigSolDB read by CID, including within a repeated native selection. The offline controls also distinguish a missing sequence needed to apply a UniProt residue selection from a missing property on an already selected molecule. [Closeout tests](../tests/core/test_direct_property_lookup_offline.py)
