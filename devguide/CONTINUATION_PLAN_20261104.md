# Sabueso — Integrated continuation plan after the audit

## Current priorities

Updated 2027-01-02. Use [CHECKPOINT](CHECKPOINT.md#resume-here) for verified behavior
and the [Forgejo review](ISSUE_TRACKING.md#development-review) for the
remaining decisions. The November schedule below records the original
B0–B8 dependencies. Its version targets and estimates are historical.

### Work after the pause

The [January 1 audit](GLOBAL_AUDIT_20270101.md#5-development-order-and-decisions-still-open)
led to the original 1TCD replay, three executable Python questions,
a second-process reading and targeted measurement checks. The sections
below record those results. The following work remains.

1. **Accumulated exploration.** Under [#138](https://git.uibcdf.org/MolI/sabueso/issues/138),
   repeat the [P52270 workload](CHECKPOINT.md#repeated-saving-of-one-p52270-view)
   with fixed logical input. Separate packing, sealing, verification and
   transport. Compare the original and reopened values, citations and
   navigation. Establish the cost before changing the format or cache.
2. **Measurement identity.** Under [#19](https://git.uibcdf.org/MolI/sabueso/issues/19)
   and [#23](https://git.uibcdf.org/MolI/sabueso/issues/23), trace
   BindingDB 50597989 and ChEMBL 24815542 to their original assay records
   for PMID 35189560. The [offline example](../examples/user_journeys/python_review_routes.py)
   retains both assertions. Equal values and a common publication leave
   independence unresolved. Record any missing link explicitly.
3. **Correspondence.** Extend the [1TCD control](../tests/core/test_pdb_entry_replay_offline.py)
   under [#128](https://git.uibcdf.org/MolI/sabueso/issues/128) to a
   source-bound fragment or region. Check the reverse mapping and a
   foreign or ambiguous input. Keep declarations separate from coordinates.

The [Foldseek reader](https://git.uibcdf.org/MolI/sabueso/issues/183)
awaits an authorized original web result. The [independent review](https://git.uibcdf.org/MolI/sabueso/issues/153)
requires a participant. Both remain separate from the local checks.
See [shared data](CHECKPOINT.md#shared-data-at-the-pause) for the remaining
storage review. The next sections are completed technical blocks with
their original limits.

### Captured navigation and source scope

See the [checks and limits](CHECKPOINT.md#captured-navigation-and-source-scope-2027-01-02).
For recovered issues the checks address the technical question. Historical
reconciliation remains under [MolI-git #3](https://git.uibcdf.org/MolI/MolI-git/issues/3).

| Forgejo | Local acceptance |
| --- | --- |
| [#1](https://git.uibcdf.org/MolI/sabueso/issues/1) | Check inverse search hits against the pinned relationships and measure two public Cards. |
| [#2](https://git.uibcdf.org/MolI/sabueso/issues/2) | Follow the original entry independently of molecular identity. |
| [#128](https://git.uibcdf.org/MolI/sabueso/issues/128) | Check both directions of the 1TCD site mapping using the retained model. |
| [#139](https://git.uibcdf.org/MolI/sabueso/issues/139) | Reject contradictory assembly generation and preserve original occurrence axes. |
| [#140](https://git.uibcdf.org/MolI/sabueso/issues/140) | Verify the historical glossary pin and typed qualifier controls. |
| [#133](https://git.uibcdf.org/MolI/sabueso/issues/133) | Follow a literal name match to its original statements and return to the search. |
| [#134](https://git.uibcdf.org/MolI/sabueso/issues/134) | Navigate and reopen a member with its exact entry and selection context. |
| [#138](https://git.uibcdf.org/MolI/sabueso/issues/138) | Measure fresh and accumulated saves and verified reads for the same focal view. |
| [#183](https://git.uibcdf.org/MolI/sabueso/issues/183) | Reject invalid truncation flags in locally supplied Foldseek results. |
| [#18](https://git.uibcdf.org/MolI/sabueso/issues/18) | Evaluate EFO mapping scope and decide whether to expand disease identity. |

### Source integrity and local distribution

This block uses existing Forgejo issues. The acceptance column gives
the part that can be verified locally. The [results](CHECKPOINT.md#source-integrity-and-local-distribution-2027-01-01)
distinguish the checks from the wider source programme.

| Forgejo | Local acceptance |
| --- | --- |
| [#20](https://git.uibcdf.org/MolI/sabueso/issues/20) | Refuse damaged, incomplete or trailing compressed data in bounded and ordinary archive reads. |
| [#22](https://git.uibcdf.org/MolI/sabueso/issues/22) | Preserve original acquisition attribution after an edit to the supplying Card. |
| [#14](https://git.uibcdf.org/MolI/sabueso/issues/14) | Check the cited source and record against the pinned statement. Show request gaps at each revision. |
| [#16](https://git.uibcdf.org/MolI/sabueso/issues/16) | Exclude a per-record source before fetching if no known depositor allows the intended use. |
| [#4](https://git.uibcdf.org/MolI/sabueso/issues/4) | Apply terms to every required input of a retained derived relationship. |
| [#13](https://git.uibcdf.org/MolI/sabueso/issues/13) | Verify ChEMBL page counts, offsets and limits before fetching assay context. |
| [#10](https://git.uibcdf.org/MolI/sabueso/issues/10) | Diagnose missing module parents and reject Boolean source limits. Verify the packaged catalogue. |
| [#155](https://git.uibcdf.org/MolI/sabueso/issues/155) | Verify shared bundle manifests and confine every listed payload to the bundle. |
| [#6](https://git.uibcdf.org/MolI/sabueso/issues/6) | Measure optional ArgDigest type checking with polymorphic thresholds and establish its order. |
| [#148](https://git.uibcdf.org/MolI/sabueso/issues/148) | Build a source archive and wheel with SPDX metadata and compare both copies of LICENSE. |

### Ten issue checks

The [checkpoint](CHECKPOINT.md#ten-checks-on-saved-readings-and-source-identity-2027-01-01)
records the work and its limits. Keep these tests as the baseline for
future changes. Continue the scientific review when a source provides
a direct link between the 2022 drawing and an exact chemical form.

| Forgejo | Scope and acceptance |
| --- | --- |
| [#19](https://git.uibcdf.org/MolI/sabueso/issues/19) | Reuse the verified reading digest and compare repeated TIM and TTR queries with their complete support. |
| [#9](https://git.uibcdf.org/MolI/sabueso/issues/9) | Isolate inputs and outputs, verify the transferred digest and reject changed content before writing. |
| [#23](https://git.uibcdf.org/MolI/sabueso/issues/23) | Move from a single form to other records for the same verified publication and endpoint. Preserve the selection. |
| [#141](https://git.uibcdf.org/MolI/sabueso/issues/141) | Check 13 µM against native activity statements, preserve both chemical keys and replay the six correspondence controls. |
| [#142](https://git.uibcdf.org/MolI/sabueso/issues/142) | Check direct exclusions and original votes on the public TIM controls under both target policies. |
| [#147](https://git.uibcdf.org/MolI/sabueso/issues/147) | Refuse mixed JSONL headers and unsupported versions in both formats. Retain legacy inputs. |
| [#145](https://git.uibcdf.org/MolI/sabueso/issues/145) | Keep typed comparisons and duplicate candidates. Reject a decimal in place of an integer assay pointer. |
| [#144](https://git.uibcdf.org/MolI/sabueso/issues/144) | Check flag permutations, instance support and legacy replay. |
| [#143](https://git.uibcdf.org/MolI/sabueso/issues/143) | Filter retained declarations with an unavailable scientific outcome and reopen the exact display. |
| [#137](https://git.uibcdf.org/MolI/sabueso/issues/137) | Keep typed alternatives and source references through a merge and Card round trip. |

### Check the retained entry and the next reading cost

The [January 1 follow-up](CHECKPOINT.md#reopen-the-original-tim-inputs-2027-01-01)
covers the original 1TCD Deck, three Python questions, an independent
process and an offline workload. Under [#19](https://git.uibcdf.org/MolI/sabueso/issues/19)
the profile identified digest calculation as the main cost. The reader
now reuses the verified digest and preserves both narrow and full answers.
Keep the downstream consumer check and independent review distinct
from local MolSysMT verification.

### Compare the measured sequence with a deposited construct

The [3TCT replay](CHECKPOINT.md#compare-the-deposited-protein-with-the-assay-sequence-2027-01-01)
now checks the two protein chains and their specific ligand instances.
Under [#23](https://git.uibcdf.org/MolI/sabueso/issues/23) check whether
a reader can distinguish the deposited sequence, assay sequence and
the protein material described in the text. Use the 1SUX control for
a ligand contacting two chains. Keep the original reading and Tile
pins under [#9](https://git.uibcdf.org/MolI/sabueso/issues/9).

### Check the structured variant on a measured protein

The [TTR check](CHECKPOINT.md#check-the-assay-sequence-and-the-chain-numbering-2027-01-01)
now compares the entire provider sequence, the declared substitution
and the UniProt annotations. Under [#23](https://git.uibcdf.org/MolI/sabueso/issues/23)
use the tagged assay to check whether a reader can distinguish chain
numbering from the experimental construct. Under [#9](https://git.uibcdf.org/MolI/sabueso/issues/9)
retain the original activity and assay citations after reopening.

### Review the measured interaction on each protein

The [paired assay check](CHECKPOINT.md#follow-the-assays-of-one-chemical-form-across-proteins-2027-01-01)
now follows a provider record through both roles. Under
[#23](https://git.uibcdf.org/MolI/sabueso/issues/23) observe whether a
reader can recover the original assay text, distinguish a repeated
paper from independent support and explain the missing conditions.
Under [#9](https://git.uibcdf.org/MolI/sabueso/issues/9) check the
measurement indices after reopening each revision. Keep the existing
unaided tasks for the independent review.

### Review the two directions of a residue lookup

The [position example](CHECKPOINT.md#from-a-reference-position-to-each-observed-copy-2026-12-31)
now checks the reference, both native copies, partial placements and
an explicitly mapped comparison. For [#23](https://git.uibcdf.org/MolI/sabueso/issues/23)
keep the unaided tasks unchanged. During the independent review,
observe whether the reader can distinguish a source position, a local
group index, the deposit behind an annotation and a caller-selected
pair. Under [#9](https://git.uibcdf.org/MolI/sabueso/issues/9) preserve
the exact role and citation when extending a saved reading.

### Complete the ligand identities needed for a comparison

The [paired coverage example](CHECKPOINT.md#chemical-coverage-of-paired-protein-readings-2026-12-31)
now measures records and observations, separates scopes, reuses
verified forms, batches exact requests and preserves prior outcomes.
Review changes by original identifier after reopening. For
[#23](https://git.uibcdf.org/MolI/sabueso/issues/23), use the two shared
forms to check whether a reader distinguishes a component observed
in sites from an endpoint on both proteins. Leave the five unmatched
monomers open to exact source support. Revisit them when a new
mapping or an authorized original becomes available.

### Complete a reading from the original Deck

The [transfer check](CHECKPOINT.md#transfer-of-a-protein-reading-2026-12-31)
covers role selection, native groups, reverse target lookup, selection
coverage and typed reopening. Its second half follows original citations,
compares endpoints, separates attribution and terms, verifies import and
exercises the [researcher's example](../examples/user_journeys/protein_questions.py).
For [#9](https://git.uibcdf.org/MolI/sabueso/issues/9) keep the packet
and the composite reading independently verifiable. Under
[#23](https://git.uibcdf.org/MolI/sabueso/issues/23), check whether an
independent reader notices the chemical identity coverage before
interpreting a one-sided assay. Keep the manual session deferred.

### Reopen the scientific question

The [paired reading](CHECKPOINT.md#protein-readings-in-both-directions-2026-12-31)
joins the ligand and target questions, activity context, local
groups, two reference axes and selective source controls. Preserve
the separate [independent review](pending_proposals/python_researcher_review.md)
for an available session. Repeat the [three retained provider queries](../examples/user_journeys/selected_assays.py)
when the projections change. ProtCID still needs an
operator mapping and confirmed data terms. Keep text interpretation
and any new mirror as separate decisions.

### Consolidate the research workflow

The [three questions](CHECKPOINT.md#protein-questions-and-large-target-access-2026-12-31)
now connect the Python examples, the direct getter, the saved Card
and the individual source records. The [EGFR check](BINDINGDB_EGFR_20261231.md)
provides a bounded comparison for [#19](https://git.uibcdf.org/MolI/sabueso/issues/19).
Retain the full target denominator when narrowing a request. Revisit
the ChEMBL mirror when a concrete workload calls for it.

The [December 31 checks](CHECKPOINT.md#residue-placement-ligand-readings-and-recurrence-2026-12-31)
cover 2V5B placements, unconverted TTR assays, deposited ligand copies,
the focused tafamidis query and ProtCID recurrence. Keep the original
identity support when narrowing a local Deck. The outstanding decisions
concern independent reader observations and the terms for ProtCID data.

The December 29 review under [#23](https://git.uibcdf.org/MolI/sabueso/issues/23)
prioritizes using the retained knowledge. Add a source or property when
a specific question exposes a gap. Preserve the original statements,
source coverage, alternatives and units independently of presentation.

1. **First use in Python and Jupyter.** The [first look](../examples/user_journeys/first_look.ipynb)
   covers a protein, a deposited Deck and a shared Tile. Check discovery,
   status and recovery of the cited value. A catalogue describes type
   capabilities. A preview describes a particular capture.
2. **Scientific questions.** The [affinity and site comparison](../examples/user_journeys/affinity_sites.py)
   and the notebook now follow an empty result through explicit plans,
   identity checks and PDB coverage. Recover the excluded measurement
   with its original units and citation on the same reading. Independent
   interpretation remains to be checked in step 5.
3. **Molecular systems.** The [native notebook](../examples/user_journeys/native_sites.ipynb)
   compares an independent model, a documented identity and a checked
   deposit. The [placement tests](../tests/core/test_molecular_query_offline.py)
   cover each copy, extraction, missing positions and reopening with
   the original model.
4. **Continuity and reliability.** The [1TCD walkthrough](../docs/content/user/quickstart.md#reuse-responses-when-building-a-deck)
   now covers direct access, Deck reuse and exact reopening. The
   [offline transport tests](../tests/core/test_molecular_system_query_journey_offline.py)
   check four retained responses, provider recovery and explicit refresh.
5. **Independent acceptance.** Use the [three Python questions](../examples/researcher_review/tasks.md)
   and [observer guide](pending_proposals/python_researcher_review.md)
   to check unaided interpretation, source recovery and obstacles.
   The independent reader session remains pending. Keep independent Explorer
   acceptance under [#153](https://git.uibcdf.org/MolI/sabueso/issues/153).

### Reading a rich capture

The [API review](GLOBAL_AUDIT_20261228.md) covers five protein tables.
Keep acquisition, stored statements, qualifiers and retrieval records
independent of display. Start new use cases with a question and identify
the exact missing observation or decision before adding another method.
The [guided comparison](CHECKPOINT.md#guidance-for-an-incomplete-answer)
now takes a missing site link through the existing Card and Deck planners.
Keep the partial and complete Kd controls below. Independent usability
review remains open. Check whether a researcher can explain the outcome
without assistance, including why the measurement remains visible.

The [compound controls](CHECKPOINT.md#compound-readings-and-missing-inputs)
extend this approach to molecular identity, descriptors and explicit
measurement inputs. The [source review](pending_proposals/compound_properties.md#acceptance-order)
now includes pH-dependent logD, [reported pKa](CHECKPOINT.md#reported-pka),
[four solubility readings](CHECKPOINT.md#solubility-definitions) and
[chemical stability in buffer](CHECKPOINT.md#chemical-stability-in-buffer).
The [second pKa source](CHECKPOINT.md#sampl7-pka) now distinguishes
means with standard errors from lower bounds. [OpenADMET clearance](CHECKPOINT.md#liver-microsomal-clearance)
keeps the original three liver microsome preparations and the reported
normalization. The [last set](SOURCE_ACCESS.md#transport-and-free-fractions)
covers Caco-2 and the free fraction in three mouse preparations.
Pause routine expansion. The [seven-entry check](GLOBAL_AUDIT_20261229.md#all-seven-pdb-entries)
found no matching deposited component for the Kd ligand. The
[IC50 review](GLOBAL_AUDIT_20261229.md#which-form-was-tested)
now exposes shared citations, chemical differences and activity times.
Keep the 13 µM discrepancy open to a primary figure or provider clarification.
The [second protein comparison](TTR_LIGANDS_20261229.md) now covers
tested forms, sites, assay conditions and citations on transthyretin.
The [assay review](SOURCE_ACCESS.md#reviewing-the-measured-interaction)
helps identify different interactions described under the same endpoint.
The [variant check](TTR_LIGANDS_20261229.md#check-the-assay-sequence)
now verifies the two reported substitutions on the reference axis.
The full experimental construct needs separate source support.
Retain the [SMILES and native copy checks](CHECKPOINT.md#smiles-input-and-native-copies)
when adding another source.
Keep source development separate from presentation. For Tiles, examine the existing entry,
assembly, interface and assay routes before suggesting follow-ups.
Check that a complete protein-to-ligand reading can still recover the
exact assay, chemical form, conditions and original records.

### Consolidation after the December 26 review

Keep the [audit regressions](CHECKPOINT.md#december-26-audit-follow-up)
and [property discovery controls](CHECKPOINT.md#property-discovery-and-incomplete-answers)
as the baseline. The public catalogue now distinguishes captured and
direct lookup, enrichment by property and independent inputs. A detailed
answer explains the checked scope and recorded request gaps.

The [recognition controls](CHECKPOINT.md#recognition-across-native-getters)
now span direct queries, native Deck construction, captured getters and
`find_molecules`. They cover complete graphs, unresolved copies,
incompatible assignments and source disagreements.
The [TcTIM comparison](CHECKPOINT.md#tested-ligands-and-independent-sites)
now tracks exact links between measured compounds and site records.
The [native site controls](CHECKPOINT.md#binding-sites-on-individual-protein-copies)
locate the reported residues on each verified protein copy and retain the
deposited contacts on their original chains. The [deposited ligand
controls](CHECKPOINT.md#deposited-ligand-recognition) now verify the
original 1SUX copy, all four 4HHB hemes and 6TIM G3P against their CCD
Cards. One altered copy and a stereo conflict have independent controls.
Native inventory, selection and property lookup now share the
[per-copy decision](DECISIONS.md#explain-compound-recognition-on-each-native-copy-2026-12-26).
The [4W55 and 1U19 controls](CHECKPOINT.md#deposited-ligand-recognition)
exercise alternate sites, missing heavy atoms and covalent attachments
on unmodified public models. A selector for PLM now explains its own
copies while retaining gaps for the other molecules in the input.

4HHB HEM and 1U19 PLM exercise the native small-molecule path. The
[named ion and lipid controls](CHECKPOINT.md#named-ions-and-lipids)
cover the 1SUX sulfate definition, incomplete 4HHB phosphate and a
user-assigned POPC topology. Keep monatomic ions and unassigned lipids
outside automatic identification until their independent controls exist.

The [native ligand comparison](CHECKPOINT.md#ligand-copies-on-protein-queries)
now locates the independently verified copies of a tested form and
the instances with contacts reported on each selected protein chain.
The [measurement table](CHECKPOINT.md#ligand-measurements-across-protein-copies)
filters by endpoint, reported site, verified form and deposited contact
without multiplying source measurements across copies. The
[ligand Deck plan](CHECKPOINT.md#selective-ligand-deck-planning) now
previews the outstanding chemical records for selected endpoints or
tested forms. [Incremental acquisition](CHECKPOINT.md#incremental-ligand-decks)
retains the original selection and each supplement's outcome. Keep
the 1SUX placement, the unlinked Kd and the retry of a single missing
form as controls when extending the comparison.
The [TcTIM example](../examples/user_journeys/README.md#tctim-ligand-report)
now shows the initial and supplemented comparisons by exact tested form.

### Protein sites, ligands and functional consequences

The [integrated profile](CHECKPOINT.md#tctim-ligand-profiles) now joins
independent sections on a verified chemical identity. Keep the exact
source records and each section's gaps visible when adding providers.

The [site property](../docs/content/user/bioactivities.md#read-binding-sites-by-source)
now distinguishes deposited instances, provider records and annotations.
The [site table](CHECKPOINT.md#reported-sites-across-protein-copies)
also includes independent catalytic and family annotations. The
[offline journey](../examples/user_journeys/README.md#from-a-tctim-site-to-a-tested-ligand)
reopens both the protein Card and the selected ligand Deck and checks
the progression from site to chemical records and assay declarations.
[Site mutations](CHECKPOINT.md#protein-changes-and-reported-sites)
connect each retained change to sites on the same canonical reference.
The [mutation table](../docs/content/user/bioactivities.md#filter-the-mutation-table)
selects changes by overlapping site and literal description topic.
Keep conditions, null effects and combinations intact across copies.
`mutation_effects` indexes mentions and `interface_mutations` exposes
paired SKEMPI binding data. The local catalytic comparison reader verifies
a curated pair and its original parameter support. The
[human TIM control](CHECKPOINT.md#verified-catalytic-comparison-in-human-tim)
covers recombinant specific activity in the original experiments.
A separate versioned ClinVar record now connects the reported alias
to the canonical UniProt feature for this control.

[UniProt reaction references](CHECKPOINT.md#uniprot-reaction-references)
now retain the ChEBI and Rhea identifiers and direction-specific
citations. [Explicit Rhea lookup](CHECKPOINT.md#direct-rhea-and-chebi-lookup)
supplies sides and coefficients. Only directional records assign
substrates and products. [Optional protein enrichment](CHECKPOINT.md#reaction-participants-on-protein-cards)
now supplies these rows through `reaction_participants` with both citations.
Open ChEBI participant Cards on demand. Use
[`reaction_ligand_links`](CHECKPOINT.md#reaction-participants-and-ligand-observations)
to check their exact identities against retained sites and tested forms.
The [TcTIM comparison](CHECKPOINT.md#tctim-tested-forms-and-conjugate-acids)
covers the exact ChEMBL forms, BindingDB monomers and CCD records.
Keep organism-specific claims tied to their own directional support.

Follow the [protein activity plan](pending_proposals/protein_sites_and_activity.md).
The [ligand report](CHECKPOINT.md#tctim-ligands-and-activity)
includes the first site inventory, retained action labels and assay data.
The [functional report](../docs/content/user/bioactivities.md#what-effects-are-reported-for-changes-and-ligands)
adds scoped changes, regulatory statements, inhibitor and activator roles
and reaction participants. Keep catalytic residues and pocket extent separate.
Start with the [ligand source review](pending_proposals/ligand_source_review.md).
The BRENDA, ROAD and Q-BioLiP queries are implemented. The
[1SUX control](CHECKPOINT.md#tctim-ligands-and-activity) compares ROAD,
PDBe and Q-BioLiP by ligand instance. Ten original searches cover
assembly scope and ligand copies. A synthetic control covers missing
locators. The restricted [SABIO-RK reader](SOURCE_ACCESS.md#sabio-rk-kinetic-laws)
distinguishes the three construct contexts. Keep a construct-level
comparison intact in the absence of a verified variant link.
[Ligand effects](../docs/content/user/bioactivities.md#what-was-measured-for-a-reported-inhibitor-or-activator)
pair each explicit role with measurements from its own experiment.
The TcTIM control also checks independent sites on the same chemical form.
[BRENDA compound selection](CHECKPOINT.md#brenda-compound-identities)
now links one role to BTS through a verified structure. Retain the
other three at compound scope while their structure sets stay ambiguous.
[Selected SABIO-RK participants](CHECKPOINT.md#sabio-rk-participant-identities)
now have explicit structure support, including an optional comparison
with a cited PubChem CID. Keep unresolved participants at native scope.
Apply the same requirement for explicit provider links to future sources.
The [profile table](CHECKPOINT.md#ligand-profile-table) now filters the
combined observations. Preserve the scope of each assay, role and
participant, including the construct and composition of each kinetic entry.
The [enzyme activity reading](CHECKPOINT.md#enzyme-activity-statements-and-experiments)
now brings those roles together with UniProt regulation and changes,
selected kinetic experiments and reviewed comparisons. Preserve the
source context and the explicit choice of SABIO-RK on further extensions.
[Site effects](CHECKPOINT.md#deposited-sites-and-primary-publications)
now expose the primary citation per deposited instance. Explicit curation
requires a located passage and an exact deposit. For a link to a specific
assay, require a source that actually assigns that measurement to the site.
The [entry measurement getter](CHECKPOINT.md#tctim-entry-measurements)
now reads RCSB annotations and the contact instances for each component.
It preserves the upstream attribution and leaves the link to an individual
assay open. Keep the 1SUX BTS row and the null result for 1TCD as controls.
Keep independent review separate from software qualification.
[Abstract acquisition](CHECKPOINT.md#explicit-europe-pmc-abstracts)
retains the native text on explicit request. Continue with structured
sources. Revisit automated literature interpretation in
[Forgejo #15](https://git.uibcdf.org/MolI/sabueso/issues/15) when an
optional local model and independent validation are available.

### Interface work and the return to recognition

The first [source-scoped interface Tile](CHECKPOINT.md#interfaces-from-captured-assemblies)
and the two [native recognition objectives](CHECKPOINT.md#recognition-across-native-getters)
are implemented. The [getter review](https://git.uibcdf.org/MolI/sabueso/issues/23)
now has [offline controls](../tests/core/test_native_recognition_offline.py)
for supported small molecules of type `unknown`, repeated copies, CCD
assignments and shared identity checks across proteins and compounds.
Keep automatic matching limited to source-supported representations.
Use those controls for future providers, including their ambiguous,
contradictory and incomplete cases.

The [1TCD EPPIC comparison](CHECKPOINT.md#eppic-and-pdbepisa-on-1tcd)
checks candidate pairs in the asymmetric unit. The [residue comparison](CHECKPOINT.md#residue-correspondence-and-active-sites)
uses a separate chain mapping and a verified UniProt Card. For a broader rule require
verified transformations and independently supported residue axes.
The [ProtCID review](pending_proposals/protcid.md#tim-chain-cluster-replay)
verified the TIM chain-cluster table. Resolve the reuse terms before
distribution. The [PPI3D control](pending_proposals/protcid.md#ppi3d-numbering-control)
found inconsistent residue numbering between tables. Keep assignment
unresolved until a provider clarification and an independent test.
Track local contact areas in
[TopoMT #195](https://git.uibcdf.org/MolI/topomt/issues/195) and mapped
comparisons in [BindingMT #117](https://git.uibcdf.org/MolI/bindingmt/issues/117).
Consider a binding-site Tile when a source gives a stable site identity,
participant scope, residue numbering and an independently useful record.
Keep existing protein site annotations usable on their own.

### Other ongoing work

The [RefSeq references](CHECKPOINT.md#structural-references-for-exact-refseq-cards)
follow-up to [#168](https://git.uibcdf.org/MolI/sabueso/issues/168) is
implemented. [Construct comparisons](CHECKPOINT.md#constructs-by-chain-and-assembly-occurrence)
now check the selected entry for both UniProt and RefSeq. Keep structural
links, molecular identity, coordinate mapping and template selection
separate. Praxis owns selection.

Both [legacy Card integrity cases](CHECKPOINT.md#legacy-card-integrity)
from [#131](https://git.uibcdf.org/MolI/sabueso/issues/131) now have
raw refusal, pinned replay and explicit migration checks.

The [audit follow-up](CHECKPOINT.md#development-audit) covers offline
discovery, retrieval integrity, annotation support, comparison scope and
property discovery. The [walkthrough](../examples/user_journeys/direct_to_deck.py)
is the starting point for checking those getter and storage routes.

[Forgejo #129](https://git.uibcdf.org/MolI/sabueso/issues/129) adopted
target scope and grouping @2 for new queries. Preserve the
[six case decisions and compatibility checks](pending_proposals/measurement_correspondence_review_20261104.md#review-record).
[#127](https://git.uibcdf.org/MolI/sabueso/issues/127) adopted typed native
comparisons independently.

1. **Independent sessions.** Schedule the structural tasks in
   [#128](https://git.uibcdf.org/MolI/sabueso/issues/128) and Explorer tasks
   in [#153](https://git.uibcdf.org/MolI/sabueso/issues/153) when independent
   reviewers are available.
2. **Knowledge over time.** [Local Card comparisons](CHECKPOINT.md#stored-property-history)
   now preserve support and coverage for one captured property under
   [#14](https://git.uibcdf.org/MolI/sabueso/issues/14). The
   [UniSave reader](CHECKPOINT.md#exact-historical-uniprot-entries)
   verifies explicit UniProtKB entry versions. [Versioned PDBML](CHECKPOINT.md#exact-pdb-revisions)
   separates advertised headers from audit rows and checks exact
   major and minor revisions. [PDB selection by release day](CHECKPOINT.md#pdb-revisions-by-release-date)
   preserves the selected revision for both the missing 1TCD 1.3 file
   and the retained 4HHB 1.2 header. [UniSave by release day](CHECKPOINT.md#uniprotkb-entries-by-release-date)
   selects and verifies P52270 versions 119 and 120 across the September 2
   boundary. [UniSave comparisons](CHECKPOINT.md#comparing-uniprotkb-annotations)
   distinguish the 3Q37 chain annotation change from the unchanged
   1TCD ranges and sequence. [PDB comparisons](CHECKPOINT.md#comparing-pdb-reference-segments)
   identify the 4HHB reference shift and preserve missing 1TCD 1.3
   as an unknown. The [combined query](CHECKPOINT.md#independent-reference-histories)
   keeps the release calendars independent for P52270 and 3Q37.
   Prioritize current records and reproducible saved results for daily
   work. Revisit wider historical coverage when a concrete discrepancy
   requires it.

Use targeted Linux checks in the editable development environment. The
source milestones and consumer checks leave package delivery, other
platforms and independent scientific review at their recorded scopes.

## November 2026 plan

**Functional closeout priority, 2026-11-12:** the
[0.15.0 closeout](pending_proposals/functional_closeout_0150.md) implements the
maintainer's priority of conceptual completion and subsequent development over
publication-process refinement. Its functional decision is accepted below.
The B0–B8 validation, remaining acceptance and delivery obligations retain their
own recorded scope; the 0.16.0 product objective follows independently.

The [functional inventory reconciliation](pending_proposals/functional_inventory_review_0150.md)
now closes the implementation mapping of all 21 rows, with no new feature-sized
missing family identified. Two disjoint current gates pass 821 selected cases,
including the 28-case MolSysMT scope. The maintainer explicitly defers #192 with
user/release disclosure and [accepts the functional milestone](evidence/functional_milestone_acceptance_20261112.json).
Prepare the separate milestone/delivery decision and continue independent authorized
development; do not restart generic B3–B6 continuation lists or imply that technical receiving
supplies outstanding independent/consumer acceptance or candidate qualification.

**Next product objective, 2026-11-12:** the maintainer accepts
[interactive Card/Deck exploration for 0.16.0](pending_proposals/interactive_exploration_0160.md),
with MolSysViewer-backed molecular representation where applicable. This advances
a bounded part of long-term stage 6 while other stage owners/dependencies remain.
The read-only MolSysViewer review precedes the next platform/technology discussion;
no host, framework or full release contract is selected. This does not enlarge
0.15.0 or supply its outstanding delivery/acceptance.

The [2026-11-06 handoff](WORKSTATION_HANDOFF_20261106.md) preserves the completed
workstation transfer. Environment restoration and the corrected complete local
offline checkpoint now pass; the
[destination actions](#destination-review-and-next-actions) own current follow-up.
These technical outcomes do not replace the integrated blocks or accept the
broad 0.15.0 experience.

The [genuine AlphaFold archive control](pending_proposals/alphafold_archive_fragment_control.md)
now retains public titin AF-Q8WZ42-F2 and its original UniProt reference. Independent
native readers verify the 201–1600 reference interval, exact 1,400-residue sequence,
CRC64 and sequence-version date. Explicit native metadata Card intake and its
separate original-reference finding are implemented. The
[native interval question](pending_proposals/card_native_model_navigation.md)
connects that finding to retained experimental-region reading without creating
an API record or claiming atomic/experimental equivalence. The separate full-panel
[preparation correction](pending_proposals/shared_link_support.md) under #167
now completes the whole public Card save under the original 512 MiB guard,
retaining all original content. Its shared-support format @11 has separate
historical/mixed/final-source receiving; the original failed receipt is retained.
B3/scientific/researcher/workload acceptance remains open; B2 review is deferred
and 0.15.0 consolidation paused.

The [AlphaFold range-alias continuation](pending_proposals/alphafold_range_aliases.md)
adds context/native @2, explicit agreement/refusal, whole/fragment questions @2,
independent saved format @10 and packet mapping @16. Original source records,
@1 meanings and saved formats @1–@9 stay fixed. The genuine public archive input now has native Card intake, an original-reference
finding and a dedicated interval question; independent scientific/researcher/workload
acceptance remains pending;
B2 review stays deferred and 0.15.0 consolidation paused.

Kind: living work plan. Prepared 2026-11-04 at the maintainer's request.
Coordination: [#112](https://github.com/uibcdf/sabueso/issues/112).
Implementation owners remain with each component and feature issue.

## Objective and authority

**0.15.0 must deliver the intended "wow" experience: exceptional scientific
usefulness with simple, understandable and coherent Card exploration.** This is
an existing acceptance requirement for the full broad design, carried through
each implementation block. The independent/uncoached researcher trial is now
explicitly deferred until after 0.15.0; the remaining scientific, agent, workload
and consumer review retains its scope before consolidation.

Deliver scientifically defensible, understandable and efficient access to Card
knowledge for researchers and agents, while preserving Sabueso's Knowledge role,
source support and historical meanings. Integrate the
[audit findings](GLOBAL_AUDIT_20261104.md) with the existing foundational and
pilot-driven routes. Neither the audit nor presentation work replaces those routes.

The maintainer resumed implementation of this plan on 2026-11-04. Development,
ordinary technical reporting and previously authorized development publication
resume; release consolidation/publication remain subject to the gates below.

The accepted delivery target remains **0.15.0 for all ongoing implementations and
corrections**, with the entire broad Card exploration design and validated human
experience. Follow the [accepted release scope](pending_proposals/release_consolidation_0150.md).
There is no separate maintenance-release workstream. The audit's suggestion to
consider one is an unadopted recommendation; changing the delivery target would
require a new maintainer decision. Published artifacts and original rules/readers
remain immutable. Candidate selection, freezing, staging and release publication
remain paused until the earlier acceptance gates are met and resumption is agreed.

## Accepted six-stage program

The active goal covers the complete
[long-term program](ROADMAP.md#accepted-long-term-execution-stages). This plan's
B0–B8 blocks provide the detailed execution and acceptance dependencies for its
first two stages:

1. Complete the rich 0.15.0 B3–B6 profile inventory, including coherent human,
   agent, source and independent original saved journeys.
2. Complete B7's remaining scientific/agent/workload/consumer acceptance and record
   the explicit post-0.15.0 independent-researcher deferral,
   then perform B8 only after maintainer authorization and exact-source,
   installed-artifact and existing release-route qualification.
3. Expand KnowledgeQuery, packets and source-supported temporal access under
   their shared contracts, with actual consumer receiving.
4. Expand real MOLI and MolSysSuite interoperability, preserving component
   ownership, identity, units, support and explicit unresolved consumer limits.
5. Expand scientific coverage, source utilization/health, bibliography,
   acquisition observation and rights through owning scientific/source contracts.
6. Deliver the accepted bounded interactive Card/Deck objective for 0.16.0,
   discussing host/framework selection after the MolSysViewer review. Broader
   document export, video and CLI retain separate future scope. The selected
   slice advances without requiring all stage 3–5 objectives first, preserving
   actual dependencies; these products do not expand the 0.15.0 gate.

Advance independent authorized work when a human review or remote runner is
unavailable; retain its dependent acceptance as open. B2 default review stays
explicitly deferred, and no stage grants release authority ahead of B7/B8 gates.
At every increment, update CHECKPOINT and the affected contract/inventory with
the actual source, implementation state, selected check outcomes, limits and
next action. Update this plan or its ROADMAP stage when that state changes.
Preserve original failures and controls; do not substitute a progress percentage,
forecast date or older green result for acceptance evidence.

## Required wow experience in 0.15.0

The researcher's intended experience is: **"I understand what we know about this
system, I can find what matters to my question, I can see why it is supported,
and I know how to continue."** Preserve the
[five interaction refinements](pending_proposals/card_human_exploration_api.md#five-required-interaction-design-refinements)
and [nature-specific acceptance](pending_proposals/card_exploration_detailed_design.md#decision-assistance-and-acceptance).
The following criteria make that goal observable:

| Experience | Required demonstration on the supported journeys |
| --- | --- |
| Immediate orientation | The opening identifies the entity and captured date/scope, summarizes useful retained knowledge and consequential gaps/conflicts, and offers a small set of understandable next actions |
| Questions that match scientific work | Researchers discover relevant questions and options through familiar scientific language, help and a consistent small API vocabulary, without learning schema paths, pins or SourceAssertion IDs |
| Understandable depth and complete access | Readable summaries expose important units, qualifiers, uncertainty and context; progressive inspection reaches every retained value, alternative and source, including content outside dedicated panels |
| Continuous exploration | A supported cross-topic journey retains the exact entity, snapshot and selection, shows actionable destinations and a clear way back, and explains unavailable joins or empty results |
| Useful decision assistance | Explicit criteria reveal supported options, exclusions, alternatives and unknowns; contextual next steps help the researcher inspect or change criteria without unsupported ranking, causal claims or efficacy conclusions |
| Nature-appropriate clarity | Protein, small-molecule and disease questions use their own scientific language and presentations with familiar navigation; unknown natures keep complete inspection and explicit interpretation limits |
| Fluent and reproducible work | Plain Python/text and Jupyter preserve essential meaning; measured workloads meet agreed budgets, limits/recovery are understandable, and saved reading recovers the original answer, context and support |

### Make the experience part of each block

Every user-facing slice in B0–B6 carries a concrete scientific task, the proposed
opening/calls and text/HTML responses, the original-support route, applicable
cross-topic/back navigation, and empty/ambiguous recovery. Review that small
journey during implementation. Scientific B1/B2 work must also expose its revised
meaning and uncertainty intelligibly through the public answers/explanations it
changes; it must not leave a new class or grouping basis unexplained.

Keep a short experience review in each block's owning receipt: what became easier
to understand or accomplish, what remains awkward, what was observed versus
predicted, and the next concrete improvement. Reuse these journeys for researcher
feedback as slices become ready. B7 integrates and validates them; it is not the
first time their human experience is considered. Backend work links to the journey
it enables rather than inventing an artificial UI demonstration.

Agent access retains the same scientific guarantees through economical structured
selection and complete inspectability. It need not reproduce the human interface
or consume human prose. Agent conformance and human usefulness remain separate
acceptance dimensions.

### Demonstrate acceptance before B8

Exercise actual public protein, molecule and disease journeys for the remaining
maintainer/scientific, agent, workload and consumer review. Record the exact scope,
understanding, completion, assistance, navigation failures, scientific
misinterpretations and actual feedback. Revise consequential failures and recheck
the affected journeys. The independent/uncoached researcher session with declared
Python familiarity is explicitly postponed until after 0.15.0. Preserve its tasks
and record its bounded deferral before B8; do not invent participant feedback.

The experience remains pending when a required journey cannot be completed,
needs internal schema explanations for routine use, conceals a consequential
qualifier, loses context, or leaves required content unreachable. These failures
block its acceptance even if technical tests pass. Record subjective presentation
preferences separately from task/scientific failures. No invented satisfaction
score or literal exclamation is an acceptance measure.

**B8 requires explicit recorded human acceptance under #148, alongside scientific,
agent, workload and technical qualification.** Completing panels or passing tests
alone cannot satisfy it. The full design and this experience cannot be postponed
to after 0.15.0 without a new maintainer scope decision. This carries forward the
accepted Card scope; it does not add the separately scheduled viewer, Deck or
video projects to this release.

## Starting state and first actions

The [destination review and next actions](#destination-review-and-next-actions)
below supersede completed migration/bootstrap steps in earlier dated entries.

Current B5 continuation: the [chemical classification profile](pending_proposals/chemical_classification_exploration.md)
now shares a captured source-bound native result between readable molecule
classes/roles and compact typed agent selection. Original sources, exact member
positions, direct/inherited/unknown basis and back navigation remain explicit.
Genuine SDK192 native bytes and original retained molecule catalogues are preserved.
Independent original chemical saving now has a [committed local checkpoint](evidence/chemical_saved_checkpoint_20261106.json)
under semantic @15 and sharing @16: 705 selected cases and public whole-session
receiving pass. Destination environment and 95-case/copied-consumer receiving now
pass; complete exact-final-source hosted and independent scientific/researcher
qualification. This does not close B5, substitute
for researcher/scientific acceptance, adopt B2 defaults or resume release
consolidation. Continue the entire broad design and remaining B3/B4/B6/B7 work.


Current source receiving: the
[AlphaFold API-scope correction](pending_bugs/alphafold_prediction_api_scope.md)
keeps queried-route absence explicit in diagnostics, new Card/acquisition data and
human coverage. A real API200 metadata response still co-serves both range-field
names; genuine archive metadata/reference/interval navigation now has its own
separate receiving, and modern-only compatibility now
has its own separately versioned continuation.
The component-row source `913aad1` has complete hosted qualification; subsequent
fragment/source-scope changes keep independent receipts. The new
[dataset candidates #189](https://github.com/uibcdf/sabueso/issues/189) are a
maintainer-requested future queue, not a new prerequisite or dependency adoption.

Current B3 model continuation: the
[exact fragment question](pending_proposals/card_model_structural_navigation.md#fragment-continuation-acceptance--2026-11-05)
adds original-input-bound region navigation and format @9 while preserving the
whole-model/native/historical meanings. Its
[receipt](evidence/model_fragment_navigation_20261105.json) separates synthetic
contract receiving from genuine public partial-model, scientific, human and
workload acceptance. Complete the public input receiving and remaining structural
journeys; this slice does not close B3 or resume 0.15.0 consolidation. B2 review
remains maintainer-owned and deferred.

Current B3 presentation continuation: [component rows](pending_proposals/card_assembly_component_navigation.md#component-row-reading--2026-11-05)
show a retained state once while preserving complete original/native/agent/saved
content. Same-capture public comparisons and original saved reading pass; local
and exact-source receiving remain separately recorded in the
[receipt](evidence/component_row_reading_20261105.json). The preceding `2be4358`
CI has three observed micromamba setup failures, so recovery is not yet qualified.
Retain that failure and ordinary technical reporting; continue the existing B3
order after this source checkpoint without claiming human acceptance or resuming
release consolidation. The B2 maintainer-owned review remains deferred.

Latest B3 continuation, 2026-11-05 UTC: the maintainer accepted the finite
[public TcTIM correspondence example](pending_proposals/structural_journey_acceptance_20261104.md#public-tctim-correspondence-journey--2026-11-05-utc).
Fresh revision-matched inputs support annotation → structure → assembly/component/
source navigation, exact human/agent/saved parity and a separate optional MolSysMT
calculation with complete atomic/reference correspondence and all selected pairs.
Original historical gaps and unknown Card component keys are preserved. Local
affected/final receiving and absent-provider reading pass; exact-source hosted
qualification failed at `0881d8a` on two stale generated catalog/capability checks.
The [recovery](evidence/structural_catalog_recovery_20261105.json) regenerates both
outputs; 57 local registry/delivery/licensing cases pass, and recovery-source
hosted qualification is pending. Continue other B3 journeys and explicit generic
consumer/scientific scope after this checkpoint. This does not adopt a modeling
API, close B3, resume release consolidation or accept the human experience.
The B2 maintainer-owned scientific review remains deferred.

### Current B0/B1/B2 technical receiving

Accumulated source `c5b8af1`, received on 2026-11-05 UTC, is
[qualified](evidence/bioactivity_target_scope_checkpoint_20261105.json), CI 18/18
and governance 1/1 with all thirteen actual summaries, full source/installed
and codec receiving. This completes the current B1/B2 technical source checkpoint;
independent scientific/default/consumer and researcher acceptance remain open.
Earlier source-specific failures/pending runs keep their own status; later docs
add no changed runtime. The maintainer-owned scientific review stays deferred.
The remaining B1/B2 work is independent scientific/default, consumer and researcher
acceptance, followed by any explicitly adopted changes and their qualification.
Completed implementation and accumulated-source receiving are not a new task
queue. Independent B3–B6 work continues within its own scientific dependencies.

### Dated B0/B1/B2 milestones — 2026-11-04

The following milestones preserve their original source and receipt scopes. Their
then-pending technical work was subsequently included in qualified `c5b8af1`;
failed or unqualified intermediate sources retain their own original status.

Accumulated B0/opt-in B1 source `1290201` is
[qualified](evidence/bioactivity_opt_in_checkpoint_20261104.json): CI 18/18 and
governance 1/1 with complete source/installed and codec receiving. The subsequent
B1 slice adopted @4 for current activity/ligand answers and tables, with explicit
original @3, new packet mapping @15 and genuine old @14 reading. Its local
integration passed 338 affected cases. See
[the scientific scope and public-input comparison](pending_bugs/bioactivity_interpretation.md).
Published source `7667754` passed 77 post-editable cases; its own CI/governance
were pending complete receiving at that checkpoint. Intermediate `7853039` retains
its failed producer-stamp comparison and premature publication record; scientific
recomputation and exact original stored reading are checked separately.
Independent scientific/consumer acceptance and rich activity exploration remain
open; no scientific/human acceptance is claimed. The accumulated changes later
received complete technical qualification at `c5b8af1`, without requiring every
intermediate development SHA to acquire a separate green matrix.

- Pre-audit development baseline: `34135591642ae378705343449a037f8a4469c968`, SDK
  `0.14.0+160.g3413559`. Its private exploration-copy optimization has local checks;
  its exact-source remote qualification failed. All four Windows source lanes
  failed one new direct-restore test: implicit text decoding changed UTF-8 content
  before digest validation. Explicit UTF-8 passes locally; simulated cp1252
  reproduces the refusal. Production UTF-8 reading is unchanged. Recovery on the
  corrected source `1290201` is qualified; the failed original remains unqualified.
- The component-preview continuation comprises the renderer, two test files
  and associated documentation. Its final selected local gates passed 440 unique
  cases across 13 files. Public same-capture presentation comparisons and
  warning-fatal Sphinx pass. The presentation/encoding checkpoint is published
  and included in the qualified `1290201` source.
- A1/A2 are reproduced scientific defects; A3 is a reproduced known limitation.
  Owning reports are #184, #185 and #186 respectively. A1/A2 have conservative
  default/consumer implementation, now technically received in `c5b8af1`;
  independent acceptance remains pending. A3's opt-in implementation and technical
  receiving are complete for that accumulated source; its scientific/default
  review remains explicitly deferred.
  The broader audit contains explicit unassessed areas, not completed validation.
- [B2 preparation](pending_proposals/assay_aware_measurement_correspondence.md)
  now inventories two exact retained public Cards: all 29 accepted @1 statement
  edges lack one mapped assay description. Candidate copy/correspondence/count/vote
  semantics and independent expected examples are specified for review. The later
  opt-in measurement @2 candidate is now implemented across direct activity/ligand
  answers, explanations and tables, with four same-input public comparisons and
  the actual guide block. @1/defaults and packet meanings stay fixed; no independence
  finding, default adoption or independent scientist/consumer acceptance is claimed.
- Rich activity, clinical, variant/comparative and other nature/shared panels,
  physical assembly reconciliation, broad human acceptance and workload acceptance
  remain open. Completed structural slices must not be reimplemented from scratch.

### Current review and resumption boundaries

On resumption, inspect the actual branch, working tree, editable imports and
owned receipts before acting. Preserve existing work and original fixtures; do
not require a clean tree by discarding changes or reapplying the removed stash.
Reconcile any later contributor changes before committing or pushing.

B2 continuation: the [six-case dossier](pending_proposals/measurement_correspondence_review_20261104.md)
is ready. The maintainer will review it, explicitly deferred for now. The
[new #188 prerequisite](pending_bugs/bioactivity_target_scope.md) implements opt-in
target-scope @2 without changing @1/defaults or source data: declared copies cannot
supply direct-only scope over an indirect or unresolved original. Scientific,
default and consumer adoption remain pending. Do not block independent B3 work
on reviewer availability, and do not build B4 summaries as accepted science yet.

## Destination review and next actions

On 2026-11-12 the maintainer defers macOS validation under
[#194](https://github.com/uibcdf/sabueso/issues/194), after the measured standard
runner cannot admit one worker within the unchanged RAM reserve. The issue owns
the execution-route decision and resumption criteria. Continue independent
Linux/Windows qualification and B7 acceptance work; the missing Mac result stays
explicit. This does not alter the existing CI matrix or waive B8 requirements.

The maintainer requested this review after completing restoration on 2026-11-06.
The [dated receipt](evidence/destination_review_20261106.json) separates completed
transfer/selected receiving, reproducible current failures, measured resources
and remaining product acceptance. The original audit, 705-case source-machine
receipt and transfer manifest remain unchanged historical records.

| Order | Next work | Completion evidence |
| --- | --- | --- |
| 1 — Restore a reliable code checkpoint (#148/#191/#112) | Corrected: seven stale no-row expectations now check the accepted #191 refusal and unchanged original state; unknown logical formats refuse before display inspection. Original frozen reading stays unchanged | All eight reproduced cases plus five new controls pass; the [corrected checkpoint](evidence/destination_checkpoint_20261106.json) binds source/test hashes |
| 2 — Complete current technical qualification (#112/#167) | The `7ec81ce` local baseline has 9,276 distinct passed; its four Linux source and four installed lanes pass. Windows exposes implicit text encoding in a chemical test helper; the [UTF-8 follow-up](evidence/windows_chemical_fixture_recovery_20261106.json) passes all 27 owning cases under CP1252 defaults plus the isolated copied gate | Complete the follow-up's exact-source hosted/codec/governance receiving. The library and originals are unchanged; this test-only correction has targeted receiving, not a newly repeated full suite. No failing, queued or older result is promoted to success |
| 3 — Finish B3 after its finite interoperability gate (#173/#148) | The accepted bounded positive/uncertain MolSysMT journey passes all 28 destination cases. Continue remaining structural transitions from the existing matrix and obtain independent acceptance | Finite original axes/support, analytical geometry and human/agent/saved continuity pass; broader structural/scientific/researcher/workload acceptance remains open. Do not restart engine discovery or generalize this into unspecified physical-copy reconciliation |
| 4 — Deliver complete B4 and B5 journeys (#148/#112) | Build protein → molecule → group/measurement → assay/document → source support, then molecule-target/clinical and disease association profiles using existing readers and explicit supplied identity context | Each slice has a positive public example, applicable missing/conflicting/unqueried cases, understandable human navigation, compact-agent parity and independent inert saved reading |
| 5 — Deliver B6 profiles (#148) | Add variant/isoform/tissue, supplied-Card comparison and typed association journeys | Explicit reference/genomic/transcript/tissue scope, supported correspondence and positive/uncertain cases; no similarity-based identity merge |
| 6 — Accept B7 across the delivered slices (#148/#112) | Obtain scientist, uncoached researcher, agent, representative workload and actual-consumer results throughout the work, then review the combined protein/molecule/disease experience | Recorded task outcomes, interpretation/navigation failures and fixes; source/software/human/consumer acceptance remain distinct |

Order 1 and complete local receiving are done; order 2 still needs corrected-source
hosted qualification within its recorded scope. This queue does not block
independent rich-panel implementation: use applicable local checks, authorized
CI batching and an explicit deferred source/scope/owner/recovery record, then
qualify the exact final candidate. Do not reopen source-qualified B1/B2 engineering.
The six-case B2 scientific/default review stays explicitly
deferred and maintainer-owned. B4 can expose exact original records and current
policies while that review is pending; it cannot claim acceptance of new grouping
defaults. Independent B3/B5 work is not blocked by an unavailable reviewer.

The current host has 20 exposed physical cores and 60.516 GiB RAM. Eight-worker
calibration passes the same 95 chemical cases in 23.57 s, versus an earlier
60.42 s serial observation, with about 1.013 GiB peak owned-tree RSS and no owned
swap. This is a warm, nonrandomized selected-cohort observation. Adopt the
[current workstation profiles](TESTS.md#current-workstation-profile) for reviewed
selections. The maintainer's current profile is eight workers and 10 GiB total
owned-tree RSS, with native threads one and a 16 GiB host-available floor. The
69-case LIVE gate passes at 2,432,856,064 bytes peak RSS; measure heavier original
cohorts separately and reduce concurrency when their estimated footprint exceeds
that ceiling.
Historical workload controls retain their original budgets and meanings.

The first live B4 implementation is the [public TcTIM activity journey](pending_proposals/card_bioactivity_exploration.md):
`P52270` → BTS (`CHEMBL1161789`) → retained activity `24815542`
(`IC50 = 33000 nM`) → assay `CHEMBL5138431` → document `CHEMBL5137001` →
original support, paired with inconclusive/missing-value controls. Reuse existing
activity, measurement, assay and literature readers; keep measurement/target-scope
@1 defaults and the opt-in @2 review separate. The current fixture contains the
record, while the older frozen Card does not: do not backfill that historical
Card. The [document-support grain](RISKS_AND_OPEN_QUESTIONS.md#risks) needs honest
presentation before claiming independent document-object lineage. No additional
structural algorithm is implied by the remaining B3 acceptance work.

The live adapter preserves the complete 493-record fixture, exact native policies
and human/agent focus. Its benznidazole control opens the complete 459-link
publication context separately from the molecule's two records. Independent
original saving now has a clean SDK200 capture and a separately versioned inert
verifier. Its full workload and historical compatibility pass the selected
[1,109-case local checkpoint](evidence/bioactivity_saved_checkpoint_20261106.json),
separate from independent researcher/scientific acceptance and the rest of B4.
Previously dispatched corrected-source CI retains
its own scope; queued remote runners do not justify substituting an older green SHA.
Small local commits carry `[skip ci]` at the maintainer's request, with applicable
local gates and an explicit recovery checkpoint for deferred remote receiving.

The committed `276160a` baseline retains that selected 1,109-case checkpoint.
The current bounded B4 increment is the
[shared publication catalog](pending_proposals/card_literature_exploration.md)
over the existing `Card.literature()` and
`Card.explain_literature()` readers. Preserve distinct citations, ECO support,
mentions, curated assertions and measurements, with publication → original
relationship/SourceAssertion/locator → return navigation. Public TcTIM and HsTIM
inputs, the complete 459-link B4 publication and explicit partial/absent/unqueried/
failed controls provide the finite cohort. #148 owns human/agent/saved continuity;
#108 owns bibliography and source lineage. Acquire no articles or metadata for
this slice and invent no document SourceAssertion. The LIVE producer is committed
at `1145ea3` / SDK202 with its selected 1,202-case local checkpoint. Its genuine
original was captured and independently hash-verified before reader implementation.
Independent saved reading and copied receiving pass the
[9,466-case full local checkpoint](evidence/literature_saved_checkpoint_20261107.json);
keep @1–@18 fixed and retain scientific/researcher acceptance separately.
The original and its scope are bound
in the [capture receipt](evidence/literature_live_original_20261107.json).

The maintainer has selected the
[bounded positive/uncertain MolSysMT integration](pending_proposals/structural_journey_acceptance_20261104.md#accepted-assembly-scope--2026-11-06)
as a B3/pre-0.15.0 gate. This resolves the release-scope decision, and all 28
destination cases subsequently pass with MolSysMT available. Remaining B3
transitions and scientific/researcher acceptance remain separate.

Continue authorized profile increments while retaining corrected-source remote
follow-up and the final candidate's exact-source CI/governance obligations.
Postpone another codec experiment, unrestricted source expansion or a new
framework unless a delivered journey demonstrates its need.
Documentation CI is a useful later #112 improvement;
the local warning-fatal docs gate remains in force. Existing #182 identity/glossary
scope enters the first affected path, without reopening qualified #180/#181 work.

B8 remains paused until accepted broad scope, preceding gates and explicit
maintainer resumption. Deck navigation #153, viewer/export #154, videos #155 and
other future directions retain their separate scope and priority.

The [molecule activity-context LIVE checkpoint](evidence/molecule_activity_live_checkpoint_20261107.json)
adds 1,133 distinct selected local passes across owning, shared, native/profile,
historical and copied receiving. Exact source identity joins and supplied target
pins connect the molecule to original groups/records and full publication context.
The clean SDK205 original, corrected SDK208 multi-focal supplement and SDK211
quantity original are now preserved without regeneration. Private object/
restoration predicates and the complete SDK211 instance-graph binding pass their
[206-case selected checkpoint](evidence/molecule_activity_human_binding_checkpoint_20261107.json),
with the test import guard corrected in a
[joined 206-case requalification](evidence/molecule_activity_human_binding_isolation_checkpoint_20261107.json).
The [nine-case real-file checkpoint](evidence/molecule_activity_real_file_checkpoint_20261107.json)
now passes the actual SDK211 file, exact source-operation histories,
transport/resave, fresh inert original replay and six fully rehashed semantic
refusals. Finish complete SDK205/SDK208 human replay, copied receiving and
affected adjacent/historical gates next. That @21/@22 contract
advertises saving and its guarded public round trip passes on its recorded source. Complete original
file replay keeps its earlier red evidence. Exact generic destination replay,
per-graph incoming-anchor verification and retained-machine-request writer
preparation now pass all 44 original/boundary cases, 443 adjacent cases and the
264-case joined private/LIVE gate. All 54 copied molecule cases now pass with a
complete observer footer. The package-data correction, diagnostic artifacts and
composed 9,786-case full local checkpoint pass. Record the code handoff and close
the versioned typed root-return follow-up before declaring this journey complete. The
[confirmed numeric root-return limitation](pending_bugs/molecule_activity_root_selection_equality.md)
now has an exact-origin LIVE correction, with a selected 515-case local checkpoint;
original predicates and the genuine SDK216 saved control retain its observed
older behavior. The corrected clean SDK218 originals now precede the working
independent logical @23/shared @24 binding. Public LIVE saving is restored and
all 69 LIVE cases pass. All 24 original-file cases and the full copied LIVE
consumer also pass. Complete copied exact-origin receiving passes all 254 cases;
the selected checkpoint covers 901 distinct cases. The broader offline scope
is complete: the exact composed passing set covers all
10,050 normally discovered cases, including all 55 historical molecule-file and
417 history/storage/copied-consumer controls on the preceding source epoch.
The [clinical LIVE profile](pending_proposals/card_clinical_exploration.md) is now
implemented and passes its [576-case selected source checkpoint](evidence/clinical_live_checkpoint_20261108.json)
and all 40 copied clinical cases. Clean SDK224 / `66989a4` and its
[genuine complete original](evidence/clinical_live_original_20261108.json) now
precede the independent @25/@26 reader. Its original-file and admission controls
pass in the [805-case selected saved checkpoint](evidence/clinical_saved_checkpoint_20261108.json),
with all 91 copied clinical cases and exact diagnostic wheel/sdist resources.
The [disease association LIVE profile](pending_proposals/card_disease_association_exploration.md)
now implements explicit supplied-context association/indication/condition routes
with source-bound MONDO/MedGen paths and original direction. Its [1,031-case selected checkpoint](evidence/disease_association_live_checkpoint_20261108.json)
and all 43 copied owning cases pass. The clean SDK227
[genuine original](evidence/disease_association_live_original_20261108.json) now
preserves 21 cases with complete human/machine/source and distinct focal-access
graphs. Byte/reference/graph checks pass. Independent @27/@28 saved reading now
preserves original values, source roles, finite requests and actual navigation;
public saving is enabled. The [saved receipt](evidence/disease_association_saved_checkpoint_20261108.json)
owns current local qualification and limits. B6 now has its first
[LIVE variant/isoform tissue-context slice](pending_proposals/card_variant_tissue_exploration.md),
sharing scoped native results with positive/uncertain human/agent/source controls.
Its [LIVE receipt](evidence/variant_tissue_context_live_checkpoint_20261108.json)
owns selected qualification. Its clean SDK230
[genuine original](evidence/variant_tissue_context_live_original_20261108.json)
now preserves 33 complete observed cases, exact actual origins and finite agent
requests; byte/graph and 140 selected/39 copied receiving cases pass. Independent
@29/@30 saved reading now passes its selected local checkpoint over those
immutable bytes with current engines forbidden: all 200 owning and 1,515 adjacent
cases, plus all 200 copied owning cases outside checkout. That receipt retains its
source epoch. The next [natural-variant/mutagenesis profile](pending_proposals/card_sequence_change_exploration.md)
now implements LIVE shared annotation projection with exact source and structural
question scope; its 1,680-case selected source checkpoint and all 44 copied owning
cases retain their source epoch. The scoped question fix passes 49 owning and
1,636 adjacent cases. Its clean SDK234
[genuine original](evidence/sequence_change_live_original_20261109.json) now
preserves 31 cases and all actual source/parent/agent graphs: 146 selected and
38 copied original cases pass. Independent logical @31 / shared @32 reading now
preserves those immutable values, finite requests and distinct actual accesses;
public saving is enabled. The [saved checkpoint](evidence/sequence_change_saved_checkpoint_20261109.json)
owns current qualification and limits. Continue explicitly supplied
Card comparisons and typed biological associations. Those retain their full B6 scope. The 10,050-case receipt does not qualify this changed source.
Both installed routes copy/select the complete owning modules and required
original capsules; actual installed receiving stays open.
The independent saved reader is locally qualified. The broader clinical/disease
and B6 journeys, installed/hosted qualification, B7 acceptance and authorized B8
delivery retain their full scope.

The [protein comparative/association LIVE profile](pending_proposals/card_protein_context_exploration.md)
now exposes retained orthology/cluster and disease/pathway/interaction records,
shared typed selection and exact source/input navigation. Explicit sequence
comparison reuses the existing equal-position rule and requires a supplied capture.
The clean SDK239 genuine original now has independent logical @33 / shared @34
reading and public saving, preserving observed source/question routes and finite
compact requests. The [saved checkpoint](evidence/protein_context_saved_checkpoint_20261109.json)
owns local receiving scope and limits. The next [knowledge/map comparison slice](pending_proposals/card_knowledge_comparison_exploration.md)
now projects explicit native @2 over supplied captures. Typed values, full item
candidate groups, source/state context and exact map pairs remain inspectable.
The clean SDK243 original now has independent logical @35 / shared @36 reading and
public saving. The [saved receipt](evidence/knowledge_comparison_saved_checkpoint_20261110.json)
owns local source/copied/diagnostic receiving; wider B6/B7 acceptance and exact-candidate
gates remain separate. This increment does not resume B8.

## Three remaining closure fronts

The maintainer explicitly postpones the independent/uncoached researcher trial
until after 0.15.0. It no longer blocks that release and remains `not_reviewed`.
The [bounded scheduling decision](pending_proposals/researcher_acceptance_0150.md#post-0150-scheduling-decision--2026-11-12)
keeps its #148/#112 follow-up and candidate-bound release limitation. Scientific,
agent, workload and actual-consumer review retain their scope. This does not
resume B8 or automatically defer the trial for any later release.

The prospective platform scope is now Linux and Windows under
[#194's bounded macOS exception](pending_proposals/macos_support_exception.md).
Review it at every proposed release; restoring macOS needs its actual source and
installed-package evidence. Preserve historical 0.14.0 claims, supported Python
minors and all other acceptance/delivery dependencies. Central registry adoption
is separately pending its owning review.

Use this bounded order to finish the agreed 0.15.0 work. It distinguishes delivered
implementation from actual acceptance and delivery; neither an increasing test
count nor a repeated generic "complete B6" instruction measures release progress.
The broad inventory remains the scope authority. New sources, viewer/Deck/video
products and later long-term stages do not become prerequisites here.

| Front | Concrete next work and exit condition |
| --- | --- |
| Functional integration | The [common request-retention correction](pending_bugs/assembly_machine_request_retention.md) and [chemical-context reading](pending_proposals/card_chemical_context_reading.md) implement the human-root correction, native empty outcomes and source-bound representation/charge/parent/property-method presentation. The [historical presentation contract](pending_proposals/card_orientation.md#historical-presentation-and-resaving) preserves original defaults through resaving. The [preceding local integration checkpoint](evidence/card_integration_checkpoint_20261111.json) retains its unchanged-source offline and copied/diagnostic scope. The [complete recovered baseline](evidence/pre_context_display_fix_full_checkpoint_20261112.json) now closes all 11,514 cases with unchanged production and one explicit retained-writer helper correction. Actual specialist exploration then exposes [molecule context navigation/resave gaps](pending_bugs/molecule_activity_context_display.md); their production correction receives its own selected/genuine-original/copied checks, separate from the earlier full baseline. Use the broad inventory for independent review and candidate qualification. Existing receipts keep their exact scope; independent review may identify consequential remaining gaps. |
| B7 acceptance | Review the actual [protein specialist](evidence/developer_agent_protein_context_observation_20261112.json) and [structural/activity/clinical](evidence/developer_agent_specialist_observations_20261112.json) developer-agent observations, including exposure, source limits and corrected failures. Complete remaining scientific, broader agent, representative workload and real downstream-consumer acceptance. The maintainer defers the independent researcher session until after 0.15.0; it no longer blocks this version and stays `not_reviewed`. Keep the [participant documentation](../docs/content/user/researcher_review.md), [maintainer kit](pending_proposals/researcher_acceptance_0150.md), #148 follow-up and candidate-bound release limitation. The three-Card preparation supplies no independent result. |
| B8 delivery | Use the [delivery readiness worksheet](../devtools/conda-build/release_readiness_0.15.0.md) to collect the missing records. After recorded B7 acceptance and maintainer resumption, qualify exact candidate CI/governance and one staging artifact through the existing installed OS/Python/public-dependency route, freeze the unpublished schema only at its accepted stage, and perform authorized release/promotion/public-install/archive/central-notice steps. Preparation and historical green receipts do not qualify that future candidate. |

The functional and remaining review work can proceed while the researcher trial
is deferred. Other human decisions and remote candidate gates keep their dependencies;
B2 scientific/default review remains explicitly deferred. The kit contains no
participant results and grants no release, schema-freeze or CI-dispatch authority.

## Execution order

The [combined public protein review](pending_proposals/protein_context_review_walkthrough.md)
provides the next B6/B7 handoff: seven existing questions over TcTIM/Q4DV43 and
HsTIM's own context, exact source/back routes, complete finite agent requests and
two original saved sessions. Use its participant/task record for independent
review. Technical execution does not supply scientist, uncoached researcher,
agent task, representative workload or actual-consumer acceptance. Continue the
broad inventory's remaining structural and nature-specific presentation scope;
the B2 and B8 boundaries below remain unchanged.

The block table defines the stable B0–B8 dependencies. The dated
[destination actions](#destination-review-and-next-actions) own the immediate
execution order. The
[broad exploration inventory](pending_proposals/card_exploration_completion_0150.md)
continues to own panel completeness, and the audit owns its findings and evidence
requirements. Detailed historical chronologies do not override this proposed order.

| Block | Work and owner | Dependency and exit evidence |
| --- | --- | --- |
| B0 — Reconcile and preserve | Sabueso #112/#167/#148: inspect exact-source remote verification, protect original evidence and close the small existing component-preview continuation | The bounded preview/encoding closeout is included in qualified `1290201`; retain the failed original source and its receipts. Preserve/reconcile the current checkout and receiving queue through the workstation handoff. Do not reopen completed B0 work or delay independent correctness work for unrelated queue latency |
| B1 — Correct activity interpretation | Sabueso #184/#185, cross-linked to #112 and historical #37 | Opt-in source qualified; current default/ligand/table and @15 packet adoption implemented with explicit original replay. Exact-source technical receiving is qualified at `c5b8af1`; complete independent scientific/consumer review. Preserve source data and genuine saved results; broad activity panels remain B4 work |
| B2 — Make measurement correspondence scientifically explicit | Sabueso #186, cross-linked to #66/#112 | Opt-in measurement @2 and target-scope @2 are technically qualified in `c5b8af1`; original @1/defaults remain. The six-case scientific/default review is maintainer-owned and explicitly deferred. Review copies, supported correspondence, conflicting assay/construct context, missing context and count/vote consequences before explicit adoption or claims of accepted grouping/summary science |
| B3 — Finish bounded structural journeys | Sabueso #173/#148 and applicable integrity owners | Resume remaining region/site/model/instance/assembly transitions from the existing implementation. State precisely what #173 resolves, what source context remains unknown and which physical calculations belong elsewhere. Qualify coherent native/human/agent/saved routes and independent structural examples; source declaration counts never become unsupported physical claims |
| B4 — Deliver the activity and literature journey | Sabueso #148/#112, with literature owners | Builds on B1/B2: protein → molecule → group → measurement → assay/document → original support. Add shared literature views and molecule target/activity context with exact identity joins. Review measured versus derived results, assay comparability, conflicts and missing methods; no unsupported mechanistic interpretation |
| B5 — Complete molecule, clinical and disease profiles | Sabueso #148 and relevant clinical/identity owners | Reuse existing readers for chemical identity/properties/classes, indications/trials and disease terminology/hierarchy/associations. Distinguish clinical citation from outcome, hierarchy from identity, and prediction from measurement; positive and uncertain public examples plus exact saved/agent access |
| B6 — Complete variants and comparative/association profiles | Sabueso #148 and relevant tissue/comparison owners | Reuse existing variant/isoform/tissue/comparison readers with explicit supplied Card context, genomic/reference scope and support. Include biological associations without inventing causality. Qualify missing/foreign/conflicting mappings and historical scope; comparisons never merge entities by similarity |
| B7 — Accept the combined wow experience and consumer usefulness | Sabueso #148/#112; actual consumers own their receiving | Review the full panel inventory and integrate B0–B6 journeys; complete scientific review, correct consequential experience failures and record actual-agent, workload and consumer acceptance. The independent/uncoached researcher trial is explicitly deferred until after 0.15.0, with its unperformed status and release limitation preserved. Qualify compact parity and useful-scale costs, revisit separately authorized private pilots and disposition consequential integrity gaps |
| B8 — Consolidate 0.15.0 | Sabueso release owners and #112; assign the release's own tracking issue at candidate preparation | Only after accepted broad exploration, scientific/usefulness and resource gates, and maintainer resumption of consolidation. Select the final candidate, run exact-source CI/governance and staged installed-artifact gates, freeze only unpublished schema as prescribed, then follow the existing release/promotion/clean-install/archive route |

B0 is an administrative and small-change closeout, not a new optimization project.
It must not postpone B1 for unrelated queue latency. B1 and B2 are bounded
correctness work; a comprehensive audit is not a prerequisite to fixing their
known problems. For B2, missing original methods may prevent a positive comparison;
explicit uncertainty and conservative behavior can still be implemented and tested.

Reconcile the existing #180/#181 integrity receipts and the remaining #182
stored-glossary/versioning/pin prerequisite when reviewing affected input routes.
Do not relabel already qualified corrections as new bugs or adopt a stricter
prototype without its original-data compatibility gate. Any still-reproduced
integrity defect enters the first block that depends on that path.

The [B3 scope review](pending_proposals/structural_journey_acceptance_20261104.md)
now records that pre-implementation acceptance matrix, four actual public
source/native/human/agent/saved journeys and six synthetic counterexamples.
The maintainer has now dispositioned the former undefined physical-reconciliation
requirement as the accepted bounded MolSysMT gate linked above. Its positive and
uncertain cases remain required; the scope decision does not close B3. Continue
independent model/fragment/region work from its original axis/admission contracts.

The [MolSysMT receiving review](pending_proposals/structural_journey_acceptance_20261104.md#existing-molsysmt-capability-review--2026-11-05-utc)
now confirms available assembly/contact tools. Reuse them within qualified source,
identity, unit and workload scope; qualify the source importer through its owner
[molsysmt#563](https://github.com/uibcdf/molsysmt/issues/563) before accepting affected
multi-generator input. A documented builder limitation is not a missing engine.
Integration delivery and the accepted bounded B3 gate retain their own receiving;
the earlier provider review alone cannot establish them.

The [provider correction and bounded public control](pending_proposals/structural_journey_acceptance_20261104.md#provider-correction-and-public-coordinate-control--2026-11-05-utc)
now deliver MolSysMT PR #566, nine final regressions and 467 neighboring cases.
A pinned 1TCD coordinate file builds 3,983 atoms and reproduces 276 C-alpha
contacts under an explicit criterion. This establishes a bounded provider route,
not an admitted link to the old Card: its retained RCSB input lacks revision and
generator data. Current acquisition already asks for revisions. PR #566 was
merged on 2026-11-05; receive the current consumer's exact coordinate/source/
operation correspondence, preserving the
separate knowledge/calculation results and coherent human/agent/saved access.
No shared protocol, production geometry API or B3/release acceptance is adopted.

For B3, define source-supported acceptance before further coding. If an additional
physical reconstruction requires unavailable context or a modeling consumer,
record that boundary and obtain the relevant owner decision; do not repeatedly
extend navigation while leaving the scientific question undefined. A prerequisite
in the accepted broad inventory cannot be silently deferred to declare completion.

## Work carried through every block

These are continuing responsibilities within the sequence, not concurrent heavy
test processes or independent open-ended projects.

### Scientific review and impact

Start the benchmark before changing B1, with independent expected outcomes for the
known counterexamples. Extend it as B2–B6 introduce scientific questions. Follow the
[audit protocol](GLOBAL_AUDIT_20261104.md#method-and-evidence-requirements-for-the-next-audit-pass):
question, exact original input, source/rule versions, supported interpretation,
counterexample, scope, reviewer state and reproduction evidence.

Review first the rules and mappings that feed a delivered answer: identity,
quantities/qualifiers, assay correspondence, structure/numbering, variant/tissue,
clinical/disease and literature support. Pair each positive case with applicable
conflicting, partial, unasked, failed or non-applicable cases. Public TcTIM/HsTIM,
HK2, small-molecule and disease examples complement synthetic adversarial probes.
No benchmark author should simply copy current output as scientific truth.

When a change affects an existing rule, compare original and proposed interpretations
on the same frozen public inputs. Report eligible-record denominators, changed
answers and propagation to actual consumers. Missing primary protocols stay
explicit; scientist review is recorded as pending until a reviewer actually responds.
An unavailable reviewer must not prevent unrelated technical work from progressing,
but it prevents claiming scientific acceptance for the dependent capability.
Define task success, permitted scientific conclusions, assistance reporting and
resource targets before evaluating each benchmark candidate. Record actual results
against those criteria; no universal response-time or satisfaction score is assumed.

### Coherent public API and manageable implementation

For each question, trace one captured scientific answer through its explanation,
human view, compact agent selection, source navigation and original saved reading.
Share current adapters where their semantics agree. Preserve distinct nature-specific
language and scientific requirements. Literal access remains available to all retained
information, including unsupported natures, without being counted as a rich panel.

Use concrete inconsistencies and repeated coordinated edits to select small
refactors. Preserve public argument checks, diagnostics, optional dependency
boundaries and frozen verifiers. Avoid a whole-library rewrite or a new generic
framework before existing journeys demonstrate its need. Review menus, defaults,
empty/error recovery, uncertainty wording and return navigation throughout, then
test their combined behavior in B7.

### Resource safety and responsiveness

Continue #167 from representative whole-session measurements rather than another
codec experiment by default. Separate acquisition, capture, science, preview,
compact selection, save and fresh-process read; include retained history.
Address #174's source-response boundary with visible budgets, explicit completeness
and deliberate override. Check encoded/decoded buffering and resource lifetime;
do not infer memory bounds from compressed size or a ten-row preview.

Select checks through [TESTS](TESTS.md). Use the shared editable Python 3.14
environment and pytest-receptor; inspect CI through gh-run-receptor, using
authoritative GitHub facts for missing details. The former 1 GiB/4 GiB and later migration
512 MiB/6 GiB guards retain their dated control scopes. The destination's
[measured profile](TESTS.md#current-workstation-profile) now permits bounded
eight-worker batches; large historical and independent workload controls remain
separate serial selections until their own resource receiving. More available
cores do not by themselves qualify a wider selection or timing comparison.
Do not provision an extra development environment merely
for isolation; installed-artifact environments are used when qualification needs them.

Maintain owned evidence with its issue and review trigger. Remove disposable
scratch after its last use while preserving active sessions, original capsules,
caller outputs and necessary failure evidence.

### Reporting and publication checkpoints

The A1/A2 bugs and A3 proposal are delivered as #184/#185/#186, with synthetic
reproductions, clear unmeasured prevalence and cross-links. Update them with actual
implementation evidence and reuse existing issues for already owned gaps.
Report additional actionable findings at their owning component.
Protect private material and keep shared contracts in MOLI. Do not turn every
checklist item into a separate issue when a coherent owning issue already exists.

Record a developer-guide checkpoint after every increment, including failed or
incomplete attempts, before beginning the next increment. Finish coherent blocks
with selected checks and reviewable commits. Previously
authorized intermediate main pushes may use the repository's tested-code batching
policy; record any deferred SHA/scope/owner/recovery route. Complete each code
block's final validation with its applicable exact-source CI/governance; batched
intermediate work remains explicitly scoped until that receiving. Packaging, dependency,
migration and integration gates retain their immediate requirements. Update public
receipts only after checking actual evidence; an older green run does not qualify
new bytes. Review and intentionally restart any paused automation before allowing
it to edit public comments.

## Vertical pilots and cross-component coordination

Revisit the public benchmark first, then perform a read-only inventory of the
private pilots and retained original results at the relevant question checkpoints:
after B1/B2 for activity semantics, after B3 for structure scope, and in B7 for the
integrated platform use. Compare original results under their original rules with
any explicitly new interpretation; do not rewrite pilot checkouts or conclusions.

Use existing authorization only within its actual provider/payload limits. Saved
reading does not authorize new acquisition, and old approval does not authorize
additional providers or molecular identifiers. Prepare a bounded acquisition scope
only if original retained inputs cannot answer a necessary question. Keep all
pilot artifacts, findings and unpublished aggregates private; public reports describe
generic component behavior or use independently public fixtures.

Nextia owns Evidence and discovery interpretation. MOLI owns platform recording
and shared contracts; the existing Recorda receiving PR and consumer acceptance
must be rechecked for their actual current state. MolSysSuite owns modeling and
geometric work. A ready producer does not establish a consumer's accepted use.
External review/access blocks only the dependent task, while independent work in
the sequence continues. Retain a named owner and next review trigger for each wait.

## Immediate next bounded correction

The native interval journey now returns64 retained experimental items on the
original public Q8WZ42 Card. Its complete session save exposes repeated display
state and failed the original SDK183 memory/decoded budgets. Continue
[#167's measured scientific-session persistence correction](pending_proposals/shared_link_support.md#native-scientific-session-state-repetition--2026-11-05)
with explicit resource bounds and preserved earlier meanings before accepting the
full B3 journey. The [shared-value candidate](pending_proposals/shared_view_state_persistence.md)
now passes local complete 64-item save/read/resave at 360 MiB peak owned RSS, one CPU
and zero owned swap, with unchanged physical defaults. All 1,042 selected local cases now pass, including
old scientific/nature and copied-consumer compatibility. Committed-SDK
receiving also passes; exact-source hosted qualification remains pending.
Query correctness, small
saved controls, metadata-only persistence
and complete-session workload acceptance remain distinct. Do not raise global
limits or drop content to obtain a passing measurement.

## Planning estimate — 2026-11-05

This dated estimate is retained as planning history; use CHECKPOINT and the
completion ledger for current delivery and acceptance states.

At the maintainer's request, the engineering estimate at that time was **60–65% of the
complete agreed 0.15.0 scope implemented/progressed**, with **35–40% remaining**.
This is an approximate judgment across the blocks, not a measured completion
score, elapsed-time forecast or release admission criterion. Confidence is
limited by unfinished broad panels and the corrections that independent review
may require. Do not count tests, commits or small structural slices as equal
units of release progress.

Common human/agent/literal/support/history foundations are substantially advanced;
B3 structural journeys are advanced but open. The main remaining implementation
is B4–B6's rich activity/literature, molecule/clinical/disease and variant/comparative/
association integration. B1/B2 scientific acceptance, B7's combined researcher,
agent, workload and private pilot acceptance, and B8's candidate/installed/release
qualification remain separate unfinished work. The maintainer-owned B2 review is
still deferred. Deck navigation, a visual application and video generation remain
separately scheduled projects, outside this denominator.

Revise this estimate when a broad block reaches an acceptance checkpoint or its
scope changes; retain concrete delivery/acceptance states in the inventory below.

## Completion ledger and release boundary

After every increment, update CHECKPOINT and any affected feature contract or
broad panel inventory in the same coherent change. Record actual source/input
identity, selected gate results and resource limits, remaining acceptance and the
next action. Update this plan's starting state, owning issue handoff and relevant
risks/decisions when the increment changes them. Keep incomplete work and failed
receipts explicit; the next increment must not assume they passed.
Keep one status per deliverable: pending, implemented, locally checked,
source-qualified, scientist/researcher accepted, installed-qualified or released;
record separate statuses where those dimensions differ. Do not add overlapping
test counts or reuse a previous checkpoint for later changed code.

| Acceptance dimension | Evidence required before claiming the relevant work complete |
| --- | --- |
| Scientific integrity | A1/A2 corrected and qualified, A3 policy explicit, consequential findings dispositioned, assumptions/uncertainty visible and source support preserved |
| Broad Card design | Every required row in the accepted inventory has its nature-specific scientific route and applicable human/agent/navigation/saved coverage |
| Required wow experience | The criteria above are demonstrated across public nature-specific journeys; observed researcher feedback and fixes establish explicit human acceptance under #148 before B8 |
| Human and agent usefulness | Independent scientific question review, uncoached researcher task results and agent completeness/cost evidence; unresolved dependent acceptance remains visible |
| Workload and robustness | Representative input/history sizes, declared resource/latency scope, visible refusal/override, malformed-input checks and cleanup evidence |
| Integration | Retained pilot review privately recorded, actual consumer receiving or explicitly owned external limitations, no project conclusions imported as Knowledge |
| Delivery | Final candidate CI/governance, required installed OS/Python/dependency closure and the staged publication evidence; earlier code receipts remain separate |

The audit's fifteen areas remain a coverage map. Close risk-prioritized gaps that
affect this release's behavior, qualify the scope examined and retain the rest as
owned follow-up. No exhaustive scientific or security certification is promised.

Keep separately scheduled: [Deck navigation #153](https://github.com/uibcdf/sabueso/issues/153),
[document export/interactive viewer #154](https://github.com/uibcdf/sabueso/issues/154),
[video presentation #155](https://github.com/uibcdf/sabueso/issues/155), peptide
scientific expansion, broader literature extraction, deferred provider adoption
and local mirrors. The [Swiss-Prot coverage audit #164](https://github.com/uibcdf/sabueso/issues/164)
remains a source-utilization review; take an immediately relevant integrity fix
into the owning block, without making unrestricted source expansion its prerequisite.
These directions do not enlarge the accepted 0.15.0 scope. The maintainer now
selects a bounded #153/#154 slice as the [0.16.0 product objective](pending_proposals/interactive_exploration_0160.md);
platform/technology selection remains the next discussion. Broader export, video
and other directions keep their separate future scope and actual dependencies.

## Immediate next work session

This sequence belongs to the November checkpoint. For current work use
[Current priorities](#current-priorities).

1. Preserve committed checkpoint `276160a` and its selected 1,109-case original
   bioactivity receiving. Follow [the current action plan](#destination-review-and-next-actions)
   with applicable local gates and authorized CI batching; retain remote recovery
   and exact-final-candidate obligations. Completed migration and correctness
   work do not re-enter the implementation queue.
2. Preserve
   genuine #167/#191 controls and their earlier membership; do not reimplement
   completed persistence/filter work or substitute smaller historical controls.
3. Continue from the complete local shared-literature saved-reading checkpoint
   and its preserved clean SDK202 originals to molecule-target activity context.
   Continue remaining B3 routes after its passing 28-case finite MolSysMT gate,
   and the complete B4/B5 journeys, then B6.
   Use the broad inventory as the completion checklist and obtain human/scientific/
   agent/workload feedback throughout. B2 review remains explicitly deferred.
4. Obtain actual combined B7 and consumer acceptance before any decision to resume
   B8. This plan does not authorize a release, schema freeze or staging.
5. Continue the accepted semantic/temporal, interoperability, scientific/source
   and separately scoped product stages through the
   [six-stage program](#accepted-six-stage-program), with a developer-guide
   checkpoint after each increment and explicit dependency/acceptance limits.
