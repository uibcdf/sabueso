# Sabueso development audit, 2026-12-11

[Audited source](https://git.uibcdf.org/MolI/sabueso/commit/355c606822dc4a809c0d08e3346b3d0e1b7d7209) · [Design review #23](https://git.uibcdf.org/MolI/sabueso/issues/23) · [Previous assessment](GLOBAL_AUDIT_20261104.md)

The findings below describe the audited revision. See the
[follow-up checks](CHECKPOINT.md#development-audit) for the changes on main.

## Recommendation

Keep the molecular Card, Deck and Tile model. The two entry points already serve
different needs well. A researcher can ask a question directly with `sab.get`,
or retain the exact subjects and revisit them with `get_deck`, `get_card`,
`get_tile` and `query`. The next engineering work should make those answers
reliable to replay and easy to interpret. The next scientific question is how
much support a statement has when several records reuse the same source.

This is a review and a proposed work order. No scientific default, consumer
policy or release plan changes follow from it. The [comparison decision](DECISIONS.md#use-typed-comparison-for-new-native-calls-2026-12-11)
preceded this audit.

| Order | Work and owner | Observable completion |
| --- | --- | --- |
| 1 | Restore test discovery and packet regression coverage in Sabueso | Full offline collection exits zero. Both affected modules pass with the six original lookups and strict glossary checks intact. |
| 2 | Verify complete retrieval records under [#20](https://git.uibcdf.org/MolI/sabueso/issues/20) | An inconsistent record fails before use. Original archives and exact ordered replay still work. |
| 3 | Expose source support and scope under [#172](https://git.uibcdf.org/MolI/sabueso/issues/172) | A consumer can distinguish a shared automatic annotation, a cited observation, a scoped claim and missing support offline. |
| 4 | Settle comparison scope and property discovery under [#23](https://git.uibcdf.org/MolI/sabueso/issues/23) | Input order cannot determine admissibility. Users can discover valid properties for the chosen route before fetching anything. |
| Independent review | [#129](https://git.uibcdf.org/MolI/sabueso/issues/129) for scientists, [#128](https://git.uibcdf.org/MolI/sabueso/issues/128) and [#153](https://git.uibcdf.org/MolI/sabueso/issues/153) for researchers | A rationale per case, a separate decision on each default and uncoached task results. Engineering can proceed while reviewers are unavailable. |

## Reproduced findings

### 1. Test discovery stops before the suite can run

`python -m pytest -m "not online" --receptor=llm --collect-only -q` exited 2
in under six seconds. [The structure input tests](../tests/core/test_structure_input_offline.py#L25)
unpack every lookup into five variables at import. The shared PubChem input
grew from five to six records in `6fac9562` with the [documented caffeine
lookup](../temp_data/NOTICE.md). The individual module failed the same way.
The incomplete collection count cannot establish the suite size.

Select each case uniquely by notation, HTTP status and returned identifier or
fault. The five selectors in a successful temporary trial were SMILES/200/5978,
SMILES/200/3717450, InChI/200/5978, SMILES/200/0 and SMILES/400 with no CID.
Keep caffeine available to the direct getter. Check [Explorer's positional
lookups](../tests/explorer/test_resolution_offline.py) against a reordered
fixture too. Add collection to the cheap checks after shared input changes.

### 2. A packet test creates a contradictory serialized Card

The [time and content test](../tests/core/test_knowledge_packets_offline.py#L215)
passed both time assertions. A new retrieval time changed the pin and preserved
`same_knowledge`. The failure at line 228 was reproduced alone. The negative
control changed the canonical name in `sections` while leaving `entities`
unchanged. [Card admission](../sabueso/core/card.py#L1640) rejected the stale
glossary before the final packet comparison. Preserve this rejection.

In a temporary copy of the test, expect `StorageError` for the inconsistent
input. Then supply a deep copy of the fixture UniProt response with the altered
recommended name, run the normal resolver again and reopen the resulting
Card. Its glossary changed and the new packet returned `same_knowledge=False`.
All ten structure input cases and this packet test passed together in 11 seconds
on temporary copies. These trial edits were discarded. The two failures remain
in the audited checkout. Neither path calls the changed comparison default.

### 3. A retrieval reference can outlive a change to its metadata

[RetrievalArchive.record](../sabueso/tools/db/_archive.py#L146) includes the
request, response status, headers, retrieval time and content hash in the
reference. [The reader](../sabueso/tools/db/_archive.py#L250) checks the body
size and digest and returns the stored metadata under the supplied reference.
The distinction matters for a later claim about when a source was consulted.

Reproduction used an isolated SQLite archive, a synthetic URL and a constant
byte string. Recording two retrievals one day apart yielded distinct references
and equal content hashes. In the disposable database, changing just the first
row's timestamp to the second timestamp left the first reference readable
with the second date. This demonstrates a verification gap after local data
changes. No change to an actual retained archive was observed or attempted.

Share the canonical record projection between writer and reader, preserve the
original hash format and keep the separately stored source label outside it.
Check every covered field on direct reads, reuse and ordered replay. Include
a failed read followed by a valid retry, unchanged historical records,
response budgets and distinct retrievals of identical content. Preserve the
distinction between a missing record and an inconsistent one.

### 4. The short oligomer answer hides the scope of the source statement

The [UniProt mapping](../sabueso/mappings/uniprot.py#L565) retains native
evidence qualifiers and restricted molecule context. The [property reader](../sabueso/core/quaternary_properties.py#L45)
returns the normalized state, count, composition and literal text. The detailed
answer links source assertions. The [explanation](../sabueso/core/oligomer_explanation.py#L21)
allows manual inspection.

| Offline control | Result |
| --- | --- |
| P52270 | The statement reads `Homodimer` with no ECO entry in this fixture. |
| P60174 | The short value also reads `Homodimer`. Its explanation carries one PROSITE-ProRule reference and two PubMed references with their original ECO codes. |
| Synthetic P52270 copy with a molecule restriction | The short answer still reports `known`. The restriction survives in the detailed source record. |
| Two synthetic statements scoped to different isoforms | Both states appear together as `known`. The short values omit which isoform each describes. |

These are tests of representation. They establish neither agreement nor conflict
between biological conditions. The two automatic annotations reported in
[#172](https://git.uibcdf.org/MolI/sabueso/issues/172) require their own replay.
This review used the public fixtures above.

Add an explicit reading of support per declaration. Retain the original subject,
molecule or isoform restriction, exact Card and assertion references, source
version, ECO, rule and reference IDs. Give any interpretation a versioned mapping.
Show which declarations share a rule or citation, and distinguish mixed,
unknown, unqueried and incompatible scopes. Keep the plain value convenient,
with a way to see when a statement is restricted. Test saved replay and direct
versus captured reads. A reused rule or a shared paper alone cannot establish
independent experiments. Sabueso reports sources. Praxis owns selection and
Nextia owns Evidence.

### 5. Comparison admission depends on argument order

Using the protein and water Cards from the same offline `1TCD` Deck, the public
`compare_knowledge` method admitted the same pairs under explicit `@1`
and `@2`. Result shapes differ by design.

| Left | Right | Public call with digestion |
| --- | --- | --- |
| protein | water | `ArgumentError` |
| water | protein | Accepted, 20 fields |
| water | water | `ArgumentError` |

[The shared other-argument validator](../sabueso/_private/argdigest/argument/other.py)
documents protein ligand comparisons and restricts the right-hand Card.
Skipping digestion admitted all three pairs. The issue precedes the choice of
rule. Define the admissible pairs per operation. For the next change, restrict
protein-specific questions symmetrically and test same-kind molecular Cards,
mixed kinds, missing types, skipped digestion and both rules. Document the
scope of the distinct `Card.compare` method too.

## Product and architecture

### What already works across boundaries

- **Molecular queries.** [The native-system journey](../tests/core/test_molecular_system_query_journey_offline.py)
  covers the earlier two-copy question. With a verified coordinate match,
  indices 0 and 1 resolve to the same canonical sequence and UniProt source.
  With sequence-only candidates, the detailed answer shows why assignment
  is open. Keep occurrence order and separate the identity of a molecule from
  the origin of a molecular system.
- **Saved answers.** On the public `1TCD` fixtures, a new offline probe compared
  28 single-property queries with grouped `output="both"` reads on the protein,
  water, entry and assembly 1. It found 21 known, three unqueried, two unstated,
  one partial and one of unknown coverage. All 28 answers and the Deck snapshot
  matched after each of three round trips through KnowledgeStore, JSONL and
  SQLite. For example, the protein's assembly coverage was partial while the
  particular entry's assembly reading was known. Both scopes are useful.
- **Source-bound models and templates.** [#170](https://git.uibcdf.org/MolI/sabueso/issues/170)
  and [#171](https://git.uibcdf.org/MolI/sabueso/issues/171) closed after
  independent local reception. The [checkpoint](CHECKPOINT.md#repository-files-and-template-search)
  distinguishes original model files, simulated search pages and real entry
  records. Keep remote sequence submission opt-in. MolSysMT owns geometry
  and sequence handling. Recorda owns execution provenance.
- **Historical comparison.** [#127](https://git.uibcdf.org/MolI/sabueso/issues/127)
  closed after adopting typed native results. Original saved reading preserved
  the exact occurrence, pins and result digest with reconstruction, current
  comparison and HTTP blocked. [Migration](../docs/content/user/concepts.md#comparing-two-cards)
  remains explicit for consumers reading older shapes.

### What a scientist still needs

**Separate target eligibility from measurement grouping.** With the current
`bioactivity_target_scope@1`, a copied record can pass a direct-only selection
even when its original is excluded. The [target scope tests](../tests/core/test_bioactivity_target_scope_offline.py#L74)
cover this under both grouping rules. The [six-case worksheet](pending_proposals/measurement_correspondence_review_20261104.md)
includes two such cases and four with unresolved original scope. Review
cases 2 and 6 first. Then decide how to display the unresolved cases, when a
summary should abstain and how to read historical results. Keep separate
decisions for `bioactivity_target_scope` and `measurement_identity`. Both
remain at `@1` by default. The two opt-in `@2` implementations and automated
checks supply evidence for review. No scientist response was inferred.

**Help users find the right getter.** The [generated census](../docs/content/user/decks.md)
covers 49 distinct property names across four Card and seven Tile types.
Protein Cards have 15, small molecules 10, peptides two and generic molecular
entities two. The [direct getter](../sabueso/tools/get.py#L396) admits nine
names. `name` and `refseq_accession` are legitimate protein Card properties
and fail as direct flags. [list_properties](../sabueso/tools/query.py)
does not expose the direct subset. Generate that view from the existing
definitions. Let a user see which inputs and sources are required before
requesting a value. Prioritize well-supported protein and compound properties
with a real caller. Avoid expanding every route to every field.

**Make the first session reflect development.** The [user index](../docs/content/user/index.md)
already links direct queries. [Overview](../docs/content/user/overview.md)
and [Vision](VISION.md) still omit the Tile from their main model. The
[quickstart](../docs/content/user/quickstart.md) mixes a public installation
with development examples and still describes preparation of 0.15.0.
The README's CI description also needs a dated qualification while GitHub
is paused. Keep the published 0.14.0 installation record and the two
Forgejo source milestones distinct from development after 0.17.0.
The [concepts page](../docs/content/user/concepts.md#card) advertises
`card.compare(other, mode="strict|tolerant")`. A call with `mode="strict"`
raised `TypeError`. Use one executable offline walkthrough from direct
query to Deck, detailed answer, linked Tile and reopening. Explain where
legacy disease Cards fit the [Tile transition](DECISIONS.md#cards-decks-and-tiles-2026-12-05).

**Test navigation with a fresh reader.** For #128 and #153, ask the reader to
identify the relevant assembly, distinguish two occurrences, reach an original
source and recover the starting point after reopening. Record errors, needed
hints and unreadable views, including zoom. Preserve details behind a short
first answer. Neither successful automation nor earlier coached runs settle
independent usability.

### Development beyond the next block

- [Source coverage](../docs/content/user/source_capabilities.md) spans 155
  catalogue entries, 89 in use. Of those 89, 84 declare local getters, 79
  mappings and 22 at least one declared enricher. Bespoke and indirect
  routes also exist. These counts describe implementation. They cannot
  establish live availability, completeness or licence permissions. For
  [#10](https://git.uibcdf.org/MolI/sabueso/issues/10) and
  [#22](https://git.uibcdf.org/MolI/sabueso/issues/22), trace each priority
  question through actual source calls, limits, rights, citations, attribution
  and offline recovery before adding providers.
- [Temporal and semantic access](ROADMAP.md#accepted-long-term-execution-stages)
  is a useful subsequent investment. Start with one question about what
  changed for a stored subject, which source changed and what remains
  unknown. [KnowledgeStore.as_of](../sabueso/core/knowledge_store.py#L560)
  already works against stored revisions. Historical provider releases
  require separately retained or explicitly acquired source material.
- The audited tree has 53 commits and 351 changed paths since the
  `0.17.0` tag, including 166 package paths. Among 1,057 package Python
  files, 36 exceed 1,000 lines. The largest are
  [exploration storage](../sabueso/core/card_exploration_storage.py)
  (3,647) and [exploration](../sabueso/core/card_exploration.py) (3,182).
  Preserve historical readers and their tests. Isolate new version dispatch
  and validation as those areas change. Keep a short current work order
  alongside the longer decision and checkpoint histories. No performance
  regression is inferred from file size.

## Checks and limits

Linux, editable `MolI_dev@3.14`, Python 3.14.10. Five disjoint selections
gave **801 passed and one failed** across 802 test cases. The first two
selections covered the comparison change. The remaining three constituted
the wider audit. The collection error and temporary trials are separate.

| Offline selection | Passed | Failed |
| --- | ---: | ---: |
| Native comparison, arguments, baseline and user journeys | 163 | 0 |
| Four original comparisons and one Explorer Deck comparison | 5 | 0 |
| Properties, molecular systems, RefSeq, Deck, Tile, archive and legacy integrity | 186 | 0 |
| Oligomer, source support, measurements, catalogue, packets, terms and citations | 292 | 1 |
| Store, target scope, model providers, assembly and Explorer Tile journeys | 155 | 0 |

The first wider selection reported one expected truncation warning. Strict
Sphinx HTML, Ruff lint and formatting, governance, source registry, property
census, fixture inventory, Card shape, schema alignment and `pip check` passed.
A syntax scan parsed 286 Python code blocks in the user guide. This cannot
validate prose signatures or execute their examples.

The wider selections can be repeated from the repository root in Bash.
Run each command separately and inspect its result.

```bash
python -m pytest -m "not online" --receptor=llm --collect-only -q

python -m pytest -m "not online" --receptor=llm \
  tests/core/test_{direct_property_lookup,molecular_query,molecular_system_query_journey,pdb_entity_deck,quaternary_properties,tile_transition_acceptance,legacy_card_integrity,retrieval_archive,refseq_cards,refseq_structures,deck_envelope_admission}_offline.py

python -m pytest -m "not online" --receptor=llm \
  tests/core/test_{oligomer,oligomer_explanation,assembly_source_support,measurement_correspondence,measurement_identity,source_registry,knowledge_packets,packet_terms,citation_metadata}_offline.py

python -m pytest -m "not online" --receptor=llm \
  tests/core/test_{knowledge_store,bioactivity_target_scope,alphafold_archive_control,alphafold_complexes,prediction_confidence,assembly_candidates}_offline.py \
  tests/tools/test_{rcsb_homologs,swissmodel_bundle}_offline.py \
  tests/explorer/test_{pdb_tile_journey,pdb_assembly_tiles,clinical_tile_reading}_offline.py
```

Forgejo returned 51 open issues and zero open pull requests through separate
all-page queries on 2026-12-11. Seventeen issues (#132–#148) are partial
recovery records. Reconcile them with their original histories. Counting each
as an independent implementation task would overstate the backlog.

The full multi-hour suite, provider health, online sequence queries, new
predictions, installed artifacts, other platforms and human sessions were
outside this pass. The partial test results give no release qualification.
