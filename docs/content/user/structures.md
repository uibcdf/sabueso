# Structures

A protein's structures are knowledge about the protein. Experimental structures are
`has_structure` relationships; predicted models are `has_predicted_structure`. The two
are never mixed, and no single structure stands for the protein. Sabueso retrieves what
the sources state about each structure; loading coordinates belongs to MolSysMT.

## Experimental structures

`sabueso.resolve(..., structures="all")` fetches from RCSB every PDB entry UniProt lists
for the protein (or pass a list of PDB ids). `card.structures()` then gives, per
structure:

- method, resolution, R-free and release date;
- UniProt ranges and coverage, with a derived coverage class (`full_length`, `partial`,
  `fragment_or_peptide`; fragments are excluded unless `include_fragments=True`, and the
  exclusion is reported);
- the construct: sample length, expression host and expression tags;
- the substitutions against the reference sequence (`N16D`, in UniProt numbering) and
  the modified residues;
- ligands, flagged when the PDB declares them the subject of investigation;
- per chain, the UniProt ranges that have coordinates (`observed`);
- per chain, the helices and strands the entry assigns, in UniProt numbering, with the
  program that assigned them (`secondary_structure`, e.g. PROMOTIF).

Retained experimental relationship qualifiers can additionally include
`membrane_segments` from OPM or PDBTM through RCSB. Inspect these original
source-scoped declarations with `card.relationships("has_structure")`; they are
not columns of `card.structures()` and are not certified by its coordinate check.

```python
import sabueso

card, _ = sabueso.resolve("P60174", structures="all")
view = card.structures(region=[[12, 20], [95, 100]])  # UniProt positions and ranges
for item in view["items"]:
    print(item["structure_ref"], item["resolution"], item["r_free"], item["released"])
    print("  ", item["state"], item["substitutions"], item["ligands_of_interest"])
    print("  ", item["complete_chains"], item["missing_in_region"])
print(view["excluded"])  # fragments and peptides, by default

rows = card.table("structures", region=[[12, 20]])  # the same, as flat rows
```

`region` adds, per chain, the residues of that region without coordinates
(`missing_in_region`), the chains that have them all (`complete_chains`), and the
region's positions in a helix or a strand (`secondary_structure_in_region`). A chain the
entry assigns no secondary structure to is left out: not stated, never coil.
Native Card/Deck requests outside an admitted canonical sequence raise
`ArgumentError`; a position outside that sequence is not a residue missing
coordinates. Per-Card requests must name protein Cards present in the Deck.

**Development request budget.** Region requests have a default
`region_budget=100_000`: at most 100,000 input terms and 100,000 distinct requested
positions across recipient protein Cards. Overlapping ranges and duplicate
positions count once per Card; repeated input terms still count toward parsing
cost. The request is checked before expanding ranges. Exceeding the budget raises
an explicit `ArgumentError` with the size, budget and recovery route; nothing is
silently clipped or sampled. To request a larger workload deliberately:

```python
larger = card.structures(region=[[12, 20]], region_budget=200_000)
unrestricted = card.structures(region=[[12, 20]], region_budget=None)
print(unrestricted.workload)  # original request and effective receiving budget
```

The same keyword is available on `deck.structure_inventory`, structural
`deck.explain` and `card.table("structures", ...)`. `None` disables the application
workload ceiling; scientific scope and original reference bounds still validate.
This budget bounds request normalization, not all downstream memory or response
bytes. Native dictionary results expose a separate defensive `.workload` receipt;
their scientific dictionary contents and JSON serialization stay unchanged.
The receipt is for this invocation and is not added to a stored Card or its
SourceAssertions. Flat table lists retain their existing representation.

Each structure has a derived `state`:

- method and coverage class;
- sequence: `reference`, `mutant` (RCSB states an engineered mutation), `chimera`, or
  `differs` (a difference no source calls engineered);
- ligands: `ligand_of_interest`, `no_ligand_of_interest`, `no_ligands` or `unstated`;
- the oligomeric state of the assemblies the authors defined; the software's only when
  the authors defined none. `oligomer_basis` says which, and `oligomer_disagreement`
  flags a software prediction the authors' assemblies do not include. An example is
  2V5B, a monomerization structure that software predicts as a dimer;
- whether other entities are present (`in_complex`).

Development uses `structure_state@3` with
`experimental_structure_coordinates@1`. Each row's `coordinate_scope` reports
whether the original canonical sequence and source-declared residue mapping
support a comparison. This is separate from declaration admission. It verifies
retained original RCSB polymer alignments, entity sequences, instance observations
and their recorded projection; it never aligns sequences or infers correspondence
from equal residue numbers. A source-declared accession axis does not establish
equal source/reference revisions; unstated revisions remain explicit.

If these inputs are missing, malformed, contradictory or unsupported, regional
completeness and sequence comparisons remain `None`, with the exact reason.
`complete_chains=None` means unknown; an admitted comparison returning `[]` means
no chain covers the requested region completely. Original qualifiers remain
available through `card.relationships("has_structure")` and the explorer's source
links. The retained coverage fraction/class still describes the recorded normalized
ratio and fragment filter; it does not certify coverage of a changed reference.
The check is conservative per declaration: incomplete instance scope makes that
declaration uncomputed while other supported declarations remain comparable.

**Numbering.** Positions are in UniProt numbering. Depositors and papers often use their
own numbering, often the mature protein's. `author_substitutions` gives each substitution
as the authors number it (UniProt `E105D` is `E104D` in 2VOM). `author_numbering` gives,
per chain, the author residue numbers of UniProt positions;
`sabueso.mappings.rcsb_structures.author_position(segments, position)` reads them.

**Partial entries.** When RCSB fails on the per-chain data of an entry, the entry is kept
without it and recorded as `partial`, with a warning. What is missing (observed
residues, ligand contacts) is then `None`, never assumed.

A structure fetched before card schema 0.3.4 has no construct data, and its state is
`None`, never assumed. Refresh the card to fetch it again ({doc}`upgrading`).

## Several proteins side by side

`deck.structure_inventory(regions=...)` puts the structures of several proteins side by
side, grouped by state (development rule `structure_inventory@3`). A state that every protein has is
marked `shared`: it is where like can be compared with like, e.g. the apo wild-type
dimers of two orthologs.

```python
from sabueso.core.deck import Deck

focus, _ = sabueso.resolve("P52270", structures="all")
other, _ = sabueso.resolve("P60174", structures="all")
deck = Deck([focus, other])
regions = {focus.id: [[12, 20]], other.id: [[12, 20]]}  # each in its own numbering
inventory = deck.structure_inventory(regions=regions)
for group in inventory["states"]:
    print(group["shared"], group["state"], group["structures"])
print(inventory["not_inventoried"])  # structures without a known state, with the reason
```

- **Regions per card.** Numbering differs between proteins, so give `regions` per card
  (`{card.id: region}`).
- **Unknown states.** Structures whose state is unknown are listed apart
  (`not_inventoried`), with the reason: not requested, not found, source error, or
  unavailable original mapping inputs or incompatible reference support. Inspect
  each item's `coordinate_scope` for its precise comparison boundary.
- **Choosing the grouping keys.** `group_by` chooses what defines a group. For example,
  `group_by=("method", "coverage", "sequence", "ligands:interest")` reads ligands
  coarsely: a structure without ligands and one with only additives are both
  `none_of_interest`.
- **Relating substitutions across proteins.** Give `residue_maps={card.id: {position:
  reference position}}` and `reference=other.id`, for example from a MolSysMT
  alignment.
  - Substitutions are then placed in the reference protein's numbering.
  - `shared_substitutions` lists those found in several proteins, e.g. E105D in both
    orthologs.
  - The key `substitutions` groups mutants by them.
  - Without a map, equal numbers in two proteins are never taken as equivalent
    positions.
  - Development inventory @3 requires a source-backed target `reference` Card,
    known source Cards and one-to-one, in-bounds positive position mappings.
    A nonidentity map for the reference itself is refused. The derivation retains
    the exact supplied maps and target Card pin. These maps express caller-supplied
    correspondence; they never establish molecular identity or a new alignment.

The inventory states facts and groups them; it never chooses a structure.

### Explain an inventory item

The relationship-scoped behavior below is development work for 0.15.0.
Published 0.14.0 uses explanation @1 and has no `relationship_id` selector.

Pass the same inventory options to `deck.explain`, with the protein's card id and a
`structure_ref`:

```python
why = deck.explain(focus.id, structure_ref="pdb:1SUX", regions=regions)
print(why["status"], why["reason"], why["item"], why["group"])
for member in why["members"]:
    print(member["relationship_ref"])
    for assertion in member["source_assertions"]:
        print(assertion["source_assertion_ref"], assertion["asserted_value"])
```

`structure_inventory_explanation@4` records every protein card's exact pin and the
normalized options, including residue maps. `rules` names the coverage, state and
inventory, declaration-admission and coordinate rules. For a grouped item, `members` holds the stored relationship and
supporting SourceAssertions of **every member of its group**. Each reference is pinned
to the card state read. The statements retain their own subject, source, version,
retrieval and acquisition, together with retrieval-archive links when recorded.

When several retained relationships name the same PDB, a reference-only request
returns `status="ambiguous"`, every original candidate and its relationship-level
support. It does not choose a declaration. Pass the exact original id to select one:

```python
if why["status"] == "ambiguous":
    for candidate in why["candidates"]:
        print(candidate["relationship_id"], candidate["relationship_ref"])
    # Choose the original declaration you want to inspect.
    selected_id = input("Exact relationship id to inspect: ")
    one_declaration = deck.explain(
        focus.id,
        structure_ref="pdb:1SUX",
        relationship_id=selected_id,
        regions=regions,
    )
    assert one_declaration["relationship_id"] == selected_id
```

The id is scoped to that Card and structure. A different/missing id returns
`not_on_card`; it never falls back to another declaration. Human explorer items
already know their exact relationship id, so `item.explain()` selects that row
directly. Exact original row/state membership binds group support, even when
several groups share a PDB label. An excluded fragment does not exclude an admitted
sibling. Existing saved @1 readings retain their original policy without backfill.
Rows and support members count retained declarations. Repeated PDB labels do not
establish distinct physical structures, independent observations or experiments.

Experimental declarations now use `experimental_structure_admission@1`. Their
subject must match the protein explicitly named by the Card id; its retained
UniProt identifier must agree and have no identity conflict. Missing or foreign
subjects and uncertain Card identities remain in `card.structures()["unplaced"]`
(or `deck.structure_inventory()["unplaced"][card.id]`), with the original
relationship, reason and source locations. They never enter focal groups. This
scopes a declaration; it does not validate a sequence/coordinate mapping or merge
entities. An exact explanation of such a declaration has `status="unplaced"` and
keeps its original source support. In the human explorer, `view.exclusions` also
lists these records with their explanations, apart from display filters. An empty
admitted set does not mean the protein has no structures.

Compact pages include `declaration_admission`: counts refer to the whole captured
inventory before display filtering, with a bounded inspection link for excluded
and unplaced originals. Those counts do not describe independent experiments or
external absence. An inapplicable or identity-less request instead reports
`status="not_evaluated"` with null counts and link, retaining the original reason.
Reading an available link makes no source query:

```python
reader = focus.access()
page = reader.select("structures", fields=["structure_ref"]).page(max_bytes=8192)
admission = page["declaration_admission"]
print(admission["unplaced_declarations"])
originals = reader.read(admission["exclusions_location"]).page(max_bytes=8192)
```

Fragment exclusion remains a separate option. `include_fragments=True` does not
admit a foreign subject. Inventory Card ids must be distinct: separate snapshots
with equal ids cannot be addressed independently by that result. Original saved
inventory @1 and explanation @1/@2 readings retain their original decisions.

The experimental regional reader still has a separate original-reference gap
([#170](https://github.com/uibcdf/sabueso/issues/170)): a selected sequence changed
against its retained source support can receive an old coordinate projection.
Regional outputs currently describe retained mapping qualifiers; they do not
certify that those coordinates belong to the current selected sequence.

Other `status` values are `grouped`, `excluded`, `not_inventoried` or `not_on_card`. Excluded fragments
keep their classification; unknown states keep the inventory's reason. `not_on_card`
means no such relationship is recorded, never that the structure does not exist.
Conflicts, unknown values and assembly disagreements remain inspectable.

Support is attributed to the relationship (`support_basis: relationship`), rather than
inventing separate attribution for each qualifier. `reference_context` shows the pinned
card's sequence and length with their support and conflicts. These are stored context;
older mappings did not record the exact sequence and length they read when building
their qualifiers. The explanation does not claim to recover those historical inputs.

Explaining reads stored knowledge and does not contact a source. To revisit an exact
historical state, save the deck and load its returned pin:

```python
store = sabueso.KnowledgeStore("knowledge.db")
deck_ref = store.save_deck(deck, "comparison")
historical = store.load_deck(deck_ref)
why = historical.explain(focus.id, structure_ref="pdb:1SUX", regions=regions)
assertion = why["members"][0]["source_assertions"][0]
stored = store.source_assertion(assertion["source_assertion_ref"])
```

The pin stays readable after another acquisition is saved. A store lacking that pin
raises an error. Saving is required before resolving the returned item references in a
store; computing an explanation does not save anything.

## Find PDB polymer entities by sequence

Use `rcsb.get_homologs` with a single raw protein sequence or an exact
UniProt or versioned RefSeq protein Card. The default **keeps the sequence
local**. Outside strict replay, a call without a supplied client returns
`not_queried`. Only pass `allow_remote=True` when you have explicitly
chosen to send this sequence to the [RCSB Search API](https://search.rcsb.org/index.html).
A search does not order predictions or add relationships to the Card.

```python
from sabueso import RetrievalArchive
from sabueso.tools.db import rcsb


def read_templates(card, archive_path):
    archive = RetrievalArchive(archive_path)
    with archive.replaying():
        result = rcsb.get_homologs(card, limit=50, page_size=25)
        print(result["status"], result["reason"], result["total_count"])
        for hit in result["hits"]:
            print(hit["identifier"], hit["score"], hit["alignments"])
            entry = rcsb.get_template_assemblies(hit)
            for assembly in entry["assemblies"]:
                print(assembly["assembly_id"], assembly["entity_copies"])
                print(assembly["entity_occurrence_indices"], assembly["ligands"])
```

The example assumes both the pages and the selected entries were captured
with the same parameters. Keep each result's `retrievals` for pinned replay.
For supplied pages use a client with `search_sequence(query)` returning
`{"record": native_page, "retrieved_at": timestamp}`. The query contains
`sequence_sha256`, `start`, `rows` and the search settings. For a local
entry and header pass a separate `client=rcsb.FixtureRCSBClient(directory)`
to `get_template_assemblies`.

The report keeps every hit in source order, including self hits. A
`success` or `empty` result covers the reported count under the requested
filters. A caller limit, inconsistent counts, repeated identifiers or
an interruption after a page can leave a `partial` result. `unsupported`
and `unavailable` mean the request could not be used or answered.
Never treat them as an empty search.

Read native sequence identity, E-value, coverage and endpoints where
present in each node's `match_context`. RCSB's result score is a relevance
score. It cannot substitute for missing identity or coverage. The separate
entry read uses the hit's PDB identifier, obtains its revision and deposited
entity, and lists assemblies including those with zero or unresolved
copies. Each index in `entity_occurrence_indices` refers to the assembly's
`occurrences`. Different operators can generate copies of one chain.
A matching entity remains distinct from the query protein.

## Compare biological assemblies before loading coordinates

```python
import sabueso as sab

card = sab.get_card("P52270")
candidates = card.assembly_candidates("pdb:1TCD")
for entry in candidates["entries"]:
    for assembly in entry["assemblies"]:
        print(entry["structure_ref"], assembly["assembly_id"])
        print(assembly["target_copies"], assembly["ligands"]["status"])
        for occurrence in assembly["occurrences"]:
            print(
                occurrence["label_asym_id"],
                occurrence["operator_ids"],
                occurrence["operation"],
                occurrence["member"],
            )
```

Omit `structure_ref` to read the PDB entries linked to the Card, or supply
an `rcsb_client` for an offline capture. The result gives the Card pin,
canonical sequence and its sources, each PDB revision and the original
assembly declarations. An occurrence gives its label asym ID, operator IDs
and positions in the declaration. `identity` and `transformed` describe
the declared operators. Use `Card.find_in` to verify which copies are
represented in coordinates you have loaded.

Ligand membership is scoped to the assembly, with nonpolymer and branched
entity occurrences and water reported separately. `ligands.status ==
"absent"` requires a complete inventory and a verified declaration with
no nonpolymer or branched members. `incomplete` may include a partial
list. An operator-generated occurrence may include a ligand even when
its protein partner needs generation. The caller applies its own rules
for template selection, including the treatment of salts and ions.

`observed_ranges` uses the archived residue scheme and a concordant
UniProt correspondence. Sequence differences are comparisons with the
Card's captured sequence. Modified residues retain the original archive
record at the member's label asym ID. When the alignment spans differ,
as in 2V5B, the original declarations and their source locators support
inspection of the difference. `operation_budget` bounds expansion of
operator tuples across the request.

### Read deposited construct differences

An entry Tile exposes the rows the archive declares about the construct.
The same report appears as `construct_differences` on each entry returned
by `Card.assembly_candidates()`.

```python
entry = sab.get_tile("pdb_id:1MSS")
differences = entry.construct_differences()
for row in differences["items"]:
    print(row["label_asym_id"], row["kind"], row["reference_position"])
```

The report links each item to its original `struct_ref_seq_dif` row, the
header digest and the entry revision. A reference position belongs to the
accession declared in the deposit. The canonical position stays empty
until a separate correspondence establishes it. `not_stated` indicates a
complete header without this category. `unavailable` indicates that the
required header could not be verified.

### Compare a deposited construct with a protein Card

Use `compare_constructs` when the construct may contain a tag, substitution
or gap. The comparison runs locally on the Card and an entry Tile. Start
with a UniProt Card and a PDB entry it cites.

```python
import sabueso as sab

card = sab.get_card("uniprot:P52270")
entry = sab.get_tile("1TCD")
report = card.compare_constructs(entry)
for assembly in report["assemblies"]:
    print(assembly["assembly_id"], assembly["representation"])
    for copy in assembly["occurrences"]:
        index = copy["chain_index"]
        if index is None:
            continue
        chain = report["chains"][index]
        print(copy["label_asym_id"], copy["operator_ids"], chain["status"])
        if chain["status"] == "verified":
            print(chain["segments"], chain["deleted_reference_ranges"])
            print(chain["scheme"].get("unobserved_reference_ranges"))
```

All ranges are one-based and inclusive. In 1TCD, construct positions
1–249 correspond to Card positions 3–251. The first two Card positions
lie outside the declaration. Chain A includes position 3 in its construct
but lacks an observation there. Neither finding establishes a deletion.

Some entries supply only part of the UniProt sequence. For example, 1MO0
supplies positions 2–247 of Q10657. Sabueso checks the deposited letters
at the declared start, the alignment endpoints for each chain and the
corresponding RCSB regions. In both copies, construct positions 22–267
map to that interval. The expression tag at 1–21 and the insertions at
268–275 have no UniProt positions. A partial reference with multiple
alignments on one chain remains unresolved.

| Field on a verified chain | Meaning |
| --- | --- |
| `reference_interval` | Scope, start, end, length and SHA-256 of the verified reference letters. |
| `segments` | Contiguous pairs of construct and Card ranges. A declared gap breaks the segment. |
| `substitutions` | Paired positions with different letters and supporting declarations. |
| `deleted_reference_ranges` | Positions explicitly absent from the construct. |
| `inserted_construct_ranges`, `expression_tag_ranges` | Construct-only positions and the subset declared as expression tags. |
| `terminal_insertion_ranges` | Subset explicitly declared as insertions beyond the outermost aligned span. |
| `unmapped_reference_ranges`, `unmapped_construct_ranges` | Positions outside the verified correspondence with no assigned difference. |
| `scheme` | Observations according to the deposited residue scheme. Check its own status. |
| `coordinates` | Results of checking a specific molecular system. Defaults to `not_queried`. |

To check the actual groups, supply a native MolSys and the original
local BinaryCIF file together. The following example assumes that you
already have the file for the same PDB revision.

```python
import molsysmt as msm

path = "1tcd.bcif.gz"
system = msm.convert(path)
checked = card.compare_constructs(
    entry, molecular_system=system, coordinate_source=path
)
for chain in checked["chains"]:
    coordinates = chain["coordinates"]
    if coordinates["status"] == "verified":
        print(coordinates["groups"][0])
```

The group, molecule and chain indices in `groups` are zero-based MolSys
indices. An occurrence's `chain_index` instead addresses the report's
`chains` list. A transformed copy shares its source chain. An assembly
marked `requires_generation` needs its declared operators applied before
the corresponding physical copies exist. The comparison generates none.

Keep `graph_alignments` and `deposited_alignments` separate. When their
spans differ, inspect `graph_alignment_status` and the original
`construct_differences`. The comparison uses the checked sequence and
explicit gaps. It leaves uncertain chains without a position map.
See also [the exact RefSeq workflow](decks.md#find-structural-references-without-loading-structures).

### Compare a reviewed publication with a specific assembly

Pass reviewed claims with `assembly_claims` on `Card.assembly_candidates()`
or `Tile.assembly()`. The [worked file](
https://git.uibcdf.org/MolI/sabueso/src/branch/main/examples/user_journeys/assembly_claims.json)
contains two occurrence claims for 1TPD and a stoichiometry claim for 2JK2.
Use the file from a checkout to repeat the comparison.

```python
import json
from pathlib import Path

claims = json.loads(
    Path("examples/user_journeys/assembly_claims.json").read_text(encoding="utf-8")
)
tile = sab.get_tile("pdb_id:1TPD")
assembly = tile.assembly("3", assembly_claims=[claims[1]])
for comparison in assembly.fields["assembly_corroboration"]["value"]["comparisons"]:
    print(comparison["mapping"]["scope"], comparison["status"])
```

Each claim gives the PDB entry, revision and assembly ID, a PMID, a locator
and a reviewed paraphrase. Use `protein_occurrences` with label asym IDs,
operator tuples and a note explaining the mapping to the archive.
`stoichiometry` compares only the protein subunit count. Use `unavailable`
when the publication cannot support either comparison. A match reports
`agrees`, a difference reports `conflicts`, and an incomplete archive
comparison reports `unavailable`. Sabueso preserves the original archive
declaration and the reviewed statement. The candidate view also retains
out-of-scope claims in `unplaced_assembly_claims`.

## Predicted structures

`sabueso.resolve(..., predicted_structures=True)` adds the AlphaFold DB models of a
protein, and `card.predicted_structures()` lists them:

- the model version and the mean pLDDT with its bands;
- the range covered;
- the whole-sequence checksum comparison against the original reference input;
- the isoform only where UniProt explicitly states that membership. A different
  accession alone does not establish an isoform.

In development, predicted-structure scope @1/@2 verifies the corresponding stored
AlphaFold sequence context instead of using present Card fields as a substitute.

### Read local and interface confidence for an exact model

Call `card.predicted_structures(include_confidence=True)` for the original
versioned confidence and coordinate links when the captured provider record
identifies them. Open a prediction confidence Tile using the exact supplied
artifacts and their SHA-256 digests. For an AlphaFold DB model, use the accession
declared in its ModelCIF and the model version from the download record.

```python
from hashlib import file_digest
from pathlib import Path

import sabueso as sab


def artifact(path):
    with Path(path).open("rb") as stream:
        return {"path": path, "sha256": file_digest(stream, "sha256").hexdigest()}


tile = sab.get_prediction_confidence(
    {
        "provider": "AlphaFold DB",
        "model_id": "AF-P60174-F1",
        "accession": "P60174",
        "version": 6,
        "artifacts": {
            "coordinates": artifact("AF-P60174-F1-model_v6.cif"),
            "pae": artifact("AF-P60174-F1-predicted_aligned_error_v6.json"),
        },
    }
)
segment_with_flanks = tile.plddt("A", region=[[9, 24]])
global_scores = tile.fields["global_confidence"]["value"]
block = tile.pae(
    "AF-P60174-F1-predicted_aligned_error_v6.json",
    ("A", "A"),
    aligned_region=[[9, 12]],
    predicted_region=[[13, 24]],
)
```

The file hashes pin the selected bytes. Supply hashes from the same
trusted model record or export when you already have them. The manifest
records which version or sample the artifacts belong to. For formats
that omit those identifiers, Sabueso has only the supplied manifest and
the native coordinate and confidence fields it can compare.

`region`, `aligned_region` and `predicted_region` use positive
coordinate label sequence positions, with inclusive endpoints.
AlphaFold DB pLDDT has a residue axis and includes UniProt positions
when declared by the file. AlphaFold 3 pLDDT uses an atom axis.
PAE rows give the alignment frame and columns give the position whose
error is predicted. Returned PAE values use PyUnitWizard quantities in
ångströms. The Tile retains artifact hashes, axes and selected local and
summary fields. Supply the same PAE artifact again to read a block.
Each read bounds encoded and decoded artifact bytes and returned matrix
cells. The JSON reader parses the complete bounded input.

If the individual AlphaFold DB file URLs are unavailable, the EMBL-EBI
Dbfetch service offers `mmcif` and PAE `json` for a model ID. Check the
model revision against the prediction API when you capture the files.
[Dbfetch formats](https://www.ebi.ac.uk/Tools/dbfetch/dbfetch/dbfetch.databases?style=html#afdb)

For an AlphaFold 3 output, supply `provider="AlphaFold 3"`, the native
coordinate entry ID as `model_id`, the exported `sample` identifier and
optional `rank` and `version`. The manifest roles are `coordinates`,
`confidence` and `summary`. For a standard protein complex with verified
token axes, pass `("A", "B")` or `("B", "A")` to `tile.pae`. Use
`tile.interface_confidence(("A", "B"))` for original chain-pair scores
with a stated summary axis. Monomer interface queries are inapplicable.
Some older summaries omit chain IDs. Supply the full confidence JSON from
the same sample. Sabueso uses the first occurrence of each ID on its token
axis and verifies every directional PAE minimum against the summary within
the precision of the exports. The result reports its axis basis.
A model can also contain modified residues and ligands. The Tile preserves
their original matrix offsets and reports unbound token indices in
`unmapped_tokens`. Blocks report `partial` when the requested range
contains both verified and unbound tokens. AlphaFold Server atom pLDDT
is retained from the confidence JSON. Its cross-check against the CIF
accepts an absolute difference of up to 0.10 score points.
A missing confidence field is `not_stated`. A supplied field whose axis
cannot be bound is `unavailable`. A contradictory sample, digest,
coordinate axis or confidence value raises `ConnectorError`.
[AlphaFold 3 output format](https://github.com/google-deepmind/alphafold3/blob/main/docs/output.md)
New context @2 accepts `sequenceStart`/`sequenceEnd` and the legacy
`uniprotStart`/`uniprotEnd`: coexisting pairs must agree, and invalid or incomplete
pairs cannot silently fall back to another alias. The complete `range_basis`
retains each original declaration. Legacy-only models and historical @1 contexts
keep their original interpretation. Coverage refers to the **original whole-reference input** and is
computed only for a source-declared focal accession, supported matching MD5 and
valid whole-sequence range/length. It describes the declared sequence span, not
observed atoms or experimental equivalence. Partial fragments, missing/conflicting
inputs, other accessions and unbound historical context remain uncomputed.
`coverage_scope`, `context_state` and the complete `sequence_context` explain the
result. `recorded_isoform` and `recorded_sequence_matches` preserve old flags
without certifying their missing original basis. A differing checksum does not
identify the cause or age of a sequence difference. Migration reports the gap;
refresh acquires a new context while the original pin remains unchanged.

Models are kept apart from experimental structures: `card.structures()` never counts
them.

### List AlphaFold DB complex candidates

```python
from sabueso.tools.db import alphafold

reading = alphafold.get_prediction_candidates("P48499", include_complexes=True)
for model in reading["models"]:
    print(model["model_id"], model["version"], model["chain_occurrences"])
```

The default query reads monomers. An expanded query groups the provider
rows by entry and version and keeps the original row assertions. Each
candidate reports its chain occurrences, declared composition and artifact
URLs. The chain rows can cover only part of a declared composition.
`chain_occurrences_status` records whether the occurrence list is complete,
partial or conflicting.

Each `chain_occurrences` item has `chain_id`, `accession`,
`reference_start`, `reference_end` and `source_assertion_id`. The interval
is inclusive on the reported reference. Missing or unresolved fields are
`None`. `composition` entries have `identifier_type`, `identifier` and
`stoichiometry`. The candidate's `artifacts` maps each available role to
its URL. The roles are `coordinates` (ModelCIF), `pae`, `plddt`, `bcif`,
`pdb`, `pae_image` and `msa`.

`complexes_status="absent"` means the completed expanded response reported
no complexes. `unavailable` means the response leaves the complex scope
unclear. Request failures raise the source exception.

### Open the versioned files for a selected candidate

```python
model = next(
    row
    for row in reading["models"]
    if row["model_id"] == "AF-0000000066251434" and row["version"] == 1
)
with alphafold.open_prediction_bundle(model, accession=reading["accession"]) as opened:
    bundle = opened["bundle"]
    tile = opened["confidence"]
    pae_path = bundle["artifacts"]["pae"]["path"]
    ab = tile.pae(pae_path, ("A", "B"))
    ba = tile.pae(pae_path, ("B", "A"))
    ab_metrics = tile.interface_confidence(("A", "B"))
```

The context fetches the candidate's versioned ModelCIF and any advertised
PAE and pLDDT files. It verifies the links and parses the artifacts before
yielding. Each `bundle["artifacts"]` item gives `path`, `sha256` and `url`.
The temporary filename follows the compression of the received bytes.
Gzip responses use `.cif.gz` or `.json.gz` and keep their original
bytes, URLs and SHA-256 digests.
The paths are temporary and expire on context exit. You can keep the Tile,
version and digests after exit. Supply the same PAE bytes again to read
matrix blocks later.

Use `RetrievalArchive.recording()` around lookup and opening to capture their
responses, or `RetrievalArchive.replaying()` to repeat them offline. Pass
`expected_hashes={role: digest}` to verify that a repeat uses the known
bytes. A client supplied as `client` can implement
`prediction_artifact(url, *, max_encoded_bytes)` and return the original
bytes. With existing local files, use `sab.get_prediction_confidence()`
directly.

Sabueso verifies the native confidence chain declarations against the
coordinate label-asym axis before returning data. In the tested AlphaFold
DB export, ModelCIF reports global ipTM and the pair metrics ipSAE, pDockQ2
and LIS. `interface_confidence()` returns these pair metrics in `value`
and the model-wide ipTM in `global_metrics["iptm"]` when declared. The
Tile preserves the original declarations. Pair metrics
without a usable chain label remain unavailable. An absent metric reports
`not_stated`. A complete chain axis establishes the model indexing for a
comparison. The caller decides whether the model meets its scientific criteria.

## Secondary structure and isoforms (UniProt)

A protein card keeps what UniProt states about both:

- `features_positional.secondary_structure`: helix, strand and turn segments, in UniProt
  numbering. Each one names the structures it was read from (`structures`, e.g.
  `["pdb:9F69"]`), and one entry often mixes several. They describe those structures,
  not the protein in every state or construct. For one structure and chain, use the
  structure's own `secondary_structure` (above).
- `annotations.isoforms`: the isoforms of the entry, with their ids, names, synonyms and
  sequence status. `annotations.alternative_products` keeps what produces them and
  UniProt's note on the list (e.g. "Additional isoforms seem to exist.").
- `features_positional.alternative_sequence`: the segment each isoform replaces or
  lacks, with the isoforms the entry links to it. A segment an isoform lacks is
  `substitution: {"missing": true}`.

```python
card, _ = sabueso.resolve("P60174")
for item in card.get("features_positional.secondary_structure")["value"][:3]:
    print(item["element"], item["location"]["sequence"]["start"], item["structures"])
```

An entry with no isoform list gives `not_stated` in `card.knowledge_state()`, never "one
isoform". Isoform sequences are not fetched.

## Oligomer, interfaces and ligand sites

What sources state about the oligomer, the interfaces between chains and the residues
ligands contact is in {doc}`sites_and_interfaces`.
