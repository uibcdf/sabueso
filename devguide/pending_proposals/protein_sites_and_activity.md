# From a protein to sites, ligands and reported effects

Development priority for [the property API](https://git.uibcdf.org/MolI/sabueso/issues/23)
and the [source review](https://git.uibcdf.org/MolI/sabueso/issues/10).
Start from a single protein, a Deck or a molecular system. A researcher should
be able to follow a reported change or a ligand to the site, reaction, assay
and source that support each statement. Keep all unlinked observations visible.

## Available now

Use [ligand profiles](../../docs/content/user/bioactivities.md#read-one-profile-per-ligand)
for a single reading of sites, direct assays, entry measurements, roles
and reviewed effects per ligand. The [TcTIM example](../CHECKPOINT.md#brenda-compound-identities)
initially keeps BRENDA 80996 separate despite agreement on name and
publication. Its explicit structure link allows the user to join it to
BTS. Three other compounds have multiple structure links and retain their
separate roles. Keep requiring an explicit chemical assertion for the
provider's exact compound record.

The [profile table](../../docs/content/user/bioactivities.md#filter-the-ligand-profile-table)
now selects observations by chemical reference, endpoint, category,
construct, composition and site availability. A site is an independent
description of the ligand. Use the profile index to inspect the
individual contacts and any reviewed statement about a specific effect.

The [entry measurement reader](../CHECKPOINT.md#tctim-entry-measurements)
connects a provider-attributed RCSB annotation to the independent contacts
of the deposited component. It can answer this narrower question before
requesting a ligand Deck. The direct target assays and any claim assigning
an effect to one site still require independent support.

[Binding sites](../../docs/content/user/bioactivities.md#read-binding-sites-by-source)
now combine captured observations while preserving each source's grouping.
The [site inventory](../../docs/content/user/bioactivities.md#filter-the-site-table)
adds active and family sites alongside the binding observations. The
[site walkthrough](../../examples/user_journeys/README.md#from-a-tctim-site-to-a-tested-ligand)
checks the two original BTS definitions, the exact ligand records and
their separate assay roles across reopening.
Defer a BindingSiteTile until an independently addressable record needs a
separate lifecycle. [Mutation readings](../../docs/content/user/bioactivities.md#read-the-context-of-reported-mutations)
index literal topics and preserve complete SKEMPI comparisons.
[Site mutations](../CHECKPOINT.md#protein-changes-and-reported-sites)
identify positions shared by changes and binding, active or family sites.
The [mutation table](../../docs/content/user/bioactivities.md#filter-the-mutation-table)
filters the captured changes by either positional overlap or topic, or
by both. Use the detailed feature for each ligand and site assignment.
Keep the effect description on its complete feature and each assay on its
tested ligand. The [human TIM control](../CHECKPOINT.md#verified-catalytic-comparison-in-human-tim)
reopens a published comparison of recombinant specific activities.
[Versioned ClinVar alleles](../SOURCE_ACCESS.md#versioned-clinvar-alleles)
can supply an independent correspondence to UniProt. An unlinked pair
of SABIO-RK entries still supplies no explicit comparison.

[The property census](../../docs/content/user/bioactivities.md#ask-for-one-property-or-several)
exposes individual effect readings and the complete report across Card,
Deck, native selections and [direct queries](../../docs/content/user/direct_properties.md#ask-for-reported-effects-by-accession).
Use the same property names as shortcuts under `proteins`.

The [enzyme activity table](../../docs/content/user/bioactivities.md#filter-enzyme-activity-records)
now selects statements and experiments by category. Verify coverage in
the detailed reading and keep the [original conditions](../CHECKPOINT.md#enzyme-activity-statements-and-experiments)
with each construct. Additional structured claims require their own
source support. Automatic interpretation of prose remains deferred
under [#15](https://git.uibcdf.org/MolI/sabueso/issues/15).

The [SIGNOR reading](../../docs/content/user/bioactivities.md#who-regulates-the-activity-of-this-protein)
adds a structured link from a regulator to the exact protein target.
The native relation keeps its direction, mechanism, context and
publication pointer. Only explicit incoming increases and decreases
of activity in the matching taxon reach the activity table.
The declarations leave physical binding, site placement and changes in
catalytic constants open. TcTIM lies outside the supported query taxa.

The [ligand report](../CHECKPOINT.md#tctim-ligands-and-activity)
delivers the first site inventory and source-stated ChEMBL actions.
Individual compound forms retain their assays, limits and publications.
The [measurement table](../CHECKPOINT.md#ligand-measurements-across-protein-copies)
filters those records by endpoint, site support and verified native copies
while keeping each source measurement once across selected proteins.
The [ligand Deck preview](../CHECKPOINT.md#selective-ligand-deck-planning)
identifies the records needed for unresolved comparisons by endpoint
and tested form before an explicit chemical lookup.
[Incremental acquisition](../../docs/content/user/bioactivities.md#enrich-an-existing-ligand-deck)
updates the corresponding molecular Cards in a new Deck and preserves
each attempted supplement across reopening.
The [offline TcTIM export](../../examples/user_journeys/README.md#tctim-ligand-report)
keeps each tested ligand's identity and site status separate across both readings.
[Ligand effects](../../docs/content/user/bioactivities.md#what-was-measured-for-a-reported-inhibitor-or-activator)
pair each explicit role with its own assay or participant constants and
display independently supported sites at ligand scope. The TcTIM control
checks exact reopening and reconstruction from captured responses.
[Site effects](../CHECKPOINT.md#deposited-sites-and-primary-publications)
identify the primary paper per deposited occurrence. A curated passage
can link a reported effect to the site. The [record selectors](../../docs/content/user/bioactivities.md#link-a-passage-to-a-measurement-or-change)
also admit a secondary paper cited for an exact direct measurement or
UniProt change. They require a located human reading and recheck the
support after reopening. A paper outside these citation paths still
needs independent support. Automated interpretation remains deferred.

The [ligand source review](ligand_source_review.md) compares live
BindingDB, ChEMBL and PubChem records. [BRENDA roles](../../docs/content/user/bioactivities.md#which-inhibitors-or-activators-does-brenda-report)
are now available as `enzyme_modulators` for an exact accession.
Use [ROAD sites](../../docs/content/user/bioactivities.md#which-ligand-instances-and-residues-does-road-report)
for source-defined residue sets on each ligand instance. The 1SUX control
checks differences against PDBe and [Q-BioLiP](../../docs/content/user/bioactivities.md#which-assembly-sites-does-q-biolip-report).
Use `q_biolip_sites` for reported assembly sites and the source reader
for unassigned interactions. [SABIO-RK kinetics](../SOURCE_ACCESS.md#sabio-rk-kinetic-laws)
are available as `enzyme_kinetics` at construct scope. The
[participant profiles](../../docs/content/user/bioactivities.md#identify-the-participant-behind-a-kinetic-constant)
retain constants at occurrence scope and let users request chemical
support separately. The optional
[Rhea reader](../SOURCE_ACCESS.md#rhea-reactions) returns `reaction_participants`
with support from the protein annotation and the exact reaction.
[`reaction_ligand_links`](../SOURCE_ACCESS.md#reaction-participants-and-ligands)
now compares each occurrence with independently supported sites and
direct assays. Keep predicted pockets outside the inventory of reported ligands.

The [public example](../../docs/content/user/sites_and_interfaces.md#which-sites-ligands-and-changes-are-reported-for-a-protein)
reads `annotated_binding_sites`, `annotated_active_sites`, `sequence_changes`
and `catalytic_activity` together. Use `output="both"` and item-level citations.
The three positional getters also locate residues per verified native copy.
`card.ligand_sites()` reads PDBe-KB observations after explicit enrichment.
It keeps source numbering, annotated overlap and instance-specific context.
A bare getter never initiates a search across linked ligands or experiments.

## Implementation order

1. **Site inventory.** Bring annotated binding and active residues, family sites
   and PDBe-KB ligand records into a common read-only view. Keep the kinds
   separate. Include source, assertion ID, scope, role, exact positions or
   uncertainty, canonical sequence version, verified native copies and ligand
   identifiers when supplied. Preserve a generic substrate, a ChEBI compound,
   a CCD component and a particular bound instance as distinct descriptions.
   Group residues into one site only when the source supplies the grouping.
   Preserve repeated ligands at distinct sites and multi-chain contacts.
   Evaluate a site Tile only for independently identifiable records.
2. **Changes and reported consequences.** Reuse the sequence-change reader.
   Retain the original and replacement residues, combinatorial changes,
   natural versus experimental origin, species, construct, isoform and source
   text. Keep phenotype, binding, stability, oligomerization, expression and
   catalytic effects separate. Only an explicit source link can assign a
   consequence to a change. Retain conflicting, conditional and null effects.
3. **Enzymatic activity.** Link by a supported reaction, target, construct,
   ligand and assay, preserving the source's endpoint, direction, comparator,
   substrate, conditions, units, references and uncertainty. Review the
   existing UniProt reaction and regulation records and ChEMBL and BindingDB
   assay readers before adding sources. Preserve measurements separately
   from interpretations. A binding constant, physical contact, assay hit,
   site overlap or disease label alone cannot establish altered catalysis.
   Keep a record with inadequate context as unresolved.
4. **Delivery and replay.** Add validated properties to the census only
   after defining their scope. Keep source expansion explicit. Return
   values, citations or both, in the selected molecule order. Preserve
   annotations when coordinates are missing. Reopen the reading and replay
   with networking blocked. Distinguish unqueried, failed, unstated, explicit
   no effect, partial and conflicting results. Report coverage per source.

## Acceptance controls

- P52270 and 1TCD. UniProt distinguishes substrate positions 12 and 14
  from catalytic His96 and Glu168. Both copies map separately. The retained
  PDBe-KB response includes six ligand references. BTS has positions 71,
  75 and 102. Sulfate includes 14. Neither observation establishes an
  enzymatic effect or presence in 1TCD. UniProt has no sequence changes
  in this capture. Other resources remain unqueried.
- P60174 position 105. Preserve the source description's distinct statements
  about activity, dimerization and temperature. A single polarity would
  discard the conditions. Keep the disease context for the other variants.
- P52789. Retain the two distinct ATP labels. Check the existing ligand-site
  tests before consolidating annotations.
- Add controlled records for a measured inhibitor, activator, explicit no
  effect, activity measured on a different construct, ambiguous ligand,
  contradictory studies and unreported activity. Do not infer an activity
  class from keywords. Each affirmative answer must lead back to a cited
  statement or a documented versioned derivation.

The [functional report](../../docs/content/user/bioactivities.md#what-effects-are-reported-for-changes-and-ligands)
covers feature-scoped statements, explicit ligand roles and participant
links within a kinetic entry. The [controls](../CHECKPOINT.md#tctim-ligands-and-activity)
include the three TIM experiment contexts. The positional getters retain
per-copy projection. [Selective ligand Decks](../../docs/content/user/bioactivities.md#build-cards-for-selected-ligands)
retain the same BTS sites, measurements and actions with two record requests.
[Curated pairs](../../docs/content/user/bioactivities.md#compare-two-source-linked-catalytic-measurements)
use an explicit reference and variant parameter in the same cited publication.
The human TIM control tests one original pair. The TcTIM entries include
two compatible turnover measurements, but the abstract of
[PMID 12641463](https://pubmed.ncbi.nlm.nih.gov/12641463/) discusses
reactivation. We have no verified locator for a comparison of their turnover.
A comment alone cannot assign a quantitative effect to one substitution.
