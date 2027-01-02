# Sabueso — Decision Log

## Relationship storage and deposit navigation (2027-01-02)

Keep the complete relationships on a Card. The store shares rows and
indexes the subject, predicate and object. For inverse searches use the
index to find candidates, then compare the requested keys against the
verified relationship at the recorded position. This checks returned hits.
A missing index entry can still hide a hit. Revisit partial loading when
a measured workflow needs it and can preserve the full pin and support.
See [#1](https://git.uibcdf.org/MolI/sabueso/issues/1).

Keep the deposited entry as an independent Tile. Its assembly declarations
must agree with the retained source, including the native generators and
operators. A member and its opened Card context can follow the occurrence's
own pin. A Deck-wide origin describes the input. A Card's PDB associations
describe known deposits. See [#2](https://git.uibcdf.org/MolI/sabueso/issues/2).

## Disease equivalence and EFO (2027-01-02)

Keep the existing MONDO identity rule. The [EFO 3.97.0 release](https://github.com/EBISPOT/efo/releases/tag/v3.97.0)
provides a version anchor. The [documented MONDO import](https://github.com/EBISPOT/efo/blob/v3.97.0/README.md)
uses two URIs and two labels per pair in `mondo_efo_mappings.tsv`.
Those columns carry no exact-match predicate. This assessment covers the
documented table. A separate review of a versioned native predicate would
need to preserve conflicts with MONDO and the original source of each claim.
[EFO's licence](https://ebispot.github.io/efo/about.html) is Apache 2.0
subject to [EMBL-EBI terms](https://www.ebi.ac.uk/about/terms-of-use/).
Review the terms for individual imported content before adoption.
See [#18](https://git.uibcdf.org/MolI/sabueso/issues/18).

## Reuse a verified reading digest (2027-01-01)

A protein reading owns its captured data. Detach caller-supplied
Decks and packets. Use the digest calculated from the complete Deck
and member pins at capture, or the already verified digest at import
and store reopening. Return that digest on local reads. Keep Decks and
Cards mutable outside the reading. A new capture creates a new state.
A stored or transferred reading still requires its full integrity check.

Compare stored counterpart indices in canonical JSON so an integer
position cannot be replaced by an equal floating-point number. Reject
a JSONL record that combines a Deck header with member fields.
See [#19](https://git.uibcdf.org/MolI/sabueso/issues/19),
[#9](https://git.uibcdf.org/MolI/sabueso/issues/9) and
[#147](https://git.uibcdf.org/MolI/sabueso/issues/147).

## Verify a retained PDB entry in its original producer context (2027-01-01)

For the known `rcsb_ligand_contacts@1` rule use the consistent, nonempty
producer label recorded on the original relationships when reconstructing
the entry. Check the complete pin, including all derivation applications.
The label identifies provenance. The rule and original data determine
the content to reproduce. Use the verified original Tile for construct
reports. Separate `entry_reconstruction_mismatch` from
`coordinate_declaration_mismatch`. A failed reconstruction leaves the
position unassigned. See [#128](https://git.uibcdf.org/MolI/sabueso/issues/128).

## Compare a measured sequence with a deposited chain (2027-01-01)

Use `assay_deposited_construct@1` on an entry Tile retained with
the reading. Keep a single row per measurement. Use the verified
construct spans and declared substitutions to compare residues.
Distinguish a deleted position from an unmapped one and retain
observation status from the deposited scheme.

Use only verified instance contacts on the same entry revision.
Check the ligand component, instance, author chain, protein accession
and construct position. Keep pointers to the original site and contact
indices. The source of a measurement remains independent of the source
of a deposited site.

## Check assay substitutions on the captured sequence (2027-01-01)

Use `assay_variant_sequence@1` over a typed protein reading. Require the
activity and assay statements, the same accession and a single structured
replacement that accounts for the entire sequence difference. Retain the
native provider record, including its isoform and version. The canonical
axis uses its own UniProt version. Report missing fields and disagreements
separately. A missing label leaves the construct unknown.

Use the exact supported chain start to calculate a one-based position
for each containing chain. Keep each source statement on the original
Card. Match captured changes by original residue, position and replacement.
The description remains literal. The sequence check establishes agreement
with the provider's sequence record. Experimental construct details need
their own support.

## Inspect captured assays across protein roles (2027-01-01)

Use `saved_protein_assays@1` as a local projection of typed ligand
profiles. Keep one row per measurement in original order. Validate
the saved comparison against the original profiles before following
a pointer. A selected provider reference can span roles only through
a unique supported full chemical key. An exact endpoint identifies
the scope of a comparison. Preserve distinct papers, experimental
conditions, chemical contexts and the source of each quantity.

Keep assay citations on the original protein pin. Retain site and
identity support separately at profile level. Source overlap is
evaluated within a protein. Preserve the denominator and distinguish
unresolved forms, empty selections and missing support. The view
uses the existing reading format.

## Read a reference position in either direction (2026-12-31)

`protein_position@1` reads positions on an independently verified
UniProt sequence for each protein. An explicit position preserves
order and repetitions. The active selector orders distinct supported
positions within that protein. Preserve multiple observations at
each position with the original item indices and citations.
Record status, source coverage and the indices of observations
without verified positions. Keep associations through a binding site
distinct from a direct positional annotation or a checked interface.

Use the existing copy placement and construct rules. The residue
letter belongs to the reference. A missing position, alternate
construct, absent assignment, local selection and fragment boundary
each retain their own scope. Only verified groups can enter a
MolSysMT selection. A stored reading can point into saved groups
of its own protein axis. Preserve repeated requests and the indices
of their original observations.

`paired_protein_positions@1` reads only the explicit pairs of
`card_knowledge_diff@2`. Check both stored representations before
using the mapping. Matching residue numbers, letters or annotations
never supply a pair. Keep scientific validation of the correspondence
with the caller. These are local views over the existing typed
reading. They add no source claims or persisted fields.

## Extend chemical support across a reading (2026-12-31)

A `reading_ligand_plan@1` binds the selected provider references to a
complete reading snapshot. Count unique records across roles. Count
observations within each role. Keep enzyme participants separate
from the default tested forms and components. Select shared records
first and preserve role pins through acquisition. Reuse previously
supported identities. Do not repeat a failed or unresolved request
unless the user explicitly requests a retry. Keep conflicts visible.

Use `reading_ligands@1` when adding support across a reading.
A single-protein Deck retains its initial selection and protein ID
when extended. Each supplement keeps its own source outcomes, pinned
requesting protein and selected origins. Only the original supported
statements can justify an identity. A shared full key does not place
the measurement at a particular site or establish comparable conditions.

Re-evaluate the dependent answers with the current reader on the
retained protein inputs. Preserve the packet, citations for unchanged
answers, role order, explicit residue pairs and original native axes.
`reading_ligand_changes@1` compares original records even when
profiles merge and indices move. Record it on the new reading, outside
the packet and molecular Cards. See the [controls](../tests/core/test_reading_ligands_offline.py).

## Reopen a typed reading with its whole inventory (2026-12-31)

`sabueso.protein_reading@2` holds the original JSON projection and sparse
type information. Restore only declared record classes and tagged types.
The @1 payload remains readable as JSON. Never reconstruct old answers
by executing a newer getter. Packet and Card formats retain their own
versions. A reading's logical digest covers the original ordered members,
the two independent Deck scopes, Tiles, metadata, answers and type
information. Verify this digest before importing into another store.

An exact UniProt role can cover many occurrences of one pin.
Preserve the other members and refuse ambiguous revisions. A native
group keeps its own copy, map status and position. Keep groups outside
the selected roles separate. `tested_targets@2` traverses the protein
members of a mixed Deck in input order. The provider search retains
`tested_targets@1`. `property_explanation@2` separates whole-target
coverage from completeness of the requested subset.

`protein_property_comparison@2` groups measurement pointers by unique
source-backed chemical key and reported endpoint. Separate unresolved
forms and unknown endpoints. Reuse the original records for relations,
quantities and assay context. Shared labels alone establish neither
independence nor comparability. `protein_reading_terms@1` checks current
terms for the packet's support, molecular knowledge and original
statements separately. A recipient must also review the other contents
of the file. Attribution remains the recorded composition sidecar.

## Preserve the question and the scope of each input (2026-12-31)

`tested_ligand_selection@1` narrows already acquired observations by
exact source record or source-supported chemical key. Keep the original
indices and support, exclude conflicting records and index citations
against the selected values. A provider selection has a different
denominator. Bound the context lookups and preserve both counts.
The reverse `tested_targets@1` requires a captured panel or an explicit
ChEMBL request for the exact tested form. Keep provider target IDs.

`assay_source_dependence@1` distinguishes imported curation from a
shared measurement. A declared ChEMBL import in BindingDB leaves the
experiment unresolved without explicit measurement support.
`catalytic_construct_ratio@1` applies only to an explicitly curated
pair with compatible point values. Topic columns show literal passages.

`native_protein_region@1` follows checked coordinates and canonical
references. `interface_observation_overlap@1` joins annotations to
a matched residue with positive burial in either report. Preserve
the full complex, construct, operator and publication scope on each
original observation. Never assign a mutation to every residue in
an overlapping site.

Keep `protein_property_comparison@1` and the complete typed difference
in a local `sabueso.protein_reading@1` Deck revision. It holds the
existing packet, original getter results, execution sidecars and the
input pins together. Packet formats, hashes, stored historical readings
and Card schema remain unchanged. A saved reading can include a
user-supplied position map. Index checks cannot validate an alignment.

## Retain the exact direct report and the full acquisition (2026-12-31)

Allow `sab.get` to save supporting protein Cards explicitly through
`store` for direct protein reports. The caller names any supplied
ligand Deck separately. Reopening a citation requires the original
pin, including its retrieval history. A second acquisition can yield
the same scientific statement under a different pin.

Keep the ordered BindingDB origins and publication pointers in the
acquisition and in the Ackredit capture. Identify them from each use
by the acquisition ID and response identity. The [EGFR measurements](BINDINGDB_EGFR_20261231.md)
show the cost of repeating that inventory for every citation.
Keep deliberate selection and truncation within the selection
separately visible. Defer a new ChEMBL mirror pending a concrete
cross-target requirement.

## Keep deposited site instances on the protein Card (2026-12-31)

The [site table](../docs/content/user/bioactivities.md#filter-the-site-table)
recovers an exact assertion and the ligand instance within that record.
The 1SUX and 3TCT examples lack an independent source site identifier.
The two 3TCT copies even share the same assertion and position list.
Keep the copy, relationship and reading index together. Revisit a
BindingSiteTile under [#23](https://git.uibcdf.org/MolI/sabueso/issues/23)
when a provider supplies a stable site record with its own participant
scope and numbering.

## Verify only common deposited segments (2026-12-31)

For a split UniProt reference with a separately declared PDB segment,
use `deposited_common_segments@1` when both declarations cover the
construct without overlap, the deposited UniProt intervals fit their
RCSB counterparts at identical offsets and the letters match the Card.
Keep both sets of spans and leave the intervening reference gap unmapped.
Check the deposited parent of a modified residue against its chain and
coordinate declaration. A verified fragment must match the parent
extraction exactly and exclude alternate locations. See
[#128](https://git.uibcdf.org/MolI/sabueso/issues/128).

## Require PyUnitWizard 0.29.8 or later (2026-12-30)

Adopt the [provider minimum](https://git.uibcdf.org/MolI/pyunitwizard/src/commit/0185077ff7654830a2f58be71b4d999e76f034a1/standards/PYUNITWIZARD_GUIDE.md#client-version-and-data-checks)
for [Sabueso #184](https://git.uibcdf.org/MolI/sabueso/issues/184).
The provider requires ArgDigest 0.14.0 or later. Use these floors
across Python and Conda. Check archived measurements against the
original inputs before relying on their scale. A dependency change
cannot recover a lost magnitude. Keep the release preflight blocked
until the public artifact and exact build are verified.

## Reuse provider responses across direct and Deck calls (2026-12-30)

Use the caller's `RetrievalArchive` and freshness window for both calls.
After verifying the latest response, request transient server errors
again on the next lookup. Keep the failed record for replay. Respect the
window for throttling and recorded absence. The [1TCD walkthrough](../docs/content/user/quickstart.md#reuse-responses-when-building-a-deck)
uses the knowledge store for exact reopening and the archive for source
reuse. Follow [#23](https://git.uibcdf.org/MolI/sabueso/issues/23).

## Keep site observations and native placements on separate axes (2026-12-29)

Count one source site across verified copies. Expand it by original
input slot and reference position only when reading `rows.placements()`.
A repeated selection repeats its placements. Keep unmapped residues
and their reasons. The [view](PUBLIC_API.md#site-placements-by-input)
uses the getter's existing correspondence. Resolving an accession
alone cannot place a residue, and placing a residue cannot establish
a ligand contact. Follow [#23](https://git.uibcdf.org/MolI/sabueso/issues/23).

## Explain the effect of a site filter (2026-12-29)

Keep the requested selection exact. Under `ligand_site_filter@1`,
count exclusions only after applying the other filters. Show a bounded
sample in the [explanation](PUBLIC_API.md#observations-excluded-by-site)
and let the reader recover all observations on the original answer.
Keep each source reference and distinguish incomplete identification
from a completed comparison without a link. A deposited component
alone cannot establish a site or explain an assay. Follow
[#23](https://git.uibcdf.org/MolI/sabueso/issues/23).

## Separate the first reading from acquisition (2026-12-29)

Use one local presentation for Python and notebook output on Cards,
Decks and Tiles. Label the selected source states using the existing
knowledge rules. Count deposited polymer chains and native molecules
on their respective inventories. Keep the property catalogue separate
from availability on a capture. Rendering must preserve membership,
support and pins without computing a new snapshot or starting an
enrichment. The [first use review](CONTINUATION_PLAN_20261104.md#consolidate-the-research-workflow)
tracks the next steps under [#23](https://git.uibcdf.org/MolI/sabueso/issues/23).

## Compare assay wording without assigning participants (2026-12-29)

The [transthyretin control](TTR_LIGANDS_20261229.md) has direct
single-protein assignments for measurements describing different
interactions. Keep the source fields accessible through the existing
measurements getter. Offer [a reading of the assay descriptions](SOURCE_ACCESS.md#reviewing-the-measured-interaction)
on the two ligand tables, including records that lack text. Mark
literal differences only. An assignment, a reported action or a site
on the same chemical form cannot identify the partners of a Kd.
Preserve all original measurements and their independent citations.
Follow [Sabueso #23](https://git.uibcdf.org/MolI/sabueso/issues/23).

## Preserve separate lookups of the same UniChem compound (2026-12-29)

In the [P02766 comparison](TTR_LIGANDS_20261229.md), two BindingDB
monomers independently returned the same UniChem compound at different
times. For an explicit selection, verify each monomer first. Within that
batch only, map the first complete projection once when its UniChem ID
and entire compound record agree. Retain the compound and every dated
request in the [Deck intake](SOURCE_ACCESS.md#select-a-bindingdb-monomer).
Refuse divergent responses for one UCI. Keep the general assertion
store's conflict check, existing identity rules and saved Cards unchanged.

## Preserve measurement context across providers (2026-12-29)

The [TcTIM review](GLOBAL_AUDIT_20261229.md#which-form-was-tested)
found that an empty assay parameter list can coexist with structured
properties of individual activities. Preserve both original inputs.
Use `ligand_assay_context@1` to read a stated time without interpreting
its stage from prose. The two existing tables expose the same fields.

`ligand_assay_overlap@1` compares cited point concentrations within one
filtered protein reading. Retain the tested form, parent, full chemical
anchor and every source row. Neither a shared PMID and value nor a
matching chemical key changes `measurement_identity@2`. The review
cannot establish replication, select one chemical drawing or transfer
conditions between records. Follow [#23](https://git.uibcdf.org/MolI/sabueso/issues/23).

## Show PDB entry coverage with ligand site comparisons (2026-12-29)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23),
`pdb_ligand_inventory@1` reads verified UniProt associations and
RCSB nonpolymer inputs for the same protein and entry. Keep an
explicit null, an empty collection, missing input and an unsuccessful
request distinct. The [inventory](GLOBAL_AUDIT_20261229.md#all-seven-pdb-entries)
describes the PDB response scope independently of chemical matching,
site support and measurement attribution. Keep the original Card,
source statements, ligand comparison rule and stored data unchanged.

For a single captured subject, an empty linked-site selection with
`not_linked` can suggest `card.plan_enrichment` with just the unrequested
PDB IDs. An explicit request is needed to acquire the entries. Keep the
chemical plan first, preserve input indices on repeated subjects and
avoid attributing a combined empty result to any one of several
independent captures. A source failure remains a recorded gap.

## Stop the compound expansion after measuring coverage (2026-12-29)

Use [one shared reading](SOURCE_ACCESS.md#transport-and-free-fractions)
for each observable. Separate Caco-2 Papp A to B from the efflux ratio.
Expose mouse binding as `fraction_unbound` with its reported matrix
and percent unit. Never compute the reverse permeability or assign a
free fraction to a different matrix.

Keep [cross-assay and contributor records](SOURCE_ACCESS.md#compound-observations)
at the source layer. An explicit query can inspect them without changing
a molecular Card. Preserve the tested form, target, measurement conditions,
original assertions and reference gaps. Defer the [three candidates](pending_proposals/compound_properties.md#additional-source-decisions)
until an identified question meets the documented conditions.
Use the [TcTIM counters](GLOBAL_AUDIT_20261229.md) to judge progress on
coverage and interpretation. The common property count alone cannot
measure either.

## Read liver microsomal clearance by species (2026-12-28)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23), one
[`microsomal_clearance` property](SOURCE_ACCESS.md#liver-microsomal-clearance)
keeps each source row and species separate. `clearance_pubchem_identity@1`
requires an exact normalized graph and independent PubChem confirmation
of the supported Card CID. `microsomal_clearance_species@1` selects
one assay species or all three in original column order. A verified
blank yields no assertion. Some selected blanks alongside values mean
partial coverage. All selected cells blank gives `not_stated`.

`openadmet_clearance_limit@1` marks a strict upper bound at zero for
review. Retain the literal operator and threshold and leave the value
absent. Mark the reading and its coverage as requiring review without
changing the source assertion. Leave a reported numeric zero intact.
The source declares mL/min/kg. Keep the scaling method and assay
conditions unknown. Do not derive a half-life, clearance per milligram
of protein or a stability class. The query reads the original table
on demand and leaves the stored Card and its schema unchanged.

## Read pKa from each requested deposit (2026-12-28)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23), keep one
`pka` property. Pass either source client or both. The existing
[partition reporting rule](#preserve-reported-pka-occurrences-2026-12-28)
applies only to the original table. Concatenate the source rows in
partition then SAMPL7 order. Keep equal numbers, citations and selection
decisions separate. Retain successful readings when another lookup fails.

For `sampl7_pka_pubchem_identity@1`, check the graph and independently
confirmed CID of the [pKa-specific structure](SOURCE_ACCESS.md#sampl7-pka)
for each mean. Use the linked challenge structure for the two bounds
without an analysis row. Never substitute a different representation
for an unsuccessful match. Leave dissociation step, site and species
unspecified. The macrostate CSV labels the errors as SEM. Keep the
publication's titration conditions and extrapolation scope separate
from the CSV assertion. Existing stability and solubility requests
still need only the original three files.

## Bind the published exposure to the stability reading (2026-12-28)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23), keep a
SAMPL7 percentage and its nominal pH in one column assertion. Attach
the [reviewed protocol](SOURCE_ACCESS.md#chemical-stability-in-buffer)
as a separate literature assertion. Each cites the same result index.
The exact experimental ID file and the verified release delimit the
application of the method. Use `stability_pubchem_identity@1` with
the [compound admission checks](#distinguish-solubility-definitions-and-strict-limits-2026-12-28).
Share acquisition and identity checks across columns, while keeping
the column, assertion, client request and protocol scope explicit.

Expose the reported percent remaining at five hours. Preserve the
buffer pH interval alongside the nominal pH and leave numeric
temperature unknown. Do not infer a degradation rate, half-life,
clearance or stability class. Keep the lookup on demand so existing
Cards and their pins stay unchanged.

## Read producer evidence for aromatic bonds (2026-12-28)

For [Sabueso #23](https://git.uibcdf.org/MolI/sabueso/issues/23) and
[MolSysMT #805](https://git.uibcdf.org/MolI/molsysmt/issues/805),
`native_bond_evidence@1` accepts complete explicit integer orders or
the producer's rule 2 evidence covering every incident bond in order.
The second route requires an explicit `smiles_aromatic` basis for
aromatic multiplicity and matching explicit orders on other bonds.
An inferred origin, an unassessed aromatic bond or an incomplete
covalent subset leaves a graph-only assignment unresolved. Keep
the provider indices, origins, values and basis in each copy's reading.
No missing integer is imputed. Older providers retain the explicit
integer route.

The copy decision still checks connectivity, formal charges, source
identity and the complete isomeric representation. Distinguish a
matching candidate with inferred aromaticity from an unassessed graph
in the native inventory. An independent source assignment keeps the
chemical check visible.

## Distinguish solubility definitions and strict limits (2026-12-28)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23), select the
property before comparing concentrations. BigSolDB gives a mole fraction
and a concentration derived from it. The [SAMPL7 paper](https://escholarship.org/content/qt3k75582x/qt3k75582x.pdf#page=38)
attributes intrinsic solubility to the general solubility equation.
[OpenADMET](https://doi.org/10.5281/zenodo.21504733) reports kinetic
solubility in micromolar. Keep any strict inequality on a quantity in
`limit` with `value=None`. A blank supplies no assertion. No adjacent
column or measurement supplies missing conditions.

Use `solubility_pubchem_identity@1` for the two added sources. Require
the [same Card and source checks](#read-experimental-partition-and-distribution-on-demand-2026-12-28)
as the partition reader. Preserve the source compound, original columns
and any exact ID joins. An ID lookup alone stays scoped to its source.
These query inputs do not enrich stored Cards. This preserves the user's
choice of sources, prevents incidental network requests and keeps
previous snapshots readable.

## Preserve reported pKa occurrences (2026-12-28)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23), the pKa column
has independent support in the [partition deposit](https://doi.org/10.5281/zenodo.13208946).
Keep one SourceAssertion per native row. Neither the pH of logD nor
methods on neighboring columns describe the pKa measurement. Preserve
the native acid/base label, even when it varies for the same graph.
Leave unspecified species, dissociation steps and conditions unknown.

`partition_pka_reporting@1` groups the exact printed value, label and
reference codes within one assigned compound and release for display.
Every group points to all its original rows and answer indices. This
comparison leaves the value list, support and measurement identities
unchanged. Equal numbers alone cannot transfer a reference or identify
replicates. No consensus value or site assignment follows.

## Read experimental partition and distribution on demand (2026-12-28)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23) use an explicit
measurement client on the existing getter. Keep the pinned deposit outside
the Card. `partition_pubchem_identity@1` compares the isomeric graph using
the existing hydrogen policy and requires a single PubChem assignment of
the literal source SMILES to the Card's supported CID. The PubChem
InChIKey, same-entity link and graph must agree with that Card. This
supports the represented compound only. The experimental sample form,
temperature and uncertainty remain unknown.

`distribution_ph@1` selects all logD rows at an exact numeric pH or
inside inclusive bounds. Keep the original text and reference codes
beside each reading. Count rows lacking pH separately. A condition
on distribution cannot select the independently reported neutral or
ionized partition coefficients. Their repeated values may share a
reference. Never turn row counts into independent replicate counts.
See the [source contract](SOURCE_ACCESS.md#experimental-octanolwater-readings).

## Guide incomplete compound readings (2026-12-28)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23),
`molecule_query_guidance@1` uses the existing property catalogue and
the planner on the exact captured Card. Keep the suggestion detached
from the Card, client, stored claims and scientific value. Check
retained UniChem links and terms before suggesting sources. Leave
failed requests and empty routes for inspection. Offer a provider
option where a shared descriptor lacks an enrichment flag.

Solubility has two prerequisites. A supported PubChem CID permits
the snapshot read. A missing CID can have an independent enrichment
plan. Preserve normalized solvent and temperature bounds across these
steps. Both solubility readers must respect the CID getter's conflict
and support decisions. A synthetic conflict previously allowed the
selected raw field to drive a lookup despite the unresolved identity.
Keep conflicting IDs available in the detailed identifier answer.
The [source review](pending_proposals/compound_properties.md) records
the boundary between measured, derived and calculated quantities.

## Guide protein queries to existing plans (2026-12-28)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23),
`protein_query_guidance@1` adds [planning options](../docs/content/user/bioactivities.md#what-would-complete-this-comparison)
to explanations. Use the captured UniProt protein, checked source scope
and the original selection. Keep the options outside the recorded answer,
source assertions, Card schema and Deck metadata. An explanation invokes
no clients and grants no acquisition authority.

Prefer a bounded identity check when verified direct assays and site
records can be compared. A profile may include a relay, a role or a
kinetic constant. Only the tested forms of the selected direct assays
can enter this comparison. Both table routes use the existing record
eligibility and request calculation. The Card planner checks the current
inputs. A supplement still requires the matching Deck and a fresh plan.

For unchecked protein sources use the corresponding Card options.
Keep recorded gaps available for review and never infer a retry from
a source exclusion. A linked-site filter can hide a measurement.
Count those exclusions after the other filters so a completed comparison
can be distinguished from a missing chemical identity. Neither result
establishes the physical absence of a binding site.

## Separate table display from scientific scope (2026-12-28)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23),
`protein_table_selection@1` describes the original selection on five
[protein tables](../docs/content/user/bioactivities.md#choose-a-protein-table).
The detailed answer owns the observations, coverage and citations.
Each existing projector still decides which observations share a row.
The display chooses columns from those rows. Changing the view makes
no request, discards no statement and changes no Card or Deck pin.

Retain every input state, including repeated and inapplicable copies.
Explain empty selections within the checked ligand or activity section
when its scope is available. Preserve recorded gaps when a request
left a source unchecked. A spelling suggestion requires a unique
observed endpoint or construct label differing only in case, spaces,
hyphens or underscores. It cannot change filters, match a ligand or
transfer evidence. Selection metadata belongs to the returned list.
Keep it out of the Card schema, source assertions and measurement rules.

## Filter ligand profiles without assigning an effect to a site (2026-12-28)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23),
`protein_ligand_profile_table@1` projects a detailed
`protein_ligand_profiles@1` or `@2` reading. The [profile table](../docs/content/user/bioactivities.md#filter-the-ligand-profile-table)
accepts the profile's reference or any of its exact member records.
Membership comes from the captured reading. Names, candidate anchors
and matching numeric values cannot extend it.

Retain one row per direct assay, entry annotation, BRENDA role or
assigned kinetic constant. Keep participants without constants and
ligands with only sites. A ChEMBL action stays with its assay. A
SABIO-RK role stays with its participant. Independent sites and reviewed
claims remain profile context with separate assertion IDs. Repeated
protein copies must agree on the projection before filtering. Recover
the native placements and individual definitions via `profile_index`.

An exact endpoint can span multiple sources. Preserve the direct assay
scope of the named endpoint groups. Filter a kinetic entry by the
provider's construct label and checked composition independently. The
same label occurs on both single-accession and mixed complexes. Keep
the existing [measurement table](../docs/content/user/bioactivities.md#filter-the-ligand-table)
for tested-form and atom-contact questions. This projection adds no
source requests, stored fields or new property.

## Identify chemical participants of an enzyme experiment (2026-12-27)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23), apply
`protein_ligand_profiles@2` when the protein reading includes SABIO-RK.
Start from verified experiments. Preserve each chemical participant's
index, role, construct, conditions, publication and originally assigned
constants, including empty lists. A role and a kinetic occurrence can
refer to the same parameter. Count it once by entry and parameter index.
Keep unassigned parameters on the experiment and direct assays in their
own section. Keep @1 when SABIO-RK was never requested.

`selected_ligand_records@4` includes explicit `sabio_rk.compound:<id>`
selections and records the PubChem choice. Keep @1 through @3 for the
previous selection scopes. Under `sabio_rk_compound_identity@1`, accept
one standard InChI with a native standard key, or verify an
[explicitly cited CID](SOURCE_ACCESS.md#select-a-sabio-rk-compound)
when the native key is absent and the user enables PubChem. Record
`same_as` as a derivation from the actual descriptor assertions. A key
read at PubChem stays attributed to PubChem. Conflicts prevent transfer.

`protein_ligand_effects@3` can display independent sites beside a
chemically linked SABIO-RK inhibitor or activator. The scope remains
`ligand_only`. Other readings keep @1 or @2. The
[controls](CHECKPOINT.md#sabio-rk-participant-identities) check these
boundaries with the optional provider and with disconnected replay.

## Identify a BRENDA role through its stated structure (2026-12-27)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23), use
`selected_ligand_records@3` for explicit selections containing
`brenda.compound:<id>`. Require that ID on an original role assertion
for this protein. Keep @1 and @2 for their existing scopes. A BRENDA
supplement takes compound IDs alone, outside the tested-form planner.

`brenda_compound_identity@1` requires one structure URI and the same
pair of source-stated standard InChI and full standard InChIKey on
every returned binding. A cut precludes identification. Retain all
native rows, including missing descriptors. An unresolved compound
keeps its original role. The [source contract](SOURCE_ACCESS.md#select-a-brenda-compound)
describes the mapping and the [controls](CHECKPOINT.md#brenda-compound-identities).

The existing profile reader can now use this supported chemical link.
`protein_ligand_effects@2` also displays independently verified sites
beside a BRENDA role with a molecular identity link. Use @1 for readings
without such links. Keep the protein role and the molecular assertion
on their respective capture pins. The assay, its publication and any
claim about the mechanism still require their own support.

## Group observations by supported ligand identity (2026-12-27)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23),
`protein_ligand_profiles@1` starts from verified binding observations,
direct ChEMBL and BindingDB measurements, explicit roles, reviewed
site effects and verified entry component measurements. Each source
record stands on its own until a supplied ligand Deck supports one
full standard InChIKey on both sides. A curated engagement can already
state that key. Keep conflicting records separate. The protein
glossary can veto a link. Labels, parent compounds, matching values
and papers cannot establish it. Preserve BRENDA and SABIO-RK compound
IDs in separate namespaces. Record gaps for unassigned observations.

The [profile](../docs/content/user/bioactivities.md#read-one-profile-per-ligand)
is a local projection of the capture. The Kd and Ki subset retains the
original assays. A kinetic parameter stays with its reaction participant.
An entry relay stays with its component. Only an explicit passage can
connect an effect to a deposited instance. A common ligand alone
establishes neither site causality nor independent replication.

For direct PDB lookup, project the already verified entry onto the
temporary protein Card for this property. Keep other columns at their
requested scope. An independently selected entry column retains its
Tile assertion. The [TcTIM controls](CHECKPOINT.md#tctim-ligand-profiles)
check their separate pins and agreement on the native annotation.

## Read RCSB measurements at entry and component scope (2026-12-27)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23),
`deposited_ligand_measurements@1` keeps one observation per native
RCSB annotation. It uses the exact entry and component code in a single
verified assertion. Contact instances stay nested with the numbering,
chains and distances of `rcsb_ligand_contacts@1`. The declared provider
and URL accompany the measurement. Sequence identity percentages, matching
values and a shared paper cannot identify the assay, target copy or site.

The [entry reading](SOURCE_ACCESS.md#rcsb-entry-measurements) does not
change direct assays, action counts, affinity constants or reviewed
`site_effects`. A direct molecular query repeats the entry context across
verified protein copies. Use the entry Tile for a single inventory.
The two [TcTIM controls](CHECKPOINT.md#tctim-entry-measurements)
also establish the distinction between an explicit null and a historical
request that omitted this field.

## Select explicit activity statements on the regulated side (2026-12-27)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23), an explicit
[SIGNOR request](SOURCE_ACCESS.md#signor-regulatory-relations) captures
one native table for the resolved UniProt accession and taxon.
`signor_regulatory_relations@1` retains every supported occurrence
and identifies the queried protein's side and the observed taxon context.
`signor_activity_regulators@1` selects only a protein target on side B
with matching taxon and the exact effect `up-regulates activity` or
`down-regulates activity`. Keep self relations once and retain repeated
source rows independently. Both direct and indirect statements qualify.

Use `protein_enzyme_activity@2` for Cards with a SIGNOR request, including
unsuccessful attempts. Keep `protein_enzyme_activity@1` for earlier scopes.
`protein_enzyme_activity_table@2` accepts both readings and adds columns
for the named regulator and the reported context. The new category
`activity_regulator` has protein activity scope. Physical binding, assay
potency, catalytic mechanism and placement of a modification each need
their own support. The rule uses structured fields only. Interpretation
of sentences remains deferred under [#15](https://git.uibcdf.org/MolI/sabueso/issues/15).

## Link a reviewed site claim to exact source records (2026-12-27)

Under [#23](https://git.uibcdf.org/MolI/sabueso/issues/23),
`deposited_site_effects@2` reads a located passage when its
`site-effect@2` reference identifies the exact deposit, ligand and
effect and the paper is cited by every selected measurement or
UniProt change. Capture the supporting IDs and fingerprints of
the document, chemical correspondence and canonical revision as
applicable. Recheck them on each read. A claim missing support
remains available for review without attaching to a site.

Keep primary-only readings on [the original rule](#cite-effects-at-one-deposited-ligand-site-2026-12-15).
Neither a chemical correspondence nor a shared position establishes
an effect. The passage supplies the association. Keep measurements,
mutation descriptions and the deposit citation independent, including
when several passages concern one site. A joint passage does not
establish the exact sequence of an assay construct. Automatic reading
of prose remains deferred under [#15](https://git.uibcdf.org/MolI/sabueso/issues/15).

## Keep reported site definitions on their original axes (2026-12-27)

Under [#23](https://git.uibcdf.org/MolI/sabueso/issues/23),
`protein_reported_sites@1` reads binding observations plus independent
active and family annotations. Preserve a source aggregate, a deposited
instance and a reviewed statement as separate records even when their
residues coincide. Check the supporting assertions before exposing a
ligand match or canonical labels. Retain uncertain bounds, raw provider
numbers and unverified references for inspection. Only the exact checked
reference sequence supplies one-letter residue labels. A ligand Deck can
link records while leaving the original site's ligand identifier intact.

`protein_site_table@1` selects complete observations in a single
[reported sites reading](../docs/content/user/bioactivities.md#filter-the-site-table).
Use the row index within each captured protein, ligand Deck and coordinate
scope. Repeated protein copies contribute placement and contact indices.
Disagreement in projected source observations within a scope fails the
projection. Keep canonical positions, provider PDB numbers, RCSB polymer
sequence indices, verified contact groups and ligand copy checks separate.
A residue match alone establishes neither occupancy nor an effect on activity.

## Preserve the scope of each enzyme activity statement (2026-12-27)

Under [#23](https://git.uibcdf.org/MolI/sabueso/issues/23),
`protein_enzyme_activity@1` selects from the retained regulation,
ligand effects, mutation effects, kinetic participants, catalytic
comparisons and deposited site effects. Keep the original section,
index, scope and supporting assertions. Remap citations to selected rows
and expose the status, reason and counts of each section. A literal
activity mention keeps the whole feature. Direction requires a source
statement. A binding measurement, contact or positional overlap alone
cannot supply it. SABIO-RK remains an explicit acquisition.

`protein_enzyme_activity_table@1` projects the [activity reading](../docs/content/user/bioactivities.md#filter-enzyme-activity-records)
within a captured protein, ligand Deck and coordinate scope. Each
verified kinetic constant belongs to its original assertion and parameter
index. Display it once under a uniquely linked inhibitor or activator,
otherwise under kinetics. Keep concentration variables in the experiment.
Keep a declaration even when it has no linked result. Preserve each
curated comparison as a pair of whole constructs and each site passage
with its own locator and the common site support. Retain unverified
claims as unresolved and withhold unsupported measurements. Repeated
copies contribute indices without multiplying source statements.

## Keep each reported mutation intact in tables (2026-12-27)

Under [#23](https://git.uibcdf.org/MolI/sabueso/issues/23),
`protein_mutation_table@1` projects one [site comparison](../docs/content/user/bioactivities.md#filter-the-mutation-table).
Identify each retained feature by its index within the captured protein,
ligand Deck and coordinate scope. Keep alternatives and joint statements
together. Repeated protein copies contribute indices and placement status.
Separate features can describe the same substitution. Refuse disagreement
on the projected source columns within a capture.

Use `protein_site_mutations@1` for verified positional overlaps and
`mutation_description_topics@1` for literal mentions. Keep the entire
description and its references in either selection. A mention conveys
no polarity. A shared position carries no assay assignment. Keep the
original bounds when a change cannot be placed, and track the supporting
assertions for the change, sequence, sites and chemical links separately.

In the [TcTIM export](../examples/user_journeys/README.md#tctim-ligand-report),
use `protein_ligand_site_links@1` for each tested record. The molecular
inventory can group several records before every tested form has its
own chemical support. Preserve independent action labels and distinguish
an unresolved comparison from a completed comparison with no match.

## Enrich a ligand Deck by exact molecular identity (2026-12-27)

Under [#23](https://git.uibcdf.org/MolI/sabueso/issues/23),
`ligand_deck_enrichment@1` applies the [local comparison plan](#plan-the-chemical-records-for-one-site-comparison-2026-12-27)
to a retained protein ligand Deck. Require a scoped request or an
explicit plan. Recompute the selection on the Card and Deck that will
receive the result. A general Deck assembled by concatenation lacks
the acquisition context needed for this operation.

Keep existing positions and append new molecules. When both Cards
have independent support for the same full standard InChIKey, retain
all their assertions and relationship support. Resolve the affected
fields again under the member's selection rules. Conflicting source
values remain visible. Different observations that cannot coexist
under a single assertion ID fail the operation without changing the
input. Never merge assay rows by chemical identity.

Keep the initial acquisition metadata, including its selection policy
and exclusions, in place. Record each supplement in the Deck operation
history with its protein pin, input and supplement snapshots, filters,
records, provider outcomes, unresolved identities and member revisions.
Preserve historical Decks that identify the original protein only by
stable ID. Require an exact match for every recorded selection pin.
Keep runtime traces outside this scientific history. An unsuccessful
attempt and an empty plan must stay distinguishable after reopening.

## Plan the chemical records for one site comparison (2026-12-27)

Under [#23](https://git.uibcdf.org/MolI/sabueso/issues/23),
`ligand_deck_plan@1` uses the detailed `ligand_site_links` reading and
the same endpoint groups and unresolved comparisons as the measurement
table. Retain the assertion IDs of each verified site record in the
binding even before the tested form can be linked to it. Keep the
underlying site's coverage visible when an unknown chemical identity
would otherwise hide it.

Select exact tested records and their independent site counterparts.
Request each missing identity once within a capture, only when both
sides have or could obtain comparable identities. Require supported
measurements, original sites and references eligible for `ligand_deck`.
Preserve conflicts and separate inputs for review. A request for a
BindingDB monomer uses UniChem. Record counts describe intended input
to providers. Batching, retrieval success and chemical agreement are
separate concerns.

Keep the status of the filtered question separate from that of the
whole reading. Repeated protein copies share a plan. Keep distinct
protein revisions, ligand Deck snapshots and native contexts separate.
Planning is local. The caller decides whether to fetch records and
recheck the result. No new stored field or source assertion is created.

## Count source measurements once across protein copies (2026-12-27)

Under [#23](https://git.uibcdf.org/MolI/sabueso/issues/23),
`ligand_measurement_table@1` projects one detailed `ligand_site_links`
reading. Keep each verified direct measurement on its exact tested
record. Use the protein pin, ligand Deck snapshot, native scope, entry
Tile pin and coordinate hash to identify repeated displays of a form.
Retain the first-seen order of distinct member and molecule indices.
Refuse inconsistent measurements or site summaries on repeated copies.
Equal quantities, parent molecules, chemical identities, assay groups
and publications never justify merging records.

Site coverage, verified chemical copies and deposited contacts have
independent support. Require the same verified ligand copy in the
form and the placed instance for a contact pair. Endpoint groups
describe the measurement types. Only the explicit action field
describes a reported action. Keep the detailed answers available to
inspect unchecked scope, rejected observations and individual sites.
The table creates no new property, assertion or stored Card field.

## Locate tested forms and deposited ligand instances separately (2026-12-26)

Under [#23](https://git.uibcdf.org/MolI/sabueso/issues/23),
`deposited_ligand_copies@1` augments native protein answers at query time
when the caller supplies a ligand Deck. The protein selection defines
the output order and residue scope. Check whole ligand partners in the
same verified model even when the selection contains only protein.
Keep this inventory separate from the Cards eligible as query subjects.
Never create a new assertion, edit a Card or request additional molecules.

In `chemical_form` scope require a verified assay record and an explicit
identity link from the exact tested record to the unique standard
InChIKey of a supported CCD Card. Apply the existing per-copy chemical
and deposition checks. Preserve multiple matching instances, failed
comparisons, contradictions and supporting pins. One experimental
record can be displayed on several copies without becoming several
experiments. Keep endpoint, quantity and relation on the measurement.

In `deposited_instance` scope require the matching component, label,
entry revision and a source contact placed on this protein copy within
the selection. A PDBe-KB aggregate retains its sequence positions.
Keep the source contacts available even when independent chemical
verification fails. Neither scope assigns an assay to a site, identifies
an inhibitory mechanism or establishes the protonation of the input.

## Use named sources for native ions and lipids (2026-12-26)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23), extend the
compound path to native ions and lipids on an explicit assignment or
a deposited code with an independently requested CCD definition.
Preserve the native molecule type. Route the resulting Card through
the small-molecule getters. Keep the original graph-only search scope
for unnamed ions and lipids. In a union of selectors, a definition
on one Card cannot enable another Card's search.

The [PDBx formula field](https://mmcif.wwpdb.org/dictionaries/mmcif_pdbx_v50.dic/Items/_chem_comp.formula.html)
describes elemental composition. In 1SUX the entry also carries a
separate signed token on the SO4 formula. Use
`deposited_component_charged_definition@1` only for a native ion with
the same ordered formula tokens followed by the exact signed nonzero
integer. Require agreement with the CCD record, the independent CCD
file and the sum of all named atomic charges. Apply the full descriptor,
revision, connectivity, element and stereo checks. Preserve the original
formula, token and CCD formula in the binding. The result describes the
deposited component. Never write a charge into the MolSys.

## Explain compound recognition on each native copy (2026-12-26)

With a verified coordinate reference, explain the first unresolved
copy of the requested CCD component before a generic gap on another
compound. Otherwise report the first gap in molecule order. Preserve
that order in the results and identify the explanatory copy with
`reason_molecule_index`. This affects the diagnostic only. A different
deposited code alone cannot prove that an unverified graph differs.
Keep the original blocking `struct_conn` rows on the rejection. Recorda
retains bounded samples of connection IDs, types, alternate IDs and
missing atom names. See the [original cases](CHECKPOINT.md#deposited-ligand-recognition).

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23), use
`compound_copy_recognition@1` in direct queries, native Deck inventory,
captured getters and whole-molecule selection. Keep the native chemistry
check separate from the basis for testing identity. Compare a complete
graph first. With insufficient chemistry and an independently supplied
deposition, check the individual component. Preserve a rejected copy's
source, reason and affected fields. A user assignment cannot override
that rejection. Without contradictory evidence an explicit assignment
can identify a copy through the named source while leaving the graph
incomplete. Never infer a deposition from that assignment.

Keep the decision in the binding or inventory. The comparison rule and
the supporting source assertions remain specific to the graph or
deposited component. A selection distinguishes a different graph from
an unresolved comparison. A native Deck keeps one identity per entity
and explains which copy prevented a common identification.

## Check the original CCD definition for individual copies (2026-12-26)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23), make a separate
component file an explicit client option. Keep its selected columns, URL
and original byte digest on the CCD identity assertion. A new capture
changes the Card pin. A reader can still open an earlier Card without
fetching anything. Ordinary queries retain the original GraphQL request.

Use `deposited_component_definition@1` only after the original copy checks
below. Require the same released component, revision date, formula,
compatible charge declarations, InChI, key and OpenEye canonical stereo
descriptor. Compare named element and stereo assignments and unordered
bond endpoints with their orders and stereo flags, including template
hydrogens. Keep aromaticity differences and external coordination explicit.
Exclude covalent or unclassified external connections. A mismatched
projection is eligible only when formal charges and both stereo fields
are missing on the native copy. A missing template or a conflicting
definition cannot fall back to the projected string.

Keep the result limited to the reference component. The binding cites the
native gap, PDB and CCD hashes and the source labels. Preserve the
unresolved state of a modified copy even if other copies match.
See the [public examples](../docs/content/user/sites_and_interfaces.md#how-can-i-check-repeated-ligands-and-missing-stereochemistry).

## Identify a deposited component independently of protonation (2026-12-26)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23), keep native graph
recognition strict. When the chemical state is insufficient, permit a
second, source-backed result under `deposited_component_correspondence@1`.
A direct PDB input supplies the original model. An independent MolSys
also requires a matching entry Tile and a check of the original model,
including revision, native topology, positions and local chemical fields.
Never infer the PDB accession from a molecule name.

Require one nonpolymer entity, label instance and whole native group,
all template heavy atoms, matching elements and internal bond orders,
and agreement with the CCD identity statement, formula and stereo
descriptor. The provider's rendering of the template can disqualify a
match. It cannot establish a charge, protonation state or stereochemistry
absent from the input. Keep the native gap visible with the result.

`whole_molecule_lookup@3` records this check when requested for an
incomplete copy. Preserve the previous rules for graph-only and label
selection. A compound getter can read the four CCD fields independently
of a further PubChem lookup. Require the full Card identity and graph to
agree before adding PubChem properties. See the
[1SUX controls](CHECKPOINT.md#deposited-ligand-recognition).

For graph comparisons request `remove_hs=True` on the MolSysMT
SMILES reader when available. Earlier readers already folded ordinary
hydrogens. The [provider work](https://git.uibcdf.org/MolI/molsysmt/issues/29)
preserves written atoms by default. The comparison still ignores atom
maps on a serialized copy and lets MolSysMT handle mapped ordinary
hydrogens on the second pass. Preserve isotopes, hydrides, molecular
hydrogen and stereo-defining hydrogens. This maintains the existing
identity rules and leaves the original atom axis intact.

## Separate sequence positions from deposited contacts (2026-12-26)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23), declare which
getter rows and nested binding sites carry positions. Apply the same
verified coordinate map to detached copies on the direct and captured
paths. The assay, reaction or role never inherits the site's residue axis.
An explicit protein assignment alone cannot verify a coordinate map.

Preserve the existing reference projection in `placements`. For an RCSB
instance, `deposited_ligand_contact_placement@1` also indexes every
original contact. Require a verified contact statement, identified ligand
instance, matching deposit and revision, unambiguous author chain and
matching entity, label chain, accession and construct position. Keep
unplaced observations and their reasons. The
[1SUX control](CHECKPOINT.md#binding-sites-on-individual-protein-copies)
shows why both readings matter for an interchain site.

## Compare sites per tested chemical record (2026-12-26)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23), retain the
broader `reported_ligands` inventory. Start `protein_ligand_site_links@1`
from each direct ChEMBL or BindingDB tested record. Require the original
measurement and site assertions and a unique full standard InChIKey
for each chemical endpoint. Reuse the checks for reaction participants.
An identity in the protein glossary can flag a disagreement. To add a
link, require molecular source support in a supplied Deck or a site
that directly identifies the key.

Expose missing record IDs for explicit retrieval. Keep valid measurements
when the comparison fails and report coverage separately. A shared
ligand supports neither a mechanism at a particular site nor an inference
about the independence of assays. See the [control](CHECKPOINT.md#tested-ligands-and-independent-sites).

## Share identity checks while preserving the requested scope (2026-12-26)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23), validate an
assignment against its molecular family before requesting a source.
Keep unsupported assignments local with their original claims. A captured
Card can be named by its own identifier. An exact InChIKey still requires
checking an available native graph. An explicit source ID checks precisely
that record's link and descriptor.

For automatic recognition, admit the CCD stereo descriptor on the
component's own identity assertion alongside the existing PubChem route.
When several supported descriptors are present, require exact agreement
under `agreeing_source_graphs@1`. Keep the individual source rules, graphs
and assertion IDs. Surface a disagreement with its Card pin.

`whole_molecule_lookup@2` applies to graph-only selection with a compound
Card or PubChem CID. Retain per-selector citations and expose any unchecked
copies even when another selector found them by name. Keep
`whole_molecule_lookup@1` for existing selectors. Molecular getters retain
the requested positions and multiplicity. Whole-molecule lookup returns
unique original indices. Normalize the three public PDB prefixes to the
existing stored reference before deposition checks.

## Separate property routes from the scope of one answer (2026-12-26)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23), describe
the getter through its existing name and type checks. Derive property
requests from the two Card planners. A descriptor lists possible providers.
Only a plan on a particular revision can identify retained, blocked and
pending requests. Keep independent inputs such as BigSolDB explicit.

`property_explanation@1` reads a detailed cell locally. Preserve the value,
citations and original coverage rows. Match request failures to the same
knowledge area and source using the declared selectors. This keeps unrelated
PDBe-KB requests independent and retains replay gaps within a source with
multiple targets. Keep these runtime observations outside stored Cards,
SourceAssertions and historical coverage catalogues.

## Distinguish editable source from the installed build (2026-12-26)

Keep `sabueso_version` as the original build label in scientific results.
For [#22](https://git.uibcdf.org/MolI/sabueso/issues/22), attach the
[checkout observation](../docs/content/user/attribution.md#which-sabueso-revision-ran-the-query)
to explicit attribution runs and their acquisition, packet and comparison
producer records. Inspect only the editable root identified by the installed
distribution and the imported package together. Store the commit, change
flag and build comparison without local paths or branch names. Never
inspect Git on package import or infer which bytes an earlier run loaded.
Reading old scientific results preserves their original labels and pins.

## One View per molecular session (2026-12-24)

Bind one `molsysviewer.viewer.View` to the channel of each experimental
`RemoteSessionService(render_on="client")`. The collection class
`Viewer` cannot replace a single scene. Keep the import lazy and report
the required API before capturing any input if the provider lacks it.
The [tested source revisions](CHECKPOINT.md#molecular-view-in-explorer)
do not establish a minimum published package version.

## Select exact BindingDB monomers in ligand Decks (2026-12-24)

Keep the default ligand selection unchanged. An explicit BindingDB
monomer in `ligand_refs` selects `selected_ligand_records@2`. Require
UniChem to state that monomer and a standard InChIKey. A query label,
a parent or a matching PubMed citation cannot supply that identity.
Record unresolved and competing answers. Keep the original selection
rule for ChEMBL and CCD queries without monomers. The
[TcTIM comparison](CHECKPOINT.md#tctim-tested-forms-and-conjugate-acids)
also keeps conjugate acids separate from the Rhea participants.

## Link observations to the exact reaction compound (2026-12-16)

Keep the lightweight reaction reading available. The optional
[combined property](SOURCE_ACCESS.md#reaction-participants-and-ligands)
uses the same ChEBI identifier or supported record identities at the
same full standard InChIKey. A protein glossary can expose a conflict.
Require the original molecular assertions for a cross-database link.
Keep each site and each direct assay independent, even when the compound
and publication coincide. Each result retains the participant's own
direction and scope. A match cannot establish an assay location or a
mechanism of action.

## Cite the protein and reaction together (2026-12-16)

A [participant row](SOURCE_ACCESS.md#rhea-reactions) requires both
a retained UniProt reference on this protein and the exact Rhea record.
Keep original assertions about their respective subjects. Fetch each
identifier once and preserve separate molecule and direction contexts
when reading it. Scope roles to the directional reference that supports
them. A reaction participant alone supplies no measured binding or site
assignment. Acquisition stays optional and reversible.

## Read one Rhea record and resolve selected participants (2026-12-16)

Use the [structured Rhea graph](SOURCE_ACCESS.md#rhea-reactions) to
answer side, coefficient and direction questions. Preserve the
identity of the requested record and its master independently.
The same charged molecule can occur in multiple compartments.
Participant occurrences stay distinct even if both resolve to the
same molecular Card. Follow explicit ChEBI IDs only on request.
Keep the protein's stated references and physiological direction
unchanged. A separate Rhea read supplies no new organism-level claim.

## Keep reaction and direction references separate (2026-12-16)

Preserve the ordered UniProt cross-references for each reaction and the
references for each physiological direction. The former projection
retained only the first Rhea database identifier. Rhea component entries
and multiple main identifiers make that choice unsafe. Keep all entries
and expose a scalar only for one distinct reaction identifier. ChEBI
cross-reference order cannot establish reaction sides, a role at a binding
site or a measured activity. Resolving a side requires separate structured
support. See the [fixture checks](CHECKPOINT.md#uniprot-reaction-references).

## Separate publication access from interpretation (2026-12-16)

[Forgejo #15](https://git.uibcdf.org/MolI/sabueso/issues/15) keeps
abstract acquisition explicit and the bibliography projection text-free.
A prototype based on terms co-occurring in one sentence missed a relation
across sentences and matched an effect on a different target. It was
retired before publication. No such filter selects or excludes articles.

Revisit automated interpretation with an optional local language model
and independently annotated examples. Require verifiable passages,
exact entities, experiment scope, uncertainty, traceable model inputs
and measured precision and recall before considering adoption. Human
review and structured sources remain available independently.

## Cite effects at one deposited ligand site (2026-12-15)

`deposited_site_effects@1` reads the primary citation of each verified
RCSB ligand instance. A curator supplies the effect, text and locator.
The `site-effect@1` reference in a mechanism claim binds the component,
label asym ID, effect and exact deposit SourceAssertion on the protein
Card. The original contact rule supplies the residue context. Keep
assay measurements, stoichiometry and residue-specific effects separate.
A rebuild that changes the cited record leaves the claim unresolved.
The [TcTIM example](CHECKPOINT.md#deposited-sites-and-primary-publications)
separates publication discovery from human reading of the paper.

## Keep each ligand effect with its own experiment (2026-12-15)

`protein_ligand_effects@1` reads one row per source-stated inhibitor
or activator. ChEMBL contributes only the measurement of the stated
activity on the tested form. BRENDA supplies roles and shared references.
SABIO-RK constants require a unique link to the participant of that
entry. Keep variables among the conditions. A source-supported chemical
link permits displaying the ligand's independent sites beside a role.
It establishes neither a mechanism nor the site of the measured effect.
Keep unresolved identities separate and preserve unsupported or incomplete
context in the status. See the [TcTIM check](CHECKPOINT.md#tctim-ligands-and-activity).

## Trace a reported substitution through one explicit allele (2026-12-15)

`clinvar_feature_correspondence@1` requires a versioned human VCV,
one exact UniProt feature reference, a matching dbSNP identifier,
the preferred substitution and verified residue on the Card sequence.
Keep alternative expressions and disclose same-accession conflicts.
The original record and the UniProt feature remain independently cited.
`catalytic_variant_correspondence@1` additionally requires a whole
single-substitution label matching one stated alias and an observation
that mentions it and cites the curated publication. Preserve every
citation on that observation. A numbering decision cannot create,
remove or reinterpret a kinetic comparison. Never infer a sequence
offset or transfer a position from another isoform.

## Compare changes and sites on a verified reference (2026-12-15)

`protein_site_mutations@1` reads each retained change, reuses the
source-specific site mapping and intersects admitted canonical positions.
Require an exact match to the original residue string when stated. Keep the
full change, all separate site occurrences and the exact intersection.
Cite the change, reference, matched features, assays and any separate
ligand Card at their own pins. Read activity wording at change scope and
measurements at ligand scope. A positional overlap supplies no evidence
of a ligand-specific change in affinity or catalysis. Compute this view on
request without changing the stored Card or the functional report.

## Retain molecular identity and Deck occurrences across scope changes (2026-12-15)

`molecule_enrichment_scope@1` checks original UniChem statements and
the exact target record and key. Keep the initial molecular acquisition
as the projection floor. Re-select only touched fields after additions
or withdrawals. `deck_enrichment_scope@1` selects current Deck positions
or a molecular type. Reuse one read per exact input pin, detach repeated
members and rebind each retained occurrence to its new Card. Keep
deposition and candidate captures independent.

## Verify the dimension and context of each catalytic endpoint (2026-12-15)

`curated_catalytic_comparison@2` admits specific enzyme activity per
mass alongside turnover, catalytic efficiency and maximum rate. Compare
each parameter's physical dimension with the endpoint through PyUnitWizard.
Require identical reported units, names and parameter comments across
the pair. Preserve the original `sabio-rk:comparison@1:` reference grammar.
An incompatible older claim remains readable as unresolved. No stored
schema or claim changes. `conditions_scope="sabio_rk_entry"` limits those
fields to the provider record. A table footnote may concern a different
column in the same paper.

## Bind a catalytic comparison to three original statements (2026-12-15)

`curated_catalytic_comparison@1` checks a located literature claim plus
two original SABIO-RK parameter readings in that publication. Keep the
claim on `literature.claims` with two typed references in `about`. Each
reference binds a role, entry, parameter index and original assertion ID.
The derived reading is local to a curated Card. Keep a missing or stale
pair unresolved and never infer a comparison from co-publication.

## Change optional protein knowledge explicitly (2026-12-15)

A getter answers from the selected Card. `protein_enrichment_scope@1` maps
protein questions to optional reads, also used by direct effect queries.
`plan_enrichment` previews their scope locally. `enrich` acquires missing
parts and records shared requests. `prune` withdraws a request locally
and protects the remaining support. An explicit source removal releases
that source across requests. `refresh` rebuilds from the remaining scope.
Every change produces an independent Card, keeping earlier Deck members,
source assertions and historical snapshots reproducible. Pruning does
not erase retrieval archives. The first scope covers UniProt proteins
and the [listed requests](../docs/content/user/resolving.md#enrich-and-prune-a-protein-card).

## Preserve the scope of each binding observation (2026-12-15)

`protein_binding_sites@1` keeps source groupings, original axes and independent
ligand measurements. A PDBe-KB aggregate, a bound instance and an annotation
do not share an implied identity. Keep a site as a property row until a
source supplies a durable record with a use case for independent reopening.
`mutation_description_topics@1` indexes literal mentions, including negated
ones. `protein_interface_mutations@1` retains the whole SKEMPI comparison,
including partners and unmapped changes. Derive binding ΔΔG only under
`binding_ddg@1`. Assigning a catalytic effect requires separate support.

## Keep selected list limits on their original support (2026-12-15)

For [Forgejo #180](https://git.uibcdf.org/MolI/sabueso/issues/180),
retain an explicit ClinVar or gnomAD cut and its counts on the assertions supporting
the selected list. Apply the existing `knowledge_state@5` rule. A separate
request cannot change that list's state. Keep historical pins intact.
Check saved coverage and comparisons against the full original catalogue
or the extended frozen catalogue, independently of live enrichers.

## Read functional effects through the protein census (2026-12-15)

Use a common property name on Card, Deck, bound and direct reads. Keep
`functional_effects=True` for the whole view and the existing Card method
for compatibility. The projected role lists count original declarations.
Keep site support and identity links on their respective Card pins.
`protein_ligand_measurements@1` retains every admitted direct-target reading.
`protein_binding_affinities@1` selects its literal Kd and Ki endpoints.
Kinetic parameters stay on their own experiments. Changes retain
annotation-level support and the positional getter's placement limits.

A direct role query selects ChEMBL and BRENDA after verifying protein
identity. Requesting kinetics explicitly adds SABIO-RK under its terms.
A local reading can use all captured sources. Missing requested records
during replay limit the combined answer. Never turn omission into a
claim of absent activity.

## Delegate chemical representation to MolSysMT (2026-12-15)

[Sabueso #182](https://git.uibcdf.org/MolI/sabueso/issues/182) exposed
a direct toolkit import in native recognition predating the lookup PR.
Keep the [chemistry boundary](#computable-properties-are-recorded-not-computed-2026-09-23)
and the existing graph comparison rules. Use MolSysMT to read explicit
SMILES and write isomeric SMILES. When a record has atom map labels,
drop those labels from the serialized representation and ask MolSysMT
to canonicalize it again. The comparison supplies no computed property.
The original and delegated paths agreed on 290 distinct SMILES from the
retained ChEMBL, PubChem and CCD fixtures. Tests also cover isotopes,
charged hydrogen, stereochemistry, salts, labels and invalid input.

## Attribute effects to their original declarations (2026-12-15)

`protein_functional_effects@1` extends the selected ligand report locally.
Read activity regulation by assertion so that identical text on different
isoforms keeps distinct support. The change description and its references
belong to the entire feature. Preserve all statements, including explicit
null effects. A text fragment supplies neither a polarity nor a comparison.

Index ChEMBL actions, BRENDA enzyme roles and SABIO-RK participants
independently. Recheck the original records before indexing. Keep
opposing roles and unassigned measurements. Under
`sabio_rk_participant_parameters@1` require a native Species reference and
a unique literal stoichiometry, name and role key within the experiment.
A key has no meaning across experiments. No relationship to a UniProt
reaction or to an individual substitution follows from a shared EC,
paper, site or position.

## Keep SABIO-RK kinetics on the experimental construct (2026-12-15)

A protein component can lead to a kinetic entry involving several
accessions. The enzyme label alone cannot establish composition.
`sabio_rk_kinetic_entry@1` requires an explicit component, retains the
aggregate expression separately and reports unresolved composition.
Keep combined changes together. Parameter roles distinguish constants
from experimental variables. Preserve original units and the source's
own normalized columns in the assertion. A comparison requires further
support for the reference, reaction and conditions.

Only an explicit request adds `enzyme_kinetics` to the ligand report
under `protein_ligand_report@5`. Kinetic species names give no chemical
identity bridge. Keep the earlier report rules for previous scopes.
The HITS profile limits use to internal non-commercial research and
academic purposes. Use synthetic examples in Git.

## Keep Q-BioLiP sites at assembly scope (2026-12-14)

Use the paired page and export to preserve both ligand locators and
the full list of protein accessions. `q_biolip_assembly_site@1` admits
an interaction to an accession query only if that accession occurs
alone. This conservative rule leaves the chain assignment open.
`protein_ligand_report@4` adds Q-BioLiP observations by CCD ID and keeps
polymer sites separate. Previous report scopes apply when Q-BioLiP
was never requested. Preserve the source's relevance judgement
independently of ROAD geometry and primary bioactivity measurements.

## Keep ROAD geometry on the ligand instance (2026-12-14)

The [1SUX control](CHECKPOINT.md#tctim-ligands-and-activity) found
different residue sets for BTS B401. Keep the PDB axes, ligand locator,
binding and functional residues and original class together.
`protein_ligand_report@3` groups ROAD records via explicit CCD codes
only on request. Preserve every instance in `road_sites`. Older scopes
retain @1 or @2. Geometric class cannot supply the action index or a
binding measurement. Existing packet aspects do not request this table.

## Scope BRENDA roles to the linked enzyme (2026-12-14)

The [source review](pending_proposals/ligand_source_review.md) found
inhibitor records shared across enzymes and publications. Record only
links to the requested UniProt accession. `shared_references` gives the
intersection of the two reference sets. It cannot identify a particular
experiment. Keep BRENDA roles separate from site and assay records until
a source links the chemical identities. `protein_ligand_report@2` adds
these roles and their coverage on request. Other Cards retain @1.
For a selected field, respect a cut recorded in its own supporting
assertions under `source_metadata.truncated`. This applies the existing
`knowledge_state@5` partial-coverage rule to the new field. It preserves
the distinction between a selected value and a separate request report.
Existing knowledge packet aspects make no BRENDA request because none
asks for enzyme modulator roles.

## Bind a translation to the reported genome project (2026-12-14)

For [#179](https://git.uibcdf.org/MolI/sabueso/issues/179),
`wormbase_parasite_translations@1` indexes native rows by the returned
`species_id_key` and exact peptide token within a release. Keep every
contributing occurrence. A taxon, gene, family or description alone cannot
select a translation. The caller chooses a record. Only that record can
supply a [FASTA Card](../docs/content/user/sequence_candidates.md#find-translations-by-family-in-wormbase-parasite).
Keep the source receipts separate from the caller's declaration to the
offline Card reader.

## Separate archive matches from canonical entry checks (2026-12-14)

For [#178](https://git.uibcdf.org/MolI/sabueso/issues/178),
`exact_archive_sequence_match@1` retains each complete letter match and
the returned reference-list scope. Preserve the native absence of a key
on its source assertion. A shared taxon or archive accession never supplies
canonical identity. The existing candidate rule continues to require the
current record, matching accession and letters and the caller's taxon filter.

## Read activity on the tested form (2026-12-14)

`protein_ligand_report@1` uses Card entity links and supported
`same_as` assertions on supplied small-molecule Cards. A parent name,
assay value or common publication never transfers a site or an action.
Separate unresolved records and conflicting anchors. Index original
ChEMBL activity labels only after checking the activity and ligand.
Preserve endpoint types, inequalities, unquantified records and uncertain
measurement independence. The [example](CHECKPOINT.md#tctim-ligands-and-activity)
distinguishes structural, family and biochemical observations.

## Verify declared reference intervals by copy (2026-12-14)

For [#177](https://git.uibcdf.org/MolI/sabueso/issues/177),
use [`deposited_reference_interval@1`](SOURCE_ACCESS.md#deposited-construct-correspondence)
to bind a partial UniProt sequence to its explicit start, length, alignment
endpoints and independently supplied RCSB spans. Retain native numbering.
Never search for an offset. Preserve terminal insertions and expression
tags on the construct axis, even where a native group is observed.
The same declaration checks apply to a supplied BinaryCIF in both the
comparison and positional getters. Keep the complete sequence requirement
for RefSeq, where the deposited accession names another reference.

## Compare surface rows on a declared reference (2026-12-14)

For [#10](https://git.uibcdf.org/MolI/sabueso/issues/10),
`pisa_eppic_reference_residues@1` joins one verified partner at a time on
a UniProt position. Require the PISA entry pin, its deposited construct
and residue scheme, compatible EPPIC copies and full reference and
construct sequences. Use the EPPIC cluster's explicit serial-to-UniProt
map. Check representative numbering only on its own chain. Equal numbers
alone never authorize the join. Count positive burial over unique paired
rows only. Keep both provider values and every unmatched observation.
See the [receipt](CHECKPOINT.md#residue-correspondence-and-active-sites).

## Bind PISA-lite reports to the requested assembly (2026-12-14)

The [5ZFX control](CHECKPOINT.md#pdbepisa-assembly-identifiers-on-5zfx)
establishes that PISA 2.0 can reuse the nested `assembly.id` across deposited
assemblies. The [API schema](https://www.ebi.ac.uk/pdbe/api/openapi.json)
gives both fields a numerical description and leaves the internal numbering
convention unspecified. Match the outer ID exactly and preserve the inner
number as reported. Keep independent reads available even if association
with a deposited copy is unresolved.

For differing IDs use [`pisa_identity_dimer_binding@1`](../sabueso/core/pisa_scope.py)
only within the observed two-copy scope. Recheck the same declarations,
composition, operator, participants and contact labels on detached reopening.
Keep the rule on the derived interface relationship. Neither equal area nor
equal interface number establishes identity. Revisit broader compositions
and transformed copies with independent controls under
[Forgejo #176](https://git.uibcdf.org/MolI/sabueso/issues/176).

## Compare reported copies before interpreting interface calls (2026-12-14)

For the [source review](https://git.uibcdf.org/MolI/sabueso/issues/10)
use `pisa_eppic_asymmetric_unit_candidates@1` on a retained PISA
interface and a separate EPPIC annotation capture. Require a single
identity generator, distinct protein chains, consistent author and
original and generated asym labels in the reported contacts, and an
EPPIC entry stating no noncrystallographic symmetry operators. Check
both chain orders and explicit EPPIC identity and translation fields.
Return all compatible candidates in source order. Preserve their
method calls and link clusters to native assemblies separately from
the unit cell. An assembly ID, equal interface rank, similar area or
matching positive burial count supplies no independent copy identity.

This derived report attaches no new source assertion or relationship
to a Tile. It makes no assertion of identical coordinate revisions,
residue numbering, contact membership or biological function.
See [the 1TCD receipt](CHECKPOINT.md#eppic-and-pdbepisa-on-1tcd)
and the [pending ProtCID check](pending_proposals/protcid.md).

## Recognize native copies at the available source coverage (2026-12-14)

For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23), share the
recognition checks between direct and captured queries. Keep source
acquisition separate. Direct reads may request records, while the captured
getter searches the supplied pins. Never replace a failed assignment with
an unrelated structure search. Preserve the original membership and
the input assignment independently of the molecular property citations.

For a native compound with explicit chemical state, compare the isomeric
graph under `pubchem_isomeric_graph_ordinary_hydrogen@1`. Require the CID,
its isomeric representation and its link to the Card anchor from that
same source. For an explicit CCD code use the CCD's own link and check
available complete graphs under `ccd_stereo_graph_ordinary_hydrogen@1`.
An independent assignment can supply identity for incomplete input.
Broken connectivity or a contradictory representation blocks that use.
The native label `unknown` alone supplies no molecular identity.

For proteins, normalize primary accessions without collapsing isoforms
or revisions. Keep conflicting explicit and coordinate assignments
ambiguous. Require a lossless projection of ordered group names for
sequence candidates. Preserve the difference between searching a source
and checking a segment against a captured reference. Neither operation
merges two Cards by sequence.

## Keep the source identity of each reported interface (2026-12-14)

Use the existing Tile abstraction for a separately addressable interface.
The first format, `sabueso.pdbe_pisa_interface_tile@1`, names the PDBePISA
report by PDB entry, assembly and interface number. The pin fixes the
assembly capture. A second source may describe a different arrangement
under the same number. Keep distinct source subjects until their copies,
operators, residue axes and measurement definitions can be compared.
This leaves existing PDB entry, assembly, Card and Deck captures unchanged.

The [surface selection](../docs/content/user/sites_and_interfaces.md#keep-one-interface-as-a-tile)
uses `positive_pisa_residue_burial@1` for a strict filter on the reported
buried area. Preserve the complete participant rows and original source
assertions. Local geometry and comparison belong to the providers in
[TopoMT #195](https://git.uibcdf.org/MolI/topomt/issues/195) and
[BindingMT #117](https://git.uibcdf.org/MolI/bindingmt/issues/117).
Compare observables only when their methods and axes permit it.

## Verify deposited chains before interpreting differences (2026-12-14)

For [#174](https://git.uibcdf.org/MolI/sabueso/issues/174) and
[#175](https://git.uibcdf.org/MolI/sabueso/issues/175), keep one
[local operation](SOURCE_ACCESS.md#deposited-construct-correspondence)
for UniProt and RefSeq. Original statements, verified segments, residue
observations and a supplied MolSys each have distinct support. A shared
chain may participate in several operator occurrences. Keep all members
and let the consumer decide which assembly to use. No new sequence
alignment algorithm or identity merge is required.

## Keep reference histories optional and independent (2026-12-14)

For [Forgejo #14](https://git.uibcdf.org/MolI/sabueso/issues/14),
use [one explicit comparison](SOURCE_ACCESS.md#comparing-both-ends-of-a-reference)
to investigate discrepancies. Keep both native histories and their
limits independent. Current Card and Deck reads require no archive
requests. Recording a current result remains the usual way to preserve it.

## Compare PDB reference segments within a model audit (2026-12-14)

For [Forgejo #14](https://git.uibcdf.org/MolI/sabueso/issues/14),
`pdb_reference_segments_comparison@1` uses one PDBML model audit and
the exact headers selected by release day. A base UniProt accession
selects only the deposit's matching UNP references. Preserve the
reference and alignment statements, including repeated and disjoint
segments. Compare entity, author and database numbering separately.
Local join keys and row order carry no cross-revision identity. Missing
support keeps the comparison unknown. Leave coordinate interpretation
and independent UniProt release history outside this rule.
[Controls](CHECKPOINT.md#comparing-pdb-reference-segments)

## Compare supported UniProt annotations across two days (2026-12-14)

For [Forgejo #14](https://git.uibcdf.org/MolI/sabueso/issues/14),
`unisave_annotation_comparison@1` uses one release history for both
cutoffs. Compare canonical letters or the literal chain ranges that
UniProt reports for a named PDB accession. Preserve both observations
even when they share a statement ID. A Boolean requires two unambiguous
values inside the recorded release history. A missing annotation cannot
establish a deletion. A changed annotation cannot establish a coordinate
change. The comparison is derived and leaves Cards and Tiles unchanged.
[Scope](SOURCE_ACCESS.md#comparing-unisave-annotations)

## Select a UniProtKB entry by first release day (2026-12-14)

For [Forgejo #14](https://git.uibcdf.org/MolI/sabueso/issues/14),
`unisave_entry_as_of@1` selects within the returned history of one
primary accession. Use entry release dates independently of sequence
versions, retrievals and local save times. Preserve the date span, the
next row and the index digest. Only a verified matching flat file can
supply historical content. Missing files leave the selection intact.
The final row covers its stated releases and leaves later activity
unknown. Keep replacement accessions separate.
[Controls](CHECKPOINT.md#uniprotkb-entries-by-release-date)

## Select PDB revisions by release day (2026-12-12)

For [Forgejo #14](https://git.uibcdf.org/MolI/sabueso/issues/14),
`pdb_revision_as_of@1` selects the final model row released by the end
of a calendar day in one verified PDBML history. Choose the highest
model ordinal among same-day revisions. Preserve the following row to
show the time boundary. After the final row, state the last recorded
scope. Preserve the selected revision when its file is missing. Only a
matching audit prefix can supply an earlier entry. The result is derived
and leaves Cards, Tiles and local save history unchanged.
[Checks and examples](CHECKPOINT.md#pdb-revisions-by-release-date)

## Verify one named PDB header independently of its directory (2026-12-12)

For [Forgejo #14](https://git.uibcdf.org/MolI/sabueso/issues/14),
read coordinate-free PDBML through the RCSB mirror. A directory advertises
files, a header records revisions, and only a verified response supplies
the requested metadata. Require the requested major and minor to match
the last model audit row. Never fill gaps with another file or current
GraphQL, REST, UniProt or coordinate data. Keep original gzip and expanded
XML identities separate. The existing PDB Tile and molecular Deck remain
unchanged. See [original controls](CHECKPOINT.md#exact-pdb-revisions).

## Scope a supplied protein reference to its record (2026-12-11)

[Forgejo #173](https://git.uibcdf.org/MolI/sabueso/issues/173) uses
`supplied_fasta_record@1`. The subject is `supplied_fasta:<sha256>`.
Hash the canonical JSON of the source reference, release, declared
artifact hash, record identifier, original record hash and declared
taxon, including nulls. The sequence hash verifies normalized letters.
Equal letters cannot merge records. The same label on changed bytes
also yields a distinct reference. Unselected records stay outside the
Card. Keep supplied sequence and caller-declared taxon support separate.
Applications choose whether a supplied reference is appropriate. Leave
authority identity, canonical sequence and assembly scope unresolved.

## Follow an explicit UniProtKB entry version (2026-12-11)

[Forgejo #14](https://git.uibcdf.org/MolI/sabueso/issues/14) starts
historical provider access with one verifiable UniSave record. Accept
the native entry version cited on a UniProt assertion. Reject an
explicit unknown, mismatched primary accession or unverifiable record.
The service release, entry version, sequence version, retrieval time
and local save are independent. Preserve the original response, hash,
native dates and source statement. Leave existing Cards unchanged.
Historical flat files and current JSON have different section shapes.
Only the explicitly parsed sections carry structured projections.
See [source access](SOURCE_ACCESS.md#exact-uniprotkb-entry-versions).

## Compare a captured property across local revisions (2026-12-11)

For [Forgejo #14](https://git.uibcdf.org/MolI/sabueso/issues/14),
`stored_property_comparison@1` selects two local revisions from one
Card history, then reads both verified pins with the same current
`Card.get` implementation and captured source policy. Record the
resolved revision numbers and pins. Local save time, assertion retrieval
time, source version and native sequence or entry revisions have distinct
meanings. A date can only select a local save.

Compare the getter's stated values only when both statuses are `known`.
Preserve units and list order. Retain partial readings, coverage gaps and
conflicting alternatives. Compare coverage by status, reason and the
multiset of coverage rows excluding the top-level release label. Compare
the cited SourceAssertions, including alternative support, by ID and
full stored content. Report changes to retrieval time alone separately.
An assertion present on one side alone describes the support for that
reading. No correspondence between different IDs or provider-side
withdrawal follows. Keep the comparison derived and leave storage,
Card schemas, packet mappings and whole-Card comparison rules unchanged.

## Group only declared copies and withhold unsupported summaries (2026-12-11)

For [Forgejo #129](https://git.uibcdf.org/MolI/sabueso/issues/129), Diego
adopted `measurement_identity@2` for new activity and ligand answers.
The [six retained cases](pending_proposals/measurement_correspondence_review_20261104.md#review-record)
record the basis and limits. Matching values and publication can suggest
correspondence. They cannot identify one measurement. Only an unambiguous
declared copy link joins records. Each included original can contribute to
the summary. A group of copies alone stays inconclusive and retains its
individual values, bands, missing qualifiers and source support. Keep
`bioactivity_class@4` and the separate target-scope decision below.

Use packet mapping @18 and keep @17 fixed to measurement @1. Explicit
measurement @1 replays the old grouping and fallback. On reopening a saved
activity question, use the verified root's grouping and target scope for
the same subject and adapter. If that root is unavailable, inherit each
policy only when all relevant selections agree on it. Otherwise keep the
historical reader's default for that policy. Require exact saved requests.
Preserve the frozen wire descriptors and original scientific predicates.

## Require a confirmed original for copied direct activity (2026-12-11)

For [Forgejo #129](https://git.uibcdf.org/MolI/sabueso/issues/129), Diego
selected the existing `bioactivity_target_scope@2` rule for new direct
answers. A copy cannot establish direct assignment when its retained
original is indirect or cannot be uniquely resolved. Keep the reason,
assignments and original support. Explicit `include_indirect=True` opens
the complete population. Explicit @1 reproduces the old filter.

Use this scope for native views, ligand crossings, live exploration and
new `packet_aspects@17` answers. Keep older packet mappings and saved
scientific predicates fixed. Resolve an omitted target policy during saved
navigation from the verified activity root for that subject and adapter,
then from a sole retained scope. Otherwise preserve the historical default.
Explicit options must match a retained request. This decision covers
eligibility only. Keep `measurement_identity@1` and `bioactivity_class@4`
and the [separate review of summaries](pending_proposals/measurement_correspondence_review_20261104.md#review-record).

## Compare like molecular subjects and expose direct flags (2026-12-11)

After the [audit](GLOBAL_AUDIT_20261211.md), apply the same type check to
both operands of native knowledge comparison under both rule versions.
Allow pairs of the same declared molecular type. Reserve residue mapping for
proteins. Literal field comparison remains available across types. Keep
the existing direct routes in the property registry as the single source
for discovery, validation and the user reference. Selecting `direct=True`
lists admissible requests without making source calls.

## Keep annotation dependencies separate from independent support (2026-12-11)

[Forgejo #172](https://git.uibcdf.org/MolI/sabueso/issues/172) adds
`Card.annotation_support(field_path)` as a derived reading at the original
Card pin. [The mapping](../docs/content/user/sites_and_interfaces.md#which-statements-share-a-source-or-a-rule)
interprets only the listed ECO codes and records its version and table.
Each assertion retains its original metadata and molecule restriction.
Named dependencies allow clients to recognize repeated references across
Cards. A shared reference establishes neither experimental independence
nor eligibility. Praxis owns selection. Existing getters, serialized
Cards and oligomer explanations keep their original representation.

## Use typed comparison for new native calls (2026-12-11)

[Forgejo #127](https://git.uibcdf.org/MolI/sabueso/issues/127) adopts
`card_knowledge_diff@2` in `Card.compare_knowledge` and its underlying function.
Python scalar equality can merge distinct observations and item order can
hide ambiguity. The typed rule keeps units, original sources and competing
candidates. It compares stored representations without converting units.
The [caller review](pending_proposals/card_knowledge_comparison_exploration.md#default-compatibility-review-2026-12-05)
documents the change in result shape and group counts. Consumers can select
`comparison_rule="card_knowledge_diff@1"` during migration. Keep saved results,
Card schemas and the distinct measurement correspondence decision unchanged.

## Keep repository files and search matches independently pinned (2026-12-11)

[SWISS-MODEL #170](https://git.uibcdf.org/MolI/sabueso/issues/170)
binds a catalogue occurrence to a checked file hash. A mutable link can
yield new bytes. Preserve the native entry and per-chain declarations,
the file and its time separately. [RCSB #171](https://git.uibcdf.org/MolI/sabueso/issues/171)
keeps sequence matching outside Card relationships. Sending a sequence
requires an explicit decision. A second request by identifier resolves
an entity against its own PDB revision and assemblies. Consumers decide
whether to admit a candidate. See the [source contract](SOURCE_ACCESS.md#existing-models-and-sequence-search).

## Verify legacy Card content before interpretation (2026-12-11)

[Forgejo #131](https://git.uibcdf.org/MolI/sabueso/issues/131) joins
the historical #157 and #182 cases. The Card hash covers literal
relationships and the serialized glossary. It excludes the derived
quantity seal. This permits a complete seal on the next write while
retaining the original snapshot identity. A changed glossary would
change the identity, so the reader preserves the exact old projection
only for the unchanged state. Live entity lookup always uses typed inputs.

Allow the narrower historical columns and original glossary only after
matching the original pin and verifying their respective historical
rules. Recheck the rebuilt content against the pin. A matching pin
cannot excuse a failed original seal or a made-up glossary. A migration
performs the same intake before recording any conversion. No automatic
migration or recovery by guessing a version from an input filename.
See the [reader contract](SCHEMA.md#historical-card-integrity).

## Keep RefSeq structural references separate from identity (2026-12-11)

An exact RefSeq protein Card may hold its sequence and locus without
any structural links. The `XP_628120.1` XML has no PDB or active UniProt
pointer. NCBI [ELink](https://www.ncbi.nlm.nih.gov/entrez/query/static/entrezlinks.html)
returns a protein-to-MMDB reference. [MMDB](https://www.ncbi.nlm.nih.gov/Structure/MMDB/docs/mmdb_help.html)
can relate records through gene or sequence equivalence. This supports
entry discovery for reading, with chain correspondence still open.

`refseq_structure_references@1` binds a detached report to an existing
Card snapshot. It preserves the ELink set and a separate MMDB assertion
for each PDB accession. For predicted models it requires a literal,
versioned RefSeq cross-reference and a unique matching AlphaFold DB
pointer on the active UniProtKB entry. An isoform-specific reference
stays on its own axis. The returned model metadata retain UniProt axes.
No link adds molecular equivalence, assigns a chain, changes the Card,
opens a Tile or selects a template. The [access contract](SOURCE_ACCESS.md#refseq-structural-references)
records scope and failure handling.

## Anchor exact RefSeq protein Cards to their accession and version (2026-12-11)

`refseq_accession_version@1` returns the exact protein sequence and source
annotations for a requested accession.version. Missing records and
declared replacement or withdrawal have separate outcomes. A record for a
different version cannot stand in for the requested sequence.

`pdb_refseq_construct_comparison@1` requires a pinned PDB entry capture.
Matching deposited taxon, locus and full reference sequence gives a
construct comparison on the declared chain axes. The original UniProt
reference and its independently retrieved lifecycle have separate
SourceAssertions. Molecular equivalence and selection of a structure need
their own evidence. [Sabueso #168](https://git.uibcdf.org/MolI/sabueso/issues/168)

## Keep AlphaFold DB complex rows and native confidence axes (2026-12-11)

The provider groups explicit complex search results by declared entry and
version. Each model retains every original chain statement and separates
the coverage of those statements from the declared composition. The
default lookup keeps its monomer scope and trace.

The confidence Tile checks the native export's chain order and residue
spans against ModelCIF label axes. It retains both PAE directions and
maps known directional pair scores through unambiguous native ModelCIF
metric suffixes. The original metric rows remain accessible. Praxis owns
model admission.
[Sabueso #167](https://git.uibcdf.org/MolI/sabueso/issues/167)

The provider opens selected versioned artifacts in a context that owns the
temporary paths. It verifies each supplied digest and binds the artifacts
through the confidence reader before returning the Tile and manifest.
The same provider access uses retrieval archive recording and replay.
The interface result carries global ipTM separately from directional
pair metrics.

## Keep construct disclosures and publication scope tied to the deposit (2026-12-11)

`pdb_deposited_construct_differences@1` retains the original archive rows
for the exact PDB entry revision. Deposited reference positions and residue
identifiers remain available when a canonical projection is missing.
Header availability and the presence of declarations have separate states.

`pdb_assembly_corroboration@1` keeps a located publication paraphrase as a
SourceAssertion. A separate reviewed mapping identifies the assembly and
revision and gives the comparison scope. A statement about stoichiometry
supports a count. A mapping to specific occurrences requires the operator
tuples and a note explaining their basis. The comparison retains conflicts,
and the archive declaration remains available alongside it.
[Sabueso #165](https://git.uibcdf.org/MolI/sabueso/issues/165) ·
[Sabueso #166](https://git.uibcdf.org/MolI/sabueso/issues/166)

## Expose source-backed structure inputs for Praxis (2026-12-11)

`assembly_candidates@1` reads biological assembly declarations against
the revision-matched deposited inventory. It preserves operator tuple
order and member identity. Ligand absence requires a complete inventory.
Praxis owns ranking and MolSysMT owns coordinate construction.

`sabueso.prediction_confidence_tile@1` binds a single supplied prediction
to explicit artifact digests. The native fields support each score and
axis. Model versions, sample and rank retain their declared basis. PAE
reads recheck the artifact digest and preserve row and column orientation.
[Sabueso #163](https://git.uibcdf.org/MolI/sabueso/issues/163) ·
[Sabueso #164](https://git.uibcdf.org/MolI/sabueso/issues/164)

For an AlphaFold 3 summary without `chain_ids`,
`af3_summary_token_chain_order@1` uses the order defined by the exporter's
full confidence token chain list. It verifies that order against every
directional PAE minimum within the two exports' precision. Both artifacts
belong to the same supplied sample. A summary without sufficient
axis data can still report its global scores.

## Distinguish deposited protein copies from canonical residue placement (2026-12-10)

`deposited_molecule_groups@2` admits a molecule-only assignment under
`deposited_accession_coverage@1` when the verified archive and entry name
one UniProt accession, and their ordered, disjoint alignment spans pair
one-to-one. Each archive span must fit inside the corresponding RCSB span
with the same reference offset. Both declarations remain visible under the
original label asym ID. Residue placement retains its exact-span requirement.
[Sabueso #128](https://git.uibcdf.org/MolI/sabueso/issues/128)

## Bind an extracted protein fragment to its coordinate source (2026-12-10)

`pdb_coordinate_fragment_correspondence@1` requires an explicit deposit file,
the matching entry revision and one verified extraction. It projects the
parent chain's canonical positions onto local group indices only after
checking its whole-group membership, atom identities and coordinates.
Ambiguity on the parent axis carries through the projection. Molecular
identity and reported sites keep their original sources.
[Sabueso #128](https://git.uibcdf.org/MolI/sabueso/issues/128)

## Per-call provenance for Card lookup and matching (2026-12-10)

`get_card` and `Card.find_in` declare one operation each in Recorda's
`scientific_analysis` profile. Sabueso supplies bounded scientific summaries
and exact references to captures. Recorda owns session selection, journals,
filtering and operation views. The default keeps native results and joins an
active session when present. `return_recorda=True` returns the native result
and its view. Scientific status and operation lifecycle status are independent.
[Sabueso #162](https://git.uibcdf.org/MolI/sabueso/issues/162) · [MolI #99](https://git.uibcdf.org/MolI/MolI/issues/99)

## Verify alternate observations and separate sequence compatibility (2026-12-09)

`Card.find_in` verifies alternate observations on the MolSysMT site axis against
the original archive. Sequence mode measures local compatibility with one
captured canonical reference. Auto mode keeps that interpretation separate from
deposited assignments and assembly membership. The default remains deposited
verification. [#160](https://git.uibcdf.org/MolI/sabueso/issues/160) · [#161](https://git.uibcdf.org/MolI/sabueso/issues/161)

## Locate protein copies and represented deposited assemblies (2026-12-08)

`Card.find_in` compares a loaded native system with source-associated deposited
coordinates. It resolves native indices through the entry revision and the
polymer-to-UniProt cross-reference. An assembly grouping further requires the
deposited generator membership and represented operator occurrences. Incomplete
or conflicting correspondence has a detailed outcome. [Sabueso #159](https://git.uibcdf.org/MolI/sabueso/issues/159)

## Resolve enzyme synonyms from a supplied BRENDA release (2026-12-08)

Sabueso indexes exact synonyms in a user-supplied official BRENDA JSON release.
`brenda_protein_synonym@1` uses the source's synonym-to-protein link and
UniProt accession within the requested scope. The result records the native
row, its citation, release, location and input checksum. A bare name with
multiple linked accessions yields explicit candidates. [Sabueso #158](https://git.uibcdf.org/MolI/sabueso/issues/158)

## Build a molecular Card from an identifier or an organism-scoped name (2026-12-08)

`get_card` returns one molecular Card through the existing `resolve` route.
Failed resolutions retain their decision and candidates. A protein name and
organism query uses the UniProt protein-name index, including source short names.
For example, `TIM` resolves within *Trypanosoma cruzi* and *Trypanosoma brucei* to
their respective reviewed entries. The local reference-alias table was withdrawn
in favor of search against provider annotations.
[Usage](../docs/content/user/resolving.md#get-one-molecular-card)

## Expose quaternary properties through the molecular getter (2026-12-08)

The protein census exposes `oligomeric_state`, `biological_assemblies` and
`interfaces`. Exact subunit labels retain the original source text and
`literal_oligomeric_state@1`. PDB declarations preserve the deposited assembly
scope and PDBe-KB records retain partner residues and their PDB occurrences.
An assembly Tile can explicitly capture source-specific PDBePISA summaries and
numbered interfaces alongside the original RCSB declaration. The source capture
has its own citations and restores from that assembly's pinned reading.
[Quaternary properties and PDBePISA](../docs/content/user/sites_and_interfaces.md#oligomer-and-interfaces)

## Read properties directly from a molecular system or clues (2026-12-08)

`sab.get` accepts MolSysMT molecular forms and a separate `hints`
mapping. Molecular results follow selected copies in native order. A clues-only
lookup answers for one search subject. Candidate records retain their own
annotations and measured chemical forms retain their individual observations.
The direct route shares the captured getter's property definitions, source
citations and output modes. [Five decisions and acceptance cases](MOLECULAR_QUERY_API_DRAFT.md#direct-molecular-property-lookup)

## Verify native protein correspondence from the deposited Deck (2026-12-08)

A freshly built PDB Deck can retain its original BinaryCIF for comparison with
an independently loaded MolSys. MolSysMT acquires and reads the model. Sabueso
verifies the revision, atom and coordinate correspondence and applies the source's
entity-to-UniProt declaration. An exact sequence match without this support
remains a candidate. The detailed getter reports its Card pin and source
assertions. The original model is a runtime input to the Deck query.
[Molecular correspondence contract](MOLECULAR_QUERY_API_DRAFT.md#linking-a-card-to-a-molecule)

## Define the scientific getter through a property census (2026-12-07)

Every molecular Card type and every Tile kind has a census of queryable
properties, including an explicit empty census when appropriate. The census
defines what a caller can ask, and the captured source assertions determine
what Sabueso can answer. The plan makes that census locally discoverable,
validates each request in its declared scope and tests discovery, direct
getters, bound queries and family shortcuts together. Mixed collections
preserve a slot for each occurrence.

The planned getter accepts declared aliases through ArgDigest and reports
misspellings with a suggestion when one is clear. The initial protein keyword
is `canonical_sequence`, with `canonical_sequences` as its plural spelling.
Bare `sequence` leaves the choice of canonical, isoform or deposited sequence
ambiguous. [Census plan and acceptance criteria](MOLECULAR_QUERY_API_DRAFT.md#queryable-property-census)

## Expose each source's results independently of Cards and Tiles (2026-12-06)

Each database or online service should have a public Sabueso module with
focused data getters and a hierarchical object for the complete accessible
resource. The same source-specific parser serves those two interfaces and
the knowledge mappings. The resource exposes its native fields, source
locations and acquisition coverage. The first application is the RCSB entry
reader used by the PDB Tile and molecular Deck. [Source access design](SOURCE_ACCESS.md#public-exploration-of-a-source-result-planned)

## Resolve molecular identities from a supplied MolSys in Sabueso (2026-12-06)

MolSysMT exposes what a supplied system contains and provides operations to
compare sequences and chemical graphs. Sabueso uses those observations to
search reference sources, evaluate candidates and record the basis for a
molecular Card. An unresolved entity keeps its local Card and candidates.
The Deck occurrence retains the observed chains or chemical state. A resolved
protein Card can list its known PDB entries while the origin of the supplied
system remains unspecified. [Native identity plan](pending_proposals/pdb_entity_deck.md#responsibilities-of-sabueso-and-molsysmt)

## Cards, Decks and Tiles (2026-12-05)

Reserve *Card* for a molecular entity and *Deck* for a collection of molecular
Cards. Use *Tile* (Spanish *ficha*) for a structured, reusable knowledge unit
with its own subject, such as a disease or a PDB entry. A Card can link to
several Tiles, and several Cards can link to the same Tile. Either subject can
be the starting point for reading the association.

A Card can list the associations supported by its capture. A related
Card or Tile is opened on request or when a query needs data beyond that
capture. The same rule applies to further links from the opened object.
[Association scope](pending_proposals/card_deck_tile_transition.md#when-to-open-a-related-card-or-tile)

The current disease resolver and saved disease readings use Cards. The
[transition plan](pending_proposals/card_deck_tile_transition.md) identifies
the compatibility work. The [PDB entity Deck](pending_proposals/pdb_entity_deck.md)
is the first proposed application of this vocabulary.

## Share resolved Cards across Deck input routes (2026-12-05)

`get_deck(pdb_id)` and `get_deck(molsys)` use the same molecular Card ID
when both resolve the same entity. Identical Card content gives an exact
shared pin. A protein Card holds the canonical sequence and links its
known PDB entries through `has_structure`. The Deck retains the context
of each occurrence, including the requested entry and its declarations or
the observed chains and sequences in the supplied MolSys. A local Card
represents an entity whose external identity is unresolved.

On 2026-12-06 we agreed to use the requested PDB entry as a source during
Card construction. A new molecular assertion or additional support for a
Card relationship yields a distinct revision under the same ID. Experimental
facts stay on the PDB Tile and chain mappings on the association. A later
lookup can add that context to a MolSys reading. The original MolSys Deck
still records its deposit of origin as unspecified. [Entity Deck plan](pending_proposals/pdb_entity_deck.md#shared-cards-and-structural-context)

## Use `pdb_id:` for PDB entry queries (2026-12-05)

Document `pdb_id:<accession>` as the explicit PDB entry query in `resolve()` and
in the planned `get_deck()` route. Accept `pdb:` and `pdbid:` as compatibility aliases. The
resolved source record uses the existing `pdb:<accession>` reference in Cards,
relationships and saved readings. [Sabueso #156](https://git.uibcdf.org/MolI/sabueso/issues/156)

Use the [PDB entity Deck plan](pending_proposals/pdb_entity_deck.md) for the text
and MolSys inputs. The matching provider alias proposal is tracked in
[MolSysMT #717](https://git.uibcdf.org/MolI/molsysmt/issues/717).

## Use the entity investigation rule for new ligand groupings (2026-12-01)

Use `ligand_investigation_flag@1` by default in the live Card grouping and
explanation methods and in the Explorer's ligand investigation reading.
At least one supported positive declaration yields true. A negative requires
every retained declaration to be explicitly negative and supported. Other
retained groups are unknown. Show the conflict and source locations when
positive and negative declarations coexist. Keep the original instance-score
rule `@2` explicitly selectable.

The approved default applies when calculating a new investigation result.
Original comparisons and crossing contexts remain available as the inputs to
those results. Existing packet mappings and saved verifiers keep their own
flag semantics. Reopening a saved investigation reading uses its stored rule
and exact Back trail. [Sabueso #125](https://git.uibcdf.org/MolI/sabueso/issues/125)

## Keep first-time ligand preparation behind a verified development renderer (2026-11-30)

Use the opt-in renderer for a first drawing from a single retained CCD
declaration. Keep exact document comparison for BTS and PGA. With the opt-in
renderer, the worker reply must match the current request and qualified
provider profile before the application submits it to the renderer's own
validator. Revisit admission when the provider delivers a supported artifact.
[Experimental application receiving](pending_proposals/interactive_2d_component_0160.md#receive-a-first-drawing-through-explorer)

The same opt-in route accepts the exact staged Conda layout from provider
`8a602281b132` by manifest and resource hashes. The staged result supports
local receiving until a new package can be qualified by the provider.
[Conda prefix receiving](pending_proposals/interactive_2d_component_0160.md#receive-the-renderer-from-staged-conda-resources)

## Admit the public PGA preparation profile (2026-11-30)

Bind the provider document to the exact public fixture-derived PGA Card and
its retained CCD declaration. Use the existing revision-bound worker and
require an exact result for each admitted profile. Keep the source capture
and drawing distinct. The original BTS ZIP supplies the verified rendering
module and its existing profiles.
[PGA receiving](pending_proposals/interactive_2d_component_0160.md#prepare-a-second-retained-ligand-without-a-desktop-session)

## Admit the updated private 1BRS overlay (2026-11-30)

Accept the exact linked 1BRS manifest delivered by MolSysSketcher
`6db9253b6e1f` alongside the original manifest. The Deck binding must match
the actual manifest digest. The Card, source assertion and occurrence checks
still govern when the service offers the preview. Use the updated overlay
for the next native lifecycle receiving.
[Headless admission](pending_proposals/interactive_2d_component_0160.md#admit-the-updated-1brs-overlay-in-the-reading-service)

## Admit the updated private MolSysSketcher worker for BTS (2026-11-30)

Use the worker delivered in MolSysSketcher commit `152737795d4e` for the
optional BTS preparation route. The updated worker returns typed JSON input
refusals and produces the same accepted BTS document. Pin the delivered
zipapp and keep the Explorer's exact retained source and result checks.
Offering the earlier zipapp shows the refusal alongside the retained drawing.
[Delivery and receiving](pending_proposals/interactive_2d_component_0160.md#receive-the-updated-worker-from-a-private-wheel)

## Defer native Windows and macOS testing (2026-11-30)

The maintainer defers native Windows and macOS testing indefinitely because
neither environment is available for this work. Continue 0.16.0 Explorer
development and automated receiving on Linux in `MolI_dev@3.14`. Resume each
native test route when an execution environment is available and the maintainer
resumes it. Record that platform's result in
[Sabueso #126](https://git.uibcdf.org/MolI/sabueso/issues/126).
Public candidate qualification and support decisions remain under S6.4.
[Current Explorer plan](pending_proposals/interactive_implementation_0160.md#resume-here)

## Defer interactive testing with participants (2026-11-28)

The maintainer defers interactive testing with participants. Keep the
[unaided review tasks](pending_proposals/interactive_researcher_review_0160.md#short-follow-up-on-opening-and-returning-to-a-source)
for resumption. Continue automated workspace and provider receiving under
[Forgejo #124](https://git.uibcdf.org/MolI/sabueso/issues/124). S6.1 remains
partial and requires actual use observations when the review resumes.

## Reuse retained Deck sources in workspace files (2026-11-25)

Under [Forgejo #124](https://git.uibcdf.org/MolI/sabueso/issues/124), use
`sabueso.explorer_workspace@2` for an exact retained Deck member overview
and its sources page. Keep the Deck's native packet, source links and
explanations under their existing verifier. Bind the application position
to the exact occurrence and check the original view handles and page offsets
on receiving. Other save paths retain their original component representation,
and original workspace @1 files remain independently readable. This decision
keeps the current transport and receiving limits.
[Retained Deck sources](pending_proposals/interactive_workspace_reader_scope_20261124.md#save-large-deck-source-pages)

## Keep indexed workspace reading opt-in (2026-11-24)

Under [Forgejo #124](https://git.uibcdf.org/MolI/sabueso/issues/124), use the
read-only derived index to measure on-demand navigation. The current complete
reader remains the ordinary opening and saving route. The indexed Deck opens
quickly, and the first large Card still requires around 30 s of whole-packet
verification. Advance smaller independently verifiable scopes before selecting
default use or a portable writer. Preserve the exact original format as the
compatibility reference. [Prototype results](pending_proposals/interactive_workspace_lazy_loading_20261124.md#received-scopes-and-timings)

The 2026-11-27 operational review confirms this choice for the current
prepared reader. Linux Qt receives the public Deck through a complete
opening and a prepared reopen, then saves and returns from the exact
Sources page. Automated recovery covers an invalid local cache and an
invalid original. Default use requires broader workload, provider and
unaided researcher observations.
[Operational review](pending_proposals/interactive_workspace_reader_scope_20261124.md#operational-review-of-prepared-reading)

## Use 0.16.0 as the internal inspection milestone (2026-11-24)

Under [Forgejo #124](https://git.uibcdf.org/MolI/sabueso/issues/124), use the
first inspectable Card and Deck explorer as the development milestone. The
private Forgejo tag `0.16.0` selects
`6e504683a91d60ffa44ea65b7bcac61cfc1eccb5`. The received scope is Linux Qt in
`MolI_dev@3.14`, retained knowledge and exact navigation, the pinned BTS drawing
handoff, and workspace save, reopen and controlled close.
See the [guided walkthrough](pending_proposals/interactive_researcher_review_0160.md#first-guided-researcher-walkthrough--2026-11-24)
and the [exact-source receipt](evidence/interactive_development_milestone_0160_20261124.json).

[Forgejo #125](https://git.uibcdf.org/MolI/sabueso/issues/125) remains an explicit
limitation of the inspected scope. The grouped ligand investigation flag can
depend on occurrence order. [Forgejo #126](https://git.uibcdf.org/MolI/sabueso/issues/126)
retains platform requalification and support review. The development checks
cover the tested Linux desktop path. Public release and distribution retain
their own exact-source, platform and artifact gates under S6.4. The accepted
functional 0.15.0 milestone still has its separate delivery record.

Continue startup, persistence and recovery work from this baseline. The saved
component verification phase is the first performance target. Further interface
work will use concrete observations from later researcher exercises.

## Include source-linked ligand 2D in the independent review (2026-11-23)

Under [Forgejo #124](https://git.uibcdf.org/MolI/sabueso/issues/124), rehearse
the public BTS route in the existing Qt explorer. Hold the independent
researcher session until MolSysSketcher supports a source-linked read-only
ligand view in Sabueso. The research task will connect the drawing, retained
activity and original source. See the
[walkthrough and review plan](pending_proposals/interactive_researcher_review_0160.md)
and [provider requirements](pending_proposals/interactive_2d_component_0160.md).

## Resume internal development through Forgejo and MolI_dev (2026-11-19)

Follow the maintainer's selected Forgejo origin and `MolI_dev@3.14` environment.
Preserve the two unpublished commits and Forgejo's issue-migration commit as
distinct history, and receive necessary local originals/evidence without
rewriting their scientific producer records. Keep the previous fixed cohort as
a separately labelled comparison rather than the default environment. Use the
new internal continuation thread while inaccessible GitHub records retain their
original identity and recovery status. GitHub publication and established
release/hosted gates are not resumed by this decision. See the
[workspace handoff](FORGEJO_HANDOFF_20261119.md).

## Guard normal close with complete-workspace state (2026-11-16)

Under #154, follow the accepted provider-independent sequence by protecting
normal Qt close using the service's operational complete-workspace status.
Individual reading/layout saves do not clear it. Keep save/discard/cancel
explicit, leave failed saves open and exclude pending source results rather
than acquiring/adopting them during closing. Preserve bounded owned signal
shutdown through callback invalidation and the WebEngine base close handler.
This is not crash recovery or a saved-format change. See the
[scope and receiving](pending_proposals/interactive_workspace_close_0160.md).

## Keep fixed-provider explorer development in an owned overlay (2026-11-16)

Under #154, proceed with the received MolSysMT correction through a
component-owned editable overlay and a checked launcher. Preserve the shared
prefix/clone pause and the canonical workspace owner's migration route. The
launcher verifies actual source/import/native and selected dependency identities;
it neither installs/upgrades providers nor falls back to the active interpreter.
Retain the owned environment with an owner/review trigger and retire disposable
build scratch after receiving. This is a local development route, without a
public provider minimum or new platform/release claim. See the
[workspace scope and receiving](pending_proposals/interactive_development_workspace_0160.md).

## Prepare native packets in memory and verify at publication (2026-11-15)

Under #153/#154, separate private Card/Deck packet preparation from publication.
Enclosing composition reuses those unverified packets with the former canonical
JSON boundaries. Every public save independently restores its complete envelope
before creating the destination's temporary file; all native component, focal,
navigation, byte/logical and atomic checks remain mandatory. Do not introduce a
validation-bypass flag or global cache. Keep original formats and scientific
verifier bodies fixed. See the [receiving and cost observations](pending_proposals/interactive_workspace_cost_0160.md).

## Continue Sabueso independently of the separate 2D team (2026-11-15)

The maintainer assigns MolSysSketcher implementation to another team after its
design review. Its owned TypeScript scene and equal molecular/interaction pillars
supersede the initial visual-toolkit comparison direction below. Keep Sabueso's
2D work at the consumer boundary until a supported, admitted provider surface is
available; exact source/input mappings, read-only interaction and lifecycle must
receive before S4.3 closes. Continue independent workspace, performance and
navigation work. See the [consumer handoff](pending_proposals/interactive_2d_component_0160.md)
and [shared owner](https://github.com/uibcdf/molsyssuite/issues/199).

## Separate 2D component evaluation from chemical-provider selection (2026-11-14)

For the current investigation, follow the maintainer's preference for a reusable
MolSysSketcher proposal outside MolSysViewer's 3D core. Evaluate the visual scene,
custom shapes and interaction independently of chemical science, reusing
MolSysMT/RDKit or the relevant domain owner for qualified calculations and exact
atom/index mappings. RDKit may supply graph/layout/annotation resources to another
renderer; explicit correspondence and provenance are prerequisites. This commits
the investigation direction, not formal component admission, a repository or
engine adoption. See the [proposal and trial protocol](pending_proposals/interactive_2d_component_0160.md)
and [suite owner review](https://github.com/uibcdf/molsyssuite/issues/199).

## Reopen only the captured initial model at its admitted origin (2026-11-14)

Under #154, distinguish releasing the experimental molecular runtime from final
application shutdown. Preserve the detached initial input for explicit reopening;
create fresh provider objects/capabilities without restoring scene, camera or
selection. Keep the exact admitted loopback origin through the existing public
port argument; an occupied origin produces a visible retryable failure rather
than broadening host/CSP access. A separate lifecycle revision/lock admits current
commands without rebinding scientific model identity or holding the reading lock.
Final shutdown retires the owned input. Provider-wide lifetime and supported
mapping remain under Viewer #368. See [scope and receiving](pending_proposals/interactive_model_lifetime_0160.md).

## Project native disease associations without adding scientific conclusions (2026-11-13)

Under #154/#153, expose the existing disease reader's captured scope, finite
source/identity/support cells and native `item.explain()` in the application.
`retained_disease_association_graph@1` projects only exact current-page matched
statement endpoints and preserves source direction and support; it never turns
context rows or missing endpoints into edges. Keep original selected versus
captured counts distinct, and retain `not_saved` instead of recomputing historical
scope. Compact Deck labels and literal bounded membership previews keep full
original references, complete metadata and repeated-occurrence semantics.
See [scope, criteria reconciliation and receiving](pending_proposals/interactive_disease_associations_0160.md).

## Query native referenced records without rebinding originals (2026-11-13)

Under #154/#153, a current native subject/object/entity link can offer a separate
identity-only source query. Python rechecks exact page/item/revisions and the
record's declared nature; names, pins, foreign targets and overloaded namespaces
are not query instructions. Keep native source-free navigation and new acquisition
separate, preserving original query/Card/Deck return and immutable saved inputs.
MONDO obsolete replacements/considerations follow the same explicit-query meaning;
no replacement rewrites the old term. Current action/access previews are outside
the original wire. See [scope, criteria and receiving](pending_proposals/interactive_record_queries_0160.md).

## Treat source candidates as explicit new queries (2026-11-13)

Under #154, expose exact supported UniProt candidates/alternatives and PubChem
candidate-record references as separate source-query actions. Preserve the
original ambiguity/preference and exact return point; a follow-up does not select
an identity or merge candidates. Current bounded descriptions stay outside the
original report wire. Saved choices retain their original source basis, typed
values and occurrence order; historical query choices are not expanded on reopening.
See the [implementation and scope](pending_proposals/interactive_source_candidates_0160.md).

## Compose original application workspaces over native readers (2026-11-13)

Under the authorized #154/#153 implementation scope, use a separate
`sabueso.explorer_workspace@1` envelope for exact Card UI trails/pages, original
Deck context and literal source-query reports/history. Native Card/Deck formats
and their independent scientific verifiers remain authoritative. Bind existing
native navigation IDs out of band; never reconstruct positions by matching
titles or contents. Keep pending jobs, provider tokens, layout and model/scene
outside this envelope. Original reopening is inert, bounded and explicit, with
atomic writes and no implicit source acquisition. This is an implementation
decision, not human acceptance or a scientific/schema/release change. See the
[scope and receiving guide](pending_proposals/interactive_workspace_persistence_0160.md).

## Compose original Deck readings from native Card bundles (2026-11-13)

Under #153/#154, use `sabueso.deck_exploration@1` for an independent original
Deck reading. Keep the existing JSONL/SQLite payload formats and all original
Card formats unchanged. Native Card verification owns values/units/support and
retained scientific views. The Deck envelope separately binds full metadata,
ordered occurrences, exact capture agreement and versioned literal selection/
return semantics. It reopens without Card/Deck construction or current analysis.
The optional `sabueso.deck_application@1` state restores only the outer Deck's
metadata mode, page and nonlinear Back history. Focused Card UI history, source
queries, layout and molecular scene remain distinct. Expose original scope and
`not_saved` science explicitly. Preserve atomic writes and deliberate byte/logical
budgets; measure distinct-focal component duplication before large-Deck claims.
See [the contract](pending_proposals/deck_exploration_contract_0160.md#independent-original-deck-reading)
and [receipt](evidence/interactive_deck_saved_checkpoint_20261113.json).

## Compose Deck context from one validated Card pool (2026-11-13)

Under #153/#154, a Deck supplies its captured Cards to the existing native Card
navigation rules. Keep one validated detached pool and its original input order;
create reader-owned operational state without reconstructing or serializing Cards
when opening a member. Native source/identity support, exact pins and explicit
revision choices remain authoritative. Being in one Deck does not establish
identity, merge occurrences or justify a scientific association.

Keep the original Deck entry occurrence/return point separate from the current
focal Card reached through a source-declared relationship. A saved Card reading
retains its original supplied Card context, while original Deck metadata,
selection/history require their own persistence contract (now delivered above); layout remains separate.
Standalone Card construction and existing saved formats retain their meaning.
See the [contract](pending_proposals/deck_exploration_contract_0160.md#captured-cross-member-context)
and [receiving](evidence/interactive_cross_member_checkpoint_20261113.json).

## Maintain the 0.16.0 implementation plan as a living checkpoint (2026-11-13)

The maintainer requests a work plan that also records completed/partial work,
current position, remaining stages/microstages and their objectives. The
[living implementation plan](pending_proposals/interactive_implementation_0160.md)
owns that granular status and the next concrete action; CHECKPOINT summarizes
the repository state and links to it. Link actual artifacts/verification, retain
specific unfinished work and distinguish reusable core/probe results from product
implementation. Update the affected status and resumption cursor with each
implementation checkpoint. This records execution tracking, not completion or
acceptance of the product milestones.

## Select PySide6 and QWebEngine for the 0.16.0 explorer (2026-11-13)

After the common live-workspace comparison and bounded graphics/scale controls,
the maintainer accepts **PySide6 + QWebEngine** as Sabueso's desktop host for
0.16.0. Keep a portable web workspace, a separate Python Knowledge session and a
provider-owned live MolSysViewer adapter. This supersedes the open host choice
in the preceding design reviews; Electron is the second alternative and Tauri
the third by current integration risk, not measured speed.

The [experiment](pending_proposals/standalone_probe_20261113.md) and
[graphics/scale follow-up](pending_proposals/standalone_gpu_scale_20261113.md)
record actual profiles, failures and limits. All three preserve the selected
live journey; all pass a 63,728-atom/32-identical-structure synthetic control.
Their summed-RSS peaks are about 2.46–2.62 GiB, without a demonstrated whole-app
Tauri memory advantage or an inherent Electron memory penalty. Qt offers Python
host continuity and working Chromium graphics without adding a Node runtime or
a Sabueso-owned Rust shell. Qt packaging, lifecycle and browser updates still
need maintained qualification. Chromium guarantees neither WebGPU nor flawless
graphics on every driver/session.

Reuse Rust already present in MolSysMT/MolSysViewer through their supported
interfaces. Sabueso adds no competing scientific parser or Rust engine. Optimize
provider paths only after attributing preparation, residency, copy/transport and
draw costs. PyO3 and binary transport do not guarantee zero latency or end-to-end
zero-copy.

Close the exploratory host comparison and implement the first real explorer
slice under #154/#153/#148. Reassess the host when Qt fails a required supported
platform/capability or agreed workload budget, a provider engine change creates
a measured compatibility gap, or another host demonstrates a material benefit
at equivalent scientific/security scope. Realistic varied workloads, sustained
resources and native/installed receiving remain implementation/delivery work,
not reasons to keep this choice undecided. Share the conclusions in Sabueso
#154 and MolSysViewer #276, cross-linking embedding #368 and residency #55.
This selects a development architecture, not exact dependency minima, platform
support, a package/release or an implemented public GUI.

## Include Tauri now and share host findings with MolSysViewer (2026-11-12)

The maintainer requests Tauri as an equal current candidate alongside Qt and
Electron and proposes evaluating a Tauri/Rust/Python/MolSysViewer architecture.
Evaluate the existing provider-owned binary path first, then justify any native
data-plane optimization through measured bottlenecks and provider review.
Lower total RAM, zero-copy, zero latency and thermal efficiency remain hypotheses.
PyO3 alone is not process isolation, and future Mol* WebGPU compatibility is
separate from the consumed WebGL runtime.

The maintainer also explicitly requests sharing the experiment's conclusions in
MolSysViewer's issue tracker. Use existing host evaluation #276, cross-link the
delivered embedding request #368 and Sabueso #154, and distinguish exact-profile
observations from future hypotheses. The [technical receipt](pending_proposals/standalone_probe_20261113.md)
and [development probe](../devtools/standalone_probe/README.md) retain methods and
limits. This authorizes evaluation and the technical handoff, not adoption of a
production host, a provider patch, a package or a release.

## Require a Python backend, live molecular embedding and standalone experience (2026-11-12)

The maintainer confirms these three infrastructure constraints for interactive
Sabueso: Python owns the backend, molecular representations embed a live
MolSysViewer session, and the product offers a standalone experience. Preserve the accepted
user-controlled workspace and future infrastructure replaceability.

The [host/stack evaluation](pending_proposals/standalone_infrastructure_0160.md)
now includes the maintainer-requested second critical review. It recommends a
portable web workspace and separately owned Python session service, with Qt and
Electron compared on the same live integration before choosing a production
host. This supersedes the earlier Qt-first recommendation; injected Viewer
transports and its whole-window factory do not establish a Qt-only embedding
contract. React/TypeScript and Dockview remain candidates, not accepted
dependencies. Provider ownership, experimental/preview limits and separate
package/platform qualification remain explicit. The review adopts no stack.

## Expose the Card topic index and allow composable exploration panels (2026-11-12)

The maintainer requests a scrollable first-layer index of the Card's pertinent
information: topic tiles/buttons such as mutations, diseases, structures and
ligands. Its orientation is deliberately open; choose horizontal/vertical layout
according to usability and available space. The index exposes accessible scope
and supports direct navigation alongside optional suggestions.

The maintainer also asks for interactive molecular representation, optional
floating graphical views and scrollable reading text, preserving the researcher's
choice of questions and layout. The [panel design](pending_proposals/interactive_exploration_0160.md#first-layer-topic-index-and-composable-panels)
proposes context-following/fixed panels, docking/resizing and separate layout
persistence while preserving original knowledge and provider scene ownership.
These are experience requirements and a reviewable sketch under #154/#153/#148;
runtime implementation, host/framework and multi-window qualification remain open.

## Center the explorer on researcher-controlled visual inquiry (2026-11-12)

The maintainer specifies a light, accessible entry by UniProt/PDB, a molecule's
SMILES or a disease, followed by Card/Deck exploration with extensive visual
support. Assistance should expose useful questions and resources while leaving
the researcher free to choose topics, routes and depth. Preserve exact support,
identity/uncertainty and the distinction between retained source knowledge and
new modeling or project reasoning.

The [experience design](pending_proposals/interactive_exploration_0160.md#researcher-controlled-assistant-experience--2026-11-12)
and static layout sketch refine this accepted direction under #154/#153/#148.
PDB entry orchestration, name-search and 2D/3D provider needs retain their actual
implementation state; #20 owns a scientific structure-entity redesign if needed.
The sketch is not an implemented application or an acceptance observation.
Host, framework, dependencies and detailed release scope remain under discussion.

## Require replaceable infrastructure and MolSysViewer compatibility (2026-11-12)

The maintainer requires the interactive Sabueso design to permit migration to
better infrastructure and to account for MolSysViewer's current and future
direction. Preserve scientific APIs and saved Knowledge independently of the
presentation framework, host and transport; coordinate actual shared contracts
with their owners. Future-version compatibility still requires explicit receiving.

The [refined proposal](pending_proposals/interactive_exploration_0160.md#refined-recommendation-and-portability-requirement--2026-11-12)
records the preference for an independent application, a local-browser-first
recommendation and the additional provider-plan review. #276 keeps Qt/Electron/
Tauri evaluation open; remote hosting remains a preview and Rust/WASM a separate
scientific/runtime decision. Host, frontend framework, dependencies, name and
release scope remain under discussion. This records the design requirement,
without adopting a provider protocol or implementing new infrastructure.

## Make interactive Card and Deck exploration the 0.16.0 product objective (2026-11-12)

The maintainer accepts a first complete, bounded interactive exploration
experience as the objective for 0.16.0: readable Card/Deck orientation, visible
navigation and selection controls, original source inspection, exact return
context and molecular representation where applicable. Reuse the functional
0.15.0 scientific/human/agent foundation. Advance this bounded part of long-term
stage 6 while preserving the semantic/temporal, interoperability and source
roadmap owners and dependencies.

The [objective and MolSysViewer review](pending_proposals/interactive_exploration_0160.md)
are owned by #154/#153, with #148 for Card/researcher continuity and #112 for
coordination. The maintainer requests review of the sibling MolSysViewer before
a platform/technology discussion. The review identifies molecular APIs,
web/anywidget architecture and experimental native hosting; it supplies no new
rendering or installed integration qualification.

Host, frontend framework, independent explorer versus add-on placement, public
signatures and the full release contract remain undecided. Discuss them before
the architecture prototype and implementation. This decision preserves 0.15.0's
accepted functional scope and separate outstanding delivery/acceptance. It does
not authorize a release, dependency adoption or shared-contract change.

## Accept the functional 0.15.0 milestone (2026-11-12)

After reviewing the [21-objective matrix](pending_proposals/functional_inventory_review_0150.md),
its 821 distinct selected passing cases and the explicit #192 limitation, the
maintainer accepts the functional 0.15.0 milestone. The
[acceptance record](evidence/functional_milestone_acceptance_20261112.json) binds
that decision to reviewed source `9af49bc0f518dc7b99248a786eb0e51758595423`
and its unchanged production tree. No new feature-sized implementation block is
required by this reconciled inventory. Do not reopen generic B3–B6 continuation
phrases without a concrete unmet requirement or failing supported journey.

This closes the functional implementation review in step 4 of the
[closeout plan](pending_proposals/functional_closeout_0150.md). #192 remains
unfixed and explicitly deferred for 0.15.0; no aggregation candidate is adopted.
The independent researcher trial remains after 0.15.0 and `not_reviewed`.
Scientific, broader actual-agent/workload and real-consumer acceptance retain
their actual states. The decision does not invent those reviews or a passing
full-source/hosted/installed candidate, select/publish a tag, freeze a schema,
authorize a public package or resume all of B8. Prepare the separate milestone/
delivery decision while independent authorized long-term work may continue.

## Defer grouped ligand investigation flag correction for 0.15.0 (2026-11-12)

During the functional closeout, the maintainer explicitly chooses to postpone
[#192](pending_bugs/ligand_investigation_flag_ordering.md) with a visible 0.15.0
limitation. The correction is not a functional-milestone blocker for this version.
It remains unimplemented and open: native crossing explanations can change a
grouped `False`/`None` value with occurrence order, while native site summaries can
overwrite a positive declaration with a later negative. The new public-boundary
control is synthetic; prevalence in public source inputs remains unmeasured.

Preserve original per-occurrence declarations, source support and historical
results. Do not interpret the grouped flag as a reconciled source consensus or
evidence of biological relevance. Record the limitation in user documentation,
the release-notes draft and the functional closure record. At tag/candidate
preparation, bind it to the actual source and published scope.

The discussed conservative aggregation candidate is not adopted by this decision.
Reconsider #192 before a later proposed release, with an explicit named/versioned
rule, source-level context, permutation tests and original-reader compatibility.
The deferral does not automatically extend to 0.16.0. Other integrity findings,
acceptance dimensions and source/package qualification retain their own scope.

## Prioritize the conceptual 0.15.0 closeout (2026-11-12)

The maintainer prioritizes the conceptual objectives of 0.15.0 and continued
implementation afterwards over further polishing of the publication process.
The immediate [functional closeout plan](pending_proposals/functional_closeout_0150.md)
reconciles the broad inventory, checks essential journeys, dispositions concrete
correctness gaps and prepares an explicit delivered-scope/limitation record.
The working assessment that the main families exist is not final acceptance of
all requirements. Generic remaining-work phrases must become concrete cases.

The maintainer expresses willingness to publish the `0.15.0` tag when appropriate;
no tag source or publication action is selected by this documentation change.
Keep code-milestone, source/schema qualification, public-package delivery and
verified public-install states explicit. This priority does not waive scientific
integrity or create a general B7/B8 exception. Any prerequisite deferral needs its
own concrete disposition before the affected action. Existing independent-trial,
macOS and B2 decisions retain their bounds; future long-term stages do not enlarge
the immediate functional closeout.

## Defer the independent researcher trial until after 0.15.0 (2026-11-12)

The maintainer explicitly postpones the independent/uncoached researcher trial
described by the [participant tasks](../docs/content/user/researcher_review.md)
until after 0.15.0 publication. That session is no longer a pre-release blocking
requirement for 0.15.0. Its actual status remains `not_reviewed`; no researcher is
designated and no independent results or acceptance are claimed. Preserve the
tasks, blank worksheet and prepared public inputs for the later session.

The [maintainer record](pending_proposals/researcher_acceptance_0150.md#post-0150-scheduling-decision--2026-11-12)
owns this narrow deferral under #148, coordinated by #112. At candidate preparation,
bind the decision to the exact 0.15.0 source and archive and include the missing
independent review in the release limitations. Follow the existing bounded
release-gate exception rule; no candidate/source/archive identity is invented now.
Revisit scheduling after publication and explicitly reconsider this unmet review
before a later release decision. The deferral does not automatically extend to
0.16.0 or any later version.

Scientific review, agent usefulness, representative workloads, real-consumer
acceptance, integrity regressions and the applicable Linux/Windows exact-source
and installed-artifact gates retain their scope. This does not resume B8, freeze
the schema, select a candidate, dispatch workflows or authorize publication.

## Bound prospective macOS support while continuing Linux/Windows (2026-11-12)

The maintainer selects a temporary supported-OS exception for the development
line preparing 0.15.0 and later releases while no feasible Mac qualification
route is available. Linux and Windows retain Python 3.11–3.14 source and exact
installed-archive gates. Review the exception before every proposed release,
including 0.16.0; restore macOS only with the measured route, source and installed
qualification and maintainer decision recorded under #194. The
[exception record](pending_proposals/macos_support_exception.md) owns scope and
exit conditions under MolI's existing bounded-exception policy. The central
registry patch is prepared for owner review; its delivery remains pending.

This supersedes the earlier decision to defer testing without changing future
platform claims. Required source/staging matrices now omit macOS; its diagnostic
remains manual-only and needs separate execution authorization. The 16 GiB
proposal is not an established Sabueso runtime minimum. Preserve the published
0.14.0 support/evidence and all immutable artifacts. No provider claim, scientific
behavior, dependency pin, resource limit, B7 acceptance or B8 authorization changes.

## Defer macOS validation pending a viable execution route (2026-11-12)

After the approved capacity diagnostic and confirmation that the proposed
alternative Mac is unavailable, the maintainer asks to postpone macOS validation
and track how to resume it. [#194](https://github.com/uibcdf/sabueso/issues/194)
owns that follow-up, linked to #112/#148. The [actual observation](evidence/macos_capacity_observation_20261112.json)
records 2.929 GiB finally available against a 3.400 GiB one-worker admission
requirement; all seven samples over 30.078 s are below the unchanged threshold.
No pytest starts.

This first deferral is historical; the later bounded prospective-support
decision above owns current platform scope. It initially retained the Mac source
and installed-package qualification and required a separate decision about its
CI/release implications before claiming completion. That first deferral changed no matrix,
support claim or release gate and authorized no paid infrastructure or new run.
Resume when a feasible route, its resource/cost scope and applicable exact-source/
artifact receiving are agreed under #194. B8 remains unresumed.

## Agree a scoped provisional structural workload budget (2026-11-11)

The maintainer accepts provisional targets for the measured public structural
source-review workload on this workstation: **at most 60 s saving, 30 s reopening
and 1 GiB owned process-tree RSS**. The fixed current/historical public inputs,
single CPU, native pools one, Linux Python 3.14 and warm nonrandomized observations
are defined in the [packing analysis](pending_proposals/card_persistence_cost.md#current-exact-record-packing-cache).
Record the actual measured scope; these targets do not qualify another input
size, platform, source-acquisition route or an unmeasured notebook session.

Keep shared-machine execution guards and original test callers' explicit logical
budgets separate. This decision adds no runtime timeout, changes no production
byte limit and creates no noisy speed assertion in deterministic tests. Review
the targets under #167/#148 after independent researcher feedback or a material
input/platform change. Scientific, researcher, actual-agent and real-consumer
acceptance, exact-candidate gates and B8 resumption remain separate.

## Preserve historical default presentation through resaving (2026-11-10)

Optional presentation metadata explicitly selects current overview orientation
and chemical context for new sessions. Original files without those declarations
retain their historical default wording. Only the exact SDK248/249 producers
that introduced unmarked orientation receive that compatibility interpretation;
they do not receive the later chemical supplement. Explicit legacy declarations
survive resaving under a newer producer label. Unknown owned policies are refused.
Current detached readings remain available on original captures, and `start_new()`
uses current presentation. This additive metadata does not change Card schema,
scientific wires or original predicates. Genuine historical text/HTML controls
remain exact. See the [presentation contract](pending_proposals/card_orientation.md#historical-presentation-and-resaving)
(#148).

## Present native chemistry without inferring its missing meaning (2026-11-10)

`chemical_context_reading@1` retains original representation labels, supported
native parent/formal-charge declarations and selected property records with
their units. Source methods/determinations stay literal and require the exact
property field scope. A method name does not establish measured/calculated
origin. Identity context follows the original chemistry capture, while property
context follows selected fields. No schema or scientific rule changes; the
default preview policy is recorded separately in optional presentation metadata.
See the [contract](pending_proposals/card_chemical_context_reading.md) (#148).

## Retain finite scientific requests in their observed accesses (2026-11-10)

Human saving retains already executed supported scientific projections/queries by actual
access instance and selection reference. It never executes an unobserved query.
Existing profiles prepare first; the common fallback only covers requests they
leave unrepresented and preserves their established transport selection.
Current @35/@36 storage admits an owned machine-selection witness and preserves
the existing access-origin manifest; full original scientific predicates still
verify the native results. A bounded shared-header witness does not replace
complete view verification. Earlier file meanings and original inputs stay fixed.
Machine wrappers preserve native empty outcomes and reasons, including earlier
site/quaternary requests; their state cannot silently default to ready.
When replay begins from a source destination, public `back()` navigation recovers
the initial task context rather than inventing the initial request in a different
access. See the [owning report](pending_bugs/assembly_machine_request_retention.md)
(#148). Technical qualification and B7/B8 acceptance remain separate.

## Keep overview orientation separate from stored knowledge (2026-11-10)

`CardView.orientation` is the current `card_orientation@1` presentation of a
declared curated field set, with exact original value/source/version/quality
locations. It changes no source assertion, scientific result or saved wire.
Typed root addresses keep the original pin/snapshot instead of comparing local
lookup handles. Complete reference declarations retain ordering and duplicate
occurrences; a bounded preview defers attribution when it cannot validate the
whole declaration. Never attribute a prefix while a malformed tail could invalidate
selection. See [the contract](pending_proposals/card_orientation.md) (#148).

## Admit current protein catalogs without upgrading historical sessions (2026-11-10)

Actual current protein route catalogs select @35/@36 only for unversioned current
sessions or existing @35 sessions. Match complete frozen SDK243 descriptors,
registered literal metadata and captured nature. Explicit historical session
formats keep their owning meaning when literal values coincide. Current molecule
target menus separately verify the original source/navigation/capture binding
before retaining all current routes. Earlier molecule predicates stay unchanged.
A menu never executes an unobserved scientific question. See the
[owning catalog report](pending_bugs/current_protein_catalog_saved.md) (#148).

## Keep sequence source-context display distinct from navigation (2026-11-10)

An actual filter/sort/presentation below a registered sequence-change result is
a display operation, not an original link click. Current saving chooses @35/@36
for that ancestry and verifies its frozen literal state plus its explicit display
operation; the scientific parent keeps its original independent predicate. Shared
header admission retains one bounded ancestry witness. Earlier verifiers,
scientific rules, original capsules and all seven SOURCE resources stay fixed.
Do not infer this ancestry from source-owned JSON shape. The owning
[report](pending_bugs/sequence_context_display_saved.md) and #148 keep qualification
and researcher acceptance distinct.

## Freeze comparison meaning and scope implicit support preparation (2026-11-10)

Use separate logical @35 / shared @36 for the immutable clean SDK243 knowledge
comparison. Freeze `card_knowledge_diff@2`, `knowledge_state@5`, the participating
source declarations and item identities, typed selection, literal catalogs,
presentation and navigation. Reuse earlier immutable predicates only where the
same named contract applies. Earlier formats, originals, six SOURCE resources,
the Card schema and the default native @1 remain fixed. Only generated rule
constructors interpret producer labels; source-owned lookalikes stay literal.

Preserve every observed view and actual access instance, including equal focal
contexts, and every executed finite request. Prepare implicit literal support for
the saved root and its originating trail, together with executed scientific rows;
do not recursively expand unexecuted literal support for every other observed
source view. Missing unretained operations remain explicit through capabilities
and `not_saved`. The first blanket-preparation measurement expanded 5,907 observed
views to 39,021 retained views and 1,003,091,201 logical JSON bytes. Keep production
byte defaults fixed. The complete archived public graphs may use an explicitly
declared larger logical test allowance; ordinary public save/read controls use
defaults. Qualification, B7 acceptance and candidate/hosted/platform gates remain
separate. Owner #148/#193/#112.

## Make typed knowledge comparison explicit before shared exploration (2026-11-09)

The published/default `card_knowledge_diff@1` keeps its original output. The new
explicit `card_knowledge_diff@2` compares typed stored representations, preserves
all item-identity candidates and state rows, and records exact supplied map pairs
with both input pins. Free text and unavailable/ambiguous correspondence remain
explicit. A map requires one-to-one positive positions and source canonical axes;
Sabueso neither aligns nor silently overwrites other location metadata. Source
references, alternatives, conflicts, relationship direction and units remain intact.
B2 default/scientific review stays deferred; no published version is reinterpreted.

The new LIVE `comparative_context` mode `knowledge` and `knowledge_differences`
question share this native result through `protein_knowledge_projection@1` over
inert captures. Keep field, predicate, state and supplied-map row grains separate.
Rendered labels never establish row identity. Original source/open/back/question
routes and finite typed agent access preserve their scope. Refuse new-context
saving until a clean qualified producer original precedes a frozen reader. Owner
#148/#59/#112; broader B6/B7 and installed/hosted qualification remain open.

## Preserve independent protein context and actual access scope (2026-11-09)

Logical @33 / shared @34 reads the unchanged clean SDK239 original. Freeze the
relationship, supplied-input and sequence-pair row grains separately, with exact
original source/input/native/cell support and finite executed selection semantics.
`protein_context_access_origins@1` preserves actual runtime instances and aliases;
equal focal values never collapse source-follow boundaries. Unvisited science and
unexecuted agent requests stay `not_saved`. Human-only and machine-only scope remains
separate. Source assertions, Card schema and earlier readers stay fixed.

Validate original intermediate sequence-question construction using its exact
parent comparison link. Preserve the incoming protein question through observed
bioactivity catalog crossings; the new-format predicate validates that anchor
before applying unchanged older bioactivity meaning. Retained sequence/variant
questions keep their frozen rules. The named original-action presentation rule
preserves SDK239 display text independently of current save capability. Only named
generated rule constructors interpret producer labels; source-owned lookalikes stay
literal. Keep technical, installed/hosted and B7 acceptance distinct. Owner #148/#112;
retain original and useful qualification evidence through B6 closeout.

## Preserve the genuine SDK239 protein-context original before saved reading (2026-11-09)

Capture the clean qualified producer before implementing independent predicates.
Retain the complete 35-case public/synthetic original, its source and byte hashes,
actual view/access aliases and finite executed compact requests. Interpret packaging
references only at declared edges; source-owned lookalikes remain literal. Preserve
relationship, supplied-input and derived sequence-pair row grains separately, without
conflating their payload locations. The original is not a saved-file format or proof
of scientific/researcher acceptance. Owner #148/#112; retain through B6 closeout.

## Retain typed raw qualifier alternatives during relationship merging (2026-11-09)

Python equality equates integer, boolean and float alternatives such as `0`,
`False` and `0.0`, including nested containers. RelationshipStore must compare
these raw values recursively with their types intact. Preserve the first selected
qualifier and every distinct alternative in the existing `qualifier_conflicts`
field, exact source references, relationship identifiers and caller ownership.
This corrects metadata loss without changing the Card schema or frozen readers.
The new protein-context table also exposes native sequence difference counts,
equality and unavailable bases directly. Qualification remains scoped to its
recorded source epoch; release impact and real-source prevalence are unverified.
Owner: Sabueso #148/#112; the approved concrete qualifier report is published in
[Sabueso #158](https://github.com/uibcdf/sabueso/issues/158#issuecomment-6755724900).

## Project retained protein context before adding new correspondence (2026-11-09)

Comparative and biological association panels share captured Relationship records
and explicit supplied input occurrences under `protein_context_projection@1`.
Keep original direction, channels, qualifiers, conflicts and recorded derivations.
Label source-reference binding separately from independent provider-mapping or
scientific validation. Supplied Card presence never asserts a relationship.

An explicit sequence question reuses `equal_length_positions@1` over inert captured
fields. Preserve its original output and unknowns; equal integer positions imply
neither residue correspondence nor identity. Defer general knowledge/residue-map
comparison to its own B6 increment. Qualify LIVE human/agent/source behavior, then
capture a clean original before implementing its independent saved reader. Until
then, refuse new-context session saving explicitly and preserve captured Card export.
Owner: #148/#112; the profile analysis and CHECKPOINT own scope and qualification.

## Preserve independent sequence-change occurrences and access origins (2026-11-09)

The independent logical @31 / physical @32 reader uses the immutable clean
SDK234 original. Freeze exact Card occurrence, annotation support/structural-request,
projection, selection and presentation meanings. Compute private expectations and
restore retained output; never create replacement knowledge, SourceAssertions or
Evidence. Generated producer labels are interpreted only at their declared rule
constructor; literal source metadata keeps its original types and contents.

Source navigation creates actual access instances even when a destination has
the same focal pin. The new `sequence_change_access_origins@1` manifest records
explorer/selection aliases, per-instance request scope and explicit shared input
containers. A source follow keeps its new access boundary; literal descendants
retain it. Preserve exact parent/question context, separately executed structural
questions and human-only versus agent-only histories. Re-saving preserves existing
node/access identities; sharing bytes never merges scientific or runtime identity.
Older formats remain fixed. Technical receiving, installed/hosted qualification
and scientific/uncoached researcher/agent/workload/consumer acceptance remain
separate. Owner: #148/#112; retain original bytes through independent receiving
and B6 closeout and remove only owned disposable resources after last use.

## Preserve clean SDK234 sequence-change observations before saved reading (2026-11-09)

A failed SDK233 calibration exposed real loss of inherited source/blocked-question
request context; fix and qualify that producer before complete original capture.
The [SDK234 original](evidence/sequence_change_live_original_20261109.json) now
retains 31 complete public/synthetic cases, actual view/access/parent identities,
source/cell/native observations and finite compact requests. Human-only and
machine-only histories remain separate. Direct retained Card field occurrences
provide the original input oracle independently of projection materialization.

Freeze the verified original bytes. SDK-free checks interpret packaging references
only at declared protocol edges; source-owned reference/version/format lookalikes
remain literal. Correct erroneous instrument expectations without rewriting the
original. Original saving stays unavailable until separately versioned independent
reading qualifies these exact observations with current Cards/science/LIVE helpers
and clients forbidden. Technical byte/graph fidelity does not establish scientific
truth, researcher acceptance, source authenticity or release readiness. Owner:
#148/#112; review owned retained resources at independent receiving/B6 closeout.

## Preserve the complete SDK230 variant/isoform original before saved reading (2026-11-08)

The clean LIVE producer is captured before any independent variant saved reader.
Its [original receipt](evidence/variant_tissue_context_live_original_20261108.json)
records immutable public/synthetic inputs, all actually observed API/runtime
instances, typed request/cache creation order and original source/back contexts.
Preserve these bytes; verification corrections do not regenerate an original.
Byte sharing retains separate scientific and actual operation identities.

Declared protocol edges identify packaging references. Captured scientific-cache
bindings identify results; adapter-looking metadata and opaque source dictionaries
remain literal. Independent stdlib checks verify all member/reference/location/
native-frame relationships without importing current science. This is technical
fidelity, not source authentication, scientific truth, uncoached acceptance or
an admitted saved format. Next implement versioned independent reading; new
variant panel saving remains unavailable. Owners: #148/#102/#138/#112.

## B6 starts with scoped native variant/isoform tissue context (2026-11-08)

The first B6 rich slice uses existing `pext_at_variant@2` and
`isoform_exon_usage@3` explanation views. Human and compact-agent routes share one
captured result per effective mode/threshold, preserving original input/source
occurrences, field conflicts, genomic/transcript/CDS scope and per-tissue unknowns.
It adds no sequence/genomic correspondence, liftover, identity inference or
clinical interpretation. Natural-variant annotations and broader B6 comparisons
and typed associations retain their remaining scope. See the
[profile](pending_proposals/card_variant_tissue_exploration.md) and
[LIVE receipt](evidence/variant_tissue_context_live_checkpoint_20261108.json).

Advertise the new topic/questions only in LIVE protein explorers. Existing saved
menus/verifiers remain fixed. Refuse saving this new scientific panel and its
dependent context until a clean LIVE producer original precedes separately
versioned independent reading. Keep unrelated literal saving and Card export.
Source assertions and native defaults remain unchanged; no B7/B8 or release
admission follows from this implementation. Owners: #148/#102/#138/#112.

## 2026-11-08 local date — Independently bind disease source occurrences and origins

The new logical @27 / shared @28 reader uses immutable SDK227 scientific inputs,
source-role/identity rules and original human/agent observations. Validation checks
private expectations and returns the actual original wire. Repeated literal
SourceAssertion references remain repeated occurrences in the explanation; they
never create independent experiments or identity claims. Identical source links
retain their original positions and actual destination/back nodes. The producer's
missing clicked-index distinction stays explicit; no index is invented.

New-format literal child inspection switches to the exact supplied input owner
and keeps the actual initiating view/question. Missing source context receives
no replacement explorer. A new scientific topic entered from a disease source
link keeps that origin without claiming to answer the previous disease question;
explicit answers own their own question. New-format resaves preserve existing
original node IDs and assign separate IDs to new operations. Earlier readers,
scientific defaults, source assertions and Card schema remain unchanged. Original
integrity, local technical receiving and B7/B8 acceptance remain separate.
Owners: #148/#90/#112; the [profile](pending_proposals/card_disease_association_exploration.md)
and CHECKPOINT own the full contract and qualification state.

## 2026-11-08 local date — Preserve genuine multi-access disease originals first

The clean SDK227 / `0e17f85` LIVE producer is the disease-association observation
baseline before any independent disease saved reader. Preserve its exact public
capsule bytes and source/rights declarations. An actual view instance and an
actual focal-access instance have distinct node identities even when semantic
handles or shared containers are equal. Content-addressed references only factor
identical packaging bytes. They do not merge source entities, revisions, condition
occurrences, scientific claims or navigation origins.

Record complete underlying selections separately from displayed item order and
filtered membership; preserve both. Original machine queries are the requests
actually executed, not arbitrary future coverage. Independent byte/graph checks
may correct their own mistaken accounting assumptions without rewriting an
original. The 21-case original and its receipt precede independent saved reading;
this observation does not enable saving, validate scientific truth or admit B7/B8.
Owners: #148/#90/#112; see the [original receipt](evidence/disease_association_live_original_20261108.json).

## 2026-11-08 UTC — Explore disease associations through explicit captured identity

The LIVE `associations` / `retained_associations` routes use the named
`disease_association_context@1` rule and shared typed human/agent selections.
Original relationships, UniProt disease xrefs and ClinVar condition occurrences
remain separate. Each input revision keeps its pin; repeated caller input
occurrences are recorded without manufacturing independent source observations.
Relationship subject/object endpoints are different entities, whereas the xrefs
of one source condition are identifiers asserted for that condition.

Identity uses a coherent focal MONDO anchor, supported MONDO equivalences and
the existing bounded MedGen concept/UID/MONDO contract. Each step retains its
original source role, subject and pin. Conflicts and unfinished competing paths
stay explicit. Names, related xrefs and hierarchy grant no identity, and source
scores are not normalized or ranked. Native disease grouping/defaults, clinical
values, source assertions and Card schema stay fixed.

Source navigation switches inspection to the exact supplied capture and returns
to the actual initiating selection/question. Clinical and protein native context
and original request states remain inspectable; absence in supplied context is
not global absence. First-screen term status is reported only when retained.
The new scientific panel cannot be saved until a genuine clean producer original
precedes separately qualified independent reading. Earlier saved interpretations
remain unchanged. Owners: #148/#90/#112; the
[disease contract](pending_proposals/card_disease_association_exploration.md) and
[checkpoint](CHECKPOINT.md) own qualification and follow-up.

## 2026-11-08 UTC — Bind saved clinical exploration to the genuine SDK224 original

Clinical exploration adds logical @25 and optional shared representation @26.
Independent frozen native/source/selection predicates validate the complete
clinical wire, source-role membership, coverage/request states, typed human and
machine selections and exact initiating question/back context against captured
inputs. Expected values validate original data; receiving restores the retained
wire. The genuine pre-reader SDK224 capsule remains immutable. Only its declared
generated knowledge-state rule path supplies the producer label.

Scientific saved selection reopens exact retained requests. An unexecuted request
or human topic/question stays `not_saved`; machine-first saving creates no human
answer. Clinical item/source operations are literal reads over one retained
native result, so frozen navigation can inspect original item, indication,
registry and role-bound source endpoints without new scientific materialization
or acquisition. Each operation keeps its actual initiating instance and question.
This differs from a scientific cross-focal destination and grants no new identity
join, source assertion or Evidence.

Mixed files retain the prior frozen chemical/activity predicates and exact
originating-root policy. Earlier @1–@24 readers/resaves, native scientific defaults
and Card schema remain unchanged. Full original corpus controls explicitly lift
byte limits; ordinary public saving retains production limits. The selected
805-case source gate passes; [CHECKPOINT](CHECKPOINT.md) owns copied/artifact and
subsequent qualification. This local persistence decision grants no release or
scientific/human acceptance. Owners: #148/#112; see the
[clinical contract](pending_proposals/card_clinical_exploration.md).

## 2026-11-08 UTC — Version exact-origin molecule root returns independently

New LIVE molecule activity saves use logical exploration @23 and optional shared
representation @24. The named policy
`molecule_activity_root_selection_exact_origin@1` preserves the exact initiating
instance and typed display request. A complete `molecule_activity_root_returns`
manifest maps each retained return node to its originating root node; receiving
checks that mapping against the actual restored origin chain.

The @23 verifier checks its own complete integrity and closed manifest before
passing a private header projection to unchanged @21 scientific predicates.
Scientific objects, views, source assertions, quantities and original operation
history are unchanged by the projection. Shared @24 retains the earlier sharing
algorithm and explicitly owns the added logical member. Existing @21/@22 files
and resaves retain `molecule_activity_root_selection_python_equality@1`, including
their original numeric return behavior. No Card schema or native default changes.

Both clean SDK218 LIVE originals were captured and byte/graph verified before
this reader. Public saving is restored and the selected local checkpoint passes
901 distinct cases, including complete 254-case copied receiving; CHECKPOINT owns
exact source qualification and remaining gates. This decision does not authorize candidate,
freeze, release or scientific/human acceptance. Owners: #148/#112; see the
[root-return analysis](pending_bugs/molecule_activity_root_selection_equality.md).

## 2026-11-07 UTC — Keep literal molecule membership separate from native group context

The LIVE molecule activity profile joins exact stored `has_bioactivity.object_ref`
values through selected explicit identity edges. Native parent-molecule keys and
measurement-copy groups remain scientific context; they supply no additional
chemical identity joins. Counts and exposed source records follow literal
membership, and group drill-down preserves the originating alias selection.
Repeated native views of the same exact source relationship are retained as
context without adding rows or votes.

Broader or multi-alias native summary scalars remain in the original payload;
the wrapper computes no narrower class or quantity. Included source-record cells
retain their original values, units and support. This corrects the intended
`molecule_activity_context@1` scope before any genuine original or saved reader
exists. Native scientific policies, deferred B2 defaults, Card schema and saved
formats @1–@20 remain fixed. The
[counterexample](pending_bugs/molecule_activity_identity_membership.md) and exact
qualification belong to #148/#112 and CHECKPOINT. A corrected clean producer
must precede the new independent original capture.

## 2026-11-07 UTC — Bind new activity and literature saves at SDK202

New LIVE activity or literature saves use semantic @19 and optional physical
sharing @20. Bio-v2 retains SDK202 bibliography scalars across complete activity
wires and publication contexts. Original @17/@18 reads and resaves retain
SDK200 Bio-v1. Dispatch follows the verified logical format, without payload
guesses, producer-version heuristics or old-verifier edits. Activity classes,
measurement/copy policies and deferred B2 defaults retain their existing scope.

The additional clean SDK202 scalar original was captured and independently
verified before Bio-v2 implementation. Original values, opaque source-owned
labels, typed false/zero/null, exact requests and originating contexts stay bound.
Explicit cross-Card questions differ from inherited navigation; foreign focal or
unregistered parents cannot silently change the return route. Complete local
receiving passes 9,466 distinct cases; hosted/artifact/human gates remain open.
Owners: #148/#108/#112; see the
[handoff](pending_bugs/literature_activity_historical_binding.md).

## 2026-11-06 — Require bounded MolSysMT interoperability for B3

The maintainer selects a bounded integrated MolSysMT test with positive and
uncertain public cases as a required B3/pre-0.15.0 interoperability gate. Use the
existing revision-matched public TcTIM/1TCD journey: verify the exact source,
entry revision, operation, component and atom/reference correspondence; receive
3,983 atoms and all 276 C-alpha A/B contact pairs under the explicit inclusive
1 nm criterion. Preserve the original Card and SourceAssertions, and keep human,
compact-agent and saved knowledge reading continuous with the separate calculation.

The legacy missing-revision context remains unknown and refuses geometry. Foreign
or ambiguous coordinate contexts refuse before the optional geometry route.
MolSysMT owns coordinate construction and contact calculation; Sabueso owns
retained knowledge, admitted correspondence, support and explicit limits. General
physical-copy deduplication/reconciliation is separately scoped work, not an
implicit requirement for 0.15.0. This finite gate remains required alongside the
remaining structural routes and scientific/researcher acceptance.

At this decision, destination receiving of the 28-case structural journey has not
yet run; record its actual result separately. Scope selection does not qualify
the source, accept B3 or resume release consolidation. Owners: #173/#148/#112.
See [the bounded acceptance contract](pending_proposals/structural_journey_acceptance_20261104.md#accepted-assembly-scope--2026-11-06)
and [the broad inventory](pending_proposals/card_exploration_completion_0150.md).

## 2026-11-06 — Independently receive original chemical exploration

The chemical saved-reading candidate uses explicit semantic format @15 and a
separate shared representation @16. Earlier @1–@14 readers retain their original
predicates. Freeze the original native/wire inputs separately from current Card
factories, mappings and question catalogues; expected values verify retained
output rather than replace it. Preserve source field/member grain, native row
order, false/null categories, unknown science and executed targeted requests.
Original source/input routes, repeat saving and mixed contexts need their own
receiving. Local engineering checks do not accept the scientific policy or human
experience and do not authorize0.15.0 publication. See
[the maintained contract](pending_proposals/chemical_classification_exploration.md).

## 2026-11-06 — Share original chemical classification across human and agent access

The small-molecule `classification` topic/question and machine
`chemical_classification` selection share one captured native v1 result. Freeze
the original interpretation independently of current identity mappings; preserve
disease terminology, exact original member positions, typed role flags and
whole-field support grain. No class/role implies target activity or therapeutic
effect. Live original source/field/identity routes and return trails are delivered;
chemical-profile saving is explicitly unavailable until independent original saved
reading exists. Earlier stored readers/semantics remain unchanged; this is partial
B5 implementation, not panel/researcher acceptance or release authority. See
[the maintained contract](pending_proposals/chemical_classification_exploration.md).

## 2026-11-06 — Separate selected values from source records; prepare chemical context

Field construction owns a detached value and support list. Explicit mutable Card
edits and explicit source edits remain possible independently; neither silently
rewrites the other. Initial serialized values, units and schemas are unchanged.
The source-bound `chemical_classification_context@1` reads retained ChEBI-mapped
class/role statements with explicit observation/identity limits. Its native API
does not complete the required rich molecule classification profile or adopt
measurement defaults. See [the scientific contract](pending_proposals/chemical_classification_exploration.md)
and [ownership defect](pending_bugs/selected_value_source_alias.md).

## 2026-11-06 — Preserve question scope through presentation (#148/#173)

Recover original model limitations through recorded display operations within one
result and exact request, including focused structural detail. Keep filter guidance
through display operations, using the current selected count; a detail is not a
new filter result. Never search other cached results or attach a model origin to
an independent equal-options question. This corrects text/HTML without changing
stored/native/agent semantics. See [the reproduction and receiving scope](pending_bugs/structural_display_scope.md).

## 2026-11-06 — Filter retained cells without changing scientific availability (#191)

Use `retained_cell_filter@2` for exact display equality over readable retained
rows whose scientific result is unavailable. Preserve the underlying status,
reason, native result, original support and quantities, including on zero matches.
Refuse unavailable projections explicitly when no readable rows or supported
assembly adapter exist. Keep ordinary filtering and machine scientific selection
unchanged.

Record new operations in an explicit exploration envelope @14 with
`retained_cell_filter_binding@1`. Its payload retains its original semantic and
shared-storage representation; a payload containing new display semantics is not
a standalone old-format file. Verify genuine old operations under their original
display policy, including recorded no-op membership. Never infer lost caller
intent, regenerate the clean SDK187 capsule, modify frozen scientific verifiers
@1–@12 or revise shared codec @13. This is not a Card schema or scientific-rule
change. See [the contract and receiving scope](pending_bugs/retained_display_filter.md).
B3 scientific/human acceptance and broader workload qualification remain open.

## 2026-11-05 — Separate native original-reference findings (#148)

New native enrichments retain `alphafold_modelcif_reference_context@1` in a
separate `native_reference_context` qualifier/application. Compare the original
explicit entity/reference interval and CRC64 to exactly supplied original focal
UniProt sequence/length/checksum statements, preserving coherent revisions and
all support. Do not choose alternatives, infer identity/isoforms from sequence,
repair monomers/numbering, use selected current values as original inputs or
reconstruct a missing source date from a developer fixture. Computed checksums
remain derived. Generic source support includes the new named application's
inputs without asserting that sequence statements declare a model relationship.
Declaration@1, historical Cards/verifiers and default whole-model API meanings
stay fixed. A dedicated scientific question and current-selection admission
remain separate work; see [the contract](pending_proposals/alphafold_archive_fragment_control.md#native-original-reference-context--2026-11-05).

## 2026-11-05 — Explicit native AlphaFold metadata intake (#148)

Use an optional established CIF reader (Gemmi >=0.7.5, through DepDigest) for one
explicitly supplied plain/gzip model file, with whole-document validation and
visible encoded/decoded budgets and overrides. Keep native tokens/membership,
original file identity and excluded atom-site table scope; never manufacture a
prediction-API record or silently download another distribution. Existing API
clients/getters and native supplied-file access remain separate contracts.

`alphafold_modelcif_declaration@1` is a source-bound derived summary, with all
native metadata retained as its original support. Identity comes from explicit
AlphaFoldDB/UNP reference declarations, not filename or sequence similarity.
Reference CRC64, reference/model axes, software and distribution versions stay
distinct. Unknowns and alternatives remain unselected. Native canonical sequence
correspondence and a dedicated scientific navigation question are future named
rules; current API context/question rules and saved verifiers stay fixed.
See [the contract](pending_proposals/alphafold_archive_fragment_control.md#native-metadata-intake-continuation--2026-11-05).

## 2026-11-05 — Share complete support across generic source links (#167/#148)

Generic navigation with multiple distinct original source references retains one
complete support object under `retained_link_support@1`. The named navigation
`retained_context_links@7` keeps every original source row, order, missing state
and destination, referring each row to that complete object. It never merges
observations, changes source assertions or drops support to fit a budget. Original
field explanations and source opening remain available to humans; agents can
inspect the complete typed support destination directly.

Sessions using the new policy have independent exploration format @11 and frozen
`shared_link_support_binding@1` predicates. Previous navigation, native science,
formats @1–@10, quantities and source fixtures remain original. The one-reference,
duplicate-reference and specialized annotation/model paths retain their preceding
policy. Default transport budgets and explicit deliberate overrides are unchanged.
See [the contract and receiving scope](pending_proposals/shared_link_support.md).
This corrects the measured public full-panel preparation duplication; it does not
accept general performance budgets, native archive Card intake or the broad wow
experience. B2 review stays deferred and 0.15.0 consolidation paused.

## 2026-11-05 — Exact original fragment-to-reference questions (#148/#173)

Add `model_fragment_structure_request@1` and `retained_context_links@5` for
proper fragments with one exact original source-bound model/application, the
same original canonical checksum/length selection, explicit focal accession and
inclusive interval, and an original fragment sequence equal to that canonical
slice with matching MD5. There is no alignment, guessed offset, inferred
isoform identity or atomic coordinate mapping. Keep the native whole-sequence
finding and whole-model request @1 unchanged. Include retained experimental
fragments explicitly in the new interval question.

Save this navigation in independent exploration format @9 with frozen
`model_fragment_navigation_binding@1`; retain every preceding verifier and
genuine original producer file. A missing or incompatible original input never
becomes a positive decision on reopening. The Card schema is unchanged.
Synthetic contract qualification, genuine public fragment receiving, scientific
acceptance and researcher/workload acceptance remain distinct. The public partial
model input is still pending; an API 404 does not establish source absence.
See [the bounded design](pending_proposals/card_model_structural_navigation.md#fragment-continuation-acceptance--2026-11-05).

## 2026-11-05 — Explicit permission before external publication (#187)

The maintainer restates the accepted [MolI #80](https://github.com/uibcdf/moli/issues/80)
boundary: agents must obtain prior explicit permission from Diego Prada Gracia
or Liliana Marisol Moreno Vargas before publishing to third-party repositories,
covering issues, comments, pull requests and remote drafts. Prepare the destination,
action and concrete material for review; without permission keep an internal
finding/human handoff. Generic reporting duties, available credentials and
internal development authority do not authorize external disclosure or a bypass
through another account/tool/agent/fork. Existing scoped permissions persist.

The failed micromamba issue-creation attempt created no external issue, but should
have awaited review. [#187](https://github.com/uibcdf/sabueso/issues/187) receives
the exact canonical guide and the lasting root action, together with the existing
central release-notice action. Scope and executed delivery checks are recorded in
[the adoption receipt](evidence/publication_authority_adoption_20261105.json).
This changes contributor guidance, not scientific runtime or release readiness.

## 2026-11-05 — Qualify one explicit TcTIM structural consumer journey (#173/#148)

The maintainer accepts the proposed continuation: prepare a compatible public
Card/coordinate case, verify molecular correspondence, and exercise human, compact
agent and original saved navigation. Use 1TCD with original entry revision,
generator/operation and entity/reference axes; preserve the historical Card and
its unknown revision. Reuse Sabueso's existing knowledge readers and MolSysMT's
public construction/contact APIs in an explicit modeling consumer example.

The example-local `public_tctim_coordinate_correspondence@1` admits only its
one-model identity-operation control. Calculations stay outside SourceAssertions
and Card values. The coordinate file may supply water/entity context absent from
the retained Card query, with its own basis. This accepts the finite technical
task, not a generic modeling API, shared wire contract, source-contact join,
physical-copy uniqueness criterion or completion of broad B3/release acceptance.
The [structural record](pending_proposals/structural_journey_acceptance_20261104.md#public-tctim-correspondence-journey--2026-11-05-utc)
owns receiving and remaining work. B2 scientific review stays explicitly deferred.

## 2026-11-04 — Defer scientific review; preserve opt-in target scope (#186/#188)

The maintainer will conduct the six-case scientific review and explicitly leaves
it pending. Technical continuation does not constitute that review or authorize
default adoption. Implement the reproduced copied-record target-scope bypass as
separate `bioactivity_target_scope@2`, requiring a uniquely resolved original's
retained direct scope, exact focal subject and no differing copy assignment.
Keep @1/defaults, raw source assignments, original Card pins and packet meanings
unchanged. Known excluded activities remain inspectable as `outside_scope` with
original support; deliberate `include_indirect=True` returns all retained rows
with diagnostics. This interprets retained source/mapping context, without
asserting experimentally proven direct binding. See
[the contract](pending_bugs/bioactivity_target_scope.md).

## Qualify a copy-aware measurement candidate before default adoption (2026-11-04, #186)

Introduce opt-in `measurement_identity@2` across current activity/ligand answers,
explanations and tables. Use only explicit copy pointers with unique original
selectors for identity edges; numeric/publication matches remain possible
correspondence. Missing copy endpoint imposes no endpoint equality, while an
ambiguous named-assay original is never selected by numeric agreement. Retain
context and reported differences; copy-only groups have no original class vote.
State count scopes and unknown independence. Original measurement @1 and all
current packet meanings/defaults remain unchanged. Four public comparisons and
original-support tests inform later scientist/default/consumer review; changes
in six copy-only molecule summaries are policy differences, not proven source
errors. The #182 explanation prerequisite uses actual serialized glossary entries
at the pin without changing the glossary, Card serialization or historical
readers. See [scope and pending acceptance](pending_proposals/assay_aware_measurement_correspondence.md).

## Adopt conservative activity defaults with explicit original replay (2026-11-04, #184/#185)

Use existing class @4 for new Card activity/ligand views and matching explanations;
retain explicit original class @3. This technical default decision follows the
reproduced interval errors and the choice to abstain when assay prose does not
establish a compound dose or justify single-point potency inference. It does not
claim independent scientist/researcher acceptance or experimental comparability.
Current tables carry the interpretation and uncomputed-dose state. Ligand
explanation @3 propagates the selected policy; explicit class @3 retains original
explanation @2. New packet mapping @15 inherits @14 outside bioactivities and
selects @4 only there; mappings @6–@14 remain explicitly on class @3. Preserve
inert old stored reading, full/index rule agreement and terms. Molecule example
@2 and protein comparison @3 declare the changed interpretation while admitting
their original formats. A genuine @14 control from qualified source `1290201`
predates adoption. MOLI #22 received provider-change notice; source qualification,
consumer acceptance and the broad 0.15.0 human/agent gate remain separate. See
[scope and remaining acceptance](pending_bugs/bioactivity_interpretation.md).

## Introduce explicit conservative activity interpretation before adoption (2026-11-04, #184/#185)

Implement opt-in `bioactivity_class@4` through the existing Card activity view and
explanation, preserving the original @3 classifier/parser functions and omitted
default. Classify a concentration only when every permitted interval value fits
one configured band; retain uninterpreted uncertainty and qualifiers as inconclusive.
For single-point inhibition, retain the stated measurement and abstain from potency
or prose-derived compound-dose inference. Record readable reasons and the selected
policy under explanation @2; original explanations remain @1. Compare frozen and
rebuilt public inputs before an explicit default/downstream adoption step. This
bounded implementation is not scientific acceptance, a new stored schema, a rich
exploration panel or closure of the underlying bugs. See
[scope and remaining acceptance](pending_bugs/bioactivity_interpretation.md).

## Transfer exclusively owned decoded exploration state (2026-11-04, #167/#148)

Keep saved logical formats, historical predicates and all original checks intact.
The file decoder and private serializer can transfer their newly owned nested
view state into restoration; direct internal callers retain the defensive-copy
default. A private Cell recorder can reuse already retained support while public
values/support and quantity conversion remain defensive. Neither optimization
merges entities/observations, changes source meaning or discards history. Exact
same-session wire checks, public/caller isolation, adversarial support rejection
and controlled measurements qualify this implementation separately from future
physical sharing. See [the scoped report](pending_proposals/exploration_owned_state.md).

## Bind component navigation to the original clicked position (2026-11-04, #173/#148)

Use structure-context links @3 and explicit internal native @5 requests for the
natural assembly question. Direct defaults stay @4. Assembly links @3 and component
list/detail links @1 expose every original declaration position, uncertainty,
native/neighbor input record and source without identity by descriptor or label.
Format @8 verifies these navigation predicates over unchanged original @2 science.
Only its component list/detail views carry an original-click binding: source link
location plus complete request. A coherent alternative position in the same list
cannot replace the recorded click. Saved unvisited destinations report `not_saved`;
no current producer synthesizes them. Older view flags, identities and @1–@7
verifiers remain unchanged. Genuine clean-producer @6/@7 files and a pre-verifier
live navigation capsule provide independent controls. See
[the design and qualification scope](pending_proposals/card_assembly_component_navigation.md).

## Preserve original nonpolymer assembly interpretation independently (2026-11-03, #173/#148)

Expose native generation @5 through explicit human/agent options, separate
`assembly_generation_exploration@2` results and `assembly_generation_links@2`.
Keep omitted/explicit @4 requests identical to the original adapter. Preserve a
genuine committed live producer capsule before writing independent original
receiving. Format @7 uses frozen native/presentation predicates and a new closed
explanation-request binder; mixed sessions delegate earlier results/navigation to
their original verifiers. Do not alter native @1–@5 or saved @1–@6 predicates,
replace stored output with expected values or infer physical copies from key
resolution. A new format needs its own exact-source receiving before qualification;
old-only files retain their formats. See [the contract](pending_proposals/card_saved_assembly.md).

## Keep file compression explicit and scientific formats unchanged (2026-11-03, #178)

Retain plain JSON as the default and add gzip level 6 and Zstandard level 3 for
original exploration JSON, shared by human views and agent selections. The first
public surface excludes XZ pending a concrete archival need. Detect read content,
require a complete single frame/member and retain every original scientific
verifier. Expose encoded/decoded byte ceilings and a separate Zstandard window
ceiling, with strict arguments and explicit positive/None overrides; receipts
separate transport hashes from trusted bundle identity. See the
[implementation contract](pending_proposals/exploration_file_transport.md).

## Qualify one Zstandard API across supported Python minors (2026-11-03, #178)

Use native `compression.zstd` on 3.14 and pinned `backports.zstd==1.8.0` on
3.11–3.13 for standalone engineering qualification. Preserve genuine producer
frames and test both reading directions on twelve OS/Python routes. The backport
excludes 3.14; missing native support remains unavailable there. No production
dependency or compressed-save default is adopted. Production optional integration
requires DepDigest. See [qualification scope](pending_proposals/zstd_backend_qualification.md).

## Measure codec tradeoffs before choosing a public transport default (2026-11-03, #178)

Extend the bounded #167 study to repeated gzip/Zstandard/XZ comparisons with
whole-worker RSS and original receiving. Keep gzip as a compatibility baseline
and Zstandard as a promising balanced candidate, pending supported-Python optional
backend qualification. No production codec/default is adopted here. Preserve
plain JSON, canonical original bytes, history/support and frozen predicates.
Correct Linux peak-RSS measurement to VmHWM since exec after observing inherited
pre-exec `ru_maxrss` state; keep unavailable and mixed measurement bases explicit.
See [the comparison](pending_proposals/card_compressor_comparison.md).

## Compare compression before adopting shared physical storage (2026-11-03, #167)

Retain exact shared-part encoding as a reproducible engineering experiment outside
the package runtime. Five original public readings reconstruct byte-identically
and pass inert original receiving. Gzip of unchanged originals gives a stronger
size baseline; sharing first makes four of five compressed files larger. Evaluate
optional bounded gzip transport before a public reference-based format. Preserve
all history/support, canonical producer bytes, trusted bundle digests and frozen
readers. No production storage, schema, science or default behavior changes here.
See [the experiment and next contract](pending_proposals/card_persistence_layout_experiment.md).

## Version navigation presentation separately from scientific decisions (2026-11-02, #148)

New live navigation records `question_destination_preview@1` in the existing
optional presentation metadata. Bounded previews prioritize questions and
destinations, retain original item indices and disclose category omissions.
Complete membership/order and scientific inputs, rules and original verification
remain unchanged. Old files without the namespace keep their original prefix;
unknown named policies fail receiving. No Card schema or scientific format change
is needed. See [the presentation contract](pending_proposals/card_navigation_preview.md).

## Bind structure assembly navigation to exact declarations (2026-10-31, #148/#173)

Add lazy `structure_declaration_context_links@2` / `structure_assembly_request@1`
from exact inventory, relationship and qualifier items. Both structure reference
and relationship id scope the shared captured human/agent answer. Keep original
field/source destinations and explicit gaps; never join repeated PDB labels.
Exploration @6 freezes the new link/request/destination predicates while prior
@1–@5 verifiers and scientific rules retain their bytes. Unvisited saved questions
remain `not_saved`; no answer is computed merely to list or save a link. Source
support, physical unknowns and original captured revisions stay distinct.
See [the contract](pending_proposals/card_structure_assembly_navigation.md).

## Preserve original assembly findings and exact explanation requests (2026-10-30, #148/#173/#176)

Use explicit exploration format @5 with `assembly_generation_exploration_binding@1`
for original assembly results, exact human/agent requests and navigation. Frozen
native/presentation predicates read sealed records independently of live Cards,
scientific engines, catalogs, fixtures and source services; their expectations
never replace retained findings. Preserve prior formats/verifiers byte for byte,
original row order, source membership, factored counts and physical unknowns.
Apply `scientific_explanation_request_binding@1` at the shared storage boundary
to bind specialized explanations' literal operation, context, target and identities
before the original scientific predicates. This corrects #176's request-admission
gap without reinterpreting historical science. Recover the completed reader block
through unskipped exact-source CI/governance; 0.15.0 consolidation remains paused.
See [the saved contract](pending_proposals/card_saved_assembly.md).

## Share captured assembly findings between human and agent navigation (2026-10-30, #148/#173)

Use `assembly_generation_exploration@1` over one named native @4 result per
normalized scientific request. Keep generator, source/parent gap and unplaced
declaration grains separate, with original source/context locations and complete
support membership. Present readable expressions/component-key states and exact
or factored counts; retain explicit physical/geometry/contact limits. Typed
`assembly_generation_access_selection@1` changes display membership only, with
projection-independent mandatory interpretation/support and atomic deferral.
Keep effective selectors, expansion flags and positive/None budget in both human
question and agent request contexts. Original rule modules/readers remain
unchanged. This first live delivery refuses scientific saving and its derived
navigation until independent original result verification exists; captured Card
export and unrelated supported literal saving remain available. Old files return
`not_saved` for the new topic without current scientific execution. No source
query, Card schema or shared MOLI contract change follows. See
[the contract](pending_proposals/card_assembly_exploration.md).

## Count declared component/operation occurrences separately from physical copies (2026-10-30, #173)

Use `rcsb_assembly_generation@4` / `source_assembly_occurrence@1` for compact
component-position × operation-tuple declarations within each original assertion,
parent and generator context. Keep complete exact factors when a scalar count
cannot represent the product. Preserve repeated labels, tuples, generators and
ambiguous native parent IDs as source occurrences, without deduplicating or
asserting physical uniqueness. Explicit `expand_occurrences` delivers admitted
rows with per-tuple key bindings and original registry/context references;
`expand_operations` independently controls standalone tuple delivery. Unavailable
label/operation context never supplies a partial generator prefix. Preflight all
requested cardinalities, then conservative tuple/occurrence ID-text bounds,
before any tuple pool or whole-Card pin capture, with the existing visible
positive/None override. Earlier rules reject new expansion rather than silently
ignore it, and original `@1`–`@3` stay unchanged. No coordinate/contact calculation,
Card schema, source acquisition or scientific saved-format change follows.
See [the contract](pending_proposals/rcsb_assembly_generation.md).

## Keep native component records distinct from neighbor references (2026-10-30, #173)

Use `rcsb_assembly_generation@3` / `native_entry_component_key@1` for exact
label-asym keys within one original entry SourceAssertion. Retained polymer
instance records can resolve a key; ligand-neighbor records provide references
with their own basis, without completing a nonpolymer instance. Preserve every
original record/location and per-record missing/null descriptor state. Duplicate
polymer records, conflicting roles/component codes and explicit foreign entry or
parent entity identity remain ambiguous. Author labels and selected qualifiers
never supply native identities. Ordered generator labels, repeated occurrences,
unsupported operations and missing input remain separate scopes. Preflight
component collections/identifier text before registry construction, whole-Card
pin capture or tuple expansion, using the existing visible positive/None budget.
Keep original generation `@1`/`@2` unchanged and selectable. No physical occurrence,
geometry, contact, source acquisition, Card schema or scientific saved-format
change follows. See [the contract](pending_proposals/rcsb_assembly_generation.md).

## Bind exact native entry-operator keys without completing projections (2026-10-30, #173)

Use `rcsb_assembly_generation@2` and `native_entry_operator_key@1` for exact
operator IDs within one original entry SourceAssertion. Preserve every original
projection and its location. Repeated keys across parents retain their source
entry scope; duplicate records within one parent, contradictory retained
descriptors and malformed descriptor shapes remain ambiguous. Missing fields
are never completed from another projection. Keep padded IDs distinct, and
search compact numeric ranges only against retained canonical numeric IDs.
Report unrepresented references only against retained inputs, never as source
absence. Bound operator input, candidate checks and reference text before Card
capture or tuple expansion. Expansion delivers declared tuples independently
of unresolved operator references. Preserve explicit generation `@1` unchanged;
no Card schema, physical membership, geometry, contacts or saved-format change
follows. See [the contract](pending_proposals/rcsb_assembly_generation.md).

## Plan source operations before physical assembly reconciliation (2026-10-30, #173)

Expose `Card.assembly_generation()` as a read-only native protein operation over
original RCSB assertions, under `rcsb_assembly_generation@1` and frozen symbolic
grammar `assembly_operation_expression@1`. Keep sources, revisions and original
parent/generator occurrences separate; expose exact source locations. Compact
plans are the default. Explicit expansion preflights the whole request's tuple
count and conservative identifier-text cost before any tuple allocation, with
visible positive/None receiving-budget overrides. Keep operating limits outside
the frozen grammar. Factored counts preserve exact group cardinalities beyond
the scalar representation. Unsupported grammar, missing inputs, ambiguous parent
IDs and unreconciled operators remain explicit. These are declaration tuples,
not transformed molecular identities or contacts. No Card-schema or saved-format
change follows. Native binding, dedicated human/agent scientific adapters and an
independent original result reader are subsequent work before claiming complete
assembly-aware exploration. See [the contract](pending_proposals/rcsb_assembly_generation.md).

## Scope experimental declarations before structural classification (2026-10-28, #169)

Use `experimental_structure_admission@1` for exact declared Card/relationship
subject scope. Retain foreign, missing and conflicting identities as unplaced
original declarations with reasons and source locations. This referential basis
never merges entities or certifies a coordinate/sequence mapping. Inventory @2,
explanation @3 and packet @13 bind the admitted set while preserving existing
classification thresholds, explicit maps and exact declaration selection. Refuse
ambiguous duplicate Card ids. Human and agent results share the native decision;
unchanged original inventory @1/explanation @1/@2 and packet @12 remain readable
under their own policies. See the [admission contract](pending_bugs/experimental_structure_admission.md)
for scope and source-bound qualification.

## Reuse detached persistence values without changing original reading (2026-10-27, #167)

Keep every stored field, canonical byte, source/unit/request binding, navigation
occurrence and original verification predicate. Reuse the defensive copy already
returned by public Cell/view properties at private encoding boundaries; JSON
comparison detaches its top-level edits while quantity conversion retains an
independent copy. Measure storage growth separately; no source identity, history
pruning, format change or accepted speed budget follows from equal serialized
values. See the [bounded review](pending_proposals/card_persistence_cost.md).

## Preserve source observations under stable assertion identity (2026-10-27, #166)

Keep semantic SourceAssertion IDs independent of source release/retrieval date.
Deduplicate identical records and complete only conflict-free source metadata;
reject incompatible duplicate observations
under one ID before insertion/aggregation, with separate Card snapshots as the
recovery route. Detach stored records from caller input. Refresh rebuilds a new
Card and preserves prior pins. Original saved reading binds the captured records;
semantic input IDs/value replay do not independently identify an earlier mapping
invocation's observation. Europe PMC observation rule @1 explicitly preserves every
identical annotation's alias/date receipt in optional metadata on unpublished
schema 0.3.14. Scoped UniProt text identity includes its original native comment;
literal extraction refresh explicitly restores prevalidated original support.
No historical observation or lost context is inferred.
See the [audit](pending_bugs/source_observation_identity.md).

## Source-bound model reference navigation (2026-10-27, #148)

Add `model_structure_request@1` under `retained_context_links@4` for the existing
whole-reference structural question. Require original focal model identity,
verified whole checksum/range, exact selected original reference inputs and
matching source-supported canonical sequence. Keep fragments, isoforms,
alternatives and historical gaps explicitly unavailable. Freeze input/navigation
admission for inert saved verification and bind each destination to its actual
question. Preserve older link rules, source values and units; no new Card schema,
source query, SourceAssertion or native scientific reader. See the
[scope](pending_proposals/card_model_structural_navigation.md).

## Original quaternary scientific reading (2026-10-26, #148)

Register `sabueso.card_exploration@4` and `quaternary_exploration_binding@1`
only when a retained bundle includes `quaternary_exploration@1`. Preserve every
original native classification/pair, source membership, quantity, request,
selection and navigation origin. Frozen original predicates verify retained
inputs independently of current Card construction, scientific readers, catalogs,
fixtures or network; expected values never replace original outputs. Recover
entry order from native arrays and field ordinals, not canonical JSON key order.
Keep older formats/readers unchanged, exact unretained requests `not_saved`, and
researcher/workload acceptance separate. See the
[scope and qualification](pending_proposals/card_saved_quaternary.md).

## Shared live quaternary exploration (2026-10-26, #148/#165)

Keep original declarations in `quaternary_structure`; expose computed interface
classifications and individual family comparisons through the separate
`quaternary_interpretation` question and compact selector. Both share one captured
native @3 result and its explanation. Preserve original relationship IDs, family
ordinals, actual admission rules, source membership and uncomputed reasons under
all display choices. Do not infer biological assemblies from source aggregates.
Deliver live access with explicit `save=False` until a versioned original
scientific verifier and independent inert reading are qualified; existing source
reading remains usable and unretained saved requests return `not_saved`.

## Source-bound quaternary interpretation (2026-10-26, #165)

Default to `interface_partner_class@2`, `interface_site_agreement@3` and
`oligomer_explanation@3`, preserving explicit original @1/@2 readers and a genuine
producer capsule. Retain all declarations and every focal self-interface/family
pair; source/identity/coordinate uncertainty cannot become an exact or negative
comparison. Preserve original structure-subject RCSB statements through their
explicit native structure/focal-protein binding, without merging entities.
Version packet composition as `packet_aspects@12`; exact new input/term scope
does not rewrite older packet projections. This scientific correction precedes
the richer human/agent interpretation adapter; it does not change Card schema or
resume release consolidation.

## Original quaternary source context (2026-10-26, #148)

Present the subunit annotation field, structure-local assembly records and
interface relationships as distinct original statement types under
`quaternary_structure_fields@1`. Keep typed parent/ordinal identity and original
field/relationship support; equal assembly IDs never identify physical entities.
Use frozen `quaternary_context_links@1` for exact local source and original
structure destinations, without external resolution or assembly projection.
Verify original saved membership/scope and complete link origins independently
of current field/native producers. Computed oligomer interpretation and named
compact scientific selection remain separate from this source pane. Existing
Card schema, native rules and original saved producers remain unchanged.

## Native feature identity precedes normalization (2026-10-24, #162)

Keep the complete original UniProt positional feature in `asserted_value` and the
Card annotation in `normalized_value`, using the existing SourceAssertion contract
and ID algorithm. Native molecule labels, citations, compound locations and other
unprojected fields must not collapse into one normalized statement whose last
metadata overwrites the others. Equal Card values may share all their exact original
support; exact native duplicates do not invent new assertions. Preserve a stated
molecule label in the normalized annotation without inferring isoform identity or
sequence mapping. Fresh feature IDs change; original stored assertions and saved
capsules/pins never do. Preserve the metadata copy for historical input bindings.
Record the optional change in unpublished 0.3.14; migration reports missing context,
and refresh acquires a new basis rather than reconstructing a lost association.
The generic store/ID algorithm and other source mappings remain unchanged. See the
[correction](pending_bugs/uniprot_feature_identity.md).
The site reader retains each matching source context under
`annotated_site_source_support@1`; packet mapping @10 declares this rule, while
@8/@9 receive their frozen original site projection and @6/@7 keep the preceding
projection. The separate overlap-coordinate rule is unchanged pending #163.

## Source-bound annotation structural questions (2026-10-24, #148/#160/#161)

Expose individual original positional annotations without merging similar items.
`annotation_item_support@1` matches actual subject/field/value with exact JSON
types. `annotation_structure_request@1` prepares an explicit existing canonical
region question only from retained native UniProt feature scope and consistent
original identity/sequence/length support. Preserve unknown native history,
uncertain positions, compound/foreign axes, source conflicts and unstated sequence
revisions. Disulfide endpoints do not imply an intervening interval. Preserve native
feature data for every mapped UniProt type in unpublished 0.3.14; migration reports
the absent input, and refresh records a new basis rather than recovering history.
New navigation @3 retains separate @1/@2 verification. Bind every saved related
operation to the actual originating item, in addition to verifying the link
collection's own basis. Internally resealed swaps cannot borrow another item's
valid links. Existing capsules, source assertions and external pins remain fixed.
These changes target 0.15.0; broader scientific integration and combined human
acceptance remain open. See the [scope](pending_proposals/card_annotation_regions.md).

## Accumulate implementations and corrections for 0.15.0 (2026-10-24, #112/#148)

The maintainer confirmed 0.15.0 as the development and delivery target for all
ongoing implementations and corrections, including the AlphaFold context fix.
This supersedes the proposal to evaluate a separate 0.14.1 patch/backport; no
parallel patch-release workstream is planned. Continue the complete broad Card
exploration design, compact agent parity and validated human experience toward
0.15.0. Target selection does not start candidate preparation or publication:
schema freezing, staging, exact-candidate/installed-artifact gates and release
acceptance retain their existing sequence after exploration acceptance. Published
0.14.0 artifacts and historical scientific records remain immutable. See the
[release scope](pending_proposals/release_consolidation_0150.md).

## Bind model interpretation to its actual original sequence inputs (2026-10-24, #148)

Record `alphafold_sequence_context@1` against original AlphaFold and UniProt
checksum/length/isoform statements and the actual supplied argument. Do not infer
isoforms from a different accession, compare a partial model checksum with a whole
reference or substitute current selected Card fields for original inputs. Native
`predicted_structure_scope@1` exposes original reference scope and leaves missing,
conflicting, historical or fragment scope uncomputed; old recorded flags remain
separately inspectable. Current prediction-API MD5 and older BigQuery CRC64 are
distinct source contracts. Add optional stored context to unpublished 0.3.14;
migration reports gaps and refresh acquires new bases without backfilling history.
Packet mapping `@9` declares the new interpretation; `@6`/`@7`/`@8` retain a frozen
projection. Navigation `retained_context_links@2` adds readable original input
destinations while original `@1` saved membership stays fixed. See the
[implementation scope](pending_proposals/card_alphafold_context.md).

## Retain each relationship derivation application and its output context (2026-10-24, #156)

Keep independent executions distinct even when their rule, parameters and engine
version match. New derivation applications bind original input lists to original
output context; exact JSON duplicates deduplicate deterministically. Do not union
input sets or certify every retained alternative with the first derivation.
Preserve the singular record for compatibility. Legacy records remain unchanged
on load; if merged, label their observed basis `recorded_context`, without claiming
the lost original application/output association. Accumulate optional application
metadata in unpublished schema 0.3.14 and seal its output-context quantities.
See the [implementation scope](pending_proposals/relationship_derivation_applications.md).

## Bind contact derivation to original source inputs and preserve unresolved identity (2026-10-23, #148)

New RCSB mappings store raw contact/alignment inputs in their source assertion,
keep mapped instances only in qualifiers, and bind `rcsb_ligand_contacts@1` to
that assertion with explicit qualifier/input scope and ambiguity diagnostics.
Do not merge unidentified instances or equal residue labels from different source
contexts; do not select the first ambiguous UniProt alignment or conflicting bound
flag. Native `ligand_instance_scope@1` keeps foreign/unknown-axis contacts unplaced
and does not infer chain spans from unidentified instances. Accumulate optional
lineage in unpublished schema 0.3.14; mark historical gaps without backfilling.
The [integrity scope](pending_proposals/card_contact_mapping_integrity.md) leaves
AlphaFold and broader exploration/acceptance work open before 0.15.0.
New packet mapping `packet_aspects@8` declares the instance rule. Historical `@6`/
`@7` packet facts and terms retain a frozen native projection, rather than silently
reconstructing those scopes with the new interpretation; coordinate consumers in
MOLI #36 without changing the packet envelope format.

## Keep ligand instances scoped to their original structure declarations (2026-10-23, #148)

Present one original ligand instance per typed location, with structure/component/
instance selection, original parent support and inert saved verification. Preserve
contact `position` versus `seq_id`, distance units and unknown/false/empty states.
Do not join instances to aggregated contacts, assemblies or biological relevance.
The mapper's alignment/minimum-selection output is recorded context, not a newly
verified derivation; retain historical gaps and bind actual rule/inputs before
extending derived navigation. Malformed declarations remain stored and inspectable,
while invalid candidates no longer break glossary construction. See the
[scope](pending_proposals/card_protein_source_exploration.md#original-structure-local-ligand-instances).

## Present retained protein source context without inventing derived support (2026-10-23, #148)

Add source-oriented sequence/annotation, predicted-model and site/contact routes
over the shared capture and original saved bindings. Preserve axes, modifiers,
units, exact relationship subjects and field-level versus relationship support.
Do not duplicate model coverage, overlap, residue projection or instance merging.
The AlphaFold mapper's stored match/isoform context is not relabeled as a direct
source statement: show recorded flags and their unestablished derivation/input
basis until the owning integration retains it explicitly. The
[scope](pending_proposals/card_protein_source_exploration.md) keeps derived/agent/
human acceptance open in the full design required before 0.15.0.

## Complete the broad exploration design and human experience before 0.15.0 (2026-10-22, #148/#112)

The maintainer explicitly selected the full nature-specific design, including
activities, clinical context, variants, sites and comparisons, as a prerequisite
for 0.15.0. The initial A–D audit remains an intermediate milestone. Implement and
qualify every broad panel plus shared navigation, source/support inspection,
saved reading and compact agent parity; validate the combined experience with
researchers and declared workload budgets. Technical tests do not establish the
intended exceptional human usefulness. The
[completion inventory](pending_proposals/card_exploration_completion_0150.md)
records the remaining work. Implementation continues, while release consolidation,
candidate selection, schema freezing and publication remain paused.

## Explain original source roles and ontology basis in human wording (2026-10-22, #148)

Label original selected, alternative, unclassified and relationship support in
source explanations. Expose retained source methods/units and missing/conflicting
support without ranking reliability or inventing selection roles. Render readable
synonym scopes and broader-term basis/rules; absent derivation plus retained support
does not independently prove a direct source claim. Keep original cells, schemas,
identities and scientific records intact. Preserve earlier saved labels and label
filters while explaining their original metadata with current previews. The
[scope](pending_proposals/card_human_support_labels.md) retains acceptance limits.

## Deliver complete structural cell support without rewriting original science (2026-10-22, #148)

Make cell field identity and relationship-level support explicit, sharing complete
assertion membership at item level. Do not invent qualifier-level lineage. Defer
values and mandatory interpretation/support atomically, preserving typed scientific
states and exact inspection locations. Let a complete item start the next page
when it fits there. Apply this current transport to live and historical inert
results, preserving their original wire, rules, quantities and identities. Measure
capture, materialization, cached pages and persistence separately; compact output
does not establish cheap computation or compact saved history. The
[scope and bounded measurements](pending_proposals/card_cell_support.md) retain
limits and remaining technical/human acceptance.

## Version structural display selection separately from science (2026-10-22, #148)

Typed machine equality, exact membership and scalar ordering select over the same
captured structural result as human exploration. Keep unrestricted selection @1
identities and original scientific wire schemas unchanged; bind new requests under
selection @2 with the frozen `structure_access_selection@1` policy. Retain exact
criteria, ordered members and inspectable display exclusions without narrowing
source coverage or support. Saved lookup returns exact retained variants, and a
partial machine selection never replaces a complete human topic. Current catalog
capabilities belong to the access layer. See the [scope](pending_proposals/card_agent_selection.md).

## Close HTTP responses at their owning boundary (2026-10-22, #151)

Close discarded transient errors before retry waiting and original archive errors
after reading, including failure paths. Keep final raw transport errors native
and readable for their direct caller, who owns closure. Source clients close
errors they translate or consume, after native body parsing where classification
requires it. Preserve status/retry budgets, original archived bytes and source
absence/failure semantics. The [source-access contract](SOURCE_ACCESS.md#http-response-lifetime-151)
records ownership and the dated regression evidence. This is a resource correction,
not a shared platform rule, warning filter or public release.

## Preserve original scientific exploration with frozen historical checks (2026-10-22, #148)

Keep literal format @1 unchanged and introduce scientific exploration format @2
under the same save/read API. Retain original structural/region/coverage results,
physical predicates, source support and navigation. Restore inert results and
check recorded decisions with versioned historical predicates/catalogs; never
replace them with current scientific views. Expected comparison records are not
new knowledge. Coverage keeps its original classification inputs, catalog and lazy
explanation factory, avoiding classification on save. Exact retained machine
requests are restored per focal capture; unavailable variants stay `not_saved`.
The [scope](pending_proposals/card_saved_science.md) keeps broader conformance,
cost and researcher acceptance open. No schema, acquisition, shared MOLI contract
or release changes are selected; the 0.15.0 pause remains in effect.

## Retain standalone diagnostics and honor caller restrictions before formatting (2026-10-22, #150)

Keep the existing import/bundle bootstrap and detailed defaults. Qualify
application/project precedence and real emissions on capable public providers.
Avoid rejected-value repr and native-error str in the reviewed argument-error
paths before SMonitor collection when a caller forbids them. Preserve codes,
default wording, scientific validation, source outcomes and Python warnings.
Defer pure registration-only setup until a named embedding host needs it;
safe audience maps/identity export have no selected current boundary. The
[receiving decision](DIAGNOSTIC_RECEIVING.md) records exact scope, provider
capabilities, evidence and limits without changing dependency floors.

## Add distinct initial nature profiles and original shared coverage (2026-10-21, #148)

Continue the human-first exploration route with separate molecule chemistry/property
and disease definition/hierarchy/terminology experiences. Share exact retained-field
presentation and source closure, preserving property units/methods/alternatives and
disease hierarchy versus source-stated equivalence. Use the existing knowledge-state
classifier and lazy exact scoped explanation, cached at the focal capture. Preserve
unknown counts and original rules rather than inventing a completeness score or
request-level assertion membership. The [scope report](pending_proposals/card_nature_exploration.md)
keeps contextual navigation, saved reading, specialized machine conformance and
researcher acceptance open. No acquisition, schema change, new scientific engine,
shared MOLI protocol or 0.15.0 release/consolidation is authorized by this slice.

## Prioritize the first complete human protein exploration journey (2026-10-21, #148)

Following the maintainer's review of the incomplete human experience, prioritize
scientific opening, explicit questions, understandable results, original sources
and exact return navigation before broadening machine grammar. The
[protein continuation](pending_proposals/card_protein_exploration.md) selects retained
function/identity fields without inferring function, and delegates explicit
canonical region questions to the same captured structural result/explanation.
Question request metadata is presentation context, separate from scientific result
identity. Other natures need their own scientific profiles; shared coverage,
contextual navigation, saved reading, machine conformance and researcher acceptance
remain open in #148. This is local development during the pre-0.15.0 pause, not a
release or a shared MOLI protocol change.

## Specify bounded agent access over shared exploration results (2026-10-21, #148)

Continue the maintainer's human/agent distinction with a concrete
[machine-access design](pending_proposals/card_agent_access_v1_contract.md).
Select `card.access()` and `explorer.access` over the same capture factory/cache
and scientific adapters; use immutable selections with projected fields, exact
filters/order, bounded page envelopes and session-bound cursors. Preserve original
values/quantities/support/qualifiers, distinguish item enumeration from complete
value delivery, and provide explicit literal traversal or bulk export for large
content. Save through the shared exploration bundle, without portable ephemeral
cursors or new scientific computation during reading. Current Card/packet APIs
and schemas stay unchanged; this local design does not redefine MOLI's shared
query/packet contract. Initial size defaults are engineering choices pending
measurement, not token/performance claims. Implementation and separate human,
machine-conformance and cost acceptance remain open.

## Distinguish human and agent access without duplicating science (2026-10-21, #148)

Following authorization to begin bounded exploration implementation, the
maintainer clarifies that researchers need friendly, intuitive navigation while
agents may use technical access optimized for economy and completeness. Share
scientific readers, values, rules, units, identity, snapshots and source support;
provide different presentation/access affordances. Complete machine access means
selective discovery, exact retrieval, expandable support and exhaustive access
when requested, not a full Card dump for every question. Bounded output must state
coverage/completeness and preserve consequential qualifiers. Existing selective
Card methods and protein-oriented full/index packets are foundations, not proof
of a bounded all-nature agent API. Projection/pagination/continuation contracts
remain to be designed additively; shared packet changes require MOLI #22
coordination. The [plan](pending_proposals/card_human_exploration_api.md#human-and-agent-access-to-the-same-knowledge)
records acceptance for both consumers. No new SDK API or measured savings are
claimed; 0.15.0 consolidation remains paused.

## Resolve the five exploration contracts in a bounded v1 design (2026-10-21, #148)

At the maintainer's request, select a concrete view/item/cell model, stable semantic
identity separate from presentation, labeled object selection, exact captured
cross-Card context and explicit ambiguity, and a versioned inert saved-result
contract with an explicit new-interpretation boundary. Complete literal access
applies to every valid Card; initial rich adapters cover protein function/structures,
molecular identity/properties and disease definition/classification. The broader
scientific catalogs remain planned. The [v1 contract](pending_proposals/card_exploration_v1_contract.md)
records these decisions and public paper walkthroughs whose input facts were
verified offline through existing readers. This resolves the design findings;
it does not implement the API, qualify researcher usefulness or resume 0.15.0.

## Preserve Card nature in human exploration design (2026-10-21, #148)

The maintainer requires an excellent scientific exploration design for each Card
nature rather than a protein interface applied indiscriminately to molecules or
other entities. Share navigation, source tracing and complete-access guarantees;
develop opening content, scientific questions, views and criteria separately for
protein, small-molecule and disease Cards. Future natures need their own reviewed
profiles; generic inspection preserves access without claiming scientific support.
The [detailed proposal](pending_proposals/card_exploration_detailed_design.md)
records candidate interactions and nature-specific walkthroughs. Its proposed
entry/signatures, persistence mechanics and researcher usefulness are still under
review; no API implementation or release resumption is implied.

## Design human exploration for simplicity and complete inspectability (2026-10-21, #148)

The maintainer requests an intuitive Card exploration experience with access to
all retained information and source-grounded assistance for assessing molecular
systems. Accept progressive Card/topic/item/source navigation, complete thematic
or generic access, preserved support/units/unknowns and separate human usability
acceptance as the design direction. Reuse existing scientific engines and preserve
current public contracts. Names, result types, snapshot mechanics and saved formats
remain proposed until walkthrough and contract review. The
[plan](pending_proposals/card_human_exploration_api.md) is design documentation;
it does not implement an API, change shared MOLI contracts or promise release scope.
This is the matter being addressed during the maintainer-directed pause before
0.15.0 consolidation (#112); implementation and resumption require an agreed scope.

## Observe OMA statements separately from UniProt name resolution (2026-10-10, #108)

Observe existing xrefs/protein/ortholog operations under `OMA` and entry-name
resolution under `UniProt`, using `oma_operation_observation@1`. Preserve source
revision gaps, native continuation and received-versus-selected counts. Retain
source-stated sequence-match gates and separate strain relationships; no similarity
or shared-name identity merge is introduced. Partial batch failure preserves
completed access and portable resource credit without a partial scientific result.
Local missing files mean unavailable access. Names with missing consumed accession
answers are connector failures. Scientific pins, schemas and original fixtures stay
fixed; resource citations do not replace method/entry publications.
[Scope and qualification](pending_proposals/oma_observation.md).

## Bound UniRef member pagination independently of row count (2026-10-10, #140)

Use `uniref_member_pagination@1`: stop before requesting an exact URL twice or
requesting more than 100 logical member pages, including empty pages. These
conditions raise `ConnectorError`, retaining completed-page observations and
portable resource credit but returning no partial scientific result. The existing
5,000-member ceiling remains successful explicit truncation and takes precedence
when reached. Transport retries count separately from logical pages; their shared
limits and per-attempt timeout do not constitute a strict wall-clock deadline.
The page ceiling permits sparse responses while bounding arbitrary distinct empty
continuations. Fixtures retain their declared subset semantics. No card schema,
source identity or original response bytes change. [Policy and qualification](archive/uniref_pagination.md).

## Observe UniRef pages under the shared UniProt source (2026-10-10, #108)

Observe existing cluster/member access as separate logical operations, keeping
`UniProt` as scientific source and terms owner. Preserve page releases and unknown
or conflicting revision bases; the client's compatibility version is not proof
of coherent pages. Record continuation, received versus retained rows and partial
failures without returning failed enrichment as scientific knowledge. Local
missing fixtures mean unavailable access. Credit the actual UniRef resource URL
alongside UniProt's description, retaining member-publication and sequence-revision
gaps. No similarity-based identity merge or card-schema change is introduced.
[Scope and verification](pending_proposals/uniref_observation.md).

## Observe GTEx access without upgrading requested labels to revisions (2026-10-10, #108)

Observe the existing built-in tissue operation and public source getter using the
common detached acquisition and Ackredit services. Keep scientific client/mapping
records unchanged while reporting the requested dataset label separately from
unknown native revision, returned rows separately from card-selected terms, and
single-response success separately from dataset completeness. A missing local
fixture is unavailable, not provider-stated absence. Preserve the established
online HTTP 404/422 exception with its client-interpretation basis. Blocked
prerequisites create no fictitious source operation; saved original sidecars and
exact card pins can be read without acquisition, derivation or fresh credit.
Credit only the declared GTEx Portal resource description; underlying publications
and native revisions remain explicit gaps. Broader comparative observation #108
and installed/human acceptance stay open.

## Restore declared enrichment requests and disclose historical gaps (2026-10-10, #139)

Derive protein refresh routing from declared exact source/data selectors. Record
supplied validated `request_options` before acquisition, including failures,
blocked prerequisites and terms exclusions. Restore historical flags and available
parameters through declared record paths; report missing parameters rather than
backfilling old records or promising frozen defaults. Conflicting parameters or
missing essential known-route identifiers require an explicit override before
resolution. Unsupported selectors remain inspectable and unqueried; dependent
PubChem copy pointers are followed only from new source answers. Explicit caller
options, including disabled sources, take precedence. Refresh is a new acquisition;
`store=` keeps the original and refreshed pins. Unpublished schema 0.3.14 adds only
optional quality records under `enrichment_request_restoration@1`; published schemas
and source assertions are not rewritten. Comparative observation/bibliography
#108 and installed/human qualification remain separate.

## Version genomic tissue scope and per-tissue coverage (2026-10-10, #138)

Development Card tissue views default to `pext_at_variant@2` and
`isoform_exon_usage@3`; their explanations use `@2`. Explicit keyword `usage_rule`
retains `pext_at_variant@1` / `isoform_exon_usage@2` and their original explanation
`@1`. Stored reports are read as originally produced, without recomputation.
Require equal explicit assembly/chromosome, source-stated transcript-to-isoform
links with compatible versions, and one consistent CDS axis before subtraction.
Missing or incompatible coordinates do not establish correspondence. Missing
transcripts make own/variable-base support incomplete. Overlapping pext records
must all state the same valid value for each tissue; agreeing bases count once,
disagreement remains conflict, and missing values remain unknown. Each tissue mean
uses its resolved bases and reports missing/conflicting coverage separately.

New gnomAD variant assertions retain requested-reference-genome context in
`source_metadata.coordinate_scope` under `gnomad_query_coordinates@1`. This is
client query/mapping context, not a native assembly echo or verified release.
Schema 0.3.14 is unpublished and additive; published 0.3.13 stays frozen. Migration
records gaps and never invents context from old dataset labels. New example format
`@2` and explicit `--legacy` keep independent reading/reacquisition of both rule
generations. Recorded gnomAD variant/pext options and limits are restored during
refresh; broader declared-source routing is #139. #108 operation/bibliography,
installed delivery and human scientific acceptance remain separate.

## Pin comparative explanations without rewriting historical rules (2026-10-09, #91)

Add sequence, variant-tissue and isoform-tissue explanation envelopes using the
existing Card/KnowledgeStore pins and SourceAssertion readers. Retain actual
region/intersection and tissue-specificity inclusion/exclusion decisions, selected
and alternative inputs, original source labels and missing/incomplete support.
The public saved-reader journey preserves producer envelopes without acquisition,
derivation or credit after later fixture reads. Card schemas and ordinary view
rules remain unchanged. Genomic scope/overlap correction is separately tracked
in #138; operation observation/bibliography is #108, and installed/human acceptance
remains independent. This follows the accepted quality plan #112.

## Keep missing dependent-source inputs unqueried (2026-10-09, #135)

An enricher can be requested while lacking the upstream knowledge needed to
formulate a source query. Introduce the internal `RequestPrerequisiteMissing`
outcome at request planning: record `not_queried` with its input explanation before
constructing or calling the client. Use it for GTEx when pext tissue keys or one
stated GTEx release are unavailable. Do not select among conflicting releases or
turn those missing prerequisites into source-stated absence.

This corrects the recorded request outcome. Existing `knowledge_state@5` already
classifies `not_queried` with an unknown count; its algorithm/version, published
schema, original SourceAssertions and historical stored reports remain unchanged.
Successful release-bound GTEx queries, received empty responses and actual source
failures keep their separate outcomes. Public regressions verify the source is not
called and the generic runner does not construct a blocked client.

## Publish recovered checkpoint and return to real consumers (2026-10-08)

The maintainer authorized publishing the recovery/consolidation checkpoint and
requested a later return to MOLI vertical-pilot use. After exact-SHA CI, revalidate
applicable private consumer workflows under
[#132](https://github.com/uibcdf/sabueso/issues/132), before broadening providers or
APIs. Keep the private checkout read-only, record executions/results privately,
and expose only generic needs and sanitized engineering receipts publicly. Source
outcomes and scientific conclusions remain separate. Existing SDK tests and older
pilot receipts cannot establish acceptance of this recovered checkpoint.


## Consolidate recovery before adding provider breadth (2026-10-08)

The maintainer approved the audit's order: fixture delivery, guide structure,
explicit source capability scope, selected recovered knowledge in scientific
journeys, and consumer coordination with measured costs. Preserve the existing
foundational and pilot-driven routes. Classify exact recovered inputs into 49
repository-delivery files and 37 protected local-only originals; verify public
and opted-in local qualification separately in the existing development environment.
Retain complete historical guide snapshots while keeping current entry documents
focused. Generate access/mapping/enricher/input scope without inferring live health
or consumer acceptance. Integrate source-active-site residue/composition context
in the protein/comparator journey under named rules and pinned support, with
independent legacy readers and explicit correspondence/operation-observation gaps.
Submit ready cross-component documentation fixes for owner review; shared contract
acceptance remains with MOLI and consumers. See the
[consolidation report](pending_proposals/post_recovery_consolidation.md), #112.


## Finish recovered-provider triage with conditional deferrals (2026-10-08)

Review the seven remaining recovered providers together at the maintainer's request.
No qualified original scientific input or authorized access/rights context is
available for immediate native implementation. Mark ASD, GtoPdb, COSMIC, ELM,
BioCyc, OMIM and CASTp `deferred` with individual concrete `revisit_when` triggers;
retain their scientific requirements and earlier receipts. Five primarily await
authorized access/agreements; ELM and CASTp await original native results and their
applicable grant. This is neither a retirement decision nor an access impossibility
claim. Credentials checked by known environment-variable presence only are absent;
that does not audit private files or all possible access held by maintainers.

The expanded 13-resource queue is 6 scoped / 0 active pending / 7 conditional
deferrals; the original 27-list is 21 scoped / 0 active pending / 6 conditional
deferrals. The historical catalog becomes 65 in use / 0 evaluating / 18 deferred /
3 retired / 1 out of scope. These counts are distinct from the whole registry.
Existing source terms, code, published card and original exports stay intact.
Track reactivation in [#83](https://github.com/uibcdf/sabueso/issues/83) and access
needs in [#95](https://github.com/uibcdf/sabueso/issues/95), with
[pending input conditions](pending_proposals/historical_provider_reactivation.md).
Continue the remaining implementation/consumer requirements rather than repeating
failed or gated requests. Keep the stash until the broader recovery is accounted.

## Recover exact native WikiPathways cross-references (2026-10-06)

Follow up five reviewed candidates: WikiPathways, HPO, GWAS Catalog, ECOD and
ChannelsDB. Recover the complete native WikiPathways bulk export with exact
namespaced-token matching across seven original xref fields. Preserve heterogeneous
column content, blank/free-text aliases, original match positions, species, authors,
pathway date labels and independent repeated/conflicting rows. The native template
already uniques/compacts xrefs and shortens descriptions; no GPML-node occurrence
coverage, role, mechanism, experimental class or biological identity is inferred.
Bound JSON/gzip/replay retains original bytes/time and CC0/source attribution.

The other four retain evaluating status: HPO annotation/input terms are unresolved;
GWAS needs bounded exact paging and original-owner/statistical scope; ECOD's newly
accessible version catalog qualifies release pointers and separate axes, not a
native domain export or data licence; ChannelsDB's assembly endpoint declares a
preferred assembly independently of geometry. No blocked endpoint was bypassed,
source prediction/search job submitted or unqualified probe made a fixture.
Historical counts become 45 in use, 27 evaluating, 11 deferred, 3 retired,
1 out of scope, 0 unregistered; 21 reviewed candidates await integration. Preserve
stash and all 87 originals. Details: `archive/local_work_2026-07/followup_01_source_integration.md`.


## Finish historical source triage and recover native EMA designations (2026-10-06)

Review the final FDA Orphan and EMA Orphan candidates together. Recover EMA's
complete native orphan JSON export with validated declared coverage, exact EU-number
selection and independent original page occurrences. Preserve duplicate numbers,
conflicting dates, unresolved references, empty fields, status/product/substance
context, generation versus retrieval times, original bytes and bound snapshot/replay.
Do not infer protein/product identity, modality, efficacy or marketing authorisation.
Keep EMA attribution in each copy and separate third-party/linked-document rights.

One direct FDA GET returned a provider excessive-requests apology with HTTP 404;
no retry/bypass was performed. Its native query/date/approval/page/export and exact
terms remain pending. No FDA fixture/connector or clinical assertions were added.
All 87 source declarations now have registry comparisons: 44 in use, 28 evaluating,
11 deferred, 3 retired, 1 out of scope and 0 unregistered. Twenty-two batch candidates
remain pending integration; review completion does not make them implemented.
Keep the stash and all 87 original exports. Details: `archive/local_work_2026-07/batch_06_source_review.md`.

## Review batch 05 and recover native CIViC profile items (2026-10-06)

Review ChannelsDB, PRIDE, CIViC, CASTp and ProBiS together. Recover CIViC native
monthly accepted-items TSV with exact profile/release selection, full validation,
all literal fields and independent occurrences on complete molecular-profile
subjects. Preserve accepted flags, contradictions, combined profiles/therapies,
original citations/time/byte SHA, source-bound snapshots and CC0. CIViC Evidence
Items are source terminology, not MOLI Evidence. No protein identity transfer,
clinical interpretation, profile expansion, extra linked acquisition or frozen
card intake follows. Read-only live acquisition and replay use the shared environment.

The other four retain concrete format/provenance/access/rights requirements in
`archive/local_work_2026-07/batch_05_source_review.md`. Counts are 43 in use,
27 evaluating, 11 deferred, 3 retired, 1 out of scope and 2 unregistered. Twenty-one
batch candidates await integration; FDA/EMA Orphan remain unreviewed. Preserve the
original stash and 87 exports. No external issue/message or analysis job was sent.

## Review batch 04 and recover native DrugCentral observations (2026-10-06)

Review MetalPDB, ECOD, 3did, DrugCentral and GWAS Catalog together. Recover the
complete native DrugCentral 20-column TSV/gzip through shared transport and exact
local accession-token selection. Preserve independent occurrences, source-native
single/composite target subjects, drug IDs, activity/units/MOA and original support.
Do not expand target groups, guess physical/log scales, merge molecules by name,
interpret clinical indications or change frozen cards. Keep CC BY-SA 4.0, full
text/compressed byte identities, unknown revisions and bound snapshot/replay scope.

The other four retain native format/coverage/axes/access/rights requirements in
`archive/local_work_2026-07/batch_04_source_review.md`. Historical counts are 42
in use, 23 evaluating, 11 deferred, 3 retired, 1 out of scope and 7 unregistered;
seventeen candidates from four reviewed batches await integration. Preserve the
original stash and all 87 original export hashes. No provider messages, accounts,
analysis jobs or separate development environment are introduced.


## Review the third five-source batch without claiming new connectors (2026-10-06)

Review BioCyc, OMIM, Interactome3D, PDBTM and TCDB together and register all five
as evaluating. Preserve current access, native identity/format/coverage and reuse
requirements in `archive/local_work_2026-07/batch_03_source_review.md`. BioCyc
needs a session and database-specific limited/open terms; OMIM needs authorized
native data and current agreement. Correct Interactome3D's historical query
requirements: one protein uses uniprot_ac, an interaction uses queryProt1/queryProt2.
Observed access failure does not establish no-result or retirement.

The public PDBTM XML probe retains separate chain sequence/PDB axes, transforms,
history and an embedded nonprofit/commercial/no-modification agreement. The TCDB
probe is a headerless mixed-namespace assignment table with repeated pairs and
multiple assignments, not a protein-function inference. Keep both bodies outside
package data until applicable representation/redistribution terms and native
contracts are qualified. No credential, form submission, provider contact, data
fixture, analysis job, card mutation or delivered connector is added in this batch.

Historical counts are now 41 in use, 19 evaluating, 11 deferred, 3 retired, 1 out
of scope and 12 unregistered. Thirteen candidates from three reviewed batches
await integration; counts of completed reviews and delivered functionality stay
separate. Preserve the original stash and 87 original file hashes.

## Review a second five-source batch and recover native ClinGen validity (2026-10-06)

Review COSMIC, HPO, ClinGen, OmniPath and ELM together. Recover the public ClinGen
native gene-validity CSV with full preamble/document preservation, validation before
exact HGNC selection and independent native classification/inheritance/SOP/panel/
report/date assertions. Keep legacy report namespaces and unknown timezone;
file/classification dates do not supply scientific revisions. Not listed differs
from an explicit No Known Disease Relationship classification and access failure.
No strongest-class ranking, gene/protein merge, variant/clinical inference or
frozen card change. Curated content retains CC0 and requested attribution.

The other four remain evaluating with concrete requirements: COSMIC authorized
native data and redistribution; HPO exact release and current annotation/input
terms; OmniPath original-resource rights and opposing effects; ELM exact data
agreement and native class/instance/sequence scope. No authenticated or private data,
provider contact, motif-search job or external write. Historical counts are now
41 in use, 14 evaluating, 11 deferred, 3 retired, 1 out of scope and 17 unregistered.
Eight candidates from two completed batches are reviewed and awaiting integration;
review and delivered-connector counts differ. Preserve the original stash and
all 87 original file hashes. See `archive/local_work_2026-07/batch_02_source_review.md`.

## Review historical candidates in batches of five; recover scoped HPA summaries (2026-10-06)

Review HPA, GtoPdb, WikiPathways, Monarch and MEROPS together. Recover the
qualified HPA native single-gene JSON reader and independent literal RNA/protein
categorical assertions with exact gene scope, full raw response, unknown native
revisions and source terms. Do not restore the old gene/total-protein projection,
quantitative shortcuts or automatic enrichment. The other four remain evaluating:
current authorized native GtoPdb access and dual rights; exact WikiPathways
cross-reference selection; Monarch per-source rights and paging; MEROPS precise
native export/release/sequence scope and database licence.

A review outcome is separate from a delivered connector. The historical catalog
now has 40 in-use declarations, 10 evaluating, 11 deferred, 3 retired, 1 out of
scope and 22 unregistered candidates. Four from this batch are reviewed and still
await implementation. Preserve the original stash and all 87 original file hashes.
See `archive/local_work_2026-07/batch_01_source_review.md` for exact native probes,
prototype defects and next qualification steps; no external write was made.

## Recover SIGNOR headerless causal declarations without first-row loss (2026-10-06)

The preserved `fetch_signor` passed a headerless native TSV to `csv.DictReader`,
losing the first interaction and treating its values as keys. Recover the documented
field order with complete native text/column validation and independent standalone
SourceAssertions. Retain regulator A and regulated B, effect/mechanism, DIRECT,
residue/sequence/modification context, score, publication pointers and source
sentences. No query-name join, complex expansion, physical binding claim,
experimental class, principal pathway selection or current sequence projection.
Native TAX_ID can differ from the requested organism, or be blank/in-vitro -1;
do not relabel it. Native `No result found.` remains a query declaration, separate
from HTTP failure and biological absence. Unknown scientific revisions and received
scope remain explicit. Native supplied TSV/gzip readers preserve the original bytes
and bind exact metadata; generic snapshot TSV still requires a header. CC BY 4.0
comes from SIGNOR's own statement; linked publications retain independent rights.
Published release 0.13.0 and frozen card schema 0.3.12 do not change.

## Preserve APPRIS native annotation occurrences without transcript overwrite (2026-10-06)

Recover the historical `protein_drug_discovery.map_appris` requirement through
one qualified explicit-human-gene native exporter and independent standalone
SourceAssertions. The old transcript dictionary combined all rows and overwrote
principal attributes and dropped genomic range context; the actual TPI1 response repeats transcript IDs with
conflicting principal labels, names and genomic coordinates. Keep every native
occurrence and its response/index support. Do not select a principal isoform,
merge protein identity, parse genomic notes into residues or infer experimental
support. Provider-default scope, unknown assembly/dataset/record/sequence revisions,
empty received arrays and failed/missing access remain explicit. Query-bound
JSON/gzip snapshots and original-time archive replay use existing contracts.
APPRIS's own CC BY-NC-SA 4.0 statement is recorded, with both noncommercial and
share-alike flags in the existing terms rule; parent method inputs and publications
retain independent rights. Frozen schema 0.3.12 and release 0.13.0 do not change.

## Recover native Complex Portal declarations and independent participants (2026-10-06)

- The legacy mapper selected guessed search shapes, collapsed participant context
  and assigned predicted/curated classes from a boolean. Its query-protein check only
  read `interactors`. Recover one exact native CPX declaration and its full original
  participant occurrences instead; protein-wide search remains separately unqualified.
- Preserve complex prediction flags, ECO codes and confidence stars literally.
  Native HsTIM-containing CPX-14819 is ML-predicted and has null stoichiometry;
  absence of a flag or a zero/unknown count never establishes experimental support
  or an absent participant. ECO is source context, not Nextia Evidence.
- Keep features, unknown ranges, linked objects and native type/role alternatives.
  Some returned references do not close over the feature array. Do not repair the
  graph, infer binding contacts, expand membership into binary interactions or
  project positions onto current source sequences. Complex species is not imposed
  on every participant, and equal identifiers do not merge entities/occurrences.
- Preserve independent full-response support and exact query identity; native
  release dates do not supply record/sequence revisions or accession versions.
  Query-bound JSON/gzip snapshots retain caller declarations and optional original-
  byte digest verification. Replay retains original acquisition time.
- Official CC0 1.0 applies to the native service data; Apache software/branding and
  linked publication/resource rights remain separate. No card intake/schema change,
  search, secondary ID following, linked acquisition or calculation job is added.

## Recover native CATH domains and query-bound supplied files (2026-10-06)

- The historical CATH prototype retained domain ID/label in a generic protein card.
  Replace that shortcut with one explicit native domain summary and a source-domain
  subject. The historical protein-wide fetch declaration is not a qualified API.
- Require an explicit fixed release route, retaining it as the request declaration.
  Native responses do not state their release, record or sequence revisions.
  Do not fabricate observed versions from the route, hierarchy or retrieval date.
- Preserve independent ATOM/COMBS sequences, null PDB locations, ordered discontinuous
  segments and literal SEQRES/PDB correspondences. Do not infer UniProt identity or
  offsets. Native GO/EC assertions/support stay context, without new function classes.
- Bound supplied JSON/gzip files reuse strict snapshot intake with exact source/kind/
  domain/release checks and optional original-byte SHA-256. Caller metadata does not
  establish original remote access. Online/fixture/archive receipts stay distinct.
- Recover direct access only: no card schema change, source search, coordinate fetch,
  sequence scan or calculation job. Official CATH resource data carry CC BY 4.0;
  attribution and parent resource/publication rights survive separately.

## Complete the recovered isoform reader with explicit native sequence access (2026-10-06)

- The preserved residue tests supplied synthetic isoform sequences. Keep the recovered
  reader and add explicit UniProt parent-declaration/FASTA access, rather than making
  canonical sequence resolution or card creation fetch all isoforms automatically.
- IDs are source-declared, independent of names: P60174 isoform name `2` is ID
  `P60174-3`; suffix `-2` is not declared in the observed parent. Query only the
  explicitly selected `Displayed`/`Described` FASTA after validating all declarations.
- Missing/partial declaration scope, explicit not-listed selection, unknown/external/
  not-described sequences, unavailable files and failures remain separate. Do not
  repair FASTA, substitute canonical sequences or follow external sequence references.
- Keep the native FASTA and parent JSON, independent times/hashes and source-declared
  association. Parent entry/canonical versions and database release do not supply an
  isoform sequence revision. VAR_SEQ pointers remain raw; no variant reconstruction,
  canonical offset, structural mapping or automatic card intake is introduced.
- Independent sequence assertions can supply the existing `residue_knowledge@1`
  reader with original support. The frozen card and current canonical annotations
  remain unchanged; this adds no persisted schema field. UniProt data keep CC BY 4.0.

## Recover full native SWISS-MODEL Repository metadata (2026-10-06)

- Replace the preserved model-only synthetic projection with an unfiltered native
  v2 response and one assertion per occurrence. PDB references and homology models
  retain chains, paired alignments, scores, ligand/complex context and download URLs.
- Validate target sequence length/MD5 and every target alignment. MD5 hashes the
  target sequence, not a model; equal hashes/templates/rows do not merge occurrences.
  CRC64 stays literal. Template numbering is not an author/label mapping.
- Native API/query/creation/release dates do not state record/model/sequence revisions.
  Scores stay literal; no ranking, probability, quality class or current UniProt
  equivalence is inferred. Coordinates/ModelCIF/templates/publications/jobs remain
  unqueried; automatic card intake and frozen schema remain unchanged.
- Record the provider's CC BY-SA 4.0 data grant with attribution/share-alike and
  separate parent-resource/article terms. Resource/method citations describe the
  service, not the primary findings of returned PDB/template entries.

## Recover native AmyPro entries and qualify specialist prototypes (2026-10-06)

- The preserved AmyPro mapper accepted synthetic regions and assigned a default
  amyloidogenic/experimental class. Recover exact native entry access instead:
  one full public JSON export, validated before selection, with independent entry
  context and region assertions on the investigated sequence. Parent UniProt/PDB
  pointers, bounds, mutation strings, categories and prion strings remain literal.
- Individual `.json` downloads currently contain Python literals. Use the valid
  official complete JSON export without evaluating scripts/literals or repairing
  payloads. Received export count is not a native total or current completeness
  claim. Missing selection is export-scoped; empty regions retain entry context.
- Keep every distinct region ID, full sequence and native support hash. Parent
  bounds can disagree with investigated sequence length; preserve the discrepancy
  without applying an offset, merging identities or querying parent sequences.
  Export/entry/sequence revisions, methods and region-specific support are unstated.
  Native publication pointers remain entry-level declarations, not acquired articles.
- AmyPro data reuse stays NOT-STATED; its resource paper's licence is separate.
  ConSurfDB and FireProtDB are explicitly deferred with concrete reuse/native-contract
  triggers after reviewing official terms and v2 documentation. No restricted native
  results or fixtures are acquired for those two providers. Their legacy synthetic
  conservation/ddG rows do not establish a qualified scientific connector.
- The original stash and 87 exported files remain intact. No card intake, schema
  change, analysis job, publication or release is added.

## Recover explicitly selected EPPIC residue detail (2026-10-06)

- The legacy reader included `interfaceResidues` but silently accumulated later
  failures into a largely valid-looking bundle. Add a standalone explicit interface
  API: read full native context, validate the requested interface, then read only
  its residue detail. Preserve independent times/hashes and successful earlier
  acquisition on a later failure; no missing detail becomes an empty table.
- Keep all per-side result occurrences, including zero buried area, quoted NaN
  fractions, unknown region codes, entropy sentinels, null labels and native serials.
  The response includes non-contact residues, so its row count never becomes contact
  membership. ASA/BSA follow the source's square-angstrom convention, retaining raw
  native values. Equal names/numbers on both sides are not merged.
- Provider code documents SEQRES/no-SEQRES numbering ambiguity. Preserve original
  serials and native interface/chain/operator context without canonical, author/
  insertion or label projection. Source sequence/calculation revisions are unknown;
  two GETs do not establish an atomic calculation revision. Other interfaces,
  sequences, coordinates and jobs stay unqueried; no card enrichment or schema change.
- Existing EPPIC data reuse remains NOT-STATED; software/paper rights are separate.
  The public native test response is declared in the fixture notice and remains
  local unreleased recovery. No new redistribution permission is inferred.

## Recover IntAct with native participant and page scope (2026-10-06)

- Replace the 15-column prototype and its assumption that the query must be B
  whenever it is not A. Require exact `uniprotkb` declarations in primary/alternative
  ID cells, preserving all 42 MITAB 2.7 columns, native interaction identifiers
  and result occurrence locators. Parse quoted delimiters only in identifier cells.
- Read one bounded first page, retaining native counts, full observed text, caller
  cap and `intact_mitab_page@1` scope. Query rows are not unique partners or complete
  biological coverage. Validate all supplied rows before selection; failed,
  unavailable and explicitly empty responses remain distinct.
- Map independent `interactions.observations.intact` SourceAssertions. Keep native
  negation, association/proximity, complex expansion, roles, methods, score literals,
  features and parameters. No `interacts_with` relationship, experimental/direct
  class, calibrated probability, parameter unit or canonical placement is guessed.
- Service versions/native dates are context, not record or sequence revisions.
  Archive replay retains original times and count/service headers. Data follows
  the official IntAct CC BY 4.0 statement; software and linked publication rights
  stay separate. Existing UniProt interaction support remains; no enricher is added.

## Recover residue-set composition with explicit selection and denominator (2026-10-06)

- The legacy helper counted repeated residue rows, mixed one-/three-letter labels
  and dropped unnamed rows from its denominator. Recover the counting requirement
  through `Card.residue_composition`, reading concrete positions on one supported
  sequence axis under `residue_set_composition@1`. Sequence characters determine
  types; caller row names do not. Repeated positions count once, while each original
  duplicate occurrence remains visible. Equal numbers on other chains/sequences
  are not identity and are not automatically projected.
- Preserve B/J/X/Z explicitly as unresolved types in the full unique-position
  denominator. U/O remain concrete symbols; infer no biochemical classes or parent
  types. Concrete fractions plus the unresolved fraction cover the denominator.
  Empty selection yields count zero and no invented undefined fraction; missing
  sequence and invalid/out-of-range selections fail instead of yielding emptiness.
- Sequence support keeps the actual source subject, source/retrieval/revision,
  complete assertion snapshot hashes and stored card pin. Noncanonical axes need
  native subject-bound sequence declarations; different content under one sequence
  reference is refused. Invalid matching declarations are reported separately;
  canonical support gaps stay explicit. Identical sequences never imply projection.
- The selected set is caller-declared. This reader does not establish cavity/site
  membership or copy the prototype's remote DoGSite orchestration. Original cavity
  declarations and exact structural mappings remain separate future inputs. No
  geometry, jobs, source acquisition/credit, card mutation, SourceAssertion creation,
  persisted schema field or cross-component exchange contract is added.

## Recover AlphaFill/LIGYSIS with native model and segment scope (2026-10-06)

- AlphaFill metadata describes an existing filled model and independent transplant
  alternatives. Keep the exact AFDB fragment, native compound/analogue labels and
  donor/alignment numbering; do not infer chemical equivalence or observed target
  binding. Keep RMSD and transplant clash score as angstrom quantities, with full
  original PAE/clash/validation context. Software/run date is not record revision.
  Validate the native payload directly because the served schema has misplaced
  properties and names that differ from current responses. No silent schema repair.
- LIGYSIS exposes public result HTML for an explicitly chosen segment. Read the six
  source JSON literals, preserve the entire page and fail on changed/ambiguous
  layouts. Do not evaluate JavaScript, invent a JSON API, fetch linked assets or
  use embedded server paths as downloadable URLs. Map the full site table, not
  the initially selected site's partial residue table. Retain clusters/scores,
  percent RSA, native membership/counts and unknown sequence/revision. No canonical
  projection, reconstructed individual ligand references or functional ranking.
- Both connectors use shared transport, original-time archive replay, source-local
  validation, ArgDigest and detached acquisition. Unknown versus null/zero remains
  explicit. Missing fixtures/HTTP failure never establish biological absence.
  Provider source terms govern data: AlphaFill acknowledgement and parent terms
  remain distinct from BSD software; LIGYSIS data reuse remains NOT-STATED despite
  free/commercial web access, MIT code and an open-access paper.
- This is standalone development source access. Automatic card intake, residue
  projections, downloads/jobs and frozen schema 0.3.12 changes are not implemented.

## Recover GlyGen modification context without guessed PTM status (2026-10-06)

- Replace the preserved parser's assumed exact canonical placement and universal
  curated class with literal native categories, original support pointers and
  explicitly source-scoped sequence coordinates. Keep glycosylation and
  phosphorylation as separate independent assertions, including alternatives.
  Peptide `site_seq` is not a residue name. Provider isoform correspondence remains
  a native comment; no local alignment or current-UniProt coordinate claim follows.
- Use the provider's public GET detail route without pagination. Require native
  accession/sequence/length and exact modification-table totals. Other raw sections
  remain unqualified. Only a positive single site within the source sequence gains
  a normalized location; ranges, missing numbering and out-of-axis values stay raw.
  Local row index/hash locators retain duplicates without claiming provider IDs.
- Keep current record/sequence revisions unknown. Introduction history and Swagger
  version are separate context. Source categories and listed publications/providers
  are not experimental confirmation, automatic curation or separately acquired credit.
- Record reviewed CC BY 4.0 database terms with original-source attribution and
  separate underlying rights. Freeze the full unmodified public HsTIM response.
  Add no automatic card enrichment, residue-view extension or frozen-schema change.
- Register iPTMnet as evaluating: both public substrate checks returned HTTP 503.
  Its preserved parser remains useful but unqualified; failure is not source absence.
  No synthetic replacement is claimed as a native response.

## Recover EPPIC/PDB-REDO without silent structure replacement (2026-10-06)

- EPPIC bundles unchanged entry/interface/assembly responses, preserving separate
  acquisition, source times/hashes and native run parameters. Validate exact entry,
  interface and cluster identities and original numeric domains. Preserve native
  method calls, score sentinels, alternative and unit-cell assemblies. IDs/chains/
  operators stay source-scoped; no residue or current-UniProt projection is inferred.
- Map interface area as a PyUnitWizard quantity in square angstroms, as the official
  EPPIC interface table states. Keep raw source objects/coordinates in metadata;
  calculate no geometry and select no assembly. EPPIC software versions, releaseDate
  and the UniProt run release do not establish a prediction-record revision.
- PDB-REDO reads existing data.json and separately requested versions.json, keeping
  original files intact. Map deposited, baseline, restrained and final R-factors
  independently; preserve null/zero/missing values and native input/software context.
  Pipeline version/date is not a databank revision. Do not fabricate coordinate URLs,
  replace models, calculate an improvement or submit a re-refinement job.
- Keep success/empty/unavailable/failed access distinct. A later EPPIC component
  failure retains earlier access receipts and cannot produce a complete bundle.
  PDB-REDO's observed 1HTI HTTP 500 establishes only a failed request.
- Preserve EPPIC data reuse as NOT-STATED; neither GPL software nor Apache API
  documentation grants a prediction-data licence. Classify PDB-REDO's explicit
  original-file reuse policy as FREE-WITH-ACKNOWLEDGEMENT with original/parent
  attribution conditions. Fix the unpublished NOT-STATED retention branch to keep
  redistribution unknown instead of granting it; established licences are unchanged.
- Make the existing showcase storage/curation tests prepare their own detached
  cards. The full 12-worker run exposed their dependence on another test executing
  first; original/curated snapshot integrity must be meaningful in isolated runs.
- Add no automatic card enrichment, persisted field or frozen-schema change. Retain
  the stash and 87 byte-identical original exports. Other specialist sources remain
  separately scoped candidates; no remote publication is part of this recovery.

## Recover PDBe validation as literal structure-scoped metrics (2026-10-06)

- Recover explicit entry-wide percentile access from the preserved prototype,
  using the current documented PDBe route and one PDB ID per call. Validate exact
  native entry identity, finite raw values and 0–100 percentile domains. Preserve
  unknown metrics, additional native context and optional relative percentiles.
- Keep raw values distinct from archive-wide and comparable-entry ranks. Do not
  fabricate missing metrics, experimental methods, metric units, quality classes,
  thresholds, comparison population counts or pipeline/statistical revisions.
  The API service version is not the unstated scientific-data revision.
- Emit one independent SourceAssertion per metric with the PDB structure subject.
  Do not apply the old `experimental_quality_assessment`/`database_inference`
  classes, enrich cards, project residue positions or alter frozen schema 0.3.12.
- Observe online and supplied-file acquisition and original-time HTTP archive
  replay. An explicit empty metric collection differs from missing fixtures and
  failed requests; a 404 alone does not prove validation absence.
- Review EMBL-EBI terms and wwPDB archive CC0 scope independently. A separate
  PDBe validation API-response licence remains `NOT-STATED`; PDBe-KB terms are
  not transferred. Preserve native public fixture bytes, hashes and retrieval gaps.
  Retain the original stash and exports; EPPIC/PDB-REDO remain separate candidates.

## Recover MobiDB, SIFTS and source metadata on current contracts (2026-10-06)

- Use the documented MobiDB v1 single-protein export instead of restoring the
  legacy document endpoint. Validate the complete native identity/sequence/release,
  intervals and count/continuation headers. Preserve all annotation sets, series,
  semantic/unit declarations, native normalized/stored coverage and reported issues.
- Preserve curated, homology, derived and prediction bases as the provider states
  them. Do not interpret native `evidence` as MOLI Evidence. Map disorder and PTM
  intervals independently, retaining original labels, providers and provenance;
  unknown PTM experimental basis remains unknown. Exclude sets with reported
  normalization losses under `mobidb_valid_region_sets@1`, retaining them raw.
- Extend the unpublished `residue_knowledge@1` reader to native MobiDB disorder
  features on its explicitly selected source axis, with exact subject and complete
  sequence/hash support. Do not fabricate an IDPO term or place same-sequence
  observations on the canonical card axis automatically.
- Recover SIFTS as one explicit PDB mapping query, keeping every native protein
  or isoform reference, entity, author chain, label asym ID and endpoint/insertion
  number. Independent assertions have the structure subject. Source endpoints do
  not justify calculated residue offsets or entity/sequence equivalence. Release
  and referenced sequence revisions stay unknown. Review EMBL-EBI terms without
  assigning an unverified SIFTS-wide or PDBe-KB licence.
- Preserve MobiDB's required continuation/count headers in the existing shared
  HTTP archive. Replay still uses original source times and never new network
  requests. Add no competing transport or runtime dependency.
- Generate the public metadata catalog and category profiles from the current
  registry under `registry_catalog@1`, with all statuses/access/terms/limitations
  and code-derived limits. Package JSON for offline reading. Adoption status is
  not health, readiness, complete coverage or a query activation policy; old
  hard-coded `verified`/`production_ready` profiles are not restored.
- Add no automatic card enrichment, new persisted field or frozen-schema change.
  Retain the complete stash and all original exports; other specialist integrations
  and consumer projections remain qualified separately.

## Recover direct AlphaMissense substitutions with explicit prediction scope (2026-10-06)

- Select one exact full canonical human AlphaFold DB descriptor and its declared
  native amino-acid substitution artifact. Keep the full discovery response,
  including unqueried isoforms. Refuse ambiguous/fragmented descriptors, unrelated
  proteins, unsupported sequence scope and changed host/artifact identity.
- Validate every CSV row before a positive output cap: headers/width, unique
  substitutions, positions, reference amino acids, alternatives and finite scores
  in [0, 1]. Retain native numeric literals, missing values and provider classes;
  unknown classes remain explicit. Do not reconstruct or threshold classes.
  Keep code recognition under `native_alphamissense_class_vocabulary@1` in
  validation metadata, separate from the provider's asserted classification.
- Map independent source assertions with `knowledge_class=predicted` and an
  explicit AlphaMissense source sequence/hash. Host discovery sequence binding
  does not establish current UniProt or isoform coordinate equivalence.
  The host model version/date is not the unstated prediction-artifact revision.
- Preserve native CSV bytes/hash, parsed row count, output cap and named
  `single_aa_substitution_coverage@1` grid coverage separately. Missing grid rows
  do not establish biological absence. Missing declarations do not query/credit
  the score resource; failed declared downloads remain failures.
- Keep host discovery and prediction artifact acquisition separate, with shared
  HTTP archive replay and original times. Consumer-specific discovery validation
  preserves the existing AlphaFold public failure contract. Register reviewed
  CC BY 4.0 prediction terms and a native public fixture, with requested bibliography.
- Add no automatic card enrichment, persisted fields, isoform/genomic artifact
  reconstruction, clinical assertion or new model inference. Frozen schema 0.3.12
  and the complete original stash remain unchanged.

## Recover explicit sequence candidates without changing entity resolution (2026-10-06)

- Add `exact_sequence_candidates@1` as a standalone raw/FASTA candidate tool.
  Reject invalid/multiple records before access. Normalize whitespace/case and
  an optional final stop, retaining input hashes and the literal header.
- Search UniParc with native MD5, then compare full archive and current UniProt
  canonical sequences. Keep every matching entry separate. Equal sequences,
  shared archive records and historical references do not establish entity identity.
  Require exact queried primary accessions; redirected/alias responses are explicit
  validation failures. Optional taxonomy filtering is exact, without descendants.
- Preserve native `.N` revisions as associations, without fetching historical
  sequence versions. Explicitly exclude `-N` isoform references as unqueried.
  Cap archive rows and canonical checks separately; keep native reference order,
  unfinished scope and per-entry failures. Retain accepted rows/candidates if a
  later page fails. A single candidate in a partial report is not unique identity.
- Use shared online/fixture acquisition and archive replay, with native totals,
  same-source/query continuation guards, consistent releases and page receipts.
  Map archive declarations separately from current sequence support, retaining
  full assertion snapshot hashes, original native metadata and retrieval gaps.
- Register UniParc under official CC BY 4.0 database terms and declare the public
  native fixture. Other database/publication rights remain separate. Add no card
  enrichment, automatic resolver heuristic, identity merge or frozen-schema change.

## Recover richer residue reading as a detached view (2026-10-06)

- Add `Card.residue_knowledge`, named rule `residue_knowledge@1`, separately from
  the existing `residue_annotations@1` readers. Keep their previous results intact.
- Read amino-acid-type properties/statistics independently from position tracks
  and DisProt region assertions. Retain providers, metrics, state definitions,
  sample context, units and exact original SourceAssertions. A reference frequency
  does not become a positional probability; native AAindex `NA` is not zero.
- Require explicit full source sequence/id/subject and optional matching hash for
  positional inputs. Canonical placement requires exactly matching identity and
  content. Explicitly selected source/isoform sequences remain on their own axes;
  equality to the canonical string does not establish identity or placement.
- Pin complete input assertion records, including metadata/revisions, so different
  revisions sharing an assertion id remain distinct. Missing samples and incompatible
  scope remain separate from zero/received data. Invalid dense/sparse positions and
  conflicting declarations are refused or reported unplaced.
- Add no new card field/schema, source access, attribution, prediction, alignment
  or isoform reconstruction. Supplied original assertions remain separate from
  card persistence and runtime acquisition sidecars.

## Recover supplied snapshot intake and bounded DisProt access (2026-10-06)

- Add explicit JSON/JSONL/NDJSON/CSV/TSV/gzip reading with original byte hashes,
  optional SHA-256 verification and detached caller declarations. Local read time
  never substitutes for original source retrieval. The generic loader provides
  neither acquisition credit nor card intake; native clients validate its payload.
- Add direct DisProt accession search with online, fixture and bound supplied-file
  clients. Retain native search/region counts, acquisition/replay identity and
  incomplete default-region scope. Failed API routes never establish source absence.
- Map only the explicit native disorder structural-state term, with coordinates
  on the identified DisProt sequence. Shared UniProt accessions do not establish
  coordinate equivalence; no current-sequence or isoform placement is inferred.
  Retain native region revisions and publication pointers, unknown global release
  and missing underlying bibliography. These remain database SourceAssertions.
- Keep the retrieved public fixture's native coordinates and all returned regions;
  trim publication quotations/HTML and unrelated fields, document hashes and CC BY
  4.0 database terms. Linked article rights remain separate. No automatic protein
  enrichment or frozen card-schema change is made.

## Recover useful pre-pull local work without reverting current contracts (2026-10-06)

- Preserve the complete original stash and export original bytes locally. Inventory
  all 91 paths; keep the 87 useful historical files under ignored `recovered_work/`.
  Archive the source catalog and requirements with current-registry dispositions.
- Reimplement notebook reports, canonical residue readers (`residue_annotations@1`)
  and explicit AAindex1 source access on current cards, SourceAssertions, argument
  contracts and shared acquisition transport. Do not change frozen schema 0.3.12.
- Reports and residue views are offline derived readers. They preserve pinned
  input/support, units and gaps without new credit, identity resolution or isoform
  reconstruction. Disulfide annotations apply only to their endpoints.
- AAindex native values are reference assertions about amino-acid types. Preserve
  literal numbers/NA, bibliographic pointers and unknown units/version/terms; do
  not reuse the prototype's guessed units or infer positional protein properties.
- Legacy evidence stores, unbound ligand cards and the mislabeled PTGS2 file stay
  historical until scientific identity/support and migration can be established.
  Newer current implementations supersede old resolution, caching and governance.
- Use the shared Python 3.14 development environment for all recovery validation,
  as the maintainer requests. No separate installed-artifact qualification is
  part of this local recovery. See `archive/local_work_2026-07/README.md`.

## Preserve references declared by ChEMBL indications (2026-10-06, #108)

- Project native `indication_refs` as incomplete pointer citations, with the role
  `source_cited_reference`. A trial registry, regulatory label or classification
  pointer is not automatically a scientific article or an observed target access.
- `chembl_indication_references@1` retains each native form and every occurrence,
  bound to its indication/molecule/disease row, received page/query/hash or original
  fixture result. Preserve grouped identifiers and overlapping EFO/MeSH query
  occurrences even when the scientific client deduplicates the returned row.
- Credit only received pointers, including completed pages before later failure.
  Keep target access, missing metadata and malformed/absent forms explicit. Do
  not follow links, invent authors/titles/years, infer permissions or overwrite
  fuller host citations. Original references survive archive reuse and inert
  portable Ackredit exports in the enclosing workflow.
- Keep scientific client returns, SourceAssertions and frozen card schema fixed.
  Example `@5` keeps its format: study metadata remains undeclared and cited
  studies remain unfetched. Full underlying study bibliography is still #108 work.
- Call the possible finer #29 operation **filtering by terms of use**, rather
  than source pruning. It would produce a derived view/deck with explicit support
  changes; it must preserve original provenance, citations and the original deck.


## Observe disease channel and identity/variant lookups (2026-10-06, #108/#125)

- Observe built-in DISEASES channel access, ClinVar `variants` and MedGen `concepts`
  in enrichments and public source envelopes. Retain native query/page/file hashes,
  version bases, original access, counts/caps/order and completed intake on failure.
  Do not claim direct access to publications from nearby source statements.
- Keep each DISEASES original receipt on its existing memory index. Header checks
  do not redate the scientific index. Preserve disk JSON format; older cached
  origins/times remain unknown, with the legacy client-clock fallback explicit.
  Channel scores and native resource/text-mining pointers stay separate.
- Treat missing native E-utilities fields, omitted summary UIDs and malformed
  classification shapes as connector failures. Missing fixtures are unavailable;
  ClinVar fixture database versions cannot merge silently. Distinguish ClinVar
  database build and accession revisions from MedGen database `lastupdate`.
  Counts/limits are per gene or concept batch, not unique workflow entities.
- Refuse MedGen identity when native records name multiple UIDs for one concept
  or its search is capped. Preserve those native pairs and received scope in the
  failed trace; never choose by response order or infer absence from a cut.
- Keep transport credentials out of recorded request/retry/archive identities.
  Send the actual key only on the service request, retain native response bytes
  and permit credential rotation for the same archived scientific query.
- Compile verified DISEASES/ClinVar descriptions and the recommended MedGen resource
  citation. Underlying studies, submissions and terminology citations remain
  explicit gaps. Example `@5` retains original `@1`–`@4` reports and their gaps;
  no reconstruction, new reader credit or scientific schema change is introduced.
  Support-aware admission (#29), non-protein packets (#71), public delivery and
  shared consumer guarantees remain pending.

## Observe association intake and disease-deck builds (2026-10-05, #108/#124)

- Observe built-in Open Targets `associations`/`targets` and Orphadata
  `associations`/`genes`, including public envelopes and ordinary enrichments.
  Preserve queries, page/file/lookup identities, versions, source order/counts,
  original retrieval and actual attempts. Scores remain native statements, not efficacy.
- Keep Open Targets page versions/counts separate; refuse scientific merges across
  changed versions/counts and retain completed page intake with its terminal failure.
  Explicit null entities are evaluated absence; missing fields and malformed
  JSON/native fields are connector failures. Missing files are unavailable (#124).
- Keep Orphadata's receipt on the exact existing cached index. Preserve original
  scientific/runtime times across memory/archive reuse (#124); old bare indexes
  cannot recover origins. Reject malformed/unrelated XML in client loading,
  preserving the public parser. Absence covers indexed SwissProt associations;
  fixture subsets and native validation pointers retain their limited scope.
- Disease builders expose detached intake traces with original input/support pins,
  final deck/member pins, executing package/times, rule/limit, source outcomes and
  exclusions. Stored inputs and custom clients do not establish source access.
  Scientific rules, card schema and default storage stay unchanged.
- Compile the complete Open Targets article and Orphadata's recommended dataset
  citation from primary metadata; underlying study metadata remains a gap. Advance
  the example to `@4`, preserving genuine `@1`/`@2`/`@3` reports without acquisition
  or new credit. Other disease families, admission (#29), packets (#71) and shared
  consumer contracts remain open. Delivery and remote qualification are pending.

## Observe MONDO index queries and preserve release integrity (2026-10-05, #108/#123)

- Observe built-in term/equivalence access through the existing runtime formats and
  host Ackredit capture. Keep raw/normalized identifiers, native identity/reference
  forms, OBO header version, exact file/lookup identities and source-scoped bibliography.
  MONDO declarations do not establish access to imported terminologies or publications.
- Carry the original download receipt with the exact process-cached index. Memory
  lookup and release-selector requests have separate scopes and current attempt counts.
  Preserve original file response times in scientific results as well as runtime
  records across memory/archive reuse. A pre-existing index without a receipt states
  unknown origins and retains an explicitly identified legacy source-time fallback.
- Correct the source-client integrity defects in #123: reject obvious non-OBO and
  invalid UTF-8 documents as connector failures before caching; distinguish missing
  fixture files from absent terms. Keep native partial term-stanza fixtures supported.
  The public parser utility remains unchanged; this is no complete OBO validation.
- Keep fixture subsets, empty equivalence queries, unavailable, unqueried and failed
  outcomes distinct. Failed access adds no completed-source credit. Valid mappings,
  identity rules, card field shape/schema, stored snapshots and default persistence
  remain fixed. Direct disease resolution retains exact result/resolution traces.
- Version the local disease example as `@3` for MONDO observation; accept original
  `@1`/`@2` bundles without recreating missing science or credit. Required Open Targets,
  Orphanet, other disease sources and deck-operation observation remain #108 work.
  Delivery is local; no new release or shared recording contract is claimed.

## Admit disease decks conservatively with complete retained support (2026-10-06, #29)

- `disease_deck_admission@1` requires complete exact membership/input bindings and
  admissible whole embedded support. Unknown/restricted shared context refuses the
  operation with a detached item-level report, rather than returning a deck with
  absent support. Source pruning remains pending; no historical registry is inferred.
- The #126 integrity fix checks that each built candidate is actually stated by
  the current member's bound identifier assertions and resolved identifier fields.
  Another candidate's valid native basis is partial, never admissible identity.
  This tightens the unpublished explanation rule without changing historical
  stored reports, source-stated equivalence or the card schema.
- Judge resolved items and every retained raw SourceAssertion separately, including
  unused statements. An allowed alternative does not license a retained raw copy.
  Known depositor terms for a projected relationship do not establish permission
  for the complete raw source record; undeclared per-record rights stay unknown.
- Filter whole member cards only. Preserve native candidate/input bases and exact
  retained member pins. Move removed member identity references into explicitly
  historical exclusion metadata; never present missing identity as active support.
- Record original deck/member/support pins, current registry declarations, reasons,
  obligations and versioned operation in a separate derived deck. JSONL/SQLite and
  pinned knowledge-store reads preserve them without source access or runtime credit.
  Original acquisition/attribution sidecars remain bound to the original deck.
- Delivery remains local and #29 remains open for finer admission, per-record raw
  rights, historical registries and packet scopes. The disease journey keeps its
  existing `@5` receipt format; separate SDK tests exercise this bounded operation.

## Pin disease membership to native rows and original identity (2026-10-05, #91/#112)

- Version builders as `disease_targets@2` and `disease_drugs@2`. Keep source-native
  rows as SourceAssertions; membership, ranking and identity projection remain
  named derivations. Retain Open Targets' full returned record/order/count as well
  as individual rows, Orphanet's native rows and ChEMBL's complete indications.
- Keep the supplied MONDO card unchanged. A separate revision carries additional
  native assertions. `meta.support` under `sabueso.disease_deck_support@1` embeds
  both snapshots/pins for portable JSONL/SQLite decks; it adds no card field,
  predicate, schema or knowledge-store table. Source rows remain scoped context,
  without constructing new selected disease fields or project Evidence.
- Bind kept, capped, unbuilt and unsupported-product candidates to exact native
  assertion items and original MONDO identity. Kept members also bind their actual
  card state and molecular/protein identity support. `disease_deck_explanation@1`
  checks missing/misbound identity, native rows, scores and source row order without
  acquisition or new credit. Old metadata-only decks explicitly lack that support.
- Saving a deck alone stores its input, assertion-bearing revision and members
  atomically. The disease head can advance to the support revision; the original
  input pin remains readable. Export/import preserves the embedded support.
- `disease_deck_terms@1` reports member and all embedded native-source terms.
  Member-only admission cannot prune this support correctly. The initial refusal
  is superseded by conservative `disease_deck_admission@1` above; source pruning
  remains #29. Reports do not grant rights.
  The bounded admission need is recorded in
  [#29](https://github.com/uibcdf/sabueso/issues/29#issuecomment-6003107144).
- Version the local disease example as `@2`; its reader still accepts original
  `@1` bundles and preserves their reports/gaps. Required disease-source observation
  and full bibliography remain #108; non-protein packets remain #71. Delivery is local.

## Keep disease journey support and observation gaps explicit (2026-10-05, #112/#91/#108)

- Exercise existing disease resolution/deck/grouping routes in a public independent
  producer/reader/reacquisition example before extending the SDK. Use separate
  MONDO-anchored target and drug questions; infer neither cross-disease links nor
  efficacy, approval or identity from names/phase metadata.
- Preserve exact card/group statement pins and original named explanations. Keep
  original disease-deck membership metadata with its missing assertion/input pins
  explicit; never manufacture statement support or an observed execution from it.
- Export original runtime attribution for observed operations only. Unobserved
  disease sources and missing indication bibliography remain declared gaps.
- Scope the next implementation to exact disease-deck membership/input support
  (#91), then disease source/deck-operation observation (#108). Disease packets
  remain #71 work; the example does not define a shared MOLI recording format.

## Correct molecular source counts without inventing absence (2026-10-05, #122)

- Version the corrected classification as `knowledge_state@5`. A successful report
  with no usable count is `known` with `count=None`; a mixed/incomplete response
  remains `partial`. Keep the known subtotal and exact unknown-count report indexes.
  Never turn a missing/unusable count or unrecognized outcome into evaluated empty.
- For molecular record intake, ChEMBL/CCD/PubChem native returned record-id lists
  can supply a count. A UniChem native compound id counts one returned compound;
  its linked databases are not direct acquisitions and are not additional records
  from those databases. Explicit area counts take precedence. Do not reconstruct
  request membership/counts from nearby SourceAssertions.
- Keep missing batch ids, failed/incomplete/capped requests and original report
  versions visible. A declared partial/capped empty subset is still partial.
  Native `not_found` reports retain their missing ids and query scope; they do not
  establish external absence when the fixture/archive is unavailable.
- Separate small-molecule ChEMBL indication reports into
  `relationships.investigated_for` and ClinicalTrials.gov reports into
  `relationships.tested_in`; molecular record intake stays in `records`.
  Requested study counts are not returned study counts. This classifies existing
  reports; it does not reconstruct unrecorded operations or query new sources.
- Version the explanation as `knowledge_state_explanation@2`, with each counting
  basis, field, relative report index and original `quality.enrichments` index.
  Exact pinned SourceAssertions remain separate scientific context with
  per-request membership explicitly `not_recorded`.
- Card intake/schema/source assertions stay unchanged. New classifications and
  packets use the new rules; frozen packets and original producer reports retain
  their original rules, pins and attribution. Payload-only readers fetch nothing
  and add no credit. This is local development, not a published replacement yet.

## Adopt the next roadmap after 0.13.0 (2026-10-05, #112)

- The maintainer approved the review of the original architecture, MOLI Knowledge
  role and independent-user promise as the basis for the next roadmap.
- First define and demonstrate three standalone SDK journeys: protein/comparator,
  molecule/activities and disease/related entities. Use their gaps to schedule
  bounded query, explanation, required traceability, history and scale work.
  User documentation and independently readable saved support are acceptance
  requirements, alongside scientific examples and appropriate regressions.
- Prioritize peptide identity and a bounded use as the next scientific expansion,
  before selecting sources or suppliers. Keep clinical, isoform and literature
  objectives visible; local-mirror work #101 remains postponed.
- Coordinate Nextia/Context Assembly, ProjectRecord/Recorda and modeling exchanges
  in parallel with their owners. Standalone Sabueso development does not wait for
  consumer readiness. Shared contracts remain with MOLI; modeling remains with
  MolSysSuite. Both foundational and pilot-driven routes continue.
- Record pending decisions on query scope, entity representations, reproducibility/
  export, literature validation and public contract stability in `ROADMAP.md` and
  `RISKS_AND_OPEN_QUESTIONS.md`. This adopts development priorities, not new API
  semantics, shared contracts or a release schedule.

## Observe chemical identity acquisition and ligand-deck intake (2026-10-04, #108)

- Observe CCD component batches and UniChem InChIKey/source-id lookups through the
  existing required acquisition adapter. Keep normalized logical queries, native
  POST/wire/decoded response identities, original archive times/references, retries
  and completed subsets. A CCD iterable is materialized once before observation.
- Distinguish evaluated empty answers, unavailable fixtures, unqueried offline
  access and original failures. Mixed CCD batches retain per-component outcomes;
  received data before a processing/read failure remains partial, never a complete
  acquisition. Missing fixtures never establish external source absence.
- Keep source versions explicitly unstated. CCD release status/dates and UniChem
  UCI values do not become release versions. Preserve UniChem's native linked
  source forms and existing first-returned-compound selection basis without
  claiming those providers were queried, inferring identity or changing mappings.
- Credit verified CCD/RCSB distribution and UniChem resource descriptions. These
  describe the resources, never experimental findings or linked-provider access.
- Capture `resolve_molecule_card` intake at exact card/resolution pins and expose
  detached `Deck.acquisition_trace` for `ligand_deck`, with native deck snapshot,
  result card pins and input protein pin. Original JSON sidecars remain host-owned;
  loading payloads or deriving a deck creates no trace or credit. Other deck
  operations/results, other sources and custom clients remain explicitly uncovered.
- Scientific schema, hashes, serialized cards/decks, source returns/exceptions,
  identity/class rules, published fixtures and release receipts remain unchanged.
  MOLI still owns ProjectRecord/Recorda persistence and correlation contracts.

## Count ligand measurements separately from source records (2026-10-04, #118)

- Default to `ligand_measurement_count@2`: count distinct included group ids across
  every matched measured-molecule item, including source/parent forms. Summing
  each item's group count could still count a cross-item group more than once.
  Add `bioactivity.records` for distinct included source relationship ids.
- Expose keyword-only `counting_rule` through `ligands`, `compare_ligands` and
  `explain_ligand`, preserving positional compatibility and validating through
  ArgDigest. Explicit `ligand_measurement_count@1` reproduces the published numeric
  source-record counter; both rules add record counts and pinned counting metadata.
  This is a versioned read-time integrity correction, not a stored-schema migration.
- Advance the unreleased crossing explanation to `ligand_deck_explanation@2`:
  preserve exact counted group/record ids, selected counting basis and original
  pinned source support. Historical card/deck reads apply the explicitly selected
  policy without acquisition, new credit or rewriting saved knowledge.
- Retain `measurement_identity@1`, `bioactivity_class@3`, assay filters, ambiguity,
  discordance, class voters, copy-only fallback, unmatched records and site rules.
  Groups never imply independent experimental confirmation. Published 0.12.0
  artifacts, schemas, fixtures and release receipts remain immutable.

## Explain stored ligand crossings and site classes at distinct card pins (2026-10-04, #91/#118)

- Add `Card.explain_ligand_site(ligand_site_ref)` under
  `ligand_site_explanation@1` and `Card.explain_ligand(molecule_ref, deck, ...)`
  under `ligand_deck_explanation@1`. Exact native site ids and SmallMoleculeCard
  ids/options are digested. No alias resolution or source acquisition occurs.
- Retain actual `annotated_site_overlap@2` outputs with complete selected field
  support, alternatives/conflicts, numbering and structure-instance context.
  No stored annotation/overlap is not source absence; aggregate contacts never
  imply instance-level chain spanning. Relevance statements retain source roles.
- Collect actual deck-crossing identity/class/name choices; protein and molecule
  inputs retain distinct relationship/assertion pins and original source versions.
  Nested measurement/site explanations keep their own rules and quantity policies.
  Duplicate deck members remain multiple partial items instead of selecting a pin.
- Record native deck snapshot/membership/metadata context without inventing a
  KnowledgeStore reference. Load the original saved deck separately for historical
  reads. Readers fetch nothing, mutate no card/deck/attribution and add no credit.
- Report the reproduced source-record counter labelled measurements in #118.
  Preserve the existing public view here and state its actual counting basis;
  nested bioactivity support retains group/record counts. Its correction is separate
  work. Scientific class policies, stored schema and published artifacts are unchanged.

## Retain unresolved activity-only copy pointers without changing grouping (2026-10-04, #117)

- The provenance branch previously skipped an absent activity-only original when
  no assay pointer was present. Record the existing `original_not_on_card`
  diagnostic with the exact `copy_of` pointer before that early exit.
- Keep the final singleton filter: later provenance/statement resolution removes
  the diagnostic. Successful exact pointers, assay recovery, candidate selection,
  grouping edges, class voters and copy-only fallback are unchanged.
- This completes an existing diagnostic contract, so retain `measurement_identity@1`
  and `bioactivity_class@3`. No scientific grouping or classification policy changes;
  stored card schema and published artifacts remain immutable.
- An unresolved pointer describes the local stored card, never negative source
  knowledge. A statement join does not prove that the named original was acquired.
  Exact pointers/source support survive current and historical explanations without
  new acquisition, assertions, card mutation or execution credit.

## Explain actual measurement joins and bioactivity voters at card pins (2026-10-04, #91)

- Add `Card.explain_measurement(measurement_ref)` and
  `Card.explain_bioactivity(molecule_ref, include_indirect=False, thresholds=None)`
  under `measurement_group_explanation@1` and `bioactivity_explanation@1`.
  ArgDigest checks exact native selectors and existing quantity-bearing options.
- Collect the actual decisions of `measurement_identity@1` and
  `bioactivity_class@3`; preserve their ordinary outputs. Joins retain publication,
  molecule keys, declared-copy selector and precision quantities. Connectivity
  inside a named copied assay is measurement provenance, never molecular identity.
- Retain each included group's voters and classes, non-copy preference and explicit
  copy-only fallback. Strongest-class selection never hides discordance. Original
  units, ranges, single-point concentrations, thresholds and consistency flags survive.
- Link every stored input relationship/assertion to the current or loaded historical
  card pin and original source versions. Candidate uniqueness and glossary mapping
  need whole-card context, which remains separate from selected records. Stored
  identity records have locators into serialized `entities`; do not invent their
  SourceAssertion membership or minimal identity paths. Missing support is partial;
  an unknown item is not inactivity or evidence of absence.
- These readers fetch nothing, mutate no cards or attribution and create no
  SourceAssertions. Stored schema, frozen fixtures and published release receipts
  stay unchanged. Ligand deck/site aggregation and other derived explanations remain
  #91 work; these APIs explain the protein's measured molecule items only.
- Report the reproduced existing diagnostic omission as #117: an absent
  activity-only copy pointer exits before `unresolved_copies` is populated.
  Preserve the raw pointer and current rule output here; do not claim an empty
  diagnostic list proves all pointers resolved. Its correction is separate work.

## Explain pinned knowledge-state inputs without inventing absence support (2026-10-04, #91/#116)

- Add `Card.explain_knowledge_state(knowledge_area=None, knowledge_source=None)`
  under `knowledge_state_explanation@1`. Collect support descriptors in the actual
  `knowledge_state@4` branches; do not duplicate or change their classification.
  Select exact area/source names, or all rows, through ArgDigest.
- Explain selected fields with their source-specific assertions, complete selected
  support, alternatives, selection rules and conflicts. Counted UniProt predicates
  retain exact relationships and support. Missing support is partial even when its
  loss removes the classified row or makes a predicate appear not stated.
- UniProt absent-field inference and unqueried curation retain their stored anchor,
  source coverage and route. They are classification decisions, never negative
  SourceAssertions or project Evidence. Do not claim reconstructed source history.
- Enrichment states retain exactly matched reports, original versions, count-field
  selection/fallback and coverage outcomes. A locator identifies the stored report
  by card pin, field path and index; it is not an invented KnowledgeStore item id.
  Related scientific support is separate source/area context: per-request assertion
  membership is not recorded and counts are not rebuilt from nearby assertions.
- The reproducible #116 defect unpacked several supporting UniProt versions into
  one value. Join all stated versions deterministically, retaining original unknown
  values in support. This removes a crash, preserves working outputs and keeps the
  existing `knowledge_state@4`; no source version is selected by order or recency.
- These read-time views change no scientific serialization, card pin, acquisition
  or execution credit. Published cards/artifacts/receipts remain immutable. Other
  derived-view explanations stay #91 work.

## Versioned deterministic disease grouping with explicit historical compatibility (2026-10-04, #115/#91)

- Adopt `disease_grouping@2` and `disease_group_explanation@2` as the unreleased
  defaults. Enumerate every stored direct or MedGen/MONDO identity path, retaining
  exact relationship ids and original SourceAssertions. This is a bounded source
  contract traversal, not a general identity closure or similarity-based merge.
- Contradictory targets of one identifier remain `conflicting_identity`, even if
  they share a MONDO hierarchy. Granularity applies across separately stated ids
  with unique targets, only when one stated term is broader than all others.
  Converging paths retain all support; unfinished stored branches alongside a
  reached term remain `incomplete_identity`. Unknown equivalence is never agreement.
- Names, source versions and storage order never select identity. Retain all stored
  MONDO labels, selecting `mondo_name` only for a unique label. Preserve alternative
  hierarchy paths and source qualifier conflicts; never select the latest version.
- Explicit `grouping_rule="disease_grouping@1"` reproduces the historical lookup
  and `disease_group_explanation@1`, including selected/alternative links and its
  partial ambiguity diagnostic. The rule selector is digested; unknown versions
  are refused. Existing positional explanation arguments remain compatible.
- A stored card pin identifies source knowledge, not an implicit grouping rule.
  Explain a loaded pin with an explicit rule to reproduce historical behavior;
  default `@2` is a newly named view of that same knowledge. Neither changes the
  pin, serialized schema, acquisition or credit. Published cards/artifacts remain
  immutable. Other derived-view explanations remain #91 work.

## Source-defined empty BindingDB responses and pinned disease explanations (2026-10-04, #114/#91)

- Accept an exactly empty HTTP 200 body or JSON empty string as BindingDB's
  documented no-match answer, using the same RecordNotFoundError contract as an
  empty native affinities array. Keep whitespace/malformed JSON, unexpected
  nonempty payloads and HTTP errors failed. Only BindingDB opts into empty-body
  acceptance in the shared JSON transport; default behavior remains unchanged.
- The [official REST contract](https://www.bindingdb.org/rwd/bind/BindingDBRESTfulAPI.jsp)
  declares an empty string. A public synthetic no-match identifier probe on
  2026-10-04 returned HTTP 200, text/json, and the native empty affinities array
  (65 bytes, SHA-256 `09bc0dde35898b010ae89187a1db4d6823b1268b81306ca5cb346dc97201d7bb`).
  String compatibility is documentation-backed synthetic regression evidence,
  not a verified live outage. Preserve original wire/archive identities and times.
- Add `Card.explain_disease(disease_ref)` under `disease_group_explanation@1`,
  selecting only a MONDO group at the current or loaded historical card pin.
  Read existing grouping output; retain selected association/annotation-member
  support, source-native identity links, hierarchy steps and their named rules.
  No acquisition, mapping rerun, card mutation or new attribution credit occurs.
- Preserve stored qualifier/selection alternatives and all ungrouped outcomes as
  explicitly whole-card context. Missing support is partial; never infer absence
  or reconstruct lineage that the card does not record.
- The existing `_same_as` lookup discards other same-source targets. Reported as
  #115, with a synthetic reproduction and versioned grouping acceptance. The
  explanation exposes both targets and lookup selection as partial; it does not
  silently change `disease_grouping@1`. Other derived views remain #91 work.
- The parser defect affects published clients; the next qualified release should
  include this integrity fix. This development checkpoint publishes no new artifact
  and does not overwrite the verified 0.12.0 release or frozen schema.

## Observe BindingDB affinity queries and installed mirrors (2026-10-04, #108/#112)

- Instrument existing REST, fixture and mirror query methods, preserving raw
  results, exceptions, scientific mappings and schema. Honor an adapter's declared
  local access route when there are no transport requests.
- Retain cutoff/limit/order, total/kept counts, received response identities,
  archive/retry metadata and native DOI/PubMed forms. Incomplete citations use
  metadata-based identities to preserve fuller host references and alternatives.
- Record mirror release/manifest/installation time as their stated basis, without
  claiming live REST release proof or independent index integrity. Installation,
  update and constructor failures stay outside query observation. Fixture cutoffs
  are not reapplied; record this existing behavior explicitly.
- Mirror data origins are declarations; imported sources are not credited as
  directly consulted. REST origins/global release and absent bibliography stay
  unknown. The verified resource-description paper has a separate role.
- Distinguish decoded-empty responses, missing fixtures, offline-unqueried access,
  original connector/index failures and received data before processing failure.
  The existing documented empty-string parsing incompatibility is reported in #114,
  with failure receipts and no completed-access credit; this slice does not hide it.
- Exercise original traces, saved readers, refresh, provider failures and citation
  conflicts against the public Ackredit floor. Other sources/custom clients,
  result breadth and MOLI record/consumer coordination remain #108 work.

## Observe PubChem compound, structure and BioAssay access (2026-10-04, #108/#112)

- Extend the existing detached source-operation adapter to the three built-in
  online/fixture routes, preserving scientific results, exceptions and schemas.
  Trace native summary revisions per assay, including zero; never infer a global
  database release or row/property version from these revisions.
- Preserve POST input identities, CSV/summary/property response identities, caps,
  row-order rules, retries, local/archive routes and original retrieval times.
  A later failing batch retains received source subsets and the terminal outcome;
  partial counts explicitly describe received rows before completion.
- Separate PubChem's verified resource description from PubMed measurement pointers
  and source-stated depositors. Missing publication metadata and depositor
  bibliography remain gaps. A named depositor is not a directly consulted resource.
  Incomplete pointers use content-based citation identities, preserving fuller host
  citations under original PubMed ids without provider metadata conflicts.
- Distinguish evaluated-empty answers, HTTP absence, rejected input, unavailable
  fixtures and unqueried offline access. Rejected input receives no completed-data
  credit. Readers add no execution credit; runtime traces stay outside card hashes.
- Run unchanged regression cases against the public Ackredit floor outside the
  checkout and extend receiving CI/future staged gates. BindingDB, custom clients,
  broader result coverage and shared MOLI record policy remain open work.

## Complete exact-artifact 0.12.0 publication and archival (2026-10-04, #110)

- Select qualified `7739317` for the immutable 0.12.0 tag. Its `py_1` archive matches
  all 352 non-version Python/JSON source files, passes exact-SHA CI/governance and
  all 12 installed OS/minor lanes, with 56 integration cases and the public workflow.
- Publish the stable GitHub release and promote those same staging bytes. Verify
  the public registry poststate and an independent anonymous download. A public-only
  clean Linux/Python 3.14.7 environment with a new cache checks origins, installed
  bytes/API, frozen-card reading, 56 cases, the workflow and pip check.
- Verify Zenodo 10.5281/zenodo.23134375: its source ZIP checksum/size and all 1160
  files equal the qualified tag. Keep Conda distribution separate from source archival.
  Record all evidence in `sabueso_0.12.0_public_2026-10-04.json`, preserving the
  superseded `py_0` and schema-freeze receipts without overwriting them.
- Add the actual publication date/version DOI and current released behavior to
  maintained documentation in a follow-up metadata/receipt commit. This does not
  move the qualified tag or rebuild the public archive. #110 completes the release;
  #108 remains open for source/result/bibliography coverage and MOLI's record boundary.


## Extend RCSB traceability before authorized 0.12.0 publication (2026-10-04, #108/#110)

- The maintainer requested structural queries, native versions, reuse, empty answers,
  failures, attribution and citations before publishing 0.12.0. Observe built-in
  online/fixture single and batch clients. One logical batch owns normalized ids,
  every chunk/fallback request, and distinct per-entry results/completed ids.
  Credit only completed access, including evaluated-empty results and completed
  subsets in partial batches. Never infer a global database release from entry revisions.
- Request RCSB's native revision fields and primary authors. Preserve only stated
  primary citation metadata, explicitly reporting missing fields. Identical metadata
  reuses a reference; different source-stated forms receive distinct content-based
  identities, preserving earlier references in Ackredit's enclosing workflow.
  The verified resource-description citation remains separate from primary publications.
- Keep runtime traces/citations outside immutable scientific payloads. Schema 0.3.11
  and its clean-installed frozen public card remain frozen. Stored structural support
  credits the RCSB description; applications save intake/workflow sidecars to retain
  the source operation's full original citation metadata.
- The preliminary `4ef9ddc`/`py_0` candidate passed its original gates but lacks this
  requested extension. Preserve its archive/receipts. Qualify a new source SHA and
  `py_1`, including the extended public three-packet workflow and unchanged copied
  RCSB tests in every installed lane. Publish the stable tag at the newly qualified
  SHA, promote the same bytes, verify a clean public install, then verify Zenodo.
- Ackredit #81 is closed through #82; public 0.9.0 is the required portable minimum.
  Broader source/result coverage and MOLI's shared record boundary remain #108/#36 work.


## Freeze 0.3.11 from the clean installed local candidate (2026-10-03, #110)

- Build preliminary Conda 0.12.0 from `01d5bf2` in an isolated builder without an
  upload. Normal installs on Python 3.11–3.14 verify the same archive digest,
  installed bytes, all source modules/resources, public runtime pins and APIs;
  each passes 36 integration regressions, the public workflow and pip check.
- The clean Python 3.14.7 install writes the HsTIM compatibility card from declared
  public UniProt, RCSB and Europe PMC fixtures. It preserves the new located protein
  and derived structure mentions, their assertions/rule and sealed quantities.
  Record the immutable card/archive/source identity in the local receipt and NOTICE.
  The frozen 0.3.11 shape now follows the existing immutability guard even while
  candidate publication remains pending.
- Keep local qualification separate from final-SHA CI and the actual staged-file
  Linux/macOS-arm64/Windows matrix. Stable publication remains gated.
  Omit the optional CFF publication date during qualification rather than inventing
  a publication event; the eventual release and archive state their actual dates.

## Adopt delivered public Ackredit 0.9.0 (2026-10-03, #108/#110)

- The provider's published handoff closes #22/#75/#80. Hosted installed matrix
  37152044426 and promotion 37152421084 preserve the previously received archive;
  an independent public download verifies the same SHA-256.
- Adopt `ackredit>=0.9.0` in metadata, recipe and all runtime environments.
  Installed gates pin public 0.9.0/py_0 and its qualified digest, version and API.
  Remove source overlays/public-pin placeholders and the dependency blocker
  together; keep the generic preflight safeguards for future unpublished providers.
- Runtime CI obtains the provider from public Conda. Dedicated receiving lanes pin
  the first published portable API on all supported minors. Public receiving proof
  remains separate from Sabueso's own Conda installed matrix and schema freeze.
- Preserve the editable primary workspace. The provider's still-0.8.0-based Git
  version cannot satisfy the delivered minimum; report that need as Ackredit #81
  rather than lowering the public floor or inventing a provider tag/version.
  This is a workspace metadata issue, not a public-package delivery blocker.

## Prepare bounded staged 0.12.0 release (2026-10-03, #110)

- The maintainer accepted a substantial 0.12.0 preparation combining located
  literature/structural context, pinned terms and explanations, required packet
  attribution and the first source-acquisition trace. The draft notes and plan
  record this scope without claiming publication or a final candidate SHA.
  `CITATION.cff` follows the planned version, keeping the verified concept/historical
  DOIs; its release date is omitted during blocked preparation, not invented.
- Keep traceability mandatory and state the acquisition slice's actual built-in
  UniProt/Europe PMC coverage. Further sources/results, bibliography gaps and MOLI
  Recorda integration remain #108/#36 work; this release does not claim full coverage.
  The earlier roadmap wording grouped coverage work with the public-release blocker;
  the bounded scope now separates their completion from dependency delivery.
- Use the staged route for a new required provider and schema 0.3.11. Adopt exact
  qualified builder `8da628d9b393e184c3bf3722708b19dcfbf7ef0a` (provider #46/#47),
  preserving immutable coordinates, producer evidence and promotion controls.
- Extend the actual staged-file matrix with required-provider origin/metadata/API
  checks, unchanged copied acquisition/attribution regressions and the public
  saved-reader workflow outside both checkouts. Source CI alone cannot verify the
  eventual Conda file. New Pytest/Receptor dependencies are gate tooling only.
- Leave the public-provider preflight block intact. After verified Ackredit delivery,
  set its real floor/public pins and remove source overlays/blocker together.
  Freeze the new schema from a clean installed candidate before tagging; no frozen
  compatibility artifact is made from the editable workspace.
- Exact final-candidate CI, staged archive inspection and the installed
  Linux/macOS/Windows × Python 3.11–3.14 matrix precede stable publication.
  A builder-pin adoption or preparation receipt is not a staged-build receipt.

## Required source traceability and first acquisition slice (2026-10-03, #108, moli#36)

- The maintainer requires traceability as part of Sabueso's knowledge product and
  MOLI's consuming workflows. Observation is automatic for supported boundaries;
  an application collector is a convenience, not activation of the requirement.
- Instrument built-in UniProt entry/search and Europe PMC mentions/annotations
  first. Keep source-operation identities independent of card/packet identities.
  Record actual fixture/network/reuse/replay access, original versions and response
  identities, empty responses, unavailable fixtures, unqueried requests and failures.
  Partial failed batches preserve completed transport without claiming completed intake.
- Attach detached traces to cards/resolutions, including no-card failures, final
  refresh states and one-call packets. Public source envelopes add a separate trace;
  client return protocols and raw records remain intact. Scientific payloads, hashes,
  card schema and knowledge-store formats are unchanged. Applications save original
  JSON sidecars; saved reading neither reconstructs nor credits execution.
- Credit completed resource access and verified descriptions in the application's
  Ackredit capture. Failed/unqueried access remains in host records with no successful
  acquisition credit. Provider/recording failure diagnoses explicit gaps and preserves
  the scientific result or exception. Bibliography does not establish reuse rights.
- Local formats `sabueso.acquisition_trace@1` and `sabueso.source_acquisition@1`
  are provisional component records. Other sources/custom clients, further results
  and undeclared citations remain explicit gaps in #108. MOLI owns ProjectRecord
  composition and future Recorda routing/correlation/reliability policy (#36);
  this experiment does not implement those platform contracts.
- Keep the existing required-provider public-release gate. Source-installed tests
  and a public-fixture pilot do not establish public dependency delivery.

## Adopt the accepted portable Ackredit contract (2026-10-03, #108, ackredit#75/#22)

- Pin provider source `383a64b2fdbc5472a7cdeb92c464b87433aabd76`, containing the
  accepted `ackredit.attribution@1` contract assigned to prepared 0.9.0. This
  supersedes the earlier provisional-API description and source pin, while retaining
  normal Python 3.11–3.14 installs and automatic required attribution.
- Exercise the installed consumer and provider outside both checkouts in each
  dedicated CI pilot lane, with unchanged tests and frozen public fixture access.
  Testing the source tree alone cannot establish the installed client's behavior.
- Keep the receiving proof for the exact local diagnostic Conda file separate from
  public delivery: Linux Python 3.14.7 passes 14 integration tests, the public
  two-result workflow and pip check. Provider and consumer import from site-packages.
  The archive/installed metadata match SHA-256
  `99e6f9b9f0a3b0a22c66e476230dddabd2ba0017c59beb3253fbadc781d665c6`.
  The receipt is in #108 and ackredit#22/#75; source was
  `15b1958b9752a89974bb1d0df882a17841ed62b4`.
- Preserve release blocking and unversioned required metadata until the accepted
  API's actual public artifact and full supported dependency closure are verified.
  Prepared 0.9.0 is a provider decision, not a public release. Shared publisher
  adoption (molsyssuite#78), staging and hosted exact-file gates remain provider work.
  Repeat receiving tests against the eventual staged/public file and then set the
  actual dependency floor/public pins. No scientific payload or stored schema changes.

## Adopt Ackredit's corrected Python 3.14 contract (2026-10-02, #108, ackredit#80)

- Pin provider source `e4a006a6931f3fb5f97be5b09767c144dfb35662`, which declares
  `>=3.11,<3.15` and aligns its recipe, environments and required CI. Its routine
  CI passed at this exact commit. This supersedes the temporary interpreter
  exception in the original required-dependency decision below.
- Install the candidate normally in every consumer runtime lane. Remove the
  Requires-Python override and experimental 3.14 labels; include 3.14 in the
  dedicated real-provider/public-workflow matrix. The preflight rejects a source
  candidate whose declared range excludes a supported Sabueso minor.
- Preserve the required Ackredit/product contract and the automatic attribution
  behavior. No runtime/card/packet/store schemas or science change.
- Keep the public-release blocker: source compatibility and ordinary source
  installation do not supply a stable portable-API version or a public Conda build
  with a verified clean dependency closure. Those remain ackredit#75/#22; #80
  continues to track the provider's public-delivery qualification. Set the real
  version floor and exact public pins when published; never infer publication from
  a closed issue or a source CI result.

## Required Ackredit and automatic result attribution (2026-10-02, #108, moli#36; interpreter exception superseded)

- The maintainer chose Ackredit as a hard runtime dependency: bibliography and
  attribution are part of Sabueso's knowledge product. This supersedes the initial
  optional-dependency decision below; preserving scientific results on tracking
  failure does not require making a dependency optional.
- Every completed packet composition gets `packet.attribution`, outside its
  scientific payload and hashes. `sabueso.attribution()` is a convenience collector,
  not an activation switch. Applications continue to own sessions/workflows.
- Importing Sabueso or entering an empty collector does not import the provider.
  Composition uses a lazy required import without DepDigest's optional path.
  Missing/broken provider installations emit diagnostics and retain a failed record
  and the completed science, never a successful-attribution claim.
- Save the original detached JSON beside the scientific packet. Payload-only store
  readers return `attribution is None`, without crediting another execution. Packet,
  card and store schemas/hashes do not change.
- Ackredit is required in metadata and the recipe. Its first stable portable-API
  version/build is pending (#75/#22), so no numerical floor or public build is invented.
  A tracked full-commit source overlay provisions every runtime CI lane. Normal
  source installation covers 3.11–3.13. The bounded 3.14 metadata-override probe
  (#80) is experimental consumer evidence, not a provider support/public-install claim.
- The next release is blocked in build, installed-package and promotion workflows
  through `dependency_preflight.py --release`. Re-evaluate #108 when a stable API
  version/public build supports normal clean installation on Python 3.11–3.14;
  then set the actual floor, install public builds in every route and remove the
  source overlay, metadata override and release blocker together.
- The required source candidate includes Ackredit's #78 BibTeX correction. Saved
  original CSL author objects render correctly in text, CSL-JSON and BibTeX; consumer
  regressions check corporate grouping and personal names without new credits.

## Early optional Ackredit integration (superseded, 2026-10-02, #108, moli#36)

- Integrate a bounded runtime adapter now, before the knowledge API grows further.
  `sabueso.attribution()` explicitly observes completed packet composition. It
  collects local detached records (`sabueso.packet_attribution@1`) beside immutable
  knowledge; no shared MOLI payload, card schema, store format or packet hash changes.
- Follow selected stored statements, conflicts and represented relationship
  dependencies with the existing packet-terms support closure, independently of its
  licence verdicts. Full/index scope agrees. Source-record versions remain as stated;
  database releases are not inferred. Broader disease grouping lineage is disclosed.
- Applications own provider sessions. Per-result captures retain reused references
  and contribute to enclosing workflows. Ordinary operations, empty contexts and
  saved readers do not import or credit the provider. Nested observation uses
  ContextVars. Genuine absence retains host records; installed provider failure is
  a catalogued warning with result failure status, never a replacement result.
- Verify complete UniProt/Europe PMC resource-description bibliography offline;
  missing descriptions, target articles and annotation-provider records remain
  explicit gaps. Preserve explicit corporate authors. Report provider defects
  upstream: ackredit#78 owns incorrect author-object BibTeX output. Use CSL-JSON/text
  in the public pilot until the provider fixes it.
- Track a full-commit Ackredit candidate in consumer CI on its declared Python
  3.11–3.13 range. Keep Sabueso's normal 3.11–3.14 CI and public dependency surface.
  Source tests do not establish publication or optional 3.14 closure. Acquisition,
  further result types, public extra and shared boundary coordination remain #108
  work; no release is made by this integration.
- Provider-free subprocess tests identify a missing module with
  `ModuleNotFoundError.name`, as Python does. Public DepDigest 0.12 correctly
  preserves an unnamed/unrelated discovery failure rather than calling it absence;
  the initial CI exposed an incorrectly unnamed test exception. Production results
  and installed-provider tests were unaffected; the consumer test was corrected.

## Read-time literature explanations and packet terms (2026-10-02, #91, #29)

- `literature_explanation@1` walks a publication's stored citation, mention,
  structural citation, measurement and curated/ECO support links. It exposes both
  legs of structural mention context and every qualifier alternative, with exact
  card/item pins. Unlinked annotations remain request outcomes, not SourceAssertions.
  Missing recorded support is partial; missing links never establish article absence.
- `packet_terms@1` is a read-time query over exact saved card pins and the packet's
  represented statements/conflicts/dependencies. Full/index have the same scope for
  the unpublished `packet_aspects@6`; older mappings remain readable, but the terms
  query refuses them until a scope adapter exists. No current mapping substitutes for
  a historical mapping. Index view rules must match the available producer rules.
- Term-bearing statements retain their own resource label, separating article
  fragments from bibliography. A derived relationship requires every recorded
  support leg; source alternatives within a leg use `terms_propagation@1`.
  Disease grouping includes stored MONDO/MedGen identity/hierarchy context because
  exact grouping input lineage was not recorded; it does not claim minimal lineage.
- Registry terms are today's packaged records with their review dates, not terms
  reconstructed as of acquisition. Reports are detached and carry their scope;
  they change no packet hashes/payloads, card schema/shape or store formats.
- Ackredit can provide future runtime/result/workflow bibliography, distinct from
  knowledge support and terms. The optional integration is proposed in #108 and
  moli#36, with consumer feedback to ackredit#75. Provider APIs/publication/Python
  closure remain adoption gates; no runtime dependency is introduced here.

## Literature packet coverage: `packet_aspects@6` (2026-10-02, #71, #92)

- The unpublished mapping adds `relationships.mentioned_in` and
  `relationships.structure_mentioned_in` to the literature aspect. Its index counts
  and cites both separately, and both detail levels expose the same unknowns.
  `full_rules` names `structure_mention_context@1`, read from the producing module.
  Indexes carry references, never copies of quote fragments or structural context.
- Automatic acquisition now requests Europe PMC bibliography (`europepmc={}`). It
  never guesses article ids or fetches located annotations. Explicit article intake
  enters through prebuilt cards and `compose_packet`. PDB context without a matching
  annotation request remains `not_queried`, with a declared per-area explanation.
- `knowledge_query@2`, `knowledge_packet@3`, `packet_index@1`, card schema 0.3.11
  and store format 2 are unchanged. Existing @5 packets read exactly as stored and
  are not compared with @6. A frozen public @5 index was generated with packet code
  at 0ec1423 from the published frozen 0.3.10 card, with provenance in the fixture
  notice; it verifies exact hashing, storage, historical reads and non-comparability.
- The compatibility test exposed that `packet_history` checked format alone and
  reported knowledge changes across incompatible mappings or detail levels. History
  and `same_knowledge` now share the same comparison scope (format, mapping, detail).
  This corrects read-time reporting without rewriting stored packets or hashes.
- Automatic offline acquisition also exposed that an unsaved Europe PMC search
  fixture claimed no article mentions the accession. It now raises `ConnectorError`
  and the packet reports `unavailable`; a real source-stated zero remains
  `not_stated`. No negative literature knowledge is invented from missing fixtures.

## Source-supported PDB mention context (2026-10-02, #92)

- The explicit article route now also reads printed four-character PDB codes with
  matching source-native PDBe names and identifier URIs. Expanded codes and protein
  names remain unhandled. Original annotation content and article ids stay intact.
- A raw occurrence is a Europe PMC SourceAssertion about the PDB entry, not about
  the protein. Supported source-stated `has_structure` pairs already mapped on the
  card supply the protein association (UniProt xrefs or RCSB stated pairs, including
  RCSB assertions about the structure whose value names the protein). No automatic
  retrieval or structural selection is triggered by an annotation. Derived-only,
  dangling or mismatched support is refused.
- `structure_mentioned_in` is a distinct derived protein → publication relationship,
  identified also by `structure_ref`. Rule `structure_mention_context@1` names both
  the raw occurrence and all structural relationships/assertions in its inputs.
  Structural context has `scope: entry_association`; a complex or chimera does not
  establish whole-entry identity, chain/residue scope, or the author's focus.
  Neither scientific claims nor Nextia Evidence are created.
- Direct relationship support holds only raw mention assertions; the structural
  support is explicit in context and derivation. This avoids letting a structural
  source's terms license attached article fragments. All locations and their
  alternatives remain visible in literature and terms. Merging the same rule and
  parameters retains every input from different occurrences.
- `knowledge_state@4` uses per-area counts and request selectors declared by
  enrichers. `located_accession_mapping@2` records processing of both mention kinds;
  historical direct-only requests cannot imply that PDB mentions were queried.
  Valid PDB occurrences without a supported association are reported as unlinked,
  never as negative protein identity or article absence.
- Schema 0.3.11 remains unpublished and accumulates these additive records. Public
  2JK2 in Methods tests the real UniProt association; public 7QON occurrences have
  no supported association on that card. A clearly marked synthetic in-memory 1HTI
  annotation tests accumulated UniProt and RCSB support without altering fixtures.

## Explicit located accession intake (2026-10-02, #92)

- `europepmc={"article_ids": ...}` is an explicit alternative to accession search,
  through the existing declared enricher. Packets do not guess articles to annotate.
- An occurrence reaches `mentioned_in` only when its printed accession and native
  UniProt tag both name the card's anchor. Source-native article ids and annotation
  content remain intact; every occurrence has its own SourceAssertion. Names and
  PDB mentions are outside this increment.
- Acquisition remains `database` with `origin: text_mining`: Sabueso imports Europe
  PMC's annotations, and does not know its pipeline release. No complete sentence,
  scientific claim, extraction by Sabueso or human validation is asserted.
- The additive stored shape is schema 0.3.11 (unpublished); published 0.3.10 is
  frozen. Optional locations are not migration gaps, because refresh cannot guess
  article ids. Recorded explicit requests, including excluded and failed requests,
  are preserved for refresh, together with the terms profile unless overridden.
- Terms reports judge article fragments separately from bibliography, including
  qualifier alternatives. The content label `Europe PMC Annotations` names
  publication terms, not another SourceAssertion source. The API does not state the
  article licence; it stays unknown, and terms profiles exclude intake before
  fetching. The public fixture's separately verified licence is not invented as a
  statement of the API.
- Raw Europe PMC responses may include article fragments. The registry states
  `retention_licence: PUBLICATION-TERMS` separately from the service's bibliographic
  terms. `retention_from_licence@2` uses this override for archived responses, including
  historical records when read: internal retention, sharing unknown. It conservatively
  applies to all of that source's raw answers; Card terms still distinguish bibliography
  and fragments (#100).

## Language & Ecosystem
- Language: **Python**.
- Scientific OSS standards:
  - tests with **pytest**
  - documentation with **Sphinx**
  - package distribution via **conda**
  - development in a **conda micro‑environment**

## Core Data Model
- Output is a **card** with nested sections and strict field ordering.
- Card types: **ProteinCard**, **PeptideCard**, **SmallMoleculeCard**.
 - **Deck** is a first‑class object for collections of cards.
- Identifiers use direct paths: `identifiers.<db>` (no `secondary_ids`).

## SourceAssertions and Provenance (Critical)
- **Uniform SourceAssertion model** for all fields, no exceptions.
- A SourceAssertion records what an external source asserts about an entity or property.
- Cards store **resolved values** only.
- All raw values from all sources are stored as SourceAssertions in `source_assertion_store`,
  which is serialized with the card.
- Each field points to one or more `source_assertion_ids`.
- `selection_rules` is explicit and versioned.
- `quality.conflicts` records unresolved disagreements.

## All‑Values Policy
- **All values from all sources must be preserved**, never discarded.

## Clinical Layer
- Clinical data is included as a **separate layer**:
  - pharmacology
  - ADMET
  - clinical trials
  - pharmacovigilance
  - indications
  - contraindications
  - interactions

## ProteinCard Enhancements
- Protein cards include a **disease** section with disease associations and their SourceAssertions.
- Protein cards include **ligands** with a `role` attribute (e.g., inhibitor, activator, substrate).
- Protein cards provide an operation to **extract a Deck of inhibitor cards**.

## Positional Location Model
- Positional features support both **sequence‑based** and **structure‑based** locations.
- This is required for interoperability with TopoMT and visualization tools.

## Ambiguity Handling
- Ambiguous inputs should return a **Deck** rather than a single Card.
- Ambiguity must be explicit in the output (metadata or quality section).

## Tools API (Public)
- Tools are organized into:
  - `tools.db.*` (per‑database modules)
  - `tools.card.*` (operate on Card)
  - `tools.deck.*` (operate on Deck)
- Tools are intentionally **ad‑hoc** and **heterogeneous** (no common protocol).

## Versioning
- Version strings use **x.y.z** (no leading `v`). Third-party API URLs may include their own
  version segments (e.g., `/v1/`); do not change those.
- Release, card schema, file formats, rules and profiles are separate namespaces (MOLI
  release version policy):
  - card schema `x.y.z`;
  - deck file and curation store: integer `format`;
  - derived rules and enrichment profiles: `name@N`, immutable once published;
  - selection rules: `x.y.z`.
- Views (`Card.structures()` and the others) are Python API, not schema. They change
  with releases, and deprecations are warned about.

## Card schema versioning (2026-09-24)
uibcdf/sabueso#42; the rules are in `devguide/SCHEMA.md` ("Versioning policy").
- Before 1.0, `z` grows with additive optional fields and `y` with anything else. From
  1.0 on, semver.
- A schema version is fixed once a release publishes it. Until then, additive changes
  accumulate in the next version.
- Readers:
  - read their own line, and newer versions of it with a warning, keeping unknown keys;
  - refuse other lines until an explicit migration exists (#51);
  - refuse cards without a version.
- Guards:
  - a frozen card per published schema must stay readable;
  - the recorded card shape must match what the code writes;
  - a published version's shape cannot be rewritten.

## Cache/Store Policy (Pending Decision)
- Decide whether local cache stores **raw source data**, **cards only**, or **both**.
- This must respect licensing constraints.

## Core Ops (Pending Decision)
- Define a minimal, consistent set of **CardOps** and **DeckOps** (compare, filter, sort, expand, etc.).

## Resolver (In Progress)
- Resolver contract defined in `devguide/RESOLVER.md` (0.2.0; selection-rules format 0.1.0).
- Field-level resolver implemented in `sabueso/resolver/field_resolver.py` with tests.
- Field examples documented in `devguide/SELECTION_RULES_EXAMPLES.md`.
- Selection rules are published in docs (`docs/selection_rules.rst`) and machine-readable (`docs/selection_rules.json`).

## Online‑First
- Sabueso is **online‑first**.
- Local card caching is optional and does not replace live queries.

## Terminology: SourceAssertion ≠ Evidence ≠ Provenance (2026-09-23)
- The former Sabueso "evidence" object is renamed **SourceAssertion**: what an external
  source asserts about an entity or property. `EvidenceStore` → `SourceAssertionStore`,
  `evidence_store` → `source_assertion_store`, `evidence_ids` → `source_assertion_ids`,
  mapping outputs `evidences`/`field_evidence` → `source_assertions`/`field_source_assertions`,
  ID prefix `E_` → `SA_`.
- **Evidence** is reserved for Nextia (project-contextual support, contradiction or
  information about a Question/Hypothesis). **Provenance** is cross-cutting.
- Rationale: avoid a permanent ambiguity for humans and MOLI Agent, and follow MOLI Platform
  Architecture 1.0 (`uibcdf/moli`): "External knowledge does not automatically become
  project Evidence".
- Source-native qualifiers (UniProt ECO codes, PubMed IDs, assay descriptors) stay in
  `source_metadata` under their native names; Sabueso defines no generic `evidence` field.
- No deprecated aliases: Sabueso had no release or external consumer when renamed.
- Formal card schema bumped to `0.2.0`; Resolver contract bumped to `0.2.0`.

## SourceAssertion contract aligned with MOLI (2026-09-23)
- SourceAssertion fields follow MOLI Platform Architecture 1.0
  (`schemas/sabueso_source_assertion_conceptual_schema.md`): `id`, `subject_ref`,
  `field_path`, `asserted_value`, optional `normalized_value`, `source`
  (`type` ∈ database|literature|patent|curated|other), `retrieved_at`,
  `source_metadata`, optional `provenance_ref`.
- `subject_ref` is `<namespace>:<record_id>` of the source record (e.g. `uniprot:P52789`);
  linking it to a Sabueso entity is the job of the future EntityResolver.
- The resolver works on `normalized_value` when present, else on `asserted_value`.
- Cards carry a stable `meta.card_id` (`sabueso:<entity_type>:<subject_ref>`, provisional
  syntax) and `meta.schema_version`; SQLite persistence keys cards by `card_id`.
- Sabueso is the Knowledge component of the MOLI Platform's Scientific Context, not a
  MolSysSuite member (MolSysSuite admission withdrawn, `uibcdf/molsyssuite#40`).

## Entity identity, relationships and structures (2026-09-23)
Agreed contract in `devguide/archive/entity_resolver.md` (uibcdf/sabueso#6):
- **Protein identity:** anchored on a UniProt record. Use the reviewed canonical entry
  when one exists; otherwise apply an explicit, recorded preference. Anchor changes are
  recorded as `superseded_by`, never rewritten silently. Consumers treat references as
  opaque.
- **Ambiguity:** resolved only by a named, versioned preference policy
  (`prefer_reviewed@1`). The non-preferred candidates are kept on the Card as
  `alternatives` and never feed fields. Preferences never cross organisms, and identical
  sequences in different organisms are never identity.
- **Relationships:** first-class, with deterministic ids. They are backed by
  SourceAssertions, or by a derivation record when inferred. They are stored with the
  subject Card; re-evaluation in uibcdf/sabueso#19.
- **Structures:** no StructureCard. The ProteinCard exposes a `structures` view over
  `has_structure` relationships, which carry mandatory raw qualifiers (chains, range,
  coverage, other entities present) and a derived classification with visible thresholds.
  Structure facts keep `pdb:<id>` as subject. Re-evaluation in uibcdf/sabueso#20.
- **General rule:** possible future problems of a design decision are recorded in
  `devguide/`, and decisions that need later re-evaluation get an issue with explicit
  triggers.


## Small-molecule identity (2026-09-23)
Decided by the Sabueso owner (uibcdf/sabueso#25, `devguide/archive/molecule_identity.md`):
- **Anchor:** a small molecule is anchored at its standard InChIKey. Its card id is
  `sabueso:small_molecule:inchikey:<key>`.
- **Links:** source records (`chembl:`, `pdb.ligand:`, and the DrugBank, PubChem, ChEBI
  and BindingDB records listed by UniChem) are linked to `inchikey:<key>` with `same_as`,
  supported by the source that states the key.
- **Standard keys only:** records without a standard InChIKey are reported as
  unanchored, never guessed.
- **Variants are not merged:** charge, salt, stereochemistry and tautomer variants have
  different anchors. A future connectivity-level link must be a derived
  `possibly_same_as`.
- Rejected alternatives: a preferred source record (no chemistry source is universal),
  and the UniChem compound id (internal to one service).

## Computable properties are recorded, not computed (2026-09-23)
Proposed in uibcdf/sabueso#25 and accepted by the Sabueso owner. It is the boundary for
uibcdf/sabueso#10.
- **What Sabueso does:** it records the physicochemical properties that sources state
  (logP, TPSA, rotatable bonds, molecular weight, ...). Each value is a SourceAssertion,
  traceable to the source that computed it and to its method. Different methods give
  different values, and they are qualified by method (#10), never reconciled by
  recomputation.
- **What Sabueso does not do:** it does not compute those properties itself. Running a
  descriptor, a fingerprint or a similarity over a structure is modelling. Modelling
  belongs to MolSysSuite, not to the Knowledge component of the MOLI Scientific Context.
  A value computed by Sabueso would have no source to cite.
- **In practice:**
  - no module of the `sabueso` package imports a chemistry toolkit (RDKit, Open Babel,
    OpenEye, Mordred, ...). Toolkits may be used in tests or tooling, never to feed a
    card. `tests/core/test_boundaries_offline.py` enforces this;
  - a computed property, if ever needed on a card, arrives as a MolSysSuite result with
    its own derivation record. It never appears as a SourceAssertion;
  - similarity and fingerprints are the same case, and the more tempting one: "molecules
    similar to this inhibitor" looks like knowledge, but it is a calculation.
- **Scope:** if this boundary starts to bind other MOLI components, it becomes a shared
  contract to raise in `uibcdf/moli`.

## Guard by default against entity merges (2026-09-23)
Closes uibcdf/sabueso#21 (`devguide/archive/legacy_entity_paths.md`).
- `build_card_from_mapping` refuses fields fed by assertions about several subjects,
  unless the caller passes `entity_subjects` after resolving their identity.
- There is no unguarded merge path: a false entity merge is worse than an unresolved
  conflict.
- Small molecules have one identity scheme: every card is anchored at the standard
  InChIKey, whatever the source of its records (ChEMBL, PubChem, PDB CCD).

## Resolution compares like with like (2026-09-23)
Closes uibcdf/sabueso#10 (`devguide/archive/physchem_normalization.md`).
- Every field is resolved from its SourceAssertions, with the packaged rules when none are
  given. A multi-source field never takes the last value merged while citing every source.
- Values are compared only when they measure the same thing: within one method
  (`compare_within`), within one source for representations only a toolkit can
  canonicalise (SMILES), and within the precision each source states
  (`numeric_agreement: "stated_precision"`). The rest are `alternatives`, visible and never
  conflicts; real disagreements stay `conflicts`.
- Items of a list field are a union, not competing values.
- A small molecule's properties describe the structure its card is anchored at (ChEMBL
  `full_mwt`, not the parent's `mw_freebase`).

## Quantities travel with their units, sealed (2026-09-24)
uibcdf/sabueso#32 (`devguide/archive/quantities.md`); the format is PyUnitWizard's
`QuantityRecord` (released in 0.27.0; design in uibcdf/pyunitwizard#83).
- Sabueso answers quantity questions with quantities, and stores every quantity as
  `{value, unit}` in PyUnitWizard's canonical spelling.
- Stored cards seal their quantities (one QuantityRecordBundle, columns by path and
  unit); loaders verify, and there is no default unit.
- Bioactivity concentrations are normalized to nanomolar with explicit conversions; the
  source's value and unit are kept verbatim. pChEMBL is kept as ChEMBL states it.
- Sabueso never sets PyUnitWizard's session policy; stored numbers do not depend on it.
- Every place a card stores quantities, and its unit, is declared in
  `quantities.NEGOTIATED_UNITS`. The writer refuses anything else, and the reader
  declares those units' dimensionalities itself. It never takes its expectations from
  the card it verifies.
- Plausibility is checked, never corrected: `pchembl_consistency@1` and
  `unit_scale_discrepancy@1` flag measurements, and resolver conflicts mark exact 10³ or
  10⁶ ratios. Closes uibcdf/sabueso#32.

## Curated literature assertions (2026-09-24)
uibcdf/sabueso#41, part 2. Free-text claims are deferred to uibcdf/sabueso#43.
- A person or an agent reads a paper and records what it states. Sabueso does not read
  papers: it checks the shape against the field, stores the claim as a literature
  SourceAssertion, and compares it mechanically.
- Only existing knowledge fields and relationship predicates take curated assertions.
  Identity, sequence, metadata, identity links, `has_structure` and `described_in`
  never do.
- Curated bioactivities (uibcdf/sabueso#44):
  - the molecule carries its full identity: its InChIKey and every record linked to it,
    resolved by Sabueso rather than typed by the curator;
  - a curated measurement is compared only with ChEMBL measurements of the same
    publication, the same molecule and the same type, at the precision it was stated
    with;
  - the curator states whether it was measured on this protein or on an ortholog.
- A curated assertion never takes priority automatically ("Literature" is in no priority
  list), and it is never discarded. Its outcome is always recorded (`quality.curation`).
  A difference is reported in `quality.conflicts` and warned about
  (`SABUESO-W-CURATION-001`).
- On list fields, "differs" means the same item, identified by position and
  substitution, site or disease accession, stated differently. Whether two texts
  contradict each other needs a reader, so Sabueso flags the difference and never
  judges it. Free-text lists are `not_compared`.
- Quantities are compared at the precision they were stated with, converted to the
  field's unit ("0.9 kDa" states hundreds of daltons).
- How a curated assertion bears on a project's hypotheses is Nextia Evidence
  (SourceAssertion ≠ Evidence).
- Curations survive rebuilds through a `CurationStore` (uibcdf/sabueso#48):
  - a JSONL file of what was curated, never a card;
  - applied when a card is built, with the same content-derived SourceAssertion ids;
  - outcomes are recomputed, and changes are reported;
  - retractions are kept and never applied.

## Enrichment profiles (2026-09-24)
uibcdf/sabueso#45.
- A profile names a set of card-tool options, and its version is part of the name
  (`structural_baseline@1`). A published profile never changes: a change is a new
  version.
- Explicit options override a profile. The profile, the options it gave and those
  overridden are recorded in `quality.entity_resolution.decision.profile`, so a card
  says how it was built.
- Profiles hold Sabueso's own options only. A study's methodology, meaning why this
  baseline, belongs to Praxis.

## Three public layers (2026-09-24)
uibcdf/sabueso#49, `devguide/SOURCE_ACCESS.md`.
- The layers are source access (raw records in a provenance envelope), mappings
  (SourceAssertions) and cards (resolved knowledge). Each is public.
- Each source has one module with one set of clients, shared by card building and
  direct queries.
- Sabueso retrieves knowledge records, never coordinate files; loading structures
  belongs to MolSysMT.

## Glossary of entities (2026-09-24)
uibcdf/sabueso#52 (Diego's proposal).
- A card lists each molecular entity it mentions once (`entities`). Relationships keep
  their source's record, which is their provenance, and the glossary resolves it to an
  entity.
- Identity is stated, never guessed: records merge only on a source's statement.
- What a curator states is the molecule as given and its InChIKey. The records UniChem
  links are identity knowledge in the glossary, so curated ids do not change when UniChem
  learns a new record.

## Tables and optional dependencies (2026-09-24)
uibcdf/sabueso#46.
- `Card.table(view, **options)` gives flat rows. Quantities stay quantities. Lists
  become `"; "`-joined text.
- `sabueso.to_dataframe(rows, units=None)` gives numbers only in a unit the caller
  names: the unit goes into the column name and `df.attrs["units"]`. A column holding
  several kinds (nanomolar and percent) is refused rather than half converted.
- pandas is optional, and DepDigest checks it at call time (`sabueso/_depdigest.py`,
  `LibraryNotFoundError`). DepDigest therefore now applies to Sabueso, the condition
  recorded in #31.


## Card snapshots and the knowledge store (2026-09-25)
uibcdf/sabueso#7 and #27. The design is recorded in
`devguide/archive/card_versioning_snapshots.md` and `devguide/archive/native_store.md`.
- **A snapshot is content-addressed.** `Card.snapshot_id()` is the SHA-256 of the stored
  card (`Card.to_dict()`) in canonical JSON, with the quantities seal left out and
  SourceAssertions and relationships in canonical order. The same state always has the
  same id, whoever computes it and wherever the card is kept, so a JSON copy can be
  checked against a pin without a store.
- **A revision is what a human reads.** A store records the order in which a card's
  snapshots were saved, when, and with a note. Both at once: the revision for people, the
  hash for identity and integrity.
- **References (provisional, uibcdf/moli#3):** `<card_id>` for the latest state,
  `<card_id>@sha256:<hex>` for one exact state, and `…#SA_…` or `…#REL_…` for an item in
  that state. An item reference must be pinned. A pinned read returns that exact state
  or fails; it never returns another one.
- **The knowledge store is normalized SQLite** (`sabueso.KnowledgeStore`). A card's
  document, meaning its sections, quality, rules, entities and meta, stays one JSON
  column. SourceAssertions and relationships become rows keyed by their content, and are
  shared by every snapshot that holds them. Relationships are indexed by object,
  subject and predicate. Decks are stored by name as their meta and the pinned states of
  their cards.
- **Rows are keyed by content, not by id.** A SourceAssertion id names what was stated,
  so the same statement from another source release is a different row. Two cards share
  a row only when they state exactly the same thing. Different subjects never do.
- **JSON/JSONL stay the exchange formats.** `save_card_sqlite` and `save_deck_sqlite`
  stay as they are. `KnowledgeStore.import_card_table` turns their rows into history.
- **The store's tables are Sabueso's implementation.** Other components rely on the
  reference forms, not on the tables.

## Ranges and stated uncertainty (2026-09-25)
uibcdf/sabueso#37; card schema 0.3.2; rule `bioactivity_class@3`.
- **A range keeps both ends,** verbatim and normalized: `upper_value` and
  `normalized_upper`. It is classified by its band when both ends share one, and is
  `inconclusive` across a threshold. A range is never read as its lower end, and takes
  no pChEMBL check and no scale comparison.
- **ChEMBL_37 states no range.** `standard_upper_value` is null in all 24,527,044
  activities (checked through the API on 2026-09-25). The ChEMBL path is kept for
  fidelity, guarded by a constructed record. Ranges read in papers are the case that
  occurs.
- **Uncertainty is Sabueso's representation,** since PyUnitWizard defines none.
  `normalized_uncertainty` is `{kind, half_width | lower, upper, level?, n?}`, with
  quantity nodes in the measurement's normalized unit. The kinds are `sd`, `sem`,
  `unspecified` (a bare "±") and `ci`. As written, it is part of the curated statement
  and of its id. No database Sabueso maps states an uncertainty.
- **Uncertainty changes neither the class nor agreement.** The class is read from the
  central value. A curated value agrees with ChEMBL's reading of the same paper when
  the numbers agree at their stated precision: agreement is about transcription, not
  about the spread of the measurement. A point and a range never agree.

## Organism identity, gene loci and orthology groups (2026-09-25)
uibcdf/sabueso#54; additive, card schema 0.3.2.
- A protein card states its organism's NCBI taxon (`annotations.taxon_id`) and its
  lineage (`annotations.lineage`, from the root down, the organism excluded), as
  UniProt states them. UniProt's taxon is strain-level when the entry is, so no
  separate strain field is needed.
- `identifiers.gene_loci` lists gene loci in organism databases: VEuPathDB components
  (TriTrypDB, GiardiaDB, HostDB…) and NCBI Gene. A reviewed entry can gather the loci
  of several strain genomes (TcTIM lists 11). Loci are the identity anchors that tell
  paralogs apart (#55); sequence similarity never is.
- OrthoDB and eggNOG groups are `classified_in` relationships, like the other
  classifications. A missing group is "not stated", never "not an ortholog": UniProt
  gives HsTIM an OrthoDB group and TcTIM none.
- `Deck.in_lineage(taxon)` keeps cards whose organism is or descends from the taxon.
  Cards whose lineage is not stated are listed apart, not dropped silently.
  `Deck.group_by(field_path)` groups by a resolved value.

## Identity hygiene (2026-09-25)
uibcdf/sabueso#55 and #62.
- **Identity never comes from sequence similarity.** Paralogs can be closer in
  sequence than redundant entries of one protein: two Trichomonas vaginalis
  paralogs differ in 4 of 252 positions, while human P60174 and Q53HE2 differ in 1
  of 249.
- **Rule `protein_identity_audit@1`** (`sabueso/core/identity_audit.py`) compares two
  entries of related organisms. Related means the same taxon, one in the other's
  lineage, or a strain name extending the species name. The steps:
  - a shared gene locus with an agreeing sequence gives `possibly_same_as`, and with
    another sequence gives `same_gene` (isoforms, fragments, alleles);
  - distinct loci of one genome give `distinct_genes`;
  - otherwise, an identical or near-identical sequence gives `possibly_same_as`.
    Near-identical means the same length and at most 2% of positions differing,
    compared position by position. Different lengths are not compared: aligning
    belongs to MolSysMT.
- **Nothing merges.** `possibly_same_as` is a flag for review. The resolver records
  the findings among search candidates (`decision["identity_audit"]`), and
  `Deck.identity_audit()` among a deck's protein cards.
- **Named anchors are curated.** A curator states a name for an entry
  (`names.synonyms`, with a publication). `resolve(EntityQuery(name=...),
  curations=store)` answers from that anchor before any search (rule
  `curated_name`). A name that designates two entries is ambiguous, and a name
  anchored in another organism does not answer the query.
- **Curated ids include the subject** (id scheme 2, #62). Stores written earlier are
  re-identified record by record when applied or saved, and the old id is kept.

## Knowledge states (2026-09-25)
uibcdf/sabueso#56; rule `knowledge_state@1`.
- `card.knowledge_state()` and `card.table("knowledge_state")` give one row per area
  and source: `known`, `conflicting`, `not_stated`, `not_queried` or `unavailable`,
  with the source release, a count and the basis.
- `not_stated` means the source was consulted and states nothing. For UniProt this
  covers every field and relationship its mapping can give (`STATED_FIELDS`,
  `STATED_PREDICATES`). For enrichments it means the request answered with nothing.
  The basis keeps the reason: "no ChEMBL cross-reference in the UniProt entry" means
  ChEMBL was not asked, not that ChEMBL has no data.
- `not_queried` means the enrichment was not requested; `unavailable` means a request
  failed and nothing was stated.
- These are facts about sources, never Evidence: what an absence means for a project
  is Nextia's.

## Versioned decks and traceable membership (2026-09-25)
uibcdf/sabueso#58.
- **A deck revision is content-addressed**, like a card snapshot: its meta plus the
  pinned references of its cards (`Deck.snapshot_id()`). Decks are referenced as
  `sabueso:deck:<name>`, meaning the latest revision, or `sabueso:deck:<name>@sha256:…`,
  meaning that exact revision or failure. Deck names use letters, digits and `_ . -`.
- **Membership is part of the content.** `meta["membership"]` maps each card to its
  basis, and `meta["excluded"]` records candidates left out with their reason.
  `ambiguity_deck` and `ligand_deck` fill the membership. `Deck.add(card, basis=...)`
  and `Deck.exclude(candidate, reason, by=...)` let a curator do the same.
- **Derived decks record their operations** (`meta["operations"]`), and keep the
  membership of the cards they hold. `filter(predicate)` is marked not reproducible.

## Comparing two cards (2026-09-25)
uibcdf/sabueso#59; rule `card_knowledge_diff@1`.
- `card.compare_knowledge(other, residue_map=None)` says, area by area, what both
  protein cards state, what only one states, and what they state differently.
  - Fields: list items are compared by their identity (`curation.ITEM_IDENTITY`), and
    lists of plain values as values.
  - Relationships: the objects both cards point at, and those only one does.
  - Knowledge states: the ones that differ.
- **Positions need a mapping.** The same number in two entries is not the same residue.
  Positional features are `not_compared` without a residue mapping, and an item with
  an unmapped position is `not_comparable`. The mapping comes from an alignment
  (MolSysMT) and is recorded as the basis.
- **Free text is `not_compared`,** as for curated claims (#43).
- The comparison is a derived view, never a SourceAssertion.

## Predicted structures (2026-09-25)
uibcdf/sabueso#57.
- AlphaFold DB models are `has_predicted_structure` relationships
  (`alphafold:<entry id>`), a predicate of their own. `Card.structures()` and every view
  of experimental structures therefore cannot count them, by construction.
- A model carries what a reader needs to judge it: version, tool, mean pLDDT and its
  bands, the range covered, and whether the modelled sequence is the entry's current
  one. A model of an older sequence version is flagged, not dropped.
- `predicted_structures=True` is an opt-in enrichment. Its outcome is a knowledge
  state like any other: known, not stated (no model), not queried, or unavailable.
- Card enrichment records model metadata. MolSysMT loads molecular systems.
  See [the explicit provider download](#keep-alphafold-db-complex-rows-and-native-confidence-axes-2026-12-11)
  for retrieving known versioned artifacts.

## Curated ligand engagement (2026-09-25)
uibcdf/sabueso#61.
- `card.add_literature_engagement(molecule, residues, mechanism, publication, curator,
  covalent_residue=None, method=None, ...)` records the residues a paper says a compound
  acts on, and how. The result is an `engages` relationship, anchored by the molecule's
  InChIKey.
  - Residues are UniProt positions of the entry. A residue code given with a position
    must match the entry's sequence, which catches numbering slips.
  - A covalent engagement names its modified residue.
- Compared with the structural ligand sites of the same molecule (PDBe-KB): shared
  residues corroborate. Different residues are `not_comparable`, never a conflict,
  because a site can differ between states or constructs. Without an observed site the
  engagement is `new`.
- `Card.ligand_sites()` shows curated engagements next to observed contacts, each with
  its source. The curation store keeps them across rebuilds.

## Source registry (2026-09-25)
- `devguide/sources/registry.yaml` records every online resource Sabueso uses, has
  set aside, or has yet to review. Statuses: in_use, evaluating, queued, deferred,
  rejected, retired, out_of_scope. Each decision states its reason, and `deferred`
  states when to revisit.
- It is validated in CI: every `tools.db` module is an in_use entry, and a decision
  without its basis fails. The user page `data_sources.md` is generated from it.
- Proposals arrive through GitHub Discussions ("Data sources", with a form); the
  registry, not the thread, records decisions (`devguide/sources/README.md`).
- It was seeded from Diego's inventory of open resources for drug design (54 queued),
  plus the sources already in use and those set aside earlier (#21, #22, #29, #60).
- To be shared with MOLI once it has proven itself in Sabueso.

## Organism relations from NCBI Taxonomy (2026-09-25)
uibcdf/sabueso#67; card schema 0.3.4.
- `taxonomy=True` (with `taxonomy_client`) adds `annotations.taxonomy`: the organism's
  taxon, its rank and every ancestor with name and rank, from NCBI Taxonomy (Datasets
  API, no key, public domain). UniProt's `annotations.taxon_id` stays the anchor.
- The identity audit uses NCBI ancestors when both cards have them, and its answer is
  final: related (`ncbi_lineage`) or not, whatever the names suggest. Otherwise it falls
  back to UniProt names, and every finding says which one decided (`organisms`).
- `Deck.group_by_rank(rank)` groups cards by the taxon of a rank (genus, family…).
- The resolver's search candidates are still compared by names, because they are not
  enriched; the audit of cards in a deck is exact once they are.

## One measurement, several sources (2026-09-25)
uibcdf/sabueso#66; rule `measurement_identity@1`;
`devguide/archive/measurement_identity.md`.
- Source records are kept. A measurement is a derived group over them, and views count
  measurements.
- Identity in layers: declared provenance (exact); then independent readings of one
  paper (publication, molecule through the glossary, type, relation, value at the
  coarser stated precision); ambiguity is never resolved silently.
- Pairs with the same paper, type and exact value but different molecules are reported
  for review (`molecule_differs`, `stereo_differs`, `molecule_unresolved`). They may be
  curation discrepancies between sources.
- Copies are pointers: a copy whose original is missing leads to it, and is not
  discarded.
- BindingDB is the second bioactivity source. Its monomers are anchored through
  UniChem, never from SMILES.
- PubChem BioAssay (#68): copies deposited by ChEMBL or BindingDB are grouped with
  their originals by provenance (assay and molecule), never vote for a group's class,
  and lead to ChEMBL assays a card lacks. A copy whose compound PubChem standardised
  differently is grouped only when the connectivity leaves one candidate, and is
  flagged.

## Migrating cards (2026-09-25)
uibcdf/sabueso#51; rule `card_migration@1`.
- Loading a card of another schema line is refused, and the error points to the
  explicit `sabueso.migrate_card(data)`. Nothing is migrated silently.
- A migration is honest, not complete.
  - Each step records what it converted and the **gaps**: `missing` when a fresh build
    with the same options would state it, `available` when it is a new enrichment one
    can ask for.
  - Additions a version made are listed in `migration.SCHEMA_CHANGES`, and a test
    requires an entry for every schema version.
- The original is never changed: its snapshot id is recorded, and with `store=` the
  original and the migrated card are two revisions of one card.
- `sabueso.refresh_card(card)` builds the card again with the options its
  enrichments record, re-applies curations, and records which gaps it completed and
  which the sources do not state.
- Steps between lines are functions in `migration.STEPS`. None exists: every card
  published so far is in the 0.3 line.

## Free-text claims typed by topic (2026-09-25)
uibcdf/sabueso#43.
- `card.add_literature_claim(topic, text, publication, curator, about=..., locator=...,
  quote=...)` records a claim that fits no structured field, in `literature.claims`,
  as a curated SourceAssertion. The curation store keeps it across rebuilds.
- **Never compared.** Whether two texts agree needs a reader, so the outcome is always
  `not_compared`. `card.claims(topic=None)` and `card.table("claims")` list claims by
  topic, with their provenance.
- **Topics are Sabueso's own provisional vocabulary** (`curation.CLAIM_TOPICS`): a new
  topic is an additive schema change. A vocabulary shared with Praxis or Nextia would
  be agreed in uibcdf/moli.
- **Promotion.** When claims of one topic recur, they should become a structured field
  or predicate, and cards move to it with `migrate_card` (#51). Biological context may
  be the first case (#60).
- **Claims drafted by an agent** stay SourceAssertions, with the agent recorded as
  curator. They are never Evidence (Nextia).

## Names from UniProt, and the names of a deck (2026-09-25)
- UniProt's other names are mapped with their kind:
  - `names.synonyms` holds `{name, kind}`, where `kind` is `alternative_name` or
    `submission_name`;
  - `names.abbreviations` holds `{name, of}`, `of` being the full name shortened;
  - `names.gene_names` holds `{name, kind, gene}`.
- A curated `{name}` that UniProt states corroborates it. `kind` describes the item,
  it does not state it (`curation.DESCRIPTOR_KEYS`).
- **A name is not an identity.** Most protein names name a function: "TIM" abbreviates
  "triosephosphate isomerase", which every organism's enzyme carries. A label such as
  "TcTIM" is the literature's; it enters as a curated synonym with its publication.
  Only accessions and gene loci identify an entry.
- `deck.unique_names(return_cards=False)` lists the distinct names of a deck, as
  `numpy.unique` does. It follows rule `unique_names@1`: spellings equal ignoring case,
  spaces, hyphens and underscores are one name, shown in the spelling most cards use.
  With `return_cards=True` it also returns, per name, the distinct cards that carry
  it. It is a view for reading and review. Nothing is grouped, stored or merged by
  name. Whether two cards with one name are paralogs or redundant entries is the
  identity audit's question.

## Structural inventory: grouping keys and residue maps (2026-09-26)
uibcdf/sabueso#70, found running the inventory live on two orthologs.
- **`group_by`** chooses the keys of a group among `structures.GROUP_KEYS`. The
  default, every state key, keeps the results of `structure_inventory@1` as they were
  cited. `ligands:interest` reads the ligand state coarsely: `no_ligands` and
  `no_ligand_of_interest` are both `none_of_interest`.
- **`residue_maps` and `reference`** place each card's substitutions in the reference
  card's numbering. The maps come from the caller, e.g. a MolSysMT alignment; Sabueso
  aligns nothing. `shared_substitutions` lists a reference position and residue found in
  several proteins, and the key `substitutions` groups mutants by them.
- **Equal numbers are never equivalent positions.** A card without a map keeps its own
  numbering, and its substitutions match no other card's.
- The rule's parameters record the keys, the reference and the mapped cards, so a
  grouping can be told from another.

## Gene loci across databases (2026-09-26)
uibcdf/sabueso#69.
- Two entries of one gene can state it in different databases. In the case found, a
  Swiss-Prot entry states a TriTrypDB locus, and a TrEMBL entry of a strain genome
  states an NCBI GeneID. The audit could not relate them and fell back to sequence.
- **Reported first.** A sequence-based finding says `gene_loci: not_comparable`, with
  each entry's databases, when both state loci in databases that do not overlap.
- **Decided by a source.** NCBI Gene lists the UniProt entries (Swiss-Prot and TrEMBL)
  of a gene's products. With `resolve(..., ncbi_gene=True)`, the resolver's audit asks
  NCBI Gene for the NCBI loci of a `not_comparable` pair, and only then. When the gene
  lists both entries, the gene is shared as a common locus would be (`gene_products`,
  with the gene and the retrieval date), and the request is recorded in the decision's
  sources. A failed or empty answer changes nothing.
- **Not done:**
  - matching locus tags as text (`TcCLB.508647.200` and `tcr:508647.200`), which is
    fragile and not a source statement;
  - KEGG, whose licence restricts use.
- **Resolution only.** `Deck.identity_audit()` works on cards, which do not store gene
  products. Extend it only when a deck needs it.

## Two integrated routes, and a guide that stays true (2026-09-26)
- **Two routes.** Sabueso's plan follows two routes, integrated in
  `devguide/ROADMAP.md`:
  - the foundational plan of the original design (2026-01 → 2026-09-23);
  - the pilot-driven route (since 2026-09-23).

  The pilots decided the order of the work, not its scope. The foundational objectives
  stay objectives, and the roadmap tracks each one's status: done, partial, pending or
  changed (the last citing the decision that changed it).
- **Nothing is dropped.** The original roadmap, source plan, next steps and
  long-term-direction conversation were archived verbatim, with notes pointing to where
  they are tracked. Sources of the original plan that were missing from the registry
  (eMolecules, ChemSpider, ClinicalTrials.gov, PiSITE, CPPsite, IUPAC resources) were
  added as `queued`.
- **Kinds of document.** The devguide has an index (`devguide/README.md`) that classes
  every document as normative, living, design or historical, and states how the guide
  is kept true.
- **AGENTS.md holds the repository's working rules**, which were recorded nowhere
  before:
  - language, knowledge principles, code conventions;
  - schema policy, tests and fixtures, local gates;
  - commits, releases, recording work, pilot confidentiality.

## Findings of the first live run of the knowledge baseline (2026-09-26)
A live run of the first pilot's knowledge baseline on 0.4.0 was audited against the
sources. Issues #72–#75 record what it found.
- **The oligomer the authors define (#72, `structure_state@2`).**
  - The state read the first assembly by id. For 2V5B, a monomerization structure,
    that is the software-predicted dimer, while the authors defined a monomer.
  - The oligomer now comes from author-defined assemblies, else from the software's.
  - `oligomer_basis` says which, and a software prediction the authors' assemblies do
    not include is flagged (`oligomer_disagreement`), never resolved.
- **Author numbering (#73, card schema 0.3.5).**
  - Positions stay in UniProt numbering. `author_numbering` adds, per chain, the author
    residue numbers from RCSB (`auth_to_entity_poly_seq_mapping` through the entity
    alignment), as compact segments.
  - Views give `author_substitutions` (`E104D` next to UniProt `E105D`).
  - It is a source statement; geometry stays with MolSysMT.
- **Partial source answers (#74, `knowledge_state@2`).**
  - RCSB failed that day, server-side, on the per-chain data of some entries. The client
    now fetches such an entry again without those fields and marks it `_partial`.
  - The card keeps the rest. The enrichment is `partial` (warning
    `SABUESO-W-ENRICH-003`), and the knowledge state is `partial`, naming the
    structures that failed or came back incomplete. "known" no longer hides a gap.
- **The recorded shape and fixture growth.** The shape builder pins its input
  structures, so a new fixture does not change a published shape. Chain-keyed qualifiers
  are recorded as `{chain}`.
- **The measurement review lists only unexplained pairs (#75).**
  - Two compounds of one paper can share a value. When each is already grouped with a
    record of the other source stating its own molecule, pairing them crosswise is no
    discrepancy, and the pair is left out.
  - The list has one entry per pair of molecules, with all its records.
  - On the live P52270 data, 7 entries became 3 unexplained ones: one `molecule_differs`
    worth reading, and two declared copies with other stereochemistry.

## A pinned item is read from its verified snapshot (2026-09-27)
uibcdf/sabueso#79; acceptance case 2 of uibcdf/moli#3.
- `KnowledgeStore.source_assertion(pin#SA_…)` and `relationship(pin#REL_…)` used to read
  the item row directly. `load(pin)` re-verified the whole snapshot, but these did not,
  so a row changed outside Sabueso came back under an unchanged pin.
- Both now rebuild and verify the snapshot, as `load` does, and take the item from that
  verified state. `relationships()` verifies every state it cites before returning, in
  the same transaction.
- Verification is never cached across reads. A cache would let a change made after the
  first read pass unnoticed. The cost is about 0.1 s per item read, for a card of about a
  thousand relationships.

## Early dependency-contract preflight (2026-09-27)
uibcdf/sabueso#76, adopting MOLI's distribution policy (uibcdf/moli#21).
- `pyproject.toml` stays the only authority for runtime names, constraints and
  `requires-python`.
- `devtools/dependency_routes.toml` lists where the runtime is installed: the conda
  recipe, the test, development and docs environments, and the exact public builds the
  staged-package test pins. It also lists, with a reason, the routes that do not install
  the runtime.
- `devtools/dependency_preflight.py` compares them, using the standard library only. It
  fails on:
  - a missing dependency;
  - a weaker or unconstrained floor, or a ceiling above the public one;
  - a missing or wider Python constraint;
  - an unlisted route.
  It never rewrites files. CI's quality job runs it first; it is also a local gate.
- Its first run found real drift. The staged-package test pinned SMonitor 0.16.0, below
  the new floor of 0.17.0, and would have failed to solve at the next release. The pin
  is now the public 0.17.0 build.
- The check for siblings installed from source does not apply: no required lane
  installs a sibling from a Git checkout. The inventory says so, and a lane added later
  must be declared there.
- **The staged-package gate pins its builds in two places**: the workflow's
  `create-args` and the verifier's `PUBLIC_DEPENDENCIES`. The verifier still pinned
  SMonitor 0.16.0. The preflight now reads both, and a test requires them to agree.

## Generated and packaged resources in the release artifact (2026-09-27)
uibcdf/sabueso#77, adopting MOLI's distribution policy (uibcdf/moli#26).
- **One claimed public route**, the `noarch` conda package. No wheel is published.
- **What it carries:**
  - package-critical resources: the packaged selection rules and enrichment profiles
    (`sabueso/resolver/*.json`). A missing one made 0.1.0 unable to build cards (#35);
  - version-bearing payloads: `info/index.json`, the `_version.py` versioningit writes
    at build, and the `dist-info` metadata.
- **Inspection before installation.** The staged-package test inspects the exact staged
  file (`verify_staged_install.py archive`): digest, embedded versions and resources.
  The installed gate then exercises the resources (`api_smoke` reads both JSON files).
- A test keeps `REQUIRED_RESOURCES` equal to the shipped package data. Negative fixtures
  cover a stale embedded version, stale metadata, a missing resource, another digest and
  another version.
- Checked against the published 0.4.0 artifact
  (`sabueso-0.4.0-py_0.tar.bz2`, sha256 `ba12e2d2…2e3e`): passes.

## Immutable Conda coordinates and the public poststate (2026-09-27)
uibcdf/sabueso#78, adopting MOLI's distribution policy (uibcdf/moli#25).
- **The route.** The staged route uploads to `staging`, and promotes by adding `main`
  to the same file through the provider's exact-file primitive, which checks the digest
  and source label. The action is never given `overwrite`, so it never uses `--force`.
- **Before a staged upload.** `release_route.py coordinate` refuses a coordinate the
  registry already holds under any label, identical bytes included. The direct route
  keeps its stricter check: no file of that version may exist.
- **After promotion.** `release_route.py poststate` verifies the exact coordinate,
  labels and SHA-256 with a repeatable read-only registry query and bounded retries. It
  records a receipt; an unobserved record fails the gate. The `conda search` check stays
  as the index view.
- **Negative checks.** An occupied coordinate is refused under `staging`, `main`, both
  or no label. Changed bytes at the public coordinate, a missing `main` label and an
  absent record are refused, and an unobserved poststate stays unresolved.
- **Checked on the live registry.** 0.5.0 is free; 0.4.0 is refused as occupied; the
  public poststate of 0.4.0 matches its tested digest.

## UniProt isoforms, deletions and secondary structure (2026-09-27)
uibcdf/sabueso#80, card schema 0.3.6.
- **Deletions are stated, not implied.** A UniProt "Missing" is
  `substitution: {missing: true}` in variants, mutagenesis and alternative sequences.
  An item with no substitution stays what it was: nothing stated. Curation compares a
  deletion as a substitution of its own. Cards of 0.3.5 or earlier that hold such an
  item report a `missing` gap on migration.
- **Isoform links come from the entry.** An alternative sequence names its isoforms
  through the entry's own list (`Sequence=VSP_…`). No isoform is matched by sequence or
  name, and isoform sequences are not built by applying segments: that would be derived
  knowledge, and fetching them is a later step.
- **Secondary structure is positional, with its structures.** It goes to
  `features_positional.secondary_structure`, one item per segment, with the PDB entries
  it was read from. `structure.secondary_structure` stays unwritten, since
  it would drop that basis.
- **A text comment's isoform restriction lives on its SourceAssertion**
  (`source_metadata.molecule`). The published shape of text comments stays a string.
  Structured comments (catalytic activity, subcellular location) keep it in the value,
  as before.
- **Not curatable yet:** alternative sequences and secondary structure, until a
  publication needs to be compared with them.
- **Per-chain secondary structure from RCSB** (added the same day) is a `has_structure`
  qualifier, with the assigning program. A strand shared by two sheets is one segment,
  and sheets are not kept. A chain without any assignment is left out: not stated,
  never coil. `UNASSIGNED_SEC_STRUCT` counts as an assignment, so a chain with only
  unassigned residues is listed, with no helix or strand.

## Knowledge packets, prototype (2026-09-27)
uibcdf/sabueso#71, before the MOLI contract (uibcdf/moli#22) is agreed; the maintainers
chose to prototype first and align after.
- **Two steps.** `knowledge_packet` resolves the cards the query needs. `compose_packet`
  is a pure function of the query and card states: no network, no LLM, no ranking, no
  summary. The same query and states give the same packet.
- **The query decides what is asked.** Aspects map to resolve options through a fixed,
  versioned mapping (`packet_aspects@1`). Keyword arguments are only a resolver and
  source clients. An unknown aspect or constraint is refused.
- **Two ids.** `snapshot_id` hashes the exact packet, retrieval times included, and is
  what `sabueso:packet:<name>@sha256:…` pins. `content_id` leaves out `retrieved_at` and
  `sabueso_version`, and uses each card's content-equivalence id instead of its pin. So
  two assemblies of unchanged knowledge are recognisably the same, which answers the
  finding recorded on #71 (identical knowledge, different snapshot ids).
- **Facts are the views' output, whole,** with their named rules. Quantities are
  `{value, unit}` nodes, read in their own unit. Summaries with references, if size
  demands them, are a later version.
- **Unknowns come from `knowledge_state@2`,** restricted to the areas of the aspects
  asked. Conflicts come from the cards' records, restricted the same way.
- **Stored like decks.** A packet is saved only when every card state it cites is in
  the store, and a read verifies the packet and those states. The new tables do not
  change the store format.
- **Proteins only** in `knowledge_query@1`: a subject and an optional comparator. Decks
  as subjects, and other entity types, wait for real use.

## Biological context of a target, step 1 (2026-09-27)
uibcdf/sabueso#60. Four curated fields, before any connector (VEuPathDB is step 2):
`annotations.stage_expression`, `essentiality`, `accessibility` and `metabolic_role`.
- **Stated text, never categories.** Items hold the words of the publication. A
  phenotype is not classified. "Essential" is kept only as the authors' `call`.
- **Strict items.** Each field has required and optional keys (`CONTEXT_KEYS` in
  `sabueso/core/curation.py`). Anything else is refused, so a misspelt key cannot
  silently become a new kind of statement.
- **Comparison by condition.** Two statements under the same condition are compared:
  method, stage, host and condition for essentiality; compartment, pathway or stage,
  with stage and host, for the others. A different content there `differs`; another
  stage is another statement.
- **The organism is the card's.** No field names an organism. A result on an ortholog
  belongs to the ortholog's card, since identity is never merged.
- **Absence.** An uncurated field is `not_queried` from `Literature` in the knowledge
  state, with the basis `route: curation`, never `not_stated`.
- **Packets** have a `biological_context` aspect: these fields, and UniProt's
  subcellular location, tissue specificity and pathway.
- Free-text claims on these topics stay possible (#43).

## PHI-base, and caching whole releases (2026-09-27)
uibcdf/sabueso#83, the first source of the coverage plan's pathogen gap.
- **Why PHI-base.** Its curated phenotypes of pathogen mutants are keyed by UniProt
  accession, cover eukaryotic pathogens, and are CC BY 4.0 with versioned releases.
- **Releases, not the web API.** PHI-base 5's web API is undocumented. Its releases on
  Zenodo are versioned and checksummed, so the client uses them.
- **Caching only where told.** The first release cache keeps the policy "Sabueso writes
  only where it is told to". By default a release is indexed in memory for the
  process. A cache directory (`cache_dir=`, `$SABUESO_CACHE_DIR`) keeps it on disk,
  each curation session once (the first attempt, one file per gene, took 2.1 GB).
- **One item per phenotype annotation, with the whole genotype.** A double mutant's
  phenotype carries both alleles and is never read as the single gene's. Nothing is
  classified: "Lethal" or "reduced virulence" is PHI-base's statement about a mutant in
  an experiment.
- **"evidence" stays Nextia's word.** PHI-base's `evidence_code` (how the phenotype was
  observed) is kept as `method`.
- **In packets,** the `biological_context` aspect asks PHI-base (`packet_aspects@1`, not
  yet published).

## Clinical layer, step 1 (2026-09-28)
uibcdf/sabueso#81.
- **Trials only through a stated link.** ClinicalTrials.gov names interventions as text.
  Sabueso asks it only for the NCT ids ChEMBL's drug indications cite, and records that
  basis on every `tested_in`. No trial is matched to a molecule by name.
- **Indications keep ChEMBL's terms.** One `investigated_for` per indication, to the
  term's CURIE (`efo:`, `mondo:`, `doid:`…). Two terms with one MeSH heading are not
  merged. The phase is ChEMBL's, per indication.
- **A cited trial the registry lacks** keeps ChEMBL's statement, with `registry:
  not_found`. A cited trial not fetched is listed in `Card.clinical()["not_fetched"]`,
  never treated as absent.
- **Two sources, two assertions.** The ChEMBL indication record supports both
  relationships. The ClinicalTrials.gov study record, with subject `nct:<id>`,
  supports `tested_in`.
- **Migration changes may name the entity types they apply to** (`entity_types`), so a
  protein is not told it lacks indications, nor a molecule pathogen phenotypes.

## DISEASES, gene–disease associations (2026-09-28)
uibcdf/sabueso#82, the first of the human disease-association sources.
- **Channels stay apart.** One `associated_with` per disease, channel and Ensembl
  protein. A curated association and a text-mined co-mention of one disease are two
  statements.
- **Text mining only when asked.** It links names: the human TPI1 is co-mentioned with
  giardiasis because the parasite's enzyme has the same name. The default channels are
  curated knowledge and experiments.
- **Joined through a stated link.** Rows name Ensembl proteins, and a row reaches a card
  only through an Ensembl protein the UniProt entry cross-references, never by gene
  name. The isoform UniProt maps it to is kept.
- **Scores as stated.** Confidence, source score and z-score are DISEASES's, never
  recomputed or ranked.
- **Not applicable is not "not stated".** For a non-human protein the enrichment is
  `not_applicable`, and the knowledge state says `not_queried` with the reason.
- **Versioned by date.** The files are updated in place, so the version is each file's
  publication date, and the cache is keyed by it.
- **Open Targets (same day).** Associations are per Ensembl gene. A row reaches a card
  only when both sources state the gene–protein link: UniProt cross-references the
  gene, and Open Targets lists the entry among its products. Scores (overall and per
  data type) and rank are recorded as stated, with the data version, never recomputed.
  At most 100 associations per gene by default, in Open Targets' order, with the cut
  reported. `associated_with` is identified by source, channel, Ensembl protein and
  gene, so DISEASES's and Open Targets' statements never merge, and a disease under
  two ontologies stays two references.
- **Orphanet (same day).** One `associated_with` per disorder–gene association, to
  `orphanet:ORPHA:<code>`, with Orphanet's association type, status and validating
  publications. Orphanet states each gene's Swiss-Prot accession, so the link is its
  own. The 22 MB file is indexed in memory once per process, and nothing is written:
  its version is only known after downloading, so a disk cache could not be keyed
  before fetching.

## Reactome, and naming Sabueso over HTTP (2026-09-28)
uibcdf/sabueso#83.
- **Pathways as relationships.** `participates_in`, one per Reactome event mapping the
  accession (lowest-level pathways and reactions), with Reactome's ancestors and its
  orthology-inference flag. UniProt's free-text pathway stays a separate statement.
- **One user agent.** DISEASES's downloads and Reactome's Content Service refuse
  Python's default user agent. New clients name Sabueso and its version through one
  helper (`tools/db/_http.py`); older clients move to it when a source starts refusing
  them.

## ClinVar, and placing variants in UniProt numbering (2026-09-29)
uibcdf/sabueso#83; the numbering rule was agreed with the maintainers before building.
- **Found by a stated gene.** Records come from the NCBI Gene id the UniProt entry
  cross-references, never from a gene symbol.
- **Classifications as stated.** The germline classification, its review status and
  the conditions are ClinVar's words. "Conflicting classifications of pathogenicity"
  is ClinVar's own statement, and Sabueso never resolves it.
- **Placing is strict.** ClinVar's `protein_change` lists the change in every
  isoform's numbering, so it never places a variant. A variant gets a UniProt
  position only when two things hold: the record's transcript is one UniProt states
  for its canonical isoform (RefSeq cross-reference, version included), and the
  residue ClinVar names is the UniProt residue at that position. Otherwise the item
  keeps ClinVar's numbering and says why it is not placed. Nothing is placed by
  similarity.
- **Not for diagnosis.** The docs repeat ClinVar's own warning.
- **gnomAD (same day)** follows the same placement rule, through an Ensembl transcript
  UniProt states for its canonical isoform. gnomAD's transcript ids carry no version,
  so the residue check guards against a changed sequence. Only variants with a protein
  change are kept, and the others are counted. Frequencies (`ac`, `an`, `af`) are kept
  as stated, per exomes and genomes. The placement code is shared (`mappings/_hgvs.py`).

## Placing a change stated on another isoform (2026-09-29)
Agreed with the maintainers as a second pass for the variants of #83.
- **Rule `uniprot_isoform_map@1`.** Each step is a UniProt statement:
  - which isoform a transcript encodes (Ensembl and RefSeq cross-references);
  - how that isoform differs from the canonical sequence (its `VSP_` edits).

  Applying the edits gives a map from isoform positions to canonical ones. The
  residue must still match. The item records `placed_via` (rule, isoform, isoform
  position).
- **An isoform's own segment has no canonical position** (`isoform_specific_position`).
  For TPI1 this accounts for 184 of the 189 gnomAD variants the first pass left out:
  they lie in the 37 residues isoform P60174-3 adds at its N-terminus. Placing them by
  alignment would have been wrong.
- **Alignment is not used.** It is kept as a possible last resort, with its own rule,
  for isoforms UniProt does not describe by edits (#85).
- More precise reasons for what is not placed: `unparsed_protein_change` and
  `stop_codon`, besides `residue_mismatch`.

## Declared enrichers (2026-09-29)
uibcdf/sabueso#86, wave 3 of #83.
- **One contract, one runner.** A source's contribution to a card is declared once.
  The runner applies organism coverage, `not_found` and `error` per request, and a
  fixed order. An enricher's `map` returns its record's outcome, so each source's
  records stay exactly as before.
- **Tables are derived, not kept by hand:** the knowledge-state rows
  (`knowledge_areas`) and the migration map of records to options
  (`options_by_source`). A test checks that each enricher has its parameters,
  digesters and registry entry.
- **Behaviour-preserving steps.** Each step is checked by comparing whole cards
  (snapshot ids and records) before and after, not only by the test suite.
- **Bespoke, for stated reasons:** RCSB structures, the ChEMBL/BindingDB/PubChem
  BioAssay group, and NCBI Gene in the resolution.
- **Step 2 (same day).** STRING, PDBe-KB (ligand sites, interfaces), AlphaFold DB,
  NCBI Taxonomy and InterPro became enrichers. They run in declared stages among the
  bespoke enrichments, so the order of records (part of a card's content) does not
  change. Only the RCSB, ChEMBL, BindingDB and PubChem BioAssay blocks remain in
  `resolve_protein_card`.
- **Step 3 (same day): shared services.**
  - Every client reaches the network through `tools/db/_http.py`: Sabueso's user
    agent, and at most two retries with backoff for 429, 502, 503, 504 and refused
    connections. Timeouts are not retried, since a retry would multiply a slow
    source's cost. Other errors reach the client unchanged, so "not found" stays an
    answer.
  - Release sources share `_release`: memory by default, disk only when told, atomic
    writes, checksums.
  - Keys belong to the user and to a service (`SABUESO_<SERVICE>_KEY`). A card does
    not record whether a key was used: an optional key changes the rate, not the
    answer. A missing required key is `not_queried` (`MissingKeyError`). NCBI is the
    first user, with its optional key.
- **Step 4 (same day): packet options are derived.** An aspect asks every declared
  enricher that answers one of its knowledge areas. The rule: a packet never reports
  as "not queried" what its own aspects could have asked. `packet_aspects@1` is
  unpublished (packets are not in 0.5.0), so its two gaps were corrected in place:
  `structures` now asks AlphaFold DB, and `sequence_features` asks InterPro. Functional
  association (STRING) is not an aspect yet.
- **Step 5 (same day): parallel fetching is deferred (#87).** Measured online: the
  declared enrichers are 18.8 s of a 39.5 s card for HsTIM, and 6.3 s of 34.9 s for
  TcTIM. Concurrency would save at most about a quarter of a card's time, at the cost
  of thread safety and gentler use of rate-limited sources. #87 states when to
  re-evaluate. ClinVar, the slowest, now also takes the optional NCBI key.


## A cut never passes for the whole answer (2026-09-29)
- **The gap.** STRING states no total. With its default limit of 50, a card kept
  HsTIM's 50 most confident partners (of 78 at score ≥ 700), and nothing said so.
- **The rule.** Every source whose answer Sabueso limits must report the cut:
  - with the source's total where it states one (ChEMBL, Open Targets, ClinVar,
    gnomAD);
  - otherwise by asking for one record more than the limit. STRING's cut is then
    recorded as `truncated`, and reported as "50 of more than 50".
- **Where it shows.** The public envelope (`get_partners`) carries `truncated` too.
- **Fixtures.** Some are declared cuts of a larger answer (`temp_data/NOTICE.md`), so
  building cards from them reports truncation. That is the fixture stating what it is,
  not a failure.
- **Defaults: everything, up to a ceiling** (same day, #88). Each source is asked for
  everything it states about an entry, up to 5000 items: ChEMBL, STRING, Open Targets,
  ClinVar, gnomAD, ClinicalTrials.gov. The previous defaults were 50 to 1000, and they
  hid knowledge by default. The ceilings are listed on the data-sources page, read from
  the code. UniProt's name search stays at 500 candidates on purpose: more is ambiguity,
  and the resolution records it. Card size and time are watched in #88.
- **Where sources are documented.** The data-sources page, generated from the registry,
  is the one list of sources in use, their access and licence, their ceilings, and the
  sources set aside or blocked, each with its reason.

## Gaps in the knowledge state, found by the 0.6.0 release (2026-09-29)
- **A cut is partial** (`knowledge_state@3`, #88). A source whose answer was cut at a
  limit read as `known`, although its record and a warning said `truncated`. The row
  is now `partial`, and `basis.truncated_for` names the requests that were cut, as
  `unavailable_for` and `incomplete_for` already do for failures. It is a new rule
  version: packets and views built from now on cite `@3`.
- **"Not stated" carries its release** (#89). `RecordNotFoundError` takes the release
  the client consulted (`version=`), and the enricher runner records it in the
  `not_found` record. The row then reads "not stated by Reactome at release 97". PHI-base,
  Reactome, Orphadata and Open Targets pass it. A source that states no release still
  records `not_found` without one.

## SKEMPI 2.0: interface mutations, joined and placed only on stated grounds (2026-09-29)
uibcdf/sabueso#83, wave 2, first of the interface sources. Card schema 0.3.7.
- **Join.** A SKEMPI row names a PDB entry and the chains of each side (`1BRS_A_D`).
  It joins a protein card only when UniProt states that one of those chains is the
  protein (the PDB cross-reference's `Chains`). The protein names SKEMPI writes are
  kept as text and never used to join.
- **Placement** (`rcsb_author_numbering@1`). Mutations are in the entry's author
  numbering. One is placed in UniProt numbering only through the author numbering RCSB
  states for that chain (#73), of a structure the card holds, and only when its residue
  matches. Mutations on the partner stay in author numbering (`partner_chain`).
  Barnase is the test: its author numbering is the mature protein's, 47 positions from
  UniProt's.
- **As stated.** Affinities, kinetics, thermodynamics and temperature are quantities in
  the units SKEMPI states. A bound keeps its relation, "n.b." is `no_binding`, and an
  assumed temperature is flagged.
- **ΔΔG is derived, never stored** (`binding_ddg@1`, in `Card.interface_mutations()`).
  It is computed from the stored affinities and temperature, and is a bound when an
  affinity is one.
- **Version.** The file states only the database version, 2.0, while the site reports
  later corrections. Each enrichment records the file's SHA-256.
- **Packets.** The `oligomer` aspect now also covers interface mutations. That changes
  what a published mapping asks, so it is `packet_aspects@2`. A test pins each
  version's options: aspect options are derived from the enrichers, and a new enricher
  must never change a published version silently.

## iPPI-DB is blocked (2026-09-29)
- Its compound pages state targets (UniProt), activities and InChIKeys, but only as
  HTML. The CSV export holds SMILES only, and the REST API covers structures, cavities
  and hotspots.
- No data licence was found on the site. The registry's earlier "CC BY-SA 3.0" could
  not be confirmed, and may have been the article's licence.
- Reading HTML pages is fragile and, without terms, not redistributable. It waits on the
  maintainers (#84).

## The disease as an entity, anchored at MONDO (2026-09-29)
uibcdf/sabueso#90, step 1. Card schema 0.3.7.
- **Why MONDO.** Six sources name diseases with different ids (DOID, EFO, MONDO,
  ORPHA, MIM, MeSH). MONDO integrates those terminologies and states, term by term,
  which external ids are the same disease (`MONDO:equivalentTo`). In release v2026-09-01
  that is 118,297 equivalences over 36,015 terms, each external id to exactly one term.
- **Identity** (`mondo_equivalence@1`). An external id resolves only through a stated
  equivalence. The resolution records the statement and the release. Other xrefs are
  related terms, kept apart (`identifiers.related_ids`) and never read as identity:
  for example, EFO:0001360 is cited by MONDO's type 2 diabetes term only as the source
  of other xrefs, so it does not resolve.
- **Obsolete terms are not followed.** The replacement MONDO states is named as a
  candidate. A replacement can be a merge or a split, and whoever cites the old term
  decides.
- **Routing.** Disease namespaces go to disease cards. `omim:` and `mesh:` also number
  genes and chemicals: those find no equivalence and are reported as not found, never
  as a disease.
- **Next steps (#90):** relate the diseases on protein and molecule cards through these
  equivalences, then disease → targets.
- **Step 2 (same day): a protein's diseases, grouped.** `disease_identity` asks MONDO
  about every disease id the other sources put on a protein card: associations,
  UniProt's MIM numbers, and ClinVar's condition ids. Each stated equivalence becomes a
  `same_as` relationship to the MONDO term, backed by a MONDO SourceAssertion.
  `Card.diseases()` groups the statements through those relationships, or when they
  name the same id (`disease_grouping@1`). Nothing else groups, not even an identical
  name. For HsTIM, triosephosphate isomerase deficiency is one disease stated by five
  sources. MedGen concept ids and some EFO terms stay apart, with their reason. In the
  glossary (`entities()`), those ids are diseases, anchored at their MONDO term.
- **Step 3 (same day): ClinVar conditions, MedGen, placeholders.** A first run left 272
  ClinVar statements ungrouped for HsTIM. They were 18 MedGen concepts, and most
  statements were not an identity problem:
  - **One condition is one statement.** ClinVar states that a condition's ids (MedGen,
    OMIM, Orphanet, MONDO…) name it together. Treating each id as a statement had
    left TPI deficiency's MedGen id apart from its own MONDO id. A condition now joins
    a disease when any of its ids does, and ids that reach two terms are
    `conflicting_identity`, both listed, neither chosen.
  - **Placeholders are not diseases.** ClinVar's "not provided" (MedGen C3661900) and
    "not specified" (CN169374) are `condition_not_provided`, 153 of the 272.
  - **MedGen as a source, not a scheme rule.** MONDO states equivalences to MedGen
    records by UID, not by concept id. Reading a MedGen concept id as a UMLS CUI would
    rest on a naming convention that no record states. Instead, MedGen states, record
    by record, the UID of each concept id (`medgen_concept@1`), and MONDO's equivalence
    completes the chain. On HsTIM, both alternatives grouped the same 9 concepts,
    without a single disagreement. The stated route was kept.
  - **Result, live HsTIM:** of ClinVar's conditions, only 6 phenotypic traits have no
    stated equivalence. Three conditions are reported as conflicts: ClinVar gives a
    broader Orphanet id next to a subtype's MONDO and OMIM ids. Telling that granularity
    difference apart with MONDO's hierarchy is a possible next rule.
- **Step 4 (same day): from a disease to its targets and its drugs.**
  - `disease_targets` (`disease_targets@1`) takes Open Targets' associated targets
    (asked by the MONDO id, then its EFO equivalents) and Orphanet's genes of the
    disorder (by its Orphanet equivalents). Each member is a Swiss-Prot product the
    source states for the gene, and its basis lists every statement that brought it.
  - `disease_drugs` (`disease_drugs@1`) takes the molecules whose ChEMBL indications
    name the disease by its MONDO id or its EFO and MeSH equivalents, ordered by
    ChEMBL's phase.
  - **A lower default for decks (50).** Enrichments ask for everything up to 5000
    (#88), but a deck member is a whole card, at least one request: five protein cards
    took about 50 s live. The cut is recorded (`excluded`, reason `limit`) and
    reported, and `limit` asks for more.

## What may be done with the knowledge: a first milestone (2026-09-29)
uibcdf/sabueso#29.
- **Terms are the sources' statements, recorded per source** in the registry (`terms`),
  with the URL of the statement and a review date. They are not SourceAssertions: their
  subject is the source, not an entity. Granularity is the source, except where the
  source states that terms vary per record (PubChem BioAssay's depositors, a curated
  statement's publication). Those are `unknown` until they are recorded per record.
- **Three verdicts:** `allowed` with obligations, `restricted` with the reason, and
  `unknown` with the reason. Unknown is never "no restriction".
- **An item remains when one allowed source states it.** Each statement stands on its
  own, so a value two sources state survives the loss of one of them.
- **Derived knowledge** is recomputed from what remains, and carries the obligations
  of the statements it is computed from; the strictest governs (`terms_propagation@1`).
- **The disclaimer lives in the returned report.** It is a report for a person's
  decision, not legal advice.
- **Answering the acceptance question.** For the *T. cruzi* enzyme with ChEMBL,
  BindingDB and PubChem BioAssay, 272 of 527 measured molecules may be used in a
  commercial product (attribution, share-alike); 255 are known only from PubChem
  BioAssay and are `unknown`.
- **Terms profiles** (same day, #94). `terms="commercial"` or `"non_commercial"` builds
  knowledge only from sources whose stated terms are `allowed` for the profile's use
  (`commercial_product`, `academic_publication`).
  - Named by use, not by institution.
  - A project that may end in commercial exploitation is `commercial` from its first
    day: knowledge that informed a decision cannot be un-used later.
  - Unknown terms are excluded too, with their reason. In a commercial project a wrong
    green light is worse than an exclusion.
  - The card keeps the profile (`quality.terms_profile`, `terms_profile@1`), so a
    packet or a Nextia decision knows under which terms its knowledge was gathered.
  - Curations the user applies are the user's, and are not filtered.
  - Today almost every source in use allows commercial use. The profiles differ through
    sources with unknown terms, and `non_commercial` would let us reconsider sources set
    aside for a non-commercial licence, such as DrugBank's clinical content.
- **Terms per record: PubChem BioAssay by depositor** (same day, #94).
  - A PubChem BioAssay result keeps its depositor's terms. The registry names the
    depositors whose terms are known (ChEMBL, BindingDB: their assays in PubChem are
    copies of their records).
  - Each result is judged by its depositor's terms, and the report says so
    (`PubChem BioAssay (deposited by ChEMBL)`, with its basis). Other depositors stay
    `unknown`.
  - Profiles now ask PubChem BioAssay and keep each result whose depositor's terms
    allow the use. The others are counted (`excluded_records`).
  - The depositor comes from each relationship's `assay.depositor`, so cards stored by
    0.6.0 are judged the same way.
  - For TcTIM with ChEMBL, BindingDB and PubChem BioAssay, all 527 measured molecules
    now remain for a commercial product, with attribution and share-alike. The first
    milestone reported 255 of them as `unknown`.
- **Scientific operations: navigate, explain, as of** (same day, #91).
  - `expand(card, predicate)` follows relationships into a deck of the related
    entities' cards (`relationship_expansion@1`). A member is one entity: refs that
    resolve to the same card are merged, and the basis keeps every statement and its
    SourceAssertions. Merging relies on the stated identity that resolution already
    uses, never on similarity.
  - What cannot be followed is excluded with its reason (`no_card_type`,
    `not_resolved`, `limit`). A related entity without a card type is not dropped.
  - Each member is a whole card, so expansion is capped (50 by default). The entities
    with the most statements are followed first, and the cut is reported as a
    truncation.
  - One name, `expand`: the `neighbors` of the roadmap would only have been a second
    spelling. The reserved `Card.expand(kind)` now takes a predicate.
  - `explain` answers from what is recorded: a deck member's basis and the deck's
    operations, and a card's SourceAssertions. It does not re-run anything.
  - `as_of` reads the store's revisions only. Sabueso does not reconstruct a source's
    past: knowledge on a date is what was built and saved by then.
- **Molecules given as a structure** (same day, #93).
  - A `smiles:` or `inchi:` query is matched by PubChem, and the card is the compound
    PubChem names, anchored at the InChIKey PubChem states
    (`pubchem_structure_lookup`). Sabueso never computes a key from a structure: that
    would make identity depend on a toolkit and its version.
  - A structure PubChem does not hold (CID 0) is `not_found`; one it cannot read (HTTP
    400) is `unsupported`, with PubChem's message; several CIDs are `ambiguous`.
  - Stereochemistry, tautomers and salts are as PubChem handles them. A SMILES without
    stereocentres names the compound with undefined stereochemistry, which is a
    different card: vincristine's flat SMILES resolves to CID 3717450, not 5978.
  - The lookup is the resolution's basis (`decision["structure"]`, with the structure
    as given), not a SourceAssertion: the card is about the compound, and the query is
    the user's.
  - A computed key, as a flagged derived identity under a named rule, waits for a
    stated need.
- **A disease named at two granularities** (same day, #90). On HsTIM, three ClinVar
  conditions reached two MONDO terms and were reported as `conflicting_identity`.
  - MONDO's hierarchy tells them apart. `disease_identity` asks MONDO, for the terms one
    statement reaches, whether one is under the other. It records each chain as
    `subclass_of`: each `is_a` step is a MONDO SourceAssertion, and a chain of several
    steps is derived (`mondo_hierarchy@1`). Only terms met together in one statement
    are related. Relating every term a card reaches recorded 1,107 relationships on
    HsTIM, most of them to broad terms such as "hereditary disease"; asking by
    statement records 3.
  - The statement joins the **broader** term, with the narrower one in `narrower`.
    Joining the most specific term looked natural, and it was right for two of the
    three conditions (Klippel-Feil syndrome 3, familial tumoral calcinosis 1). The
    third was ClinVar's "Obesity", named with the Orphanet id of obesity due to MC4R
    deficiency. What holds for a subtype holds for the disease it belongs to; the
    reverse is a claim no source made.
  - Terms of which neither is under the other (two subtypes) stay a conflict.
  - `disease_grouping@1` has not been released, so it keeps its version, with
    `granularity: mondo_hierarchy@1` among its parameters.
- **How each statement entered** (same day, #92, step 1). Every SourceAssertion
  records `acquisition`, a new optional key in card schema 0.3.7.
  - Methods: `database`, `curation`, `rule_extraction` and `model_extraction`, plus
    `validated_by` on an extraction. An extraction must name its tool and version: a
    statement whose extractor cannot be named cannot be reproduced or weighed.
  - How a database obtained its own record is the database's statement, recorded as
    `origin` only when the source states it. Today that is DISEASES's text-mining
    channel (`text_mining`). STRING's links combine channels, text mining among them,
    in one score, so no single link can be marked.
  - Acquisition is recorded, not inferred. SourceAssertions of older cards read as
    `not_recorded` until a refresh; a migration within a line does not rewrite them.
  - It says how a statement entered, never how true it is. Weighing a statement for a
    project remains Evidence, in Nextia.
  - The key is not in MOLI's conceptual SourceAssertion schema. It was proposed
    there (uibcdf/moli#32), and Sabueso's use is additive.
- **Europe PMC: stated accessions only** (same day, #92, step 2).
  - Europe PMC mines abstracts and open-access full texts for accession numbers. A
    search `ACCESSION_ID:<acc> AND ACCESSION_TYPE:uniprot` finds the articles whose text
    states the accession: 354 for HsTIM. The id is written by the authors, so a
    mention is identity by statement. It becomes `mentioned_in` (protein →
    publication). It says the paper names the entry, never what it states about it.
  - Its gene and protein annotations are not used. They ground a name without the
    organism: in a paper on the human TPI deficiency, "triosephosphate isomerase" is
    tagged with a yeast entry (Q9C401). That is identity by name.
  - Acquisition: a source that serves text-mined records is `database`, with
    `origin: text_mining`, as DISEASES's text-mining channel is. `rule_extraction` and
    `model_extraction` are kept for extractions whose tool and version are known,
    because Sabueso or its user ran them. Europe PMC states no version of its tagger,
    only of its service (6.9), which is recorded as the release.
  - Terms: EMBL-EBI places no restrictions of its own and expects attribution. Each
    article keeps its licence, so only ids and bibliographic data are kept, never text.
  - Not asked by a packet aspect yet. A well-studied protein has thousands of
    mentions, and packet size is watched (#88).

## Knowledge packets: the name, and references instead of copies (2026-09-30)
uibcdf/sabueso#88.
- **The name stays `KnowledgePacket`.** Alternatives were weighed: *brief* and
  *dossier* collide with MOLI's scientific communication (ProjectBriefings,
  ProgressBriefs, dossiers); *slice* and *bundle* already name integration slices and
  deployment bundles; *answer* pairs well with `KnowledgeQuery` but reads as a
  conclusion; *excerpt* was the closest fit. A packet is not a deck: a deck holds whole
  cards, a packet the facts a query asks, with unknowns, conflicts and provenance.
- **`knowledge_packet@2`: each statement once.** In a TcTIM/HsTIM packet with every
  aspect, the joint structure inventory copied each protein's structures field for
  field (31 of 31), and grouped disease statements copied the associations and ClinVar
  conditions of the same aspect. Both now name what they refer to. Associations and
  pathways carry their `relationship_id`, and ClinVar statements their condition index.
- **Measured.** The same cards give 2.04 MB instead of 2.25 MB (−9 %): structures
  halve (288 → 151 KB), diseases −11 % (most groups hold a single Open Targets
  statement). The rest is content, not repetition. Reducing it is a decision about
  what a packet is for (a declared level of detail, or a compact encoding), taken
  apart.
- **Formats are not compared.** `@1` packets are still read. A revision of another
  format has `knowledge_changed: None`, and `same_knowledge` answers None: the ids of
  two formats differ even when the knowledge does not.

## Ceilings for BindingDB and PubChem BioAssay, and PubChem by target (2026-09-30)
uibcdf/sabueso#98, #88.
- **The ceiling held everywhere but here.** Every source stops at 5000 records and
  reports the cut, except BindingDB and PubChem BioAssay, which fetched everything. For
  EGFR that meant 32,346 BindingDB records (16,463 UniChem lookups, one at a time) and
  6569 PubChem assays (one request each, some primary screens of tens of MB): a card
  that would not finish. Both now keep 5000 by default, and record and report a cut.
- **Which records are kept is a named rule**, recorded in the enrichment (card schema
  0.3.8, since 0.3.7 is published).
  - `bindingdb_record_order@1`: by monomer id, affinity type and value. It is only
    deterministic; every BindingDB record has a value.
  - `pubchem_row_order@1`: confirmatory rows with a value, then other rows with a value,
    then rows without one; each by AID and SID. A cut keeps measurements before
    screening outcomes.
- **PubChem by target.** `assay/target/accession/<acc>/concise` returns every result of
  a protein in one request, with the same columns as an assay's table. For TcTIM it
  gives exactly the 493 rows of the 13 assays fetched one by one. For EGFR it takes
  about 21 s instead of more than 27 minutes. Rows of another protein in a multi-target
  assay are left out, as before.
- **BindingDB's monomer → CID file is not an identity route.** It is fast (97.7 % of
  EGFR's monomers, 200 InChIKeys per PubChem request), but a PubChem CID is PubChem's
  standardized compound. On a sample, 5 of 52 differed from the InChIKey UniChem states
  for BindingDB's structure: a stereo layer, a tautomer, or another compound. Identity
  stays with UniChem. BindingDB's monthly TSV, which states its own InChIKey per row,
  is the candidate for heavy use (#98).
- **Polite concurrency for one-record-per-request services** (same day, #98, #87).
  UniChem has no batch query and states no rate limit. `_http.gather` asks it with four
  threads at most, and `Pace` starts no more than five requests per second, the pace
  PubChem states for itself. The pace belongs to the online client (`workers`,
  `per_second`), so saved answers in tests run unpaced. For EGFR, 1769 BindingDB
  monomers took 635 s instead of about 40 minutes: UniChem's latency (about 1.4 s),
  not the pace, is the limit. A cache of lookups would remove repeated ones, but it is
  a raw-payload cache, an open question of `CACHE_POLICY.md`, and is proposed apart.
- **RCSB entries in batches** (same day, #98). The Data API answers `entries(entry_ids:
  [...])` with the same fields as one entry, and leaves out an entry it does not hold.
  Sabueso asks 25 per request. An entry an error touched is asked alone, so the
  partial-entry fallback of #74 still applies to it; a batch that fails as a whole is
  asked entry by entry. A client without `fetch_structures` (saved entries, a user's
  client) is asked one entry at a time. Live, 40 EGFR entries gave a card with the same
  content id as one-at-a-time, in 5.6 s instead of 13.1 s.

## What was downloaded: a retrieval archive, mirrors and access modes (2026-09-30)
uibcdf/sabueso#100, uibcdf/moli#33. Direction adopted; not yet built.
- **Why the policy changes.** Sabueso stored no raw payloads. MOLI's reproducibility
  policy asks every external retrieval to keep what it returned when the licence
  allows, and to say so when not. Repeated builds re-fetch the same answers (#98), and a
  project should be able to work offline and on one release.
- **Three layers, not one cache.** A retrieval archive (what was downloaded), local
  source mirrors (whole releases with an update policy), and the knowledge store (what
  was known). Reusing a fresh archived answer replaces a separate lookup cache.
- **Three users.** An independent user sees no change by default: online, nothing
  written. UIBCDF's research use gets mirrors on a lab machine and archives per project.
  MOLI gets shared mirrors and per-project archives feeding its InputManifest and
  KnowledgeSnapshot.
- **Order.** #99 first; then the archive with replay and freshness; then the mirror
  manager (ChEMBL and BindingDB first); then MOLI's platform side.
- **Licences decide retention.** The registry's terms gain `retention` and `mirror`.
  What cannot be kept keeps its hash and is marked `retained: false`.

## Knowledge store format 2 (2026-09-30)
uibcdf/sabueso#99.
- **When a statement was read belongs to the state, not to the row.** A SourceAssertion
  row is its content without `retrieved_at`, which `card_sa` keeps per state (through
  `retrieval_times`: a card holds few distinct times). A card rebuilt with unchanged
  knowledge shares every row with its previous revision. Pinned ids do not change: the
  snapshot id is computed on the whole card, before storage, and every read rebuilds and
  checks it.
- **Integer keys.** Membership rows repeated two long hex keys, in the table and in
  each index (~150 bytes a row). States and rows are now numbered, and membership
  tables are `WITHOUT ROWID`.
- **Compression.** Documents and rows are zlib-compressed; ids are computed on the
  canonical JSON, never on stored bytes. A row read as text is format 1's.
- **Measured** on a live pilot store: 15.4 MB (format 1) to 4.7 MB (format 2); saving
  both cards again with unchanged knowledge adds 0.2 MB instead of about 5 MB.
- **Upgrade in place.** Format 1 rows are copied as written, and old tables dropped. A
  Sabueso that reads only format 1 refuses format 2 with its message.
- **The archive sits at `_http.urlopen`** (same day, #100, phase 1, first step). Every
  client already goes through it, so one hook archives the answers of all 23 sources,
  their headers and 404s included, without touching each client. `gather` runs each
  request in a copy of its caller's context, so concurrent lookups are archived too.
  A record's reference hashes what was asked, the answer's status, headers and
  content hash, and when; the content is stored once per SHA-256. A card lists the
  records its build made. Retrieval times still come from each client's clock, so
  replay waits for the next step: taking them from the answers.
- **Replay and reuse; times from the answers** (same day, #100, phase 1).
  - A client dated its answers with its own clock before asking, so a replay would
    have dated statements at replay time. Clients now open a stamp (`_http.stamp`,
    35 sites changed mechanically) whose value is the time of their first answer
    when an archive is active. A recorded statement and its record agree, and a
    replayed one keeps its original time.
  - `replaying(of=card)` follows the card's build: a request answered twice (UniProt's
    entry is fetched by the resolver and again by the card tool) gets its two answers,
    in order. Without `of`, the latest record answers. Live, TcTIM's build replayed
    without the network in 4.4 s and gave an identical card.
  - A request the archive does not hold raises `NotArchivedError`, a
    `ConnectorError`, so every client path handles it. `sabueso.resolve` turns those
    records into `not_queried` (`not_in_archive`).
  - `reusing(max_age)` is the design's `archive_first`: an answer archived within
    `max_age` is used, anything older is asked and kept.
- **Answers attributed to their source; retention from the licence** (same day, #100).
  - Several sources share a service (RCSB PDB and PDB CCD one GraphQL endpoint;
    PubChem and PubChem BioAssay PUG REST; ClinVar, MedGen and NCBI Gene E-utilities),
    so a URL cannot name the source. The client says it: `stamp(source)`, with the
    name its SourceAssertions carry; a test checks every name has recorded terms.
  - Retention is derived when read, from the licence (`retention_from_licence@1`), so a
    change of policy never rewrites the archive. Per-record terms (a depositor's, a
    publication's) and unrecorded ones are `keep: internal`, `share: unknown`.
  - A statement links to its source's answers in the build (`explain`, basis
    `source_in_build`), without threading record ids through clients and mappings.
  - Replay made visible that UniProt's entry was read twice per protein build. The
    resolver now keeps the entries it read for the card tool; the second request is
    gone.
  - A replay's missing answer is not a failure, and no longer warns as one.

## Local mirrors, BindingDB first (2026-09-30)
uibcdf/sabueso#100 (phase 2), #98.
- **Manager.** `sabueso.mirrors`: install, status, update (`manual`, `notify`, `auto`
  keeping the previous releases), remove; releases side by side under a directory the
  user names; `using()` makes card tools read installed mirrors (`mirror_first`) or
  never the network (`offline`). A card records the access route and release.
- **BindingDB first**: its monthly TSV (about 600 MB) with a published MD5 was indexed
  by UniProt accession in 154 s (3.65 M records, 704 MB). ChEMBL, several GB, next.
- **Parity with the service**, measured: identical for TcTIM and HsTIM; for EGFR the
  service rounds values the release states with more precision (2,876 records), and
  about 0.2 % of records differ between the live service and the monthly release.
  Both are recorded: a card names its access and release.
- **The release's InChIKeys are not an identity anchor.** For 39 of 112 sampled EGFR
  monomers they drop the stereo layer that UniChem's standard key keeps (one names
  another compound). Anchoring on them would merge stereoisomers, so identity stays
  with UniChem; repeated lookups are saved by `archive.reusing(...)`.
- **Offline** refuses every request not answered by a mirror or an archive
  (`OfflineError`), and the source is `not_queried` (`offline`), never absent.

## ChEBI: classes and roles of a molecule (2026-09-30)
uibcdf/sabueso#83 (wave 2, chemistry).
- **Joined on stated grounds only.** UniChem lists a structure's ChEBI ids; ChEBI states
  each entry's standard InChIKey. An entry becomes part of a card like any other record
  keyed by its stated InChIKey (`build_molecule_cards`), so an entry whose key is
  another is never merged.
- **Batched.** ChEBI 2.0's `compounds/` answers up to 200 ids per request (about 12 s),
  and a secondary id with its primary entry.
- **Roles, direct or inherited.** `roles_classification` lists every role ChEBI
  classifies an entry with, including those it inherits through its classes and parent
  roles (vincristine is a "Bronsted base" through "tertiary amino compound"). Both are
  kept, and `direct` marks the entry's own `has role` statements, so a reader never
  takes an inherited role for a curated one.
- **The definition's markup** (`C<sub>46</sub>…`) stays in the assertion, as written;
  the field's value is its plain text (`normalized_value`).
- Names and formula are not taken: ChEMBL and PubChem state them already, and a second
  spelling would add disagreements without knowledge.

## gnomAD's consequence on the canonical transcript (2026-09-30)
uibcdf/sabueso#85, found while evaluating Ensembl for wave 2 of #83.
- **Ask the source that states it.** Asked for a gene, gnomAD states each variant's
  consequence on the one transcript it ranks most severe. Asked for a transcript, it
  states each variant's consequence on that transcript, with its version, in one
  request (EGFR: 5,942 variants, 3 s). Sabueso now asks for the gene and for each
  Ensembl transcript UniProt states for the canonical isoform.
- **The canonical statement comes first.** A protein change gnomAD states on the
  canonical transcript is kept as stated, and the residue check still applies. A
  variant gnomAD states changes no residue there (intron or UTR) is not placed
  (`not_coding_on_canonical`) and records that consequence, even where UniProt's
  isoform map would place it: the same DNA change can shift a residue on one isoform
  and none on the other. For TPI1, a frameshift at isoform 3's Pro40, which the map
  had placed at canonical Pro3, is a 5' UTR duplication on the canonical transcript.
- **What it changed**, over nine genes: the variants on transcripts UniProt does not
  state fell from 810 to 533 (MAPK14 12 → 0, EGFR 161 → 88, BRCA1 83 → 38), and 328
  are now stated as not coding on the canonical transcript.
- **What is left, checked variant by variant** (same day), on 22 human proteins: the
  nine above; glycolytic enzymes (GAPDH, PGK1, ENO1, ALDOA, LDHA, PKM); genes with
  hard isoforms (CDKN2A, MAPT, APP, CD44); BRAF, PRKDC and ATM. That is 52,928
  protein changes. gnomAD's variant query states every transcript a variant has a
  consequence on. For all 1,682 changes left on transcripts UniProt does not state,
  it states no protein change on the canonical transcript:
  - 1,205 are intronic (1,191) or in the 3' UTR (14) there. The transcript query
    covers the coding region with a margin, so it does not return them.
  - For 477, gnomAD states no consequence on the canonical transcript at all. They
    lie outside it: TP53's alternative 3' exons, and CDKN2A's exon 1β of p14ARF,
    another UniProt entry.
  - None is coding on the canonical transcript.

  They are changes on other proteins or on other exons: PKM's alternative exon, and
  MAPT's exons the canonical transcript skips.
- **Ensembl adds no stated map for them.** For the transcripts left, Ensembl states a
  separate TrEMBL entry (e.g. Q504U8, E7EQX7) or no translation any more, so there is
  no stated route to canonical positions. Alignment (#85 step 2) is not built: it
  would place changes of other exons and other proteins on this one.
- **Only transcripts gnomAD annotates are asked.** UniProt may cross-reference Ensembl
  transcripts newer than the dataset's GENCODE release (ENO1: 17, of which gnomAD
  annotates one). gnomAD's gene record lists its transcripts, so a request is sent
  only for those. The others are recorded as `not_in_dataset`, and the gnomAD
  service's rate limit is not spent on them.
- **A transcript UniProt names no isoform for is not the canonical one** in an entry
  that describes isoforms. CD44's ENST00000442151 (a 294-residue protein) was taken
  as canonical; the residue check stopped its 3 changes. Such a cross-reference is now
  canonical only in an entry without isoforms (`_hgvs.transcript_context`).
- `uniprot_isoform_map@1` stays for ClinVar, and for a gnomAD variant the canonical
  answer does not state.

## KLIFS: kinase pockets and conformations (2026-09-30)
uibcdf/sabueso#83 (wave 2, family-specific sources).
- **Joined through the accession KLIFS states.** KLIFS's kinase list states each
  kinase's UniProt accession (1,127 kinases, human and mouse, one request per process).
  A protein with two kinase domains is two KLIFS kinases (JAK1 and JAK1-b), and the card
  holds both.
- **What a card gains.** For a kinase:
  - the classification (group, family, subfamily);
  - per structure, the conformation KLIFS assigns (DFG in, out or out-like; αC helix
    in or out), the orthosteric and allosteric ligands, and the quality;
  - the 85 pocket positions in KLIFS's common numbering (gatekeeper `GK.45`, hinge,
    `xDFG`).

  Type I and type II inhibitors differ by DFG state, and the pocket positions compare
  across kinases.
- **The pocket in UniProt numbering, through statements only.** KLIFS states the
  pocket residues in one structure's author numbering. The structure is chosen by
  `klifs_pocket_reference@1`, among the kinase's structures the card holds with RCSB's
  author numbering. The order is:
  - a pocket equal to the kinase's (no mutation, no gap);
  - then the highest quality score;
  - then the fewest missing residues and atoms;
  - then the best resolution;
  - then the lowest KLIFS id.

  It is placed with `rcsb_author_numbering@1`, and the residue must be UniProt's. No
  sequence is aligned. For EGFR the gatekeeper is T790, the residue of the T790M
  resistance mutation, so the pocket joins the variant annotations by position.
- **One request per kinase for the pocket.** `interactions_match_residues` answers one
  structure at a time. One structure is enough to place the kinase's 85 positions; if
  another structure's numbering disagreed, the residue check is the guard. Without a
  structure on the card, the
  pocket stays in KLIFS numbering (`no_structure_loaded`), and no pocket request is
  sent.
- **Terms.** No formal licence was found. The FAQ states the data is free and open for
  academia and industry, and asks to be cited. The registry records it as no
  restrictions of its own, with that caveat (`RISKS_AND_OPEN_QUESTIONS.md`).
- **In packets since `packet_aspects@3`** (2026-10-01): classification in
  `identity`, conformations in `structures`, pocket in `ligand_sites`.
- **Not taken now:** KLIFS's interaction fingerprints per structure (one request each),
  its ligand bioactivities (ChEMBL's, already on the card) and its drug list.

## GPCRdb: GPCR numbering and structure states (2026-09-30)
uibcdf/sabueso#83 (wave 2, family-specific sources).
- **Joined through the accession GPCRdb states.** One request finds the receptor of a
  UniProt accession (`protein/accession/<acc>`), and two more read its residues and
  structures. A protein that is not a GPCR is `not_found`.
- **What a card gains.** For a receptor:
  - the class and family;
  - the segments (TM1-7, loops, H8);
  - the generic number of each residue, in every scheme GPCRdb states. The same
    position compares across receptors (D3.32 of aminergic receptors, the DRY motif
    at 3.50, the toggle switch W6.48).
  - per structure, the activation state, the ligands with the function GPCRdb states
    (agonist, antagonist, inverse agonist, allosteric), and the signalling protein.

  This is the vocabulary of GPCR drug design: the state a ligand stabilises, and the
  positions shared across a family.
- **Numbering through sequence identity, not similarity.** GPCRdb numbers residues on
  the sequence its entry states. Its numbers are UniProt's when that sequence is the
  card's UniProt sequence, character by character (`gpcrdb_sequence_numbering@1`), and
  each residue must still match. This is an equality check of two stated sequences,
  not an alignment. When they differ, everything stays in GPCRdb's numbering.
- **Apo is not a ligand.** GPCRdb writes a structure without ligand as a ligand named
  "Apo (no ligand)" with the code `apo`. The card records `apo: true` and no ligand, so
  no false chemical component enters the card.
- **In packets since `packet_aspects@3`** (2026-10-01): classification in
  `identity`, states in `structures`, segments and generic numbers in
  `sequence_features`.
- **Not taken now:** GPCRdb's mutation data. They are literature mutagenesis with
  ligand effects, often with empty fields (the first β2AR record states only the
  mutation). They are read when a use asks.

## Membranes: segments through RCSB, OPM's own API deferred (2026-09-30)
uibcdf/sabueso#83 (wave 2, structures).
- **OPM's API** answers per PDB entry:
  - the hydrophobic thickness, tilt and transfer energy;
  - the membrane type and which side is cytoplasmic;
  - per subunit, the transmembrane segments.

  But:
  - its subunits carry the letters of OPM's own model (C and D for 2RH1, whose PDB
    chain is A), so its segments cannot be placed through the PDB chain;
  - proteins are named by UniProt entry name;
  - no data licence was found on its site. The earlier "CC BY 3.0" could not be
    confirmed.

  Deferred.
- **RCSB integrates the segments**, with their origin. `MEMBRANE_SEGMENT` instance
  features come from OPM and PDBTM, in the PDB chain's entity numbering. Sabueso
  already reads instance features (secondary structure, #80), so the segments join
  `has_structure` as `membrane_segments`, per chain and per resource, in UniProt
  numbering through the entity alignment.
- **Each resource keeps its own segments.** For GPR52 (6LI0) OPM and PDBTM agree on TM1
  and differ by a residue or two elsewhere. Neither is chosen.
- **Statements of other entries are unchanged.** The segments enter RCSB's statement
  only when stated, so a soluble protein's statements keep their content.
- **What it serves.** Lipid-facing sites and membrane-accessible ligands are placed
  against the transmembrane span of the very structure that shows them.

## SAbDab: antibody complexes of a protein (2026-09-30)
uibcdf/sabueso#83 (wave 2, structures).
- **SAbDab2's annotations of the PDB.** The classic summary download now answers with
  the SAbDab2 web application. Its API publishes one JSON file (about 15 MB) with every
  antibody instance: heavy and light chains and their antigens, with the PDB entity and
  chain of each. It is read once per process, as SKEMPI's CSV is, with its SHA-256.
- **Joined through the chains UniProt states.** An antibody enters a protein's card
  when one of its antigens is a protein or peptide chain UniProt states is this protein
  in that PDB entry. Antigen names are never used. Haptens, sugars and ions carry the
  chain of the polymer they sit on, so they never make a protein an antigen.
- **Every antigen is kept, and marked.** SAbDab assigns as antigens the chains bound to
  the antibody in the structure. In 9IJR an scFv is listed with GPR52 and β-arrestin 1
  as antigens. The card keeps both, with `this_protein`, and does not claim the
  antibody recognises the receptor.
- **Antibodies are not entities yet.** Their chains, types and V gene subgroups are
  kept on the target's card. Antibody cards, CDRs and Thera-SAbDab's therapeutics wait
  for a use.
- **In packets since `packet_aspects@3`** (2026-10-01), in `structures`.

## Wave 2 of the source coverage plan, closed (2026-09-30)
uibcdf/sabueso#83.
- **In use:** ChEBI (molecules), KLIFS (kinases), GPCRdb (GPCRs), SAbDab (antibody
  complexes), and OPM's and PDBTM's transmembrane segments through RCSB. gnomAD now
  also reads the canonical transcript (#85).
- **Deferred or blocked, with the reason in the registry:**
  - the Chemical Probes Portal: no documented access; accessions only in pages;
  - SureChEMBL: mentions cannot be restricted to the claims;
  - OPM's own API: its own chain letters, and no licence found;
  - ESM Atlas: MGnify ids only.
- **Ensembl, deferred** once its service answered again (same day). For orthology:
  - its Compara answers in 44-52 s per gene;
  - it names orthologs as Ensembl genes, one cross-reference request each away from
    UniProt;
  - its vertebrate Compara has no trypanosomatids.

  OMA names orthologs by UniProt accession, and states TcTIM and human TPI1 as
  orthologs of each other. It is proposed as the orthology source (evaluating: its
  licence is to be confirmed).
- **Each source was surveyed for batch or bulk access and tested live before design**
  (whole files for SAbDab, one list request for KLIFS). Each joins only through an
  identifier its source states: an accession, the PDB chains UniProt states, or an
  InChIKey.

## OMA: orthologs, joined only through an exact match (2026-10-01)
uibcdf/sabueso#83, instead of Ensembl's Compara (deferred, 2026-09-30).
- **Why OMA.** It states pairwise orthologs across about 2,600 genomes, by UniProt
  accession where one exists, in one request per protein. That includes the
  parasite–host pairs the pilots compare. Human TPI1 has T. cruzi's TIM among its
  3,090 orthologs, 1:1.
- **The query joins only through an exact match OMA states.** OMA maps an accession to
  one of its proteins, sometimes of another strain, and says whether the sequence is
  the same (`seq_match`). TcTIM (P52270) is mapped to CL Brener's Q4DV43 with
  `modified`. Taking Q4DV43's orthologs for P52270 would be identity by similarity, so
  the card records `not_found` and names the protein OMA chose.
- **Orthologs named by stated identifiers.**
  - A UniProt accession OMA states is taken as is.
  - A Swiss-Prot entry name is resolved to its accession by UniProt, which states
    that; the name is kept as `canonical_id`. Only active entries count. A retired
    entry can keep the name of the entry that replaced it: P00938, demerged into
    P60174 and P60175, is still named TPIS_HUMAN. A name with more than one active
    entry stays unresolved. Fixed after 0.8.0: 5 of the 566 names among human TPI1's
    orthologs had a retired entry, and one could be taken.
  - Anything else (RefSeq, GenBank) stays `oma:<OMA id>`.
- **One relationship per OMA protein.** Identical proteins of several strains share one
  UniProt entry (Salmonella LT2 and 14028s, both TPIS_SALTY). `oma_id` is an identity
  qualifier, so each genome's ortholog keeps its species.
- **Options.** `rel_type` is filtered by OMA itself; `taxa` keeps exact taxon ids
  (strains are their own taxa, e.g. 353153 for CL Brener). The ceiling is 5000.
- **Terms.** CC BY 4.0, from OMA's Terms of Use as published in its browser's public
  source. The site's pages answer 403 to non-browser clients. An older FAQ line says
  CC BY-SA 2.5 for the browser, and both are recorded.
- **In packets since `packet_aspects@3`** (2026-10-01): the `orthology` aspect,
  asked by name.

## packet_aspects@3: the wave-2 sources in packets (2026-10-01)
uibcdf/sabueso#83, #88. `@2` was published in 0.7.0 and is not changed; `@3` is a new
version.
- **Where each source fits:**
  - KLIFS and GPCRdb classifications in `identity`, what the protein is;
  - kinase conformations, GPCR states and antibody complexes in `structures`, what
    each structure shows;
  - the kinase pocket in `ligand_sites`;
  - GPCR segments and generic numbers in `sequence_features`, positions on the
    sequence.

  Each enters an aspect's facts only when the card holds it, so a protein without
  them keeps the same facts.
- **`orthology` is an aspect of its own, asked only by name.** OMA gives thousands of
  orthologs per protein (3,090 for human TPI1), and packet size is watched (#88).
  With a comparator, the aspect says whether OMA states one protein an ortholog of the
  other, by the accessions the cards are anchored at, and nothing more. For HsTIM and
  TcTIM (P52270) that is empty, because OMA maps P52270 to another strain's protein.
- **Packets of different mappings are not compared.** `same_knowledge` is `None`, as
  for different formats.
- STRING and Europe PMC stay outside packets.

## Where a variant matters: gnomAD's pext (2026-10-01)
uibcdf/sabueso#102.
- **Sources surveyed.**
  - UniProt states tissue specificity as curated text, sometimes per isoform. PKM M1
    and M2 each have their own comment, and Sabueso already keeps the restriction on
    each SourceAssertion. It is text, not values to join with positions.
  - UniProt cross-references HPA, Bgee and Expression Atlas, which are gene-level.
  - GTEx's transcript medians (v8) give PKM's M2 transcript 217 TPM in skeletal muscle
    and the M1 ones 1-3, against the known biology. Short-read quantification cannot
    tell two mutually exclusive exons of one length apart, and GENCODE v26 lacks most
    transcripts UniProt states. Set aside.
  - gnomAD's pext (GTEx v10, GRCh38) gives, per coding region, the share of the gene's
    expression in each of 49 tissues that includes it. It recovers PKM's biology: the
    M1 exon reaches 0.58 in skeletal muscle and 0.01 in oesophagus. Chosen.
- **Stored as stated, joined by a rule.**
  - The pext regions are gnomAD's statements (`annotations.exon_usage_by_tissue`,
    option `exon_usage`, its own enrichment record, data `pext`).
  - `Card.variant_tissue_usage()` places each population variant's genomic position in
    its region (`pext_at_variant@1`, with the threshold as a parameter).
  - A variant outside every region is `outside_pext_regions`, never "not expressed":
    pext covers coding regions only.
  - Nothing derived is stored.
- **What it shows.**
  - TPI1's isoform-3 segment is expressed in testis only (0.38).
  - PKM's M1 exon is expressed in 23 tissues, and an alternative PKM transcript's
    region in none (86 variants).
- **It exposed a placement error.** Next to an exon the canonical transcript lacks, the
  residues on both sides are identical in the two isoforms (PKM's M1 exon, KRAS's exon
  4A). UniProt's isoform map placed changes there on canonical residues, but the
  canonical protein never carries them. gnomAD's transcript query did not catch them,
  because they are intronic on the canonical transcript, beyond its margin.

  Such changes are now asked of gnomAD variant by variant (25 per request) before the
  map is applied. In PKM and KRAS, 14 and 17 wrong placements are gone.
  `no_consequence_on_canonical` is new: gnomAD states no consequence on the canonical
  transcript at all.
- **Per isoform (same day): `isoform_exon_usage@1`.**
  - UniProt states which transcript encodes each isoform (its cross-references), and
    gnomAD states each transcript's CDS exons, in the same request as the pext. Both
    are stored (`annotations.isoform_coding_exons`).
  - An isoform's own coding bases lie in no other isoform's transcript, and the view
    gives their mean pext per tissue.
  - Isoforms built by combining exons (tau) rarely own any base, so the view also
    gives the `variable_regions`: runs of coding bases that not every isoform
    includes, with the isoforms that include them.
  - UniProt's tissue-specificity statements restricted to an isoform
    (`molecule: "Isoform M2"`) are shown with it.

  PKM is where the two meet:
  - UniProt states M2 in proliferating cells and M1 in adult tissues;
  - the pext of M2's own exon is in all 49 tissues, and of M1's in 23, highest in
    skeletal muscle.
- **Still open (#102):** tissues as UBERON terms, and isoforms whose transcripts gnomAD
  does not annotate.

## Reference entry and genome-strain entry: related, never merged (2026-10-01)
uibcdf/sabueso#103, from the TcTIM pilot (REQ-TCTIM-009).
- **The case.**
  - TcTIM's reviewed entry, P52270, carries the structures (*T. cruzi*, species
    level).
  - Proteome-based sources such as OMA use the genome strain's entry, CL Brener's
    Q4DV43.
  - The two differ at 4 of 251 positions.
  - OMA's orthology reached the human card as Q4DV43, but did not reach TcTIM's card,
    and nothing on the cards showed that the two entries were related.
- **UniProt states the relation.** `uniref=True` reads the clusters UniProt places
  the entry in (`identifiers.uniref`). For each other member of its UniRef90 cluster
  it adds `clustered_with`, saying whether the member shares the card's UniRef100
  cluster (an identical sequence or a fragment of it). This is similarity stated by
  UniProt, never `same_as`.
- **Where two sequences differ.** `Card.sequence_differences` lists differing
  positions only for sequences of equal length (`equal_length_positions@1`). Nothing
  is aligned: different lengths are `different_lengths`.
- **A source that maps an accession elsewhere says where.** OMA's `not_found` now names
  the UniProt entry of the protein it chose ("TRYCC03899 (Q4DV43)"), so that the card
  of that entry can be asked.
- **`packet_aspects@4`.** `identifiers.uniref` falls under `identity`'s areas, so
  `identity` now asks UniRef; `@3`, published in 0.8.0, is unchanged.
- **Card schema 0.3.9**, since 0.3.8 is published.

## Unreadable answers are asked again, and retries are recorded (2026-10-01)
uibcdf/sabueso#97.
- **What failed.** In eight full builds of the TcTIM/HsTIM baseline in one day:
  - BindingDB failed three times, each a 200 whose body was not JSON, answered
    normally minutes later;
  - ChEMBL's document endpoint answered HTTP 500 once;
  - OMA answered 502 to about one request in three.
- **A client that reads JSON says so** (`urlopen(..., expect_json=True)`). A 200 whose
  body is empty or not JSON is asked again, like a transient status. A second failure
  reaches the client, which reports an `error`.
  - InterPro is not marked: it answers an empty body when a protein has no residues,
    and that is an answer.
  - Reactome's version endpoint answers plain text, and is the one Reactome request
    not marked.
- **HTTP 500 is retried.** Every Sabueso request is a read, and 500 has passed on the
  next request.
- **Never silent.** Each retry is noted with its source and reason, and the card lists
  them per source and reason (`quality.retries`, schema 0.3.9). An answer that needed a
  retry is distinguishable from one that came at once.


## Validation runs are run from scratch; the archive only records (2026-10-01)
uibcdf/sabueso#100.
- A validation run asks every source again. It never builds from an earlier run's
  answers (`reusing`, `replaying`). It shows what the sources state today and what a new
  Sabueso changed, and it has repeatedly revealed problems in areas a change was not
  meant to touch.
- A run records what the sources answered (`archive.recording()`), in one local archive
  per run. A card lists the answers its build used (`quality.retrievals`), so an
  unexpected value can be traced to the answer it came from. A replay is a diagnostic
  tool after a run, not a way to run.
- `reusing` is for user projects that repeat builds.
- A run's archive is not shared: several sources' terms do not allow redistributing
  their responses.

## Tissues as ontology terms, and isoforms whose exons are unknown (2026-10-01)
uibcdf/sabueso#102.
- **Tissue terms come from GTEx.** gnomAD's pext names GTEx tissues by GTEx's ids, in
  lower case. GTEx states an ontology term for each tissue: UBERON, or EFO for a cell
  line. `gtex=True` records GTEx's statement for the tissues the card's pext names
  (`annotations.tissue_terms`). The views join the two ids by `gtex_tissue_key@1`
  (lower case, other characters as `_`), which compares identifiers of one dataset,
  never names. All 49 pext tissues match one GTEx v10 tissue each.
- **A term never replaces a tissue.** GTEx gives the cerebellum and the cerebellar
  hemisphere one term (UBERON:0002037). Grouping by term would merge two sampled
  tissues, so the views keep each tissue and name its term.
- **Packets do not carry tissue terms yet.** `packet_aspects@4` is published, and a new
  mapping makes packets of the two mappings incomparable. Tissue terms join the
  biological context with `packet_aspects@5`, together with what real packet use asks.
- **Most isoforms without exons have no stated transcript.** On 20 human proteins, 64
  isoforms had no exons. For 62, UniProt states no Ensembl transcript; Ensembl 116 maps
  none of the four checked either. Only APP's isoforms 3 and 7 have transcripts
  gnomAD's release does not annotate (newer than GENCODE 39). Sabueso does not align,
  so the first stay without exons.
- **The view says why, and what follows** (`isoform_exon_usage@2`):
  - an isoform without exons is `no_transcript_stated`, `transcript_not_in_gnomad`
    (with the transcripts) or `transcripts_not_recorded` (a card before 0.3.10). This
    reads UniProt's own cross-references, now recorded
    (`identifiers.ensembl_transcripts`);
  - own bases are counted against the isoforms whose exons are known. When some are
    not, a base counted as own may be shared with one of them: `own_bases_complete`
    and `variable_regions_complete` are false. `@1` did not say so.
- **Not done: exons from Ensembl for the two APP transcripts.** It would bring Ensembl
  in for 2 of 64 isoforms. Proposed when a use needs it.
- **A defect found along the way:** the pext enrichment record counted 0 regions since
  0.8.0, because the field's name was shadowed by the enricher's. The knowledge state
  was right (it counts the card's items); the record is right now.

## Tissue terms join the packets: `packet_aspects@5` (2026-10-01)
uibcdf/sabueso#102, #71.
- `biological_context` also reports GTEx's tissue terms (`annotations.tissue_terms`),
  beside the pext they name. The aspect asks `gtex=True` with `exon_usage=True`.
- The entry of the same day said tissue terms would wait for the next mapping. The
  maintainers asked to proceed with packets, so `@5` is that mapping.
- A packet of `@4` and one of `@5` are not compared (`same_knowledge` is `None`).
- About 10 KB more per human protein (49 tissues).

## A packet's level of detail: an index by reference (2026-10-01)
uibcdf/sabueso#88, #71; shared contract in uibcdf/moli#22.
- **The problem.** A full packet holds every view's output. For the TcTIM/HsTIM pair
  with three bioactivity sources it is 2.1 MB: bioactivities 861 KB, diseases 578 KB,
  HsTIM's population variants 313 KB. A heavily studied target is many times that.
- **The decision (maintainers, 2026-10-01).** A query declares its `detail`. `"full"`,
  the default, is unchanged. `"index"` gives, per aspect and protein, what the cards
  hold, by reference (`packet_index@1`):
  - per field: its count, its sources and the SourceAssertions that state it;
  - per relationship area: its count, its sources and every relationship's id;
  - the views a full packet would hold (`full_views`), which the pinned cards compute.
- **The boundary holds.** Nothing is ranked, selected or summarized beyond counting.
  Every item is read through the card's pin (`packet.item(role, id, store)`).
  Selecting and summarizing stay with MOLI's Context Assembly (uibcdf/moli#22).
  `unknowns`, `conflicts` and `provenance` are whole at either level.
- **Measured.** The pilot pair is 135 KB as an index (−94 %).
- **Formats.** `knowledge_query@2` adds `detail`, and a `@1` query reads as `"full"`.
  `knowledge_packet@3` states its `detail`; `@1` and `@2` are still read. Packets of
  different formats, mappings or levels of detail are not compared.

## Packets: what MOLI agreed on detail, ids and disclosure (2026-10-01)
uibcdf/moli#22 (a MOLI maintainer's answer, 2026-10-01), #88, #71.
- **`index` is accepted** as Context Assembly's first input: an inventory by reference,
  to decide what to read. `full` materializes every view. No second deterministic
  summary in Sabueso: selection, priority and synthesis belong to Context Assembly. A
  new level needs a concrete consumer, and is versioned.
- **What an index must allow, and what Sabueso does for it:**
  - the aspects, knowledge states, rules, sources and pinned references available:
    `areas` and `unknowns`, and `full_rules` (added), the rules the full views apply,
    read from the modules that define them and checked against a full packet;
  - each chosen item resolved against exactly the cited pin: `packet.item` reads that
    state, and a store without it refuses; the latest is never read instead;
  - the detail never changes what was asked, nor turns `not_queried` into
    `not_stated`: a test pins that both levels ask the same options.
- **Ids.** The pin (`snapshot_id`) is what is cited. `content_id` compares a projection
  without retrieval times. Its equality is not the same observation, provenance or an
  irrelevant change, and it never replaces the pin in Evidence, Decisions or Runs.
  Consumers keep Sabueso's reference whole and opaque until uibcdf/moli#3 agrees its
  public form.
- **Model extraction** (point 5): a statement a model extracts from a publication keeps
  the publication as its source, with `acquisition.method: model_extraction`, its tool,
  version and `validated_by`. This is what #92 already records.
- **Disclosure.** An index reveals existence, counts, sources and relationships even
  without values. Authorization and disclosure policy apply before any packet, index or
  item reaches a consumer, and again before a reasoning backend. Sabueso does not
  authorize; that is the platform's (risk recorded).
- **Closing moli#22** waits on a consumer test: a versioned query gets an index, an
  item is read by its pin, Nextia records an Evidence, and the citation survives a new
  acquisition. It also covers an unresolvable pin and an index with unauthorized
  content.

## Explain structural inventory items through exact card states (2026-10-01)
uibcdf/sabueso#91, #104.
- `Deck.explain(card_id)` keeps its membership explanation. The keyword selector
  `structure_ref` explains an experimental structure's inventory item using the same
  options as `structure_inventory`.
- `structure_inventory_explanation@1` records every protein card's pin and the full
  normalized options, including supplied residue maps. Existing coverage, state and
  inventory rules determine the result; the explanation does not classify separately.
- A group exposes all of its members' stored relationships and SourceAssertions, with
  pinned references. An exclusion keeps its classification; unknown states keep their
  reasons. No relationship on the card means `not_on_card`, not scientific absence.
- Support is relationship-level. The pinned card's sequence and length are exposed as
  context with their support and conflicts, without claiming they were the exact inputs
  of an older mapping. This limit remains explicit until mappings record their inputs.
- The view reads stored knowledge, never asks sources, and returns detached records.
  Historical use loads a saved deck pin; missing pins fail instead of reading latest.
- #104 fixes a reader mismatch discovered by this path: generated assertion ids retain
  source names with spaces, such as `RCSB PDB`, but the item-reference parser rejected
  them. Ordinary internal spaces are accepted for assertions; control whitespace and
  reference delimiters remain invalid. Existing ids, hashes, card schemas and the
  store format are unchanged, and snapshot verification still applies.

## Public literature rehearsal and curation acquisition integrity (2026-10-01)
uibcdf/sabueso#92, #105.
- A three-reading review draft and an offline preservation rehearsal use only the
  published abstract of PMID 18562316 and public HsTIM fixtures. The proposal records
  Codex as its preparer; no human validation is claimed. The rehearsal's cards identify
  their curator as an acceptance-test simulation, apart from accepted knowledge.
- UniProt's link to 2VOM, RCSB's primary citation and author numbering, and the canonical
  residue/mapped mutation anchor E104D in the paper at canonical position 105. The
  script verifies these statements instead of assuming equal numbering or identity.
- The mechanical outcomes are one `differs` and two `not_compared`. Existing source
  values and conflicts remain visible; three assertions and two free-text claims are
  retained through rebuilds, with historical support pinned. This is not a claim of
  scientific novelty or a judgment of contradiction.
- #105 was discovered during preparation: `CurationStore` exported any literature
  SourceAssertion, then replayed it as `curation`, even if its acquisition was
  `model_extraction` or `rule_extraction`. Export now uses the same acquisition boundary
  as `literature_view`: curations and legacy curations with metadata only. Human
  validation does not turn an extraction into curation. `KnowledgeStore` preserves
  extraction states unchanged. No stored schema or format changes.
- The acquisition contract of #92 governs new intake. Earlier entries that allowed
  agent-curated readings precede that distinction; an agent-prepared draft is not a
  person's validation. Durable extraction intake/replay remains #92 work.
- The full suite exposed a local-date assumption after midnight UTC (#106). The two
  temporal navigation tests now control the store's UTC clock, derive the day from it
  and exercise an equivalent instant in a negative timezone offset. Revisions advance
  explicitly without a sleep; production UTC semantics are unchanged.

## Located accession annotations start at source access (2026-10-02)
uibcdf/sabueso#92.
- `tools.db.europepmc.get_annotations(article_ids)` asks the Annotations API for
  accession-number annotations of explicit `MED:<pmid>` or `PMC:PMC<id>` articles.
  Requests use bounded batches; raw records retain the returned publication ids,
  annotation links, providers, sections, tags and quote fragments. No pipeline
  release is stated, so the envelope's version is None. The API's documentation
  version is not an extraction-tool version.
- The real public example is P60174 in a figure of PMC12400196. Its original article
  is CC BY 4.0, verified in its full-text XML; the fixture records only the complete
  accession-annotation response and its attribution. The API may return a MED record
  for a PMC request; both identifiers remain source-native.
- `prefix`, `exact` and `postfix` are quote fragments, not a complete sentence or a
  scientific claim. The returned accession tags do not justify grounding a protein
  name. A successful empty annotations response is kept as such, without concluding
  that the article has no accession; a failed request remains a ConnectorError.
- This increment is source access only: existing card enrichment stays bibliographic.
  Incorporating locations into cards requires explicit intake and recorded article
  terms, especially when a PDB mention is related to a protein through stated
  structure identity. Those mappings and own scientific extraction remain #92.
  Card schema 0.3.10 is unchanged.

## Bounded local literature extraction and original attribution (2026-10-04)

Maintainer-approved post-0.12.0 work (#92/#108) starts with the deterministic
`literal_uniprot_mention@1` rule on explicitly identified supplied text fragments.
An explicit UniProt namespace or official entry URL is required; names, bare ids,
isoform suffixes and longer tokens do not establish a canonical entry mention.
Each occurrence retains its exact text, Unicode offsets, locator, input identity
and rule-extraction tool/version/configuration. It is an extraction of a printed
identifier, not a biological claim, human validation or entity merge.

The initial API returns detached assertions, supported relationships and original
Ackredit attribution. It does not change published card schema 0.3.11 or route
extractions through `CurationStore`. Publication metadata and fragment rights stay
unknown rather than inferred. Provider failures preserve scientific results and
explicit attribution gaps. Card intake/replay and broader statement extraction
remain #92; shared project routing stays MOLI #36/#18.

The original-design review #112 maps actual implementation and remaining functions
without converting illustrative future APIs into commitments. Clinical/peptide
scope, persistent consumer acceptance and deferred mirrors retain their owners.

## Explicit literal extraction intake and replay (2026-10-04)

The maintainer authorized continuing the first design-review follow-up (#92/#112).
`Card.add_literature_extraction` intakes the delivered `literal_uniprot_mention@1`
result only for the exact UniProt subject, validating its original occurrence
identity and relationship support before mutation. Existing occurrences keep their
first stored retrieval times; alternative fragments retain support and qualifier
forms. New scientific intake metadata starts unpublished schema 0.3.12; every
published schema/shape remains immutable. Older cards require explicit migration.

`ExtractionStore` is a component-local, versioned JSONL store of exact original
results, independently of cards and human curation. It retains original portable
attribution and unknown fragment terms; a content address detects changed records.
Readers add no credit. Explicit application credits reused references with original
use contexts and producer versions, and separately credits current intake software.
Runtime intake records remain detached from scientific card hashes. Their card pin
is the state at intake, before any subsequent mutation.

Refresh preserves stored scientific support without re-executing the rule. Original
receipts are reused only when supplied through the extraction store; otherwise a
detached stored-support event states that original runtime attribution is missing.
Missing historical assertions/relationships fail explicitly, and changing the
subject never silently transfers an extraction. Unknown-rights fragments cannot
enter a terms-profile card. `CurationStore` remains exclusively human curation.

Article metadata/terms, broader statement rules and validated model extraction remain
#92. This store and runtime format are Sabueso-local; MOLI still owns shared
ProjectRecord/Recorda contracts and Nextia owns project Evidence.

## PDBe-KB aggregate acquisition observation (2026-10-04)

The maintainer authorized extending required traceability (#108) to the two existing
PDBe-KB aggregate clients. Ligand-site and interface-residue queries retain separate
operation/response identities, retries, original archive times, explicit unknown
versions and empty/unavailable/unqueried/failed outcomes without changing scientific
returns, exceptions, mappings or schemas. Group counts measure returned source
records, not validated identities or mapped relationships.

Native group indices, numbering and listed/mapped/interacting structure references
remain PDBe-KB declarations. They establish no additional direct provider access,
identity equivalence or underlying structure version. Verified PDBe-KB description
bibliography is credited independently of missing structure/method/provider citations.
Saved readers remain inert; hosts persist original runtime JSON explicitly. Shared
MOLI persistence/correlation policy and broader source observation remain open.

## AlphaFold DB acquisition observation (2026-10-04)

The maintainer authorized the next required source-observation slice (#108).
AlphaFold DB model-list queries retain original response/archive identities,
per-record model versions, native identifier forms, retries and honest terminal
outcomes, while scientific returns/exceptions, maps and card schema remain fixed.
Missing latest versions remain unknown; historical versions are declarations,
not additional access. Repeated ids retain separate versioned record indices.

Source-declared tools/providers, isoform/fragment ranges and artifact URLs establish
no additional source access, coordinate download, identity equivalence or current
generation execution. Model versions are not experimental revisions or database
releases. The database's recommended three papers receive resource/background
description credit, separately from unreturned model-specific references; Sabueso
alone receives executed-software credit for this query. Original sidecars remain
host-owned; saved readers stay inert. Shared MOLI persistence and consumer acceptance
retain their existing owners.

## 2026-10-04 — Observe InterPro's family-site query without inferring member execution

The existing `site_residues` operation now retains native signature keys and
accession/name/member forms, source-supplied locations, header/fixture release
bases, original decoded/wire/archive identities, retries and reuse/replay (#108).
Counts measure returned signature records, not mapped sites. Empty objects/bodies
and HTTP 204 retain the original absence contract; HTTP 404 stays not-found.
Neither distinguishes an unknown accession from no site annotation. Missing
fixtures, unqueried access, unexpected/partial records and failure remain distinct.

InterPro's resource description has verified complete bibliography. Unreturned
member/signature/site references stay gaps; declared providers and source-provided
positions do not claim direct member access, local alignment or InterProScan
execution. Scientific mappings, identity, schema and original returns/exceptions
remain unchanged. Saved readers remain inert. Applications retain original runtime
sidecars; this local adapter does not establish a shared MOLI persistence contract.

## Explicit bibliography binding with separate fragment rights (2026-10-05)

For #92/#108, query Europe PMC core metadata only for an explicitly supplied native
publication identifier. Bind one complete result to a supplied-fragment publication
only when the source states that identifier. Native PMID/PMCID/DOI declarations,
returned authors/journal/pages/dates and licence literals remain original database
support under `article_metadata_binding@1`, separate from `literal_uniprot_mention@1`.
No abstract/full text is projected, no article URL is followed, and an arbitrary
supplied fragment is not authenticated as article text.

The unpublished 0.3.12 intake manifest adds optional metadata support IDs/rule.
Assertion identities include explicit alias/service context, excluding retrieval time;
alternatives never replace prior metadata or another source's citation fields.
ExtractionStore retains original bindings/access sidecars; refresh preserves support
without a query or rule execution. Saved readers remain inert; composition credits
represented stored article citations without new access. Native incomplete bibliography
and unavailable original credit remain gaps.

Service versions are not article revisions. Licence literals remain unnormalized;
open-access status is not permission, and article terms do not license an arbitrary
supplied fragment. Fragment terms/profile boundaries and raw publication-term archive
retention remain unchanged. Broader extraction, supplied-fragment rights, model/human
validation and the MOLI application-record boundary remain open.

## 2026-10-05 — Exercise application persistence without freezing a shared record

For #108/#112, retain an application-owned example bundle of pinned knowledge,
original ExtractionStore results, operation/result sidecars and portable Ackredit
workflow attribution. Run its producer, reader and reuse in independent processes;
verify file digests, result/item bindings and workflow contextual-use closure before
rendering original references. Fixture reacquisition advances current heads while
historical item pins, native bibliography and original attribution remain intact.
Reading does not acquire knowledge or credit another execution; missing original
sidecars are refused rather than reconstructed from current payloads or versions.

The manifest is provisional local application data, not a platform contract.
Content hashes detect inconsistency, not authenticity or permission. Transactional
multi-file delivery, journaling and ProjectRecord/Recorda reliability remain MOLI
#36/#18; Nextia owns explicit project interpretation/Evidence. The public fragment
is synthetic with unknown rights. Published 0.12.0's compatible pilot and immutable
release receipts remain that release's qualification.

## 2026-10-05 — Explain original oligomer inputs without rewriting scientific rules

For #91, `Card.explain_oligomer()` explains the whole native view with
`oligomer_explanation@1`. It retains source assemblies/methods, actual partner
branches, family-site members, original source versions and current/historical
item pins. All matching selected annotation assertions remain support; alternatives
and conflicts remain context. Relationship-level support does not manufacture
per-qualifier mapping lineage or original execution attribution. Readers are inert
and detached, with no stored schema change or new SourceAssertion.

The published agreement rule compares integer positions without confirming their
numbering. Preserve its actual result, expose the native numbering/sequence data,
and mark unconfirmed agreement partial. A versioned scientific correction with
explicit legacy behavior belongs to #120; equal numbers never establish identity.

## 2026-10-05 — Version interface comparison and preserve explicit legacy selection

For #120, default `interface_site_agreement@2` compares only declared UniProt
interface positions for the exact card subject with family sites on that entry in
1-based indexing. Missing/conflicting context, unlocated contacts, nonpositive
positions and incompatible declarations retain reasons and uncomputed None sets.
Computed empty sets remain lists; partial family scope and missing comparison
inputs are explicit. Equal residue numbers never establish correspondence.

Both `Card.oligomer` and `Card.explain_oligomer` digest keyword-only `agreement_rule`.
Explicit `@1` preserves the original view and `oligomer_explanation@1`, including
historical pins. Default explanation `@2` retains native rule inputs and original
support without new acquisition, mutation or credit. No stored card schema changes.
New full/index packets advertise `@2`; saved payloads are read as originally stored.
`packet_aspects@6` retains its frozen source/area scope: the changed scientific rule
is named in the new facts and index, rather than rewriting an existing packet.

## 2026-10-06 — Observe clinical queries; retrieve reference modules explicitly (#108/#127/#128)

- Keep clinical card SourceAssertions and published schema 0.3.12 frozen. Add a
  separate source-envelope reference query and runtime acquisition context.
- Complete native pagination before classifying absence; refuse malformed answers,
  unrelated NCT ids, conflicting duplicate records and token loops. Unavailable
  fixture answers remain unavailable, including partial saved subsets (#127).
- Preserve native citations, links, update dates and exact occurrences. Registry
  timestamps are not verified per-page versions or publication years. Free citations
  are not parsed for identity, and linked targets are never followed automatically.
- Let explicit Europe PMC queries contribute their own native bibliographic metadata
  to the enclosing workflow. Preserve collective authors as literal names in their
  original order; compact author strings cannot replace a complete native list (#128).
- Retain bibliography gaps, separate resource/registry/pointer roles and inert saved
  readers using the existing public Ackredit minimum. No new provider contract is needed.


## 2026-10-08 — Rebuild HK2 as a current public test system

Use human HK2 (UniProt P52789) alongside TcTIM/HsTIM as a public regression
system. Rebuild cards and notebooks from qualified native responses using the
current API, rather than promoting historical card exports to expected knowledge.
The initial integrated baseline uses the existing unchanged UniProt fixture;
additional provider responses require their own qualification and rights.
Historical artifacts remain a temporary local backup and unverified query/case
reference, not a maintained parallel scientific baseline. The misleading old
PTGS2 filename does not create a PTGS2 test system. See
[HK2_TEST_SYSTEM.md](HK2_TEST_SYSTEM.md) and
[the final historical review](archive/local_work_2026-07/followup_35_final_review_and_hk2.md).

## 2026-10-09 — Declare shared-source terms ownership (#136)

Use one canonical resource for each scientific source name in the packaged terms
export. Resource order never decides ownership. A resource sharing that source
declares `terms.shared_with` and repeats the owner's complete policy record;
validation refuses undeclared duplicate owners, mismatched records, missing or
foreign-name owners, chains and cycles. Compare all policy fields, including
retention, depositor restrictions and review dates, so a duplicate cannot hide a
different restriction or claim a fresher review.

UniProtKB owns the `UniProt` terms and UniRef declares that ownership. Both use
provider-level UniProt Consortium attribution, with the owner's original recorded
review date and unchanged CC-BY-4.0 licence/statement. This corrects attribution
and registry ownership; it is not a new source licence review. Keep SourceAssertion
names, biological identity, quantity/card schemas and original saved reports fixed.

## 2026-10-09 — Accept the quality completion work plan (#112)

The maintainer accepted the bounded work packages in the
[quality completion proposal](pending_proposals/design_implementation_review.md#quality-completion-proposal-2026-10-09-112).
Continue real consumer validation before extending the exercised inspection,
pinned explanations and source-operation/bibliography coverage. Follow with a
rights-qualified literature statement, one clinical/query/terms slice and measured
workload/failure behavior. These refine the existing roadmap; they do not authorize
a new architecture, provider-count milestone or release publication.

Keep engineering execution, installed-artifact qualification and human scientific
acceptance separate. A source-supported result is useful only with inspectable
identity, scope, support, quantities, revisions, rights and explicit gaps. Private
consumer notebooks and results stay private and read-only. Project Evidence and
Discovery remain with Nextia, whose design pause does not block standalone Sabueso
quality work. Record concrete defects in their owning issues and correct observed
contracts with public regressions.

## 2026-10-10 — Observe gnomAD operation scope and unqueried gene prerequisites (#108/#141)

Observe the four built-in variant/transcript/consequence/pext routes without
altering normal supplied-gene scientific mapping or pins. Preserve actual GraphQL
queries, native identities and transcript versions; requested dataset/genome and
client GTEx labels are separate from unknown native release. Failed later batches
retain completed scope but return no partial science. Missing local files are
unavailable. Reuse the existing prerequisite gate for absent Ensembl gene identity:
stop before client construction and record unqueried scope, not source absence.
Credit the existing GraphQL resource without inventing publications. Source/CI,
installed-artifact and human/consumer acceptance remain separate. See
[scope and qualification](pending_proposals/gnomad_observation.md).


## 2026-10-10 — Open Targets missing upstream gene scope (#142)

Use the existing `RequestPrerequisiteMissing` gate for absent upstream Ensembl gene
identity. Return `not_queried` before constructing or calling a source client,
retain requested options, and report unknown counts with the blocking input.
Do not change native target-to-protein binding gates, valid-gene scientific payloads
or historical saved cards. An explicit refresh may record the corrected outcome
while the exact old pin remains readable. Keep legacy `NothingToAsk` compatibility
in the generic runner and audit the remaining six source-local gates under #143;
this bounded correction does not qualify those routes or live provider behavior.


## 2026-10-10 — Six source-local prerequisite gates (#143)

Classify absent upstream Ensembl protein, NCBI Gene, PDB, usable MedGen concept
identity or a queryable named disease as unqueried in the six built-in dependent
enrichers. MONDO needs a supported identifier or a MedGen UID; a text label,
unsupported namespace, placeholder or unresolved concept cannot be queried.
Use the existing exception before constructing clients; retain requested options
and unknown knowledge counts. Preserve actual queried empty/missing/error outcomes,
organism coverage, source-native mapping and the generic legacy exception contract.
Explicit refresh records the correction while original SourceAssertions and both
pins remain available; saved reading never reclassifies historical cards. Keep
this bounded integrity correction separate from adding acquisition instrumentation
to SKEMPI/SAbDab and from derived comparative operation/bibliography work (#108).
See [scope and qualification](archive/source_prerequisites.md).


## 2026-10-13 — Version disease identity coverage by identifier (#144)

Keep grouping @1/@2 and their explanations explicit and unchanged. Default to
grouping/explanation @3 with `disease_identity_coverage@1`: exact completed
identifier diagnostics differ from blocked/unavailable requests and unknown
historical scope. Source-wide counts or another identifier's answer never prove
coverage. The MedGen acquisition route needs stored UIDs before MONDO can be
asked; this prerequisite cannot erase a direct source-stated MONDO equivalence.
Preserve positive stored paths, conflicts, original SourceAssertions and pins.
Coverage is derived metadata, never new SourceAssertions or Evidence.

Packets use a new `packet_aspects@7` mapping for the corrected disease view and
retain its paths/coverage. Stored @6 payloads stay exact; full/index terms support
both mappings, reconstructing the historical @2 view for @6 index scope. Neither
card schemas nor shared query/packet formats change. Public source qualification,
installed-artifact delivery and consumer-owned acceptance remain separate.
See [scope and qualification](archive/disease_identity_coverage.md).

## 2026-10-13 — Observe comparative view execution in explicit contexts (#108)

Preserve the existing scientific algorithms and their ordinary dictionaries. Only
an explicit `sabueso.attribution()` context observes the three ordinary sequence,
variant and isoform views, collecting `sabueso.comparative_operation@1` separately
from packet/source/literature events. Plain calls and pinned explanations stay
inert; saved reading never invents earlier execution.

Declare `comparative_input_scope@1` for selected input fields and all stored
isoform tissue-specificity assertions actually consulted by the engine. Keep
scientific support gaps, underlying bibliography gaps, original source labels and
unverified database releases distinct. Repeated executions retain reused input
credit and distinct execution identities. Provider failure preserves completed
science; scientific exceptions propagate with a failed host record and no
completed credit. Missing/changed pins refuse attribution.

Share one operation-independent source-record declaration with packet composition;
otherwise a mixed workflow registers conflicting notes for the same resource id.
The actual operation stays in each use context. Original saved sidecars retain
their metadata and source identity remains unchanged.

Use the existing public Ackredit capture API and existing offline descriptions.
No source query, auto-discovery or shared Recorda/ProjectRecord contract is added.
See [scope and qualification](pending_proposals/comparative_operations.md).

## 2026-10-13 — Batch locally checked code and recover deferred CI (#112)

The maintainer approved intermediate `[skip ci]` direct pushes after applicable
local checks, including tested code. Record the head, tested and untested scope,
owner issue and recovery route. Finish the block with exact-head CI and governance
through an unskipped push or explicitly authorized manual runs. Local test success
and deferred development publication are not remote qualification. Required PR
checks and immediate security/dependency/packaging/migration/integration gates
remain mandatory, as do release and installed-artifact gates.

Enable manual governance execution and include default-branch coverage publication
in manual CI, so the recovery route covers the same applicable jobs as a push.
Inspect all job conclusions and full receptor captures; an overall green run with
skipped applicable jobs is insufficient. Keep canonical MOLI guidance unchanged.
See [local policy](TESTS.md#recovering-deferred-ci) and the
[current deferred block](pending_proposals/deferred_ci.md).

## 2026-10-13 — Persist comparative results and original workflow credit (#108/#112)

Version the public comparison example as `@3`, retaining ordinary views alongside
explanations, original execution/source records and enclosing workflow attribution.
Bind sidecars to reports and exact input pins; validate the stored support/credit
and export original bibliography without rerunning science or loading the backend.
Reacquisition keeps earlier files and distinct execution identities. An unstated
fixture annotation remains partial support without resource credit.

Accept original `@1`/`@2` and keep their rules and execution gaps; never reconstruct
past records from today's runtime. Preserve their generation during reacquisition.
Scientific algorithms, SourceAssertions, card schemas and fixtures remain unchanged.
This is component-local example persistence, not shared ProjectRecord/Recorda or
Nextia Evidence. Complete bibliography and consumer acceptance remain separate.
See [scope and checks](pending_proposals/comparative_journey_attribution.md).

## 2026-10-13 — Scope verified resource and upstream pext references (#108/#112)

Curate three verified offline references for gnomAD/GTEx resources and pext
methodology. Keep collective bylines and complete publication coordinates;
describe online/issue years and the papers' original dataset scopes explicitly.
Preserve existing API/portal credit. Only completed pext access or valid stored
gnomAD pext input selects `method_description` under `pext_reference_scope@1`.
This never claims upstream method execution, native method/data revision or
entry-study membership. Missing/failed access and unsupported inputs receive no
completed method credit. Specific publications and revisions remain gaps.

Store original metadata and scope with each execution; readers validate and render
those records without today's catalogue or fresh credit. Older records lacking
method fields retain their references and gaps. No SourceAssertions, Evidence,
scientific algorithms, card schemas or provider query are added. Shared MOLI
recording, complete bibliography and consumer usefulness remain separate.
See [verified sources and acceptance](pending_proposals/comparative_bibliography.md).


## 2026-10-13 — Retain complete comparative input scope once per host operation

Use `sabueso.comparative_operation@2` and `comparative_input_scope_reference@1`
for exact execution/field/hash links from bibliographic uses to the host's retained
input scope. Full-scope duplication per supported assertion made serialization
quadratic in the public receiving regression. Preserve all scientific values,
assertions, individual use context and historical `@1` records; require the host
sidecar for complete detached-credit scope validation. This is component-local
recording, not a MOLI wire schema, SourceAssertion or Evidence (#108/#112).

## Located review drafts preserve the acquisition boundary (2026-10-14)

uibcdf/sabueso#92, #105, #132, #112.

- Initial example `@1` at `f08bdad` used human-curation APIs for two agent-prepared
  structural readings. Pending scientist review and an explicit agent name did
  not satisfy the 2026-10-01 acquisition decision. That source is unqualified;
  its CI was cancelled and its original local bundles remain diagnostic history.
- Corrected example `@2` preserves unchanged licensed native text, explicit subject
  support, the original baseline card pin and proposed readings in a separate
  sidecar. It creates no literature SourceAssertions or curation records, refuses
  imported curations and rejects the unqualified `@1` route.
- This applies the existing contract, not a new schema or agent policy. A name's
  validation cannot establish human review. Actual extraction must retain a
  declared tool/version and acquisition method; accepted future intake remains
  #92 work. The old core/argument docstrings are aligned with the existing decision.
- The structural article's parasite results cannot become human experiments or
  supply protocols for the stored ChEMBL assays. The native parameter review found
  incomplete conditions; source-specific protocol review remains pending.

## 2026-10-21 — Share the first structural exploration result (#148)

Use the existing single-protein structural inventory, knowledge-state scope and
pinned inventory explanation over the verified Card capture. Human
`view("structures", options=None)` and technical `select("structures", fields=None,
options=None)` share that materialized result; no second scientific inference or
source acquisition is introduced. Human scientific cells and projected machine
pages retain original rules, conflicts, exclusions, unknowns and units. This is
a bounded slice B continuation, not acceptance of all profiles or saved sessions.
See [the scope and qualification](pending_proposals/card_structures_exploration.md).

## 2026-10-22 — Captured contextual navigation (#148)

Deliver `CardItem.related()` and exact-result `CardView.follow(item_ref)` over
retained source records, endpoint/glossary references and explicitly supplied
captures. Preserve source selections and navigation origins; switch to each
destination's own profile without recapture or acquisition. Keep repeated inputs,
distinct revisions, missing identity basis and ambiguity explicit. Only exact
references and retained source-supported `same_as` paths admit destinations under
`retained_context_links@1`; related source facts never become project Evidence or
new SourceAssertions. Context-only destinations have no focal Card or explorer.
Independent focal selection bindings and focal-aware structural caches prevent
cross-Card result leakage. See the [scope](pending_proposals/card_context_navigation.md).
Saved reading, broader machine conformance and researcher acceptance remain open;
0.15.0 consolidation remains paused.

## 2026-10-22 — First portable literal/field exploration (#148)

Deliver one `sabueso.card_exploration@1` bundle and `read_exploration` reader for
supported literal/field views, original disease hierarchy/context navigation and
literal machine selections. Preserve captures, full underlying results, typed
quantity/source bindings, exact selections and navigation origins; validate
independently before atomic publication and inert reading. Report integrity,
source bindings, recorded navigation decisions and unverified scopes separately.
New interpretation requires `start_new`; missing optional operations are `not_saved`.
Required closure and unavailable historical verifiers fail explicitly. Derived
structure/coverage persistence remains pending rather than being admitted as
unverified scientific data. See the [scope](pending_proposals/card_saved_exploration.md).
No Card schema, scientific rule, source intake or shared MOLI contract changes;
0.15.0 consolidation remains paused.


## 2026-10-24 — Admit original canonical coordinates before ligand overlap (#163)

Use `ligand_site_coordinate_scope@1` before `annotated_site_overlap@3`: require
matching focal identity/sequence/support and exact source-bound canonical axes.
Retain all original annotations and contacts with explicit uncomputed reasons;
never turn an incomparable input into a negative result. Partial positives and
unstated revisions stay explicit. No alignment, identity merge or atom projection
is performed. Packet mapping @11 freezes @10's exact original native reader;
older readers and oligomer agreement keep their own interpretation. No stored
Card schema change occurs. See the
[scope and qualification](pending_bugs/ligand_overlap_coordinate_scope.md).


## 2026-10-26 — Present native ligand-site comparisons before extending saved science (#148)

Add a protein-specific comparison question over one captured native result, using
its existing scope/classification/explanation rules and exact original inputs.
Expose source, annotation, contact and explicitly separate source-declared
component/instance/assembly contexts under `ligand_site_context_links@1`; no
aggregate/physical-instance correspondence is inferred. Keep unsupported comparison
persistence and specialized machine selection explicit until their historical
binding and shared adapter are implemented. Existing saved readers stay original;
all these remaining capabilities still precede 0.15.0. See the
[bounded route](pending_proposals/card_ligand_site_comparisons.md).


## 2026-10-26 — Share ligand-site comparison selection between humans and agents (#148)

Move the comparison cache to the captured access context, preserving one native
calculation, original explanations, source bindings and exact result/item identity
in either human-first or agent-first use. Add `ligand_site_access_selection@1` as
an explicit display policy with declared textual columns, strict equality, exact
membership, deterministic ordering and inspectable exclusions. Default compact
columns retain the native classification code. Mandatory comparison scope and
source membership accompany every inline value, even with zero projected fields;
oversized values and interpretation/support closure are deferred atomically.
Do not extend the frozen saved @1/@2 formats or admit unverified comparison saves.
The next historical verifier must have explicit format/capability dispatch and
preserve genuine older bundles. See the [selector continuation](pending_proposals/card_ligand_site_agent_selection.md).


## 2026-10-26 — Factor repeated comparison source paths in agent pages (#148)

Public measurements show duplicate per-source Card paths dominate the initial
comparison pages. Deliver `ligand_site_support_membership@1` with every original
source ID/state and one full `source_store_location` for the exact focal capture.
Present members append `Record(id)`; missing membership never acquires a destination.
Keep original per-statement locations at `support_location`, preserve complete
mandatory interpretation and atomic value/support deferral, and change neither
native science, scientific result/item identity, display policy nor saved @1/@2.
Qualify both default and small-page journeys before freezing saved comparison
reading. The observed byte improvement is scoped to public examples, not a token
or whole-workflow performance guarantee. See the [delivery continuation](pending_proposals/card_ligand_site_agent_selection.md#measured-source-path-delivery-continuation).


## 2026-10-26 — Preserve original comparison science through saved exploration @3 (#148)

Add explicit `sabueso.card_exploration@3` with `site_exploration_binding@1`, retaining
original @1/@2 dispatch and meanings. Freeze canonical admission, overlap @3,
source support, explanation and contextual-navigation predicates over sealed
captures; expected records verify original output and never replace it as new
knowledge. Bind human display and exact `ligand_site_access_selection@1` requests,
full original support and actual related-operation origins. Preserve missing,
partial, foreign, empty and non-applicable states; opening never uses current
science, clients, latest store pins or new credit. Consistency is not source truth.

Saving prepares finite original support once. Generated automatic views must not
become new implicit exploration on the next save; explicit subsequent exploration
remains recorded. Keep internal comparison-construction views out of that trail.
A missing comparison destination carries its actual link rule rather than a
generic rule. See [original comparison reading](pending_proposals/card_saved_ligand_site_comparisons.md).


## 2026-10-28 — Exact structural explanation scope (#168)

- New `structure_inventory_explanation@2` records one exact effective relationship
  id, or reports a PDB-only request as ambiguous with every original candidate.
  Group support follows exact original row/state membership, never a reference-only
  cross product. Fragment exclusions are individually bound to their relationships.
- Preserve inventory @1 classifications and the structural transport adapter @1:
  columns, quantities and typed relationship support are unchanged. The new
  captured `context.explanation_rule` explicitly selects @2 and participates in
  result identity. Existing exploration formats carry that named policy; unknown
  versions fail. A context without this selector retains frozen original @1 checks.
  Current science/Card constructors/source clients are never used to reinterpret a
  saved result. No Card schema, migration or shared contract changes.
- `Deck.explain` adds an exact `relationship_id` selector with ArgDigest and early
  backend guards. Unretained/wrong-scope ids never select another record.
- Repeated machine saves reuse the exact selection object's original transport
  root (#167), without deleting scientific history/support. Local and hosted
  qualification remain source-bound and separate from researcher/release acceptance.


## 2026-10-28 — Experimental coordinate admission (#170)

Declaration admission and coordinate comparability are separate. New read-time
experimental_structure_coordinates@1 requires original canonical support and
source-declared experimental axes, checks the retained projection and preserves
unknown scope without inferring correspondence or equal revisions. State/inventory
@3, explanation @4 and packet @14 name the new meaning. Original @13 packet and
@1/@2/@3 saved-reader families remain frozen. Coverage ratios retain their recorded normalized
basis; they do not prove current reference completeness. No stored Card schema
changes or source assertions are introduced. See the
[owning analysis](pending_bugs/experimental_structure_coordinates.md) for exact
admission boundaries and current qualification status.


The downstream scientific dossier adopts example format @3 and review criteria @2
for coordinate admission. The former literal-qualifier equality check cannot
validate a deliberately uncomputed projection. New reading checks the complete
projection using frozen predicates; @1/@2 reports retain their original semantics,
without importing the new coordinate interpretation. This consumer correction and
its failed initial source are recorded in #170; schema and shared contracts are
unchanged.


## 2026-10-29 — Visible workload ceilings with an explicit override (#171)

The maintainer requires deliberate large requests to remain possible. A default
workload ceiling must never silently truncate, sample or change a scientific
request. Check compact request size before expansion; when the ceiling is
exceeded, refuse with the requested size, applicable budget and documented public
override route. Provide an explicit per-request option to raise or disable the
applicable default ceiling, available equally to human and agent callers without
interactive confirmation. Keep the complete request and effective workload policy
in its execution record. Prefer compact or incremental processing where feasible;
an override does not promise unlimited machine resources.

Only resource-budget enforcement is overridden. Argument validity, supported
scientific scope, identity and coordinate/reference admission remain mandatory;
an out-of-reference position does not become valid by opting into more work.
The public override must not require disabling argument digestion. Preserve frozen
historical scientific readers and exact saved requests; a new live resource policy
must not reinterpret an old result. The subsequent
[receiving implementation](pending_bugs/region_request_expansion.md) chooses public
`region_budget=100_000`, with explicit `None` to disable the ceiling; broader
qualification is recorded in [#171](https://github.com/uibcdf/sabueso/issues/171).
This clarification supersedes any reading of the earlier issue design notes that
would prohibit an explicit caller-selected removal of the default ceiling.


## 2026-10-29 — Bind fixed original active-site selections (#172)

Freeze `source_active_site_selection@1` over the original `residue_annotations@1`
fields/support/axis/revision predicate for independent dossier and comparison
receiving. The recorded positions must equal its ascending unique integer
selection; sequence axes, numbering and no-cross-protein-correspondence
declarations in both examples must retain their original scope. Rehashed regional outputs and internally coherent composition inputs cannot
substitute another question for the declared complete source-active-site selector.

This corrects validation of existing definitions, not their scientific meaning:
retain dossier formats @1/@2/@3, criteria @1/@2 and comparison formats @1/@2.
No new format/schema or changed science rule is required. Verification never
inserts a new binding into an old artifact, replaces its outputs, reconstructs an
unobserved invocation or calls current scientific readers. Source inputs and
producer labels stay original; missing/unsupported selection stays unknown for
coverage. Future selector semantics need a new named version. See the
[owning correction](pending_bugs/dossier_active_site_selection.md) and #172.

## 2026-10-29 — Present original regional chains without duplicating machine output (#148)

Add optional focused `CardView.regional_reading` and readable text/Jupyter detail
under `structure_region_reading@1`. Present existing native complete-chain values,
counts of original missing-position lists, coordinate/revision basis and exact
numbering/parent/source locations. No new scientific predicate, SourceAssertion,
identity join or current reconstruction of historical coordinates is introduced.
A historical missing admission basis stays explicit alongside its original values.

Keep this current delivery outside immutable scientific wires and stored formats.
Compact agents already address the same original fields through bounded reads;
do not enlarge their frames with an unsolicited duplicate summary. Lookup handles
can differ across reader sessions while original result/relationship/value bindings
stay fixed. Full values and every chain remain inspectable beyond bounded previews.

Assembly composition is insufficient for chain/contact-to-assembly correspondence.
Track the missing original generation/operation scope and named native reconciliation
in #173 before claiming that capability. Continue the complete broad profile and
researcher/workload acceptance; 0.15.0 consolidation remains paused. See the
[regional reading contract](pending_proposals/card_regional_reading.md).


## 2026-11-03 — Opt in to original nonpolymer keys before adapter adoption (#173)

Use explicit `rcsb_assembly_generation@5` / `native_entry_component_key@2` for
source-bound native nonpolymer instance keys. Require coherent stated entry,
entity and record identity; retain incomplete context and every conflicting or
duplicate original without selecting a winner. Native keys, author labels,
chemical codes and physical copies have distinct meanings. No Card schema or
source acquisition change is needed for this native slice.

Keep default @4 and the existing human/compact/saved adapters on their original
interpretation until independent original @5 verification is implemented and
qualified. This makes the new basis inspectable through an explicit native call
without changing what existing saved science means. Source-bound tests/CI and
researcher acceptance remain separate. See [the contract](pending_proposals/assembly_nonpolymer_binding.md).

This native step uses the existing maintainer-approved tested-code batching route
for an intermediate `[skip ci]` push. Record exact head/scope and recover the
accumulated native/original-reader/adapter block through unskipped exact-source
CI/governance before adoption or completed-code qualification, or recover the
native checkpoint earlier if the reader is deferred. No source/schema/dependency/
packaging/migration or shared integration gate is waived; prior source-capture
CI retains its own active receiving. See [the ledger](pending_proposals/deferred_ci.md).


## 2026-11-06 — Shared saved-value candidate (#167)

Use a separately versioned exact JSON representation for large repeated saved
view state, with original formats/verifiers@1–@12 left unchanged. Preserve source
and scientific identities, all occurrences, units, complete access and original
navigation. Reuse frozen header predicates through their bounded navigation-marker
projection and run complete original per-view predicates afterwards. Add an
explicit overridable logical-work budget; keep existing physical transport and
single-component bounds. This is the implementation choice for the
[shared-state candidate](pending_proposals/shared_view_state_persistence.md), not
scientific, researcher or release acceptance. Its full 64-item workload now
passes the bounded local save/read/resave control; wider compatibility and
hosted qualification remain separate requirements.


## 2026-11-08 — Independent SDK230 variant/isoform saved reading

Owners: #148/#102/#138/#112. New logical exploration @29 / physical shared @30
keeps original scoped native @2/@3 tissue interpretations, exact typed cutoffs,
source memberships and actual originating view instances. Frozen predicates
calculate private expectations from captured inputs; successful receiving returns
the original wire rather than recomputed knowledge. Mutable Card/native/LIVE
helpers, scientific digesters and clients are forbidden during original receiving.
Generated producer labels are supplied only at declared rule construction paths;
source-owned labels and JSON are never recursively rewritten.

The genuine SDK230 capsule predates this reader and remains immutable. Human
viewing does not invent an executed agent request, and a native cache entry does
not invent a human question. Finite saved access compares canonical typed options,
including integer versus float cutoffs. Literal saving may retain already observed
variant views; an unvisited variant profile remains unavailable in older formats.
Card schema, scientific defaults, SourceAssertions and earlier saved meanings stay
fixed. Qualification is in progress; CHECKPOINT owns results and remaining gates.


## 2026-11-09 — Project retained sequence changes without a new mapping

B6 natural-variant/mutagenesis access uses a separately named LIVE projection of
retained Card annotation occurrences. It reuses immutable annotation item support
and structural-request admission instead of recalculating biological science or
adding genomic correspondence. Several exact native statements can support one
normalized Card value; projection never asserts unique feature correspondence.
Original alternatives stay together, deletion flags retain false/unknown, and
mandatory interpretation travels atomically with compact values. Human and agent
access share result and occurrence identities. New original saving waits for a
clean producer original before independent predicates; previous saved meanings
stay fixed. Scientific, researcher and actual-consumer acceptance remain separate.
Owner: #148/#112; see the sequence-change profile and current CHECKPOINT.


## 2026-11-09 — Scope sequence-change request continuity to its LIVE producer

Clean SDK233 calibration and an unchanged-source synthetic reproduction show that
source destinations and blocked structural context lose the initiating sequence
question property while retaining correct back links. Inherit the actual LIVE
sequence_changes request for those source/literal steps; preserve a newly executed
structural question's own request. Do not change older generic annotation or saved
request semantics. Freeze and verify the corrected clean producer before building
independent sequence-change receiving. Failed calibration remains diagnostic and
no completed original is overwritten. Owner: #148/#112.
