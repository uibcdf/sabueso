# Resolving an entity

## Get one molecular Card

```python
import sabueso as sab

card = sab.get_card("P52270")
```

Search by a protein name or short name recorded by UniProt, together with the
organism:

```python
card = sab.get_card(name="Triosephosphate isomerase", organism="Trypanosoma cruzi")
card = sab.get_card(name="TIM", organism=5693)  # Trypanosoma cruzi
card = sab.get_card(name="TIM", organism=5702)  # Trypanosoma brucei
```

An NCBI taxonomy ID filters to the exact taxon. An organism-name search can
include strain entries. The same resolution policy and candidate reporting apply
to both forms. Abbreviations used in publications, such as `TcTIM` and `TbTIM`,
are searchable through this route when UniProt indexes them as protein names.

Pass enrichment options such as `structures=["1TCD"]` or `interfaces=True` when
you need those details. An ambiguous query raises `ResolverError`; the candidates
are available in `error.extra["resolution"]["candidates"]`. A missing record raises
`RecordNotFoundError` and a failed source request raises `ConnectorError`. Use
`get_tile()` for PDB entries or diseases and `get_deck()` for a PDB entry's molecules.

### Optional enzyme synonyms from BRENDA

To resolve published enzyme synonyms such as `TcTIM`, supply a BRENDA synonym
index. Download the official JSON release after accepting its CC BY 4.0 terms,
then build the index once in a directory you can reuse or share.
[BRENDA download](https://www.brenda-enzymes.org/download.php)

```python
from sabueso.tools.db import brenda

brenda.build_synonym_index("brenda_2026_1.json.tar.gz", "brenda-synonyms.sqlite")
client = brenda.SnapshotBrendaSynonymClient("brenda-synonyms.sqlite")

rows = brenda.get_synonyms("TcTIM", client=client)
card = sab.get_card(name="TcTIM", organism=5693, brenda_client=client)
```

To use the index for an entire session, set `SABUESO_BRENDA_SYNONYM_INDEX` to
the index path. With the 2026.1 index configured, `sab.get_card("TcTIM")`
returns `P52270`. A scoped name lookup tries UniProt first and consults the
index after a complete UniProt search finds no matches. An NCBI taxonomy ID
is translated to its scientific name for the BRENDA lookup. The resolved
UniProt accession supplies the Card, whose resolution retains the original
BRENDA record and citations. `TIM` without a taxon returns multiple candidates.

## A protein Card from a supplied FASTA record

Use this offline route when your reference is a particular published
record and you have no confirmed UniProtKB or RefSeq accession.
The example uses a synthetic record.

```python
import sabueso as sab

card = sab.get_protein_card_from_fasta(
    b">example.1 description\nMasK*\n",
    record_id="example.1",
    source_ref="synthetic:example#proteins.fa",
    source_release="1",
    taxon_id=1,
)
answer = card.get(supplied_sequence=True, output="both")
assert answer.value == "MASK"
assert card.get(taxon_id=True) == 1
assert card.get(canonical_sequence=True) is None
print(card.pinned_ref(), answer.sources)
```

Pass FASTA bytes or UTF-8 text. When reading a file, prefer
`Path(...).read_bytes()` to preserve its line endings. Supply the
exact first token after `>`. It must occur exactly once, even in a
multi-record input. Sabueso retains only that record. Whitespace and
one terminal stop are removed from the sequence and letters become
uppercase. Internal stops, gaps and empty sequences raise an error.

- `source_ref` identifies the supplied source. Include the member path
  when citing a record from an archive. Supply a release or the parent
  `artifact_sha256`. Sabueso stores this parent digest as declared by
  the caller. It has no access to that external file.
- `expected_record_sha256` checks the selected bytes from the header
  through the last byte before the next header or the end of the input.
  This includes the final newline when present.
- `expected_sequence_sha256` checks the normalized ASCII letters alone.
  Both checks are optional and reject a mismatch.

Inspect `card.quality["supplied_reference"]` for the source, record,
taxon and digests. The taxon is your declaration. The header supplies
no authority identifier, oligomeric state or structural annotation.
The sequence lives in `sequence.supplied`. Programs that require a
canonical sequence should continue to request `canonical_sequence`.
To use this record in another workflow, explicitly accept the supplied
reference and cite its pin. Rebuild it from the original inputs if needed.

## Record a Card lookup

With a development version of Recorda that provides `recorda.call`, request the
Card and its operation record together.

```python
card, lookup = sab.get_card("P52270", return_recorda=True)
result = lookup.operations[0]["outputs"]["resolution"]
print(result["card_ref"], result["rules"]["items"])
```

The record identifies the pinned Card and summarizes the resolution status,
candidates, rules and sources consulted. `items` holds a bounded sample and
`count` gives the total. Use the Card or the original resolution to inspect the
complete scientific result. The call also joins an active Recorda session when
the flag is omitted, with the usual Card as its return value.

An explicit request outside a session creates a private journal. Its location
is available as `lookup.journal_path`. If the call raises, the original exception
includes a note with the journal path and operation ID when recorded. A session
that excludes the `scientific_analysis` profile returns an empty
`excluded_by_policy` operation view alongside the native result.

## Inspect the resolution

`sabueso.resolve(query, **options)` returns the Card together with the decision.
Inspect the status and candidates even when the query produces no Card:

```python
import sabueso

card, resolution = sabueso.resolve("P52270")
print(resolution.status)  # resolved, ambiguous, not_found, unsupported or error
print(resolution.decision["route"], resolution.decision["rules"])
```

## What a query can be

| Query | Entity |
|---|---|
| a UniProt accession (`P60174`, `uniprot:P60174`) | protein |
| an isoform (`P60174-3`) | the protein, with the isoform in `resolution.qualifiers` |
| `pdb_id:<id>` | a structure record with the mapped proteins in `resolution.related` |
| `EntityQuery(name=..., organism=..., include_subtaxa=False)` | protein, found by name within an organism (taxon id or scientific name) |
| `chembl:<id>` or a bare ChEMBL id | small molecule |
| `pdb.ligand:<code>` | small molecule (PDB Chemical Component Dictionary) |
| `pubchem:<cid>` | small molecule |
| `chebi:<number>` or `CHEBI:<number>` | small molecule with a ChEBI standard InChIKey. See [reaction participants](bioactivities.md#open-a-participant-card-on-demand). |
| `inchikey:<key>` or a standard InChIKey | small molecule |
| `smiles:<SMILES>`, `inchi:<InChI>` or a bare `InChI=…` | small molecule, the compound PubChem states the structure is |

Small-molecule cards are anchored at the standard InChIKey, whichever record the query
names. `entity_type=` overrides the route.

For `resolve("pdb_id:1TCD")`, the resolved structure reference is `pdb:1TCD`.
`pdb:` and `pdbid:` are accepted as input aliases.

### A structure as the query

A SMILES or an InChI is not an identifier. Sabueso asks PubChem which compound the
structure is (rule `pubchem_structure_lookup`) and builds that compound's card, anchored
at the InChIKey PubChem states. It never computes a key from a structure: that would
make identity depend on the toolkit and its version.

```python
card, resolution = sabueso.resolve("smiles:CC(=O)OC1=CC=CC=C1C(=O)O")  # aspirin
resolution.decision["structure"]  # the structure as given, PubChem's CIDs, retrieval
```

- A structure PubChem does not hold is `not_found`, and one it cannot read is
  `unsupported`, with PubChem's message. Neither gets a card.
- One structure matched to several compounds is `ambiguous`, with the candidates as
  `pubchem:` ids.
- Stereochemistry, tautomers and salts are as PubChem handles them, not normalized by
  Sabueso. A SMILES without its stereocentres is matched to the compound whose
  stereochemistry is undefined, which is a different compound. A salt is its own
  compound.

## Ambiguity is reported, never chosen silently

A name matches several entries more often than not. Sabueso never resolves from a
truncated or ambiguous result:

```python
from sabueso.resolver import EntityQuery

card, resolution = sabueso.resolve(
    EntityQuery(name="triosephosphate isomerase", organism=5693, include_subtaxa=True)
)
print(resolution.status, resolution.decision["rules"])
for finding in resolution.decision.get("identity_audit", []):
    print(finding["finding"], finding["refs"], finding["basis"])
```

- **One preference, stated.** When one candidate is a reviewed (Swiss-Prot) entry and the
  others are not, the policy `prefer_reviewed@1` chooses it. The rule is recorded, and
  the others stay listed as `alternatives`.
- **Ambiguous results.** When no preference decides, the status is `ambiguous`, with the
  `candidates`. `sabueso.ambiguity_deck(resolution)` turns them into a deck to inspect.
- **Identity audit.** The candidates are audited (`protein_identity_audit@1`), gene
  loci first, then sequence:
  - `possibly_same_as`, for review: redundant entries or strain variants;
  - `same_gene`: fragments and isoforms;
  - `distinct_genes`: paralogs, however similar their sequences.
  Nothing is merged. When two entries state their gene in databases that do not overlap
  (NCBI Gene for one, an organism database for the other), the basis says
  `gene_loci: not_comparable`. Pass `ncbi_gene=True`, and NCBI Gene is asked whether
  one gene lists both entries as its products (`gene_products` in the basis).
- **Curated names.** A name a publication uses, recorded in a curation store, anchors a
  resolution by name: `resolve(EntityQuery(name="TcTIM", organism=5693),
  curations=store)` ({doc}`literature_and_curation`).

## Options

Options are passed to the tool that answers the query. An option that tool does not
take is refused, never ignored.

**Proteins**

| Option | Adds |
|---|---|
| `structures=["1TCD", ...]` or `"all"` | RCSB details of experimental structures ({doc}`structures`) |
| `predicted_structures=True` | AlphaFold DB models |
| `interfaces=True` | PDBe-KB interface residues ({doc}`sites_and_interfaces`) |
| `ligand_sites=True` | PDBe-KB ligand binding sites |
| `family_sites=True` | InterPro family sites on the sequence |
| `chembl={}` or `{"limit": 1000}` | ChEMBL bioactivities ({doc}`bioactivities`) |
| `bindingdb={}` | BindingDB affinities, grouped with ChEMBL's measurements |
| `pubchem_bioassay=True` | PubChem BioAssay results; declared copies lead to their originals |
| `string={"required_score": 700}` | STRING functional associations |
| `taxonomy=True` | NCBI Taxonomy ranks and ancestors of the organism |
| `ncbi_gene=True` | NCBI Gene, for the identity audit of a resolution by name |
| `gtex=True` | with `exon_usage=True`: the ontology term GTEx states for each tissue of gnomAD's pext (UBERON, or EFO for a cell line); the tissue views list them as `tissue_terms` |
| `uniref=True` | the UniRef clusters UniProt places the entry in, and the other members of its UniRef90 cluster (`clustered_with`): related sequences of other strains or species, never the same entity |
| `oma={}` | OMA's orthologs of the protein (`ortholog_of`), when OMA states the accession with an exact sequence match; options `rel_type` (`"1:1"`…) and `taxa` (NCBI taxon ids) |
| `sabdab=True` | SAbDab's antibody structures of the protein: per antibody, its heavy and light chains and every antigen SAbDab assigns to it, where a chain UniProt states is the protein is one of them |
| `gpcrdb={}` | for a receptor GPCRdb states is the entry: its class and family, its segments (TM1-7, loops), the generic number of each residue in every scheme (Ballesteros-Weinstein…), and each structure's activation state, ligands and signalling protein |
| `klifs={}` | for a kinase KLIFS states is the entry: its group, family and subfamily, the conformation of each of its structures (DFG, αC helix, ligands) and its 85 pocket residues, placed through a structure you also ask for |
| `curations=store` | the curated statements recorded for the entity |

**Small molecules**

| Option | Adds |
|---|---|
| `unichem=True` (default) | the records UniChem links to the InChIKey |
| `pubchem=True` | the PubChem records UniChem links |
| `chebi=True` | ChEBI's classes, roles (biological, chemical, applications) and definition, for the ChEBI entry UniChem links and whose stated InChIKey is the molecule's |

## Profiles

A profile names a versioned set of options, so a study states which baseline it
builds:

```python
card, resolution = sabueso.resolve("P52270", profile="structural_baseline@1")
print(resolution.decision["profile"])  # name, the options it gave, those you overrode
```

- `minimal` selects `identity@1`. A protein keeps the UniProt entry, including
  its sequence, annotations and references, without optional source requests.
- `enzymology` selects `enzymology@1`. For proteins it adds PDBe-KB ligand
  sites, InterPro family sites, ChEMBL and BindingDB measurements and BRENDA
  modulators. Ask separately for kinetic laws or individual PDB entries.
- `structural_baseline@1` asks for every experimental structure, interfaces, ligand and
  family sites, and ChEMBL bioactivities.
- A published profile never changes; a change becomes a new version. Options you pass
  explicitly override the profile, and the override is recorded.

## Enrich and prune a protein Card

Start with the UniProt entry and choose additional questions as you go.
Keep the returned Card each time. The input Card and Decks that contain it
keep their original content.

```python
import sabueso as sab

base = sab.get_card("P52270", profile="minimal")
plan = base.plan_enrichment(binding_sites=True, binding_affinities=True)
print(plan["sources"])  # possible reads, without contacting the sources

rich = base.enrich(binding_sites=True, binding_affinities=True)
sites = rich.proteins.binding_sites()
affinities = rich.get(binding_affinities=True)

light = rich.prune(binding_affinities=True)
basic = light.prune(profile="minimal")
```

The initial Card may already answer part of the question. In the archived
TcTIM example, two site observations come from UniProt. Adding PDBe-KB brings
the count to eight. Removing that request leaves the two original observations.
These are source observations and can describe overlapping sites.

| Request to `enrich` | Scope to add when missing |
| --- | --- |
| `canonical_sequence`, `mutation_effects`, `sequence_changes`, `annotated_binding_sites`, `annotated_active_sites`, `catalytic_activity`, `activity_regulation` | Already covered by the UniProt reading, including possible omissions |
| [`regulatory_relations`, `activity_regulators`](bioactivities.md#who-regulates-the-activity-of-this-protein) | SIGNOR for the UniProt accession and its supported organism, also available through `signor=True` |
| `binding_sites`, `site_mutations` | PDBe-KB ligand sites |
| `binding_affinities`, `ligand_measurements` | ChEMBL and BindingDB with molecule links |
| `reported_ligands` | PDBe-KB and both assay sources |
| [`ligand_profiles`](bioactivities.md#read-one-profile-per-ligand) | PDBe-KB, both assay sources and BRENDA. Add selected `structures` for entry measurements and `enzyme_kinetics` for SABIO-RK. |
| [`ligand_site_links`](bioactivities.md#which-tested-ligands-have-a-reported-binding-site) | PDBe-KB and both assay sources. Supply chemical identity Cards separately when reading the result. |
| `inhibitors`, `activators` | ChEMBL and BRENDA |
| [`ligand_effects`](bioactivities.md#what-was-measured-for-a-reported-inhibitor-or-activator) | ChEMBL, BRENDA and PDBe-KB ligand sites |
| `functional_effects` | PDBe-KB, both assay sources and BRENDA |
| `enzyme_modulators`, `interface_mutations` | BRENDA or SKEMPI respectively |
| `reaction_participants` | [Rhea](bioactivities.md#which-compounds-participate-in-the-reactions-of-this-protein) via the original UniProt links |
| [`reaction_ligand_links`](bioactivities.md#which-reaction-participants-have-reported-sites-or-measurements) | Rhea, PDBe-KB, ChEMBL and BindingDB |
| `enzyme_kinetics`, `kinetic_participants` | SABIO-RK |
| `road_sites`, `q_biolip_sites` | ROAD or Q-BioLiP respectively |

You can also use `base.enrich(profile="enzymology")` or request specific
sources with `structures=["1SUX"]`, `interfaces=True`, `family_sites=True`,
`predicted_structures=True`, `ligand_sites=True`, `chembl={"limit": 25}`,
`bindingdb={}`, `brenda=True`, `skempi=True`, `road=True`, `q_biolip=True`, `rhea=True`
or `sabio_rk=True`. Use `taxonomy=True` for the ranked NCBI lineage and
`reactome=True` for pathway and reaction links. On a human protein, use
`base.enrich(clinvar_records="VCV000012470.2")` for an [explicit variant record](bioactivities.md#which-canonical-position-corresponds-to-the-reported-variant).
Use `prune(clinvar_records=True)` to remove the selected set. Access
requirements for these sources still apply.

- `plan_enrichment` separates `acquire`, `retained` and `blocked`. Its
  `sources` list includes possible supporting reads such as UniChem. A source
  can have no applicable identifier or require a local client.
- `enrich` retries failures and keeps successful reads, including partial
  results and explicit absence. A second concept can share an existing source
  without another lookup. Its request is recorded so it survives pruning.
- `prune` works locally. Use the same concept or profile that requested the
  data. With both affinities and inhibitors requested, pruning affinities keeps
  ChEMBL for the inhibitors. An explicit source removal such as
  `prune(chembl=True)` removes that source across requests. Use
  `prune(structures="1SUX")` to release one deposit while retaining its
  original UniProt reference. The minimal projection removes all supported
  optional requests. It preserves the original annotations and local curation.
- `light.refresh()` asks again for the anchor and the remaining source scope.
  Use source overrides such as `rich.refresh(chembl={"limit": 100})` to change
  a limit. Supply `curations=` again when rebuilding with a curation set.
  Use `sab.refresh_card` to also receive the resolution.
- Pass a KnowledgeStore or its path as `store=` to `enrich`, `prune` or
  `refresh` to save the input and result. Pruning leaves saved versions and
  retrieval history intact. Load the original pin for an exact historical copy.

These protein requests require a current-schema Card with a supported,
unambiguous UniProt reference. An older capture missing the target pointers
may need the same UniProt entry version and sequence to recover them.
Sabueso refuses a minimal projection with unsupported source requests, a
removal that would leave a dangling reference, or an assay change that would
split shared PubChem BioAssay copies. Keep that Card and choose a narrower
change or build a separate Card. Getters only read the selected capture.

## Enrich a small molecule

Start from the exact ChEMBL record. This example defers even the
cross-reference lookup until the first question about chemical roles.

```python
base = sab.get_card("chembl:CHEMBL90555", unichem=False)
plan = base.plan_enrichment(chemical_roles=True)
print(plan["sources"])  # UniChem and ChEBI
drug = base.enrich(chemical_roles=True, chemical_classes=True)
print(drug.get(chemical_roles=True))
light = drug.prune(chemical_roles=True)  # classes still need ChEBI
original_scope = light.prune(profile="minimal")
```

A current small-molecule Card needs a source-supported standard InChIKey.
Sabueso reads the retained UniChem links or requests them once. It checks
the linked record and its full key before adding its assertions. Conflicts
between providers remain visible. A lookup failure can be retried. A
missing link does not establish absence of a property.
To start from a question, [inspect a detailed answer](decks.md#what-would-complete-a-compound-reading)
and check its suggested source scope against the same Card.

| Property request | Linked record |
| --- | --- |
| `chemical_roles`, `chemical_classes`, `chebi_id` | ChEBI |
| `chembl_id`, `aromatic_rings` | ChEMBL |
| `pubchem_cid`, `connectivity_smiles` | PubChem |

Use `unichem=True` for links alone. `chebi=True` and `pubchem=True` request
the corresponding records directly. On molecules the minimal projection
withdraws incremental requests only. It keeps the original acquisition,
including any optional records originally obtained together.
`refresh()` reads the seed record again and repeats the surviving requests.
Change incremental scope first with `prune()` or `enrich()`. For a ligand
Deck, refresh reads the original CCD and ChEMBL record identifiers. A
different standard InChIKey stops the update.

## Update selected Deck members

```python
deck = sab.get_deck("1TCD")
plan = deck.plan_enrichment(card_type="protein", binding_sites=True)
print(plan["members"])
rich = deck.enrich(card_type="protein", binding_sites=True)
print(rich.proteins.binding_sites())
light = rich.prune(member_indices=[0], binding_sites=True)
```

The same selectors work with `refresh()`. Member positions are zero-based
positions in this Deck. For a mixed inventory select the relevant Card
type or positions. With both selectors every selected member must match
the type. With neither, every member must support the request.
Enrichment validates the whole selection before the first lookup and
reads each distinct input Card revision once. The returned Deck retains
member order, the original Tile, candidate Cards and occurrence numbers.
Each occurrence has an independent Card. Save this new Deck to persist
its inventory. The optional `store=` saves the selected Card revisions.

## What the card records

- `card.quality["entity_resolution"]` holds the resolution: its sources, the rules
  applied, the alternatives and the identity links.
- `card.quality["enrichments"]` holds one outcome per requested enrichment: `added`,
  `not_found` or `error`, with the source release. A truncated result says so (for
  example, "ChEMBL returned 25 of 493 records").
- `card.quality["retries"]`, when present, lists the requests the build asked again,
  per source and reason: a transient HTTP status (429, 500, 502, 503, 504), a lost
  connection, or an `unreadable_body`, a 200 answer that was not the JSON asked for.
  A request that still failed is that source's `error` in `enrichments`.
- `card.knowledge_state()` says, per area and source, what is known, in conflict, not
  stated, not asked or unavailable ({doc}`concepts`).

## Working offline

Every source has a fixture client that reads saved responses. Pass them to `resolve` to
build cards without network access, for example in tests:

```python
from sabueso.resolver import EntityResolver, FixtureRCSBClient, FixtureUniProtClient
from sabueso.tools.db.chembl import FixtureChEMBLClient

resolver = EntityResolver(
    FixtureUniProtClient("temp_data"), rcsb_client=FixtureRCSBClient("temp_data")
)
card, _ = sabueso.resolve(
    "P52270",
    resolver=resolver,
    chembl={},
    chembl_client=FixtureChEMBLClient("temp_data"),
)
```

The online clients are the default. To query a source without building a card, see
{doc}`tools/db/sources`.
