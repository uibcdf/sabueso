# Source access (uibcdf/sabueso#49)

## Select a tested form before expanding assay context

For focused requests,
ChEMBL uses a one-row target inventory request and the existing paged
projection with exact `molecule_chembl_id` and/or `standard_type`.
Check each selected row and page count before reading assay or
publication details. Reject an inconsistent response. An incomplete
fixture marks the input and selection incomplete. PubChem BioAssay
requires the target CSV. Retain target rows first, select CID, apply
the existing order and limit, then fetch only the corresponding AID
summaries and compound records. A scoped CID request retains any
ChEMBL pointers in `deferred_copy_assays` without following the
whole assay. Unscoped acquisition keeps its original request shape
and copy expansion.

`matched_count` counts the selection before the limit and
`selection_truncated` reports incomplete selection. Preserve the
target denominator and its truncation separately. The reverse lookup
uses the existing molecule activities client and checks exact form
support independently of a parent or structure name.

## ChEMBL activity conditions

Target and assay queries include `activity_properties` in the original
ChEMBL activity request. The [provider schema](https://chembl.blogspot.com/2018/04/schema-changes-coming-in-chembl24.html)
distinguishes these fields from `assay_parameters` on an entire assay.
Keep the two arrays, their assertion IDs and their counts separate.
The molecule query already retains complete activity records.

`ligand_assay_context@1` reads a single structured TIME with integer
`result_flag=0`, standard relation `=`, no standard text value and a
finite nonnegative standard value. Supported units are `s`, `min`,
`h`, `hr` and `day`. It emits a PyUnitWizard quantity. No phase,
protocol or value is extracted from the description. Preserve null
(`stated_null`), missing field (`not_retained`), no TIME in the list
(`not_stated`), several TIME rows (`ambiguous`), unsupported input
(`unsupported`), failed assertion checks (`unverified`) and other routes
(`not_supplied`). A missing count is distinct from zero.

The [replay](../tests/core/test_chembl_acquisition_offline.py) keeps
the original field list throughout pagination. A pinned older capture
keeps its projection even if the archive also holds a newer response.
Unpinned replay tries the current fields first. Only an absent first
page allows the earlier projection. Online retrieval requests the new
fields directly.

`ligand_assay_overlap@1` compares ChEMBL and BindingDB direct assay
rows in one selected capture. Require a supported PMID, a matching
endpoint (Kd, Ki, IC50 or EC50) and the same exact normalized point
value in nanomolar. Skip declared copies, uncertainty ranges with an
upper value, inequalities, deposits, roles and kinetic entries.
Require agreement with ChEMBL's linked literature metadata or the
original BindingDB PMID. A BindingDB DOI may identify the dataset.
Group full supported anchors first, preserve uncertain comparisons
and leave the measurement identity rule and all source rows intact.
The [worked case](GLOBAL_AUDIT_20261229.md#which-form-was-tested)
shows the limits of this comparison.

### Reviewing the measured interaction

Both ligand tables offer [`review_assays`](../docs/content/user/bioactivities.md#which-kd-describes-my-ligand).
The review works on the current table, including its current order.
Use the original table or regenerate it from the pinned answer if a
caller has edited cells. Keep one row per direct assay observation.
An explicit PMID requires the citation checks above. The preview
prioritizes paired descriptions, then available text. `row_index`
locates the observation in the input table at review time.

`assay_description_review@1` compares two distinct assay IDs in a
single captured scope. Require the same protein, provider, source
target, supported PMID, exact tested record and endpoint. Both rows
need the activity and assay assertions, a retained description and
no declared copy flag. Require one consistent description per assay.
The [reader](../sabueso/core/ligand_assay_review.py) marks changes
between tokens in the original sentences, in assay ID order. Skip
markup on identical wording, text without common tokens, existing
⟦ ⟧ markers, or text over 4,096 characters or 512 tokens. The full
text remains in `assay_description`. No words become binding partners,
site assignments or evidence of measurement equivalence.

On `ligand_measurements`, inspect `assay_context` for `assay_type`,
`assay_target_ref`, `source_readout` and `assay_description_status`.
The status distinguishes supported text (`reported`), an empty string
(`not_stated`), a null in the retained projection (`retained_null`),
an omitted field (`not_retained`), an unsupported type, failed
verification and a route without descriptions (`not_supplied`).
The ChEMBL fixed projection can turn an omitted key into a null.
BindingDB REST supplies affinities in nM. ChEMBL standard fields
can carry other units or no unit. The review exposes the original
readout as text and keeps the quantity unset when normalization fails.

## Transport and free fractions

The [ExpansionRx readers](../sabueso/tools/db/openadmet.py) use the
same pinned release and clients as [microsomal clearance](#liver-microsomal-clearance).
Call `get_caco2_permeability`, `get_caco2_efflux_ratio` or
`get_fraction_unbound` with the study ID. For a Card, Deck, SMILES
or native MolSys, pass `openadmet_client` explicitly. The shared table
reader uses `expansion_pubchem_identity@1` to check the normalized
graph and the supported CID. Repeated structures retain their own rows.

The [raw table controls](pending_proposals/compound_properties.md#transport-and-free-fraction-controls)
cover Papp A to B in multiples of 10^-6 cm/s, the independent dimensionless
ratio and the unbound percentage for mouse plasma, brain and gastrocnemius
muscle. Keep a value or strict bound as a PyUnitWizard quantity. The
projection `openadmet_nonnegative_limit@1` flags a strict upper bound
of zero for review and retains the original source assertion.
`coverage["missing_cells"]` identifies each blank. Conditions absent from
the raw deposit stay unknown.

## Compound observations

Use [the public examples](../docs/content/user/direct_properties.md#inspect-experimental-records-by-compound)
for two independent readings. Both support `RetrievalArchive`. The complete
source data for the requested scope remain in `record`. Each index row in
`observations` has an `assertion` and a path under `source_metadata`.
The [mapping](../sabueso/mappings/compound_observations.py) recognizes
a short list of explicit units. Ambiguous fields stay available in
the original assertion.

- [ChEMBL](https://chembl.gitbook.io/chembl-interface-documentation/web-services/chembl-data-web-services).
  `chembl.get_molecule_activities("CHEMBL1800159", limit=100)` selects
  the tested molecule across targets. Check the returned target,
  organism and assay. Preserve the original and standard quantities
  separately, including inequality direction. The reader requests
  ascending activity IDs, validates page offsets and totals, and checks
  the molecule endpoint if no rows were returned. A parent ID alone
  cannot authorize a row. Check `truncated`, `missing_context` and the
  activity's own references. For `FixtureChEMBLClient` supply the matching
  client result, including query and pages, under
  `chembl/molecule_activities/CHEMBL1800159.json`.
- [PubChem PUG-View](https://pubchem.ncbi.nlm.nih.gov/docs/pug-view).
  `pubchem.get_experimental_properties(2519)` preserves all information
  and reference entries in the Experimental Properties response. Read
  `reference_status` to distinguish a resolved number, a dangling number
  and an omitted number. The fixture client expects the original JSON
  envelope at `pubchem/experimental_properties/2519.json`. A missing
  section with HTTP 404 raises `RecordNotFoundError`. An inconsistent
  identity, malformed response or transport failure raises `ConnectorError`.
  Check [contributor terms](https://pubchem.ncbi.nlm.nih.gov/docs/downloads).

The [tests](../tests/core/test_compound_observations_offline.py)
use synthetic records. The [audit](GLOBAL_AUDIT_20261229.md) records
the independent public compound controls.

## Liver microsomal clearance

[`openadmet.get_microsomal_clearance("E-0017321")`](../sabueso/tools/db/openadmet.py)
reads the same pinned raw v1 file as [kinetic solubility](#solubility-tables).
Use the original `Molecule Name` label. Source requests need no structure
lookup. `record` holds all columns, including the unselected species.
`readings` and `assertions` have matching positions. A blank cell goes to
`coverage["missing_cells"]` and supplies no assertion. The raw
[deposit](https://zenodo.org/records/21504733) is necessary for the rat
measurements and inequality operators.

For [molecular queries](../docs/content/user/decks.md#compare-clearance-by-species)
check both the normalized graph and the single supported CID before
assigning a row. Inspect `binding["clearance_identity"]` and
`coverage[0]["source_rows"]`. One bound query shares the release and
PubChem checks with kinetic solubility. Selection applies independently
to each source row. Read `assay_species` in the selection and the column
in the citation locator. The zero-based `review_item_indices` refer to
the selected output. The CSV data row in the locator is one-based.
See the [raw cell inventory](pending_proposals/compound_properties.md#microsomal-clearance-controls).

## SAMPL7 pKa

[`sampl7.get_pka("SM26")`](../sabueso/tools/db/sampl7.py) takes an
exact SAMPL7 ID. `get_pka_records()` returns all 22 primary rows and
their `links`. Each link retains the original experimental and logP
input rows. For 20 IDs, `pka_row` and `pka_record` identify the
[macrostate CSV](pending_proposals/compound_properties.md#ionization-controls)
row in its own order. For SM28 and SM33 both fields are empty and
the release gives a strict lower bound.

The built-in clients read the original [three files](#solubility-tables)
through `fetch_release()`. Only the pKa route calls `fetch_pka()` for
the fourth file. Each returns a filename-to-bytes dictionary and its
retrieval time. Both acquisitions verify sizes and hashes, including
for injected clients. Missing analysis files leave the other readers
available. Use `get_records()` for the unqualified original columns.

The [mapping](../sabueso/mappings/sampl7.py) checks literal agreement
on challenge ID, pKa and error. One assertion locates the value and
error columns in both tables when present. The protocol assertion cites
the [methods](https://escholarship.org/content/qt3k75582x/qt3k75582x.pdf#page=20).
For a molecular read, inspect `binding["sampl7_pka_identity"]`.
The pKa SMILES has its own index. Requests for the three SAMPL7
properties reuse the primary files. Different SMILES require their
own PubChem checks. For repeated requests within a capture, use
`RetrievalArchive.reusing` with the intended age limit to reuse one
response per request. A plain replay selects the latest archived
response, which can have a later timestamp even for identical bytes.

## Chemical stability in buffer

Use [`sampl7.get_chemical_stability("SM26")`](../sabueso/tools/db/sampl7.py)
with the same [release clients](#solubility-tables) as intrinsic
solubility. The SAMPL7 column supplies the percentage and nominal pH.
The source reader returns the native row, its `assertion`, the
separate `protocol_assertion` and the combined `reading`.
The protocol comes from the [Stability Studies section](https://escholarship.org/content/qt3k75582x/qt3k75582x.pdf#page=19)
and [Table 1, footnote b](https://escholarship.org/content/qt3k75582x/qt3k75582x.pdf#page=38).
It is curated once with its DOI and locators. It carries no retrieval
timestamp from the CSV and triggers no article request. Preserve
`reported_value`, `reported_ph`, `reported_buffer_ph_range` and the
qualitative `reported_temperature` beside the typed fields.

For a [molecular lookup](../docs/content/user/direct_properties.md#chemical-stability-in-buffer),
inspect `answer.binding["stability_identity"]` and
`answer.coverage[0]["protocol_assertion"]` for an accepted observation.
The SAMPL7 and literature citations have the same `item_indices`.
Unassigned rows supply neither a reading nor a protocol for the Card.
Conditions on other endpoints do not select stability rows. When
revising the release, repeat the [experimental ID and column comparison](pending_proposals/compound_properties.md#chemical-stability-controls).

## Solubility tables

Both clients below expose `get_records(client=...)` in their public
module. It returns the original columns in native order. The focused
readers take an exact `compound_id` and return `record`, `row`, a
source-scoped `assertion` and a `reading` with PyUnitWizard quantities.
For a blank cell the last two fields are `None`. An unknown ID raises
`RecordNotFoundError`. Neither operation contacts PubChem.

| Module and native getter | Online and local clients | Files |
| --- | --- | --- |
| [sampl7](../sabueso/tools/db/sampl7.py) · `get_intrinsic_solubility("SM26")` | `OnlineSAMPL7Client`, `SnapshotSAMPL7Client` | Physical properties, compound ID correspondence and logP inputs in release 1.1 |
| [openadmet](../sabueso/tools/db/openadmet.py) · `get_kinetic_solubility("E-0010600")` | `OnlineOpenADMETClient`, `SnapshotOpenADMETClient` | ExpansionRx v1 raw CSV with inequalities |

Snapshot clients accept the directory containing the [original files](../temp_data/NOTICE.md#intrinsic-and-kinetic-solubility).
Each release checks the complete file set, byte lengths and SHA-256
values, including for injected clients. The acquisition records one
operation per release read, individual file hashes and the hash of
the sorted manifest (`filename`, space, lowercase hex SHA-256, LF).
The acquisition counts all table rows. Selecting an ID or a Card is
local. The primary citation locates the measurement file, one-based
data row and column. See the [reading decision](DECISIONS.md#distinguish-solubility-definitions-and-strict-limits-2026-12-28).

Card reads need the explicit client and verified PubChem support.
Inspect `binding["solubility_identity"]` and the matching native rows
in `coverage`. SAMPL7 links include the original ID and structure rows.
A failed PubChem admission leaves candidate rows under `unassigned`.
An accepted compound with multiple rows can have both measurements and
blank cells. Inspect `missing_value_rows` alongside the accepted values.
For BigSolDB, `source_rows` contains all records for the supported CID
before condition filtering.

## Experimental octanol/water readings

The [source reader](../sabueso/tools/db/partition_distribution.py) exposes
`get_records(client=...)`. Its default online reader fetches the single
public CSV from [Zenodo 13208946](https://zenodo.org/records/13208946)
through the shared HTTP and retrieval archive layer. The snapshot reader
accepts the original file. Both require 38,074 bytes, the reviewed
SHA-256, all 15 headers and 297 data rows. This operation never requests
compound matches. The [fixture notice](../temp_data/NOTICE.md#experimental-octanolwater-readings-and-compound-identities)
records terms and file identities.

The [measurement reader](../sabueso/core/compound_tables.py) loads a release
once per query and asks the supplied PubChem client only about matching
original SMILES. The online measurement client provides an online PubChem
client by default. The snapshot client defaults to no structure lookup.
Direct retrieval checks the input separately. Keep both SMILES queries
in an archive when they differ. Inspect the detailed answer's
`binding["partition_identity"]` and `coverage` for the admission check,
candidate row numbers, original columns and selection. Each citation
locates one endpoint by filename, one-based data row and literal column.
The publication reference strings belong to the source. See the
[admission decision](DECISIONS.md#read-experimental-partition-and-distribution-on-demand-2026-12-28).

The [pKa projection](DECISIONS.md#preserve-reported-pka-occurrences-2026-12-28)
uses the same identity check and transport. Each assertion points to
`pKa` and its own `ref pKa` cell. The CSV supplies no pKa method, phase
pair or pH selection criterion. An empty reference code leaves the
deposit citation intact. A group in the detailed coverage contains
one-based data rows and zero-based indices into the unmodified value
list. The stored assertion belongs to the source row. The reporting
groups belong to this read only.

## Native AlphaFold metadata

The [native AlphaFold continuation](pending_proposals/alphafold_archive_fragment_control.md#native-metadata-intake-continuation--2026-11-05)
adds explicit single-file ModelCIF metadata access and Card contribution under
separate contracts. It requires a supplied file client, checks source binding
before I/O, records full file/extraction identity and visibly refuses byte-budget
overruns. The getter keeps native reference CRC64 and model/reference axes apart
from API model MD5. New enrichments separately retain an original-input interval
finding under `alphafold_modelcif_reference_context@1`, with unknown date agreement
and uncomputed atomic/experimental correspondence. Optional Gemmi is requested
only for file parsing; retained metadata and saved reading remain independent.

The common acquisition, validation and card-contribution contract. Provider-specific
protocols, native fields and qualification limits are maintained in the
[native access reference](sources/NATIVE_ACCESS_REFERENCE.md),
[development API](sources/DEVELOPMENT_API.md) and
[mapping scopes](sources/NATIVE_MAPPING_CONVENTIONS.md).
The [registry](sources/registry.yaml) owns source adoption/terms; the
[fixture delivery inventory](sources/FIXTURE_DELIVERY.md) owns reviewed input delivery.

## RCSB entry measurements

The single-entry, batch and instance fallback queries request all eight
[entry annotation fields](https://data.rcsb.org/rest/v1/schema/entry)
in `rcsb_binding_affinity`. Inspect the literal rows with
`rcsb.get_entry("1SUX")["record"]["rcsb_binding_affinity"]`.
The request does not follow a provider link or submit a molecular input.
The [RCSB API](https://www.rcsb.org/pages/usage-policy) supplies the record.
Keep the upstream attribution separate from direct BindingDB acquisition.
Previous GraphQL documents remain available for archive replay only. Pinned
request bytes take priority over a newer query in the same archive. An
unpinned replay tries the expanded request before the previous document.
No fallback fabricates an empty affinity list or contacts.

The [property](../docs/content/user/bioactivities.md#measurements-relayed-by-a-pdb-entry)
rechecks the assertion ID, record, subject and entry. Each native array
index survives independently. A published component must occur in the
nonpolymer inventory of the same assertion before it can receive contact
instances from `rcsb_ligand_contacts@1`. Contact reporting remains
entry-wide, including contacts on other polymers. A missing inventory
leaves the annotation visible with `unverified_component`.

The reader admits case-sensitive concentration units for IC50, EC50,
Kd and Ki, inverse molar units for Ka and energy per mole for the three
thermodynamic endpoints. It preserves the native symbol including null.
Unsupported indices stay in coverage with the source available for
inspection. A reference sequence identity percentage carries no target
accession. The [test inputs](../temp_data/NOTICE.md#rcsb-entry-measurements)
also distinguish an explicit null from historical omission.

## SIGNOR regulatory relations

The [protein enricher](../sabueso/enrichers/signor.py) runs only on
request. It takes the primary UniProt accession and the entry's taxon.
It records an unsupported taxon as `not_applicable` before constructing
a client. The [native reader](sources/NATIVE_ACCESS_REFERENCE.md)
checks the received headerless TSV. If an injected client declares the
source, kind or query, require an exact match even for the literal
`No result found.` marker. A zero-byte body is a failed lookup.
Retain the number of received rows and the SHA-256 of the decoded TSV
encoded as UTF-8. On gzip snapshots the original file digest stays in
the snapshot receipt.

The [projection](../sabueso/mappings/signor.py) stores each native
declaration in its own assertion. The [property reader](../sabueso/core/regulatory_relations.py)
checks the source, request, digest, row index, relation, assertion ID
and projected values. A lost row makes remaining observations partial.
If the filter has no supported matches and support is incomplete the
answer is unavailable. Only the [explicit activity subset](DECISIONS.md#select-explicit-activity-statements-on-the-regulated-side-2026-12-27)
joins the enzyme activity reading. A named chemical retains its source
namespace and role. No secondary network request follows a participant
or a publication. Use the [public API](../docs/content/user/bioactivities.md#who-regulates-the-activity-of-this-protein)
to read both directions, the matching subset and the table.

## Rhea reactions

`sabueso.tools.db.rhea.get_reaction(identifier, client=None)` reads one
approved reaction by a numeric string or `RHEA:<number>`. Use the
[public example](../docs/content/user/bioactivities.md#which-side-of-the-reaction-contains-each-compound)
to follow a UniProt annotation. The provider-specific reader returns
the native JSON under `record`, the mapped `reaction` and its original
`source_assertions`. This source operation leaves protein Cards untouched.

The [SPARQL query](../sabueso/mappings/rhea.py) joins the exact record to
its master via explicit direction links, limits the reaction class to
the three Rhea types and counts memberships independently. In 10136
the extra superclass 11628 would otherwise duplicate all four rows.
Reject inconsistent identifiers, unsupported coefficients, missing
sides, duplicate memberships, incomplete results or more than 256
memberships. Enforce a 2 MiB response limit. Empty bindings yield
`reaction=None`. Read the release from `X-Release` and keep that header
in the archive. `FixtureRheaClient(root, version=...)` reads
`root/rhea/<number>.json`. A missing fixture reports unavailability.

`rhea_reaction_participants@1` keeps the curated side order and the
direction-specific predicates. Only `substrates` and `products` assign a
role. Preserve transport locations and symbolic multiplicities. A
small-molecule reference requires a matching ChEBI accession and URI.
Resolve the participant independently with `sab.get_card(ref, unichem=False)`.
ChEBI redirects require both the primary pointer and the originally
requested secondary accession in the entry. A standard InChIKey anchors
the Card. See the [source controls](CHECKPOINT.md#direct-rhea-and-chebi-lookup).

The [protein enricher](../sabueso/enrichers/rhea.py) accepts `rhea=True`
and `rhea_client=`. It groups the original UniProt catalytic comments by
exact Rhea ID. Require one unambiguous parent per comment. Request that
parent and only explicitly linked physiological records. Check the
parent ID and direction against each linked context. Record an error
on disagreement and exclude the disputed result. Keep release, original
byte checksum, membership count and assertion ID on successful reads.
An empty result is retained. Retry failed requests independently.

The [participant reader](../sabueso/core/reaction_participants.py)
revalidates both original assertions under `uniprot_rhea_participants@1`.
It emits one row per membership and referring context. A source count
tracks distinct retrieved memberships, so two isoform comments can
produce twice as many rows. The reader uses no online client. See
[protein controls](CHECKPOINT.md#reaction-participants-on-protein-cards).

### Reaction participants and ligands

The [combined reader](../sabueso/core/reaction_ligands.py) applies
`reaction_ligand_links@1` after `uniprot_rhea_participants@1`. Preserve
the reaction occurrence even without an identifiable molecule. Use
`same_chebi_record` for an exact ChEBI reference. For
`same_standard_inchikey`, verify the supplied Deck's `same_as`
assertions for each record against the full anchor. A curated engagement
can cite that anchor directly. UniChem must list the precise record,
including the BindingDB monomer when used. Ambiguous anchors block the
disputed link. Preserve the relevant Deck member pins in citations.

Check site support and reproject direct ChEMBL and BindingDB activities
from their original records. Use the tested form, never the parent.
`binding_sites` retains each site's numbering. `ligand_measurements`
keeps qualifiers, endpoint types and quantities at ligand scope. Check
`site_status`, `measurement_status` and coverage independently.
`known` can describe a reaction whose compounds have no linked experiment.

A direct request or enrichment selects Rhea, PDBe-KB, ChEMBL and BindingDB.
Read any additional site sources already on the Card. The reader never
fetches a molecular Deck or infers identities from text. See the
[public example](../docs/content/user/bioactivities.md#which-reaction-participants-have-reported-sites-or-measurements)
and [controls](CHECKPOINT.md#reaction-participants-and-ligand-observations).

### Link measured ligands to sites

`ligand_site_links` uses the [tested record](CHECKPOINT.md#tested-ligands-and-independent-sites)
as its row key. Read retained ChEMBL and BindingDB measurements, validate
both sides with `core.ligand_observations` and preserve the molecular
assertion pins. Supply a ligand Deck explicitly. The getter only plans
missing identity lookups. Its enrichment flag requests PDBe-KB, ChEMBL
and BindingDB on the protein. Request RCSB entries separately.

The [ligand profile table](../docs/content/user/bioactivities.md#filter-the-ligand-profile-table)
reads the current `ligand_profiles` result. Filters operate on captured
observations. Selecting `Km` or `kinetics` cannot enable SABIO-RK,
and filtering by a ligand reference never requests a compound.
Choose the protein sources and chemical identity lookups explicitly.

### Site effect passages

`Card.add_site_effect` and `site_effects` use retained records only.
For a ChEMBL measurement, the native activity identifies its document.
The original [document identifiers](SCHEMA.md#measurement-article-identifiers)
must agree with the relationship. Use the PMID or DOI of a literature
record with `src_id=1`. A BindingDB entry must state the PMID, since a
BindingDB DOI can identify the dataset. For a change, check the cited
PMID on the original UniProt feature and reproduce its annotation
and evidence qualifiers. Keep the whole feature including alternative
substitutions. A joint selection requires the article on both records.

The [site rule](DECISIONS.md#link-a-reviewed-site-claim-to-exact-source-records-2026-12-27)
uses the same direct measurement and chemical identity checks as
`ligand_site_links`. The site is one component and label asym ID in
one verified deposit. A curator interprets the passage. The source
records establish the citation path and observation scope.

### Supplement a ligand Deck

The [incremental operation](../docs/content/user/bioactivities.md#enrich-an-existing-ligand-deck)
uses the ordinary selective ligand acquisition with the current
comparison plan. Check the returned batch keys and each native ChEMBL
`molecule_chembl_id` or CCD `chem_comp.id` against the requested IDs.
Compute missing records from the batch and verify any supplied missing
list. Report empty batches as `not_found`, incomplete batches as
`partial` and connector failures as `error`. A retrieved record can
still lack a standard InChIKey. Keep that outcome in `unanchored`.

Read the original `sources` and each supplement's outcomes in order
for the ligand report. Preserve explicit BindingDB selections from
every step when checking their UniChem support. Only a new acquisition
produces a runtime `Deck.acquisition_trace` for its result. In memory,
`Deck.acquisition_traces` carries the available earlier traces and the
new one. Save the sidecars separately. Loading a Deck starts with none.

### Select a BRENDA compound

For [BRENDA roles](../docs/content/user/bioactivities.md#check-the-chemical-identity-of-a-brenda-role),
preflight all requested IDs against the protein's accession, enzyme,
role and native bindings. Fetch each distinct compound once. Keep
`brenda=True` on protein acquisition limited to the accession query.
The default ligand Deck never issues a compound query. For an existing
Deck, a separate explicit BRENDA supplement skips already supported
records and rejects competing identities before acquisition.

Use [the native contract](sources/NATIVE_ACCESS_REFERENCE.md#brenda-compound-structures)
to distinguish a missing compound, absent structure, ambiguous structure
set, incomplete descriptors, cut and connector failure. Record a source
outcome for every request. Keep native unanchored bindings in Deck metadata.
For an accepted identity, retain the original bindings on the molecular
`same_as` assertion and cite the source on `identifiers.inchikey` and
`identifiers.inchi`. Recheck the original statement, query, structure ID,
rule and response hash on local comparison. Use the full standard key for
the [identity decision](DECISIONS.md#identify-a-brenda-role-through-its-stated-structure-2026-12-27).

### Acquire chemical records for a protein reading

[Planning](../sabueso/core/reading_ligands.py) starts from the saved
profiles and their original identifiers. The default scope uses the
selected ChEMBL forms, UniChem lookups of BindingDB monomers and
eligible CCD records. The enzyme scope uses native BRENDA and SABIO-RK
compound lookups without a PubChem fallback. Check applicable terms
before use. Planning and re-reading are local.

For a reviewed plan, send each distinct record through the existing
selective ligand Deck reader on the first eligible protein. Keep every
selected role pin in the supplement. A limit bounds the number of
provider records. Transport batches and HTTP retries are client
decisions. An unsuccessful lookup is specific to that capture.
A new selection can explicitly retry the unresolved reference.

### Select a BindingDB monomer

In `sabueso.ligand_deck`, preflight the entire `ligand_refs` selection
against the protein Card. For each distinct `bindingdb:<id>` call
`compound_by_source(31, id)` with UniChem's client pacing. Keep
`unichem=True` for additional lookups by full key on the remaining
ChEMBL, CCD and explicitly selected BRENDA and SABIO-RK records.
Only a unique projected compound that explicitly
lists the same monomer under source 31 and provides a valid standard
InChIKey can support a selected Card. The same check applies when
building the protein Card. Retain an unanchored measurement under its
original monomer ID and record acquisition failures separately.
The online client retains the first projection and reports the count
when multiple candidates arrive. Reject such results for exact selection.
Historical single-record fixtures preserve only the saved projection.

Two selected monomers may return the same complete compound. Verify
each requested monomer against its own answer. If the UCI and entire
projected compound agree, use the first result in request order for
the Card. The UniChem outcome in `deck.meta["sources"]` keeps the
shared projection and the ordered record IDs and retrieval times in
`shared_compounds`. The `found` count refers to accepted monomers.
The [TTR example](TTR_LIGANDS_20261229.md) also illustrates why the
match needs more than a shared key. A change to the record under the
same UCI raises a conflict.

For a strict `RetrievalArchive.replaying()` session the built-in
UniChem client reads monomers serially in request order, without
network pacing. A missing response cannot trigger a network request.
Recording, reuse and custom clients retain their worker and rate limits.

Preserve missing records, failed requests and unanchored results
independently. A UniChem-only Card cites its source for
`identifiers.inchikey`. Existing primary record citations remain
unchanged when the Deck also acquires a matching CCD or ChEMBL record.
See the [comparison](CHECKPOINT.md#tctim-tested-forms-and-conjugate-acids).

## Foldseek interface search

Only the public catalogue uses the shared GET transport. Read approved
interface results locally. The [access receipt](sources/NATIVE_ACCESS_REFERENCE.md#foldseek-interface-search),
[API](sources/DEVELOPMENT_API.md#foldseek-interface-search) and
[mapping](sources/NATIVE_MAPPING_CONVENTIONS.md#foldseek-interface-search)
separate the real catalogue replay from synthetic web alignment controls.

## Versioned ClinVar alleles

Use [NCBI EFetch](https://www.ncbi.nlm.nih.gov/clinvar/docs/programmatic_access/)
with `db=clinvar`, `rettype=vcv` and an explicit VCV accession and version.
The [client](../sabueso/tools/db/clinvar.py) requests one record at a time,
at least 0.4 seconds apart in this process. The public request uses no
API key. Account for other NCBI clients sharing the same address.
`get_variant_record` retains the UTF-8 XML and the allele reading. The
limit is 2 MiB per document. The fixture client reads lossless gzip.
A record version applies to that accession. Gene summaries have their
own coverage and release.

The [reader](../sabueso/mappings/clinvar_vcv.py) requires one current,
classified human record with a single allele and matching accession,
version and Variation ID. The Card request accepts 1 to 20 distinct
accessions with a UniProt variant reference to this protein. A failed
record invalidates this request. Read the [human TIM example](../docs/content/user/bioactivities.md#which-canonical-position-corresponds-to-the-reported-variant)
for coordinate admission and observation scope. Use `clinvar_records`
explicitly on creation or enrichment. Refresh to change the selection.
`card.prune(clinvar_records=True)` removes the entire VCV request locally.

## SABIO-RK kinetic laws

Review the [HITS terms](https://sabiork.h-its.org/ui/terms) before use.
The [client](../sabueso/tools/db/sabio_rk.py) uses the
[JSON export](https://sabiork.h-its.org/openapi/export-api.json) with
one literal `UniprotID`, ten rows per page and at most ten pages.
The client paces online requests at one per second in this process.
The provider's allowance applies across clients at the same IP.
The 4 MiB budget applies per page. Check the media type, schema,
stable totals, page numbers, cardinality, unique entry IDs and explicit
membership. A malformed or missing page invalidates the read. A deliberate
cut retains the first 100 entries and marks coverage partial. Record each
page's original hash and retrieval time. Schema version identifies the
wire format. The source gives no dataset release.

### Select a SABIO-RK compound

Use [the compound endpoint](sources/NATIVE_ACCESS_REFERENCE.md#sabio-rk-compounds)
only for explicitly selected IDs. The public reader returns the original
record and its SHA-256. It follows no links. The ligand Deck first verifies
every requested ID against the retained protein entries. Exclude catalysts,
placeholders and unsupported roles. Supplements take just the selected
IDs from this provider and skip verified members.

The [identity mapping](../sabueso/mappings/sabio_compounds.py) requires
a single full standard InChI. Reject competing descriptors or an invalid
key. When the key list is empty and `pubchem=True`, check a single
`pubchem_compound` link by CID through the PubChem property reader.
Require one response row for this exact CID, character-for-character
agreement of the complete standard InChI and a standard InChIKey.
Only the numeric CID leaves the client. Do not search by name or send a
structure. Competing links, a different form, missing data and request
errors have distinct outcomes. An unresolved molecule keeps its native
protein observations. Only a hash and reason enter unanchored metadata.

For an admitted compound retain the native record with its InChI
assertion. Verify both descriptor assertions for a native link or all
three for a cited link, including their IDs, subjects and derivation
inputs, before using it again. Keep restricted source records and
archives under the [HITS terms](https://sabiork.h-its.org/ui/terms).

### Preserve the experimental context

The [mapping](../sabueso/mappings/sabio_rk.py) keeps one full native
experiment per assertion. Aggregate expressions and individual components
are independent descriptions. Never add up both. A sole component and
its matching stoichiometric expression yield `single_accession`.
Multiple distinct component IDs yield `mixed_complex`. A conflicting
or unrecognized aggregate for an otherwise sole accession leaves
composition `unresolved`. Preserve the variant label and specification
in all cases. A single accession can still describe a modified construct.

Only the explicit [unit vocabulary](../sabueso/core/quantities.py)
feeds PyUnitWizard. Keep raw and source-normalized data in the original
row. A numeric result lacking a recognized unit has `unit_unresolved`
status. A parameter with no numbers has `unquantified` status.
These states concern a parameter independently of entry coverage.
The full source row retains ancillary conditions, external cross-references
and supporting publication details. See [replay](CHECKPOINT.md#tctim-ligands-and-activity).

## Q-BioLiP assembly sites

The [client](../sabueso/tools/db/q_biolip.py) posts one literal PDB
or base UniProt identifier with `relevance=2` to the public
[search](https://yanglab.qd.sdu.edu.cn/Q-BioLiP/Search/). It accepts
only the expected relative CSV path. It reads the JSON array as data
without executing JavaScript. Both requests use the shared transport
and a 16 MiB limit each. Replay requires the search and its export.
The fixture client takes matching uppercase `<ID>.html` and `<ID>.csv`.
A search result declares no release. Keep both byte hashes and bind
the paired records and query in the response hash.

The [mapping](../sabueso/mappings/q_biolip.py) checks the declared
count, 18-column export, native order, unique IDs, query scope and
shared row values. HTML displays `QBL` before the numeric ID and
may abbreviate several accessions. The export uses `BL` and lists all
accessions. It omits the PDB locator supplied by the page. Peptide
sequences appear in the displayed filename only. Retain both rows.
The [format notes](https://yanglab.qd.sdu.edu.cn/Q-BioLiP/Download/readme.txt)
and live exports differ for protein-only rows. A placeholder such
as `BS01` in 1TCD supplies no site when interaction is negative.
Use the actual search export header and flags. A provider error page,
a stale CSV or an unknown encoding fails the read.

Each interaction records the unfiltered row index and both residue
axes. An omitted locator stays unassigned. Preserve author chain
tokens, insertions and relevance even when negative. The native
affinity columns remain source text. Expose their contributing
databases without deriving a measurement or action. A protein Card
keeps only interactions for its sole accession, with support in
`annotations.q_biolip_sites`. The source result retains every
interaction. Multi-accession rows yield partial Card coverage with
unassigned record IDs in the enrichment report. See [native checks](CHECKPOINT.md#tctim-ligands-and-activity).

## ROAD nonredundant sites

The [source reader](../sabueso/tools/db/road.py) reads a 14,519,515-byte
[versioned CSV](https://github.com/WeiVen-Tee/ROAD-database/tree/7b22ebc2abc6b7cf2fbeea1a1a17f1178deca9d8/ROAD_DATA).
The acquisition budget is 16 MiB. Check the SHA-256 before using a
cached index. Ordinary reads cache the verified release in process.
Archive reads use their own transport. A supplied path is rechecked
on every call. No accession is sent to the table host.

The query selects literal `uniprot_ac` values. Do not strip isoforms
or select by name. Row indices start at zero after the header. A future
release needs review of the original bytes, schema, row count and site
definitions. Do not mix the nonredundant table with the full inventory.
The [mapping](../sabueso/mappings/road.py) preserves compound and
residue tokens, including generated chain suffixes, negative author
positions and insertion codes. `min_dist` compares binding and functional
residues. `site_category` is the provider's label. The getter returns
the published cutoffs as quantities separately from row data.

## Native chemical recognition

For [an existing capture](../docs/content/user/decks.md#recognize-copies-from-a-captured-compound),
index only isomeric PubChem representations supported by their own
statements and a verified CID-to-InChIKey link. Retain all matching pins.
No additional record is acquired for that comparison. The direct getter
can request a PubChem structure match or read the supplied CID. An
explicit `pdb.ligand:` assignment asks the CCD for that component and
uses its own identity statement, independently of a PubChem lookup.
See the [recognition decision](DECISIONS.md#recognize-native-copies-at-the-available-source-coverage-2026-12-14).

## Linked chemical records

The [direct getter](../docs/content/user/direct_properties.md#linked-chemical-records)
uses `unichem_record_identity@1` for properties declared with a linked source
in the census. Start from the PubChem or explicitly assigned CCD record for the selected
molecule. Read its supported standard InChIKey and ask UniChem once per
key. Check the returned key and the recorded compound count before using
any link. Preserve multiple identifiers as ambiguous and distinguish a
missing link from a failed request.

Fetch the single linked identifier from the requested source. Check the
returned identifier and the target's own standard InChIKey. A secondary
ChEBI identifier requires both an explicit primary redirect and membership
in that primary entry's secondary IDs. A missing target, a disagreement or
an archive gap affects only fields that depend on that lookup. Cache the
target Card within the query and apply the same property reader used by
captured Cards. A ChEMBL request leaves the existing PubChem descriptor
columns unchanged.

The answer's citations refer to the target Card pin. The binding retains
the original record and pin, with a separate `chemical_link` containing the
rule, key, anchor assertion IDs, requested source and available UniChem
and target envelopes. ChEBI role assignments require outgoing relations.
An omitted category stays unknown and a non-Boolean category is invalid.
These checks affect new reads. Previously saved statements remain unchanged.
[Source selection, identity and replay regressions](../tests/core/test_direct_chemical_links_offline.py)

## Exact PDB revisions

The [RCSB mirror of the wwPDB versioned archive](https://www.wwpdb.org/ftp/pdb-versioned-ftp-site)
offers coordinate-free PDBML files under `pdb_versioned/data/entries/`.
The public calls use the common transport, including `RetrievalArchive`.
Built-in and injected clients implement `fetch_entry_versions(pdb_id)`
for the directory and `fetch_entry_version(pdb_id, pdb_revision)` for
one file. Each returns `(original_bytes, retrieved_at)`. An unknown
retrieval time can be `None`. Built-in acquisition records describe
receipt of those bytes. The public reader independently checks the
content from every client before returning a verified version.

The directory limit is 256 KiB. Verify the heading and read only
canonical `xyz-no-atom` filenames for the requested accession. Preserve
the HTML under `record` and expose numerically ordered `versions`.
An unsupported directory format raises `ConnectorError`. Exact reads
construct the URL from the validated accession and revision, without
reading the directory or following links from it.

Bound each header to 8 MiB compressed and 64 MiB expanded. Check the
datablock, entry ID and final model revision. Require unique positive
model ordinals, increasing revision pairs and nondecreasing dates.
Retain all categories under `record`. The `history` projection uses
the [native content type](https://mmcif.wwpdb.org/dictionaries/mmcif_pdbx_v50.dic/Items/_pdbx_audit_revision_history.data_content_type.html)
and ordinal to select and order model rows. Preserve the distinction
between the original gzip `sha256` and `xml_sha256`. Optional
`expected_sha256` checks the original before expansion.

Fixtures use `rcsb_versions/pdb_00004hhb.html` for a directory and
`rcsb_versions/pdb_00004hhb_xyz-no-atom_v1-2.xml.gz` for a header,
for example. Tests supply synthetic directories and three
[original archived headers](../temp_data/NOTICE.md). Missing local
files are unavailable, missing replay keys are unqueried and HTTP 404
reports absence of that specific resource. Other failures and invalid
content remain errors. See the [offline comparison](../examples/user_journeys/pdb_history.py).

### PDB revision by date

`rcsb.get_entry_as_of` returns a derived report under
`pdb_revision_as_of@1`. It reads the highest numerically listed header
or an explicit `history_revision` without directory discovery. Reject a
listing that names a revision missing from the header. Select by the
[release day of the revision](https://mmcif.wwpdb.org/dictionaries/mmcif_pdbx_v50.dic/Items/_pdbx_audit_revision_history.revision_date.html)
in the verified model history. Use the greatest eligible model ordinal,
including updates on the requested day. Keep both the selected row and
its successor, if present. The `basis` preserves the directory and header
references, retrieval times, hashes and model history separately from
the requested entry.

| Coverage | Meaning within the chosen audit |
| --- | --- |
| `before_history` | No model row qualifies. The first row is `next_revision`. |
| `on_revision_date` | The selected release falls on the requested day. |
| `between_revisions` | The selected day precedes the cutoff and the following release bounds it. |
| `last_recorded` | The cutoff is later than the final row. Later changes are unknown. |

The file status is `not_applicable` before the first release and
`not_requested` for selection alone. With `include_entry=True`, reuse
the audit header if it is the selected version. Otherwise request only
the exact revision and verify its full model history against the matching
prefix of the audit. Only `verified` supplies an `entry`. A missing
selected file gives `not_found` for a source 404 or `unavailable` for a
missing fixture. Other connector errors still raise. After a selection
the exception carries `revision_selection` with `not_queried` for a
replay miss or offline refusal and `failed` for a bad response or
conflicting history. Failures during discovery or audit reading
propagate before selection. [User example](../docs/content/user/storage.md#which-pdb-revision-was-recorded-by-a-given-date)

### Comparing PDB reference segments

`rcsb.compare_annotation` uses `pdb_reference_segments_comparison@1`
for one PDB entry and an exact base UniProt accession. Use one verified
model audit for both days, with the same directory, prefix and file
checks as the [day query](#pdb-revision-by-date). A shared selected
revision reuses its acquisition outcome, including a 404. Each side
retains its own date, coverage, file status, entry, value and statements.
The call never requests UniProt, coordinates or a current entry.

Within each header, follow the native
[reference and alignment keys](sources/NATIVE_MAPPING_CONVENTIONS.md#pdb-reference-segments).
Only two `known` readings within the audit yield a Boolean
`value_changed`. For `before_history` or `last_recorded`, return
`None` with `reason="date_outside_history"`. For other unsupported
comparisons use `"two_known_values_required"`. A missing file yields
`unknown`, an absent matching reference yields `not_stated`, and
incomplete alignment support yields `incomplete`. The original statements
remain accessible even when a partial value cannot be compared.
Replay gaps and malformed joins raise connector errors.
[Example](../docs/content/user/storage.md#comparing-pdb-reference-segments-between-two-days)

## UniProtKB entry by release date

`uniprot.get_entry_versions` reads one [UniSave index](https://rest.uniprot.org/unisave/P52270?format=json)
through the bounded transport and archive. The fixture client reads
`unisave/<accession>.json`. An injected `fetch_entry_versions(identifier)`
returns the original JSON bytes in `record` and may supply `retrieved_at`,
`response_release` and an integer `total`. Preserve the JSON rows in native
order, their zero-based `record_index` in each normalized row, and the
SHA-256 of the original bytes. Index `version` is the serving release
if reported. Entry and sequence versions are independent.

Require one primary accession, a single response of at most 8 MiB,
consecutive entry versions from 1, nondecreasing sequence versions and
ordered, disjoint first and last release spans. Reject pagination,
duplicate keys, missing rows within the range and conflicting counts.
When the service omits `X-Total-Results`, `reported_total` remains unknown.
Continuity is verifiable only through the highest returned version.
Keep replacement information on the original row without traversing it.

`uniprot.get_entry_as_of` derives a report under `unisave_entry_as_of@1`
from the last eligible `firstReleaseDate`, inclusive. Use the
[PDB date report](#pdb-revision-by-date) coverage and file statuses, plus
`within_release_span` for days after the first release through the same
version's `lastReleaseDate`. Between releases the result identifies the
preceding version. Beyond the final span it only identifies the last
recorded version. The index URL, retrieval, hash and count stay in
`basis.index`. Preserve the next row where present.

With `include_entry=True`, check the selected
[exact file](#exact-uniprotkb-entry-versions) against the row's accession,
entry version and date, sequence version, entry name and review status.
Reject a sequence date later than the entry date. The index alone
supplies no sequence. Unsupported older text can still be investigated
with `include_entry=False`. [User example](../docs/content/user/storage.md#which-uniprotkb-entry-was-recorded-by-a-given-date)

### Comparing UniSave annotations

`uniprot.compare_annotation` uses one index for both days and reads
each distinct selected version once. Two days selecting one revision
share the acquisition outcome, including a missing file. Their returned
data are independent copies. Each side contains the full day report
and adds `status`, `value` and `source_assertions`.

Under `unisave_annotation_comparison@1`, `canonical_sequence` compares
the verified letters and `pdb_chains` compares the literal chain field
on DR PDB lines matching one classic accession. Preserve every matching
statement, its original line, one-based line number and exact entry
identity. Repeated equal values agree. Distinct alternatives, including
a known value alongside a placeholder, are `ambiguous`. No matching
lines or only blank, `-` or `?` fields give `not_stated`. An unavailable
entry leaves the annotation `unknown`. A change in another field or in
the supporting version alone cannot change the selected value.

Return a Boolean `value_changed` only for two known values within index
coverage. Otherwise return `None`, with `reason="date_outside_history"`
for `before_history` or `last_recorded`, and `"two_known_values_required"`
for missing or ambiguous support within the history. The final recorded
entry remains inspectable even when a later cutoff cannot establish its
continued validity. The same integrity errors and replay failures as in
the day query propagate. [Example](../docs/content/user/storage.md#comparing-a-uniprot-annotation-between-two-days)

### Comparing both ends of a reference

`sabueso.tools.history.compare_reference` runs the UniSave `pdb_chains`
and PDB `reference_segments` comparisons with the same two cutoffs.
`uniprot_pdb_reference_history@1` retains each native report under
`uniprot` or `pdb` and collects requests once under `acquisition_trace`.
Each source compares its own values. The pair carries no joint verdict
on ranges, identity or coordinate changes.

If the history itself is missing, that source's `before`, `after` and
`value_changed` are `None`. The reason is `history_not_found` for a
missing provider resource or `history_unavailable` for a missing fixture.
A missing selected file retains its revision in the native report.
Transport failures, integrity errors and strict replay misses still raise.
[Offline example](../examples/user_journeys/pdb_history.py)

## Exact UniProtKB entry versions

Use [UniSave](https://www.uniprot.org/help/entry_history) for an explicit
base accession and entry version. The two UniProt clients implement
`fetch_entry_version(identifier, entry_version)`. Online reads use the
common transport and `RetrievalArchive` with an 8 MiB response limit.
The URL includes the requested number. The fixture client reads
`unisave/<accession>.v<number>.txt` under its directory. Injected clients
return `record` (the exact text) and `retrieved_at` (unknown if absent).
Provided source, kind, query, URL, hash and version declarations must
agree. A missing fixture is unavailable. A provider 404 is a missing
record. Unsupported text or a mismatched reply fails verification.

Require one terminated modern flat file. Check the primary AC, the
sequence and entry DT declarations, both length fields and the SQ
CRC64. Keep the original UTF-8 bytes through the text and SHA-256.
`response_release` is the serving endpoint's header. The record states
its own revisions and dates. Only the explicit entry is queried.
Preserve the raw PDB lines and literal chain ranges with their line
numbers. Other annotations remain available as native lines. The
sequence mapping verifies the envelope before emitting a standalone
statement. It never builds a partial Card or triggers enrichment.

The [offline example](../examples/user_journeys/uniprot_history.py)
checks one version against the corresponding saved assertion. An
unknown recorded version cannot select a historical entry. Never use
the sequence version, a retrieval time or a nearby local save in its place.

## Existing models and sequence search

[Forgejo #170](https://git.uibcdf.org/MolI/sabueso/issues/170) uses
`swissmodel_repository_bundle@1`. Supply a complete `get_metadata`
envelope and the zero-based index in its unfiltered structure array.
Only a SWISSMODEL occurrence with the repository link for that accession,
range and template may initiate a file request. The original row in
`structure` preserves creation date, per-chain segments, ligand assertions,
oligomer and raw score dictionaries. Missing, null and numeric values
remain distinct. The catalogue assertion binds row and full response hashes.
The ModelCIF assertion captures file declarations separately. Check the
target accession, declared checksum and target alignment when supplied,
template PDB code and polymer chain labels. Native intervals describe the
catalogue. MolSysMT interprets coordinates. The download URL and entry ID
can persist across file changes. Only the original SHA-256 pins those bytes.

The injected method `modelcif(url, *, max_encoded_bytes)` returns
`content` as original bytes with `retrieved_at` and optional `last_modified`.
The fixture client uses `swissmodel/modelcif__<hex SHA-256 of URL>.cif`.
Default encoded and decoded limits are each 64 MiB. Preserve the original
bytes, including gzip, and expose a matching temporary suffix. The
`retrievals` manifest covers the file call. Keep the original catalogue
envelope separately. A missing link, empty catalogue, failed acquisition
and changed pin have distinct error paths.

[Forgejo #171](https://git.uibcdf.org/MolI/sabueso/issues/171) adds
`rcsb_protein_sequence_hits@1` alongside the established entry and
Card-linked assembly readers. The [Search API](https://search.rcsb.org/index.html)
uses a sequence terminal, experimental polymer entities, verbose results
and explicit pagination. The query records the uppercase sequence digest,
input namespace, filters and bounds. Built-in searches require explicit
`allow_remote=True` outside strict replay, including when recording or
reusing an archive. A supplied `search_sequence(query)` method receives a
digest and page settings only. Return a dictionary with `record` and
`retrieved_at`. Optionally echo `query` for a checked page binding.
`FixtureRCSBClient` reads `rcsb_search/<hash>.json` using the lowercase
hex SHA-256 of the canonical JSON page query. A provider page may itself
contain sequence fragments. Protect retained responses accordingly.

Read `status`, `complete` and `reason` before using the ordered `hits`.
Completion refers to the reported total for that request. A short page,
repeated identifier, changed total, caller limit or later failure cannot
establish complete coverage. The search assertion preserves the exact
native row and page locator. Each node keeps its scores and literal
`match_context` list. Do not infer a unit, endpoint convention, coverage
or identity from a normalized relevance score. Preserve self hits.
`rcsb_template_assemblies@1` reads each chosen PDB entity using the entry
and coordinate-free header. Its `entity_copies` applies only to that
entity. Unresolved membership keeps counts unknown. Original operators,
ligands, construct statements and other assembly members remain available.
No target Card mutation, template ranking, placement or modeling job occurs.
See [public examples](../docs/content/user/structures.md#find-pdb-polymer-entities-by-sequence).

## RefSeq structural references

Call `card.refseq_structure_references()` explicitly. The Card ID,
field and original NCBI assertion must agree on one accession.version.
The report identifies that Card and its supporting assertion. Pass
`mmdb_client`, `uniprot_client` and `alphafold_client` to substitute
clients for the three providers.

- `mmdb.get_structure_links(identifier)` uses ELink with
  `dbfrom=protein`, `db=structure`, `linkname=protein_structure` and
  `idtype=acc`. Require an exact echoed version. An empty set with the
  correct echo is a checked empty answer. Exclude related-structure
  links. At 10,000 UIDs treat coverage as potentially truncated.
- `mmdb.get_summaries(identifiers)` matches ESummary by UID in both
  the index and the record. Resolve at most the first 100 in ELink
  order and retain all returned UIDs. An incomplete or mismatched
  summary set leaves the original links visible with partial status.
  Preserve the SHA-256 of each native JSON response. The E-utility
  format revision is independent of a PDB entry revision.
- `uniprot.get_refseq_links(identifier)` queries
  `xref:refseq-<accession.version>` with the accession, RefSeq and
  AlphaFold DB projections. Keep the release and declared result total.
  Check the literal version against each native RefSeq row. An unknown
  or truncated total prevents unique selection. Preserve all alternatives.
- For a single unscoped target, use
  `alphafold.get_prediction_candidates(..., include_complexes=True)`.
  Retain the API model IDs, versions, occurrences and original statements.
  Foreign, conflicting or unversioned results stay in `unresolved_models`.
  `model_status=not_queried` leaves prediction availability open, even when
  a complete cross-reference search returned no links.

The [offline cases](../tests/core/test_refseq_structures_offline.py)
cover missing inputs, empty answers, mismatches, ambiguity, partial
results, independent failures and exact replay. Reopen the pinned input
from `KnowledgeStore` and replay the report's `retrievals` manifest.
Rebuilding a Card under a different archive mode can change its
recorded quality and therefore its snapshot. Runtime acquisition IDs
are specific to the invocation.

## PDB model transport for native queries

The online RCSB client uses the Sabueso HTTP transport and the same BinaryCIF
URL for `fetch_model` and `fetch_coordinate_reference`. The latter keeps
its smaller 2 MiB compressed limit, including on replay. A direct molecular
lookup needs the model to establish its molecule order. A PDB Deck can
still provide the captured Cards and Tile when its optional model is
unavailable. The current session retains either the reference bytes or a
failure status. These belong outside stored snapshots. MolSysMT interprets
the coordinates locally.

When a query requests positional annotations, the direct and captured routes
share the construct checks below. Compare the reference, alignment and
difference declarations in the header with the original model. Preserve
the native selection and fragment axes. Return a specific absence reason
only inside verified bounds. [Regression tests](../tests/core/test_molecular_system_query_journey_offline.py)

## Deposited construct correspondence

Use [`Card.compare_constructs`](../docs/content/user/structures.md#compare-a-deposited-construct-with-a-protein-card)
with a captured PDB Tile. The local rule
`deposited_construct_correspondence@1` preserves the Card and Tile pins,
the source revision, the GraphQL record digest, the PDBML file hash and
the original difference statements. It reads no network source. A report
can be reproduced from the two saved objects, the detached RefSeq report
when applicable, and the same optional coordinate inputs.

- For UniProt, require the Card's supported PDB link and the exact
  accession on the deposited entity. For RefSeq, bind both MMDB assertions
  to the original accession.version and that Card pin. Require the native
  taxon and an exact ordered locus among the source gene names. Keep the
  historical UniProt identifier on the declaration only.
- Require one unambiguous author and label correspondence and the same
  construct letters in both entry representations. Check any stated
  UniProt sequence version. The rule `deposited_reference_interval@1`
  reads the start from `struct_ref.pdbx_align_begin` and computes the
  inclusive end from the deposited letters. Check bounds and exact
  agreement with that slice of the Card. Retain the length and SHA-256
  of the whitespace-free letters separately from the full Card sequence.
  A matching slice alone establishes neither identity nor a historical version.
- A partial reference requires a UniProt Card, one alignment for that
  chain with both reference endpoints equal to the interval bounds, and
  RCSB regions matching the checked segments exactly. Missing span support
  leaves the mapping unresolved. Contradictory letters or bounds give a
  conflict. RefSeq still requires all reference letters from position one.
- Check the scope and order of each `struct_ref_seq` span. Remove only
  explicitly declared gaps from the corresponding axes. Check each
  paired difference against both original letters and the per-chain
  `struct_ref_seq_dif` record. Leave unexplained lengths, ambiguous spans,
  unsupported residues and competing assignments without a map. The
  original `canonical_position` fields stay empty. An explicit insertion
  flanking the outermost span remains construct-only, separately from
  expression tags. It cannot bridge a gap between spans. GraphQL spans
  remain visible even when they disagree with these segments.
- The overall `status` describes chain correspondence. Check each
  `chains` row for its own outcome and support. `assembly_status` describes
  the declarations. Each occurrence indexes its chain if applicable.
  An incomplete target count reports only the number verified so far.
  A transformed instance requires generation. No admission or ranking
  decisions occur here.
- `scheme` reads declared residue observations. Optional `coordinates`
  checks the complete single-model native system against the local
  BinaryCIF, including version, atom sites and positions. After that
  check, bind each native group by label, entity, author, residue and
  construct position. Require the observed positions to agree with the
  scheme. A coordinate conflict leaves the original declaration available.

## HTTP response lifetime (#151)

The shared transport closes transient `HTTPError` responses that it discards
before retry waiting. If retry observation or waiting fails, no discarded
response remains open. A final raw transport error keeps its native identity
and readable body: the direct caller owns that response and closes it after use.
An archive reads and closes the original error before constructing its separate
buffered error; the original also closes when reading or recording fails.
Archive recording/replay/reuse do not transfer a live network handle to storage.

A source client that translates an HTTP error to a Sabueso error, or consumes it
as a source-specific empty/invalid result, closes that response itself. Code,
message, headers, status classification and exception causes remain available;
the cause is not an open response-body reader after translation. KLIFS, MobiDB
and PubChem finish their native error-body parsing before closure. In particular,
a malformed body does not become a source-stated absence and PubChem retains its
native structure-fault message. Successful response context managers retain their
existing ownership. The release helper also closes HTTP errors consumed by
absent-version preflight or discarded during public-poststate polling; explicit
404 acceptance and fail-closed publication checks are unchanged. No registry
query, publication or credential access is performed by the offline regression.
No warning suppression or new HTTP retry policy is involved.

The [lifetime regression receipt](evidence/http_lifetime_151_20261022.json) records
network-free response ownership tests, source/installed qualification and limits.
Final native CI evidence is retained in [#151](https://github.com/uibcdf/sabueso/issues/151).
This development correction does not change the published 0.14.0 package.

## JSON response budgets

JSON requests default to 64 MiB per response body. Use
`_http.urlopen(..., expect_json=True)` for the common JSON validation and
retry policy. Use `bounded_json=True` alone when the client owns that policy.
The limit includes the final HTTP error body and applies in
direct access, archive recording, reuse and replay. The transport checks a
known HTTP body length or reads at most the budget plus one byte before
JSON decoding. Archive reads check stored size before loading and bound
decompression before checking the full response hash. The budget covers
body bytes. JSON parsing and concurrent requests have their own memory costs.

A budget refusal raises `ResponseTooLargeError` with the HTTP status and
the effective byte limit. The acquisition trace records a failed request
and the limit. This remains a failure when the refused body had a 404
status. It produces no partial record, retrieval reference or response
hash. The refusal does not trigger an unreadable-JSON retry. Complete
responses retain normal status classification and archive identity.
An ordered replay advances past a pinned record after its read succeeds.
The reader recomputes the format-1 reference over the method, URL,
request digest, HTTP status, retained headers, retrieval time and response
digest. Reuse verifies the timestamp before deciding freshness. Planned
replay checks the request against its record. Source attribution and storage
size stay outside the original reference. Body length and digest are
checked independently. See [the integrity cases](../tests/core/test_retrieval_integrity_offline.py).

For a deliberate exception, wrap the source lookup in
`sabueso.tools.db._http.json_response_budget(max_bytes)` with a positive
finite byte count. The setting reaches source requests created by `gather`
and expires on leaving the context. Raw response routes and the streaming
release downloader keep their own contracts. [Sabueso #130](https://git.uibcdf.org/MolI/sabueso/issues/130)

## One module per source

An active source accessed directly has a `sabueso.tools.db.<source>` module, public `get_*` functions
and a mapping in `sabueso.mappings.<source>`. It is declared `in_use` in the
registry, including access, applicable data terms, acquisition requirements and
scientific scope. `in_use` means Sabueso reads it directly or through stated
cross-references; it does not establish live health, card contribution or release.

### Public exploration of a source result (planned)

Each database or online service should be usable directly from Python. Offer
both focused functions for specific data and a public object through which a
caller can explore all information accessible for a named resource or query
result. Sabueso owns the source-specific parser and the navigation of that
result. Use existing format libraries and the common transport where suitable.
The current public getters return native records in a provenance envelope.
Keep those calls compatible while adding the richer interface. [Original public source-access decision, Sabueso #60](https://git.uibcdf.org/MolI/sabueso/issues/60)

The RCSB implementation reads the GraphQL record, the coordinate-free PDBML
header and, with `scope="all"`, the core entry resources enumerated by the
entry's REST directory. Native records remain inspectable. The entry revision
is checked before merging the deposited inventory. UniProt supports
`explore_entry()`, `get_canonical_sequence()` and `explore_search()`.
Its online search reader follows bounded continuations within the same
query, preserves each page and reports the received and reported counts.
If a continuation fails, the earlier pages remain available with partial
coverage. [RCSB REST directory](https://data.rcsb.org/redoc/index.html)

A caller could read the deposited entities of `1TCD` directly or select
entity 2 and its instances from the proposed RCSB entry object.

```python
from sabueso.tools.db import rcsb

entities = rcsb.get_deposited_entities("1TCD")
entry = rcsb.explore_entry("1TCD", scope="all")
sections = entry.sections()
water = entry.section("entities").by_id("2")
chains = water.instances
entities_from_entry = rcsb.get_deposited_entities(entry)
```

The focused call requests the sections needed for its answer. On an existing
result the same getter reads the capture offline. Both return the same native
IDs, values, qualifiers and source locations at equal input revisions. The
explorable result additionally exposes its section hierarchy, repeated records
in order, original envelopes and native fields, including fields for which
Sabueso has no Card or Tile mapping. For RCSB, navigate from the entry to a
deposited entity and its chain instances, or directly to the experiment or
citations. Each value can be traced back to its native record, row or field.

Define the scope of a complete read per resource. For a service query,
retain its parameters and any result identifier the service issues. Enumerate
the source's sections, subresources and continuation pages for that entry
or exact query.
A request for all sections follows those parts and reports what was acquired,
empty, unavailable, truncated or still outside the adapter's coverage. Claim
completeness only when enumeration and acquisition finish. A new native field
survives through the original record even before it gains a named accessor.
Retain references to independently identified resources and let callers open
them explicitly. Expose references to associated files. When a source
metadata file is part of the requested resource, acquire it or report the gap.
For a PDB model, the source result exposes the file reference and declared
scope. MolSysMT handles coordinate acquisition and interpretation.
When an eligible deposited Deck is built, Sabueso can retain the BinaryCIF
acquired by MolSysMT for later correspondence checks. The optional reference
and its acquisition receipt serve the live Deck query. See the
[molecular correspondence contract](MOLECULAR_QUERY_API_DRAFT.md#linking-a-card-to-a-molecule).

Test a focused read against the same section of a full read, offline
navigation without further calls, a field unused by any mapping, and a
partial response. For the first full RCSB release compare the accessible
sections against the provider's documented entry resources and account for
each one in the result. Use UniProt next to exercise an entry with sequence,
features and cross-references, and a query with multiple hits. Exercise
multipage completion and a missing continuation on a paginated service.
Document the focused functions, explorable resources and verified coverage
per source in the [development API catalogue](sources/DEVELOPMENT_API.md).
The first RCSB consumer is the
[PDB Tile and Deck](pending_proposals/card_deck_tile_transition.md#1-open-a-pdb-tile-in-python).
Qualify each later source against its own native hierarchy and coverage.

### Shared source terms

The packaged terms export has one canonical registry resource per
`SourceAssertion.source.name`. A second resource using that same scientific source
name declares `terms.shared_with: <owner resource id>` and the same complete terms
record. The owner declares the name directly; chains, cycles, different policy
records and undeclared duplicates are refused by both the registry gate and export.
The result is independent of registry row order (#136).

UniRef shares the `uniprot` resource's terms for the scientific source `UniProt`.
The shared attribution names the UniProt Consortium; it does not imply that a
UniProtKB-only build acquired UniRef. The canonical review date belongs to the
owner's recorded terms. Source identities, source assertion support and historical
saved terms reports are not relabeled or rewritten.

Survey the provider's documented batch, per-record and release routes before
designing a client. Respect required keys/agreements and response/throttling
semantics. A reachable website, current software version or article licence does
not qualify arbitrary responses or identify scientific record revisions.

## Client protocol

Online, fixture and supplied-snapshot implementations share the source's explicit
method/query contract. Native responses validate against the requested source,
record and scope; parsing is separate from acquisition. Preserve original
response identity, fields, literal blanks, occurrences, unknowns and conflicts.
Validate the received scope before selecting: malformed later rows cannot silently
become absence or an apparently complete selected record.

- `record` preserves source content; normalized knowledge belongs in mappings.
- `query` states the exact normalized request; supplied declarations remain
  distinguishable from a provider's native echo.
- `retrieved_at` states an original observed or declared acquisition time. Local
  read time, HTTP modification time and procedural dates have separate bases.
- `version` retains the qualified native record/release revision or `None` when
  unstated. Service, code and route versions are not interchangeable with it.
- Received cuts, limits and totals keep their own declared scope. Retaining all
  bytes is not proof of database completeness.

Source-stated empty/not-listed responses differ from unasked, unavailable,
unauthorized, malformed and failed acquisition. Use the existing connector and
not-found errors; card enrichment isolates per-source/per-request outcomes.
Do not bypass access gates or infer permission from availability.

A declared enricher whose required upstream input is missing or ambiguous raises
`RequestPrerequisiteMissing` before constructing or calling its client. The runner
records `not_queried` and its prerequisite explanation. gnomAD and Open Targets
require an upstream Ensembl gene cross-reference (#141/#142); missing gene identity
creates no source operation or data-resource credit. This does not change an
actually queried Open Targets target that omits the caller protein. The
built-in gates for DISEASES (Ensembl protein), ClinVar (NCBI Gene), SKEMPI and
SAbDab (PDB), MedGen (usable concept id), and MONDO disease identity (a named
disease with a queryable identity) now use the same prerequisite boundary (#143;
[qualification](archive/source_prerequisites.md)). Generic legacy
`NothingToAsk` compatibility remains; historical saved classifications are never
rewritten during reads. GTEx requires pext tissue
keys and one unambiguous GTEx release label in the upstream record; missing inputs
are not GTEx absence (#135). Development GTEx observation records the dataset
label as a request parameter and native revision as unknown; returned row counts
and a single response do not establish whole-dataset coverage (#108).

The built-in online OMA, UniRef, gnomAD and GTEx routes validate the native
containers they consume (#137). An omitted required envelope or list, wrong JSON
container or unanswered gnomAD consequence alias is a connector failure, never an
empty scientific result. A GraphQL error with a partial record is a failure; the
existing explicit not-found error form and well-formed empty/null answers retain
their own semantics. These checks do not qualify every nested native field or add
source-operation observation to every route. The separate development GTEx slice
observes existing tissue access; development UniRef observes existing cluster/member
pages with their individual release and limit bases. Development OMA observes
xrefs/protein/ortholog operations separately from UniProt entry-name resolution;
development gnomAD observes variant/transcript/consequence/pext GraphQL scope,
query labels versus unknown native releases, and partial alias batches. Missing
local consequence inputs are unavailable. Both gnomAD enrichers stop as unqueried
when the entry states no Ensembl gene, before constructing a client (#141).
Derived operation coverage remains open. Original response bytes, source identity
and card schemas stay fixed. [gnomAD scope](pending_proposals/gnomad_observation.md).

Development [comparative bibliography](pending_proposals/comparative_bibliography.md)
adds offline gnomAD/GTEx resource descriptions and scoped upstream pext method
references. `method_description` is credited for completed pext access or valid
stored pext support under `pext_reference_scope@1`; it never claims upstream method
execution, a native revision or row-study membership. Missing/failed access has no
completed credit. Native entry references remain unknown/unqueried, and original
saved records are not supplemented during reading. No scientific payload/schema
or source request changes accompany the bibliography.

Online UniRef members use `uniref_member_pagination@1`: at most 100 logical pages,
including empty pages, and no repeated exact request URL. Exhaustion or a cycle
raises `ConnectorError`; completed pages remain observable without partial card
assertions. The existing 5,000-row ceiling remains successful explicit truncation.
Retries are bounded separately by shared transport policy; this is not a strict
elapsed-time guarantee. [Policy and verification](archive/uniref_pagination.md).

### Supplied originals

`load_source_snapshot` parses explicit supported formats and preserves original
compressed-byte identity, caller binding/terms/time and the local read receipt.
It does not authenticate the caller, prove source access, grant reuse rights or
admit knowledge into cards. Source-specific snapshot clients additionally validate
their native record shape and source/query/identity. Shared bound clients reject
foreign source/kind/query/revision declarations before file I/O.

Raw JSON duplicate keys/nonfinite values, malformed tables and mismatched supplied
digests fail. Hash equality is integrity, not authenticity or a scientific revision.
No source links, embedded scripts or referenced calculations execute on file intake.
See the native reference for the exact formats and binding contract of each client.

## Public functions

Public `get_*` arguments use ArgDigest, one digester per argument name. Diagnostics
use SMonitor; optional dependencies use DepDigest. `skip_digestion` is not permission
to bypass native validation or acquire an invalid scope. Test invalid public
arguments before source access as well as caller/file copying and original support.
The [argument contract](ARGUMENT_CONTRACTS.md) lists the public boundaries and plain
accessor exceptions; [PUBLIC_API.md](PUBLIC_API.md) records exposed interfaces.

## Required acquisition traceability (#108, moli#36)

Scientific support, observed runtime and bibliography retain separate meanings.
Supported clients observe acquisition automatically through the common services.
Trace successful, empty, reused, unavailable, failed, truncated and unqueried scope;
preserve original response identities and times through archive replay. A custom
or uncovered boundary states `not_observed`, rather than claiming complete provenance.

The native reference records published and development observation coverage for
each route. It includes UniProt/Europe PMC/RCSB, ChEMBL/PubChem/BindingDB,
PDB CCD/UniChem, PDBe-KB/AlphaFold/InterPro and later disease/clinical and
NCBI Taxonomy slices, plus
[development GTEx tissue observation](pending_proposals/gtex_observation.md) and
[development UniRef page observation](pending_proposals/uniref_observation.md) and
[development OMA operation observation](pending_proposals/oma_observation.md).
Each new source must declare and test its observation coverage and gaps.
Per-result and workflow sidecars preserve original citations and producer context;
saved readers add no source access, recomputation or credit.

Development [comparative view observation](pending_proposals/comparative_operations.md)
retains actual sequence/variant/isoform executions only in an explicit attribution
context. Its separate `operations` accessor binds original input pins and result
digests; stored-input credit never claims another source query. Plain calls,
explanations and saved readers stay inert. Selected field support and all-stored
isoform tissue text are declared, not reconstructed row-level/request lineage.

Source authors, native publication pointers, acquired article metadata and complete
bibliography have distinct coverage. A PMID or article title alone does not prove
that its publication content was acquired or that bibliography is complete.
MOLI owns shared ProjectRecord/Recorda composition; local envelopes/sidecars are
not shared recording or consumer-Evidence acceptance. Follow #108 and the
[attribution proposal](pending_proposals/ackredit_knowledge_pipeline_attribution.md).

## Enriching cards (#86)

Standalone mappings retain their original subject: an EC class, structure, cell
model or regulatory page is not a protein merely because an identifier is linked.
Decide an integration from a concrete scientific use. Source-stated identity,
numbering/sequence axes, revisions and units are required before transfer.

A source that contributes to cards declares an enricher in `sabueso/enrichers/`:
option, source name, registry id, areas, organism coverage, `requests`, `fetch` and
`map`. The shared runner derives knowledge-state and migration coverage and applies
deterministic ordering and per-request outcomes. Packet options derive from those
declarations. See [SOURCE_ARCHITECTURE.md](SOURCE_ARCHITECTURE.md).

1. Implement the native client, public function and source mapping.
2. Declare/register the justified enricher in the appropriate stage/order.
3. Add its resolution option/client and corresponding argument digesters.
4. Add qualified fixture support, a representative card-shape case and wiring tests.

`tests/core/test_enrichers_offline.py` checks declarations, arguments, digesters,
registry and derived coverage. RCSB structures, the bioactivity group and NCBI Gene
remain explicitly bespoke for the reasons in the source architecture. Absence from
the enricher registry alone does not characterize those established routes.

## Shared transport and source services

- Use `_http.urlopen` for user identification/retries; JSON requests pass
  `expect_json=True` when an unreadable body is a failed response.
- `_http.gather` supports documented per-record pacing; offline saved responses
  require no source requests. Do not add parallel fetching without measurements.
- `_release` supports explicitly qualified release declarations.
- `_keys.required` handles user-supplied credentials without storing/logging them;
  a missing key remains `not_queried`, not biological absence.

Bounded source-specific original representations and validation stay local to
their clients/mappings. Shared parsing must preserve source semantics, not erase
differences to make providers superficially uniform.

## Fixtures and qualification

Every fixture declares original source, date, revision basis, applicable terms and
modifications in `temp_data/NOTICE.md`. No private/pilot data enters public fixtures.
Public access and code MIT do not license external data. The reviewed recovery
inventory protects local-only originals and separates public from full local
native qualification. Follow [TESTS.md](TESTS.md) and
[FIXTURE_DELIVERY.md](sources/FIXTURE_DELIVERY.md).

Native fixture replay, public parser-contract regressions, live acquisition, saved
scientific journeys, consumer acceptance and release delivery are separate gates.
Record the scope of each passing result. Reopen deferred sources only when the
registry's named access/input/terms condition changes.

## Deprecated (removed before 1.0)

Legacy `fetch_*_json` and `create_*_card_online` aliases are replaced by `get_*` and
`sabueso.resolve`. Offline `create_*_card_from_json`/`create_*_card_from_file` routes
remain. The provider reference preserves the exact compatibility list.

## Boundaries

Source-reported predictions, geometry, ranks, potential sites and regulatory status
remain their original source assertions. They do not establish Sabueso calculations,
experimental confirmation, clinical interpretation or Nextia Evidence. Derived
views name their versioned rule and support; they are not stored as SourceAssertions.

## Possible future problems

Measure full-export parsing and original-support retention on bounded journeys
before changing caches/storage (#98/#100). Keep missing identity, coordinate axes,
input revisions and rights explicit; the registry and owning issues record
reactivation conditions and design decisions.

[Forgejo #130](https://git.uibcdf.org/MolI/sabueso/issues/130) tracks response
byte admission for the JSON acquisition path from historical #174. Use the
existing archive and source-outcome contracts when defining bounded refusal.

## Explicit abstract acquisition (development)

The [abstract route](sources/NATIVE_ACCESS_REFERENCE.md#explicit-abstract-acquisition)
uses the same Europe PMC core request as bibliography access, with a
separate operation and an explicit text projection. A researcher can
[read the abstract](../docs/content/user/literature_and_curation.md#read-an-abstract-from-europe-pmc)
without adding claims to a Card.

## Explicit article metadata acquisition (since 0.13.0, #92/#108)

Explicit Europe PMC PMID/PMCID/DOI metadata and source-stated binding preserve
native alternatives, authors/citations/terms and original query support. Supplied
fragment text is not authenticated by its bibliography or granted article rights.
See the [native reference](sources/NATIVE_ACCESS_REFERENCE.md) and
[literature user guide](../docs/content/user/literature_and_curation.md).

## ClinicalTrials.gov observation and native references (development, #108/#127)

Explicit study/reference access and separately requested article metadata retain
their own acquisition/bibliography scope. No automatic linked acquisition or
clinical inference follows. The [clinical checkpoint](pending_proposals/clinical_registry_checkpoint.md)
records precise implementations and qualification receipts.
