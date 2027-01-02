# Sabueso — Argument contracts (ArgDigest)

For [protein questions](../docs/content/user/protein_questions.md),
`ligand` accepts an exact provider record, standard InChIKey reference
or source-supported small-molecule Card. When both are given the Card
must be pinned in `ligand_deck`. A `target_deck` can mix molecular types
and must contain a protein. It requests captured measurements for
each protein member. A ChEMBL client on a captured
molecule requires `source_policy="acquire_missing"`. The direct
molecular getter uses the original provider clients.

The acquisition digesters accept `chembl:CHEMBL<digits>` for ChEMBL
and `pubchem:<CID>` for PubChem BioAssay. The optional ChEMBL
`endpoint` takes Ki, Kd, IC50 or EC50 with that spelling.
`group_indices` takes nonnegative local indices, preserving repeats.
`KnowledgeQuery.capture` digests the two protein inputs, optional
ligand Deck, related Tiles and residue map before composition. It
uses the molecular property flag contract for the supplemental answers.

`deck` and explicit protein Cards are mutually exclusive. An exact
UniProt state can occur repeatedly in a Deck. Group readings require
`deck`, `molecular_system` and `group_indices` together. Accept a
one-dimensional array of integers as well as individual indices or a
list. Reject Boolean indices, negative values and higher dimensions.
Keep `ligand` separate from the full group observation.

`ProteinReading.get` uses the same flag and `output` digesters.
`role` selects `subject` or a present `comparator`. Only saved properties
are available. `source_citation` must be a captured SourceCitation.
Use the existing `use`, `path`, `deck_name` and `expected_digest`
contracts for terms and transfer. An import requires the whole logical
snapshot digest in `sha256:<64 hex>` form.

The [positions digester](../sabueso/_private/argdigest/argument/positions.py)
accepts a positive integer, a nonempty list, tuple or one-dimensional
integer array, or the exact string `"active"`. Reject Booleans,
zero, negative values and numeric strings. Keep position order and
repetitions. A reference position beyond the sequence yields an
`out_of_range` row for that protein. This lets a mixed Deck retain
other proteins at the same requested number. Local `group_indices`
remain zero-based. A bound query keeps its existing options.

On a typed reading, `at_positions` requires the canonical sequence.
The active selector also requires `reported_sites` or
`annotated_active_sites`. `paired_positions()` requires both roles
and a recorded one-to-one map. Validate the two retained descriptions
of that map against the original sequence lengths and role identifiers
before pairing or extending ligand support.

`reading.assay_constructs()` accepts the `assay_variants` filters
and a `pdb_entry` Tile pinned in `related_tiles`. Omit the Tile
when the reading contains exactly one distinct related entry. For a
protein pair use `role` to select the protein cited for that entry.

`reading.assay_variants()` uses the same filters as `reading.assays()`.
It requires `canonical_sequence` and `ligand_profiles`. Capture
`sequence_changes` separately for annotation matches. A structured
`assay_variant` filter uses the original provider label, including
when a chain-relative label is available.

On a typed capture with `ligand_profiles`, `reading.assays()` accepts
the optional exact `role`, a profile `ligand_ref` and the measurement
table's `endpoint` vocabulary. Use the same `pubmed`, `assay_description`
and `assay_variant` rules as in `review_assays`. Omitted role means
all captured roles. A record can follow a unique supported full key
across roles. Filters apply to individual rows. Other-role pointers
refer to the original capture before filtering.

A typed reading with `ligand_profiles` accepts an optional `role` on
`plan_ligand_deck`. Omission selects all captured roles. The
`ligand_scope` choices are `tested_and_sites` (default), `tested`,
`sites` and `enzyme`. Use the ligand table's exact `endpoint` or
endpoint group only in a scope that includes measurements. Every
`ligand_refs` entry must be present after filtering. `limit` is a
positive count of distinct provider records. `retry` is Boolean and
defaults to false. The reading's `enrich_ligand_deck` requires a
`reading_ligand_plan@1`. A Card's plan is scoped to a different
input. Recompute the selection and compare the complete plan before
any provider call. `with_ligand_deck` requires a molecular ligand Deck.
Supply the native inputs again when replaying group observations.

Both ligand tables accept `rows.review_assays(pubmed=...)`. The
[digester](../sabueso/_private/argdigest/argument/pubmed.py) accepts
a positive integer, ASCII digits or `pubmed:<digits>` and strips
surrounding whitespace. Reject leading zeroes and Booleans. Pass
`None` to retain all selected assay rows, including those without
a supported PMID. An explicit filter requires a supported PMID.

The [microsomal clearance](../docs/content/user/direct_properties.md#liver-microsomal-clearance)
filter `assay_species` takes one of `human`, `rat` and `mouse`, ignoring
case and surrounding whitespace. The default `None` includes all three.
Molecular getters require `microsomal_clearance=True` for this filter.
The source reader accepts it alongside the exact `compound_id`.
Validate before retrieval and retain the selection on a guided retry.
Keep this assay choice independent of the input molecule's organism.

The experimental distribution getter accepts a finite numeric or
dimensionless `ph` and an inclusive ordered pair of such bounds.
It requires `logd=True` and applies the bounds only to that column.
The same validation runs before direct, captured and shortcut reads.
`partition_client` must support `fetch_release()` and any supplied
PubChem client on it must support `structure(notation, structure)`.

The CCD clients accept `definitions=None`, a component code or a nonempty
iterable of codes. The digester strips whitespace, requires ASCII
alphanumeric strings and normalizes case before any file or URL is
selected. Only codes also requested and returned by the component lookup
trigger a CIF read. See [deposited components](DECISIONS.md#check-the-original-ccd-definition-for-individual-copies-2026-12-26).

`rhea.get_reaction(identifier, client=None)` accepts a numeric string or
`RHEA:<number>`. The source validates the identifier before constructing
the SPARQL request or fixture path, including with digestion skipped.
`get_card` and `resolve` route explicit `chebi:<number>` and `CHEBI:<number>`
to the molecule resolver. Bare numbers have no implied ChEBI namespace.

`Card.plan_enrichment`, `Card.enrich` and `Card.prune` use the protein
property flags registered for incremental acquisition in
`core.card_enrichment.CONCEPTS`. Provider options, clients and `profile`
use their existing digesters. `minimal` selects `identity@1` and
`enzymology` selects `enzymology@1`. Pruning accepts `True` for a whole
assay source or all structures and rejects acquisition clients. Changes
accept `store` as a KnowledgeStore or path. `Card.refresh` uses the
existing rebuild overrides and returns the Card alone.

`Card.add_site_effect` takes a classic `pdb_id`, a `ligand_instance`
pair (CCD code, case-sensitive label asym ID), an `effect` from the
[controlled list](../docs/content/user/bioactivities.md#record-a-reviewed-site-effect),
`text`, `publication`, `curator` and a required `locator`. The Card must
retain the source-supported ligand instance. Without further selectors,
the deposit must cite the paper as its primary publication. The optional
`measurement_ref` accepts one native REL_ ID for this operation. A group
ID is valid only for the independent measurement explanation. Supply
`ligand_deck` exactly when recording a measurement. The optional
`mutation_ref` accepts one UniProt change assertion ID. All selected
records must cite the paper. Read with `site_effects` in the protein census.

`binding_sites` and `interface_mutations` use the protein property census
and its Boolean flag validation. A `ligand_deck` can supply identity links
to a site query. A standalone interface mutation query rejects it.
The direct getter uses the existing `skempi_client` digester. Selecting
`interface_mutations` explicitly requests that source.

[Whole-molecule lookup](../docs/content/user/sites_and_interfaces.md#find-whole-molecules-on-the-loaded-system)
accepts a loaded native MolSys and a selector or flat union of selectors.
The `selection` digester permits nonnegative integer indices, nonempty strings,
protein and small-molecule Cards, one-dimensional index arrays and `None` for no request. It
rejects Booleans, nested and empty unions. MolSysMT checks index bounds and
expression syntax. `structure_ref` supplies a PDB inventory and context for
deposited protein verification. It accepts `pdb_id:`, `pdbid:` and `pdb:`,
normalizing each to the same `pdb:` reference. Protein selectors use
`uniprot:` or `uniprot_id:` and a primary accession. A positive
`pubchem:` CID uses the direct getter's reader and `pubchem_client`.
A small-molecule Card uses only captured source representations.
`pdb.ligand:` remains a single-group label selector. Failures remain visible in
`output="both"` and raise in value mode even with digestion skipped.

WormBase ParaSite accepts a `family_id` of `PF` and five digits or
`IPR` and six digits. Supply a nonempty ordered list or tuple of
distinct lowercase BioMart genome selectors as `projects` and a
`release` such as `WBPS19`. Opening a protein accepts the complete
`source_result`, a single `project` and the exact `peptide_id` header
token. The optional `expected_sha256`, `expected_record_sha256` and
`expected_sequence_sha256` check the gzip, FASTA and normalized letters.
The reader checks membership and original response integrity even
with automatic digestion skipped.

`expected_ref` accepts `None` or a canonical whole-Card pin. The Card
reader applies its digester directly on classmethod paths and checks
the input and reconstructed content against the retained reference.
Bare IDs, item references and whitespace-padded pins are refused.
See [historical Card integrity](SCHEMA.md#historical-card-integrity).

Scientific getters use an ArgDigest keyword domain and scoped alias declarations
derived from the property census. The shared query validates Boolean flags against
the declared type before evaluation, including when optional digestion is skipped.
`card_type` and `tile_type` accept their exact type vocabularies.
`describe_property(property_name)` uses the same subject type checks,
canonical flags and scoped aliases. The name digester rejects empty and
non-text inputs before flag validation. The public function accepts one
optional type selector. A bound query, family, Card or Tile supplies its
own scope. A Deck accepts an optional `card_type`.
The [protein table](PUBLIC_API.md#find-and-read-a-protein-table) filters
and the `view_options` domain read the same Card signatures.
Each table keeps a digester for its reading argument. The shared check
accepts empty cells and validates the property, rule and subject of
each populated answer before projection.
The scientific `resolution` flag uses the common Boolean check. The
`ambiguity_deck()` argument of the same name requires an `EntityResolution`.
Literal Card field paths keep their original dispatch.
[Property census contract](MOLECULAR_QUERY_API_DRAFT.md#queryable-property-census)

For captured and direct getters, `ligand_deck` supplies an optional Deck of
small-molecule Cards for the ligand, assay, role or complete effects properties.
Pass it when binding a query to retain a detached copy across property reads.
The direct getter accepts `bindingdb_client` alongside the other source clients.
Supplying a client alone never requests the source.

`Card.ligand_report(ligand_deck=None)` and
`Card.functional_effects(ligand_deck=None)` read a protein Card and optionally
a Deck of small-molecule Cards. The receiver checks the Deck type and
members even when automatic digestion is skipped. Neither reading makes
source requests. See the [ligand report](../docs/content/user/bioactivities.md).

The [ligand table](../docs/content/user/bioactivities.md#filter-the-ligand-table)
accepts an exact `endpoint` type, `other`, `affinity` or `inhibition_assays`.
`site` accepts `linked`, `not_linked` or `unresolved`. `presence` accepts
`verified`, `contact`, `unverified` or `not_checked`. Each defaults to
`None`. `Card.table("ligand_site_links")` forwards the filters and
`ligand_deck` to `Card.ligand_table`. The `proteins.ligand_table` shortcut
validates filters before the property query and reserves `output` and
`return_indices` for the underlying getter. A bound query already holds
its ligand Deck and molecule selection.

`sabueso.ligand_table(ligand_reading, ...)` accepts a single detailed
`ligand_site_links` answer or the answer column of one read. Supply
`output="both"` on the getter. The table needs the property name and
captured references. Nonempty lists of bare values or citations and
answers for other properties are rejected. Empty and unavailable cells
contribute no measurement rows.

The [profile table](../docs/content/user/bioactivities.md#filter-the-ligand-profile-table)
accepts a detailed `ligand_profiles` answer or column as `profile_reading`.
The Card, `Card.table("ligand_profiles")` and protein shortcuts accept
the same filters and optional ligand Deck as the underlying read. Bound
queries reuse the captured Deck and selection. The shortcut reserves
`output` and `return_indices`. All six filters default to `None`.

- `ligand_ref` accepts a selective Deck record, `chebi:<id>` or a
  full `inchikey:<key>`. Only a profile or member reference matches.
- `endpoint` and `construct` accept nonempty, case-sensitive labels.
  SABIO-RK supplies an open vocabulary. Named endpoint groups stay
  restricted to assays and a missing construct cannot match a label.
- `composition` accepts `single_accession`, `mixed_complex` or `unresolved`.
- `site` accepts `linked`, `not_linked` or `unresolved`.
- `category` accepts `assay`, `deposit`, `kinetics`, `role` or `site_only`.

The site table, ligand Deck planner, direct assay and enzyme activity
tables retain their own vocabularies.

The [site table](../docs/content/user/bioactivities.md#filter-the-site-table)
combines optional filters by intersection. `site` selects `binding`,
`active` or `family`. `position` selects a positive one-based canonical
position. Only the site table permits an omitted position. `ligand_ref`
matches one exact site record under `pdb.ligand:`, `chebi:` or `inchikey:`.
The ligand Deck may support a chemical correspondence independently of
this filter. `sabueso.site_table(site_reading, ...)` accepts one detailed
`reported_sites` answer or the column from one query. Populated answers
require a protein pin and `protein_reported_sites@1`. The family shortcut
checks filters first and leaves `output` and `return_indices` to the getter.

The [mutation table](../docs/content/user/bioactivities.md#filter-the-mutation-table)
uses `site` for a verified overlap (`binding`, `active`, `family`) and
`effect` for an indexed description topic (`activity`, `binding`,
`expression`, `oligomerization`, `stability`). Both default to `None`.
The caller and the digested `view` on `Card.table("site_mutations")`
scope these choices. The tested ligand and literature curation
vocabularies remain separate. `Card.mutation_table` accepts an optional
`ligand_deck`. The `proteins.mutation_table` shortcut validates filters
before querying and reserves `return_indices` and `output` for the getter.

`sabueso.mutation_table(mutation_reading, ...)` accepts one detailed
`site_mutations` answer or the column of answers from one read with
`output="both"`. A populated answer requires a protein reference and
`protein_site_mutations@1`. Empty cells yield no rows. Use the original
answers for coverage and placements.

The [enzyme activity table](../docs/content/user/bioactivities.md#filter-enzyme-activity-records)
accepts `category=None` for all rows, or one of `regulation`, `activity_regulator`, `inhibitor`,
`activator`, `mutation`, `kinetics`, `comparison` and `site_effect`.
The protein shortcut checks this filter before reading and reserves
`output` and `return_indices` for the getter. The Card accepts an optional
`ligand_deck`. `sabueso.enzyme_activity_table(activity_reading, ...)`
requires one detailed `enzyme_activity` answer or a column from one query.
Populated answers carry a protein reference and `protein_enzyme_activity@1`
or `protein_enzyme_activity@2` with a SIGNOR request.
Within one capture and coordinate scope, disagreeing projections fail.
Use the original answers for per-copy details and empty cells.

`Card.plan_ligand_deck()` and `proteins.plan_ligand_deck()` accept
the same `endpoint` filter and an optional `ligand_refs` selection.
The latter must identify exact tested forms in the reading. The two
filters intersect. The planner derives the site-side references from
the independent site records. Supply `ligand_deck` to credit verified
identities already captured. Bind this input on the query for repeated
reads.

`sabueso.plan_ligand_deck(ligand_reading, ...)` accepts the same detailed
answers as `ligand_table`. One answer yields a plan. An answer column
yields a list grouped by capture, retaining first-seen molecule and
member indices. Plans include their indices and output format, so the
family shortcut refuses `return_indices` and `output`. The
[preview](../docs/content/user/bioactivities.md#plan-a-ligand-deck-before-fetching-records)
supplies `acquire=None` when no scoped request is available. Otherwise
`acquire` holds nonempty exact `ligand_refs` and `structure_ligands="all"`
for the explicit call on that protein Card.

`sabueso.enrich_ligand_deck(protein_card, ligand_deck, ...)` accepts a
Deck from `ligand_deck` with one Card per anchor. The Card method delegates
to the same checked function. Select an `endpoint`, tested `ligand_refs`
or their intersection. Alternatively supply a single `plan` from the
same Card and Deck, including for a selection without filters. The
preview is recomputed locally. Reject changed requests, stale inputs
and a plan mixed with filters before any chemical lookup. Ignore only
the member and molecule display indices when matching the preview.
Prior explicit selections must belong to this protein revision.
Each of `chembl_client`, `ccd_client`, `unichem_client`, `brenda_client`,
`sabio_rk_client` and `pubchem_client` is optional.
No lookup by full key is added. An empty request produces a detached
Deck with its original snapshot, without an additional operation.

For a BRENDA role, `ligand_refs` accepts `brenda.compound:<id>` from
the original modulator assertions on this protein. `ligand_deck` accepts
mixed selections. A supplement takes these compound references alone,
without a tested-form plan or endpoint. The planner remains scoped to
direct measurements. Resolve the whole selection before the first lookup.

For SABIO-RK, `ligand_refs` accepts `sabio_rk.compound:<id>` from a verified
chemical participant on that Card. The compound method takes the decimal
ID as `identifier`. Require a positive signed 64-bit value written in ASCII
without signs or leading zeros. Supplements for this provider take its
references alone. In both Deck operations the Boolean `pubchem` defaults
to false. True requires an explicit SABIO-RK selection and allows a lookup
of one cited CID when the provider supplies no key. Injecting a client
alone never enables this request.

`Tile.interface(interface_id)` accepts a positive integer or the canonical
decimal string returned by the assembly report. Booleans, signs, leading
zeros and fractional values are refused. The shared `interface_id`
digester keeps the integer contract on source client calls. Omitting
automatic digestion leaves the selector checks in place.

`Tile.eppic_candidates(eppic_annotations)` accepts the full result of
`eppic.get_annotations`. An individual row or residue response cannot
supply that context. The mappers check the source, component hashes,
interface IDs and assembly cluster references even with digestion skipped.
The receiving Tile must be a PISA interface on the same PDB entry.

`Tile.compare_eppic_residues` also requires the bound
`eppic_residues` and `eppic_sequences` envelopes and keyword arguments
`pdb_entry` and `protein_card`. Require the original entry pin, a UniProt
protein Card, a verified candidate and matching interface context.
The residue selection hash binds the ID and both response hashes.
Older unbound responses remain readable as native rows.

`investigation_flag_rule` accepts exactly `None` (explicit legacy projection),
`"ligand_investigation_flag@1"` (default, retained entity summaries) and
`"ligand_investigation_flag@2"` (original validation scores) on the direct
Card ligand crossing, comparison, site and explanation methods. Native
validation remains active when digestion is skipped. From an original Explorer
site comparison or molecule–target crossing, `CardView.ligand_investigation()`
uses `@1` by default and accepts `@2` explicitly. The site comparison's
`options` route also accepts the explicit rule. Saved reading opens the
requested rule if retained. See the
[saved validation-score reading](pending_bugs/ligand_investigation_flag_ordering.md#save-instance-validation-score-readings).

`target_scope_rule` is a keyword-only exact string selector on `Card.bioactivities`,
`explain_bioactivity`, `ligands`, `explain_ligand` and `compare_ligands`, also
forwarded by their tables. Default `bioactivity_target_scope@2` requires
retained direct original scope for declared copies. Explicit
`bioactivity_target_scope@1` applies the earlier record-only filter.
Other values fail through ArgDigest or the native
validator before interpretation/pinning, including `skip_digestion=True`.
`explain_measurement` inspects original identity without a target filter and has
no such selector. See [#188's contract](pending_bugs/bioactivity_target_scope.md).

The keyword-only `measurement_rule` is shared by `Card.bioactivities`,
`explain_measurement`, `explain_bioactivity`, `ligands`, `explain_ligand` and
`compare_ligands` and their applicable table options. It accepts exactly
`"measurement_identity@2"` (default) and `"measurement_identity@1"` (earlier grouping).
One digester and native preflight reject unsupported selectors before explanation
pin capture, including with digestion skipped. It is separate from activity
`classification_rule` and ligand `counting_rule`. See
[the grouping decision and limits](pending_proposals/assay_aware_measurement_correspondence.md).

`Card.bioactivities`, `Card.explain_bioactivity`, `Card.ligands`,
`Card.explain_ligand` and `Card.compare_ligands` accept exact
`classification_rule="bioactivity_class@4"` (default) or explicit original
`"bioactivity_class@3"`. One digester owns the selector. Backend checks
remain active with digestion skipped, before explanation pin capture; @4 also
requires finite ordered positive concentration thresholds. The
[interpretation correction](pending_bugs/bioactivity_interpretation.md) records
the default/consumer adoption and independent acceptance scope. No approximate selector
or implicit change to historical rules is accepted.

Exploration file transport adds exact `compression` values `none`/`gzip`/`zstd`,
positive non-boolean `max_encoded_bytes` and `max_decoded_bytes` (64 MiB each),
and read-only `max_window_bytes` (8 MiB; powers of two at least 1024). None
disables the corresponding host ceiling; a None window selects the backend
maximum. Digestion-skipped calls retain the same guards before file/codec work.
See [the transport contract](pending_proposals/exploration_file_transport.md).
Shared saved-value representation adds `max_logical_bytes` (256 MiB default) to
human/agent saving and shared reading. Positive non-boolean integers and explicit
None follow the same budget contract, including digestion-skipped calls. Reuse
counts toward logical work; physical decoded limits still bound non-view metadata
and each complete view. Refusal explains the exact override. See
[the shared-state contract](pending_proposals/shared_view_state_persistence.md).


Original Deck reading (#153) reuses the same path/overwrite/compression and
encoded/decoded/logical budget digesters for `DeckView.save`, and the same
path/expected-digest/window/budget digesters for `read_deck_exploration`.
Backend preflight remains active with skipped digestion. The separate envelope
admits only version 1 literal Deck selection operations and original Card
components; it creates no new Card schema, quantity codec or scientific selector.
See the [saved Deck contract](pending_proposals/deck_exploration_contract_0160.md#independent-original-deck-reading).

The live `assembly_generation` exploration topic reuses existing `options`,
`fields`, `where`, `item_refs`, `order_by` and scalar display arguments. Its options
call the existing exact structure/relationship digesters and native positive/None
budget contract; both expansion flags require booleans. Unknown options and
typed display operands fail before materialization, including empty captures.
Display counts accept nonnegative integers or None, never booleans/floats/quantities;
other columns require declared strings or explicitly nullable text. Ordering
rejects quantity units and keeps unavailable scalars last. Human questions retain
the complete normalized scientific request, matching agent selection context.
See [the live contract](pending_proposals/card_assembly_exploration.md).

Opt-in native `rcsb_assembly_generation@5` additionally preflights selected
nonpolymer entity/instance rows and interpreted identifier/descriptor text before
new key indexing, pin capture or expansion, using the same positive/None
`operation_budget` with its own cumulative work counter. `expand_occurrences`
accepts @4 and @5; original @1–@3 refuse it. Human/agent exploration options accept
exact `generation_rule` @4/@5 through its existing digester. Omission and explicit
@4 share the original normalized request without an added key; explicit @5 keeps
its selector and uses the independently versioned @2 adapter/@7 saved contract.
Other native versions are not exploration choices. Saved receiving uses closed
original grammars without current digesters; unretained requests stay `not_saved`.
The default remains @4. See [the native key contract](pending_proposals/assembly_nonpolymer_binding.md)
and [independent saved reading](pending_proposals/card_saved_assembly.md).

Structure-context policy @3 prepares an exact `structure_ref`/`relationship_id`
request with explicit @5, without requiring a human to select a rule version.
Direct omitted exploration/native rules remain @4. Component navigation uses
internal typed requests over the same retained result, not new public arguments.
Format @8 alone adds an optional original-click binding to list/detail view flags;
its index requires a non-boolean integer. Earlier flag shapes and view identities
remain unchanged. See [the navigation contract](pending_proposals/card_assembly_component_navigation.md).

`Card.assembly_generation` (#173) adds positive non-boolean `operation_budget`
(default 100,000), or explicit None to disable its receiving ceilings, and strict
booleans `expand_operations` and `expand_occurrences`. Exact `generation_rule` selects current
default `rcsb_assembly_generation@4`, explicit opt-in `rcsb_assembly_generation@5`,
or original `rcsb_assembly_generation@1`/`@2`/`@3` without
coercion. Existing `structure_ref` and `relationship_id`
digesters provide exact selection; the latter requires the former. Backend guards
remain active with digestion skipped. Selected source array/text/label work is
bounded before numeric parsing or Card pin capture. In expanded mode the complete
request's tuple cardinality and conservative identifier-text bound are preflighted
before the first tuple is materialized. Raw source work, expanded tuple count and
that text upper bound have separate ceilings with the same
setting; it is not a total Card/snapshot/transport memory guarantee. Compact mode
keeps products/ranges symbolic and does not impose their potential expansion size
on callers. Current operator binding separately bounds selected operator rows and
descriptor text, candidate checks and reference text before Card pin capture or
tuple expansion, using the same setting and explicit override. None does not
disable argument, identity or reference validity. Current component binding also
preflights selected entity/instance/neighbor collections and identifier text before
registry construction, Card capture or expansion; generator label receiving and
component-reference accounting use the same explicit budget. Declared occurrence
expansion requires generation @4; earlier rules refuse a true `expand_occurrences`
rather than ignore it. Backend guards validate both booleans even with digestion
skipped. The complete requested occurrence cardinality and conservative repeated
component/operator text bound pass before any tuple pool, row or Card capture.
Standalone tuple delivery and occurrence delivery are independent options. See
[the native source contract](pending_proposals/rcsb_assembly_generation.md).

Region request receiving (#171) adds `region_budget` digestion: a positive
non-boolean integer (default 100,000), or explicit `None` to remove the workload
ceiling. `region`/`regions` digestion now preserves validated compact terms rather
than expanding ranges before reference admission. The receiving wrapper establishes
the per-call budget before ArgDigest; nested readers inherit it through a scoped
ContextVar, restored on success and failure. Backend preflight remains active with
digestion skipped. Raw term count and exact interval-union cardinality are bounded
before allocation; shared Deck requests count positions for every recipient protein
Card. An original admitted canonical reference checks endpoints before expansion,
including with an unlimited workload budget. Argument/reference validity cannot be
disabled with this option. Frozen scientific option predicates/readers stay unchanged;
new saved lookup requests receive a guard outside them. See the
[owning report](pending_bugs/region_request_expansion.md) for receipt and qualification
scope. No Card schema or scientific rule changes.

`Deck.explain(..., relationship_id=None)` (#168) adds one exact record-id digester.
None or a nonempty string is admitted without coercion/stripping. Backend guards
refuse malformed selectors before inventory work even with digestion skipped;
a selector requires `structure_ref`. A valid but unretained/wrong-structure id is
an explicit `not_on_card` result, never fallback to a matching PDB label.

Structural machine selection (#148) adds one digester each for `where`,
`item_refs` and `order_by`. Backend guards validate declared typed equalities,
finite physical operands, exact membership without duplicates and scalar sorting
with explicit units, including skipped digestion and empty selections. Invalid
grammar fails before materialization; foreign references fail against the known
result. Saved mode validates the frozen policy and returns only exact retained
requests, never substituting a partial selection for a full human topic.

Saved exploration (#148) reuses `path`/`overwrite` digestion for human/machine
`save`, and adds one `expected_digest` digester for the public shared reader:
`None` or exact `sha256:<64 lowercase hex>`. Backend guards remain active with
digestion skipped. Wrong output arguments are argument errors; invalid saved
bindings, missing retained closure or unavailable required verifiers are storage
errors. Unsupported saved scientific requests return `not_saved`; malformed
known request syntax remains an argument error, never a source absence.

Contextual navigation (#148) reuses `item_ref` digestion for `CardView.follow`
and checks exact link-result membership at the backend, including skipped
digestion. Link selection accepts declared role/target/availability string columns;
quantity units remain invalid. Unknown keywords are refused. `related()` takes no
arguments and never treats arbitrary field text as an identity reference.

Nature-specific exploration (#148) reuses topic/question/option digestion with
profile-specific declared catalogs. Field and ontology/coverage panels reject
nonempty scientific options. Hierarchy accepts declared subject/predicate/object
string selection; coverage accepts its original scalar columns, requiring finite
non-boolean count equality and preserving unknown counts. Record columns reject
quantity units. Backend guards remain active with digestion skipped. Chemical
quantities reuse existing declared field/unit codecs; no new representation is
introduced.

Protein question access (#148) digests `answer(question, options=None)` with one
`question` digester and the exact caller-specific `options` mapping branch. Backend
guards reject unknown questions/options, foreign or unsupported sequence axes and
invalid/out-of-range regions even with digestion skipped. Missing explicit scope
is `missing_prerequisite`, never an unscoped scientific execution. Function has no
options. Region scope reuses the existing region/fragment normalization and checks
retained canonical identity/sequence consistency before invoking the shared reader.

Structural exploration (#148) adds strict `options`/`fields` branches only for
scientific selection and human view calls, preserving legacy resolve options and
field-path contracts. Options reuse `include_fragments`/`region` digestion;
`unit` has its own digester. Human equality/sort validate the selected schema
and explicit quantity dimension, including empty selections. Machine projection
rejects duplicate/unknown fields; unsupported machine grammar is not ignored.

Human literal exploration (#148) also digests `Card.explore`/`CardExplorer`,
`inspect`, `view`, `search`, item lookup and label/kind display selection.
`field_path`, `locator` and `topic` use exact caller-specific branches; curation
and publication contracts remain unchanged. `column`, `equals`, `descending` and
`item_ref` each have a digester. Backend guards remain active with digestion skipped.

Development literal Card access (#148) digests `Card.access`/`CardAccess`
construction (`card`, `related_cards`), catalog (`kind`, optional typed `locator`),
read (`location`, `text_slice`), selection lookup (`selection_ref`), pages
(`limit`, `max_bytes`, `cursor`) and export (`path`, `overwrite`). Location and
snapshot/membership checks remain at the backend, including when digestion is
skipped. The existing publication-text `locator` contract is unchanged outside
the explicit Card-access catalog and human-inspection callers. Page bounds exclude booleans; cursors
are opaque session/selection-owned tokens. Unknown keywords retain ArgDigest's
`UnknownArgumentError`; bad semantic values raise SMonitor `ArgumentError`.
The argument discovery guard includes literal access and human explorer/view methods.

Development FDA OOPD reuses standard `identifier` digestion (outer whitespace
is trimmed), then enforces 1-12 ASCII digits without zero/leading zero, prefix,
query or path syntax. Skipped digestion still enforces that literal contract.
Snapshot source/kind/query/native HTML representation/unknown revision must match;
gzip/UTF-8/hash failures and incomplete late tables fail explicitly. The HTML does
not echo the numeric page locator: URL observation or caller binding identifies a
page only, never a stable designation/product/protein entity.

Development TTD reuses `identifier` digestion and requires exact `T` plus five
ASCII digits, even when digestion is skipped. Snapshot source/kind/query/release
must match the request and native header. All original blocks validate before
selection; field keys/order, date, original title and target identity fail explicitly
on unsupported input. Cross-reference literals never become accession arguments.

iPTMnet reuses `identifier` digestion with an exact uppercase base accession,
without isoform/prefix/search/path inputs. Snapshots bind iPTMnet, substrate_report,
HTML representation/selected panel, exact accession and unknown revision. Native
accession/link identity and tab/table correspondence are checked; malformed late
groups, duplicate sections/attributes, foreign queries, cuts and revisions fail.

SABIO-RK `get_kinetics(accession)` requires an uppercase base UniProt
accession even with digestion skipped. `sabio_rk` is a boolean enrichment
flag. `sabio_rk_client` is an optional Card and direct lookup client.
Only an explicit request initiates the search. The source reader fixes
the query fields and pagination. See [scope](SOURCE_ACCESS.md#sabio-rk-kinetic-laws).

Q-BioLiP `get_sites(identifier)` accepts one four-character PDB ID or
base UniProt accession. The source checks the literal scope before
retrieval even with digestion skipped. The protein option `q_biolip`
is boolean. `q_biolip_client` accepts an injected reader on Card and
direct queries. An injected client alone requests no enrichment.

ROAD `get_sites` validates a literal UniProt accession or explicit isoform
before acquisition, even with digestion skipped. The protein flag `road`
defaults to false. Inject `road_client=` on the public queries or `client=`
on the source reader. The client's `fetch_release()` returns original CSV
bytes and a retrieval time or None. The pinned digest applies to all clients.

BRENDA `get_modulators` requires a base UniProt accession even when digestion
is skipped. The protein Card flag `brenda` is boolean and defaults to false.
An injected `brenda_client` can supply `modulators(accession)` independently
of the optional synonym reader. Direct queries request linked roles once per
resolved accession and never for an unresolved candidate.

BRENDA `get_compound` checks `identifier` as a positive decimal string
without prefixes, leading zeroes or wildcards, including with digestion
skipped. The source client implements `compound(compound_id)`.
The Deck reference uses the compound ID, distinct from a role, enzyme
or structure ID. The response must bind the same compound in every row.

BRENDA `get_enzyme_class` reuses the `identifier` digester, then enforces one exact
four-component ASCII numeric EC literal without prefixes, leading zeroes or
wildcards, even with digestion skipped. Snapshot declarations bind BRENDA,
`enzyme_class`, the exact EC/four-field SPARQL query and an unknown scientific
revision. RDF URI identity must equal the query; literals retain string datatype
and language, missing OPTIONALs remain absent, and malformed late rows fail.
No source metadata is silently resealed for another query or release.

Development Pharos reuses `identifier` digestion plus backend exact uppercase
base-accession checks, also with digestion skipped. Isoform/search/URL selectors
are unsupported. Snapshots bind Pharos/TCRD, target, exact accession/five requested
fields and unknown scientific revision; original JSON/gzip hashes remain distinct
from caller source/terms declarations. Native null and GraphQL errors are separate.

Development DepMap reuses `identifier` and `release` digestion plus backend checks
for exact `ACH-` plus six digits and fixed `24Q4` article-v1 Model.csv. Snapshot
source/kind/query/revision bindings and original CSV/gzip hashes validate before
all-row parsing/selection. Names and aliases are not selectors. Caller metadata
does not independently prove release identity or reuse permission.

Development Interactome3D reuses `identifier` and `release` digesters and backend
checks, including skipped digestion: exact uppercase accession literal, optional
explicit isoform suffix and the sole qualified `2024_12` release. `current`, other
archives, prefixes, lowercase and compound/pair queries are unsupported. Snapshots
bind Interactome3D, protein_structures, human/representative/proteins.dat scope,
exact accession/release and unknown native version. Whole-table validation precedes
selection; optional SHA verifies original supplied TSV/gzip bytes. Caller metadata
is not independent proof of provider identity, scientific revision or permitted use.

Development ProBiS reuses the existing `identifier` digester and strict backend
checks, including skipped digestion, for a lowercase four-character PDB literal,
one dot and one case-sensitive alphanumeric chain. Prefixes, multicharacter chains,
URLs and automatic case repair are unsupported. Snapshots bind ProBiS-Database,
kind `reference_chain_catalog`, exact chain/artifact query and unknown scientific
version. SHA verifies supplied TSV/gzip bytes; every five-column row validates
before selection. Caller declarations do not establish source identity or reuse rights.

Development PDBTM uses the existing `identifier` digester and strict backend
guards, including skipped digestion, for one exact lowercase four-character PDB
value. Prefixes, chain selectors and URL components are unsupported. Snapshots
bind source PDBTM, kind `transmembrane_topology`, exact PDB/XML query and unknown
scientific version. Optional SHA verifies supplied XML/gzip bytes; XML declaration,
namespace/native ID, copyright and every chain/region validate before mapping.
Caller metadata does not prove source identity, revision or permitted use.

Development 3did uses `identifier` with strict backend validation for one exact
lowercase four-character PDB literal, even when digestion is skipped. Prefixes,
chain selectors, uppercase, padding/URL syntax and extended IDs are outside this
qualified query contract. Snapshot metadata binds source 3did, kind
`domain_motif_interactions`, exact PDB/export query and unstated scientific
version. Optional SHA verifies original text/gzip bytes; caller metadata does
not independently establish identity, revision or reuse permission.


Development HPO reuses `identifier` and `release` digesters and enforces backend
scope even when digestion is skipped: a literal positive NCBI Gene ID without
padding/prefix/symbol, plus an exact valid `vYYYY-MM-DD` release. The default
qualified artifact is `v2026-09-01`; `latest`, malformed dates and URL components
fail before transport. Snapshots bind source HPO, kind gene_phenotypes, exact
query/export/release and matching version. Original file hashes verify bytes;
caller metadata is not independent proof of source identity or reuse permission.


Sabueso digests the arguments of its public tools with ArgDigest, as MOLI's
support-library policy requires (uibcdf/sabueso#31) and as the sibling components do
(MolSysMT, MolSysViewer).

## Optional type checking on thresholds

The [Forgejo #6](https://git.uibcdf.org/MolI/sabueso/issues/6) experiment
used MolI_dev@3.14, ArgDigest 0.17.1+35.g6401c8d, PyUnitWizard
0.29.8+1.g0185077 and beartype 0.23.1. The optional checker came
from an isolated local package cache. Production decorators and
dependencies keep their existing configuration.

The following probe uses Sabueso's actual `thresholds` digester. The
identity function isolates the cost of argument processing. Run it
with beartype available in the interpreter and one CPU.

```python
from statistics import median
from timeit import repeat
from typing import Any

import pyunitwizard as puw

from sabueso._private.argdigest import arg_digest


def sample(thresholds: dict[str, Any] | None = None, skip_digestion: bool = False):
    return thresholds


plain = arg_digest()(sample)
checked = arg_digest(type_check=True)(sample)
for value in (
    None,
    {"weak_max": "20 uM"},
    {"weak_max": puw.quantity(20, "uM")},
    {"weak_max": {"value": 20, "unit": "uM"}},
):
    for call in (plain, checked):
        elapsed = repeat(lambda: call(value), number=500, repeat=5)
        print(median(elapsed) * 1e6 / 500)
```

| Input | Digestion alone (µs) | With type checking (µs) |
| --- | ---: | ---: |
| Default | 15.62 | 16.85 |
| String | 173.56 | 179.89 |
| Pint | 197.00 | 199.98 |
| Quantity node | 176.36 | 180.95 |

The checked function also accepted OpenMM and python-quantities
concentrations. The runtime PyUnitWizard `QuantityLike` alias is
`Any` in this checkout. The outer dictionary annotation covers the
accepted input forms, including quantity nodes. Keep dimensionality
and value checks with the digester. Both paths rejected bare numbers
and a length supplied as a concentration. A float-only value annotation
rejected a valid concentration string.

An integer PMID reached a function annotated with `pubmed: str` as a
string. The decorator checks the digested arguments at invocation.
The installed implementation has a function-level `type_check` option.
The checker rejected an incompatible return value and a non-dictionary
passed with `skip_digestion=True`. These checks detect mistakes beyond
the normal argument contract. This experiment supplies no basis for
enabling the checker across the API.

## Layout

Development MEROPS uses the existing text identifier digester plus strict backend
checks for one exact native `Trembl:`, `swissprot:` or `PIR:` prefixed literal.
Public digestion trims outer whitespace; native case/version/quoted text remains
unchanged. Three-column assignments validate before selection; four-column
representations are explicitly unassigned, without joining or shifting. The
original quoted accession is accepted as a literal with an unresolved qualifier,
not repaired into a current accession. Checks also apply with digestion skipped.
Bound metadata requires source MEROPS, kind accession_assignments, exact literal
query/export and unknown revision; malformed late rows fail before mapping.


Development MetalPDB requires one explicit site ID such as `12ca_2`. The existing
identifier digester trims public text; backend checks also apply when digestion
is skipped. Only the four-character PDB prefix is lowercased; source chain/residue/
atom literals stay exact. PDB-only, UniProt and compound/search query expressions
are rejected. Bound JSON/gzip metadata requires source MetalPDB, kind site, exact
canonical site_id query and unknown revision. Native arrays/types and every
received row validate before any assertion; no indexing fallback or number repair.


Development ECOD uses the existing text identifier digester plus backend checks
for an explicit ASCII numeric UID string of one to nine digits. Zero padding is
normalized numerically; domain and chain case stays native. Checks also apply with
digestion skipped. Snapshot metadata binds source ECOD, kind domain, exact integer
uid query and unknown revision; booleans/floats are not UIDs. Only the observed
experimental JSON shape is qualified. Range text is preserved without parsing,
offsets, canonical placement or inferred numbering/sequence revisions.


Development TCDB requires one exact nonempty native accession literal, preserving
case and version suffixes. The public text digester trims outer whitespace; source
checks reject unsafe/internal whitespace or namespace prefixes even when digestion
is skipped. This lexical check does not establish UniProt/RefSeq identity. Native
TSV/gzip snapshots bind source TCDB, kind accession_assignments, exact literal
query, export acc2tcid and unknown revision. All received rows are validated before
selection; blank native accessions remain unbound and five/six-component TC codes
remain opaque. No source string is repaired, uppercased or dropped.

Development ChannelsDB annotations require one four-character PDB ID starting
with 1–9. Public identifiers use the existing text digester and lowercase native
PDB query; backend lexical checks also apply with digestion skipped. No chain,
UniProt, assembly, AlphaFill or calculation selector is inferred. Supplied JSON/
gzip binds source `ChannelsDB`, kind `pdb_annotations`, exact lowercase `pdb_id`
query and unknown revision. Native text/reference/residue/chain values are never
trimmed, parsed as canonical coordinates or assigned a sequence axis.

Development ChannelsDB channel reading reuses that explicit PDB contract with
kind `pdb_channels`. All twelve category arrays and native membership/annotation
items are checked before output under `channelsdb_tunnel_membership_json@1`.
Id/Cavity are native string-or-integer labels (excluding bool); Auto is literal
string-or-bool and is never coerced to an evidence class. Required residue/index
arrays contain nonempty strings; empty arrays remain explicit. Labels need not
parse as residue coordinates or valid indices, and the independent arrays need
not have equal cardinality or matching token sets. All scientific revisions remain
unknown; bound file and custom-client source/kind/query/revision/cut mismatches fail.

Development GWAS Catalog requires one literal standard mapped-gene
symbol, a positive limit no greater than 500 and a zero-based nonnegative integer
`page`. The new page digester rejects booleans/floats; backend checks still apply
when digestion is skipped. This local limit cap is not a claimed provider maximum.
The existing identifier digester trims public text; native row symbols are compared
exactly without trimming/case repair. The reader fixes `extended_geneset=false`,
validates every row, HAL shape, page totals/counts and official-host page links.
Original numerical/text statistics, nullable/empty fields and future context remain
unchanged. Supplied JSON/gzip binds source/kind/full query and unknown version,
with optional original-byte SHA. A gene filter is not an identity resolution.

Development Monarch requires an exact CURIE, positive limit no greater than 500
and nonnegative integer offset. The new `offset` digester rejects booleans/floats;
source checks also apply with digestion skipped. Expanded native pages must identify
the exact requested subject and echo limit/offset, with consistent totals and cuts.
Snapshots bind the complete direct-subject query and optional original-byte SHA.
Native qualifiers/negation and knowledge/agent labels are retained without coercion.
Development PRIDE requires one PXD plus six-digit project identity and validates
the original JSON before mapping. The existing identifier digester trims public
text; source checks also apply when digestion is skipped. Path/name/multiple
selections, wrong project/shape/revision/cut and malformed arrays fail explicitly;
missing individual licence metadata remains unstated. Native CV objects are not
rewritten into the strings suggested by some API schemas.

Development WikiPathways requires one literal supported namespaced ID, with exact
case, accession/isoform and Ensembl version digits retained. Bare accessions,
symbols, names, unsupported prefixes and multiple IDs fail before access, including
when digestion is skipped. Matching uses comma/semicolon token boundaries across
seven original fields; prefixes are never inferred from column names. Full finite
JSON, required native strings, pathway identity/URL and native date labels are
validated before selection. Supplied JSON/gzip binds source, kind, exact xref/dataset/
scope, unknown version and optional original-byte SHA. Native malformed aliases
and heterogeneous cells remain literal; they do not become canonical identities.


Development EMA orphan access requires one exact `EU/3/YY/number` string, retaining
its digits rather than normalizing leading zeros. Existing identifier/client
digesters apply; backend checks also apply when digestion is skipped. Names,
protein IDs, lowercase/multiple IDs, placeholders and alternate EMA references
cannot be queried by this scoped reader. Full JSON meta/data shape, finite values,
count equality, UTC generation timestamp, required native field types and independent
official page URLs are checked before selection. Native number placeholders remain
literal in the full export. Snapshots bind source, kind, exact number/dataset,
unknown version and optional original JSON/gzip byte SHA; metadata adds no remote credit.

Development CIViC requires one exact positive molecular-profile ID string and a
mandatory monthly release in `01-Mon-YYYY` form. Existing identifier/release/client
digesters trim public text; backend checks still apply when digestion is skipped.
Names, protein IDs, padded IDs, nightly/latest, multiple queries and malformed
release paths fail closed. All native rows are validated before selection. Supplied
TSV/gzip binds CIViC, kind molecular_profile_items, exact profile/dataset/release,
matching version and optional original-byte SHA; declaration adds no remote credit.

Development DrugCentral accepts one exact base UniProt accession, checked after
identifier digestion and again in client/mapping backends, including skipped
public digestion. Native composite target tokens are local selection context, not
multiple user queries or identity merges. Snapshots bind source DrugCentral, kind
target_relations, exact accession and dataset drug_target_interactions, unknown
version and optional SHA-256 of original compressed/uncompressed bytes.


Development ClinGen `get_gene_validity` reuses `identifier` and `client`, requiring
an exact `HGNC:` plus positive integer gene identifier after standard digestion.
Names, protein IDs, bare numbers, padded IDs, suffixes and multiple identifiers
are refused even when digestion is skipped. Native preamble/header/width, gene and
MONDO identities, report namespaces and classification dates are validated across
the full export before selection. Unknown classification/MOI/SOP labels stay literal;
legacy dates with no timezone are not filled. Mapping and snapshot binding recheck
source/kind/query/revision/cut. File dates cannot be supplied as native revisions.

Development HPA `get_gene_profile` reuses `identifier` and `client`, then
requires a single unversioned human ENSG identifier and matching native `Ensembl`.
Standard identifier digestion strips surrounding whitespace; skipped digestion
still checks exact identity. A list, wrong gene, malformed category/reference,
non-finite JSON, invented revision or local cut fails explicitly. Mapping and
snapshot binding independently validate exact source/kind/query/native identity.
Missing categorical keys remain separate from native null declarations. No suffix
stripping, gene-symbol lookup or gene-to-protein identity merge is performed.

SIGNOR `get_relations` reuses `identifier`, `taxon_id` and `client`.
The protein builder and incremental planner accept the Boolean `signor`
and optional `signor_client`. Direct queries accept the same client
with the `regulatory_relations` or `activity_regulators` property flags.
An exact base UniProt accession and integer organism request 9606/10090/10116 are
required even when digestion is skipped. Names, isoform suffixes, multiple IDs,
path/query decorations and other organism requests are refused. Complete native
column shape, entity/relation identity, query namespace, DIRECT and taxonomy
literals are validated before mapping. Requested organism is not native taxonomy.
Snapshot constructors reuse the metadata/SHA digesters; declared source/kind/query/
revision must match exactly before a supplied table is admitted.

Development APPRIS `get_gene_annotations` reuses `identifier` and `client`, then
requires an exact unversioned human `ENSG` plus eleven digits even with digestion
skipped. Gene names, protein/transcript IDs, version suffixes, multiple IDs and
query decorations are refused. Dataset/assembly/reference-set/method filters are
not part of this qualified provider-default route. Native row identities/types,
genomic range/strand/frame and envelope source/query/cut/revision are validated
before mapping; no principal selection or protein coordinate inference occurs.

Development Complex Portal `get_complex` reuses `identifier` and `client`, then
requires an unversioned positive primary `CPX-<number>` accession before client access,
including when digestion is skipped. Names, protein/internal EBI IDs, zero/leading-zero
suffixes and URL/path decorations are refused. Native primary/internal identity and
primary CPX cross-reference must agree. All participant/feature/reference and annotation
arrays, finite JSON, native flag/ECO/star types and dates are validated before mapping.
Zero/null stoichiometry and unknown ranges remain native; they are not coerced to
missing participants or canonical positions. Supplied snapshots check exact query
binding and optional original-byte SHA-256; unsupported client revisions/cuts fail.

Development CATH `get_domain_summary` reuses `identifier` and `client` and adds
`release`, a non-empty selector digester. Source semantics require a seven-character
PDB-chain-domain ID and a fixed `v<major>_<minor>_<patch>` release before client access,
also when digestion is skipped. Only the PDB-code part is lowercased; chain case stays
native. Moving aliases, URL/path decorations and guessed revisions are refused.
Complete domain identity, classification hierarchy, finite JSON, native sequence
lengths and residue/segment correspondence are validated before mapping. Snapshot
metadata is query-bound; optional SHA-256 verification uses original file bytes.

For a supplied FASTA Card, require `fasta` bytes or text, a literal
`record_id` header token, single-line `source_ref`, positive integer
`taxon_id` and at least one of `source_release` and `artifact_sha256`.
Validate SHA-256 inputs as 64 hex characters. The parent digest is
declared. The two optional expected digests bind the selected original
record and normalized letters. Require the same checks with digestion
skipped. [Example](../docs/content/user/resolving.md#a-protein-card-from-a-supplied-fasta-record)

For UniSave, `entry_version` accepts a positive integer or its decimal
text as stored on a UniProt SourceAssertion. Refuse a supplied `None`,
Booleans, leading zeros, lists and ranges before client access.
`get_entry_version` requires a base accession and a version.
`explore_entry` and `get_canonical_sequence` retain current-entry access
when the version keyword is omitted. A supplied capture already selects
its entry. Reject a second selector even if it names the same version.

For `rcsb.get_entry_version`, `pdb_revision` is an explicit ASCII
`major.minor` string. Require a positive major and a nonnegative minor,
each without leading zeros. Preserve trailing zeros. Reject floats,
partial selectors and unknowns before client access. The optional
`expected_sha256` accepts 64 hexadecimal digits for the original gzip.
Both version operations use the classic PDB accession grammar of
`rcsb.explore_entry`, including `pdb_id:` and its aliases. Repeat the
address and digest checks when digestion is skipped.

`rcsb.get_entry_as_of` and `uniprot.get_entry_as_of` take a calendar `date` or canonical
`YYYY-MM-DD` text in `as_of`. Reject datetimes, invalid days and
other ISO representations. UniSave date and index queries require a
base UniProtKB accession. Only PDB takes `history_revision`, using the
revision grammar above or `None` for directory discovery. `include_entry`
requires a Boolean. Check all selectors before acquisition even with
digestion skipped. The local store retains its separate `when` contract.

`uniprot.compare_annotation` requires `before` and `after` in the same
calendar-day grammar, in nondecreasing order. The saved Card comparison
keeps its own revision and local cutoff grammar. For UniSave, `annotation`
accepts `canonical_sequence` without a PDB selector or `pdb_chains` with
a required classic `pdb_id`. Accept bare PDB codes, `pdb_id:` and its two
compatibility aliases. Verify the complete scope before reading the index,
including with `skip_digestion=True`.

`rcsb.compare_annotation` takes the same ordered release days and
classic PDB identifier as the other PDB history queries. Require
`annotation="reference_segments"` and a base UniProt `accession`,
normalized to upper case. Reject names, isoform suffixes, URLs and
non-ASCII input. The optional `history_revision` selects the exact
header used for both days. Check every selector before client access,
including when digestion is skipped. Other callers of the accession
digester keep their own scope.

`sabueso.tools.history.compare_reference` requires both a base UniProt
`accession` and a classic `pdb_id`. Validate the two selectors, both
ordered release days, optional PDB `history_revision` and both client
arguments before contacting either source. Each client defaults to
online access independently.

Development UniProt `get_isoform_sequence` reuses `identifier` and `client` digesters,
then requires a base accession plus a positive isoform suffix before client access,
even with digestion skipped. Base-only identifiers, names, leading-zero suffixes
and URL/path decorations are refused. Full parent identity, finite JSON, sequence/
checksum/audit and every isoform declaration are checked before selection. Duplicate
IDs and malformed VAR_SEQ pointer lists fail closed. The native FASTA ID must match
exactly; no canonical fallback, multi-record parsing or sequence repair is allowed.
Client/envelope cuts and unsupported revisions are refused. Missing declaration
scope, explicit empty arrays and unsupported sequence statuses remain distinct.

For an existing file, `metadata` is the whole native envelope and `occurrence`
is an integer index from zero. Check the optional SHA-256 and byte ceilings
before reading the selected file. For RCSB sequence search, `sequence_or_card`
takes raw text or a Card. Enforce strict boolean `allow_remote`, positive
`limit`, `page_size` from 1 to 10000, fractional `identity_cutoff` and a
finite positive `evalue_cutoff`. Recheck consent even when digestion is
skipped. Validate the `hit` pin and operation budget before an entry read.

Development SWISS-MODEL `get_metadata` reuses `identifier` and `client` digesters,
then requires a base UniProt accession before access, even when digestion is skipped.
Native v2 query identity/unfiltered scope, full sequence length/MD5, entry references,
explicit structure arrays, finite scores and every target/template alignment are
checked. Booleans are not bounds or scores. Target peptides match the source sequence;
paired column lengths and outer bounds match native segments. Extra context stays
literal, without current UniProt equivalence or template author/label projection.

Development AmyPro `get_entry` reuses `identifier` and `client` digesters, then
requires an explicit positive `AP` plus five-digit native entry ID before access,
including when digestion is skipped. The full received export must have unique
native IDs, finite JSON, required literal fields and explicit region dictionaries.
Region bounds must match the investigated entry sequence. Parent bounds and mutation
strings remain native declarations rather than inferred sequence equivalence.

Development IntAct `get_interactions` reuses `identifier`, `limit` and `client`
digesters, then requires one UniProt accession (optionally an explicit positive
isoform suffix) and a single-page limit from 1 to 200 before access. These checks
still run with digestion skipped. The whole native MITAB page, exact primary/
alternative namespace-qualified matches and native total header are checked
before selecting rows. Aliases/xrefs and equal identifiers in another namespace
never establish the requested protein.

Development AlphaFill/LIGYSIS functions reuse `identifier` and `client`, then
require a base UniProt accession before access. LIGYSIS additionally digests the
required `segment` through its own positive-integer digester (excluding bool),
with no default first-segment choice. Semantic checks still run when digestion is
skipped. AlphaFill validates the native model ID, finite metrics, alignment scope,
unique placed chain IDs and distinct donor numbering. LIGYSIS validates exact
accession/segment identity, native counts/bounds, unique site IDs, complete membership
and score ranges before mapping. JavaScript expressions are never evaluated.
`map_displayed_residues` additionally requires the exact result-page envelope/query,
unknown revision and received completeness, then validates the independent
`cc`/`newChartData` column contract. Every row is checked before assertions are
returned. Repeated positions stay independent; table identity does not infer a site
or current sequence axis. The site-only mapper keeps its six-literal contract.
`map_residue_correspondences` reuses the exact detail-envelope guard and validates
both directed literal dictionaries completely before output. Native four-character
structure parents, non-empty case-sensitive chain labels, integer-shaped string
keys and integer values are required; bool/float/coerced-string values and insertion
code-shaped keys fail. Signed/zero/leading-zero labels retain their literal form;
unknown numbering schemes are not normalized. Opposite parents need not match and
non-bijective/contradictory declarations remain independent, without protein identity.

Development GlyGen `get_protein` reuses `identifier` and `client` digesters, then
requires a base UniProt accession before client access. Native canonical identifier,
source sequence/length, complete modification table counts, finite JSON and literal
support pointers are checked before mapping. Isoform queries are not inferred from
base accessions; the response's canonical designation remains explicit.

Development EPPIC/PDB-REDO functions reuse `identifier` and `client` digesters,
then require one four-character PDB ID before client access. EPPIC validates native
entry/interface/cluster identities, method scores, explicit collections and source
component hashes; PDB-REDO validates exact native PDB identity, finite JSON, fraction
R-factors/null, native pipeline date/version and software revision/use types.

EPPIC `get_interface_residues` additionally requires `interface_id`, digested as
a positive integer excluding bool, with no default interface choice. Public PDB
and interface constraints also run when digestion is skipped. The complete context
must identify the selected interface before detail access. Native side/serial/region
types, finite area/entropy values and numeric-or-quoted-NaN fractions are checked;
unknown regions, negative serials, null labels and repeated occurrences stay native.
The mapper verifies exact component hashes/revision scope without renumbering rows.

Development `pdbe_validation.get_global_percentiles` reuses `identifier` and
`client` digesters, then checks a four-character PDB ID before access. Exact native
entry identity, finite raw values and 0–100 percentile ranks are checked separately.
`relative` is optional; missing and zero remain distinct. Unknown native metric names
and additional context are preserved without assigning undocumented units.

Development MobiDB and SIFTS access reuse the existing `identifier` and `client`
digesters. Semantic checks restrict queries to canonical UniProt accessions and
four-character PDB IDs respectively before client access. Native sequence/release,
export counts and continuation headers, annotation bases, interval bounds and
structural endpoint numbering are validated at the source boundary. Offline
`tools.sources.get_catalog()` has no data-selection arguments or source access.

Development `alphamissense.get_annotations` digests `identifier`, `limit` and
`client`. Semantic validation requires a canonical UniProt accession and positive
integer row limit before discovery. Native discovery identity, full supported
human sequence, artifact URL, substitution positions/reference amino acids,
numeric score bounds and duplicate rows are checked independently. The complete
CSV is validated before the result cap; malformed rows never disappear behind it.

Development sequence lookup digests `sequence_input` (nonempty text), `taxon_id`
(None or a positive integer excluding bool), `limit` and both client arguments.
`checksum` requires 32 hexadecimal MD5 characters and normalizes uppercase.
Semantic validation rejects multiple FASTA entries, invalid amino-acid characters,
gaps and internal stops before acquisition; optional terminal `*` removal is named
in the normalization receipt. Current source identity, sequence/length/checksum,
taxonomy, native totals/pages/releases and scope are validated independently.

- `sabueso/_argdigest.py`: the configuration, the same as the siblings'.
  - `DIGESTION_STYLE = "package"`, `STRICTNESS = "warn"`, `SKIP_PARAM = "skip_digestion"`.
  - `UNKNOWN_ARGUMENT = "error"`: a mistyped keyword is refused, as plain Python would.
- `sabueso/_private/argdigest/digest.py`: `arg_digest()`, the decorator bound to that
  configuration.
- `sabueso/_private/argdigest/argument/<name>.py`: one digester per argument name,
  `digest_<name>(value, caller=None)`. Shared helpers live in `_shared.py`, outside the
  digester package.
- `sabueso/_private/argdigest/function/`: function contracts (axis 1). A closed signature
  needs none. `sabueso.resolve` and `sabueso.get_card` take `**options` and use the
  `card_options` domain (`sabueso/_private/argdigest/domain/card_options.py`). The
  domain reads the options from the signatures of the protein, small-molecule and
  legacy disease card tools. The selected tool validates its own options.

`Card.compare_constructs` requires a captured PDB entry Tile. The
`structure_references` argument accepts a dictionary or `None`. Require
the exact detached report for RefSeq and omit it for UniProt. Accept
`molecular_system` and `coordinate_source` together for native coordinate
checks with a local `.bcif.gz` file. Apply the assembly operation budget
before expanding occurrences. Verify pins, source assertions and revision
scope even when argument digestion is skipped.

## Decorated functions

`tests/core/test_argument_contracts_offline.py` discovers them. It finds every `get_*`
of `sabueso.tools.db` and every decorated public method of `Card`, `Deck`,
`KnowledgeStore`, `CurationStore`, `ExtractionStore` and `KnowledgePacket`, so that a new one cannot miss its digesters. As of
2026-09-26 they are:

- **Tools:** `get_card`, `resolve`, `resolve_protein_card`, `resolve_molecule_card`, `ligand_deck`,
  `ambiguity_deck`, `knowledge_packet`, `to_dataframe`, `expand`, and every
  source-access function (`get_*`, `uniprot.search`).
  Since 0.13.0, `extract_literature_mentions` digests `text`, `identifier`, `publication`
  and `locator`, plus optional `article_metadata` (a mapping or None); its semantic boundary additionally requires a canonical UniProt
  accession and an explicit fragment location. The public tool guard includes it. Metadata binding validates the explicit
  Europe PMC article envelope, source-stated identity, unique complete result and
  consistent original receipt before extraction. `get_article(identifier)` digests
  `identifier` and semantically requires pubmed:<id>, pmc:PMC<id> or doi:<doi>; names
  and guessed identifiers are refused before access.
  `extraction` accepts a result mapping; semantic validation checks the delivered
  rule, occurrence identity and relationship support before mutation. `extractions`
  accepts an `ExtractionStore`, its path or None. Store constructor/save/apply and
  `Card.add_literature_extraction` are digested; plain `records()` is an inert reader.
  Europe PMC's `get_annotations` digests `article_ids`: one `MED:<pmid>` or
  `PMC:PMC<id>` string, or a non-empty list/tuple, normalized to uppercase with
  duplicates removed in input order. Names, bare accessions and malformed ids are
  refused before requesting annotations.
  The card option `europepmc={"article_ids": ...}` uses the same digester. It is
  separate from the bibliographic search's `{}` or `{"limit": n}`; combining
  `article_ids` and `limit` is refused.
- **Card views and operations:**
  - `bioactivities`, `structures`, `ligands`, `compare_ligands`, `compare_knowledge`;
  - `claims`, `table`, `extract`;
  - the curation methods (`add_literature_*`);
  - `expand` (a predicate, or several, from the relationship vocabulary; `options`
    keyed by entity type) and `explain` (#91).
  `Card.compare` and `Deck.compare` reach their field paths through `Card.extract`.
  `explain_literature(publication_ref)` accepts the literature view's native
  `pubmed:`, `doi:`, `europepmc:MED:`, `europepmc:PMC:` and `uniprot.citation:`
  references, with whitespace stripped. It neither guesses aliases nor matches names.
  Since 0.13.0, `explain_disease(disease_ref)` selects a MONDO group using
  `mondo:MONDO:<seven-digit id>` or `MONDO:<seven-digit id>`; namespace case and
  surrounding whitespace are normalized. Other ontologies, names and malformed
  identifiers are refused; no equivalence lookup or acquisition occurs.
  `diseases` and `explain_disease` digest `grouping_rule`: exactly
  `disease_grouping@3` (development default), `disease_grouping@2` (published
  0.14.0 default) or `disease_grouping@1` (explicit historical compatibility). Unknown versions and non-string selectors are refused.
  `explain_disease` takes this selector as a keyword-only argument, preserving its
  existing positional `skip_digestion` argument.
  Since 0.13.0, `explain_knowledge_state` digests `knowledge_area` and
  `knowledge_source`: None selects all; a nonempty string selects an exact native
  row name with surrounding whitespace stripped. No case/name alias matching or
  source lookup occurs. Unknown selectors return no matching row; malformed shapes
  and empty strings are refused.
  Since 0.13.0, `explain_measurement` digests `measurement_ref`: an exact local
  `REL_` id or `MG_` plus 16 lowercase hexadecimal digits. Pinned fragments,
  activity ids and malformed selectors are refused. `explain_bioactivity` digests
  `molecule_ref`: the exact namespaced item key from `bioactivities()`, without
  case changes, whitespace normalization or identifier resolution. It reuses
  `include_indirect` and quantity-bearing `thresholds` contracts. A well-formed
  missing native item returns `not_on_card`, never a negative measurement.
  Development molecule `activity_context` reuses these policy and focus
  digesters. Its separate `target_card_ref` digester accepts None or an exact
  complete canonical pinned Card reference, without whitespace normalization,
  item suffixes or bare CardID guessing. The pin must belong to the captured
  inputs; a source `molecule_ref` must be an explicit focal identity member, and
  `measurement_ref` requires that exact target pin and admitted source-record/group
  membership. Literal record focus outside the selected identities refuses before
  native evaluation; a selected source alias need not equal the native parent key.
  Malformed policies, projections and typed selection requests are refused before
  native interpretation. Saved historical requests for this new topic report
  `not_saved` without invoking its current scientific option normalizer.
  Since 0.13.0, `explain_ligand_site` digests `ligand_site_ref`: an exact local
  `REL_` id from `ligand_sites()`. Source ligand identifiers, groups and pinned
  fragments are refused. `explain_ligand` reuses `molecule_ref` with its caller
  contract: the exact `sabueso:small_molecule:<namespace>:<id>` from `ligands(deck)`;
  a bioactivity source-record key is refused instead of silently returning an
  empty crossing. It reuses `deck`, `include_indirect` and quantity `thresholds`.
  `ligands`, `compare_ligands` and `explain_ligand` digest keyword-only
  `counting_rule`: exactly `ligand_measurement_count@1` (published numeric counter)
  or `ligand_measurement_count@2` (default, distinct included groups).
  Unsupported versions, aliases and non-string values are refused; existing
  positional arguments, including `skip_digestion`, retain their positions.
  Since 0.13.0, `oligomer` and `explain_oligomer` digest keyword-only
  `agreement_rule`: exactly `interface_site_agreement@1` (legacy integer-only)
  `interface_site_agreement@2` (original confirmed-numbering comparison), or
  `interface_site_agreement@3` (development default, source-bound exact coordinates
  and every focal self-interface/family pair).
  Aliases, unsupported versions and non-string values are refused. No identifier
  resolution occurs; `explain_oligomer` retains its positional `skip_digestion`.
- **Deck operations:** `summarize`, `structure_inventory`, `unique_names`,
  `group_by_rank`, `expand`, `explain`.
  `explain` accepts `structure_ref=None` for membership, or `pdb:<four-character id>`
  (normalized to uppercase) for an inventory item. Inventory options use the same
  digesters as `structure_inventory`; non-default options require a structure selector.
- **KnowledgeStore:** `save`, `load`, `history`, `source_assertion`, `relationship`,
  `relationships`, `save_deck`, `load_deck`, `deck_history`, `save_packet`,
  `load_packet`, `packet_history`, `import_card_table`, `as_of`, `revision_as_of`,
  `changed_since` (`when`: a date, a datetime or an ISO string, #91).
  `compare_property` takes a bare `card_id` and one `property_name`
  from that Card type's getter census, including its declared aliases.
  Each optional `before` and `after` selector accepts a positive integer
  revision number from that Card's history, an unambiguous pinned Card
  reference or a cutoff as for `when`. Both selectors refer to local saves.
  Reject reversed order, foreign pins and item references (Forgejo #14).
- **KnowledgeQuery** (#71): its constructor digests `subject`, `comparator`, `aspects`
  and `constraints`. `knowledge_packet` takes `**clients` and admits the
  `source_clients` domain, the resolver and the `*_client` options of
  `resolve_protein_card`. So a keyword never changes what a query asks.
  **KnowledgePacket**: `terms(use, store)` uses the existing `use` and `store`
  digesters; a missing store is refused by the method, never replaced by fresh data.
- **Resolver:** `EntityResolver(uniprot_client, policy, rcsb_client, ncbi_gene_client)`.
- **SQLite storage**, where the table name is interpolated into SQL:
  - `save_card_sqlite`, `load_card_sqlite`;
  - `save_deck_sqlite`, `read_deck_sqlite`, `load_deck_sqlite`.
  `Card.to_sqlite` and `Deck.to_sqlite` go through them.
- **Classmethods.** `Card.from_sqlite` and `Deck.from_sqlite` are classmethods, which
  ArgDigest does not wrap cleanly (uibcdf/argdigest#19). The storage readers they call
  digest `table` directly, with the same digester.

Not decorated, because their only constraints are ordinary types, or because a wrong
value fails loudly instead of answering plausibly:
- `attribution()`, which accepts no arguments, the packet's detached `attribution`
  property and its run's detached `records`, `acquisitions`, `literature` and
  development `operations` accessors; the comparative observer adds no arguments;
- the JSON storage helpers, which take a path and a card or deck;
- `Card.get`, `set`, `quantity`, `quantity_columns`, `relationships`, `entity`;
- `Deck.add`, `extend`, `exclude`, `basis`, `sort`, `filter`, `map`, `in_lineage`,
  `group_by`, `intersect`, `difference`;
- `CurationStore`'s methods.

A method whose wrong value would answer plausibly (a typo that returns an empty result)
must be decorated. `claims(topic)` and `group_by_rank(rank)` were found missing on
2026-09-26 and are now decorated. `Card.expand` used to return an empty Deck for any
kind, which read as "nothing related"; it now follows relationship predicates only
(#91), and refuses anything else.

Rules for all of them:

- `@arg_digest()` goes under `@signal`.
- Each function takes `skip_digestion=False`. Use it only for internal calls with values
  Sabueso just built, never at a public boundary.

## What the digesters decide, and what they do not

- **Refused with `ArgumentError`** (`SABUESO-E-ARG-001`, also a `ValueError`): values that
  would otherwise run and give a plausible wrong result. Examples:
  - `structures="1SUX"` used to iterate its characters; it is now one structure;
  - unknown source options (`chembl={"limt": 10}`) and out-of-range ones;
  - non-boolean switches;
  - strings where a client object is expected;
  - table names that are not plain SQL identifiers, or that Sabueso reserves (`deck_meta`).
- **Normalized**: a single value where a list is expected is one item, not its characters.
  `structures="1SUX"` is one structure, and `card.extract("identifiers.uniprot")` is one
  field.
- **Not refused**: whether an identifier names a supported record. That is the resolver's
  answer, recorded in the resolution (`status="unsupported"`), not an argument error.
- **Source clients are duck-typed**: any object, or `None` for the online default. Their
  protocol is exercised by the call, and failures are source outcomes.

## Guards

Development comparative explanation APIs reuse the protein-Card `other` digester.
The new `threshold` digester admits only finite Python int/float dimensionless
cutoffs in [0, 1], excluding bool. The explanation engines retain these semantic
checks even when digestion is skipped. Development ordinary tissue views use the
same guards; explicit historical usage rules retain their original algorithms.
No quantity or pathogenicity meaning is inferred from the cutoff.

`Card.residue_composition` reuses the shared `residues`, `sequence_ref` and
`source_assertions` digesters. The existing `residues` digester also serves engagement
APIs with their own accepted row shapes; the composition's semantic boundary requires
a list of positive integer sequence positions (excluding bool), even when digestion
is skipped. Empty selection is explicit; out-of-bounds positions raise rather than
being cut. Structural residue dictionaries and one-/three-letter row labels are not
coerced into positions. Source sequence declarations require exact id, subject,
uppercase sequence and any stated hash, with contradictory content refused. Missing
canonical support and excluded invalid source declarations remain explicit.

Development recovery (2026-10-06): `Card.get_residue(position)` requires a positive
integer (not bool); both residue readers accept only `sequence="canonical"`.
The semantic reader refuses missing sequence/UniProt identity and out-of-range
positions. `Card.to_notebook` and `tools.card.write_notebook` digest `card`, `path`,
optional text `title`, `mode` (`full`/`minimal`), `language` (`en`/`es`) and boolean
`include_code`/`include_card_snapshot`. AAindex `get_index` digests `identifier`
and `client`; the client additionally requires a native four-letter/six-digit
uppercase accession before access. No isoform guessing or refresh occurs.

`load_source_snapshot` digests `path`, `source_metadata`, `file_format`,
`expected_sha256` and `records_key`. Metadata requires non-empty `source` and
`kind`, optional dict `query`, optional text retrieval/version and finite JSON
terms. Unknown keys are refused. Formats are explicit or inferred from the suffix;
SHA-256 is exactly 64 hexadecimal characters. Formats are JSON/JSONL/NDJSON/CSV/TSV
or literal UTF-8 HTML/TXT, optionally gzip-compressed. `records_key` wraps row lists
only; it cannot rewrite text or a native object. Literal text keeps BOM and line
endings and establishes no native identity or completeness.

OpenPLBind `get_selected_affinity` digests `pdb_id` and `client`. It requires an
explicit `SnapshotOpenPLBindClient` with the three original metadata paths. The
client accepts one classic four-character PDB ID and verifies the pinned release
and native joins before returning the selected records.

DisProt digests `identifier`/`client`; native canonical UniProt accessions are
validated before file/network access, and identity, sequence, bounds, counts,
ontology flags and integer revisions are checked before mapping.

`Card.residue_knowledge` uses the same positive-integer `position` contract.
`sequence_ref` accepts `canonical` or a non-empty namespaced sequence reference;
`source_assertions` accepts a list of dict records or `None`. The reader additionally
requires identified finite-JSON SourceAssertions, full source sequence declarations
for positional inputs, exact subject/id/content/hash agreement, 1-based coordinates
and unambiguous dense/sparse samples. Invalid source scope is reported as unplaced;
missing or contradictory requested sequences are refused. No isoform is inferred.

`tests/core/test_argument_contracts_offline.py`:

- every listed public tool is wrapped by ArgDigest, and every parameter has a digester;
- the refusals listed above;
- unknown keywords are refused;
- no `DigestNotDigestedWarning` on ordinary calls.

## Known limitations

- ArgDigest's wrapper adds frames. Diagnostics raised inside decorated functions therefore
  compute their stack level (`sabueso/_private/smonitor/outcomes.py`, see
  `DIAGNOSTICS.md`). Reported upstream.
- A truthy non-boolean `skip_digestion` (for example `"yes"`) switches digestion off
  before the flag itself is digested, so only a falsy non-boolean reaches its digester.
  Reported upstream.
- Refusals name the caller as `<module>.<function>`, so a method's class is missing, for
  example `sabueso.resolver.entity_resolver.__init__`. Reported upstream
  (uibcdf/argdigest#18).
- A decorated classmethod warns that `cls` has no digester (uibcdf/argdigest#19). Until
  that is fixed, classmethods are not decorated; see above.


Development `ligysis.get_structure_mapping(identifier, segment, pdb_id)` additionally
digests `pdb_id` through its four-character PDB digester, excluding traversal and
non-string inputs and normalizing query case. Semantic validation also runs with
digestion skipped. Both native residue directions must contain exactly the requested
structure parent. All four tables are validated before selection: signed integer
string keys/integer values, non-empty case-sensitive chain labels, and exact native
UniProt references (including positive isoform suffixes). Extra finite native JSON
remains raw. Empty received tables differ from missing tables. The mapper requires
an exact three-key query, unknown revision and uncut envelope. Native chain/accession
parents need not match residue/remapping parents and never fill missing declarations.
Protein/segment query context is not confirmed by the response.

Development bound native-file clients for AlphaFill, GlyGen, SIFTS and LIGYSIS reuse
`path`, `source_metadata` and `expected_sha256` argument digesters. Metadata is
validated and detached at construction; optional SHA-256 is normalized. Each call
requires exact source/kind/query context and an unknown scientific revision before
opening the file. Getter arguments retain their existing ArgDigest and native
identifier/segment/PDB checks. Native JSON/HTML format is fixed by the reader;
foreign declared context, invalid bytes, duplicate keys and native identity/shape
mismatches cannot produce qualified source output. Missing files retain unavailable
acquisition rather than an empty biological result. No generic card option is added.


Development ordinary tissue views and their explanations share `usage_rule`
digestion. A per-method guard refuses a variant rule on an isoform method (and the
reverse), also when digestion is skipped. Defaults are `pext_at_variant@2` and
`isoform_exon_usage@3`; explicit prior versions retain historical behavior. All four
methods validate finite dimensionless `threshold` in [0, 1]; booleans, nonnumbers,
nonfinite values and oversized integers fail through SMonitor/ArgumentError.


### Annotation support

`Card.annotation_support` accepts a dotted field path to a stored node.
The shared `field_path` digester dispatches by caller. Curation retains
its narrower write allowlist. Native validation also rejects malformed
paths and value leaves with digestion disabled. Absent fields retain
the recorded coverage or `unknown_coverage`.

### Explicit knowledge comparison rule

The `other` digester admits Cards for `Card.compare_knowledge`. Both
operands must declare the same supported molecular type. Native dispatch
checks both rules, including when digestion is disabled. Only protein
pairs take a residue map. Protein-specific operations retain their own
restrictions.

`Card.compare_knowledge` accepts keyword-only `comparison_rule` through its named
ArgDigest digester. The default is `card_knowledge_diff@2`. Explicit
`card_knowledge_diff@1` retains the legacy format. Unknown versions are refused. The new
native rule independently validates one-to-one positive integer map pairs and
bounds where sequence lengths are stated, including when digestion is skipped.
The older rule and the shared `residue_map` digester retain their existing scope.

### Direct property discovery

`sabueso.list_properties(direct=True)` returns the same ordered flags that
`sabueso.get` accepts. The Boolean selector combines with `card_type` and
`include_aliases`. A Tile selector is incompatible with direct discovery.
The full captured census remains the default.

The small-molecule flags `chembl_id`, `aromatic_rings`, `chebi_id`,
`chemical_classes` and `chemical_roles` on `sabueso.get` reuse
`unichem_client`, `chembl_client` and `chebi_client`. Each accepts an
injected source client or the default `None`. Supplying a client alone
never requests a property. Card and Deck getters use captured statements
for these flags. [Identity checks](SOURCE_ACCESS.md#linked-chemical-records)

### Solubility conditions

A request for `solubility` or `molar_solubility` accepts two optional
filters on the read, including on a bound query. Other property columns
keep their original scope. Refuse filters without either flag before
acquiring any source. `solvent` takes a nonempty name, stripped and
case-folded. `temperature` takes a scalar quantity or a pair (list or tuple)
of inclusive bounds. Require finite positive absolute temperatures in
ascending order after PyUnitWizard conversion to kelvin. Bare numbers are
invalid. The `solubility_conditions@1` selection compares both sides at the
usual converted precision and keeps the original row order and locators.

## Captured Deck exploration (#153)

`Deck.explore()` and `Deck.access()` capture supplied members without source
acquisition. `DeckView.member()` uses the dedicated `member_ref` digester for
opaque `DM_` occurrence handles; `select()` uses `member_refs`, preserving
ordered distinct occurrences and refusing a duplicate request for one handle.
These handles do not replace Card or SourceAssertion identities.

`filter(text)`, `sort(column, descending=...)` and finite
`page(limit=..., max_bytes=..., cursor=...)` reuse existing argument digesters.
Deck sorting accepts only declared identifier/nature presentation keys
`label`/`kind`, never a heterogeneous scientific quantity comparison. The native
page additionally admits 1–1000 records and 1024–1048576 encoded UTF-8 bytes;
foreign or selection-mismatched cursors are refused. Member metadata too large
for one page is explicitly deferred with its exact handle. Full capture memory
is independent of the response budget. See the [contract](pending_proposals/deck_exploration_contract_0160.md).
