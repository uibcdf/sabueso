# Sabueso — Tests and Quality Gates

## Check captured navigation and source scope

Use the [inverse lookup controls](../tests/core/test_knowledge_store_offline.py)
with the Deck exploration, saved Deck, PDB entity Deck and
[1TCD replay](../tests/core/test_pdb_entry_replay_offline.py) suites.
Check assembly generation, occurrence, component and operator binding,
the [assembly Tile](../tests/explorer/test_pdb_assembly_tiles_offline.py),
legacy glossary integrity, qualifier parents, disease identity coverage
and [Foldseek](../tests/tools/test_foldseek_offline.py). Include the
[Card search](../tests/core/test_card_exploration_offline.py), shared values,
exploration transport and mixed-topic repeated save checks.

For the [workload observation](CHECKPOINT.md#captured-navigation-and-source-scope-2027-01-02)
run `python devtools/measure_card_exploration.py <new-directory> --repeats 3`
for the agent. For the human route use the frozen input below and a fresh
explorer per sample. Compare the two scopes using a new disposable path
each time. Time save and verified read separately, excluding setup and
inspection. Exclude one warm-up per scope and take three medians.

```python
import json
from pathlib import Path
import sabueso as sab
from sabueso.core.card import Card

card = Card.from_dict(
    json.loads(Path("temp_data/frozen_cards/schema_0.3.9__P52270.json").read_bytes())
)
explorer = card.explore()
if mixed:
    for topic in ("structures", "coverage", "sources"):
        explorer.view(topic)
    explorer.answer("ligand_site_comparisons")
view = explorer.view("quaternary_structure")
receipt = view.save(path)
saved = sab.read_exploration(path, expected_digest=receipt["bundle_digest"])
assert saved.view_ref == view.view_ref
assert saved.native_payload == view.native_payload
assert saved.validation["integrity"] == "verified"
```

Use `mixed = False` and `mixed = True` with a fresh `path`. Count logical
records after unpacking the shared-value envelope with
`sabueso.core.card_exploration_shared_values_v1.unpack` for format @13.
Record file bytes before unpacking. These timings are observations only.

To isolate the representation cost, take the mixed view before saving.
Use `_prepare(view)` from `sabueso.core.card_exploration_storage` to obtain
the logical bundle. Compare the UTF-8 lengths of its canonical JSON and
that of `_seal(pack(logical))` using `pack` from the shared-value module.
Unpack the sealed representation and check canonical equality with the
original logical bundle. This diagnostic requires the separate public
save and verified read above for scientific admission.

## Check source integrity and local distribution

Run the retrieval integrity, ChEMBL acquisition, scoped assay and
source ceiling suites. For attribution and terms include the packet
terms, refresh scope, property history and source registry checks.
Exercise [the shared bundle verifier](../tests/tools/test_shared_data_offline.py)
on synthetic inputs and run `python devtools/verify_shared_data.py`
against the active site profile.

For the optional [type experiment](ARGUMENT_CONTRACTS.md#optional-type-checking-on-thresholds)
use an interpreter with beartype available. Check the wheel and sdist
from an isolated source tree with `python -m build --no-isolation`.
Verify `License-Expression: MIT`, `License-File: LICENSE` and the
unchanged licence bytes in both artifacts. See the
[work order](CONTINUATION_PLAN_20261104.md#source-integrity-and-local-distribution).

## Check the reading digest, assay context and original inputs

Run the [reading controls](../tests/core/test_reading_assays_offline.py)
with the [store transfer](../tests/core/test_protein_reading_offline.py)
and [assay review](../tests/core/test_ligand_assay_offline.py). Compare
the narrow and full results on the same reading. Check the original
digest independently of the stored value, mutate the caller's inputs
and the returned rows, and check both an incorrect pointer and a
floating-point substitute. Follow the suggested PMID and endpoint from
CHEMBL5198783 to both 13 µM records without changing the first selection.

For the [ten checks](CONTINUATION_PLAN_20261104.md#ten-issue-checks)
include the Deck envelope, typed Card comparison, ligand investigation,
retained filter, relationship, measurement correspondence and public
PubChem BioAssay suites. Repeat the reading workload when changing
the storage or query route.

## Reopen original entries and protein readings

Run the [PDB replay controls](../tests/core/test_pdb_entry_replay_offline.py)
with the construct comparison, deposited compounds, positions and protein
reading suites. Check the shared 1TCD snapshot and the 1SUX BTS identity
after a producer change. Reject a changed rule, missing producer, changed
chain and inconsistent application. Check the independent declaration
mismatch separately.

```bash
python -m examples.user_journeys.python_review_routes
python -m examples.user_journeys.reading_workload
```

Run each from the root with [shared data](README.md#shared-development-data).
The first checks the original kit, the MolSysMT selection and a second
interpreter with a new store. The workload compares repeated results and
reports elapsed seconds without enforcing hardware-specific thresholds.
Keep these checks separate from independent researcher acceptance.

## Compare an assay with the deposited chains

Run the [construct reading controls](../tests/core/test_reading_constructs_offline.py)
with the [variant controls](../tests/core/test_reading_variants_offline.py)
and the construct comparison and site placement suites. Check one BTS
instance across both 1SUX chains, the absence of a 1TCD placement and
the independent synthetic substitution in both copies.

```bash
python -m examples.user_journeys.ttr_constructs
```

Use the [shared data](README.md#shared-development-data) for both
TTR archives. Verify the entry graph, revision, three substitutions
and the nine contacts per deposited ligand instance.

## Verify the variant sequence in a saved assay

Run the [variant checks](../tests/core/test_reading_variants_offline.py)
with the assay, protein reading, position, annotation and ligand placement
controls. The labelled synthetic examples exercise full sequence comparison,
missing fields and disagreements. Use the [TTR archive](TTR_LIGANDS_20261229.md#reproduce-the-comparison)
for the public source replay.

```bash
python -m examples.user_journeys.ttr_variants
```

Verify the three labelled tafamidis Kd rows, the original descriptions,
chain interval and variant citations. Compare the two substitutions on
the complete direct selection with the [checkpoint](CHECKPOINT.md#check-the-assay-sequence-and-the-chain-numbering-2027-01-01).

## Trace each assay across a saved protein comparison

Run the [saved assay checks](../tests/core/test_reading_assays_offline.py)
with protein readings, ligand extension, profiles, assay review, table
display and argument contracts. Check direct citations, original units,
supported PMIDs, missing conditions, rejected pointer changes and the
difference between an empty selection and a profile with sites only.

```bash
python -m examples.user_journeys.paired_assays
```

The [offline example](../examples/user_journeys/paired_assays.py)
blocks sockets and reopens two revisions. Verify the four TcTIM IC50
rows and one human TIM row against the [checkpoint](CHECKPOINT.md#follow-the-assays-of-one-chemical-form-across-proteins-2027-01-01).
Check the separate BTS site support and recover each original assay.

## Read a protein position and verify the local copy

Run [position controls](../tests/core/test_protein_positions_offline.py)
with molecular queries, site and interface properties, ligand readings,
site effects, mutations, protein tables and argument contracts.
Check reordered and repeated inputs, positions outside a fragment
or selection, unassigned and ambiguous copies, missing annotations,
stale references and changed pairs. A repeated stored group retains
its original item index.

```bash
python -m examples.user_journeys.protein_positions
```

This [example](../examples/user_journeys/protein_positions.py) blocks
network access. Verify the [four group indices](CHECKPOINT.md#from-a-reference-position-to-each-observed-copy-2026-12-31)
and check the names with MolSysMT. Reopen both readings, recover
the exact variant statement and confirm that the two positions are
paired only by the declared map. The [synthetic site claim](../tests/core/test_site_effects_offline.py)
also checks preserved units and the original citation.

## Compare chemical coverage before and after acquisition

Run [reading ligand tests](../tests/core/test_reading_ligands_offline.py),
the protein reading, molecular query, ligand profile and enrichment
modules and both enzyme compound modules. Cover conflicting full
keys, failed and missing records, repeat protection, group order,
position pairs and revision pins. Validate the fixture inventory
and source catalogue when modifying the component inputs.

```bash
python -m examples.user_journeys.ligand_coverage
```

This [two-pass example](../examples/user_journeys/ligand_coverage.py)
blocks sockets. Expect partial provider warnings on the first pass
and three unresolved BRENDA compounds. Check the [denominators](CHECKPOINT.md#chemical-coverage-of-paired-protein-readings-2026-12-31)
on the reopened revision. The original revision must retain its packet
and role indices. Repeat the independent transfer below with one
additional shared CCD record (GOL). Serialize a second plan for
`pdb.ligand:NA` as JSON. In the second process, apply that plan to the
verified import using `FixtureCCDClient("temp_data/tim_comparison")`
with the path resolved from the checkout. Check the prior snapshot
in `ligand_changes`, the acquisition trace prefix and the recovered
human TIM citation.

## Transfer and reopen an original protein reading

Run [the composite reading controls](../tests/core/test_protein_reading_offline.py)
and the mixed Deck cases in [molecular queries](../tests/core/test_molecular_query_offline.py)
and [ligand profiles](../tests/core/test_ligand_profiles_offline.py).
Keep [packet scope](../tests/core/test_packet_terms_offline.py),
[terms](../tests/core/test_terms_offline.py), [knowledge storage](../tests/core/test_knowledge_store_offline.py)
and [request coverage](../tests/core/test_scoped_assays_offline.py)
in the focused run.

Repeat the protein example below with sockets blocked. For an independent
transfer, call `record(store, Path("temp_data"))`, load the returned pin
and export with `to_jsonl`. Start another interpreter outside the checkout.
Import the file with its independently retained logical digest into a new
store. Check the whole digest, role indices, separate assay records, units
and original statement. Reject a changed answer or member order before
writing. Confirm that JSON values from the older format still open.
The [user guide](../docs/content/user/protein_questions.md#how-can-i-move-the-reading-to-another-workspace)
has the public calls. Remove both disposable stores and the export after
the check.

## Questions crossing molecular inputs

Run [the paired reading](../tests/core/test_protein_reading_offline.py),
[scoped provider controls](../tests/core/test_scoped_assays_offline.py)
and [reverse lookup](../tests/core/test_direct_chemical_links_offline.py).
Check packet and Card differences, tile and store pins, enrichment and
refresh, provider traces, the public property census and both ligand
tables. Include native group order, unsupported chemistry, site
changes, interface correspondence and catalytic comparisons.

```bash
python -m examples.user_journeys.protein_questions
python devtools/verify_shared_data.py
python -m devtools.qualify_tim_interface
python -m examples.user_journeys.selected_assays
```

The first command needs only the checkout fixtures. The last two require
the verified local sources. Check the two target denominators,
selected AIDs, reverse target IDs and original activity digest. Confirm 248 and 249 matched positions on
the two chains, six overlapping chain-position observations and both
entry-level recurrence candidates. Leave the operator gap explicit.

## Three protein questions and selective acquisition

Run the [assay](../tests/core/test_ligand_assay_offline.py),
[site](../tests/core/test_reported_sites_offline.py),
[mutation](../tests/core/test_site_mutations_offline.py) and
[direct report](../tests/core/test_ligand_profiles_offline.py)
controls for the table and persistence routes. Check the original
reading before and after reopening. For a change in provider access
include [BindingDB](../tests/core/test_bindingdb_acquisition_offline.py),
mirror, refresh and attribution checks. Preserve the complete
inventory in the capture and the acquisition ID on each use.

Verify the [shared files](README.md#shared-development-data) before
replaying [EGFR](BINDINGDB_EGFR_20261231.md) and the [three questions](../examples/user_journeys/research_questions.ipynb).
Use a fresh kernel with source transport blocked. Inspect the
reopened source assertions and the bibliographic use for the 9.3 nM
reading. The worked example and the independent review have separate
acceptance criteria.

## Split references and targeted ligand readings

Run the [2V5B tests](../tests/core/test_card_find_in_offline.py) with
construct comparison and molecular query tests when changing the native
axis. Check the complete model, exact fragment, conflicting declarations
and reopening. For ligand changes run the assay, profile, report, site
and placement tests. Check source text and units on both tables, including
excluded rows, and agreement across native copies.

For the large target and the separate recurrence evaluation, verify the
[shared inputs](README.md#shared-development-data) and follow the
[TTR replay](TTR_LIGANDS_20261229.md#reproduce-the-comparison) and
[ProtCID check](pending_proposals/protcid.md#tim-chain-cluster-replay).
The TTR control compares the focused result with both the full Deck and
its retained Card. The ProtCID check uses only the pinned TIM download.

## PyUnitWizard adoption

Use the [quantity tests](../tests/core/test_quantities_offline.py)
and quantity checks with dependency preflight, staged-install,
bioactivity, ligand, argument and molecular system controls. Verify
the imported provider path and version outside the checkout. Exercise
both Pint and the optional `quantities` backend when installed.
Check scale against stored values in the original order and inspect
the source units. The development preflight reports the pending
provider. The release preflight must refuse until the exact public
artifact is verified under [#184](https://git.uibcdf.org/MolI/sabueso/issues/184).

## Independent Python review

Run [the public input rehearsal](../tests/core/test_python_researcher_review_offline.py)
with ligand profile and molecular system journey controls. Verify the
manifest and load from a separate working directory with sockets blocked.
Check both IC50 records, the Kd, the two copies, exact source reopening
and file tampering. Use the [observer guide](pending_proposals/python_researcher_review.md)
for the pending human session.

## From a direct query to a saved Deck

Run the [1TCD journey](../tests/core/test_molecular_system_query_journey_offline.py)
with the HTTP, retrieval integrity, archive, acquisition, PDB entity Deck,
direct property and refresh controls. Serve public bytes at the transport.
Check original response references, hashes and times across four client
operations per call. Require zero new attempts on reuse, recovery after a
503, replay of the failure and exact reopening after a fresh Card build.

## Python and notebook previews

Run [the preview checks](../tests/core/test_subject_preview_offline.py)
alongside the knowledge state, property catalogue, molecular query,
PDB entity Deck, Tile transition and stored membership controls.
Check the [notebook](../examples/user_journeys/first_look.ipynb)
in a local kernel with source access blocked. Confirm both MIME
representations, the separate scopes for deposited chains and native
molecules, and readable property names at narrow notebook widths.
Keep executed outputs outside the tracked notebook.

## Ligand assay context

Run the [comparison](../tests/core/test_ligand_assay_offline.py)
and [archive](../tests/core/test_chembl_acquisition_offline.py)
controls with the protein table, ligand, site effect, measurement
identity, schema, migration and fixture checks. Repeat the
[TcTIM comparison](GLOBAL_AUDIT_20261229.md#which-conditions-are-structured)
without network access. Verify empty and omitted fields, pinned old
and new projections, altered assertions and citations, repeated copies,
unit conversion, bounds, shared values and deposit separation.

For [human transthyretin](TTR_LIGANDS_20261229.md), run the
[chemical identity acquisition](../tests/core/test_chemical_identity_acquisition_offline.py),
[ligand report](../tests/core/test_ligand_report_offline.py) and
[profile](../tests/core/test_ligand_profiles_offline.py) controls.
Check the input with `python devtools/verify_shared_data.py`. Repeat
the example with sockets blocked. Verify both lookup times, rejection
of conflicting compound records, unlabelled variants, site scope and
matching Card and Deck references after reopening.
Compare `review_assays()` by relationship ID on both ligand tables.
Check exact PMID selection, paired and unpaired descriptions, different
tested forms, missing and unverified text, original units and escaped
output. The [example](../examples/user_journeys/ttr_ligands.py)
exercises the two papers with distinct measured interactions.

## Compound coverage

Run the [ExpansionRx](../tests/core/test_expansionrx_offline.py),
[compound observation](../tests/core/test_compound_observations_offline.py)
and [ligand report](../tests/core/test_ligand_report_offline.py)
tests alongside the clearance selection below. Include ChEMBL, PubChem,
source access, acquisition and archive controls. Check all raw cells,
strict limits, unit conversion, partial coverage, target separation,
source references, page boundaries and socket-blocked replay.
Repeat the [TcTIM counts](GLOBAL_AUDIT_20261229.md#reproduce-the-capture)
with and without the supplement. The separate [public controls](CHECKPOINT.md#compound-coverage-and-tctim)
need network access on initial capture only.

## Liver microsomal clearance

Run the [clearance tests](../tests/core/test_microsomal_clearance_offline.py)
with the [compound tables](../tests/core/test_solubility_tables_offline.py),
SAMPL7 pKa, partition, molecular query, arguments, native recognition,
direct property, catalogue, acquisition, attribution, quantity and
retrieval tests. Confirm each of the 22,854 source cells, strict bounds
at zero, repeated structures, missing species, source integrity, filter
scope, guide options and citation indices. Run the
[offline example](../examples/user_journeys/molecule_properties.py),
generated census and registry checks and strict Sphinx build. When
qualifying acquisition, repeat the [E-0010600 control](CHECKPOINT.md#liver-microsomal-clearance)
using a retrieval archive and block sockets during replay.

## SAMPL7 pKa

Run the [pKa controls](../tests/core/test_sampl7_pka_offline.py)
with the [compound tables](../tests/core/test_solubility_tables_offline.py),
[partition controls](../tests/core/test_partition_distribution_offline.py),
property catalogue, direct and native reads, acquisition, archive,
fixture and documentation checks. Verify both inputs independently
and together. Exercise a reordered table, a mismatched SEM, missing
and changed files, an inconsistent structure lookup, partial coverage
and citation indices. Check the 20 means, two strict limits and two
extrapolations. Preserve the three-file path for prior properties.

## Chemical stability in buffer

Run the [SAMPL7 and ExpansionRx tests](../tests/core/test_solubility_tables_offline.py)
with the [solubility regression set](#solubility-tables). Check the 22
experimental IDs, original percentages, PyUnitWizard conversions,
separate protocol assertion, missing temperature and citation indices.
Check an unassigned graph, a missing match, a modified release and an
empty archive. Request both SAMPL7 columns together and require one
fetch per file and one structure confirmation on a captured Card.
Repeat the [public example](../examples/user_journeys/molecule_properties.py)
offline and compare the live SM26 capture with socket-free replay when
qualifying acquisition.

## SMILES multiplicity and native compound reads

Run the [ibuprofen controls](../tests/core/test_partition_distribution_offline.py)
and [solubility tables](../tests/core/test_solubility_tables_offline.py)
with native recognition, molecule finding, PDB entity Decks, Tile transition,
deposited components and definitions, named compound types, chemical
links and the molecular system query journey. Check v2 aromatic input,
independent RDKit graphs, inferred aromaticity, missing support, bond
axis changes, explicit SDF orders and persistence. If the provider only
returns older readiness data, qualify the integer route separately.

## Solubility tables

Run the [solubility checks](../tests/core/test_solubility_tables_offline.py)
alongside the partition, property census, direct lookup, small-molecule
enrichment and native recognition controls. Check both inequalities,
blank and repeated rows, exact joins, independent source access,
corrupted input files, source citations, failed admission and offline
replay. Verify acquisition and attribution, fixture delivery, quantities,
schema and documentation. The [example](../examples/user_journeys/molecule_properties.py)
uses frozen data. Repeat the [index comparison](pending_proposals/compound_properties.md#solubility-controls)
when changing the screening rule, provider normalization or source bytes.

## Experimental partition and distribution

Run the [partition controls](../tests/core/test_partition_distribution_offline.py)
with the [compound checks](#follow-up-options-on-compound-readings), direct
chemical links, argument contracts, source acquisition, attribution,
fixture licensing and delivery. Exercise the exact release and a changed
byte, public CIDs 3672 and 243, missing and conflicting matches, a stereo
control and archive replay. Require both pH 7.40 rows, the complete four
rows before filtering and eight logPN/logPI readings on ibuprofen.
Check four pKa occurrences even when logD is filtered by pH. Require
separate support for each occurrence, the literal repetition index and
no borrowed experimental conditions. Compare an explicit SDF selection
with the Card, including repeated indices. For trimethoprim (CID 5578),
retain both reported types, the one cited code list and the three
blank references. Keep all four deposit citations.
Recheck the generated census, source catalogue and strict documentation.

## Follow-up options on compound readings

Run [molecular enrichment](../tests/core/test_molecule_enrichment_offline.py)
with the [property discovery controls](#property-discovery-and-request-coverage),
molecular knowledge state, direct lookup, native recognition and terms.
Exercise all registered properties on minimal and enriched Cards before
and after reopening. Check missing links, failed requests, conflicting
CIDs, exact plan options and separate client inputs. In the
[compound example](../examples/user_journeys/molecule_properties.py)
block sockets, check both vincristine logP methods and recover both
caffeine rows with units, conditions and citations. Require the unfiltered
reading to retain every row. Run the registry and delivery checks for
changes to candidate metadata.

## Follow-up options on protein readings

Use the [selective](#selective-ligand-deck-planning) and
[incremental](#incremental-ligand-decks) controls with the catalogue
and both ligand tables. Run the [affinity example](../examples/user_journeys/affinity_sites.py)
with sockets blocked. Test the same filtered question before source
acquisition, with BTS retained, after a failed batch and on reopening.
Require the exact record lists, no repeat of checked components and
unchanged Card and Deck pins. Include excluded sources, label mismatches,
competing identities and repeated native copies.
For PDB coverage, verify both tables on the initial, single-entry and
all-entry captures. Include a failed request, a missing fixture, legacy
field omission, null and empty collections, altered support, repeated
and mixed subjects, and a reopened Card and Deck. Use the
[public P52270 control](GLOBAL_AUDIT_20261229.md#all-seven-pdb-entries).
Run the fixture, registry and deposited measurement checks with it.

For [site exclusions](PUBLIC_API.md#observations-excluded-by-site)
compare the first three examples against the original answer with
only the site filter removed. Check empty and partial results, repeated
copies, multiple captures, unverified citations and unsupported units.
Run the optional [notebook](../examples/user_journeys/first_look.ipynb)
section offline. Confirm the final Kd has the same support as the
initial excluded assay and that the component inventory stays separate.

## Compact protein tables

Use the ligand profile gates below and the [flat table tests](../tests/core/test_tables_offline.py),
[property catalogue](../tests/core/test_property_catalog_offline.py) and
[activity tests](../tests/core/test_enzyme_activity_offline.py).
Check full columns and units on export, independent copies, escaped
notebook text and the distinction between original coverage and a
filtered selection. Reopen the [public example](../examples/user_journeys/reported_sites.py)
and compare the rows and selection details. The [API review](GLOBAL_AUDIT_20261228.md)
records the broader offline comparison.

## Ligand profile table

Run the [profile tests](../tests/core/test_ligand_profiles_offline.py)
with table, argument, site, assay, activity, kinetic, direct lookup,
placement, query and quantity controls. Check the
[BTS walkthrough](../examples/user_journeys/reported_sites.py) after
reopening. The four rows share a profile with two sites. Only two rows
are direct assays. Compare the partial and complete ligand Decks on
the lone Kd. Check conflicting keys, repeated copies, unavailable
sources and quantities in incompatible units. Include
[synthetic kinetic experiments](../tests/core/test_ligand_effects_offline.py)
with multiple constants on a participant, an ambiguous assignment,
a mixed complex and an unassigned turnover rate. For an authorized
SABIO-RK replay, the compound check below compares the projected rows
with each original entry, participant and parameter index.

## SABIO-RK compound identities

Run the [synthetic checks](../tests/tools/test_sabio_compounds_offline.py)
with the kinetic reader, ligand profiles, ligand effects and supplement
tests. Include the molecular identity, direct getter, archive, terms,
argument, schema and source registry checks. Cover native and cited keys,
changed charge, competing and foreign IDs, transport failures, missing
replay, empty keys, catalysts and changed assertions. Check shared CIDs once
per request. Reopen the supplemented Deck and verify each role, assigned
constant, site scope and source pin.

For an authorized internal check after reviewing the
[HITS terms](https://sabiork.h-its.org/ui/terms), use
`python devtools/qualify_sabio_rk.py --record --compounds <new.sqlite>`.
The compound check also reads the nine cited ChEBI IDs of 20046 in one
batch to compare full InChIs. The production Deck skips that diagnostic.
Repeat without `--record` to block sockets. Original page-only archives
remain usable without `--compounds`. See the [controls](CHECKPOINT.md#sabio-rk-participant-identities).
Keep the temporary archive outside Git and remove it after validation.

## BRENDA compound identities

Run the [compound tests](../tests/tools/test_brenda_compounds_offline.py)
with the BRENDA EC, role and synonym modules. Include the profile,
ligand effect, activity, site, supplement, molecular identity, archive,
argument and source gates. Check the original 80996 link and all three
ambiguous compounds, an unbound structure, nonstandard or conflicting
descriptors, a cut, a foreign ID and a failed request. Check the
three-record selection before adding 80996, a repeat after reopening,
conflicting anchors, damaged support and separate role and assay citations.
Run the [walkthrough](../examples/user_journeys/reported_sites.py),
source registry, fixture delivery, schema and Card shape checks.

## Ligand profiles

Run the [profile tests](../tests/core/test_ligand_profiles_offline.py)
and the [offline example](../examples/user_journeys/reported_sites.py).
Include the reaction links, site effects, reviewed passages, deposited
measurements, ligand effects, placement, enrichment, direct lookup and
property modules. Check record separation without a chemical bridge,
conflicting anchors, unverified observations, per-item citations and
reopening. Test both the single-accession scope and repeated selections
of the verified deposit. Verify that the entry is read once and that a
companion column keeps its requested scope.

## RCSB entry measurements

Run [the entry measurement tests](../tests/core/test_deposited_measurements_offline.py)
with the molecular query, direct property, catalogue, structure acquisition,
archive, contact, site, terms, enrichment and schema modules. Check 1SUX and
1TCD, the exact previous query, pinned replay in a mixed archive, repeated
components, malformed rows, contradictory units, missing contacts, damaged
support and agreement after SQLite and JSONL reopening. Verify the direct
BindingDB count stays at 17 and a missing comparison symbol stays null.
Run the fixture, source registry, property, schema and shape checks.

## SIGNOR activity statements

Run the [protein controls](../tests/core/test_regulatory_relations_offline.py)
and [native reader](../tests/tools/test_signor_offline.py) with the
enzyme activity, enrichment, argument, direct lookup and catalogue tests.
Check AKT1 in both directions, the human TIM quantity statement, the
unsupported TcTIM taxon and a synthetic self relation. Reject mismatched
empty replies, zero-byte responses, stale support and missing rows.
Check source reuse, pruning, refresh, capture replay, stored Cards and
coverage across complete historical catalogues. Include schema, shape,
registry, fixture and generated property checks after storage changes.

## Reviewed site links

Run [the passage tests](../tests/core/test_site_effect_links_offline.py)
with the site effects, enzyme activity, mutation, ligand, argument,
catalogue and molecular query modules. Include ChEMBL mapping, schema,
pruning, curation and storage tests when changing the retained support.
Check both BTS records independently, a missing ligand Deck, damaged
source records, a conditional change outside the contacts and multiple
passages at one site. Reopen both captures and apply the claims on a
fresh build. All example passages in these tests are synthetic.

## Reported sites and ligand context

Run the [native notebook](../examples/user_journeys/native_sites.ipynb)
and the [CLI check](../tests/core/test_molecular_system_query_journey_offline.py)
with external access blocked. Compare every placed group to MolSysMT.
Check the sequence-only candidate, assignment without a map, conflicting
assignments, repeated slots, synthetic reference gaps, missing coordinates
and fragment-local indices. Reopen the PDB Deck with the original
coordinate file and compare complete placement rows and explanations.

Run the [site table checks](../tests/core/test_reported_sites_offline.py)
with the native placement, site overlap, ligand site, site mutation,
curated engagement, ROAD, Q-BioLiP, argument, property census and table
modules. Check a repeated 1TCD selection and both chains of 1SUX, including
partial selections, the ligand copy and the independent residue numbering.
Keep the two ATP labels, unassigned polymers, insertion codes, negative
numbers and unsupported statements in the controls. The
[walkthrough](../examples/user_journeys/reported_sites.py) must reopen
the protein and ligand Deck offline, retain both BTS measurements and
keep the ChEMBL assay action separate from the BRENDA role.

## Mutation tables and tested form exports

Run the [mutation comparisons](../tests/core/test_site_mutations_offline.py),
functional effects, flat table and argument controls. Check the two
hexokinase sites, the conditional human TIM statement, conflicting
descriptions, joint alternatives and independent protein and ligand pins.
Two verified copies and a repeated selection must retain one feature.
Check unavailable positions, invalid filters, empty answers and shared
capture handling with the ligand measurement tests below.

Run the [TcTIM example tests](../tests/core/test_ligand_report_offline.py)
with sockets blocked. Compare the initial and supplemented HTML and TSV
exports. The 17 unresolved forms represent 18 measurements. Check the
independent BindingDB and ChEMBL links, explicit action, 185 undetermined
measurements, five site-only observations and four separate BRENDA roles.

## Incremental ligand Decks

Run the [supplement tests](../tests/core/test_ligand_enrichment_offline.py)
with the selective planning controls below, molecular identity,
enrichment, acquisition, Deck metadata and membership tests. Verify
exact requests and the absence of calls on a repeat, a stale plan
or damaged support. Check the original pins, independent runtime
traces, a shared BTS anchor, conflicting field values, missing records,
partial batches, substituted native IDs, retry after reopening and
JSONL, SQLite and KnowledgeStore persistence. The full TcTIM comparison
must keep 262 Cards for 278 references, two linked tested records and
510 measurements. Check both the two-step supplement and the single
supplement with 1SUX placement.

## Selective ligand Deck planning

Run [ligand reports](../tests/core/test_ligand_report_offline.py),
[reaction links](../tests/core/test_reaction_ligand_links_offline.py)
and [native placement](../tests/core/test_ligand_site_placement_offline.py)
with the argument, table, ligand Deck, direct lookup and property
catalogue controls. Check the exact ChEMBL and CCD call arguments for
the seven-record affinity selection, a single BindingDB supplement,
repeated copies and separate protein pins. Check empty filters, failed
and unchecked sites, invalid originals, unavailable providers and
conflicts. A plan with no actionable records must never suggest the
default unfiltered acquisition.

## Ligand measurement tables

Run the [flat table tests](../tests/core/test_tables_offline.py) and
argument contracts with the [native placement controls](../tests/core/test_ligand_site_placement_offline.py),
reaction links, ligand effects and range tests. Check separate Card pins,
repeated molecules, unchanged source rows, partial and complete ligand Decks,
unsupported assertions, an unavailable source, zero and undetermined
values. Verify that converting a filtered IC50 column retains the requested
unit and that in-place conversion leaves the input answer intact. Check
both direct and captured answers for chemical matches with
and without a placed contact.

## Deposited component correspondence

For [ligand copies on protein queries](CHECKPOINT.md#ligand-copies-on-protein-queries)
run the [native placement tests](../tests/core/test_ligand_site_placement_offline.py)
with the ligand report, reaction links, effects, property catalogue,
native query and direct lookup modules. Verify 510 measurements over
272 tested records, both BTS links, the unlinked Kd and separate SO4
instances on each chain. Check a reopened ligand Deck, repeated protein
indices, selected groups, a fragment, an older revision, missing chemistry,
ambiguous pins, stale CCD assertions, conflicting assignments and an edited
charge. Confirm the source-only output and per-row citations. A failed
copy check must preserve independently verified contacts and measurements.

Run the [named ion and lipid module](../tests/core/test_named_compound_types_offline.py)
for assigned ions and lipids or CCD formula changes. Check SO4 with
the original 1SUX model, POPC via MolSysMT's PSF, the incomplete 4HHB
phosphates and a simultaneous BTS selector. A different signed token,
missing or inconsistent charge, formula or bond disagreement must
prevent the sulfate comparison.

Include the [original ligand limits](../tests/core/test_deposited_copy_limits_offline.py).
Check both alternates in 4W55 and its unaffected EPE. In 1U19 check
all six external links and both incomplete PLM copies. Verify the
explanatory index in the PLM selector, the value-only diagnostic and
the bounded details after reopening Recorda. MolSysMT's cross-chain
covalent bond warnings are expected for the original 1U19 model.

Run the [native recognition tests](../tests/core/test_native_recognition_offline.py)
with the deposited component controls. Compare the recognition rule,
chosen basis, local chemistry and source scope across direct reads,
native Deck inventory, captured getters and selection. Check a mixed
entity, a repeated index, an explicit assignment with and without an
original model, a rejected charge edit and the reopened Recorda summary.
Keep a different graph distinct from a missing comparison. Simulated
atom-site, template and connection changes must identify the affected
copy without excluding its intact neighbours.

Run [the independent definition tests](../tests/core/test_deposited_definitions_offline.py)
and [CCD acquisition tests](../tests/core/test_chemical_identity_acquisition_offline.py).
Check four 4HHB hemes, one changed copy, 6TIM G3P stereo, source
disagreements, saved bindings, optional CIF acquisition and offline replay.
Include a Deck with no resolved protein. The component definition must
never fill a native chemical field.

Run [the deposited compound module](../tests/core/test_deposited_compounds_offline.py)
with the direct and captured recognition checks below. Verify the
1SUX ligand's exact native index, template, model hash and both source
pins. Compare the direct PDB input, a supplied model with its file, the
Deck, the family shortcuts, JSONL reopening and Recorda. Check label-only
selection, damaged local chemistry, changed coordinates, fragments,
competing assignments, missing references and a failed PubChem request.
Include the property census and strict documentation build when changing
the supported fields.

For changes to the MolSysMT SMILES reader, rerun the native recognition
and direct property modules. In particular compare ordinary and mapped
hydrogen in methanol, isotope labels, hydride, hydrogen gas, stereo
references and the original caffeine SDF and PubChem SMILES.

## Property discovery and request coverage

Run [the catalogue tests](../tests/core/test_property_catalog_offline.py)
and [effect projections](../tests/core/test_effect_properties_offline.py)
through the offline receptor. Match every scoped description to its getter
and each advertised request to the protein or small-molecule planner.
Check aliases, empty collections, separate client inputs, terms exclusions,
per-area replay misses, mixed targets and independent repeated cells.
Compare TcTIM before and after explicit enrichment and with BindingDB alone.
Keep ligand labels distinct from identities and IC50 distinct from Kd and Ki.

For routing changes include the molecular query, direct lookup, knowledge
state, enrichment, affected report and property history tests. Regenerate the
reference with `python -m tools.property_census --write`. Check it with
`python -m tools.property_census --check` and the strict Sphinx build.

## December audit regressions

For captured assignments run `test_native_recognition_offline.py`,
`test_molecular_system_query_journey_offline.py` and
`test_molecular_query_offline.py`. Check a water-only assignment, a
matching accession with copy-specific placements and conflicting
accessions with both Cards present through all three Deck getters.
For compound selectors also run `test_find_molecules_offline.py` and
the direct and native recognition modules below. Check a conflicting
InChIKey assignment, a partial copy list, agreeing and contradictory
descriptors on one Card, failed CID reads and a reopened Recorda summary.
For `structure_ref` include Card lookup, assembly candidates, assembly
source support, assembly exploration and quaternary property tests.

For literature run `test_retained_literature_coverage_offline.py` for
current overview and focused saves, two simulated earlier catalogues
and refusal of a resealed missing row. Also run the original
`test_frozen_predicates_match_complete_sdk202_wires_without_current_engines`
parameter set in `test_card_saved_literature_offline.py`. The complete
[historical reading profile](#independent-literature-reading-checkpoint)
includes additional high-volume transport and replay cases.

For editable producer observations run `test_editable_attribution_offline.py`
with the attribution, acquisition, comparative operation and packet
modules. Check `run.producer` once from outside the working directory
in `MolI_dev@3.14` against the expected checkout and Git revision.
The installed build label may differ from the running checkout.

## Incremental protein requests

For incremental protein requests run
[the offline controls](../tests/core/test_card_enrichment_offline.py)
and the affected mapping, acquisition, direct property, refresh, migration,
storage and schema suites. Check original pins across save and reopen,
shared requests in both removal orders, profile and source overrides, retry
by target, terms exclusions, local curation and dangling-support refusal.
Run the shape, schema and documentation checks after a stored scope change.

For the completed workstation move, the
[handoff](WORKSTATION_HANDOFF_20261106.md) records source/control identities,
previous versus corrected candidate results, destination environment checks and
the original receiving queue. Current destination outcomes and next actions are
in [CHECKPOINT](CHECKPOINT.md); use the
[current workstation profile](#current-workstation-profile) for new selections.
Old source-machine receipts do not qualify later code or different workloads.

After a shared fixture or collection change, check discovery across the
offline suite before running the affected modules. This cheap check
catches import-time assumptions about the length or order of shared inputs.

```bash
python -m pytest -m "not online" --receptor=llm --collect-only -q
```

Collection executes no test cases. Exercise all affected readers separately.
For retrieval integrity include `test_retrieval_integrity_offline.py`,
`test_retrieval_archive_offline.py`, the transport tests and affected
provider replay. Preserve the original format-1 reference and response
budgets. An inconsistent record must fail before reuse or cursor advancement.

Chemical classification uses `test_chemical_classification_offline.py`: public
vincristine/PGA inputs, exact field/subject/identity/observation binding, competing
anchors, changed normalized values, missing support, literal boolean states,
duplicates, original alternatives and caller isolation. Both installed workflows
copy/select it; the isolated receiving gate copies only its public ChEBI input.
The field/source ownership fix also needs aggregation/resolution, source observation,
quantity, Card creation/refresh/migration and affected historical reading checks.
The live human/agent adapter additionally uses
`test_card_chemical_exploration_offline.py` and its genuine SDK192 capsule, copied
by both installed routes. The isolated gate runs with only that capsule; fresh
original reading forbids current engines and Card construction. Independent
original chemical saving now uses `test_card_saved_chemical_offline.py` and the
genuine pre-reader SDK193 live capsule. Check fresh inert reading, original member
order, typed false/null, exact executed machine requests, unknown/partial/filter
scope, repeated saving, mixed supplied natures and resealed semantic changes.
The literal namespace controls use minimal synthetic Cards: all scientific-looking
adapter declarations and false/null/array `context` values remain opaque, while
a resealed scientific-manifest claim is refused. These controls do not replace
the complete original SDK193, historical, mixed or isolated receiving gates.
Scientific/researcher and final-source qualification remain required.

Live activity exploration uses `test_card_bioactivity_exploration_offline.py`:
the complete public 493-record TcTIM fixture, molecule/group/source-record and
assay/citation/source navigation, the publication's complete 459-link context,
shared exact requests, detached capture, typed quantity selection, bounded paging,
explicit indirect/copy controls, source-state distinctions, identity refusal,
retained uncertainty, escaped presentation and separate original-save admission.
Both installed routes copy/select it. Include affected protein/nature/human/access,
context, quantity, argument and original saved-reading gates. Current activity,
measurement and target-scope policies are reused; no new scientific defaults or
source mappings are introduced. Live passing does not qualify original saving,
independent human/scientific acceptance or the remaining B4 literature profiles.
The copied LIVE receiving in
`recovered_work/checkpoint_recovery_20261106/b4-copied-live-4/` passes all 40 cases
in 52.05 s, including hidden-record open/explain/related/resave. It qualifies the
copied public payload against the editable checkout; checkpoint-wide and
installed-artifact receiving remain separate.

Independent activity saving uses `test_card_saved_bioactivity_offline.py` and the
genuine SDK200 pre-reader projection `data/bioactivity_live_v1.json.gz`, copied by
both installed workflows. Its **29-case receiving scope** covers all nine original
scientific wires, the three molecule/group/source-record grains, exact retained
human and machine requests, quantities, source-state distinctions, unknown versus
grain-inapplicable values, original support/back navigation and the publication's
complete 459-link context. Include a fresh process with Card construction, current
engines, scientific digesters and source clients forbidden, unvisited `not_saved`
requests, repeated saving, transport variants and resealed scientific/request/
membership/quantity/source/citation substitutions. Semantic @17 and shared @18
have their own independent bindings; all prior formats and original controls stay
fixed. See the [activity contract](pending_proposals/card_bioactivity_exploration.md#independent-original-saved-reading)
and [capsule provenance](../tests/core/data/README.md#original-live-bioactivity-projection-before-saved-reading).

The LIVE molecule-to-supplied-target profile uses
`test_card_molecule_activity_exploration_offline.py`: 69 cases over complete
public TcTIM/BTS/benznidazole inputs, explicit synthetic identity/empty controls,
and the unchanged @17 original. Six new controls receive literal alias membership
within broader native copy groups and parent-normalized native keys, source focus,
included versus contextual records, scalar applicability and complete raw support.
Three cross-focal regressions follow the public source-relationship route in
both molecule orders and explicitly select a second same-ID snapshot. They check
complete native oracles, exact wrapper ownership, repeat/back/focal navigation,
unchanged inputs and one shared target-bioactivity evaluation.
Six quantity-display cases exercise target/group/record grains with ordinary or
skipped digestion. They preserve source/back/publication/native routes for
PyUnitWizard operands and the exact types/units of existing JSON operands.
It also checks exact identity conflicts and aliases,
duplicate input occurrences, separate target snapshots, source/query states,
native policy parity, quantity/null grains, complete 9/459-link publication
routes, cross-Card support locations, exact back/fresh-question requests, typed
machine selection and bounded atomic deferral. The current LIVE contract includes
a guarded public save/read round trip with production byte budgets; its prior
save-refusal expectation belongs to the earlier producer epochs. Complete saved
profile admission still requires the original-file and copied gates below. Both
installed workflows copy/select the module once. Its isolated outer gate,
`test_declared_molecule_activity_runs_with_only_required_public_inputs`, copies
the six required public fixture files and original @17 capsule outside the
checkout and verifies the child's complete receptor stream and exact 69-case
count. These child cases overlap the source cohort; do not add them to distinct
coverage. Run affected nature/access/navigation, arguments/quantities, native
ligand/activity and historical saved gates. Technical receiving does not supply
independent scientist/researcher acceptance or finish B4/B5 (#148/#112/#25/#23).
The [earlier selected LIVE receipt](evidence/molecule_activity_live_checkpoint_20261107.json)
verifies its original 45-case profile and 1,133 distinct cases across six actual phases, including the complete
29-case historical activity workload. It verifies complete receptor integrity,
controller/worker node accounting, stable during-gate source hashes and resource
limits. Two expected UniChem fixture warnings are retained. This selected result
does not replace the earlier full-source receipt, qualify the later identity
correction or qualify an independent reader. The
[726-case identity receipt](evidence/molecule_activity_identity_checkpoint_20261107.json)
receives its 51 owning cases, 291 shared, 383 native/profile and one copied
outer case, with complete/integrity and exact node/source/resource accounting.
The 51 copied children and six focused repeats overlap and add no distinct cases.
The [cross-focal cache receipt](evidence/molecule_activity_cross_focal_checkpoint_20261107.json)
receives its 54 LIVE cases, all 36 private originals, the same 291 shared
and 383 native/profile cases, and one copied outer case: 765 distinct passes.
All five gates verify complete receptor integrity, exact nodes/workers, 1,156
stable source/input hashes and declared resources with zero owned swap. Its 54
copied child cases and focused red/green repetitions add no distinct coverage;
the same two expected offline UniChem warnings remain visible. The SDK205
capsule has one focal molecule per case, so supplemental clean-producer
multi-focal capture is required before new saved admission.
The [quantity-display correction receipt](evidence/molecule_activity_quantity_display_checkpoint_20261107.json)
receives all 60 current LIVE cases, the same 291 shared and 383 native/profile
cases, and one copied outer case: 735 distinct passes with complete receptor,
controller/worker, 1,157-source-hash and resource accounting. Two expected UniChem
warnings remain visible; owned swap is zero. Its 60 copied children and six
focused red/green cases overlap and add no distinct coverage. Earlier receipts
retain their own code bindings; no new full offline or saved-reader gate is claimed.
The [clean SDK211 positive original](evidence/molecule_activity_quantity_original_20261107.json)
retains all 516 members, 104 observed view instances, 96 named human routes and six
machine requests/pages. Byte/graph audits check acyclic parent and explorer-parent
identities, all flags/back references, typed integer/float operands and 16
explicitly bound quantity cells, with full 493-record and 9/459-link input scope.
These capture/audit counts are not additional pytest cases. The clean producer
passes all 60 LIVE cases again; those repeats add no distinct coverage. Full
independent saved reading must receive SDK205, SDK208 and SDK211 together.
The [clean SDK205 original receipt](evidence/molecule_activity_live_original_20261107.json)
verifies 6,035 unchanged members across 29 scenarios, 1,337 named human views and
288 actual machine requests with 311 complete pages before any independent
molecule reader. The
[capsule notice](../tests/core/data/README.md#complete-original-live-molecule-activity-capture-sdk205)
records exact hashes, complete public/synthetic inputs, full publication contexts
and the stopped/resumed capture. All 4,893 prior members remain byte-identical
across continuation. Initial attempt counters were not persisted; resumed counters
measure zero and both phases install source/network guards. Byte/transport
verification of this original is not a saved-reader pytest pass or a repeated
full offline checkpoint. Replay the entire original in independent receiving;
never regenerate it or reduce the public 493 records or 9/459-link contexts.
Current source, scope and next action belong to CHECKPOINT.

The [investigation flag audit](pending_bugs/ligand_investigation_flag_ordering.md#permutations-and-saved-readings--2026-11-30)
reproduces both grouped flag paths without source acquisition. Run
`python devtools/audit_ligand_investigation_flags.py --output "$matrix_json"`
with an unused output path. For a future fix, verify every occurrence
permutation, original source support and the explicit CCD alias case across
different Python hash seeds. Exercise the saved crossing produced from one
seed in a fresh reader with another seed. Retain the recorded flag and original
source trail. Keep genuine original site and molecule-activity receiver checks
alongside these synthetic cases.
The [retained public audit](pending_bugs/ligand_investigation_flag_ordering.md#measure-the-impact-on-retained-public-cards)
uses the normal Card APIs and verifies the exact declaration locations.
Run `python -B devtools/audit_public_ligand_investigation_flags.py --output "$receipt"`
with an unused output path. Compare the output across two
`PYTHONHASHSEED` values. Keep comparisons on frozen Cards and Cards rebuilt
from public fixtures distinct from the synthetic RCSB projection control.
The original public receipt predates native score retention. In current
captures, the synthetic conflict changes the retained source assertion while
the projected grouped flag stays positive.

`test_saved_ligand_flag_order_offline.py` covers the independent saved receiver,
true/false/null type checks, resaving and refusal when two structures require
incompatible orders. Also run the genuine SDK216 saved file and the live
crossing isolation control for exact molecule captures.

`test_ligand_investigation_offline.py` checks the `@1` default
on all 39 ordered input cases, a cross-component alias conflict, canonical
subject scope, unavailable source support, and a retained public RCSB Card.
Run the native sites and crossing suites, saved-site receiver and historical
crossing regression alongside it. Verify the selector both with ArgDigest and
with digestion skipped. The public audit requests the legacy baseline explicitly.

The instance rule in the same module covers all 39 ordered score inputs,
literal score locations, duplicates, native gaps, historical summaries,
foreign source records, explicit CCD aliases and the normal RCSB capture path.

`test_saved_ligand_investigation_offline.py` covers the default Explorer
investigation reading and its original @37 binding. Reopen public and synthetic
captures with the current Card constructor, live site engine and network
blocked. Check the derived value, conflict, unknown count, exact source
row, original Back, resave, and resealed declaration and navigation
substitutions. A default @3 comparison remains readable and reports the
new request as `not_saved`.

The same saved investigation module covers the molecule–structure @38 crossing
through `CardView.ligand_investigation`. Compare with the direct versioned rule
for an explicitly linked CCD alias conflict, an unknown, a repeated Card and a
different capture of the same molecule. Reopen with live crossing, Card
construction and network blocked. Check the target capture's exact source rows,
Back, resave and refusals of fully resealed occurrence, source and crossing
substitutions. Check the genuine SDK216 file alongside these cases. Save both
the original and opted-in combinations after following a molecule target link
to the protein's site comparison to verify the shared result cache.

The @39 cases in the same module save and reopen selected instance readings
for sites and crossings. Compare against the direct @2 APIs. Check original
scalar score locations, unknown historical captures, repeated Deck positions,
Back, and retention of both rule versions in a mixed file. Reject resealed
score-location, rule, occurrence, navigation and envelope substitutions.

Complete original molecule file journeys use
`test_card_saved_molecule_activity_originals_offline.py`: all 29 SDK205 and three
SDK208 scenarios, plus twelve transition/literal/destination/cache boundary controls.
The writer reenacts the original operations over retained facades, without
producing new expected data. Fresh processes outside the checkout replay every
named human view and machine page with current Cards, scientific engines,
digesters, clients and LIVE molecule UI helpers forbidden. Positive scope includes
both molecule orders, distinct same-ID snapshots and equal assay/citation labels
with different exact retained locations. Reject lost/foreign origins, changed
question scope, focal captures, selected candidates and endpoint locations.
Verify that a successful incoming-anchor proof cannot survive into the next
graph, including a changed request with the same object identity. Recorded
generic overviews require the exact candidate and entire back history. During
writer preparation, transfer already executed original machine selections to
the actually visited focal facades without scientific recalculation.
The initial 36-case gate is red (32 passed/four failed); do not treat its complete
execution as complete profile admission. The subsequent focused correction and
44-case module require their own source-bound receipts. Use the explicit
four-worker, one-native-thread, 16 GiB RSS/scratch, 16 GiB host reserve and
3,600 s complete-module profile. Wire and execute copied receiving separately;
the earlier 46/51-case copied collections predate the current 54-case workload.

The private original-predicate module
`test_card_molecule_activity_history_offline.py` uses the entire immutable SDK205
capsule, independently verifies its 6,035 members, and receives every captured
molecule-activity wire and native crossing across all 29 scenarios. Its 36 cases
also cover scientific/support-field changes and opaque source scalar types.
The final owning gate checks all 99 original molecule-activity wires, 26 native
crossing payloads and the 288 original typed requests/cell frames across 311 pages.
The [87-case selected receipt](evidence/molecule_activity_frozen_checkpoint_20261107.json)
combines these 36 cases with 51 unchanged LIVE regressions; both phases have zero
warnings/swap and complete receptor/source/node integrity. Current Card/Deck construction, native readers,
public digesters and clients are blocked. This is private expected-result
verification; no saved bundle admission or full human replay is implied.

The [corrected SDK208 supplement](evidence/molecule_activity_multifocal_original_20261107.json)
initially added three independent multi-focal cases to the same module, producing
the earlier 39-case cohort.
They verify all 1,740 supplemental member hashes and the complete molecule wires,
both native crossing wrappers/locations and 24 typed machine requests/frames.
The complete 39-case gate passes in 180.46 s pytest / 181.48 s guarded at
635,138,048 bytes peak owned RSS, with complete receptor integrity, exact nodes,
1,157 stable source/input hashes and zero warnings/swap. The three new cases
receive all 20 supplemental molecule wires and six crossings; the earlier focused
three-case gate overlaps and adds no distinct coverage.
Current Card/science/digester/client entry points remain blocked. Both molecule
orders and explicit same-ID snapshot choice retain their own capture pins.
The original's 176 human views remain future saved UI/origin replay controls;
scientific predicate parity does not qualify that unimplemented reader.

Retained-result restoration adds 32 original-case tests and four foreign native
scope controls to the same module: **75 cases total**. The
[selected restoration receipt](evidence/molecule_activity_retained_checkpoint_20261107.json)
passes all 75 in 358.68 s pytest / 359.66 s guarded at 759,013,376 bytes peak owned
RSS. Complete receptor integrity, exact nodes, 1,157 stable source/input hashes and
zero warnings/swap are verified. Restoration receives all 119 original molecule
wires and the 312 typed requests/335 pages while current scientific entry points
and private expected-result/materialization functions are blocked. It reconstructs
native memberships only from retained nested wires and occurrence records, and
uses observed original row-order witnesses. Foreign focal pins, input order,
policies and native wrapper locations are refused. No file-format or whole-bundle
admission is implied; the earlier 36-case epoch adds no distinct coverage.

Run this public heavy-original module as a separate serial gate: one CPU,
4 GiB owned-tree RSS, 1,800 s, 16 GiB host reserve, native threads one, zero owned
swap and 4 GiB scratch. It decompresses one complete 1,720,330,240-byte tar for
random member access instead of replicating Cards or repeatedly expanding gzip.
The supplemental fixture adds one 454,113,280-byte plain tar; the complete module
retains both original byte streams under the same 4 GiB scratch ceiling.
For the next full checkpoint, exclude it from the eight-worker parallel remainder
with `--ignore=tests/core/test_card_molecule_activity_history_offline.py`, then run
its full module separately and include all 75 cases once in the union. Do not
mark public originals local-only or shrink the capsule to fit a parallel phase.
The earlier 9,466-case full receipt predates this module. Installed/copy wiring
and admitted saved reading remain the next integration work.

The complete retained SDK200 bioactivity session measures **709,616,078 logical JSON bytes**;
its qualification uses an explicit **1 GiB logical budget** and **128 MiB encoded
and decoded transport budgets**. Keep the default logical limit at 256 MiB and
test visible default refusal separately. Logical expansion, physical sharing,
transport bytes and process RSS are different limits. This module and its outer
copied consumer pass local receiving under the separate resource profiles below.
The earlier combined live/saved attempt in
`recovered_work/checkpoint_recovery_20261106/b4-saved-gates-4/` failed in original
cell-state binding. Preserve that failed receipt alongside the fresh passing
receiving of the correction.

The timing reassessment records approximately 330 s for a complete save and 80 s
for a complete read. New receiving allows 600 s for the fresh read/resave
subprocess and 1,800 s for the copied-test subprocess, supervised within the
separate profiles below. Only elapsed allowances change: source, data and 4 GiB
RSS limits stay fixed. The 29-case source run in `b4-saved-gates-6/` (CPU 16) and
outer copied run in `b4-saved-copied-1/` (CPU 17) both pass: 29 cases in 841.07 s
(843.70 s supervised), and one outer case in 840.71 s (841.64 s supervised),
respectively. Peak owned-tree RSS is 2,950,713,344 and 2,980,777,984 bytes, with
zero warnings or swap. The outer case asserts its copied child's 29 passes;
those repeated cases add no distinct cases to the composed checkpoint.

The earlier 69-case `b4-saved-gates-5/` also passes in 877.79 s (880.47 s
supervised), with 2,944,389,120 bytes peak owned-tree RSS and zero warnings or
swap, under its original 900 s supervisor and 240 s fresh-process timeout.
Preserve those original controls. The final local affected
[receipt](evidence/bioactivity_saved_checkpoint_20261106.json) verifies 1,109
distinct passing cases: 881 parallel, 198 serial historical, 29 saved bioactivity
and one outer copied consumer. Its scope is this composed selection; standalone
historical efficiency controls, exact-final-source hosted and installed-artifact
receiving, and independent scientific/researcher acceptance remain open.

Shared LIVE literature exploration uses
`test_card_literature_exploration_offline.py`: exact publication identity across
Card natures, complete native catalog/explanation parity, the full 459-link
publication context, original SourceAssertions and both structural-support legs,
missing support, separate source/query states, typed false/zero/null, unchanged
measurement quantities, shared detached requests, bounded pages and typed
locations, selection, escaped presentation and capability-aware saving. Its
genuine clean SDK202 original precedes independent literature reading. New
activity/literature saves use @19/@20; original @17/@18 reads and resaves retain
SDK200 predicates. Original formats and scientific kernels remain fixed.

The native literature selection in `b4-literature-native-1/` records **60 passed**
in 18.00 s (19.12 s supervised), with four intentional `EnrichmentFailedWarning`
records and zero swap. It includes the ten new native summary-value controls,
existing literature/explanation/located/packet cases and two original SDK200
reader controls. False and numeric zero retain their original types in the
current native summary; empty fallback and field priority remain covered.
This native result does not qualify the new LIVE adapter.

Both installed workflows copy/select the new LIVE module and
`test_literature_summary_values_offline.py` once. The new isolated outer node,
`test_declared_live_literature_runs_with_only_required_public_fixtures`, copies
only those modules and eight required public responses plus `temp_data/NOTICE.md`
outside the checkout. Its child expects 45 cases (35 LIVE plus ten native),
with receptor integrity/count checks, explicit UTF-8 and a 600 s timeout. Run
that outer node separately under the current one-CPU/native-thread, 2 GiB RSS,
600 s, 16 GiB reserve, zero-swap and 4 GiB scratch profile. Child cases repeat
the selected module scope and add no distinct cases to the outer count.
Owning LIVE receiving passes 35 cases in 17.32 s (18.37 s supervised), with
133,193,728 bytes peak owned RSS and zero warnings/swap. The copied outer passes
in 19.18 s (20.17 s supervised), with 189,198,336 bytes peak RSS and zero swap;
its complete child receptor reports the same 45 cases without extra coverage.

The [current composed receipt](evidence/literature_live_checkpoint_20261107.json)
records **1,202 distinct passed**: 976 affected parallel cases, 198 disjoint
historical cases, 29 older saved-bioactivity cases and one copied outer, with two
explicit original-predicate overlaps removed. The parallel phase retains four
intentional source-failure warnings; the other phases report none. Formatter-only
changes preserve identical ASTs, and the 976-case final-source gate passes again.
This is selected local receiving, not a full repository run, installed-artifact
qualification or independent scientist/researcher acceptance (#148/#108/#112).

Structural display continuity uses the retained-filter, native-model, API-fragment
and range-alias navigation modules. Check text/HTML limitations after chained
filter/table/sort/summary and focused detail, positive and zero selections, inert
saved reading and a separate equal-options question. No scope may cross a result
or request boundary. Keep stored/native/agent values and original verifiers fixed;
receive the complete original 64-item public session separately under 512 MiB.

Retained filtering uses `test_card_retained_filter_offline.py`: live/saved exact
and quantity equality, no-match/chained selections with scientific uncertainty,
duplicate labels, explicit unavailable-view refusal, genuine SDK187 no-op reading,
new outer @14 and shared @13 payloads, inert resave, context reset and freshly
rehashed policy/membership/status substitutions. Both installed routes copy/select
the module and original capsule; the dedicated isolated payload gate runs without
checkout fixtures. Run affected human/nature/navigation, saved scientific/native/
assembly, agent, argument, quantity, shared-value and transport checks. Keep every
original verifier and shared codec @13 unchanged; the complete public 64-item
filtered save/read/resave remains a separate bounded workload.

Regional source orientation uses `test_card_region_orientation_offline.py`:
exact compact requests, literal original declared spans, null/empty/conflicting/
malformed and bounded escaped previews, positive original coordinates, unchanged
native/machine data and inert saved/resaved reading. The spans come from the exact
captured relationship, independently of coordinate admission. Both installed
routes copy/select the standalone module and reuse the original assembly capsule;
the dedicated copied-payload gate runs without checkout fixtures. Include affected
regional/native/API/fragment/annotation, human/nature/navigation/agent, argument
and quantity gates. Keep the explicit large historical 89 MiB workload separate
when resource headroom does not allow it. The genuine full SDK185 public session
has its own inert orientation check; no scientific or researcher acceptance and
no repair of the separate `not_computed` filtering defect #191 is implied.

Shared saved values use `test_exploration_shared_values_offline.py`: canonical
scalar/UTF-8/quantity fidelity, exact logical work accounting, repeated occurrences
without identity merging, malformed/orphan/cyclic references, visible budgets and
explicit overrides, fresh Merkle hashes with invalid original display bindings,
all-nature human/agent save/read/resave and private/public copy boundaries. Include
the explicitly labelled SDK184 writer-replay capsule (not a pre-reader artifact).
Both installed routes copy/select the gate and capsule. Run affected old literal/
scientific/assembly/native/context/quantity/argument gates; preserve all frozen
verifiers@1–@12. The actual complete64-item public Card workload needs its own
512MiB receiving with default transport limits; small cases are not a substitute.

Native model navigation uses `test_card_modelcif_navigation_offline.py` with
native intake/reference, API whole/fragment/range-alias, shared support, structural
history and human/agent/argument/quantity gates. Check genuine public Q8WZ42's
201–1600 interval, original and current selection binding, unknown date agreement,
visible refusal, source/back parity, unvisited `not_saved`, cold parser/mapper-free
format @12 and resealed semantic substitutions. Original formats @1–@11 and
native declaration/context rules remain fixed. Both installed routes copy/select
the standalone module. No new Card schema, source query or atomic mapping.

Native source-reference context uses `test_alphafold_modelcif_reference_offline.py`
with intake/archive/API, literal/context/shared support, argument/registry,
migration/schema and enrichment/knowledge-state cases. Check actual original
checksums and intervals, explicit position keys, coherent original revisions,
unknown dates, unsupported monomers/alternatives, mismatch versus missing,
separate source/declaration/finding scope, original-input replay, human/targeted
agent/source parity and independent saved reading with parser/interpreter/checksum
calculation forbidden. Receive genuine SDK181 metadata history separately. Both
installed routes copy/select the standalone module; this context-only rule does
not itself provide a scientific question, atomic mapping or researcher acceptance.

Shared generic support uses `test_card_shared_link_support_offline.py`: all natures,
complete original support, missing references, exact destinations, independent
format @11 reading, semantic/resealed substitutions, visible limits/overrides and
original frozen receiving. Run with saved formats @1–@10, scientific/model/assembly/
component history, human/agent/context/support, quantity and transport gates. The
full public Q8WZ42 save belongs to the archive-control module and the unchanged
standalone 512 MiB guard. Both installed routes copy/select the generic module
and its original capsule; no new scientific provider request is required.

`test_alphafold_archive_control_offline.py` uses the genuine public Q8WZ42-F2
member/header and complete UniProt reference: source-byte/HTTP identity, exact
reference and model axes, explicit CRC64/MD5 scope, sequence-only human/agent/
saved reference reading and unchanged API-route refusal. It needs no new parser
runtime dependency. Run the independent two-reader developer control separately;
this does not qualify a production archive importer. The complete public sequence panel now has its own save/read/export regression
and bounded #167 correction receipt. Keep the original failed preparation control
and the explicitly smaller four-field scientific reference control distinct.

`test_alphafold_range_aliases_offline.py` receives original legacy/modern/agreeing,
conflicting, invalid and incomplete range pairs, exact derived binding, source
preservation, human/compact-agent/back navigation and inert format @10. Include
original SDK177 sessions and the pre-reader format10 capsule; reidentified and
resealed semantic substitutions must fail. Run with AlphaFold/native/packet/terms,
migration/schema, whole/fragment/assembly/history and affected argument/quantity
gates. Both installed routes copy/select this standalone module and all three
capsules. Original contexts @1, formats @1–@9 and packet mappings through @15 keep
their own interpretations. Positive partial models remain explicitly synthetic.

AlphaFold distribution-scope receiving uses
`test_alphafold_acquisition_offline.py`, already copied into both installed
receiving routes, with source acquisition/lifetime, enrichers, knowledge-state/
explanation, coverage/nature, literal access, saved exploration and diagnostics.
Check API404 versus empty/unobserved records and missing fixtures, unchanged
request/replay facts, original Card/agent/source detail and inert saved reading.
Preserve older missing detail and all frozen verifiers. Current metadata still
serving both range-field names does not qualify a future modern-only contract;
synthetic HTTP misses are not a genuine negative model-availability benchmark.

`test_card_model_fragments_offline.py` receives exact original fragment sequence,
MD5, accession, inclusive reference interval and unambiguous application binding.
Run it with the whole-model gate, affected Card access/human/agent/history,
assembly/component/nonpolymer and explanation gates. Check fresh semantic
metadata forgeries as well as resealed bundles, a mixed component/fragment
session, independent inert reading and the genuine SDK174 original capsule.
CI and staged installed receiving copy/select the standalone module and both
required capsules; their outside-checkout calls explicitly release passed scratch.
New format @9 must preserve formats @1–@8 and the native whole-sequence finding.
The positive fragment cases are explicitly synthetic; they do not qualify a
deposited partial model, atomic mapping or researcher acceptance.

The public `test_structural_context_journey_offline.py` receives the 1TCD original
wire/query/hash scope, human/compact agent/component/regional navigation and a
fresh inert reader. Its focused-view guard labels inventory-wide unknown counts
without changing the selected structure's scientific status. Optional MolSysMT
cases qualify the explicit one-model identity-operation consumer, original
entity/reference axes, units, analytical coordinates/contacts and incompatible
inputs. An environment without MolSysMT skips those consumer cases explicitly;
it does not certify geometry. The shared development environment runs them all,
serially through pytest-receptor. The example saves and loads one complete session
once; independent whole-session files must not be held for each human view.
See [the example](../examples/user_journeys/structural_context.py) and
[scope/receiving](pending_proposals/structural_journey_acceptance_20261104.md#public-tctim-correspondence-journey--2026-11-05-utc).

The [bounded provider/control experiment](evidence/check_molsysmt_structural_control_20261105.py)
requires the exact MolSysMT PR #566 source editable in the existing shared
workspace; pass `--output NEW_DIRECTORY`. It checks pinned public 1TCD inputs,
source atom/operation correspondence, unit-preserving assembly construction and
an explicit atomic contact criterion. It refuses to qualify the old Card's
missing revision/generator correspondence, and verifies human/agent/saved
knowledge parity, including a fresh inert reader. It never makes a molecular
provider request or installs a production bridge. Restore participating editable
sources after temporary provider receiving. See the
[dated receipt](evidence/molsysmt_generator_fix_and_public_control_20261105.json);
this manual experiment is not a new mandatory Sabueso runtime dependency or a
substitute for provider/full/installed acceptance.

The dated [B3 source-scope audit](evidence/check_structural_journey_scope_20261104.py)
reproduces four genuine public source/native/human/agent/saved journeys and six
explicitly synthetic counterexamples. Run it with `--output NEW_OWNED_DIRECTORY`;
it refuses an existing destination and never queries molecular providers. Its
receipt separates unknown declaration counts from zero delivered rows and null
contact collections from empty ones. Review alongside native nonpolymer keys,
component navigation and model-question receiving; this is technical/source-contract
scope, not independent scientist/researcher acceptance or physical reconstruction.

For default target scope @2 (Forgejo #129, historical #188), run
`test_bioactivity_target_scope_offline.py`, public PubChem copy and measurement
cases, affected activity/ligand/explanation/table/argument/quantity/packet/public
journey gates, and its isolated installed-receiving selector. Both CI and staged
installed scopes copy/select the standalone module. Compare all eight genuine
pre-change controls across four public inputs and both measurement policies.
Check both target policies, wider inclusion and exact
Card/source pins. Test excluded-known `outside_scope` and source support, foreign
subjects, missing/ambiguous/cyclic originals and assignment disagreements.
Check @16, @17 and @18 packets. Save all four target and grouping policy
pairs, reopen each root from both subjects and verify omitted, partial
and explicit requests. The current scientific engines must stay idle.

For default measurement correspondence @2 (Forgejo #129, historical #186), run
`tests/core/test_measurement_correspondence_offline.py`, public PubChem copy and
original measurement tests, affected activity/ligand/explanation/table/argument/
quantity/packet cases, public journeys and the isolated copied receiving test.
Both CI installed and staged installed scopes must copy/select the new standalone
module. Compare explicit @1 and default @2 with the pre-adoption answers
on identical Cards for direct and wider scope. Preserve earlier packet and
example reading. Verify that new reports reject a substituted grouping rule. Check no inferred independence, unresolved/cyclic/ambiguous copies,
no numeric tie-break of named-assay originals, exact source support and no vote
from a copy-only group. Keep [case-level decisions](pending_proposals/measurement_correspondence_review_20261104.md#review-record)
separate from independent experimental validation.

Select verification by changed behavior and state its scope. Detailed provider
cases are in [the native test reference](sources/NATIVE_TEST_REFERENCE.md); dated
receipts remain [archived](archive/consolidation_2026-10-08/TESTS.md). A passing
source test does not complete a scientific journey, consumer contract or release.

<a id="independent-literature-reading-checkpoint-in-progress"></a>

## Independent literature reading checkpoint

The [full local receipt](evidence/literature_saved_checkpoint_20261107.json)
verifies 9,466 distinct passing cases across 19 phases at its exact source hashes.
It contains 1,273 public source hashes and separately labelled generated metadata;
37 local-only originals remain outside that public map. All 1,311 internal target
hashes are verified. The earlier selected/failed phases below retain their
original epochs and cannot replace that composed result. Hosted, installed
artifact and independent human acceptance remain separate.

The clean SDK202 producer `1145ea3` predates the new independent reader. Its
full nine-case original contains 13 scientific result objects. The frozen
source/native predicates reproduce all 13 complete wires with mutable Card
scientific readers blocked: 2.01 s, 94,846,976 bytes peak owned RSS and zero swap.
This narrow probe is not complete saved exploration qualification.

The updated LIVE capability and original scalar-value modules pass 45 cases in
17.38 s, zero warnings and zero swap. The first attempt preserved 44 passes and
one failed new regression: the regression asked the existing selections catalog
for a topic descriptor. Correcting it to the topics catalog changes no product
behavior. Receipts are retained under
`recovered_work/checkpoint_recovery_20261106/b4-literature-saved-live-{1,2}/`,
owned by #148/#108 for this saved-reader checkpoint review.

The new `test_card_saved_literature_offline.py` receives the full genuine
`data/literature_live_sdk202.tar.gz`, all original scientific wires and executed
requests, independent inert fresh-process read/resave, complete 459-link context,
source/locator/back continuity, uncertainty, typed scalar values and resealed
scientific/request/membership/source/navigation substitutions. Semantic @19 and
optional sharing @20 keep separate bindings; formats @1–@18 stay fixed. Both
installed workflows and an isolated outside-checkout consumer receive this exact
module/archive. Its final scope replays all 65 original machine requests across
nine Cards. The two heavy TcTIM cases share one complete save; the other 46
cases form a disjoint gate. Earlier 47-case receiving passes but predates this
complete replay scope and does not replace the final source gate.

The complete graph was observed at 98,590,120 physical and 241,520,362 logical
JSON bytes. Preserve its visible 64 MiB transport refusal; this workload explicitly
declares 128 MiB encoded/decoded limits with the default 256 MiB logical limit.
The initial 600 s whole-case stop is nonqualification. Its elapsed-only recovery
profile is 1,200 s with unchanged 2 GiB owned RSS, native threads one, 16 GiB host
reserve, zero swap and 4 GiB scratch. The final 46-case gate passes in 531.77 s
(532.93 s supervised), at 573,935,616 bytes peak owned RSS. The complete two-case
gate passes in 828.67 s (830.64 s supervised), at 1,007,120,384 bytes RSS. Both
have zero warnings/swap and unchanged before/after source hashes. Their exact
union is the 48-case module, replaying all 65 original queries. The copied
consumer allows 1,800 s for that complete child workload and 2,400 s for its outer
tree, retaining 2 GiB RSS and the same scratch/swap/native-thread bounds. These
elapsed allowances follow completed receiving. The isolated copied outer now
passes its one case with all 48 children in 1,469.23 s (1,470 s supervised),
1,080,225,792 bytes peak owned RSS and zero warnings/swap. Its root receptor
stream is complete and integrity-valid; its passing assertions check the child
stream and exact 48-case result before the temporary payload is removed.
Child streams are indirect evidence here and add no distinct primary cases.

`test_bioactivity_literature_v2_offline.py` passes 22 source cases in 106.25 s,
423,661,568 bytes peak owned RSS and zero warnings/swap. Its copied outer passes
with 22 overlapping children in 108.08 s, 474,005,504 bytes RSS and zero warnings/
swap; receptor streams are complete and integrity-valid. Its archives retain
the full clean SDK202 scalar original and an actual earlier @17 file. Derived
@18 is labelled representation testing; original @17 and derived @18 are
read/resaved with Bio-v2 expectations forbidden. Child cases add no distinct
coverage to the outer count. For the full checkpoint these two gates were repeated
with complete runtime source maps: source22 passes in 120.59 s / 122.02 s guarded,
at 414,830,592 bytes RSS; outer22 passes in 122.00 s / 122.99 s guarded, at
462,872,576 bytes RSS. Both have zero warnings/swap and unchanged source maps.

Fresh collection binds 7,923 public nodes, 1,553 marked native nodes and their
ten-node overlap to exactly 9,466 distinct local nodes. The final checkpoint
partitions that scope into disjoint public phases and a native increment; copied
child cases are repeated receiving. Source hashes bind each phase. A collection,
partial stream or resource-monitor interruption cannot qualify execution. The
full checkpoint independently verifies every planned phase, exact node union and
expected public skip. Its public selection passes 7,913 cases and skips exactly
ten native controls; all 1,553 native cases pass and replace those skips once.
The composition therefore has 9,476 primary executions and 9,466 distinct passes,
with thirteen reported warnings and zero failures/errors/unexecuted cases. Copied
children and supplemental controls add zero distinct coverage. All gate trees
report zero swap within their declared limits.

The first public attempt stopped on a scratch-monitor deletion race. The next
complete attempt has 7,548 passed, ten expected native-input skips and one stale
generic-catalog assertion: shared literature is now a delivered generic topic.
It remains a failed checkpoint. A one-literal correction preserves every original
structure/identity/no-acquisition assertion; all 40 owning cases then pass in
8.10 s (9.05 s supervised), with zero warnings/swap. The complete public repeat
passes 7,549 cases plus its ten expected native skips in 614.81 s / 616.27 s
guarded, at 3,253,805,056 bytes peak RSS. Other disjoint public phases supply 364
passes. The native increment passes all 1,553 in 41.44 s / 42.57 s guarded, at
1,834,844,160 bytes RSS. The earlier incomplete and failed attempts remain
separate and supply no passing coverage.

## Current workstation profile

The [2026-11-06 destination assessment](evidence/destination_review_20261106.json)
observes 20 exposed physical cores and 60.516 GiB total RAM, about 50 GiB available
at calibration, and no observed CPU/RAM cgroup quota. Keep the actual available
RAM and other active work in the decision; total RAM alone is not a job budget.

| Selection | Execution and resource scope | Receiving state |
| --- | --- | --- |
| Current reviewed molecule batches | Eight workers, affinity to eight allowed CPUs, native/numerical threads one, nice 10; **10 GiB combined owned descendant-tree RSS**, 16 GiB host-available reserve, zero owned swap, 1,800 s and 10 GiB owned scratch. Count nested readers within the same total; reduce concurrency for cohorts whose measured footprint does not fit | All 69 LIVE cases pass in 147.27 s pytest / 148.12 s guarded at 2,432,856,064 bytes peak RSS. All 24 actual-file cases pass in 666.38 s / 667.33 s at 9,034,625,024 bytes (8.414 GiB) peak RSS, with at least 48.305 GiB host-available RAM. Both have zero warnings/swap. The copied LIVE outer case separately passes its full 69-case child in 237.29 s / 238.25 s at 1,079,197,696 bytes RSS under one CPU/2 GiB total |
| Reviewed ordinary parallel batch | Eight workers, affinity to eight allowed CPUs, native/numerical threads one, nice 10; owned descendant-tree RSS ceiling 8 GiB, host available reserve 16 GiB, zero owned swap, 600 s and 4 GiB owned scratch | The 95 chemical native/live/saved cases pass in 23.57 s, about 1.013 GiB peak owned RSS and zero warnings/swap |
| Complete public/local-original checkpoint | Use the disjoint native/ordinary/modern/original-molecule/remaining partition below with 8/8/6/3/5 workers, at most 10 GiB combined owned-tree RSS, native pools one, 16 GiB monitored host RAM/disk reserve and zero owned swap. Select scratch and elapsed ceilings from the actual cohort receipts; reduce concurrency when current headroom or measured input lifetimes require it | The complete 11,514-case baseline passes with exact collection/worker accounting and one explicit test-helper correction. Later production changes receive separate affected-scope checks; no automatic full-current-source claim |
| Complete saved-bioactivity module | Separate serial gate: one CPU (16 for the received selection), 4 GiB owned-tree RSS, 1,800 s, 16 GiB host reserve, native threads one, zero owned swap and 4 GiB scratch. The fresh read/resave subprocess allows 600 s. The full case explicitly allows 1 GiB logical and 128 MiB encoded/decoded bytes; product defaults stay fixed | Local receiving passes all 29 cases in 841.07 s; 843.70 s supervised, 2,950,713,344 bytes peak owned-tree RSS and zero warnings/swap |
| Outer copied saved-bioactivity consumer | Separate serial outer gate: one CPU (17 for the received selection), 4 GiB owned-tree RSS and 2,400 s, with the same host reserve/thread/swap/scratch limits; its copied-test subprocess allows 1,800 s. Count the parent and all nested readers together | Local receiving passes one outer case in 840.71 s and asserts its child's 29 passes; 841.64 s supervised, 2,980,777,984 bytes peak owned-tree RSS and zero warnings/swap |
| Large historical capsules and independent workload controls | Run separately and serially, retaining the original control's recorded budgets and public override assertions | Original source receipts stay fixed; receive new selections before claiming comparable resource results |
| Wider concurrency | The current authorization is at most eight workers and 10 GiB combined owned-tree RSS. Any larger budget needs a new explicit resource decision and representative measurements | Earlier 12/16-worker proposals are unadopted; no automatic `-n auto`/20-worker default |

The same 95 cases previously took 60.42 s serially. The observations are warm and
nonrandomized; the released receptor source is identical but its installed checkout
path moved between runs. Report both time and process-tree RSS. This is not a
general speed guarantee or scientific/human/installed-artifact acceptance.

Use a destination-owned supervisor with the declared stop conditions and a fresh
receipt name. Count xdist workers and nested copied-reader subprocesses together.
Clear inherited `PYTEST_ADDOPTS`, cap native thread pools at one and inspect the
command's exit plus complete receptor artifact. Failed/stopped runs remain evidence
of that outcome; never compensate by silently omitting cases or changing product
encoded/decoded/logical budgets.

Keep each test module contiguous when constructing explicit node-list partitions
for the large original-file cohorts. Their module-scoped fixtures own decoded
archives, including the 1.72 GB SDK205 archive. Returning to a module after another
module can recreate that fixture and leave another decoded copy until session
cleanup. The current integration's duration-based interleaving produced duplicate
`sdk205-original0`/`sdk205-original1` copies and stopped at the declared scratch
ceilings; those incomplete runs supply no passing coverage. Scheduling must account
for fixture lifetime as well as call duration. The grouped four-worker molecule
profile is the measured reference; preserve its full case set and original inputs.

The bounded eight-worker selection actually received is:

```bash
python -m pytest -n 8 --dist=load --receptor=llm -m "not online" \
  -W "error:unclosed database:ResourceWarning" \
  -W error::pytest.PytestUnraisableExceptionWarning \
  tests/core/test_card_saved_chemical_offline.py \
  tests/core/test_card_chemical_exploration_offline.py \
  tests/core/test_chemical_classification_offline.py
```

The command shows the selection; the resource supervisor remains required for
the stated profile. The hosted launcher's explicit `--staged` mode uses the
CI-only module partition described below; routine local pytest has no automatic
heavy-test marker or xdist scheduling group. In particular, review the large original controls in
`test_card_cell_support_offline.py`/`test_card_regional_reading_offline.py`, the
saved-science/quaternary/site modules, whole-session experiments and copied-consumer
subprocess gates before placing a complete suite into one parallel batch. Record
the parallel/serial split and verify that its union covers the selected full scope.
For independent timing comparisons, keep the workload isolated and preserve its
original controls. The old migration 512 MiB/6 GiB and earlier 1 GiB/4 GiB guards
remain historical scoped controls, not current universal worker/RAM defaults.

Historical guard isolation now has a fresh-child regression in
`test_card_sequence_change_history_offline.py`, exercising the sequence, molecule
and literature guards. LIVE calls must fail inside the guard and actual sequence/
association/variant/comparison answers must work after it is restored. Include
the full original history/saved and copied-consumer receiving after changing one
of these guards. The [owning report](pending_bugs/history_guard_isolation.md)
retains the original order-dependent failures.

`test_pytest_scratch_retention_offline.py` exercises five extracted-directory
original readers and the clinical tar in both normal and explicit `all` debugging
modes, alongside the earlier archive wrappers. Only owned derived inputs end with
their module; compressed originals, setup-failure artifacts, failed-case outputs
and caller files remain available. Keep original verification and scientific
assertions unchanged. The [13-case selected receipt](evidence/history_guard_lifetime_checkpoint_20261112.json)
retains its selected scope; the complete baseline recovery is recorded below.

The [wider guard follow-up](evidence/guard_alias_followup_checkpoint_20261112.json)
receives twelve materializer guards/fixtures against ten late-imported consumer
families, checks that no test function remains in loaded core namespaces, and
executes actual sequence/association/variant/knowledge questions afterwards. Its
116-case gate includes both complete LIVE modules; fifteen overlapping copied
controls require no data assets and run entirely outside checkout. Preserve the
original order-dependent failures and qualify the complete clean source separately.

### Current checkpoint partition

The [complete recovered baseline](evidence/pre_context_display_fix_full_checkpoint_20261112.json)
accounts for **11,514** distinct normal offline cases: 1,553 native, 8,335 ordinary,
1,151 modern-history, 55 original-molecule and 420 remaining history/receiving
cases. Their worker counts are 8/8/6/3/5, with native pools one, 10 GiB combined
owned-tree RSS, a monitored 16 GiB host RAM/disk reserve and zero owned swap.
Use a fresh preflight and the measured per-cohort scratch ceiling; free resources
are not reserved. All 931 production inputs are identical across these phases.
Exactly one retained-writer helper changes between the first three and final two
phases; preserve their actual SDK264/265 source maps and original failed streams.
Twenty-six online cases are excluded. The subsequent molecule context correction
has separate selected, genuine-original and copied receiving; it does not inherit
a full current-source PASS from this baseline.

The [preceding packing-source receipt](evidence/packing_full_checkpoint_20261111.json)
accounts for all **11,432** normal offline passing outcomes:
8,269 ordinary cases, 1,553 native-original cases, 1,136 modern-history cases,
55 grouped molecule-original cases and 419 other history/receiving cases. Counts
are exact disjoint source coverage; copied children and the earlier selected
96-case development/diagnostic receiving add no distinct cases. Initial execution
has one stale 56/96 receiving-count failure. Only that test
function is corrected and repeated with actual external client/scratch placement;
all runtime and other 1,348 inputs are unchanged. Raw failed outcomes stay intact.
Module blocks remain contiguous to preserve original fixture reuse. Actual
worker, RSS, scratch,
cleanup and host-reserve observations belong to the receipt. The preceding
11,392-case integration and other calibration scopes keep their original epochs.

The [complete exact-origin checkpoint](evidence/molecule_activity_root_exact_full_checkpoint_20261108.json)
passes **10,050 distinct offline cases**, exactly matching normal root discovery.
It composes 901 earlier selected cases, 1,553 native-original passes, 7,124 public
passes, 55 historical molecule-file passes and 417 remaining history/storage/
copied-consumer passes. The ten public native skips are all replaced by their
actual native passes. Repeated copies and diagnostic scheduling probes add zero
extra coverage. Product/test/original-input hashes agree across the SDK219/221/
222 epochs except their explicit generated label and earlier delivery metadata.

Normal public discovery excludes 34 complete modules already covered or
separately owned, leaving 7,134 selected cases. Native-original cases use normal
root discovery with `--local-source-inputs -m "not online and local_source_inputs"`.
Exact node lists and ignore modules are retained in the destination-owned
`b5-root-exact-full-collection-1/collection-receipt.json`. Its collection-only
execution runs zero cases; the separate execution receipts prove the pass.

The native gate passes in 41.87 s / 42.84 s guarded at 1,846,644,736 bytes RSS;
the public gate passes 7,124 plus ten expected skips in 598.47 s / 599.80 s at
2,984,624,128 bytes RSS. Both use eight workers, a 10 GiB combined tree-RSS
ceiling, native threads one, nice 10 and a 16 GiB host-available reserve. The
public gate's thirteen warnings are intentional negative acquisition controls.
All gates have zero owned swap and complete valid receptor/source accounting.

The larger cohorts use four workers, the same 10 GiB total RSS ceiling and
16 GiB host reserve, with 16 GiB owned scratch and 3,600 s per gate. All 55
historical molecule-file cases pass in 1,951.92 s / 1,952.75 s at 5,890,744,320
bytes RSS. All 417 other large cases pass in 1,865.45 s / 1,866.39 s at
6,961,463,296 bytes RSS. Both have zero warnings. Eight workers remain an
unqualified profile for the historical large-file workload.

Installed pytest 9.2 / xdist 3.8 loses the `loadgroup` suffix because pytest now
reads structured IDs; see the already reported
[xdist #1386](https://github.com/pytest-dev/pytest-xdist/issues/1386) and
[merged fix #1388](https://github.com/pytest-dev/pytest-xdist/pull/1388).
The first 417-case launch refuses the mismatch before any call and adds zero
coverage. The qualified owned workaround uses a controller scope scheduler
through `pytest_xdist_make_scheduler`, unchanged normal node IDs and
`--dist=loadscope --no-loadscope-reorder`. Historical modules stay together;
each copied consumer has its own scope, and measured long groups start first.
All four workers verify the exact 417 original IDs before execution. Actual
assignment confirms each of thirty scopes runs on one worker. No installed
library, project test, fixture or scientific expectation is patched. The
maintainer withdrew a redundant upstream follow-up; the existing issue/fix
provide provider tracking. Original case byte/time/efficiency controls remain
intact. Actual installed artifact/platform, hosted and human/scientific gates
remain separate from this local software checkpoint.

The earlier 9,786-case checkpoint separates the following modules into individually
owned gates. Their original capsules, module caches, nested readers or optional
modeling consumer need explicit process-tree accounting. Ordinary selections are
serial; the two new molecule file modules use their explicit four-worker profiles.

```text
tests/core/test_card_cell_support_offline.py
tests/core/test_card_regional_reading_offline.py
tests/core/test_original_structure_navigation_offline.py
tests/core/test_card_saved_component_navigation_offline.py
tests/core/test_card_model_fragments_offline.py
tests/core/test_card_saved_science_offline.py
tests/core/test_card_saved_quaternary_offline.py
tests/core/test_card_saved_sites_offline.py
tests/core/test_card_saved_bioactivity_offline.py
tests/core/test_card_saved_literature_offline.py
tests/core/test_bioactivity_literature_v2_offline.py
tests/core/test_card_molecule_activity_history_offline.py
tests/core/test_card_molecule_activity_binding_offline.py
tests/core/test_card_saved_molecule_activity_offline.py
tests/core/test_card_saved_molecule_activity_originals_offline.py
tests/core/test_structural_context_journey_offline.py
tests/tools/test_installed_receiving_scope_offline.py
```

The parallel remainder uses normal discovery from the repository root, adding
one `--ignore=PATH` for each listed module and `-n 8 --dist=load`. This preserves
the root `conftest.py` exclusion of local-only modules before import. Do not
replace discovery with an explicit list of every native module. No automatic
heavy-test marker or scheduler is assumed.

Use the named literature profile above for its disjoint 46-case and two-case
gates, each serial with 2 GiB RSS and 1,200 s. The private molecule history and
human-binding modules need the 4 GiB RSS/scratch, one-CPU, 1,800 s profile and a
joined run followed by the current LIVE cohort to detect import-alias leakage;
repeated LIVE cases add no distinct coverage. The SDK211 ten-case file module
uses four CPUs, 8 GiB owned RSS / 12 GiB scratch and 1,800 s. The complete
SDK205/SDK208 44-case file module uses four CPUs, 16 GiB owned RSS/scratch and
3,600 s. All retain the 16 GiB host reserve, native threads one and zero swap.
The complete 44-case source gate passes in 1,547.00 s pytest / 1,547.87 s guarded,
at 6,664,568,832 bytes peak owned RSS and zero warnings/swap. Its copied 54-case
gate passes in 2,069.46 s / 2,070.57 s guarded, at 6,206,197,760 bytes RSS,
9,463,223,840 bytes scratch and zero warnings/swap. The earlier eight-worker attempt stops
on owned swap before any call completes and supplies no measured passing profile.
The passing four-worker fallback keeps 16 GiB RSS/scratch and 3,600 s. The first
public remainder uses four workers, 8 GiB RSS, 4 GiB scratch and 2,400 s and
exposes a package-data omission. After its one-path correction, the final repeat
uses eight workers, 8 GiB RSS, 4 GiB scratch and 1,800 s.
These invocation profiles preserve the complete selected scope;
record every selected node and ensure
the union covers complete discovery without counting overlapping repeats twice.

The ordinary 2 GiB/600 s serial-module envelope also has explicit B4 exceptions:
`test_card_saved_bioactivity_offline.py` uses 4 GiB/1,800 s. Split the current
20-case `test_installed_receiving_scope_offline.py` into 17 ordinary cases and
three separately bounded outer cases: saved bioactivity (4 GiB/2,400 s), saved
literature (2 GiB/2,400 s) and Bio-v2 literature (2 GiB/600 s). Each outer tree
includes its copied child. The 2,400 s allowance belongs to one heavy outer case,
not to the sum of every copied workload in the module. The historical individual
selections pass local receiving; retain actual current outcomes and verify the
four disjoint selectors cover all 20 cases. Neither
exception qualifies the original standalone 512 MiB efficiency controls under a
larger budget. Preserve and receive each such control at its recorded limits
before claiming comparable efficiency. Native/numerical threads stay at one in
every phase, and all nested subprocesses count against their parent's owned tree.

The composed route executes the complete public scope using that parallel/serial
partition, followed by the marked native-input increment:

```bash
python -m pytest --local-source-inputs -m "not online and local_source_inputs" \
  --receptor=llm
```

Apply the declared supervisor, warning filters and a fresh owned scratch path to
each actual command. Retain both full collections: public and
`--local-source-inputs`, with the same source, environment and offline selection.
Verify that parallel and serial public node-ID sets are disjoint and cover the
full public set. Verify that the public set union the marked increment equals
the full local-original collection. The ten marked native cases selected but
skipped publicly overlap the increment; keep their public skips in that receipt
and use the increment's actual outcomes in the composed local result. Never count
them twice or add repeated public/nested consumer cases as distinct coverage.
This is a composed local checkpoint, not two independent complete suite runs.
Actual outcomes and any stopped phases retain their own scope in the receipt.

## Running the tests

Use Python 3.14 in the maintainer-selected editable `MolI_dev@3.14` environment.
Install Sabueso and participating installable workspace packages from their local
checkouts with `python -m pip install --no-deps --editable .`. Verify editable
metadata and import paths outside the checkout. Keep installed-artifact
qualification separate from workspace development.
If a tool session still inherits an older activation, use
`conda run --no-capture-output -n MolI_dev@3.14 python ...` explicitly. The former
fixed explorer prefix is retained only as a separately labelled historical
control; its results do not qualify this newer development cohort.

Compare the imported SDK and distribution versions inside the checkout as well:
an old generated `*.egg-info` there can shadow a correctly installed editable
`dist-info` outside it. Review its ownership and quarantine or refresh that
generated metadata before qualifying producer labels; do not rewrite old saved
labels silently. The #148 scientific-capsule receipt records this concrete repair.

Public/repository-input offline suite, stating the complete scope without imposing
an unreviewed parallel schedule:

```bash
python -m pytest -m "not online" --receptor=llm
```

Full local suite including verified unshared native originals:

```bash
python -m pytest -m "not online" --receptor=llm --local-source-inputs
```

The default excludes 25 native-only modules before import and explicitly skips
ten mixed native cases. Synthetic binding/malformed-input and public sequence-axis
tests remain active. The local option verifies original digests and includes that
coverage; unavailable or changed originals fail before collection. See the exact
[fixture delivery scope](sources/FIXTURE_DELIVERY.md). Test counts must identify
which command ran. Historical 5,554-case receipts precede this separation.

For a smaller changed scope, append its individual test paths. A private pilot
execution, an online test and a public fixture replay are different acceptance
routes. Run online tests only for an authorized concrete source/use scope; a
fixture does not establish current live availability.

Choose workers and owned resource limits through the
[current profile](#current-workstation-profile). A reviewed parallel subset may
add `-n 8 --dist=load`; run its large historical/workload remainder separately.

Pytest releases successful per-case `tmp_path` scratch after its last use through
`tmp_path_retention_policy=failed`; failed-call scratch remains available for
diagnosis. Shared module/session fixtures retain their declared lifetime. The
copied installed-consumer CI lane passes the same setting explicitly because it
runs outside the checkout. To keep successful scratch deliberately while debugging,
add `-o tmp_path_retention_policy=all`. This does not clean caller outputs, frozen
fixtures or independently owned development resources. The lifecycle regression
is `tests/tools/test_pytest_scratch_retention_offline.py`.

The SDK202/205/208/211/218 plain-tar reader fixtures explicitly release their
verified, reproducible extracted copy after the final module consumer and reader
close. Factory-created paths otherwise survive per-case retention. Their wrapper
fixtures forward the real pytest request; `tmp_path_retention_policy=all` retains
these copies for deliberate debugging. Failed per-case outputs, compressed
originals, caller files and other module/session fixtures keep their own lifetime.
The same lifecycle regression exercises the actual five readers across separate
child modules, including a failed consumer and retained diagnostic output.
For a fixture-lifetime change, run that complete module, including all five real
reader factories and all three changed consumer wrappers, plus the installed
molecule payload wiring control. Preserve their byte/member/scientific assertions and
check all 52 protected originals. This is selected test-infrastructure receiving;
the fixed hosted scratch/RAM limits and final exact-head CI remain necessary.

## Test kinds

Original literal structure-ligand presentation is qualified by
`tests/core/test_card_ligand_reading_offline.py`, together with original
instance/parent/context navigation, human/nature/access/saved-history, annotation,
argument and quantity cases. Check exact relationship/typed occurrence scope,
unchanged literal items/filters and machine frames, detached complete context,
partial/malformed states, bounded escaped previews and an independent inert
saved path (#148). Current native input refusal is qualified separately by
`test_structure_ligand_inputs_offline.py`, native structures/inventory/explanation,
coordinate/declaration admission, human/agent/literal/saved, diagnostic, argument
and quantity gates (#180). Verify typed SchemaError context, no partial result,
exact original locations, restricted diagnostics and unchanged historical readers.
The qualifier-parent correction is qualified by
`test_entity_qualifier_parents_offline.py` together with entity/identity,
serialization/store/schema, human/agent/context/source and structural/argument/
quantity cases (#181). Preserve exact raw parent/support values, typed source
inspection, explicit identity bases, atomic native refusal and inert saved reading.
Stricter nested glossary interpretation and original-pin acceptance remain #182.

- Unit/contract tests verify errors, identities, assertion support, quantities and
  transformations, including deliberately synthetic parser inputs.
- Native response tests preserve qualified original wire/file content and scopes.
- Integration tests combine resolution, cards/decks, packets, persistence and
  original runtime/bibliography sidecars.
- Independent-user tests exercise separate producer, inert reader and reacquisition
  processes outside the checkout with exact original support.
  Use a native `tempfile.TemporaryDirectory` for a subprocess working directory
  outside the checkout across supported OSes.
- Installed-artifact tests establish the behavior and complete dependency closure
  of the exact built/published package, independent of workspace imports.

## Behavior-based gate selection

For WormBase ParaSite run `tests/tools/test_wormbase_parasite_offline.py`,
supplied FASTA, sequence candidates, argument contracts, acquisition,
retrieval, source registry, terms and package data. Check repeated
rows, alternate translations, unsupported and incomplete projects,
conflicting identifiers, corrupt archives, the three hash checks,
and replay without transport. Repeat the [four-project WBPS19
control](CHECKPOINT.md#wormbase-parasite-translations) on the shared
archive when changing the query, archive or selection contract.

For the [interface Tile](PUBLIC_API.md#molecular-inventories-and-source-tiles)
run `test_pisa_interface_offline.py`, `test_pisa_assembly_scope_offline.py`,
`test_quaternary_properties_offline.py`
and `test_pdb_assembly_tiles_offline.py`. Include the property census,
argument contracts, query, assembly, store and Tile navigation tests.
Check exact report selection, original citation IDs, insertion codes,
physical quantities, zero burial, incomplete columns, altered and
resealed input, and the optional link to the exact parent. The shared
`interface_id` selector has offline source-client controls independent
of the separately qualified original EPPIC fixtures.
Exercise the [5ZFX controls](CHECKPOINT.md#pdbepisa-assembly-identifiers-on-5zfx)
in both directions and retain 1TPD/2 as an unresolved standalone report.

For EPPIC correspondence add `test_interface_correspondence_offline.py`.
Include `test_eppic_sequences_offline.py`, the construct controls and
the [two-part 1TCD replay](CHECKPOINT.md#residue-correspondence-and-active-sites).
Compare source-specific serials, author codes, conflicting mappings,
duplicates, unmatched rows and zero areas on each chain.
Synthetic EPPIC bundles exercise reversed participants, multiple native
assemblies per cluster, an unrelated cell mate with equal area and ID,
missing labels, transformations, NCS, ambiguity and altered response
hashes. The [1TCD control](CHECKPOINT.md#eppic-and-pdbepisa-on-1tcd)
uses the separate local source bundle. Changing the source inventory
also requires the registry and package-data checks.

For ligand reports include `test_ligand_report_offline.py`, ligand sites,
Deck and identity explanations, activity target scope and classification,
measurement identity, source acquisition, argument and fixture controls.
Verify both ChEMBL-only and mixed-source scopes, including alternate forms,
unknown sites and missing support. Check the HTML and TSV export.

For the [protein effect properties](../docs/content/user/bioactivities.md#ask-for-one-property-or-several)
run `tests/core/test_effect_properties_offline.py` with the getter and
report controls below. Verify repeated native selections, single source
acquisition, retained ligand pins, scalar Card output, role-only sources,
an incomplete replay and the distinct Kd and IC50 for CHEMBL567076.

For `ligand_effects` include `tests/core/test_ligand_effects_offline.py`
with the protein effect, ligand, direct lookup, enrichment and SABIO-RK
controls. Check the exact assay, bounds, zero without a role, participant
ambiguity, unsupported records, separate site support and citation pins.
Use the [TcTIM check](CHECKPOINT.md#tctim-ligands-and-activity) for a fresh
capture and offline reconstruction. The SABIO-RK check separately verifies
each paired inhibitor constant under the HITS terms.

For [enzyme activity](CHECKPOINT.md#enzyme-activity-statements-and-experiments)
run `tests/core/test_enzyme_activity_offline.py` with ligand effects,
site effects, site placements, catalytic comparisons, direct lookup,
enrichment, argument, table and property census controls. Verify the
source schedule, negative and conditional statements, independent
passages, unsupported and ambiguous measurements, units, repeated copies
and remapped citations. The optional `devtools/qualify_sabio_rk.py`
replay checks each original constant exactly once and the reviewed
specific activity pair. Keep restricted responses outside the repository.

For [tested-form coverage](CHECKPOINT.md#tctim-tested-forms-and-conjugate-acids)
run `tests/core/test_ligand_report_offline.py`,
`tests/core/test_chemical_identity_acquisition_offline.py` and
`tests/core/test_reaction_ligand_links_offline.py` with the molecule,
ligand Deck and fixture controls. Require one supported key per record,
check the monomer against its own source entry and separate absent,
failed and ambiguous results. Preserve the two generic annotations.
For [site links by tested record](CHECKPOINT.md#tested-ligands-and-independent-sites)
also check the 17 missing references before supplementing the Deck,
the 510 measurements in 272 rows and the two database
records linked to BTS. Exercise invalid original assertions, conflicting
keys, parent-only support, unavailable and unqueried sites, selection
order and explicit enrichment and pruning.

For [native site placement](CHECKPOINT.md#binding-sites-on-individual-protein-copies)
run `tests/core/test_ligand_site_placement_offline.py` with the molecular
query, direct lookup, construct comparison, site mutation, reaction link,
site effect and ligand effect modules. Compare reference projections in
1TCD and 1SUX with the three individual contacts on 1SUX. Check fragments,
selection, reopening, repeated copies, absent and mismatched revisions,
duplicate author chains, label disagreements and conflicting alignments.

For [reaction and ligand links](CHECKPOINT.md#reaction-participants-and-ligand-observations)
run `tests/core/test_reaction_ligand_links_offline.py` with the participant,
ChEBI, molecular identity, ligand, direct lookup, property census and
enrichment controls. Check positive native ChEBI site links, the unmatched
TcTIM capture and synthetic measured forms. Require original support on
each pin, separate site and assay scope, unchanged endpoints, conflicts,
failed sources, pruning, repeated copies and reopening.

For [protein reaction participants](CHECKPOINT.md#reaction-participants-on-protein-cards)
run `tests/core/test_reaction_participants_offline.py` with the Rhea source,
UniProt catalytic references, direct lookup, property census, enrichment,
migration, knowledge state and saved coverage tests. Check that only
explicit linked IDs are requested, citations retain direction scope,
replay works offline and a retry keeps successful siblings.

For [direct Rhea and ChEBI](CHECKPOINT.md#direct-rhea-and-chebi-lookup)
run `tests/tools/test_rhea_offline.py` and `tests/core/test_chebi_offline.py`
with direct chemical links, molecule identity, resolution, enrichment,
ligand Decks, UniProt catalytic references, registry, terms, attribution
and retrieval tests. Verify both the Rhea release and the distinct
record/replay revisions of the participant Cards.

For [UniProt reaction references](CHECKPOINT.md#uniprot-reaction-references)
run `tests/core/test_uniprot_catalytic_references_offline.py` alongside
UniProt mapping, annotation support, functional effects, property,
curation, migration, storage and schema checks. Verify reaction-level
and direction-specific citations independently. Recheck published
Cards without populating new fields from matching reaction IDs.

For `europepmc.get_abstract` run `tests/core/test_article_abstract_offline.py`
with the article metadata, literal extraction, Europe PMC, acquisition,
attribution, source registry, retrieval, argument and terms controls.
Verify the [1SUX check](CHECKPOINT.md#explicit-europe-pmc-abstracts) with
the original article and blocked-network replay. Keep article text
outside traces and use synthetic text in regression tests.

For `site_effects` run `tests/core/test_site_effects_offline.py` alongside
the effect, ligand, curation store, pruning, argument and molecular query
controls. Check empty versus unavailable contacts, publication and copy
identity, no automatic reading of the citation, explicit no effect,
unmatched claims on rebuild and detached results. The [public check](CHECKPOINT.md#deposited-sites-and-primary-publications)
uses three PDB entries and a separate Europe PMC bibliography lookup.

For `binding_sites` include the ligand report, ROAD and Q-BioLiP controls.
Verify the distinct residue axes, missing support after a modified contact,
per-copy placement and the separation between site and assay citations.
For `site_mutations` also run `tests/core/test_site_mutations_offline.py`.
Verify matched positions, source and sequence revisions, unplaced sites,
the complete change, ligand-only assay scope and independent Card pins.
For `interface_mutations` include `tests/core/test_skempi_offline.py`.
Check the whole comparison, paired affinities, bounds and unmapped changes.

For `catalytic_comparisons`, run `tests/core/test_catalytic_comparisons_offline.py`
with the SABIO-RK, curation, quantity and getter tests. Check incompatible
dimensions even when both units match, different parameter comments and
an unresolved historical link. Repeat the [human TIM control](CHECKPOINT.md#verified-catalytic-comparison-in-human-tim)
under the HITS terms. Review any change to the native assertions before
revising the original-record pins.

For `variant_references` include `tests/core/test_variant_references_offline.py`.
Verify the exact XML digest after replay, the distinction between a
record citation and an observation citation, multiple possible alleles,
changed support and independent withdrawal of just the VCV request.
The human TIM control checks the combined reading after a round trip.

For [ClinVar coverage](CHECKPOINT.md#clinvar-coverage-and-saved-comparisons)
run the ClinVar and gnomAD offline tests with knowledge state, scoped
explanations, source observations, saved science and comparison controls.
Include the old and extended catalogues, partial lists and conflict precedence.

For `functional_effects` and `activity_regulation` run
`tests/core/test_functional_effects_offline.py`, the ligand report,
sequence change, molecular query, direct lookup, BRENDA and SABIO-RK
tests. Check identical wording under two molecule scopes, conditional
and combined changes, opposing roles, a species key with two matches
and a reference to another experiment. The [internal control](CHECKPOINT.md#tctim-ligands-and-activity)
also checks the four Ki assignments in disconnected replay.

For SABIO-RK use `tests/tools/test_sabio_rk_offline.py`, terms,
archive, direct query, enrichment, report, quantity, schema and migration
controls. Include changed pagination, a late foreign accession, a mixed
complex labelled wild type, unquantified variables, unsupported units,
truncation and a commercial exclusion before acquisition. Repeat the
[internal experiment controls](CHECKPOINT.md#tctim-ligands-and-activity)
on source or mapping changes. Keep provider data outside Git.

For Q-BioLiP run `tests/tools/test_q_biolip_offline.py`, report, direct
query, enrichment, knowledge, schema, source and archive controls. Include
paired replay, a mismatched export, absent locators, polymer ligands,
incomplete assignment and repeated molecules. Recheck the [native cases](CHECKPOINT.md#tctim-ligands-and-activity)
on mapping or provider changes.

For ROAD run `tests/tools/test_road_offline.py`, source, enrichment,
schema, quantities, direct lookup and report tests. The [1SUX replay](CHECKPOINT.md#tctim-ligands-and-activity)
uses the original table and two independent site definitions. Synthetic
tests cover alternate copies, insertion codes, isoforms, missing fields,
changed bytes, selection edits, archive cache isolation and Card storage.

For BRENDA roles run `tests/tools/test_brenda_modulators_offline.py`
alongside EC and synonym tests. Check shared reference scope, both effects,
unresolved labels, late invalid bindings, truncation, repeated protein
copies, archive replay and reopening pinned Cards in JSON and SQLite.

For construct correspondence include `test_construct_comparison_offline.py`,
RefSeq Cards and structural references, assembly candidates and source
support, operator and occurrence checks, Card location, molecular query,
PDB Decks, source acquisition, archive and argument contracts. Exercise
the real 1TCD model, inconsistent coordinates, the distinct 3KRS axes,
unexplained 1MSS differences and a generated 3QST occurrence. Check
the partial 1MO0 reference against both chains, including terminal material,
missing observations, conflicting endpoints and projected sites. Use the
four 5ZFX chains as the full-reference control. Keep
receipt checks for other public entries separate from committed fixtures.

For repository files and template discovery run the SWISS-MODEL metadata
and bundle tests, RCSB homologs, acquisition and archive tests, assembly
candidates and source support, RefSeq Cards, argument contracts and source
registry checks. In `tests/tools/test_rcsb_homologs_offline.py` the wire
is simulated, including opt-in, pagination, changed totals, failure,
recording and replay. Keep the original PDB assembly inputs independent
of the synthetic hit list. Live sequence submission requires a separate
explicit choice.

For legacy Card integrity run `test_legacy_card_integrity_offline.py`
alongside quantities, entity glossary, qualifier parents, derivation
applications, schema, migration and storage. Check both external pins,
mixed seal coverage, unverified migration refusal, typed lookup, mutation
and unchanged frozen forms. Include saved literal reading, Deck and
query detachment when changing the historical projection.

For RefSeq structural references, run `test_refseq_structures_offline.py`
with RefSeq Card, AlphaFold complex, source acquisition and archive
checks. Exercise the exact accession echo, UID binding, lookup limits,
withdrawn and isoform-specific pointers, competing references and the
explicit Tile path. Compare the stored Card pin and both report branches
under pinned offline replay. Check registry and fixture delivery when
either source coverage or the public controls change.

For default/explicit `bioactivity_class@4` (#184/#185), run
`test_bioactivity_class_v4_offline.py`, affected bioactivity/explanation/grouping,
curation/ligand, argument, quantity and packet cases, and the isolated receiving
scope test. Check interval boundaries, explicit original @3 replay, coherent defaults, no
single-point dose/potency inference, readable reasons and original Card/support
isolation. CI and staged installed payloads include the standalone new test file;
its copied local run qualifies payload independence, not installed-artifact delivery.
Check default activity/ligand/explanation/table agreement and @15 full/index
packets with original @6–@14 routing. The genuine pre-adoption @14 control must
read inertly and retain its original digest; do not regenerate it. Exercise the
inherited structure/literature/disease scopes and both current/original public
journeys. Independent scientific/researcher acceptance remains separate from
these technical checks.

| Changed behavior | Select these test files / gates |
| --- | --- |
| Current exact packing caches | Complete `test_exploration_shared_values_offline.py`, `test_card_assembly_machine_retention_offline.py` and `test_card_saved_knowledge_comparison_offline.py`. Preserve pre-optimization SDK251 canonical byte hashes, Boolean/integer/float/signed-zero distinctions, Unicode, literal reference lookalikes, occurrences/entities/units, nonpositive/tiny/normal private memo limits, full logical budgets, unsupported/cyclic input and collision refusals. Receive all genuine SDK243 source/access/finite-request controls and fully resealed semantic refusals without weakening predicates. Include `test_declared_shared_values_run_without_checkout_files` in `test_installed_receiving_scope_offline.py`: keep its declared complete child count aligned and require actual client/scratch placement outside checkout under controlled `TMPDIR`, with an explicit UTF-8 child wire. Repeat the complete 114-case shared-values module outside checkout and from a separate diagnostic wheel; inspect actual wheel/sdist/installed implementation bytes and all seven SOURCE resources. Time whole sessions separately in fresh ABBA processes over fixed inputs; no noisy test speed threshold or global performance claim. Keep the [scoped provisional workload targets](DECISIONS.md#agree-a-scoped-provisional-structural-workload-budget-2026-11-11), shared-machine guards, exact-candidate/platform qualification and independent B7 acceptance separate (#167/#148/#112) |
| Current protein menus and molecular target catalogs | Complete `test_card_current_protein_catalog_offline.py` and all `test_card_molecule_activity_exploration_offline.py` cases, including molecule → supplied target → measured molecules. Preserve current descriptors, original source/back/request scope, units and frozen molecule science; refuse resealed label/membership/focal changes and keep source-owned lookalikes literal. Repeat complete old protein/sequence saved modules to prove explicit earlier session formats are not upgraded. Check @35/@36 without science and explicit `not_saved` routes. Both installed routes copy/select the complete new module; local copied receiving remains separate from installed/hosted qualification (#148/#112) |
| Sequence source-context display saving | Complete `test_card_sequence_context_display_offline.py` and the public `test_protein_context_review_journey_offline.py`; filter/sort/presentation/chained/empty contexts without an opened menu, original source/back/request continuity, independent @35/@36 reading/resave, a resealed positive and altered operand/membership/source-cell refusals. Include complete current comparison saved reading, older sequence/protein saved modules, human/access/shared-value and installed-payload scope checks. Both installed routes copy/select the new complete modules and the example; actual installed/hosted qualification stays separate (#148/#112) |
| Schema-alignment CLI status | Complete `test_schema_alignment.py` and a separate `python tools/validate_schema.py` invocation. Isolated subprocess inputs must fail for either/both mismatches and unrelated wildcard prefixes, while alignment and allowed descendants pass. This changes the developer gate, not the Card schema (#112) |
| Saved molecule context display and resaving | Complete molecule LIVE, saved-exploration and adjacent orientation/navigation/nature/context/clinical/disease/protein/chemical modules; fresh outside-checkout filter/sort readers must recover all three visited contexts and resave with current science, Card construction and acquisition forbidden. Keep unexecuted source operations `not_saved`, including after a refused visit and another resave. Receive genuine SDK205/208/218 files and actual SDK265 default text/HTML unchanged. Check explicit current `start_new()` saving guidance separately, legacy policy restoration and unknown-policy refusals. Copy the complete 71-case LIVE module with only existing declared public inputs in both installed routes; no weakened original verifier or scientific predicate (#148/#112) |
| Original overview orientation | Complete `test_card_orientation_offline.py`, nature/human/source-method/protein/literal/access/context/saved/navigation/quantity owners and current catalog controls. Preserve exact field/value/source/version/quality locations, duplicate support occurrences, null/empty/False/zero/malformed scope and frozen native/menu bytes. Guard bounded previews against full copies or partial support validation; verify escaped HTML and fresh inert saved reading for all three natures. Copy/select the complete module in both installed routes, repeat it outside checkout, and inspect diagnostic wheel/sdist for the new runtime module and every frozen SOURCE resource. Diagnostic receiving with shared dependencies is separate from clean installed/platform/hosted and B7 acceptance (#148/#112) |
| Combined structural source review | Complete `test_structural_source_review_journey_offline.py` with annotation/region/ligand/component navigation owners. Preserve positive and gapped regions, complete chain numbering/contact reads, exact sources/return paths, unresolved K/L, physical-membership limits and historical missing scope. Its strict separate-process reader forbids current science, Card construction, acquisition, fixture reads and MolSysMT imports. Refuse altered local observations and overwrites; repeat the complete module outside checkout with exact copied inputs and placement/import proofs. The human assembly view is the current saved root; return through `back()` to replay the initial task's original finite requests. No new scientific interpretation or clean installed/hosted/human acceptance is inferred (#148/#173/#112) |
| Scientific machine requests with a human saved root | Complete `test_card_assembly_machine_retention_offline.py` with assembly/native/human/saved/navigation owners and @35/@36 history/packing controls; include earlier structures/sites/quaternary public and empty outcomes from human and machine roots. Preserve every executed finite projection/query and actual access, both original adapters, human roots, original values/units/support, typed addresses, unknown requests and old file formats. Check forced shared packing and resealed request/source-boundary refusals; copy the complete owning module, its helper and original data into both installed routes and exercise independent receiving outside checkout. Reuse frozen scientific predicates; do not synthesize unexecuted requests or broaden production byte budgets (#148/#112) |
| Original chemical identity/property presentation | Complete `test_card_chemical_reading_offline.py`, method-preview, chemical, nature, source, saved-literal and public journey owners. Run fixture-licensing, fixture-delivery and source-registry modules after adding native inputs or changing the registry, including the NOTICE Contents index and final generated catalog. Verify public ChEMBL/CCD/PubChem representations, native parent/formal-charge declarations and unknowns, exact typed original locations, complete detached field records with units, field-scoped method/determination attribution, literal metadata, safe bounded previews and independent saved reading without Cards/acquisition/fixtures. Copy/select the complete module in both installed routes, using the declared public CCD capture; preserve old source inputs and scientific meanings (#148/#112) |
| Genuine disease association original | Run the complete `test_card_disease_association_original_offline.py` module: exact encoded/decoded/member bytes, clean SDK227 producer scope, source/rights and labelled controls, all actual view/access nodes, original parent/focal identities, displayed versus underlying membership, native context/oracle agreement and every finite machine page. Include owning LIVE and fixture/licensing/delivery/registry gates as applicable; repeat the original module outside checkout with byte-identical test/capsule inputs. Both installed routes copy/select it. Original integrity is separate from independent saved reading, arbitrary-query completeness and scientific/human acceptance (#148/#90/#112) |
| Genuine variant/isoform tissue-context original | Run complete `test_card_variant_original_offline.py`: immutable SDK230 encoded/decoded/member bytes, clean source epoch, public rights and labelled controls, every actual view/access/parent instance, original native/cell/source values, exact locator closure, all 1,415 finite agent requests/1,461 pages, typed integer/float cutoff creation orders, duplicate source occurrences, input revisions, unavailable explorers and atomic deferral. Bind scientific results through actual cache references; adapter-tagged literal metadata and source-owned JSON never become result identity or packaging edges. Include complete LIVE owning and fixture/licensing/delivery/registry gates as applicable. Both installed workflows copy/select the complete new module and capsule; repeat all 39 original cases outside checkout with byte-identical module/capsule/NOTICE/README and verified source/copy accounting. Original byte/graph fidelity is separate from independent saved reading, arbitrary-query completeness and scientific/human acceptance (#148/#102/#138/#112) |
| Independent original variant tissue reading | Complete `test_card_variant_history_offline.py` and `test_card_saved_variant_offline.py` over unchanged SDK230 bytes. Verify all 101 native results, all actual views and original text/HTML, exact cells/source/parent identities, all 1,415 finite agent requests/1,461 pages and typed integer/float cutoff orders. Qualify every actual original file, fresh outside-checkout inert receiving, none/gzip/zstd resaving, frozen catalogs, absent/unexecuted route separation and resealed native/source/coordinate/input/cell/request/origin refusals. Block current Cards/science/LIVE variant helpers/digesters/clients/network. Logical @29 and physical @30 keep older formats fixed. Run complete owning LIVE/original and applicable adjacent/quantity/transport/fixture/package gates; repeat the complete owning scope outside checkout with byte-identical inputs and verified controller/worker placement. Large public originals require separate measured receiving profiles; explicit test budgets never raise production defaults. Local passing does not establish installed/hosted/scientific/human acceptance (#148/#102/#138/#112) |
| LIVE variant/isoform tissue-context exploration | Run complete `test_card_variant_exploration_offline.py`, native variant/isoform/scoped-tissue/comparative explanation and source-acquisition controls, nature/access/human/context/navigation, agent/cell, argument/quantity, applicable historical reading and fixture/licensing/registry gates. Preserve original population-variant/isoform occurrence order, genomic versus protein coordinates, transcript/CDS versions, per-tissue null/conflict/zero values, missing or misbound source membership and all original conflicts/alternatives. Check one evaluation per effective captured request, exact human/agent projection/filter/order/membership, atomic byte deferral, escaped HTML, source/open/back origins, original-version menus, production-budget human/machine/detail saving and observed/unobserved literal-save admission. Both installed routes copy/select the complete module; repeat it outside checkout with byte-identical declared public inputs. Genuine original capture precedes independent saved reading; broader installed/hosted/scientific/human acceptance remains separate (#148/#102/#138/#112) |
| LIVE disease association exploration | Run all `test_card_disease_association_exploration_offline.py` cases with native disease/identity/source-support, nature/access/exploration, clinical/registry, agent/cell/navigation, quantity/argument and fixture/licensing gates as applicable. Preserve public HsTIM and MONDO/ChEMBL source states, separate condition/xref/relationship occurrences, revisions and original direction. Cover MONDO/MedGen paths, incomplete/conflicting/misbound/missing/foreign source identity, placeholders, related/parent/name non-joins, exact cross-capture source/back context, typed bounded agent pages and escaped display. Check human/machine/detail saves with production byte limits after independent original reading. Both installed routes copy/select the complete module; repeat it outside checkout with byte-identical public inputs. CHECKPOINT owns source epochs/results; these checks supply no hosted, installed-platform or scientific/human acceptance (#148/#90/#112) |
| LIVE clinical human/agent exploration | `test_card_clinical_exploration_offline.py`, native clinical/registry/bibliography, nature/access/exploration, knowledge-state, agent/cell/navigation, argument/quantity and fixture/licensing/registry gates. Preserve complete native order/values, separate molecule/indication/citation/registry grains, repeated citations, exact molecule versus NCT support roles, missing/misbound assertions, original request gaps and unknown ledgers, typed phase/list selection, null-last scalar order, foreign capture/cursor refusal, bounded escaped display and original source/indication/back paths. Check human/machine/detail saves with production byte limits, machine-first finite scope and mixed chemical/activity/clinical files. Both installed workflows copy/select the whole new module; qualify its unchanged public inputs and actual copied execution outside checkout. The new selected checkpoint does not replace the preceding 10,050-case full reader epoch or supply hosted/installed/scientific/human admission (#148/#81/#112) |
| Exact typed molecule root returns | Run all 69 cases in `test_card_molecule_activity_exploration_offline.py`: both operand creation orders, repeated no-op displays with duplicate handles, actual initiating-instance/back identity, missing/foreign/type-altered history refusal, production-budget human/machine saves and mixed target activity. The current public LIVE gate passes in 147.27 s / 148.12 s guarded at 2,432,856,064 bytes RSS using eight workers, 10 GiB combined RSS and native threads one. Preserve the scientific wire and genuine SDK205/208/211/216/218 originals. Also run affected global saved/access/navigation/quantity gates, genuine pre-fix inert receiving and historical writer regressions under their explicit original policy. New saving uses @23/@24; older files retain their own format/policy. Hosted/installed and scientific/human admission remain separate (#148/#112) |
| Independent disease association original files | Run the complete `test_card_disease_association_history_offline.py`, `test_card_saved_disease_association_offline.py`, original-integrity and LIVE modules. Preserve all SDK227 case/value/source bytes and exact actual parent/focal graphs; replay all 294 finite requests/333 pages, repeated equal source references, both endpoint directions, raw unknown shapes and missing/conflicting/unfinished support. Fresh external working directories forbid current Cards/science/disease LIVE UI/clients/digesters. Cover unchanged and eight resealed refusals, eight wire controls, original node identity across none/gzip/zstd resaves, frozen catalogs, machine-first/human-only scope, mixed chemical/clinical/activity and explicit second disease contexts. Small public controls use production limits; complete originals explicitly lift theirs. Both installed routes copy/select the complete four modules and unchanged capsule; copied cases add no distinct coverage. New @27/@28 do not change earlier meanings. Use measured bounded cohorts; CHECKPOINT owns current source/results and acceptance limits (#148/#90/#112) |
| Independent clinical original files | Run complete `test_card_clinical_history_offline.py` and `test_card_saved_clinical_offline.py`, alongside the complete LIVE clinical module. Preserve the immutable SDK224 capsule: seven wires/cases, 49 typed requests/210 pages, all actual human/source/back instances and source roles. Actual files and fresh outside-checkout receivers forbid current Cards, science, clinical LIVE UI, clients, item-ref digesters and network. Exercise unchanged and eight resealed semantic controls, eight wire controls, finite missing requests, frozen catalogs and none/gzip/zstd resaves. Small public controls use production limits; complete original graphs declare lifted limits. Both installed routes must copy/select all three modules and the capsule; copied execution preserves every input byte. Logical @25 / physical @26 do not change earlier formats or scientific defaults. Final selected/copy/artifact qualification belongs to CHECKPOINT; hosted, installed-platform and human/scientific acceptance remain separate (#148/#81/#112) |
| Independent exact-origin molecule files | Run all 230 cases in `test_card_molecule_activity_exact_binding_offline.py` and all 24 in `test_card_saved_molecule_activity_exact_offline.py`. Receive both immutable SDK218 operand orders, all 104 instances/96 named views/six machine requests, exact origin mappings and complete source/publication contexts. Cover eight fully rehashed semantic refusals per order and six independently schedulable plain/gzip/zstd resaves. Current Cards, science and LIVE UI are forbidden in fresh independent receivers. Repeat complete modules outside checkout with all thirteen byte-identical inputs: six Python modules, five capsules, README and NOTICE. Both installed routes copy/select the whole new modules; helpers are copied without separate selection. The earlier twenty-case source and 232-case copied receipts retain their prior guard-override scope. All 24 current public-saving source cases pass in 666.38 s / 667.33 s guarded, at 8.414 GiB peak RSS without a save override; all 254 copied cases pass in 972.64 s / 973.63 s guarded at 5,354,504,192 bytes RSS, with all thirteen inputs byte-identical afterward. The selected checkpoint covers 901 distinct cases; broader offline receiving is next. These tests do not imply installed-platform, hosted or human acceptance (#148/#112) |
| Genuine older molecule file before typed root correction | `test_genuine_sdk216_saved_file_preserves_pre_fix_numeric_root_return` byte-verifies the immutable clean SDK216 capsule and actual @21/@22 file, then replays all 96 named views/six machine pages in an inert outside-checkout process. The float request/int return remains explicit under the original Python-equality policy. Run this one-case gate separately with one CPU, 2 GiB RSS, 4 GiB scratch, 600 s, native threads one and host reserve 16 GiB; actual source pass is 51.50 s / 52.40 s guarded at 469,446,656 bytes RSS and zero warnings/swap. Also qualify the existing SDK211 helper-default case, original root-policy control, fixture licensing, actual installed wiring and copied new case. Complete copied selection is 55 cases; collection alone executes none. This control does not fix LIVE or qualify a future interpretation (#148/#112) |
| Actual molecule activity files | `test_card_saved_molecule_activity_offline.py` defines eleven cases, including the genuine pre-fix SDK216 file: actual SDK211 writer, all 96 named human views/six machine requests, source-child scope, machine-first/focal-rebound saving, truthful retained capabilities, plain/gzip/zstd resaves and six fully rehashed semantic refusals. Keep all 493 target records, complete 9/459-link publication context and original quantity operand types. The current complete 54-case copied file cohort passes with byte-identical payload and inert outside-checkout receivers; its four-worker 16 GiB RSS/scratch profile is recorded above. The earlier nine-case receipt retains its separate 704.67 s / 2,284,380,160-byte scope. Positive full-original cases explicitly remove invocation byte limits; production defaults stay fixed. The full local receipt covers 9,786 distinct cases; typed root-return, hosted/installed and scientific/human acceptance remain open (#148/#112) |
| Complete original molecule files | `test_card_saved_molecule_activity_originals_offline.py` defines all 29 SDK205 and three SDK208 scenarios plus twelve boundary controls: 44 cases, all passing. The writer reenacts immutable original operations with current science/sources forbidden; a fresh inert receiver compares every named view/machine page, typed value, native/source support and full publication context. Incoming question scope, exact generic destination/back history, equal endpoint occurrences and graph-local anchor verification have explicit refusals. The copied 54-case cohort includes these same 44 cases and adds zero repeated coverage. Keep the earlier red epochs and original capsules fixed. Complete local receiving is recorded separately from typed-root production follow-up, hosted/installed or human acceptance (#148/#112) |
| Private original molecule human binding prerequisite | `test_card_molecule_activity_binding_offline.py` plus `test_card_molecule_activity_history_offline.py`; byte-verify the immutable SDK211 capsule, hydrate all 104 actual view instances and six machine selections, retain exact flags/origins, full quantities/source/native/publication scope and explicit original Python numeric equality. Forbid current Cards/science/clients/digesters and LIVE molecule UI helpers. Include foreign support/unit/member/payload/question/history/presentation refusals. The private-only `6c99b24` checkpoint joined both private modules and both public save-refusal/older-discovery cases in one process. For the working file increment, the unchanged-source 205-case regression joins both private modules and older discovery; the current LIVE cohort replaces the earlier save-refusal expectation with a guarded round trip using production byte limits. Rejoin both private modules with the current complete LIVE cohort for changed-source qualification. Keep the same-process import-isolation check and owned serial resource profile. This prerequisite does not qualify complete SDK205/SDK208 human replay or inert/copied file receiving (#148/#112) |
| Chemical classification live profile | `test_card_chemical_exploration_offline.py`, native classification, human/nature/access/navigation/selection, saved historical, argument/quantity and copied installed scope gates. Preserve genuine SDK192 canonical native bytes and original retained menus, source-stated identity/whole-field support, direct/inherited/unknown assignments, typed false/null versus zero, duplicate positions, source/open/back parity, cache isolation, scope after filtering/projection, explicit bounded deferral, original @15/shared @16 saving, exact requests and preserved older sessions. Run `test_card_saved_chemical_offline.py` and its isolated original SDK193 capsule gate before declaring this panel complete (#148/#112) |
| Shared LIVE literature and native summary values | `test_card_literature_exploration_offline.py`, `test_literature_summary_values_offline.py`, native literature/explanation/located/packet and source-review tests, affected human/agent/nature/context/argument/quantity and historical-reader gates, plus isolated copied receiving. Preserve exact publication identities, full 459-link context, separate query coverage/roles, original support/locators/alternatives and typed false/zero/null. Also run saved literature48, Bio-v2 22, complete activity29, original historical and copied gates for @19/@20 changes. Preserve every genuine SDK202 wire and all 65 original queries; old @17/@18 reads/resaves retain Bio-v1. Deliver new modules/capsules once in each installed workflow; local qualification does not replace installed-artifact or exact-head hosted gates (#148/#108/#112) |
| Original bioactivity saved reading | `test_card_saved_bioactivity_offline.py` defines 29 cases over the genuine SDK200 projection: nine original wires, three grains, finite exact requests, quantity and source-state distinctions, full publication context, support/back closure, fresh inert reading, resealed tampering and repeat saving. Run live bioactivity, affected human/agent/quantity/argument/history/transport cases and the copied installed consumer. Keep semantic @17/shared @18 separate from frozen older bindings. The complete 709,616,078-byte logical case uses explicit 1 GiB logical and 128 MiB transport limits. Its local 29-case module and outer copied consumer pass under the separate 4 GiB/1,800 s serial and 4 GiB/2,400 s outer-tree profiles above; hosted and installed-artifact qualification remain open (#148/#112) |
| Original nonpolymer assembly exploration | `test_card_nonpolymer_assembly_offline.py` and `test_card_saved_nonpolymer_assembly_offline.py`, native @5/key @2 and all affected assembly/context/human/agent/saved/argument/quantity/transport cases; genuine pre-reader public capsule, default/@4 request identity, shared one-capture evaluation, complete original rows/text with explicit saved notice, partial/duplicate/conflicting native context, mixed original structure questions, closed @7 and explanation-request @2 receiving, inert outside-checkout read, atomic deferral, resealing/coherent reidentification, deliberate budgets and stable repeat saving. Preserve original native @1–@5 and saved @1–@6 bytes; unskipped exact-source CI/governance qualifies the completed block (#173/#148/#112) |
| Structure and declared-component navigation | `test_card_component_navigation_offline.py`, `test_card_saved_component_navigation_offline.py`, `test_original_structure_navigation_offline.py`, and affected structure/context/human/agent/assembly/saved/transport/argument/quantity/copied-receiving gates. Check exact native/literal/qualifier parents, shared explicit @5 result with unchanged direct @4 defaults, repeated positions and uncertain records, original source/open/back, exact clicked-link binding, coherent sibling substitutions, fresh inert reading, repeat saving and `not_saved` for unvisited destinations. Genuine clean-producer live navigation and saved @6/@7 fixtures predate the new verifier; never regenerate them. Format @8 freezes new navigation over unchanged @2 scientific wire. Run original large saved controls separately under the resource guard; qualify unskipped exact-source CI/governance (#173/#148/#112) |
| Component navigation workload diagnostic | Run `devtools/measure_component_navigation.py produce`, `read` and `read-agent` in separate serial resource-guarded processes. Check immutable seed/capsule hashes, complete ordered repeated positions, original root/scientific/source/record parity, exact shared result, bounded complete page and explicit machine-save versus `not_saved` behavior. Record plain human-first versus accumulated agent export separately; no timing thresholds, cold-cache claims or product-limit overrides. Retain receipts, then remove owned synthetic exports (#167/#148) |
| Private exploration state ownership | `test_cell_serialization_support_offline.py`, affected human/agent/original-reader/quantity/transport/persistence gates, genuine old large originals and copied installed receiving. Verify same-session exact byte/digest equivalence with public defensive reference serialization for four natures, nested public mutation isolation, unchanged quantities/literal lookalikes, default caller-owned private restore isolation and resealed support rejection. Preserve frozen predicates and all original checks; separate profiles from unprofiled control/candidate comparisons. No timing thresholds. New cases enter installed CI; use unskipped exact-source receiving (#167/#148/#112) |
| Large historical exploration admission | The frozen-original cases in `test_card_cell_support_offline.py` and `test_card_regional_reading_offline.py` first assert visible default refusal, then pass explicit encoded/decoded budgets equal to the verified 89,849,893-byte original. Stream gzip copying/hash checks and retain the frozen scientific prohibitions; do not raise production defaults or regenerate the fixture to pass CI. Run these memory-heavy gates serially under an owned resource supervisor, separately if host headroom requires (#178/#167) |
| Public exploration file transport | `test_exploration_transport_offline.py` plus all affected saved/human/access/agent/navigation, argument/diagnostic/quantity and dependency cases. Exact original JSON, genuine historical producers, real quantities/support, inert outside-checkout read, resealing, strict single-frame/checksum/expansion and visible positive/None limits, optional backend absence, no unintended imports, atomic no-clobber/replace failures and cleanup. All twelve CI routes additionally smoke the installed API outside the checkout; old Python uses pinned public Conda backports.zstd 1.8.0. New runtime needs its own unskipped exact-source full receptor qualification; #179 also checks inert assembly setup in a fresh module-import process and before the agent catalog test (#178/#167) |
| Saved logical-format admission | `tests/tools/test_exploration_storage_experiment_offline.py`, affected saved literal/scientific/history/shared/filter/chemical, transport, argument and quantity gates, and copied consumers. Admit logical formats @1–@12 and @15 only after recognized wrappers and resource budgets are handled, before inspecting display records. Refuse unknown/experimental or malformed format declarations with the explicit unsupported-format diagnostic. Keep all frozen kernels, genuine original controls and accepted wrapper meanings unchanged; a recognized but malformed historical payload still reaches its original verifier (#148/#112) |
| Zstandard backend qualification | `tests/tools/test_zstd_backend_offline.py` plus comparison/storage/dependency-preflight cases; actual native 3.14 or pinned backport 1.8.0 on 3.11–3.13, genuine native/backport frames, exact typed original bytes, truncation/checksum/trailing/concatenation/expansion refusal and strict report membership. Under the bounded #194 macOS exception, CI emits eight Linux/Windows × Python reports; cross-read all fresh reports with source/tool/backend identity after full exact-head receptor checks. The 14-job CI retains twelve pytest lanes. Historical twelve-platform reports remain separate. No package dependency or public transport adoption (#178) |
| Compressor comparison methodology | `tests/tools/test_compressor_comparison_offline.py`, experimental storage and accounting cases; actual available-backend byte reconstruction, unavailable status without fallback/zero metrics, strict visible budgets, fresh-worker input binding, seeded complete repeats, duplicate settings, mixed hash/backend/RSS refusal and caller-output preservation. Codec timing excludes original scientific receiving; measure that separately with an inert reader. Linux peaks use VmHWM since exec; record unmeasured/platform-specific alternatives explicitly (#178) |
| Experimental storage representation | `tests/tools/test_exploration_storage_experiment_offline.py` and `test_exploration_storage_observation_offline.py`; exact typed occurrence reconstruction, literal reference lookalikes, genuine capsule/inert original receiving, unsupported-format refusal, resealed part/scaffold changes, pre-expansion/input refusal, positive/None overrides and preserved caller outputs. Run the engineering CLI over original public readings with an owned memory supervisor; byte equality is separate from original scientific verification and timings are not budgets (#167) |
| Discoverable navigation previews | `test_card_navigation_preview_offline.py`, all affected human/nature/context/agent/saved/scientific navigation, argument and quantity cases; source-heavy and generic nature contexts, question overflow, actual indices, complete filters/order, no science during display, inert repeat saving, genuine original prefix and resealed unknown policy refusal. Preserve original verifiers; exact-source CI/governance qualification belongs to #148/#112 |
| Historical default context presentation | Complete `test_card_orientation_offline.py`, `test_card_saved_exploration_offline.py` and `test_card_chemical_reading_offline.py`, plus the genuine original text/HTML comparisons in `test_card_protein_context_history_offline.py`. Preserve legacy defaults through resaving, recognize only the documented unmarked orientation producers, keep explicit detached current readings available and refuse unknown owned policy values. Include affected original saved profiles and copied/installed receiving; never update genuine expected output to accommodate a changed default (#148/#112) |
| Original regional chain reading | `test_card_regional_reading_offline.py`, human/nature/structural/source/context/annotation/model, compact cell/selection/access and saved-science/exploration cases; complete versus gapped versus uncomputed original regions, exact chain/relationship locations, duplicate PDB labels, quantity-preserving inspection, no machine-frame growth, detached captured state, bounded escaped previews and independent inert current/genuine old reading. Presentation does not change native rules, schema or stored wires (#148/#173) |
| Original active-site selection binding | `test_dossier_selection_offline.py`, dossier/comparison journeys, residue knowledge/composition and original coordinate cases; frozen exact source item/subject/axis/support/revisions, normalized precedence, compound/fuzzy/missing states, ascending unique union and strict reported positions/axes/numbering/correspondence, coherent region/subset substitutions with original-stage isolation, unchanged Cards/runtime and genuine pre-fix reading; forbid current selectors/support helpers and new queries/credit (#172) |
| Region receiving workload budgets | `test_region_request_budget_offline.py`, argument contracts, native structures/inventory/explanation, public Card tables, human/agent protein/structural questions and saved exploration/history cases; exact interval unions, raw complexity, per-Card aggregate counts, pre-expansion refusal, explicit raised/unlimited budgets, scientific bounds under override, preserved cached selection identity and source/Card inputs, original saved reading without current engines. Use tiny test budgets and a forbidden expander, never host-memory exhaustion (#171) |
| Experimental coordinate/reference admission | `test_experimental_coordinates_offline.py`, `test_scientific_dossier_journey_offline.py`, native structures/inventory/explanation, human/agent/region/source/saved routes, packet full/index/terms/history and argument/quantity gates; exact original canonical support, source/object binding, retained alignment/feature projection, malformed/ambiguous/bounded axes, partial declarations, unknown versus negative completeness, source inspection, independent inert @4 reading, resealed coordinate substitutions and unchanged genuine @3 fixture. Full local-original checkpoint and unskipped exact-SHA CI/governance qualify #170/#148 |
| Experimental declaration admission | `test_experimental_structure_admission_offline.py`, native structures/inventory/explanation, Card human/agent/region/source/saved cases, packets full/index/terms/history and argument/quantity gates; exact declared subject, missing/foreign/alias/conflicting identity, duplicate Card ids, malformed unplaced qualifiers, separate fragments, exact originals and typed source locations, inert new reading, genuine old @2 capsule and resealed scope/support changes. Full local-original code checkpoint and unskipped exact-SHA CI/governance qualify the native correction (#169/#148) |
| Exact structural explanation scope | `test_structure_relationship_scope_offline.py`, direct/Deck inventory explanations, human/agent structures/support/navigation, all saved formats, argument and quantity gates; duplicate labels/states, coarse grouping and explicit maps, cross-Card ids/pins, admitted/fragment/unknown scope, strict selectors before work, exact independent original reading, resealed field/group/exclusion/rule substitution and genuine @1 compatibility. Include a full local-original code checkpoint and unskipped exact-SHA CI/governance (#168/#148). Repeated literal/scientific machine saves preserve roots/bytes (#167) |
| Original structure context | `test_card_structure_context_offline.py`, all Card access/navigation/source/structural/saved/argument/quantity cases and native explanation gates; exact experimental/literal declaration fields, repeated literal PDB labels, captured input/support, separate supplied revisions, missing/null/empty/malformed scope, no rereading science, independent inert @1/@2 reading, fresh semantic field/origin substitutions and genuine old codec without backfill. Duplicate-reference experimental explanations now have the separate #168 qualification (#148) |
| Ligand instance to original parent | `test_card_ligand_parent_navigation_offline.py`, original instance/quaternary/source/model/annotation routes and all Card access/navigation/saved/argument/quantity cases; exact typed parent and occurrence, repeated labels, source/foreign/conflicting/empty scope, separate supplied Cards/revisions, compact literal access, inert independent reading, freshly identified semantic substitutions, swapped related-operation origin, repeat-save stability and genuine old producer without backfill (#148) |
| Persistence copy cost and storage accounting | `test_card_saved_exploration_offline.py`, original scientific/site/quaternary saved readers, all Card access/exploration/navigation/quantity and argument cases; unchanged supplied wire, defensive outputs, original formats and resealed tampering. `test_exploration_storage_observation_offline.py` checks UTF-8 byte accounting, exact typed repetition, duplicate/nonfinite refusal and untouched inputs. Public profiled costs remain observations without speed assertions (#167) |
| Source observation collisions | `test_source_observations_offline.py`, source assertions, aggregation/resolution, refresh/migration/knowledge store, curation/acquisition and derived input support; both merge orders, atomic conflict refusal, typed duplicates and extraction restoration, compatible metadata completion, all annotation alias/date receipts, scoped native comment identity, live/frozen coverage parity, caller isolation and separate original/refreshed pins. Select broader/full offline and exact-source CI for this core insertion change (#166) |
| Whole-model reference navigation | `test_card_model_regions_offline.py`, all Card access/exploration/navigation/history cases, original AlphaFold context/predicted views, structures, native/packet/table/argument/quantity cases; public positive/shared result, fragments/foreign identities/checksums/references/alternatives/history gaps, detached captures, independent inert process, @1/@2/@3 original navigation and genuine @4 producer, exact original region/source/origin and resealed substitution refusal (#148) |
| Original quaternary scientific reading | `test_card_saved_quaternary_offline.py`, live quaternary tests, all Card access/exploration/navigation/history and native oligomer/explanation/packet/table/argument/quantity cases; genuine original live capsules, frozen predicates, explicit @4/mixed adapters, exact original requests/order/units/source closure, independent inert subprocess, coherent result reidentification and resealed policy/schema/type/membership/origin refusal, empty/missing contexts and bounded repeat saving (#148) |
| Live quaternary human/agent interpretation | `test_card_quaternary_interpretation_offline.py`, all Card access/exploration/navigation/history cases, native oligomer/explanations/packet/table/baseline, quantity and argument contracts; one capture/evaluation in either order, all declarations/pairs, exact source membership and destinations, typed selection, partial/uncertain/foreign/missing inputs, bounded atomic deferral, unchanged original capsules/source reading, original scientific saving and unretained saved `not_saved`. Also `tests/tools/test_installed_receiving_scope_offline.py` for declared installed receiving helpers (#148/#165) |
| Quaternary interpretation admission | `test_quaternary_interpretation_scope_offline.py`, explicit historical oligomer/explanation cases, flat tables, public knowledge baseline, disease-identity packets, packet full/index/terms/history, source/assertion/quantity and Card exploration cases; public current positives, foreign/source/uncertain/conflicting inputs, all declarations/pairs, unknown counts versus zero, original source display, exact field scope, genuine original @1/@2 capsule and unchanged older packet projections (#165) |
| Original quaternary source exploration | `test_card_quaternary_source_offline.py`, all Card exploration/access/context/saved/argument/quantity cases and native oligomer/explanation cases; exact public membership, original source/structure destinations, missing/empty/foreign scope, duplicate structure-local IDs, bounded escaped previews, independent saved reading, old capsules and rehashed origin/scope/membership changes (#148) |
| Individual annotation structural navigation / saved operation origin | `test_card_annotation_regions_offline.py`, human/nature/source/structure/access/agent/context/saved/quantity/argument and migration cases; exact item support, original typed indices/axes/native inputs, explicit canonical region sharing, disulfide endpoints, conflicts/unknowns, native revisions, independent inert reading, unmaterialized `not_saved`, genuine @1/@2 history and internally resealed related-operation swap rejection (#148/#161) |
| Native UniProt feature scope and identity | `test_uniprot_feature_scope_offline.py`, `test_uniprot_feature_molecule_identity_offline.py`, domain/additional/mapping/acquisition/residue/migration/refresh/schema cases; every mapped type, full native asserted value versus normalized annotation, distinct molecule/citation/compound/unprojected contexts, exact native duplicates, stable order/retrieval IDs, original support and independent inert saved reading, unknown endpoints, malformed shapes, historical gaps without backfill and refreshed original-pin preservation. Shape coverage includes explicitly synthetic optional molecule labels in all 17 mapped fields (#160/#162) |
| Original saved comparisons | `test_card_saved_sites_offline.py`, native scope/explanations and all Card access/human/context/agent/saved/quantity cases; frozen native conformance, explicit @3 and genuine @1/@2, mixed adapters, exact requests, independent reader with current engines/catalogs/network forbidden, source/related-operation origins, typed/coherently rehashed changes and bounded repeat saving (#148) |
| Compact ligand-site delivery | `test_card_ligand_site_delivery_offline.py`, owning selection/comparison and shared Card access/history/quantity gates; public byte reduction, complete 8 KiB pages, exact reconstruction of every original support location, missing membership, capture/mutation isolation and no repeated science (#148) |
| Compact ligand-site selection | `test_card_ligand_site_access_offline.py`, human comparisons, Card access/selection/context/saved-history/argument/quantity and native scope/explanation cases; one captured evaluation in either entry order, shared result/item identity, exact textual filters/membership/order, display exclusions, mandatory comparison/source closure, bounded atomic deferral, cursor isolation, native outcomes, exact original saved requests and explicit unretained `not_saved` behavior (#148) |
| Human ligand-site comparisons | `test_card_ligand_site_comparisons_offline.py`, Card nature/source/access/structure/context/saved/quantity/argument cases and native ligand explanations; native conformance, one captured calculation, exact original support/annotation/contact links, partial/foreign/uncertain axes, source-declared component context with duplicate indices and foreign-subject refusal, preserved distance units, separate assembly context, bounded literal agent reading, verified saved scientific/origin closure and inert old saved `not_saved` behavior (#148) |
| Ligand overlap coordinate admission | `test_ligand_overlap_scope_offline.py`, native ligand sites/explanation/deck, annotation source identity, packet full/index/history/terms, oligomer and public HK2/exploration cases; exact focal identity/sequence/support, foreign/unknown/fuzzy/compound axes, strict endpoints, original PDBe-KB object binding, native-vs-normalized override, conflicting/unstated revisions, partial positives and no false negatives. Freeze @10 exactly and preserve older readers; qualify @11 with local originals, full offline and exact-SHA CI/governance (#163) |
| AlphaFold original model context | `test_alphafold_context_offline.py`, predicted structures/acquisition, model source panels, navigation/saved readers, packet terms/index/history, migration/refresh/schema and quantities; original checksum/length/isoform support, foreign/unstated identity, invalid/conflicting MD5, fragments, original-input replay, direct input links, unchanged old projection and inert saved reading. Shape/schema and exact-head CI/governance qualify the optional stored context, packet @9 and navigation @2 (#148) |
| Relationship derivation applications | `test_derivation_applications_offline.py`, relationships, extraction/structure mentions, RCSB lineage, quantities, packet terms, Card access/exploration/saved and migration/schema cases; distinct input sets/rules/parameters/engine/output scopes, exact deduplication, premerged conflicts, caller isolation, sealed original-output quantities, unchanged legacy loading/migration and independent inert saved reading. Shape/schema and exact-SHA CI/governance qualify the additive unpublished keys (#156) |
| RCSB contact identity/lineage | `test_rcsb_contact_lineage_offline.py`, owning ligand sites/explanation/deck, RCSB acquisition/structure/inventory, migration/refresh and exploration/saved cases; original-input replay, unidentified instances, equal labels across contexts, ambiguous axes, conflicting flags, quantities, inert history and explicit migration gaps. Run shape/schema gates and exact-SHA CI/governance for the stored optional lineage (#148) |
| Original RCSB nonpolymer instance inputs | `test_rcsb_nonpolymer_inputs_offline.py`, original assembly capture, RCSB acquisition/batch/structures/contact lineage, native assembly and human/saved routes, migration/refresh/persistence/schema/quantity and fixture-delivery cases. Check exact wire and query digest, separate alias/null/missing scope, native versus author IDs, literal duplicate/unsupported values, no qualifier substitution, legacy pins, inert migration and original saved inspection. Record shape; source capture alone does not qualify native physical membership (#173) |
| Original RCSB ligand investigation inputs | `test_rcsb_nonpolymer_inputs_offline.py` checks the primary nonpolymer response, independent of the assembly alias, with public fixtures and a synthetic BTS conflict. Verify literal Y/N, duplicate scores, nulls and absence, the current qualifier projection, immutable historical Cards and migration, Card serialization and independent saved source reading. Run schema/shape and owning ligand plus RCSB acquisition and mapping gates (Forgejo #125) |
| RCSB original assembly generation | `test_rcsb_assembly_generation_offline.py`, RCSB acquisition/batch/structures, contact lineage, quaternary source/interpretation/saved exploration, migration/refresh/schema and fixture-delivery cases; unchanged complete wire versus decoded capture, source parent/order/revision/support, literal null/empty/malformed/duplicate/foreign fields, unexpanded expressions, old assertion pins and inert human/agent reading. Run shape/schema and exact-SHA CI/governance; original inputs alone do not qualify physical membership (#173) |
| Native symbolic assembly operations | `test_assembly_generation_offline.py`, original RCSB-generation/contact/structure and quaternary source cases, argument discovery, region receiving, diagnostic capture and Card-access tests. Check conservative grammar, right-to-left product convention, exact string IDs/duplicates, factored giant counts, all-request refusal before expansion, deliberate positive/None budgets, skipped digestion, source/focal/revision scope, original locations, legacy gaps and Card immutability. Whole-Card/transport memory and original saved scientific adapters remain separate (#173/#174) |
| Native entry-operator key binding | `test_assembly_operator_binding_offline.py` plus the native symbolic integration selection above. Check exact entry/assertion keys, repeated parent projections, duplicate/conflicting/malformed descriptors, missing/null/empty inputs, padded IDs, compact giant ranges, original typed locations, no revision pooling, unchanged explicit generation @1, and operator input/candidate/reference-text refusal before capture or expansion. Declared tuples remain available independently of binding; component membership and geometry stay uncomputed (#173) |
| Native original nonpolymer keys | `test_assembly_nonpolymer_binding_offline.py`, original symbolic/operator/component/occurrence and human/agent/saved assembly routes, source captures, argument/diagnostic/Card-access/quantity and original packet/schema gates. Check independent full native records, incomplete context versus neighbor support, explicit source/entry/entity/record coherence, role/code conflicts, duplicate keys/record IDs without selecting a coherent winner, source-revision isolation, exact original locations, selected-input budget refusal before pin/expansion and positive/None overrides. Default @4, prior rules and saved adapters stay unchanged; qualify opt-in @5 with an unskipped exact-source receiving checkpoint (#173/#148) |
| Native component-key references | `test_assembly_component_binding_offline.py` plus the native symbolic/operator integration selection above. Check distinct polymer-instance/ligand-neighbor bases, unresolved retained scope, duplicate records and labels, conflicting roles/component codes, missing/null/malformed/empty inputs, author versus native keys, explicit entry/parent identity, per-record descriptors and typed locations, no revision pooling, bounded preflight and positive/None overrides. Explicit generation @1/@2 stays exact; no physical occurrence/contact inference (#173) |
| Declared assembly occurrences | `test_assembly_occurrences_offline.py` plus native component/operator/symbolic and their integration selection above. Check compact count factors, component/tuple ordering, repeated declarations and original source/parent/generator scope, per-tuple binding rather than aggregate states, unsupported whole-generator refusal, empty versus missing input, original locations, and independent expansion flags. Guard all requested cardinalities and repeated-ID text before pin/any tuple pool, deliberate positive/None overrides and exact original @1–@3 results; no physical identity/geometry/contact inference (#173) |
| Live assembly exploration | `test_card_assembly_exploration_offline.py`, all affected Card access/human/nature/selection/context/source/navigation/saved/history cases, native assembly/component/operator/occurrence cases and receiving/diagnostic/quantity gates. Check one captured native @4 evaluation per normalized request, exact human/agent parity, all original support/input links and back trails, factored versus unknown/non-applicable counts, strict options/typed selection before work, projection-independent scope, atomic byte deferral and bounded escaped detail. Original assembly @5 saving now has its own independent gate below; raw export, unrelated literal saving and genuine older readers remain supported (#148/#173) |
| Original assembly saved reading / explanation requests | `test_card_saved_assembly_offline.py`, live/native assembly owning gates, all Card human/agent/context/saved routes and argument/quantity cases; genuine original live public capsule, current engines/Card/catalog/fixtures forbidden in a fresh process, duplicate native order, exact options/projection/membership/order, factored/unknown scope, atomic deferral, mixed topics, repeated saving, resealed result/cell/rule/source/identity/selection/navigation changes and original @3/@4 explanation request admission (#176). Preserve original verifiers; qualify the completed reader checkpoint with unskipped exact-SHA CI/governance (#148/#173) |
| Structure-to-assembly navigation | `test_card_structure_assembly_navigation_offline.py`, structure context/navigation/model question rendering, original assembly saved/live/native and all affected human/agent/history/argument/quantity cases. Check lazy exact inventory/relationship/qualifier entry, duplicate labels, shared result cache, complete request/origin binding, unsupported and historical gaps, inert @6 reading, original @1–@5 compatibility and semantic substitutions. Keep original verifiers byte-identical; source-bound local/hosted receipts belong to #148/#173/#112 |
| Protein source-context exploration | `test_card_protein_source_offline.py`, `test_card_ligand_instances_offline.py`, human/nature/access/structure/context/saved/argument/quantity/entities cases; original fields/units/axes and instance indices, structure/component/instance selection, bounded wording, exact subjects, malformed declarations, source-backed navigation, inert saved requests/membership and no duplicate scientific calculations (#148) |
| Readable structural support | `test_card_structural_support_offline.py`, human/access/structural/context/saved/argument/quantity cases; direct original source records, missing support, named original rules/options, literal lookalikes, bounded escaped wording, historical saved membership, independent inert reading and rejection of incomplete source membership (#148) |
| First-version human walkthrough / closeout documentation | Execute `examples/user_journeys/card_exploration.py produce` over the three public fixtures and `read` in a separate process without fixture access; initial protein/nature/context/saved and human/structural tests; Markdown/snippet syntax, example lint and Sphinx checks. Technical script success is not uncoached usability (#148) |
| Researcher review kit | Rehearse `examples/researcher_review/prepare.py` with the three declared public fixture Cards, network attempts forbidden, exact export/reload pins and a nonempty-output refusal before acquisition. Check the manifest and notices, then load copied inputs outside checkout and exercise opening/topics, complete source/return inspection, empty recovery and separate-process saved reading with Card construction/acquisition forbidden. Check participant snippet grammar, local links, example lint/format and warning-fatal Sphinx. This is development/editable preparation, not a clean installed gate, a scientific verdict or observed B7 usability; no full suite is required for this documentation/helper-only scope (#148/#112) |
| Caller-owned diagnostic policy | `test_diagnostic_policy_receiving_offline.py`, SMonitor integration, argument contracts, bioactivity and quantity cases; fresh import/reload/emission, pre-collection diagnostic refusal, native errors, retained Card outcomes and filtered/failed catalog delivery (#150) |
| Structural cell support and delivery | `test_card_cell_support_offline.py`, structural agent selection plus human/access/saved/argument, native structural/state/explanation, quantity and diagnostic cases; exact cell identity/value/support paths, missing assertion members, atomic typed deferral for large values/qualifiers/membership, next-page delivery and original frozen producer reading (#148) |
| Public arguments/diagnostics | `tests/core/test_argument_contracts_offline.py`; owning API cases; SMonitor/diagnostic cases |
| Human source/ontology wording | `test_card_human_labels_offline.py`, `test_card_method_preview_offline.py`, human/access/context/saved/argument and native structural/coverage/quantity cases; original source roles, whole-declaration reference guards, unknown versus empty selection, missing/partial method support, methods/units, synonym scope, recorded derivation, literal lookalikes, bounded escaped previews, earlier saved label filters and independent inert reading (#148) |
| Structural agent selection | `test_card_agent_selection_offline.py` plus human/access/argument, saved exploration, native structural/state/explanation, quantity and diagnostic cases; typed filters, exact membership, missing-last deterministic order, bounded pages/cursors, original support, historical policy checks and exact saved variants (#148) |
| Portable scientific exploration | `test_card_saved_science_offline.py` plus literal/human/access/argument, native structural/state/explanation, quantity and diagnostic cases; historical bytes, original decisions/support, independent readers with current rules/catalogs/columns forbidden, exact requests/focal captures, quantities/filter predicates, region prerequisites and coherent rehash/rebinding refusal (#148) |
| Portable literal/field exploration | `test_card_saved_exploration_offline.py`, human/access/argument and native structural/coverage/quantity cases; independent inert process, unchanged snapshots, source/unit/request/membership closure, missing/ambiguous destinations, history preservation, fresh cursors, atomic failures and rehashed tampering (#148) |
| Captured contextual navigation | `test_card_context_navigation_offline.py`, human/access/argument and native structural/coverage cases; exact return/profile transitions, original source and endpoint links, missing/ambiguous context, supported identity graphs, duplicate/revision/pin handling, mutation/cycle/cache isolation and bounded escaped display (#148) |
| Initial nature profiles and coverage | `test_card_nature_exploration_offline.py`, human/access/argument, native knowledge-state/explanation and quantity cases; exact source/quantity/method support, hierarchy/identity separation, typed literal keys, unrecognized shapes, original state/count parity, lazy capture/explanation cache, no new attribution and bounded escaped previews (#148) |
| Human protein journey | `test_card_protein_exploration_offline.py`, human/access/argument and native structural cases; supported field values, original assertions/back navigation, explicit canonical region/identity guards, shared cache, preserved unknowns and bounded escaped previews (#148) |
| Shared structural exploration | `test_card_structures_exploration_offline.py`, original structures/inventory/explanation/knowledge-state and human/access/argument cases; exact existing outputs, original support/rules/exclusions, scope gaps, shared cache, typed units, projected byte limits, complete deferral and navigation (#148) |
| Human literal Card exploration | `test_card_exploration_offline.py`, literal access and argument contracts; shared one-time capture, full typed locations, complete item sequences, original support/conflicts, navigation/selection identities, Unicode search, bounded escaped rendering and preserved quantity units (#148) |
| Bounded literal Card access | `test_card_access_offline.py`, argument, quantity, knowledge-store and Card schema/policy cases; exact reconstruction and snapshot locations, fixed byte/record limits, foreign/retry cursors, Unicode/large-key deferral, quantity codec/seal, no scientific/source calls and atomic export (#148) |
| Named literal molecule discovery | Complete `test_card_molecule_literal_topics_offline.py`, literal/human/saved/chemical/orientation/navigation, argument, quantity and diagnostic cases. Preserve original ChEMBL/CCD/PubChem fields, source-store ordinal order, units, support/quality/rules, missing/null/empty/malformed scope, fixed captures and foreign-location refusal. Fresh saved reading forbids Card construction and descriptor regeneration; explicit current discovery leaves original observations unchanged. The new copied-receiving control in `test_installed_receiving_scope_offline.py` runs all 17 cases with only three public inputs and complete receptor integrity; verify both installed workflow hooks. Retain the genuine pre-change SDK260 catalog and its independent read/resave control. No Card/scientific schema or new scientific selector (#148/#112) |
| Source/assertion identity and acquisition | `test_source_assertions_offline.py`, `test_source_acquisition_offline.py`, `test_source_access_offline.py`; owning source/mapping cases |
| gnomAD operation observation / prerequisites | `test_gnomad_acquisition_offline.py`, source/acquisition/refresh and comparative journeys; actual GraphQL aliases/revisions/count bases, unavailable fixtures, partial failure, exact pins, inert readers and no source client without gene identity (#108/#141) |
| Open Targets upstream prerequisite | `test_disease_source_acquisition_offline.py`, disease associations, enrichers, knowledge-state and refresh cases; forbidden constructors/calls, no operation/resource credit, actual native non-binding outcomes, exact valid-gene science and historical pinned refresh (#142) |
| Source-local upstream prerequisites | `test_source_prerequisites_offline.py`, owning DISEASES/ClinVar/SKEMPI/SAbDab/disease-card, enrichers, knowledge-state and refresh cases; forbidden clients, unknown counts, actual empty/missing/failing outcomes, retained source credit and original/corrected pins (#143) |
| Derived disease identity coverage | `test_disease_identity_coverage_offline.py`, disease-card/explanation/journey, packet and packet-terms cases; exact identifier diagnostics, blocked/failed/unknown/mixed scope, MedGen UID prerequisites, historical @1/@2 rules and @6 packets, inert readers and original pins (#144) |
| Comparative native response contracts | `test_comparative_response_contracts_offline.py`, OMA/UniRef/gnomAD/GTEx cases; malformed and unanswered envelopes stay connector failures, while explicit empty/null answers preserve absence (#137) |
| Comparative genomic scope | `test_scoped_tissue_usage_offline.py`, gnomAD and migration cases; wrong/missing assemblies and chromosomes, transcript versions, union coverage, overlapping conflicts, nullable tissue values, explicit legacy behavior and both independent report formats (#138) |
| Comparative explanations | `test_comparative_explanation_offline.py`, `test_comparative_support_journey_offline.py`; exact sequence/tissue pins, selected/alternative support, actual genomic intersections, term joins, incomplete/foreign scope, historical rules and inert independent readers (#91/#138) |
| Comparative execution observation | `test_comparative_operations_offline.py`, comparative/explanation/scoped-tissue, attribution and packet cases; exact ordinary-view science, explicit-context execution, reused input support, historical rules, genuine provider absence/failure, changed/misbound pins and independent inert saved bibliography (#108) |
| Persisted comparative journey | `test_comparative_support_journey_offline.py`, comparative operation/explanation/scoped-tissue, attribution and packet cases; `@3` result/support/credit bindings, workflow union, partial support, immutable original exports, distinct reacquired executions, historical `@1`/`@2` compatibility and refusal of rehashed/misbound sidecars (#108/#112) |
| Comparative bibliography | `test_comparative_bibliography_offline.py`, comparative/journey, gnomAD/GTEx/source acquisition, attribution and packet cases; complete verified collective-author exports, pext-only real method-description credit, unknown native revisions/entry studies, unavailable/failed access and invalid support, inert original readers and misbound method scope/citations (#108/#112) |
| Native supplied files | `tests/tools/test_source_snapshot_offline.py`, `test_bound_native_snapshots_offline.py`; affected source tests with applicable public/local scope |
| Native AlphaFold ModelCIF metadata | `test_alphafold_modelcif_intake_offline.py`, archive/API/acquisition/context/range/fragment/navigation/argument/enricher/schema cases; actual original gzip/plain bytes, complete non-atom-site columns, explicit source binding before I/O, unknowns/alternatives, no filename/API identity inference, visible budget refusal and deliberate overrides, optional-parser diagnostics, human/targeted-agent/source/back and independent saved reading. Scientific native correspondence questions remain a separate next step (#148). |
| Source registration/card contribution | `test_source_registry_offline.py`, `test_enrichers_offline.py`, knowledge-state and packet coverage; `tools/source_registry.py --check` |
| UniSave entry versions | `tests/tools/test_uniprot_history_offline.py` covers the original index and two flat files, inclusive release days, gaps, conflicting identities and dates, absent files, response limits and disconnected replay. Include `test_rcsb_history_offline.py` for shared date selection, `test_pdb_entity_deck_offline.py` for current-entry navigation and `test_alphafold_modelcif_reference_offline.py` for the shared CRC64 function. |
| UniSave annotation comparison | The same UniSave module checks original 3Q37 and 1TCD lines, sequence support, missing or competing statements, shared acquisitions, per-side isolation, calendar limits and replay. Include `test_property_history_offline.py`, `test_argument_contracts_offline.py` and `test_openplbind_offline.py` for shared selectors. |
| Versioned PDBML headers | `tests/tools/test_rcsb_history_offline.py` checks listings, original headers, audit ordering, digests, bounded transport, missing revisions and disconnected replay. Date cases cover 1TCD and 4HHB, inclusive cutoffs, same-day updates, conflicts, unavailable files and replay gaps. Include `test_pdb_entity_deck_offline.py` for the shared header reader, RCSB acquisition, transport and archive checks, source registry and fixture delivery. |
| PDB reference segment comparison | The same module covers original 4HHB revisions 1.2 and 2.0, 3Q37 disjoint ranges and separate accessions, missing 1TCD 1.3, local row keys, insertion codes, incomplete mappings and replay. Include UniSave and stored property history, argument contracts and AlphaFold acquisition for shared selectors. |
| Independent reference histories | Run `tests/tools/test_reference_history_offline.py` with both native history modules, argument contracts, source acquisition, retrieval archive and PDB entity Deck tests. Check partial coverage, missing histories, one trace, disconnected replay and current reads with history blocked. |
| Fixture delivery | `test_fixture_delivery_offline.py`, `test_fixture_licensing_offline.py`, `test_source_registry_offline.py`; `tools/fixture_delivery.py --check` and `tools/source_registry.py --check`; the packaged catalog and capabilities page also depend on the delivery inventory, so regenerate them with `tools/source_registry.py --write` after changing that inventory; prove public tests with local inputs absent |
| Identity/relationships/selection | Owning resolver/mapping/aggregation/conflict tests; no sequence/name/number similarity merge |
| Whole molecules | `test_find_molecules_offline.py`, `test_card_find_in_offline.py`, argument contracts and resolution. Check a standalone CCD group, a group within a protein, a partial union, verified copies and the bounded Recorda output. |
| Native recognition | `test_boundaries_offline.py`, `test_native_recognition_offline.py`, `test_molecular_system_query_journey_offline.py`, `test_molecular_query_offline.py`, `test_direct_property_lookup_offline.py`, `test_direct_chemical_links_offline.py`, `test_pdb_entity_deck_offline.py` and `test_tile_transition_acceptance_offline.py`. Preserve repeated positions, empty entities, explicit assignments, source-scoped conflicts and incomplete chemistry after reopening (Forgejo #23). |
| Supplied FASTA protein Cards | `test_supplied_fasta_offline.py`, `test_molecular_query_offline.py`, sequence candidate normalization, migration, Card shape and persistence checks. Preserve exact record scope, declared taxon and absent canonical identity (Forgejo #173). |
| Card/schema/migration | Card, migration and frozen-card tests; `tools/card_shape.py`, `tools/validate_schema.py`; unpublished additive changes only |
| Refresh request scope | `test_refresh_scope_offline.py`, enricher/migration/source-acquisition and owning fixture cases; every declared selector, failed/blocked/excluded requests, nondefault parameters, historical gaps, conflicts before acquisition, caller overrides and exact original pins (#139) |
| Quantities | Quantity/measurement/native-unit tests, seals and non-default unit policy across serialization and consumers |
| Pinned persistence/packets | `test_knowledge_store_offline.py`, `test_knowledge_packets_offline.py`; historical pins, tampering, foreign/missing states, migration |
| Stored property history | `test_property_history_offline.py`, `test_navigate_offline.py`, `test_knowledge_store_offline.py` and the [TcTIM example](../examples/user_journeys/property_history.py) cover local cutoffs, repeated pins, concurrent saves, tampering, getter support, units, release metadata and incomplete coverage with acquisition blocked (Forgejo #14). |
| HTTP response lifetime | `test_http_lifetime_offline.py`, HTTP/retrieval-archive/source-acquisition and affected source cases; discarded retry and replaced archival response closure, failure/interruption cleanup, readable caller-owned raw errors, source translation and body-dependent absence/fault classification (#151) |
| SQLite connection lifetime | `test_sqlite_lifetime_offline.py`, `test_storage_offline.py`, `test_deck_meta_offline.py`; explicit closure on success, empty reads and failures, committed round trips and rollback of failed deck replacement (#133) |
| Derived residue knowledge | `test_residue_knowledge_offline.py`, `test_residue_tracks_offline.py`, `test_residue_composition_offline.py`; declared axes, support and ambiguous denominator |
| Terms/admission | `test_terms_offline.py`, `test_packet_terms_offline.py`, `test_disease_deck_admission_offline.py`; original kept/excluded support |
| Attribution/literature/clinical | Source acquisition and relevant attribution/extraction/article/reference tests; original portable sidecars and bibliography gaps |
| GTEx access observation | `test_gtex_acquisition_offline.py`, owning GTEx/acquisition/attribution/refresh cases; requested dataset versus unknown revision, returned versus selected rows, fixture unavailable/failed/empty states, archive replay/retries and an independent inert pinned reader (#108) |
| UniRef page observation | `test_uniref_acquisition_offline.py`, owning UniRef/acquisition/attribution/refresh cases; individual page releases, caps, continuation, partial failure, fixture availability, replay/retries, scientific equivalence and independent inert pinned reading (#108) |
| UniRef pagination termination | `test_uniref_acquisition_offline.py`; empty/nonempty cycles, distinct empty chains, logical-page versus nested transport retry budgets, exact boundary exhaustion, row-ceiling precedence, failed card support and original archive reuse/replay (#140) |
| OMA operation observation | `test_oma_acquisition_offline.py`, owning OMA/acquisition/refresh/comparative cases; OMA versus UniProt name-resolution sources, native revision gaps, batch ambiguity/partial failure, local input availability, selected-row scope, retries/replay, exact scientific equivalence and independent inert reading (#108) |
| Independent scientific journeys | `test_user_journeys_offline.py`, `test_molecule_target_journey_offline.py`, `test_disease_entities_journey_offline.py`, `test_clinical_bibliography_journey_offline.py`; public examples and original readers |
| Scientific review dossier | `test_scientific_dossier_journey_offline.py`; explicit structural/assay criteria, native quantities/context, located-mention scope, exact support and original credit, independent inert reading and reacquisition, historical `@1` and native-context `@2`, missing qualifiers versus source absence, complete criterion inputs/outcomes/unknown reasons, refusal of coherently edited and rehashed artifacts with regenerated Markdown and original-stage isolation (#146) |
| Saved clinical/reference journey | `test_disease_entities_journey_offline.py`, clinical/registry/article/source-access and indication-bibliography cases; `@6` explicit NCT/PMID scope, native statement pins, collective authors, failure/unavailable/empty states, original sidecars after reacquisition, inert readers and refusal of rehashed scientific/access changes. Verify genuine historical `@5` without broadening its query. |
| Located primary-source review draft | `test_literature_source_review_journey_offline.py`, literature/curation-store/article and fixture-delivery cases; native publication/subject/rights, agent preparation with pending scientist review, drafts outside card knowledge, refusal of imported curations and unqualified @1, inert separate reader, rehashed semantic/provenance changes and preserved exports |
| HK2/notebook reports | `test_hk2_test_system_offline.py`, `tests/tools/test_card_notebook_offline.py`; exact saved card/report regeneration |

Core filenames in the table are relative to `tests/core/` unless another directory
is stated. Broaden the selected scope when changes affect shared contracts, schemas
or multiple routes. The full offline suite is a code checkpoint; it is not required
for every documentation-only or exploratory change.

## Clinical registry and bibliography guards in development

Native ClinicalTrials.gov study/reference observation, exact integrity, explicit
Europe PMC bibliography and collective authors preserve separate requested scopes,
original sidecars, missing/failed/unqueried states and publication pointers. The
[clinical report](pending_proposals/clinical_registry_checkpoint.md) records its
receipts; complete clinical breadth and bibliography remain #108 work. The separate `clinical_bibliography_example@1` journey selects one native NCT
and three PMID from the unchanged molecule input. Its independent subprocess
tests cover original pins/exports, distinct clinical-only reacquisition, absent
local files, failed registry access, missing PMID/module versus explicit empty
references, no citation parsing and refusal of coherently rehashed edits. The
saved reader forbids source clients, SDK scientific views and new credit.
These fixture checks do not establish live availability or clinical usefulness.

## Traceability and extraction guards delivered in 0.13.0

Per-source acquisition cases cover native bytes, query/time/version bases,
empty/failure/reuse/retries/cuts and detached traces. Attribution, extraction,
article metadata, pinned explanation and persisted-pipeline cases retain original
scientific support separately from observed execution and bibliography. Saved
readers forbid source access, derivation and new credit. Source-specific coverage
and the detailed delivered cases remain in the archived test descriptions and
[SOURCE_ACCESS.md](SOURCE_ACCESS.md).

## Independent-user journey acceptance (#112, after 0.13.0)

The [journey acceptance report](pending_proposals/independent_user_journeys.md)
records protein/comparator, molecule/activity and bounded disease/entity behavior.
Examples live in `examples/user_journeys/`; regression tests run producers/readers/
reacquisition in independent processes and reject modified or misbound artifacts.
Original reports preserve their named format/rules and gaps. A current reader must
not silently recompute an old report under new rules.

Public TcTIM/HsTIM/HK2 inputs provide generic acceptance without private program
content. Real consumer-owned Evidence, modeling and shared Recorda interpretation
remain independent owner-local integration work; stand-in consumers cannot close
those contracts.

## Fixtures

Frozen public source responses keep their own declarations in `temp_data/NOTICE.md`.
No private/pilot data enters fixtures. Preserve source, date, applicable licence,
native revision basis and modifications. Code MIT does not license source data.

The reviewed recovery inventory records repository versus local-only file delivery.
Local-only originals are ignored and rejected from the Git index by the delivery
gate; they remain available for explicit local native qualification. New fixtures
need reviewed file decisions; changed bytes or source terms invalidate an old
receipt. Unknown permission never becomes permission through a successful test.

## Local checks and CI checkpoints

Collection-time synthetic inputs must be deterministic on every supported Python
minor. The [gzip clock correction](pending_bugs/ci_gzip_parameter_clock.md)
sets `mtime=0` in all eight affected parameter decorators: Python 3.14's default
must not hide an older minor's wall-clock header. Keep malformed-input assertions
and originals unchanged. The owning 574-case gate additionally runs with different
legacy gzip clocks per worker and includes `--local-source-inputs`; its initial
nine-pass/35-skip control is not full original receiving. Hosted recovery still
needs the corrected exact SHA across the required matrix.


Saved chemical reading also exercises optional Zstandard transport. On Python
3.11–3.13, source, public-Ackredit and staged installed receiving provision the
same pinned `backports.zstd=1.8.0` qualification backend; Python 3.14 uses its
native backend. In staged receiving, verify the clean installed artifact before
adding the codec-test backend. This provisioning does not make Zstandard a
mandatory runtime dependency or permit skipping its scientific assertions. The
migration checkpoint exposed the previously missing installed-lane provisioning
in run `42269421773`; retained failure logs and corrected-head CI remain separate.

Run each applicable gate separately and read its result:

The optional Card application (#154) adds `tests/explorer/` and
`tests/core/test_package_data_offline.py`; changes to its Card/session boundary
also select the owning human and original saved-reading gates. The loopback
test requires aiohttp and may skip only in a headless closure; a qualified
application gate provisions its declared optional cohort and verifies no skip.
Run frontend typecheck/build in `frontend/explorer/`, retain package-data/source
checks, and receive `devtools/explorer_journey.mjs` through the owned resource
observers. Its actual Qt/installed-wheel checks complement headless tests;
Linux/Xvfb software receiving does not qualify native graphics or other OSes.
See the [S1 receipt](evidence/interactive_card_app_checkpoint_20261113.json) for
the exact current scope and [implementation plan](pending_proposals/interactive_implementation_0160.md)
for remaining work and the provider boundary.

For saved-reading admission, select `tests/explorer/test_reading_upload_offline.py`
with the explorer/workspace and package-data gates. Check per-route budgets,
inclusive exact length, oversized declared and chunked input, inert native
decoding, malformed input and stale revisions. Build and typecheck, then run
`devtools/deck_explorer_journey.mjs --reading-upload <original-workspace>` on the
retained public BTS workspace that exceeded the earlier 16 MiB picker limit.
Check the fresh **Open reading** route and both retained panes after a refused
selection. Use the [receiving record](evidence/interactive_reading_upload_checkpoint_20261123.json).
For background picker verification, check that progress and the previous
reading remain available while the verifier occupies its own slot. Verify
cancel and retirement, exact-once adoption, newer reading/reference
preservation, explicit retry after a finished unclaimed result, and the
same inclusive declared/chunked bounds. In Qt, exercise cancel, navigation
during verification, then successful opening and Back using the same
portable original. See the [background receipt](evidence/interactive_background_reading_open_20261126.json).
For `--reading` startup, include the bootstrap tests and observe the native
window before verification finishes. Exercise the complete and prepared
readers on the same original, preservation after Cancel or malformed input,
and opening a new Card in that same session. Verify the inclusive local file
limit and normal close/recovery from an admitted reading. See the
[startup receipt](evidence/interactive_background_startup_20261126.json).

For toolbar background saving, include `tests/explorer/test_workspace_status_offline.py`
and `tests/explorer/test_workspace_offline.py`. Verify stable workspace
revision admission, navigation before publication, duplicate writer refusal,
exact saved-position reopening, query history, cancellation immediately before
publication and refusal after publication begins. Simulate failed publication
and verify that the previous original and its receipt remain available. In Qt,
check Back during verification, native close waiting for the current save,
the dirty state of later navigation and the output of **Reopen workspace**.
For a save from the original position of a prepared scope, verify one complete
admission, identical decoded portable bytes and the exact captured return point.
Include gzip and Zstandard originals, refusal of a mismatched digest or position,
and a save started after navigation that writes the newer position.
For a return within the original Card trail, cover Back in a repeated Deck
occurrence and a breadcrumb jump in a standalone Card. Compare both native
packet maps and their component addresses, the new current position and
remaining trail. Independently reopen the output. Refuse a mismatched
captured position and a changed original suffix even when the candidate
would omit that suffix. A Back that exits to the Deck uses ordinary composition.
For Card paging, reopen the second item page of a repeated Deck occurrence
and a Unicode text page. Verify the typed offsets, exact visible rows or
text, original packet addresses and exact Back. Cover a journal combining
paging and Back, a boolean offset rejected by the reading, and an out-of-range
offset rejected by complete candidate admission.
For an opened literal source detail, use a workspace @1 with an independent
active Card at a repeated Deck occurrence. Check that the original and
candidate Card packets are independently admitted, the unchanged Deck is
admitted once and its full logical cost is charged. Reopen through the full
reader and compare the assertion, resolved locations and Back. A substituted
original digest must refuse before the destination is created.

For historical scalar comparison, cover exact JSON types, escaped and Unicode
strings, large integers, signed zero and rejection of non-finite floats. Run
native historical receiving for the affected adapters. With the public TcTIM
prepared workspace, save from the retained ligand-site topic and reopen
through an independent complete reader. Compare exact result and ordered
rows, Related, the original source, Support and Back. Fix lookup identifiers
only in the byte-equivalence control.

For exact retained site saving, check that a single topic open from a prepared
standalone Card keeps the original component address and admits the packet
once. Reopen recent and fresh, comparing the site, support operations and
exact Back. An ambiguous original node uses ordinary composition. A mismatched
original digest or captured return point refuses before publication. Keep the
original-file budget and candidate logical byte accounting in force.

For retained Deck activity, begin on a prepared trail with a repeated Card
and return to its overview. Open the recorded activity, reject a continuation
from another occurrence of the same Card and save to a different application
position from the original. Keep the native Card and Deck component maps
identical. Reopen through the complete reader and check Related, Support and
Back at the saved occurrence. Also exercise a direct topic open from the
prepared BTS overview, independent of the Back-and-topic journal.

For a prepared Deck trail starting at original activity records, open the
recorded activity context and retained assay from the visible rows. Compare
the panels, native units, Deck occurrence and both Back steps with the complete
reader. Refuse to call the complete reader during the valid prepared route.
Remove an assay block and check complete recovery, the replacement cache
generation and original file bytes.
Save from the prepared assay through the background writer. Verify the new
original with an independent complete reader, including the full assay panel,
the exact Deck occurrence, the activity context and both Back steps.
Assert one admission of the original components, exact packet maps in the
saved workspace, and refusal to publish for a different captured position.
Open the saved assay in a fresh prepared reader, use Back twice and follow
the same recorded activity links. Verify the original assay and occurrence
and both Back steps again with complete admission forbidden.

For a query started from an unchanged prepared reading, save the acquired
Card and report through the background writer. Check that the original
return context and native packets survive one complete candidate admission.
Verify refusal for a mismatched return point and ordinary receiving after
moving the reading or exceeding the reuse budget. Open the new workspace
in a fresh reader and compare the report, link, Deck occurrence and filter.

For a prepared reopening of a saved query with one prior reading, compare the
literal report, acquired Card and exact Deck return against complete receiving.
Check fresh picker and direct workspace reopening, reference fallback on both
positions, save of the unchanged bytes in one complete admission, and save
after returning to the prior reading. Remove the report block and verify
complete recovery, generation replacement and zero new source requests.

For several saved queries, include an original report without a reading and
two different reports that retain the same Card. Compare exact report order,
choices and each independent return. Verify a byte-identical unchanged
gzip save and a save after earlier returns that contains only the original
packets used by the retained contexts. Move a reading and check one shared
admission of the original during replay. Remove a historical report block
and verify that complete recovery restores the full history.

For broader prepared workload qualification, receive the same public BTS
activity and longer query-history archives in the editable checkout and
with a locally installed wheel. Start fresh processes for the complete
reader, empty-cache preparation and repeated prepared openings. Record
peak process RSS and managed cache size. Remove an owned cache block,
save from the repaired generation and require exact return through a
fresh complete reader. Check the rendered prepared and saved paths in
Qt. The [workload receipt](evidence/interactive_s62_saved_workloads_20261129.json)
records the Linux and dependency scope.

For shared format-36 Card verification, exercise an independently attached
Card and a Deck member with identical graph records and different roots.
Check full physical binding and budgets for both packets, the exact view
and support for each root, separate captures and navigation registries,
and new lookup namespace isolation. Include a resealed wrong root, a
changed physical record under the old address, a distinct non-root token,
a copy failure and insufficient workspace logical capacity. Independently
reopen the BTS activity save and verify the five-entry BTS Deck as a
control with no eligible overlap.

For workspace saving from the opt-in scoped reader, include
`tests/explorer/test_workspace_scope_offline.py` and
`tests/explorer/test_workspace_status_offline.py`. Verify the exact saved
source and Back trail with the complete reader, including repeated Deck
occurrences and a scoped reading in opened query history. In Qt exercise
dirty-state cancellation, Save workspace and reopen, and cached reopening
through the file picker. Check that the files previously saved remain intact.
For workspace @2, also check binding to the exact Deck occurrence, native
view identities, typed page offsets and refusal of altered records after
resealing. Receive workspace @1 and @2 through the complete, scoped and
local indexed readers.
For Sources on a prepared trail, compare the original source list, typed
pages, exact assertion and Back with the complete reader. Exercise both a
Card and an exact repeated Deck occurrence, refusal of an off-page item
and early refusal when the original save closure is absent. Verify that an
unsupported action still restores the complete original reading. The
private scope cache format changes independently of the portable workspace.
For a prepared workspace @1 with an attached Card, save after opening a
Sources assertion and after returning to its list, including an intervening
page change before opening the assertion. Check one native Deck admission,
the original Deck component, the retained visit, the resolved assertion
locations and the exact Back trail after complete reopening. Reject an
incorrect original digest before publishing an output.
For the Sources save notice, verify current and previous-query blockers,
unchanged unsaved status, disabled workspace saving and preserved output.
Exercise the workspace bar, closing and replacement with the actual Qt
complete and prepared readers. Return to the Card, save and reopen the
original position. See the [save guidance receipt](evidence/interactive_workspace_save_guidance_20261126.json).
For canonical envelope reuse, compare its seal and UTF-8 length to the
writer and recheck the address of each native component. Include non-ASCII
text, signed zero, adjacent numeric kinds and a newly sealed envelope that
retains an old Card or Deck address after changing its bytes. The inner
native and total logical-size gates still apply.
For composer-side byte reuse, compare the written envelope to the canonical
serializer. Include native numeric keys whose order changes after JSON
normalization, tuple values and query workspaces with original components
alongside newly composed packets. For a scoped Sources save that falls back
to complete composition, count one read of the original and require complete
reopening with exact locations and Back.
For the format-36 writer's decoded-byte check, compare its measured sealed
size to canonical UTF-8 for a packed packet and both format-35 fallbacks.
Include Unicode and typed scalars. Verify that the exact limit is accepted
and a one-byte-smaller limit refuses the write before sealing. Compare the
sealed packet from the same public Card capture with the previous writer.
For the format-36 packing cache, put a literal string with an exact physical
record address next to an actual reference to that record. Require both to
reopen with distinct native types. Check the exact logical-byte boundary
and the frozen typed packets at zero, tiny and normal memo capacities.
For shared canonical Deck bytes, compare the workspace digest and component
address with the independent encoding. Include a Unicode application field
with a seal-like string and numeric types. Exercise workspace, component,
Deck and native Card rejection independently, standalone Deck receiving,
and the exact logical ceiling with a one-byte-smaller refusal.
For enclosed format-24 and format-36 Card encoding, verify that each
physical packet is encoded once per admission for both the direct Card
and the Deck member. Check exact canonical bytes, typed values, foreign
wire bindings, invalid independent digests and the original logical
budget. Reseal outer layers around an altered Card record or seal, and
check that an invalid workspace reports its own failure first.
For format-36 scalar-length reuse, select
`tests/core/test_exploration_shared_values_offline.py` with the workspace
and native Deck gates. Check repeated Unicode keys, integers and
booleans, both floating-point zeros, identical expanded byte counts,
one-byte-over-budget refusal and a separate cache for each decode.
For the canonical encoder and format-36 mapping traversal, compare frozen
writer bytes and physical seals, and check nested ordered Unicode keys.
Reseal malformed mappings with duplicate, descending or non-string keys
and malformed or absent reference targets. Keep the full native and
workspace logical charges and exercise plain and compressed transport.
For shared capture verification, select the native Deck and complete,
scoped and indexed workspace readers plus the shared-value and composition
gates. Check that an exact capture runs schema, quantity and snapshot checks
once per admission, that a new admission checks it again, and that each
component retains independent data and indexes. Include two resealed
substitutions with the same snapshot pin, one with changed source order and
one without its quantity seal, and preserve the original logical byte charge.
For historical @24 scientific replay, receive two separately sealed SDK218
packets with exact capture and result tokens. Retain separate native
addresses, access objects, logical charges and expected-digest refusal.
Confirm that the public BTS workspace coalesces its six historical
expectations and preserves the original assay and both Back steps.
For packed @24 header verification, forbid synthetic seals during a
complete packed receive. Reseal an altered origin policy or view
membership and confirm refusal by the historical predicates. Include the
genuine SDK216 legacy receive and preserve the independent @24 digest,
workspace logical charge, and original BTS assay save bytes.
For native retained-view verification, include the literal Card access and
saved knowledge-comparison gates. Check direct and retained lookup locations,
detachment of returned paths, typed index refusal and exact JSON cell member
and support checks. Preserve integer, float and Boolean distinctions, both
floating-point zeros and the independent quantity-record verification.
For native item-reference reuse, include the shared-value and saved Card
gates. Verify the same view and Back chain through literal and packed
readers. The packed reader recalculates item identities from each result and
typed location, checks original item closure and selected membership, and
refuses a different selected order at an unchanged original view address.
Keep historical occurrence-aware views on their owning verification route.

For the temporary reference reading, select
`tests/explorer/test_reference_reading_offline.py` with the explorer and package
data gates. Check repeated Deck occurrences, exact source/Back, both revision
boundaries, refused actions, inert saved reopening and the primary save status.
Across scoped and complete readers, verify that an independent cached
reference retains its occurrence, uses its own registries and can fall back
to the complete original when its scope is unavailable. For the verified
BTS drawing, exercise the scoped worker, exact assertion and Back, including
replaying that action through the complete reader.
[Linux Qt scoped parity](evidence/interactive_workspace_scoped_parity_20261125.json)
For a saved structural trail, include the exact retained member binding for
the drawing and the original `not_saved` result when the cached catalog
proves the ligand-instance topic was unavailable. Compare warm and repaired
cache reopening of the same portable file, with exact Back through the
structural instance and repeated Deck occurrence.
On a prepared trail with the verified drawing provider, open the exact
original drawing assertion and return to the same focal Card. Exercise
complete replay after this action, an absent prepared source block, and a
damaged source block. Compare cold preparation and warm source action in
Qt on the same portable original.
For Properties, compare an unretained topic on a member scope and an
active trail with the original complete result. Include a retained
quantity and its unit, a property detail that needs complete replay,
and a missing continuation that triggers generation repair. Verify the
same Back target, Deck occurrence and portable bytes. In Qt compare both
versions with the same local 3D model and the verified drawing handoff.
For direct instance-to-ligand Card navigation, select
`tests/explorer/test_ligand_card_offline.py` and the original instance,
parent-navigation and workspace gates. Check both independent source
bindings, unavailable and ambiguous captures, refusal of a substituted
destination, and exact Back and reopen at the same repeated Deck
occurrence. In Qt, open the real BTS instance and click **Open ligand
Card**. Check the drawing, saved-route replay through the prepared cache,
and the original older workspace.
[Structural BTS receiving](evidence/interactive_workspace_structural_bts_return_20261125.json)
Build and typecheck the frontend. Run
`devtools/deck_explorer_journey.mjs --receive-reference` on the prepared public
mixed Deck, with a separate `--model` run for the experimental live Viewer.
The Qt run covers keyboard source access and scroll return, original BTS
activity and units, float/reset, exclusion from saved layout, replacement,
closure and reopening the primary workspace. Check locally sampled elapsed
time and process-tree RSS before pinning, after pinning, across replacements
and after closure. Human observations use the
[researcher review](pending_proposals/interactive_researcher_review_0160.md).
The same receiver toggles **Compare readings** with the keyboard, checks both
panes at 1280 × 900, switches through Context and checks the prior layout,
scroll and keyboard focus on exit. Saving during comparison keeps the previous
layout. Check comparison from a floating reference and closure while comparing.
With the model present, require the activity value in the wider comparison and
the same live iframe, with no reload across entering and exiting comparison.

The same public receiver checks the named BTS ligand, activity sources, assay
and publication actions, including keyboard selection and exact Back with the
reference pinned. At 1280 × 900 require the original relation, quantity and
unit to be visible before the technical fields. Compact cards retain the
measurement, while Table retains the native preview order. The presentation
gate covers the ligand-like literal key control.

Use `devtools/deck_explorer_journey.mjs --receive-activity-reading --reading`
with the saved public BTS publication as the `--deck` input on owned Xvfb.
The receiver uses `xwininfo` and XTest for native keyboard focus and shortcuts.
Verify the original citation and assay summaries, both direct destinations
in the first activity view, Ctrl++ and Ctrl+= with native focus, zoom out and
reset, and access at 200%. Expanding Activity details exposes the original
ordered page and the exact native outcome for an absent action. Verify Back,
focus and disclosure state after both successful and absent destinations.

For the opt-in local MolSysSketcher handoff, build and typecheck the frontend
and select the service, bootstrap, Card/Deck session, reference, workspace,
presentation layout and package data modules. Run
`devtools/deck_explorer_journey.mjs --receive-sketcher --sketcher-handoff <verified-zip>`
with the public walkthrough Deck. Check exact Card/member and CCD assertion
binding, pointer bond and keyboard atom selection, authenticated module serving,
stale revision refusal, and Back with the same drawing, focus, selection and
camera. Save/reopen must retain the original reading with a fresh drawing and
session-only reference cleared. Qualify refusal for a changed ZIP and for the
same original assertion in a different Card capture. Reproduce provider
preparation through the sibling source tooling in the shared development env.

For the private P1.2 worker, use
`--receive-sketcher-preparation <verified-pyz>` with the BTS ZIP and a Deck
containing the public BTS Card twice. The
[Linux receiver](pending_proposals/interactive_2d_component_0160.md#prepare-retained-bts-in-the-linux-qt-receiver)
checks the exact prepared document in Qt, typed malformed input and the
original source and Back across independent occurrence bindings. This
qualifies the developer receiver. Application job cancellation, timeout
and companion installation have separate controls.

For Explorer-owned preparations, run
`tests/explorer/test_sketcher_preparation_offline.py` and
`devtools/deck_explorer_journey.mjs --receive-sketcher-jobs --offscreen`
with `--sketcher-handoff`, `--sketcher-preparer` and the repeated public BTS Deck.
Use a local 1TCD model to verify the independent dock. The Qt receiver pauses
only its own provider to exercise cancellation, timeout and navigation to the
next occurrence. A second run points the worker at an absent archive and adds
`--preparer-unavailable`. Use `--preparer-refused` with the earlier
zipapp to receive the changed pin. Run the current worker and prior-worker
control with a private wheel and verify the noneditable import outside the
checkout. [Artifact receiving](pending_proposals/interactive_2d_component_0160.md#receive-the-updated-worker-from-a-private-wheel)
Assert the exact old drawing and navigation on
failure and an admitted fresh drawing after retry. Typed malformed output,
origin and revision refusal, response caps, pinned byte admission and reaping
before reuse also have offline controls.

For the second retained preparation profile, run
`test_public_pga_preparation_reuses_the_exact_retained_declaration` in the
same test module. Use the verified BTS ZIP and worker with the exact public
PGA Card and a PGA/SO4/PGA Deck. Check the complete worker result, refusal
for the unsupported member and a stale revision, and original assertion
navigation and Back at each supported occurrence. Save the third member and
repeat that route through prepared reopening. The Linux diagnostic wheel
must contain the admitted PGA profile and pass the same service route.
[Headless receiving](pending_proposals/interactive_2d_component_0160.md#prepare-a-second-retained-ligand-without-a-desktop-session)

For first-time drawing validation, use Node 24, the admitted zipapp and a
trusted local build of the tested Sketcher revision exposing
`receiveMolecularPreparation`. Run the two probes in `MolI_dev@3.14` with an
unused request path. The Python script constructs native Cards from the
public CCD fixtures. The Node script reports three successful requests,
source and response refusals, and the structurally valid wrong-graph control.

```bash
python devtools/prepare_retained_sketcher_probe.py "$requests_json"
node devtools/standalone_probe/receive_retained_preparation.mjs \
  "$requests_json" "$sketcher_preparer_pyz" "$(command -v python)" \
  "$sketcher_dist/index.js"
```

[First-drawing receiving](pending_proposals/interactive_2d_component_0160.md#validate-a-first-drawing-against-its-retained-declaration)

Package the clean `bfd6901bd0995336fc1091d11259b0e6371f0b9f` build's compiled
JavaScript as a reproducible renderer ZIP. The first-drawing probe receipt
records the ESM digest and the application receipt records the ZIP digest.
Use the installed TypeScript 5.9.3 compiler for the recorded build.

```bash
python - "$sketcher_dist" "$renderer_zip" <<'PY'
import sys
from pathlib import Path
from zipfile import ZipFile, ZipInfo

dist = Path(sys.argv[1])
with ZipFile(sys.argv[2], "x") as bundle:
    for path in sorted(dist.glob("*.js")):
        entry = ZipInfo(path.name)
        entry.create_system = 3
        entry.external_attr = 0o100644 << 16
        bundle.writestr(entry, path.read_bytes())
PY
```

With the original BTS ZIP and admitted worker, repeat receiving through the
Explorer service with `--experimental-sketcher-renderer`. Check authentic
module bytes, initial job request, full current result, cancellation and stale
revision refusal. Verify exact source and Back for standalone SO4 and repeated
Deck members, including prepared reopening. The original BTS and PGA profiles
must still receive their exact documents. Run the frontend typecheck and build.
[Experimental application receiving](pending_proposals/interactive_2d_component_0160.md#receive-a-first-drawing-through-explorer)

For the staged Conda resource path, build the clean
`8a602281b132f7a91aadd5cdb7235344b8c75df6` export using TypeScript 5.9.3 and run
the provider's `devtools/stage-conda-assets.mjs "$renderer_prefix" 0.0.0` from
that export with Node 24. Use the MolSysSuite generic resource inspector on the
complete staged prefix and a relocated copy. Pass the prefix itself to
`--experimental-sketcher-renderer`. Verify exact served ESM bytes, refusal for
modified inventory or resources, the first SO4 preparation, cancellation and
prepared reopening. Repeat from a locally installed Sabueso wheel. The historical
archive remains an installation and compatibility control.
[Conda prefix receiving](pending_proposals/interactive_2d_component_0160.md#receive-the-renderer-from-staged-conda-resources)

For the optional installed 1BRS profile, include
`tests/explorer/test_linked_sketcher_offline.py` with the service and scoped
workspace tests. Run the [headless admission](pending_proposals/interactive_2d_component_0160.md#admit-the-updated-1brs-overlay-in-the-reading-service)
to verify the updated manifest, authenticated resource bytes and exact
source/Back in complete and prepared reading. Repeat from a noneditable
diagnostic wheel with the same portable reading. Change a served controller
script in an isolated copy and require the integrity diagnostic, absent
linked resources, and exact assertion and Back through ordinary Sources in
both readers. For graphical receiving,
run `devtools/deck_explorer_journey.mjs` with the original
review Deck, the BTS ZIP, `--linked-sketcher-handoff <binding>` and
`--receive-linked-sketcher`. Repeat with `--experimental-scope` and an
independent model. Check native bidirectional selection, focus, frame
retirement, source/Back and refusal of the repeated Deck occurrence. In both
reading modes, save with the original 1BRS selection active. Reopen through
the picker and verify the exact Card, snapshot, assertion and Deck occurrence.
Opening the preview must create a new controller with empty 2D and 3D
selections. In a 1280×900 window,
the preview occupies the workspace while Save remains reachable. Open and
close Studio with real pointer input, and verify its expanded toggle fits
inside the measured 3D viewport. Check that closing the preview returns focus
to its Card control and that its own Return to Deck retires the frame. The
independent model and BTS module must preserve their own lifetimes and input
binding. With `1brs-native-controls@1`, verify that pointer hover reveals the
native top-right controls in the original canvas and use the native panel icon
to open Studio. Repeat
with `--linked-unavailable` and a missing or changed asset manifest to check
that the original Card remains readable. Use the
[installed 1BRS receiving instructions](pending_proposals/interactive_2d_component_0160.md#optional-1brs-interaction-and-structure-preview).

For heading/history presentation changes, select the complete application and
package-data gate, frontend typecheck/build and actual Qt nature-specific source
navigation. `explorer_journey.mjs --receive-navigation` and the same flag on
`molecular_explorer_journey.mjs` receive complete-title disclosure with Enter,
older-history expansion/selection with Enter, exact native source/view/result/text
and parent Back, disclosure reset and measured reading overflow. Include a narrow
live-model split and installed protein/molecule/disease presentation. Receive a
genuine original workspace and a saved Deck in fresh installed processes; keep
headless original reading inert and complete verifiers unchanged.

The installed runtime application gate excludes only
`test_frontend_assets_declared_and_contain_no_comparison_runtime`, whose
`Path(__file__)` lookup intentionally requires the source tree. Run it in the
source gate and independently check exact sdist frontend source plus wheel/
installed compiled assets. Do not hide its absence as a runtime skip or call a
failed copied source-placement trial a passing installed gate. Retain complete
receptor streams and exact selected node counts for both scopes.

For reading-position changes, add `--receive-position` to the Card/model
receivers and the original three-occurrence Deck receiver. Reproduce the old
new-view scroll/focus failure before changing the frontend. Receive top/heading
on a fresh visit, exact parent scroll/native item focus on Back, repeated-visit
reset and a separate item-page offset. Hold one actual response unchanged only
as an explicitly synthetic delivery-order control; type in Search while pending
and verify the response does not steal that focus or text. Original Deck receiving
must distinguish declared repeated entry occurrences, not matching labels.
Model receiving must keep its client/registration/readiness while navigating.

Position memory remains ephemeral and bounded; missing/hidden controls and
changed layouts may fall back/clamp without changing native identity. Reopening
a saved workspace does not deserialize scroll/focus. Verify complete frontend
source closure and rebuild the compiled resources from the final sdist; retain
exact runtime byte bridges when a source-only correction changes a diagnostic
artifact epoch. Installed/native/original gates use their actual file/digest;
prototype and draft failures remain distinct from final receiving.

Experimental MolSysSketcher host receiving uses
`devtools/standalone_probe/sketcher_qt.mjs --package <unpacked-package> --corpus <prepared-json> --output <new-directory>`
under the shared-resource observer. Build/pack an exact provider source archive
outside its checkout, using the declared tools; retain source/artifact/module/
fixture hashes and its license. Load only the exported ESM surface in the existing
Sabueso Qt window. Receive native/renderer captures, declared context/counts,
label metrics, actual pointer/keyboard/wheel/drag, independent instances,
failed replacement, stale generation refusal, resize/reparenting, export,
disposal and fresh remount. Use the same explicit system Mesa path as existing
Qt receivers; retain failed launch/draft scopes separately.

The frozen real-RDKit-prepared corpus is not a new execution of chemical
preparation or a product source-Card journey. Its loopback probe server is not
the authenticated product service. Preserve original bytes and each view's own
reference; qualify supported preparation, actual Card/source/Back, Interaction
View, 3D correspondence and public/admitted delivery separately under Sketcher #6.
If product runtime is untouched, record its byte bridge to existing application/
scientific receipts rather than rerunning unrelated suites.

For the reviewed MolSysMT #763/#766 correction, receive the exact source in an
owned isolated environment; preserve the shared prefix/checkouts. Use bounded
native builds with explicit Cargo concurrency/cache ownership and verify editable
provider versus noneditable Sabueso imports outside this checkout. Record actual
SHA/compiled-extension identity separately from shallow-clone version metadata.
Run the provider's unchanged `test_entity_identity.py`,
`test_declared_covalent_links.py` and explicitly selected `real_entry_receiving.py`
under its `tests/form/mmcif_PdbxContainers_DataContainer/`, with
`MOLSYS_MT_763_ORIGINALS` bound to unchanged 3WU2/5XNL originals and the published
receptor. Keep pilot, full original matrix, synthetic guards and permission
reruns distinct. Native inventories distinguish primary atoms from retained
alternate observations; verify source IDs/coordinates across both before claiming
input preservation. Run copied consumer admission/lifetime cases and actual
installed Qt source/navigation/position receiving with the fixed provider cohort.
Keep prior failed-source/lifetime cohorts, public-provider availability, supported
mapped picking and broader workload/platform acceptance separate. The
[correction receipt](evidence/interactive_mmcif_fix_checkpoint_20261116.json)
owns exact inputs, selectors, resource observations and qualified limits.

The [owned explorer workspace](pending_proposals/interactive_development_workspace_0160.md)
adds two source-only `tests/test_explorer_workspace.py` refusals: an absent
workspace must not fall back to the active interpreter, and a foreign executable
must not run. Receive the real positive check outside the checkout, native/cohort
binding and dependency-version refusals with exact restoration, `pip check` and
the applicable original/consumer gates in the retained overlay. Add
`--development-launcher <absolute devtools/explorer_workspace.py>` to the molecular
Qt receiver so actual entry, argument forwarding and owned interpreter execution
are tested. Keep launcher/profile epochs distinct when a guard is tightened;
do not relabel the earlier larger-model pilot as final-code receiving. The owned
workspace retains an owner/review trigger; only disposable build/receiving scratch
retires. Default shared-environment and public-candidate qualification stay separate.

The native Deck contract (#153) adds `test_deck_exploration_offline.py`,
`test_deck_envelope_admission_offline.py` and the application Deck session tests.
Select native Deck/membership/schema/storage controls alongside `tests/explorer/`.
Require detached capture, duplicate occurrences, exact source/selection/return,
complete metadata, byte-bounded pages, stale/foreign cursors and strict current/
legacy envelope admission. Receive `devtools/deck_explorer_journey.mjs` in the
actual Qt host and installed artifact. Independent original Deck saved-reading
receiving follows below. Cross-member composition has its own receiving below.

Cross-member composition selects complete `test_deck_context_navigation_offline.py`
and `tests/explorer/test_deck_context_offline.py` alongside the existing Deck,
Card access/exploration/context/saved/nature, argument, quantity and affected
protein/molecule/disease profile gates. Require one validated shared pool, no
Card reconstruction/recapture during opening, original ordered/duplicate inputs,
nonfirst scientific focal parity, separate root-reader operational state, native
source/identity support, explicit revision choices, exact pins/source records,
unknown targets and inert original Card reopening. App entry occurrence must not
be reassigned when the focal Card changes. Receive the public MONDO workflow in
`deck_explorer_journey.mjs --cross-member --manifest <inputs.json>` with the
prepared three-occurrence fixture Deck, including original-source/save/Back and
missing-target controls. Repeat checkout and installed-wheel routes. Whole Deck
workflow saving and public/native-platform qualification remain separate.

Original Deck persistence selects complete `test_deck_saved_exploration_offline.py`
and `tests/explorer/test_deck_saved_offline.py`, all application tests, existing
Deck/context/envelope, Card original-reading/context, transport, argument, quantity
and package-data gates. Verify inert independent reopening, original overview,
all occurrences/anonymous/revised inputs, metadata/extensions, exact selection/
Back, empty scope, plain/gzip/zstd, resaving, closed/resealed admission and atomic
budget failures, including skipped digestion. App receiving restores exact pages,
metadata and nonlinear history and rejects foreign contexts before replacing a
reading. Receive `deck_explorer_journey.mjs --saved-workspace` with the public
three-occurrence MONDO Deck, then repeat `--reading --saved-workspace` on its
actual saved file in another process and a noneditable wheel environment outside
the checkout. Preserve original Card saved formats and distinguish unvisited
`not_saved` science from complete literal capture access. No layout/query/scene
restoration or public/native-platform qualification is implied.

The source-entry controller adds `test_resolution_offline.py` and selects native
`test_resolve_offline.py` and package-data receiving alongside the application.
Use real public fixture clients with network forbidden. Distinguish all outcomes,
explicit PDB related-entity choice, no source work during browsing, original
resolution/trace, exact query return and stale Card/resolution admission. Receive
`devtools/resolution_explorer_journey.mjs` through the actual Qt host. Its fixture
service is receiving infrastructure and never a public offline-source contract.
Intercept the native HTTP hub (`sabueso.tools.db._http._urlopen`), not only
requests: the native clients use urllib. The guard regression exercises that
actual path before any network call. Earlier requests-only guards did not prove
this stronger interception; no live request was observed in those fixture runs.

Candidate follow-up adds complete `test_candidates_offline.py`, all application
and original workspace cases. Require explicit source-record queries, no
automatic identity choice, immutable original ambiguity/preference, duplicate
occurrences, unsupported-reference retention and exact source-free return.
Resealed source-basis/query/order changes must fail. Current descriptions are
presentation-only and preserve retained null/False/zero; they never enter the
original report. Receive a genuine pre-change workspace inertly without current
Cards or network. Run the source Qt receiver with `--receive-candidates` alongside
workspace/cancellation/pending-close controls; its `CCO` ambiguity is explicitly
synthetic, not a public chemical identity assertion. Require real pointer access
to topics while the form is folded after submission and a useful reading height.
Repeat with a noneditable wheel outside checkout and the pinned published
receptor; retain model/layout regression after shared CSS changes. Runtime and
all original SOURCE bytes must agree across source, sdist, wheel and install.

Original-file application entry selects `test_reading_upload_offline.py` alongside
the owning session/HTTP/original-storage tests. Plain/gzip/zstd bodies must receive
through `read_exploration` without Card construction or source access; retain exact
literal numeric/quantity/false/null values and reject malformed/stale inputs. Run
the native journey with `--receive-uploaded-reading` to prove a user-selected
original works independently of the current session's Save state.

Rich retained presentation and whole-workspace composition select complete
`tests/explorer/test_presentation_offline.py`, `test_queries_offline.py`,
`test_workspace_offline.py` and `test_bootstrap_offline.py`, with the application,
native Card/Deck/transport, human/agent/source/quantity/argument and package gates.
Preserve original field locations, states/units, exact backend-cell filters,
sequence text versus coordinate scope and literal current-page graph edges.
Receive pending reading, cancellation without promised HTTP interruption,
no queue, stale adoption refusal and exact query return. Source-choice basis,
resealed foreign nodes/pages/components and failed atomic writes must leave the
prior reading intact. Independently reopen plain/gzip/zstd workspaces with current
Cards/acquisition/GUI imports forbidden; inspect actual wheel/sdist/runtime bytes.
Receive `resolution_explorer_journey.mjs --receive-workspace --receive-cancellation`
and `deck_explorer_journey.mjs --receive-scientific --manifest <inputs.json>` in
actual Qt, then `--reading --resume-scientific` on its saved file in another
execution. Repeat with a noneditable wheel outside the checkout. The public
scientific route covers protein/BTS/native quantity/assay/full publication/exact
repeated Deck return; pending jobs/layout/model scenes are separate scopes.
Receive `explorer_journey.mjs --receive-recovery` on a bounded public Card:
identify only the launcher's direct owned service child, stop it, retain the
window/reading and visible failure, then explicitly restart the application from
the saved original workspace and receive Back. The Linux `/proc` selection is
receiving infrastructure, not a product process-search feature. Add
`--receive-pending-close` to the source receiver to receive service shutdown with
one observed synthetic pending query; distinguish its unfinished request from
the completed-call audit and any provider HTTP cancellation claim.

The capture-order correction also selects complete
`test_card_capture_order_saved_offline.py`, original molecule activity and older
Card saved/transport/shared-value tests. Canonical JSON key order must not reorder
the original capture factory's first-input order; preserve repeated occurrences,
all original wires and frozen verifiers. Resealing a changed input order must
still fail. Record the failed mixed-Deck original receiving and its corrected
scientific Qt route, rather than counting an earlier failed receipt as passing.

For a reproducible backend-only cost observation of that public mixed-Deck route,
use `devtools/measure_explorer_workspace.py --inputs <prepared-public-inputs>
--output-directory <new-owned-directory>` after `prepare_explorer_walkthrough.py`.
Run through the bounded observer with two CPUs, a 4 GiB owned-RSS ceiling and
a finite elapsed limit. The diagnostic records save/reopen timing, exact native
publication/context digests, original repeated/filtered Deck return and unchanged
input/saved bytes; source acquisition and Card/Deck construction during reopening
are forbidden. `--profile-save` adds cProfile overhead and must not be compared
with unprofiled timings. It does not replace Qt, independent-process, installed,
historical-admission or human receiving. An observation is not a timing test or
an accepted budget. The original-reading banner is expected to differ from live
display text; native content and navigation are compared independently.

Guarded in-memory composition also selects complete
`tests/explorer/test_composition_offline.py`: unchanged embedded native packets
and four resealed-component injection controls covering Card, Deck and both
workspace publisher routes. Every final publisher must reject before touching
caller bytes. Byte identity requires the same original navigation instances;
independent captures and repeated live Deck overview creation have distinct
scopes. Include native Card/Deck original, shared-value, transport, quantity,
argument and package-data gates, then the full application selection. Receive the
actual scientific Qt route from checkout and a noneditable wheel, and reopen a
genuine pre-change workspace independently with construction/acquisition and
optional graphics imports forbidden. The [composition receipt](evidence/interactive_workspace_composition_checkpoint_20261115.json)
owns exact selectors, artifact bytes and failed controls. Local HTTP/Qt receiving
needs permission to create owned loopback/display sockets; sandbox denial is not
a passing product test and must not be fixed by changing global socket ownership.

The experimental molecular adapter selects `test_molecular_admission_offline.py`
with the application, resolver and package-data gates. Receive detached input
capture/hash, encoded/decoded byte limits, unsupported/empty/invalid input and
owned disposal. Run `molecular_explorer_journey.mjs` in actual Qt with the exact
editable Viewer/MolSysMT cohort and one public input, plus `--unavailable`.
Require real canvas/readiness, camera and iframe continuity, return to the main
grid, readable original sources and no script errors; do not count unchanged
empty selection as receiving mapped or nonempty selection. Keep the failed XR
permissions control and the corrected iframe delegation. Installed artifact,
headless optional imports and provider-lifetime limits remain separate checks.

Presentation persistence selects `test_layout_offline.py` with application,
resolver and package-data gates. Preserve atomic writes and prior bytes on unknown
version/renderer, foreign components, scientific params, bad references,
nonfinite/oversized/deep input and symlink refusals. Receive actual Qt
`explorer_journey.mjs --receive-layout --receive-uploaded-reading`: save/reload
keeps the exact reading and floating layout; Reset restores the default. Repeat
live-model saving without viewport reattachment, missing-model and unknown-layout
fallbacks, and installed-wheel startup. A layout is presentation only: no captured
Card, query history, model identity or camera is restored by it. The corrected
floating assertion observes `.dv-groupview-floating` both before and after reset;
the earlier absent-class assertion alone was insufficient.

Use the Ruff version pinned in `pyproject.toml` and CI. Run its format gate at
the repository root: it includes Python examples in Markdown, so a Python-only
path selection does not replace `ruff format --check .`.

```bash
ruff format --check .
ruff check .
python tools/fixture_delivery.py --check
python -m pytest -m "not online" --receptor=llm
python tools/card_shape.py
python tools/source_registry.py --check
python tools/validate_schema.py
python devtools/moli_governance.py
python devtools/dependency_preflight.py
```

When local native source code changes, include its explicit qualification selectors
and a full local checkpoint as appropriate. Public CI validates its available
repository-input scope; retain local-original receipts separately. Do not pipe a
gate through `tail`/`grep` or chain a commit after a command whose exit code does not
reflect the gate.

When host memory headroom is limited, reduce local worker count (for example,
`-n 4`) and serialize heavy checks. The default scratch policy releases successful
per-case outputs while preserving failed-call outputs. Keep logs, useful diagnostics
and original inputs separately.
Measure genuinely free RAM, available RAM, swap activity and the owned process
tree; use explicit resource stop limits rather than relying on worker count alone.
Record the actual options and stopped runs; an interrupted run is not qualification.

Linux Python 3.14 CI promotes unclosed-database ResourceWarnings and pytest
unraisable-exception warnings to errors (#133). The connection context manages
transactions, not lifetime: SQLite readers/writers use `closing` around it, and
direct test queries also close their handles. For a local checkpoint use
`-W "error:unclosed database:ResourceWarning"` and
`-W error::pytest.PytestUnraisableExceptionWarning`; unrelated ResourceWarnings
are not suppressed or promoted by the database-specific filter.

Documentation/evidence changes need applicable link/example/generated-content
checks. When `docs/` or a docstring changes, build with warnings fatal:

```bash
sphinx-build -W --keep-going -b html docs <output directory>
```

Use the provisioned docs dependencies with the checkout installed. Nitpicky `-n`
is additional qualification; unresolved references from that run are not a passing
nitpicky receipt. Source shape and published frozen-card gates remain separate.

Batch short exploratory commits locally when remote visibility is unnecessary.
The maintainer-approved direct-push policy also permits `[skip ci]` on intermediate
tested code when no immediate remote gate is needed. Run the applicable local
checks first; a full offline checkpoint can cover several short commits while
its code, inputs, environment and scope remain applicable. Repeat affected tests
when subsequent changes invalidate that result. Select workers using the
[current host profile](#current-workstation-profile), preserving the complete
scope and separate historical/workload controls. Passing Linux editable tests does not qualify the other
supported OS/minors or the installed public dependency route.

Record every deferred code block's actual head SHA, changed/tested scope, missing
remote gates, owning issue and recovery route in its issue and checkpoint record.
The [recovery ledger](pending_proposals/deferred_ci.md) distinguishes qualified
code checkpoints from later intermediate heads and their missing checks. A skipped
or older run is never a newer head's exact-source passing evidence. Required PR
checks and immediate security, dependency, packaging,
migration or integration gates cannot be deferred with this marker. Published
release candidates and installed-artifact admission retain every mandatory gate.

### Bounded hosted pytest execution

The [observed installed-lane timeout](pending_bugs/ci_serial_execution_timeout.md)
under #112 has a local correction in `devtools/run_ci_pytest.py`. The CI workflow
keeps all original case/marker, warning, coverage and receptor arguments. It adds
at most three outer `loadfile` workers; native pools remain one and parallel flags
are not inherited by copied child pytest processes. Source/platform/public-provider,
backend-report and coverage obligations remain unchanged. Staged installed-package
qualification is a separate route and is not converted by this correction.

The source matrix uses `--staged` to avoid overlapping the observed large saved,
history and original-reader modules. `devtools/ci_pytest_plan.py` first collects the
unaltered original selection, then receives complementary ordinary and heavy
phases with at most three and exactly one outer worker respectively. Its explicit
module classification is CI infrastructure, not a scientific marker or package
staging. The public-provider Ackredit command retains its existing execution mode.
Both phases share the original aggregate RSS, scratch and elapsed ceilings;
nested readers remain within that same tree budget. The flag does not increase
resources or extend any timeout.

Each worker checks its exact planned collection before execution. Final selected
and completed node sets must equal the original selection exactly once; a changed,
duplicate or incomplete selection fails. Native assertion failures remain failures
while the other complete phase can still run. Branch coverage appends the later
phase to the first. CI retains `<resource-report>.plan.json` alongside the resource
report, including original node IDs and per-phase completion. The small receiver
controls exercise actual processes, combined coverage, failure preservation,
collection drift and caller-output protection. Interrupted receivers preserve their
actual resource-stop identity and metrics even with empty/partial plan JSON. A
zero driver exit without a passing plan fails and retains scratch. The complete
final resource/dependency/platform gate passes 73 cases. Exact hosted completion
remains required before treating this scheduling correction as recovered CI.

For Windows original-reader changes, include the [owning portability controls](pending_bugs/ci_windows_original_portability.md).
Preserve exact frozen verifier bytes under Git checkout, POSIX archive member
names and explicit UTF-8. External copied pytest clients keep the repository
configuration but pass their actual directory as `--rootdir`, so distinct tests
retain distinct IDs. Controlled Windows conventions on Linux do not replace the
native Windows matrix.

The launcher examines CPU activity, exposed CPU slots, available/physical RAM and
free disk space. It reduces workers when three do not fit, preserves a host RAM reserve
of at least 20% with a minimum 1 GiB, and refuses a launch without one-worker
headroom. It budgets 2 GiB per outer worker across the **entire owned process tree**,
including launcher, workers and nested readers. The current workstation's selected
local checks additionally request its existing 16 GiB reserve. This hosted profile
does not interpret Slurm allocations and refuses them rather than guessing limits.

Sampled limits cover RSS, host available RAM, elapsed time, Linux owned swap,
owned scratch and host filesystem free space. Default owned scratch is 6 GiB,
with a 2 GiB free-disk margin. The measured scratch scope is the launcher's own
pytest/TMP tree; files created elsewhere are not claimed as measured. Sampling
is not a resource reservation or infrastructure-enforced hard limit. Unknown
non-Linux owned swap stays unknown. A stopped command fails and retains evidence;
only completed successful owned scratch is removed. Original inputs and caller
output files are protected. Actual resource JSON is streamed and uploaded even
on pytest failure; inspect it with the original pytest summary before qualification.
For a local operator stop, create the exact `<report>.stop` file. The launcher
stops its own observed descendants and retains a nonpassing receipt; never send a
signal by a PID taken from another tool session.

Applicable launcher gates are the complete
`tests/tools/test_ci_pytest_resources_offline.py`, the installed-scope controls in
`tests/tools/test_installed_receiving_scope_offline.py`, representative genuine
original/copied readers, and a two-module branch-coverage combination. Also check
YAML/Bash syntax and that all original pytest argument sequences and job matrices
remain intact. The [local receipt](evidence/ci_bounded_execution_checkpoint_20261111.json)
owns actual counts, source hashes and scope. Run one selected gate at a time.
Exact-head hosted OS/Python/public-provider receiving remains mandatory.

#### Capacity refusal and preflight settling

Before a RAM decision, the launcher records actual CPU slots, physical/available
RAM, the host reserve and minimum headroom for one worker. Its bounded capacity
trace distinguishes the initial and final available memory values. A refused
report therefore remains useful when no worker starts.

`--preflight-wait-seconds` defaults to 30 and accepts finite values from 0 through
60; zero disables the wait. Check at intervals no longer than five seconds and
launch once only if the original resource criteria fit. Refuse physically
impossible budgets immediately and persistent shortages at the deadline. Owned
stop requests and interruption before launch remain nonpassing, with no pytest
process or scientific restart. Numerical/native/scratch/time/RSS policies remain
unchanged. These controls do not certify that a particular hosted runner recovers.

After changes here, run the complete
`tests/tools/test_ci_pytest_resources_offline.py`, then the existing
`test_installed_chemical_receiving_provisions_older_python_zstd`,
`test_installed_molecule_files_deliver_the_complete_original_payload` and
`test_declared_shared_values_run_without_checkout_files` controls in
`tests/tools/test_installed_receiving_scope_offline.py`. Read each selected gate's
actual result. The [capacity receipt](evidence/ci_preflight_capacity_checkpoint_20261112.json)
records 39 distinct local parent cases and the separate copied96child scope.
Full hosted/platform/candidate gates remain separate.

#### Observe capacity before a full hosted recovery

`python devtools/run_ci_pytest.py --preflight-only --report <new-report.json>`
uses the same CPU/RAM/scratch-filesystem budget and bounded grace, then exits
without creating scratch, changing affinity/priority or launching pytest. A
fitting budget reports `PREFLIGHT_READY`; this is an observation, not test PASS
or a reservation. A RAM/disk/owned-stop refusal remains nonpassing with actual
available capacity retained. The mode rejects a forwarded command and never
overwrites an existing report. Normal execution and its limits are unchanged.

The manual-only `.github/workflows/ci_capacity_probe.yml` has one macOS26/arm64,
Python3.14 job with a 15-minute outer timeout. It retains the original Mac
architecture check and common source setup through installed smoke, fixture
checks, codec emission and installed transport, then performs only the capacity observation. Native pools
remain one; the report is uploaded even on refusal. A successful diagnostic
workflow supplies no scientific, full-CI or candidate qualification. Dispatch
needs separate exact-head maintainer authorization; do not automatically run the
full matrix afterward or retry a refused probe.

After changes, run the complete launcher module, the three receiving controls
above and the launcher/`test_zstd_backend_offline.py` branch-coverage combination.
Check the new workflow's manual-only trigger, unchanged source setup/environment,
bounded job, report retention and Bash syntax. The later #194 support exception
changes only applicable platform lanes; preserve their scientific selections and
protected originals. The
[receipt](evidence/ci_capacity_probe_checkpoint_20261112.json) distinguishes actual
local checks, old-head twelve-producer codec receiving and pending hosted scope.

The later approved single macOS diagnostic records the actual
[admission refusal](evidence/macos_capacity_observation_20261112.json). The
maintainer defers further Mac validation under
[#194](https://github.com/uibcdf/sabueso/issues/194) until a feasible route and
resumption criteria are agreed. Keep actual Mac qualification pending while
independent Linux/Windows and B7 work proceeds. That first deferral kept matrices
and support claims fixed. The later [bounded support exception](pending_proposals/macos_support_exception.md)
removes macOS from prospective support and required source/staging matrices,
retaining equivalent Linux/Windows gates and every resource limit. Review it at
each proposed release; the manual probe grants no authority to resume a Mac run.

### Recovering deferred CI

During the interim Ixtlilton policy, run the complete applicable
Linux/Python 3.14 checks in `MolI_dev@3.14` on the weekly cycle.
Book the shared heavy-work turn with the site operator and use the
site's process-tree limits. Record the exact SHA, command, environment,
result and evidence in the owning Forgejo issue. A local selected gate
supports intermediate development checkpoints. Hosted lanes stay deferred
until their validation route is available.
[MolI policy](https://git.uibcdf.org/MolI/MolI/src/branch/main/devguide/policies/interim_linux_validation_and_conda.md) ·
[Ixtlilton procedure](https://git.uibcdf.org/MolI/MolI-Infraestructura/src/branch/main/operations/ixtlilton-local-ci.md#interim-manual-work-on-ixtlilton)

#### Hosted recovery when available

Finish a block with an unskipped push and inspect the resulting exact-head CI and
governance runs. Alternatively, after explicit authorization, dispatch both
workflows against the published `main` head. Both support `workflow_dispatch`;
CI includes default-branch coverage publication on manual `main` runs, as on pushes.
The weekly scheduled run alone does not cover governance or coverage publication.
For the manual route, record the candidate before dispatch:

```bash
candidate_sha=$(gh api repos/uibcdf/sabueso/git/ref/heads/main --jq '.object.sha')
test "$(git rev-parse HEAD)" = "$candidate_sha"
gh workflow run ci.yml --repo uibcdf/sabueso --ref main
gh workflow run moli-governance.yml --repo uibcdf/sabueso --ref main
gh run list --repo uibcdf/sabueso --workflow ci.yml --event workflow_dispatch \
  --commit "$candidate_sha" --json databaseId,headSha,status,conclusion,createdAt,url
gh run list --repo uibcdf/sabueso --workflow moli-governance.yml --event workflow_dispatch \
  --commit "$candidate_sha" --json databaseId,headSha,status,conclusion,createdAt,url
```

Run each command separately and inspect its result; stop on failure or a changed
head. Identify the newly dispatched run IDs by workflow, event, SHA and creation
time. Follow each through gh-run-receptor with full captures:

```bash
gh-run-receptor watch <run-id> --repo uibcdf/sabueso --profile ci \
  --capture full --interval 30 --max-interval 30 \
  --output <checkpoint-directory> --receptor llm
```

Verify both runs' `headSha` against the recorded candidate. Check every job's
conclusion and full test summary, not just the workflow's overall green status.
The current CI has fourteen jobs under #194's bounded support exception: twelve
pytest lanes (eight Linux/Windows OS/Python lanes and four installed public-Ackredit
lanes), Ruff and coverage publication. Governance adds its separate job. Receive
all eight fresh OS/Python backend reports through the Zstandard cross-reader gate.
The historical eighteen-job/twelve-report receipts keep their original scope.
A missing, skipped, cancelled or failing applicable job leaves
qualification pending. Record run URLs and retained captures in the owning issue
and checkpoint receipt. If `main` has advanced, these results qualify only the
recorded candidate; the newer head still needs its own applicable checks.

GitHub's conclusions remain authoritative; native `gh run view` is the fallback.
Source/data delivery must pass before claiming a public qualified code checkpoint,
then [staged installed-package gates](../devtools/conda-build/README.md) qualify
releases across the required OS/minor matrix. Direct development publication with
deferred CI must be labelled as such and never presented as a qualified checkpoint.

## Normal explorer-close receiving

Normal explorer-close behavior selects `tests/explorer`, the source-only launcher
controls and a bounded actual `devtools/workspace_close_journey.mjs` run. The
receiver requires `--output` (a new owned directory), `--card`, and `--python`;
`--fixtures temp_data` adds the paused frozen-query control. Select the existing
resource observer rather than unbounded parallelism. Check normal-close cancel,
complete versus individual saving, failed output/retry, unchanged original/empty
close, service loss, pending-result exclusion and signal termination. Record every
owned descendant's retirement. Installed receiving copies the runtime tests and
public fixtures outside the checkout, excluding only the frontend-source
inspection already received in the source gate. Bind source/wheel/sdist/install
payloads and complete receptor integrity; interrupted or cleanup-failed runs are
not passes. See the [close scope](pending_proposals/interactive_workspace_close_0160.md).

For opt-in recovery, run `tests/explorer/test_workspace_recovery_offline.py`
with the workspace status, bootstrap and original-opening gates. Exercise an
exclusive owner, a refused caller path, a stale revision, corrupt checkpoint,
discard, verified reopening and a navigation change during publication. Check
that an explicit workspace save retires the active checkpoint. Run
`devtools/workspace_recovery_journey.mjs <python> <gzipped-workspace> <new-output>`
under the resource observer. Use a public repeated-occurrence Deck retained at
Sources with an openable assertion. Check abrupt exit of the owned Qt host,
owned service retirement, exact assertion and Back after relaunch, and normal
discard with the portable file intact. Repeat the Qt path with a local wheel
and check the compiled frontend, without scheduling participant tests.

Add `--replacement-deck <small native Deck JSONL>` to the same receiver for
file-picker replacement. Use a small Card with a navigable content topic and
the existing `--fixtures temp_data` option to cover a pending query ready
during the prompt. Require exact reading/history/reference retention on cancel
and invalid input, keyboard focus return, failure and retry before upload,
save before replacement, discard, a clean direct open and explicit adoption
of the late source result.

Add `--reopen-guards` for in-place reopening. Verify both commands preserve
the exact reading, trail and reference on cancellation or unavailable original.
Require a save before reopening to retain the selected older workspace and the
newly saved current workspace. Use the native checks in
`test_workspace_status_offline.py` for previous, expired, foreign and tampered
workspace targets. The public Deck journey exercises the native Deck reopen and
its separately admitted original file.

## Quality rules for knowledge

- Every selected value retains supporting SourceAssertions; selection preserves
  alternatives and conflicts. Relationships retain their exact assertion support.
- Physical quantities keep `{value, unit}` and verified seals through boundaries.
- Derived classes/groups/states/findings carry named versioned rules and are never
  stored as SourceAssertions.
- Identity merging requires source-stated correspondence; equal names, sequences
  or residue numbers are insufficient.
- Missing, failed, unasked, unavailable and source-stated absence remain distinct.
- Every pin returns its original verified state or fails; it never falls back to
  a newer state. Independent saved readers add no acquisition or credit.
- Each receipt identifies code/artifact, input scope, environment and applicable
  limits; a local diagnostic wheel is not a public release.


Compact comparative credit qualification includes
`tests/core/test_comparative_credit_size_offline.py` together with comparative
operation and saved-journey readers: proportional host/workflow serialization,
exact owner/scope hashes and historical full contexts. This protects serialization
scale; it does not qualify whole-workflow memory, scientific algorithm complexity,
consumer routing or installed artifacts.


### Local temporary-storage capacity

The full local-original suite can retain substantial scratch until it exits.
If shared `/tmp` reaches its quota, inspect capacity and remove only finished
owned resources. A local recovery route uses an owned ignored directory on the
checkout filesystem with `--basetemp=recovered_work/<checkpoint>/pytest-scratch`,
using the same environment, workers and gates. This is scratch placement, not a
new environment. Independent-reader tests that need an outside-checkout working
directory still use their own native `TemporaryDirectory`. Preserve failed logs,
verify source/input hashes and repeat the complete affected gate; a quota failure
is not passing evidence. Remove the owned scratch after its final needed use.
The observed [2026-10-26 recovery](https://github.com/uibcdf/sabueso/issues/112#issuecomment-6428403275)
is not a universal space requirement or permission to delete shared/caller paths.


## Retained sequence-change projection

`test_card_sequence_changes_offline.py` owns the complete natural-variant and
mutagenesis LIVE projection scope. Use the public eight-annotation HsTIM input
and labelled synthetic controls for experimental mutagenesis, typed null/false/
deletion/alternatives, missing and malformed fields, exact subject/value support,
conflicts, uncertain/foreign axes, repeated occurrences and multiple native
contexts supporting one retained Card value. Check shared human/agent IDs,
original source/back/question routes, no implicit science/acquisition, atomic
response budgets, detached capture, escaped display, exact catalog admission,
production-budget human/question/detail/machine saving, unobserved-request refusal
and unaffected literal saving. Copy the complete module,
P60174 and NOTICE bytes outside checkout and verify controller/worker placement
and editable imports. Both installed workflows copy/select it once.

Include affected access, agent, nature/protein/source/annotation, navigation,
cells, argument, quantity, historical saved/transport and original variant gates.
The LIVE receipt retains its source epoch. The genuine SDK234 producer was
captured before implementing the separate independent reader qualified below;
original bytes and earlier saved contracts remain fixed.


The sequence-change module also checks original LIVE request continuity through
source and literal descendants, missing support and blocked structural questions.
An explicit structural delegation replaces the inherited request. Preserve older
generic annotation behavior and the original saved contracts; a back link alone
is insufficient proof that the returned request property was retained.


## Genuine sequence-change original

Run complete `test_card_sequence_change_original_offline.py` (38 cases) with
`test_card_sequence_changes_offline.py` and applicable fixture/licensing/delivery/
registry/package gates. Verify exact encoded/decoded/member bytes, clean SDK234
source epoch and rights, every actual view/access/parent/focal instance, direct
Card-field oracle and original typed cells, source/blocked-question continuity,
explicit structural replacement, literal unknown/malformed flags, duplicate Card
occurrences versus multiple native statements, input revisions, source-owned
reference/version lookalikes, atomic deferral and finite page/locator closure.
Human-only and machine-only histories remain genuinely separate. No SDK or
scientific implementation is imported by the original integrity module.

Repeat the complete 38-case module outside checkout with byte-identical module,
capsule, data README and NOTICE; verify source/copy case accounting, controller/
worker placement and editable origins. Both installed workflows copy/select the
complete module and capsule once. These are byte/graph/input checks, separate from
independent saved reader admission, arbitrary-query completeness, installed/hosted
or scientific/researcher acceptance. Never regenerate the original to fit a later
verifier. The [receipt](evidence/sequence_change_live_original_20261109.json) owns
actual gates, source epochs and resource limits (#148/#112).


## Independent sequence-change saved reading

Run the complete `test_card_sequence_change_history_offline.py` and
`test_card_saved_sequence_change_offline.py`, together with the complete owning
LIVE and immutable-original modules. Qualify all 31 original scenarios, full
actual view/access/selection/parent aliases, original text/HTML and cells, every
finite compact request/page, direct captured Card occurrence binding, structural
sidecar units and literal source metadata. The original instrument records actual
shared containers and runtime override flags; hydration restores those recorded
facts rather than inferring aliases from equal values or overriding every native
payload. Keep all SDK234 original bytes fixed.

Fully reseal altered native/axis/substitution/support/cell/coverage/question/
source/filter/origin and access-alias controls; each must be refused by semantic
receiving. Include a fully resealed unchanged positive, forced shared @32,
none/gzip/zstd resaves, missing/unexecuted human versus agent routes and fresh
inert outside-checkout receivers. Block current Card reconstruction, sequence and
annotation helpers, scientific digesters, clients and network. Test public LIVE
human/agent/detail saving under production budgets and unchanged literal-only
saving. Mixed sequence-change bundles must reopen the exact observed variant
and isoform questions through their existing frozen request dispatch, including
positive rows and refusal of an incompatible mode. Run affected historical,
access/agent/navigation/quantity/transport,
fixture/licensing/delivery/registry/package gates and diagnostic artifact checks.

Mixed supplied disease captures also retain an already observed association
question when its native answer is unknown or missing prerequisites. Check new
format admission and exact question/native return without inventing a biological
association. Original variant explanation occurrences retain their role-bound
source membership in the same bundle; earlier-format predicates remain fixed.

Both installed workflows copy/select the two new complete modules alongside the
owning LIVE/original modules and their capsule/public inputs. Repeat the entire
owning scope outside checkout with byte-identical inputs and verified controller/
worker/import placement. Repeats add no distinct coverage. Scope the final source
union explicitly and preserve earlier red or interrupted epochs. Fresh receiver
children share the same 10 GiB RSS ceiling; select low concurrency first and
increase only from measurements. Local passing does not establish installed/
hosted/scientific/human acceptance (#148/#112).

## Protein comparative and association LIVE context

Run complete `test_card_protein_context_offline.py` with affected access, agent,
nature, context/source navigation, relationship/comparative, quantity and saved
regressions. Check all six retained predicates, unchanged original direction and
qualifiers, source channels versus recorded derivations, missing/misbound sources,
conflicts, repeated supplied inputs, ambiguous revisions and typed null/false/zero.
Public UniProt/IntAct, UniRef and OMA examples preserve their source records; the
TcTIM/strain sequence pair must match the existing native result exactly.
Require visible human difference counts/equality and original unavailable bases.
For RelationshipStore changes, run complete relationship/source/aggregator/scope,
derivation-application and affected provider/consumer suites. Regression controls
must retain scalar and nested boolean/integer/float qualifier alternatives through
merge, conflict-list deduplication and Card persistence, without caller mutation,
changed relationship identity or lost source references.

Require an exact supplied comparator before native work. Check one cached native
comparison shared by human and agent requests, unchanged equal-position scope,
different lengths, unstated/malformed sequences, both source bindings, exact source/
question/back continuity, literal source metadata, bounded escaped previews, typed
membership/order and atomic compact deferral. The historical LIVE-only producer
refused new context saving before file creation. The independently versioned reader
now enables public saving, including observed source/literal descendants, without
changing that original producer capsule.

Copy the complete module and its public inputs outside checkout; verify byte hashes,
controller/worker placement and editable imports. Both installed workflows copy and
select the whole module once. A clean qualified LIVE original must precede any
independent reader; previous saved predicates and original capsules remain fixed.

The immutable `protein_context_live_sdk239.tar.gz` original is checked by complete
`test_card_protein_context_original_offline.py`, including SDK-free member/graph
integrity, all 35 actual cases, source-owned reference lookalikes, 547 finite
requests, distinct access instances and explicit sequence uncertainty. Copy the
complete module and capsule outside checkout and verify input bytes/placement.
Never regenerate this producer original to accommodate a later reader.


## Independent protein-context saved reading

Run complete `test_card_protein_context_offline.py`,
`test_card_protein_context_original_offline.py`,
`test_card_protein_context_history_offline.py` and
`test_card_saved_protein_context_offline.py`, plus complete relationship and
applicable access, selection, source, navigation, storage, quantity and older
receiving modules. Read each gate and close its unchanged source epoch before
editing code. Collection must equal the exact disjoint executed union; copies and
repeated final committed checks add no distinct coverage.

Use all 35 immutable SDK239 originals. Block current Card reconstruction,
protein-context/native/selection/presentation helpers, acquisition and clients;
verify every actual human view, cell, source/open/back/question route, native
result and finite compact request. Preserve 601 distinct access instances, actual
aliases and separate human-only/machine-only scope. Fully reseal altered logical
and shared files, recomputing outer hashes, to check semantic refusal rather than
checksum failure. Include unchanged controls, none/gzip/zstd resaves, fresh
outside-checkout children, nonempty retained bioactivity navigation and observed
sequence/variant questions in the same new-format bundle.

Copy the four complete modules, their unchanged original capsule, the older
sequence support module and exact public fixture inputs outside checkout. Verify
all controller/worker placements, byte hashes and editable imports. Both installed
workflows copy/select each owning module once. Diagnostic wheel/sdist inspection
requires all six frozen SOURCE resources and every implementation module unchanged;
a dependency-inheriting diagnostic install is not clean installed-artifact or
supported-OS qualification. Production byte budgets stay unchanged.

Use measured low concurrency for older large saved-file receiving. At most eight
workers/native1 share the 10 GiB RSS ceiling and 16 GiB host reserve; fresh receiver
children count in that ceiling. Keep useful red/changed-source dispositions and
original bytes, and remove only completed owned scratch. The saved receipt owns
exact source, coverage and resource limits; hosted and B7 acceptance stay open.

Historical writer facades must retain their original catalog vocabulary for every
destination. Current LIVE clinical/variant/comparative routes are not original
SDK205/208 menu inputs. Compare actual retained original topic/question menus in
receivers; a newly generated menu can carry newer availability or route scope.
Keep the immutable producer observations fixed and record targeted versus expanded
historical qualification separately.


## Explicit knowledge and supplied-map comparison

Run complete `test_card_knowledge_diff_v2_offline.py` and
`test_card_knowledge_comparison_offline.py`, the prior native comparison and public
argument contracts, and affected current catalog/navigation/source/storage gates.
Include the unchanged SDK239 original/history/saved modules and prior sequence/
variant receiving. Use the shared-resource limits above; a small representative
run precedes increased concurrency. Never edit source before its gate closes.

Require typed scalar/nested distinctions, native @2 defaults, explicit legacy
@1 results, full duplicate
candidate groups, original item indices, exact map pairs, canonical source axes,
partial/unplaced/foreign/uncertain scope and declared sequence bounds. Keep large
interval handling bounded by actual map coverage. Preserve quantities, source
alternatives/conflicts, full relationship context and every knowledge-state row.
Compare public TcTIM/HsTIM native output exactly. Block Card reconstruction and
acquisition; human and agent requests must share one cached native execution.

Check source/open/back/question continuity, equal-label state occurrences, typed
filters/membership/order, finite bounded pages and atomic deferral. Missing or
invalid comparator/map requests must fail before native work. Current new-mode and source/agent save/read controls use the separately versioned
reader below; the interim save refusals remain literal in the immutable SDK243
original. Existing modes and unrelated literal saving retain their capability. Original frozen catalogs
keep their own registered questions. Preimport LIVE modules before temporary
guards and restore actual targeted functions, so receiving guards cannot poison
later LIVE annotation helpers or retain rejected provider aliases in cold imports.
The fresh-child historical guard regression checks sequence, variant and knowledge
entry points both during guarding and after restoration. Keep prior red instrument
epochs explicit.

Copy both complete new modules with exact public inputs outside checkout and
verify controller/worker/import placement. Both installed workflows select/copy
those modules. Package inspection requires all implementation modules and seven
frozen SOURCE resources, with the preceding six unchanged. The new saved-reader
gates below qualify independent receiving; hosted/candidate/platform and B7
acceptance remain separate.


## Genuine knowledge-comparison original before saved reading (#148/#193)

`test_card_knowledge_comparison_original_offline.py` independently receives the
immutable `knowledge_comparison_live_sdk243.tar.gz` ensemble from clean SDK243.
Its 42 complete cases check every encoded/decoded/member hash, all 37 original
native/source/actual-view/access graphs, both access orders, finite compact
requests, typed quantities/candidates/maps, unrecognized scopes and opaque source
lookalikes. Four capture batches retain identical prepared inputs and source maps;
assembly copies verified bytes. Actual access instances are never merged by equal
focal values. A fresh child receives an actual public case while SDK imports and
network are forbidden. The archive has an explicitly declared 537,989,120-byte
decoded fixture scope, with streaming extraction and one per-worker expansion.

Run the complete module with native @2/LIVE knowledge comparison and previous
protein context original/history/saved/argument/relationship modules. The measured
one-worker calibration includes its fresh child; the reviewed complete 412-case
gate uses eight workers within 10 GiB aggregate RSS and scratch, native1 and a
16 GiB host reserve. All 42 copied cases also receive outside checkout with the
exact module and capsule. Both installed routes copy/select them once. The
[original receipt](evidence/knowledge_comparison_live_original_20261110.json)
owns exact source/resource/byte accounting. These checks do not admit new saved
files or establish hosted, installed, scientific or human acceptance. Keep the
producer, original bytes, current defaults and older saved meanings fixed while
implementing the independent reader.


## Independent knowledge-comparison saved reading (#148/#193)

Run complete `test_card_knowledge_comparison_history_offline.py` and
`test_card_saved_knowledge_comparison_offline.py`, native @2/LIVE controls and the
unchanged SDK243 original module. Include applicable earlier original/history/
saved, argument/quantity, catalog/navigation/storage, registry/licensing and
package-data gates. The history module has 120 cases; the saved module has 58.
Require every original value/unit/map/candidate/state/source/actual-access binding,
human text/HTML and finite compact request/page, coherent resealed changes,
human-only/machine-only unknown scope, repeated saves/transports and fresh children
with current comparison/related-family engines and acquisition forbidden. Include
catalog-only logical/shared files and the nonempty incoming bioactivity crossing.

The exhaustive public originals declare a bounded 2 GiB logical caller allowance;
ordinary public save/read uses unchanged production budgets. Prepare only required
root/origin literal support and scientific row closure, without dropping any
observed view/access or executing unvisited science. Measure first: the selected
owning gate uses three workers for whole public graphs/fresh children; lighter
adjacent gates use eight. Keep aggregate10GiB RSS, native1, host16GiB reserve and
zero owned swap. Never infer reservations from free resources.

Copy/select the complete saved and LIVE modules outside checkout with their exact
capsule/public/helper inputs and verify controller/worker placement. Run the whole
saved module in a separate diagnostic wheel environment and verify actual installed
origin; shared editable dependencies do not establish a clean public dependency
closure. Both installed workflows copy/select complete history/saved/original
modules once. Inspect wheel/sdist for every implementation module and all seven
SOURCE resources. The [saved receipt](evidence/knowledge_comparison_saved_checkpoint_20261110.json)
owns distinct source counts and limits; copied/diagnostic repetitions add no source
coverage. Full suite, expanded historical, exact-candidate/hosted/platform and B7
acceptance remain separate; B2 review deferred and B8/release unresumed.


### Explicit source-enrichment application receiving

`tests/explorer/test_enrichment_offline.py` adds the two exact registered protein
routes, invalid/cross-nature admission, failure versus absence, inert saved originals,
background adoption and bounded literal source-access/version previews. Run with
the other application cases and published receptor; expected warning controls
exercise the actual native source failure. Scientific readers/mappings are reused,
not replaced by an application parser.

The source-entry Qt receiver's `--receive-enrichment` adds real selection of
identity, InterPro and AlphaFold, native prediction reading, saved query reports
and exact source-free return. Combine with candidate/workspace/cancellation controls
and receive the noneditable wheel outside the checkout. Synthetic waits and
fixture queries do not measure live-source latency. The
[receipt](evidence/interactive_source_enrichment_checkpoint_20261113.json)
keeps original/failure/resource/artifact boundaries explicit.


The molecular Qt receiver accepts bounded development-only `--layout-cycles`
(1–20) and `--observe-idle-seconds` (0–120). Its wall-clock phases can be joined to
owned observer samples to report sampled CPU seconds/core equivalents and summed
RSS. Keep idle settling, layout retention, actual provider creation/disposal,
software rendering and native graphics qualification separate. No resource
threshold is accepted merely because a bounded run completes.


### Referenced-record queries and bounded entry/protein closeout

Run `tests/explorer/test_record_queries_offline.py`, the MONDO obsolete-choice
controls in `test_candidates_offline.py` and all application cases with the
published receptor. Include current-page/native-role admission, off-page/stale/
foreign inputs, contradictory Card nature, pinned revisions, overloaded ChEMBL
namespaces, actual loopback/origin/capability, original links/whole workspace and
repeated Deck return. Native scientific readers, saved Card formats and source
clients remain unchanged.

Receive `resolution_explorer_journey.mjs --receive-record-links --record-inputs
<prepared-public-inputs> --receive-partial-source --receive-obsolete-choice` with
the candidate/enrichment/workspace/cancellation controls in actual Qt, from checkout
and a noneditable installed artifact. Public protein/BTS, compound/condition and
repeated disease/parent inputs must keep their original bytes and source meanings;
synthetic source failure is labelled separately. Verify the complete query-call
audit and pending owned shutdown. Typecheck/build/package/import/resource checks
retain their existing scope. The [receipt](evidence/interactive_record_queries_checkpoint_20261113.json)
owns the actual cohort, original compatibility and failures.

### Retained disease associations and Deck orientation

Run `tests/explorer/test_disease_associations_offline.py` with all application
cases through the published receptor. It receives native matched/input/context/
exclusion scope, selected-row counts, all source/identity/support cells, exact
current-page graph direction and native Support. Include public protein and
indication controls, missing contexts, literal lookalikes, stale/foreign actions,
inert original workspace reopening, unvisited `not_saved` scope and exact repeated
Deck return. Compact member labels must retain complete pins; bounded membership
previews must preserve typed literal values and point to full original metadata.

When protein coverage changes, also run the four core disease association
modules for live exploration, original inputs, history and saved files.
The catalogue must agree across the native contexts, coverage, rows and
explanations. Check the complete historical catalogues and reject a
missing intermediate source even when every copy and the result reference
agree with the altered data.

Prepare inputs with `devtools/prepare_disease_walkthrough.py --help`, using only
declared frozen public clients. Its separate fictitious phenotype control tests
literal display/support and makes no scientific coverage claim. Receive
`devtools/disease_explorer_journey.mjs` in real Qt from checkout and a noneditable
installed wheel, including the source-produced native target/drug Decks. Inspect
native captures and zero-query audits; keep public and synthetic images separate.
Also receive source-entry and live-model/layout regressions after shared frontend
changes. Record incomplete original topics as `not_saved`; explicitly open the
unchanged input Deck for an unvisited live-input topic rather than weakening its
original reader. The [receipt](evidence/interactive_disease_associations_checkpoint_20261113.json)
binds artifacts, original compatibility, resources and failed receiver controls.
These are selected changed-source checks, not live-source, human or platform
acceptance or a full current-head suite.

### 3PTB reopening

After changes to the molecular provider or the H5BDM adapter, run
`qt-3ptb.mjs` for both originals as described in the
[shared controller](README.md#shared-development-data) directory
`bindingmt/h5bdm-viewer-390-controller-2026-12-05`. Use the current
[editable providers](CHECKPOINT.md#molecular-view-in-explorer) and link
`fixture` for the two rejection checks. Require both controller runs
to succeed, including the score inspector and interaction filter.

The archived controller skips its frame assertion when the control is
missing. Require an observed frame 0 both times and check the position
against each captured input digest. From the Sabueso checkout run

```sh
node devtools/check_3ptb_receipt.mjs "$run/run-3ptb-reordered/receipt.json" "$run/run-3ptb-retained/receipt.json"
```

Here `run` is the writable controller directory. The same check accepts
`reordered.json` and `retained.json` in the shared bundle
`validation/explorer-view-2026-12-24`.

### Owned experimental molecular runtime lifetime

Run `tests/explorer/test_molecular_lifetime_offline.py` with all application
cases and the published receptor. Receive initial-copy/fixed-origin integrity,
fresh runtime capabilities, stale/foreign/malformed requests, failure/retry and
cleanup ownership. The real-loopback pending-close control must keep the reading
and its actions available; synthetic providers alone do not qualify actual drawing
or independent native-window survival.

Exercise pending close on both complete and verified scoped readings. On
the actual Qt combination, open the same saved Card/Deck context with an
empty and a prepared cache and the same explicit model. Check the real
canvas, original source and Back, fallback through complete verification,
and model lifetime across navigation and saving. Verify that portable
output carries the reading, alongside explicit model-failure and
correspondence-unavailable controls.

Receive `devtools/molecular_explorer_journey.mjs --receive-layout --receive-lifetime`
from checkout and a noneditable installed wheel. This starts two actual Qt windows,
receives three complete runtime disposal/reopen/draw cycles, checks the surviving
independent camera/selection, closed-page reload, occupied-port failure/retry and
rejected old capabilities. Mutate only the receiver's task-owned caller copy;
keep the declared public model and Card byte-identical. The reopened view uses
the initial copy and does not restore scene/camera/selection. An empty selection
cannot qualify nonempty selection/picking. Close/reopen uses only the exact
previously admitted origin, without broadening native/CSP policy.
Observe the fitted camera before comparing it across view lifetimes. The
initial structure acknowledgment can precede the camera fit.

Allow for both windows in the resource estimate; the initial double-window
software profile uses four CPUs and a monitored 4 GiB ceiling, separately from
the four-worker 4 GiB application gate. Stop owned work if host reserve or its
ceiling is crossed. Record actual memory, listeners, current and stale capabilities,
original compatibility and complete event streams. The [receipt](evidence/interactive_model_lifetime_checkpoint_20261114.json)
owns the actual cohort and limits; general provider pending/background lifetime,
shared-session multi-view behavior, supported mapping, platform and human acceptance
remain separate.

For repeated-runtime and longer idle observations, use explicit bounded
`--runtime-cycles`, `--runtime-settle-seconds`, `--layout-cycles` and
`--observe-idle-seconds` values. The receiver caps them at 12, 10 s, 20 and 120 s;
defaults retain the original three-cycle/no-explicit-idle route. Phase journals
preserve started/completed windows if an execution stops. Correlate each complete
phase with the observer's sampled summed RSS and cumulative owned CPU; distinguish
single-window idle from two-window closed/opened checkpoints. Record actual
generations, retired listeners/capabilities, surviving independent view and native
draw/readiness. Finite RSS changes do not establish or exclude a memory leak;
larger-scale and workload-budget acceptance remain explicit.

Run `node --test devtools/standalone_probe/test_owned_process.mjs` for the new
owned-child guards. Its synthetic display-server failure must end promptly with
a structured failed receipt, drain both output streams within one byte budget and
preserve truncation metadata. Real Node child pipes and Qt/HTTP sockets need the
local IPC-enabled execution context; restricted attempts are not qualification.
The helper is receiving infrastructure and changes no shipped application bytes.
Reuse a received diagnostic wheel only after checking that all inspected runtime
and SOURCE hashes still match the current checkout; record its exact digest and
shared provider cohort separately from editable version metadata.

The bounded observer's optional `--memory-details-seconds 5` or `15` samples
owned PID/creation-time pairs with RSS/USS/PSS and reported-argv roles. Run
`tests/tools/test_owned_process_memory_offline.py` through the receptor. Require
missing/denied fields and incomplete totals to stay explicit, reject recycled
PIDs, avoid storing command lines/capabilities, and include a real OS sample.
Forked Qt workers can inherit zygote argv; group labels do not prove actual
renderer ownership. The service combines Knowledge and Viewer, and OS snapshots
cannot isolate provider heaps, GPU memory or atomically account for the tree.
Correlate only complete snapshots inside declared phase windows; retain counts,
missingness and first/last checkpoint medians alongside the summed-RSS guard.
Larger public inputs that fail provider conversion remain failed attempts; do
not clean, filter or replace their atoms to manufacture a successful scale case.


### Reusable 2D component evaluation

The [MolSysSketcher consumer handoff](pending_proposals/interactive_2d_component_0160.md)
records the separate team's owned-scene design and equal molecular/interaction
pillars under MolSysSuite #199. The earlier renderer-comparison queue is historical.
Sabueso receives a supported provider surface after implementation and admission;
source inspection alone qualifies neither rendering nor interaction. Record exact
provider source/build/licence, supported capabilities and optional dependencies.

Reuse existing MolSysMT/RDKit science and exact source inputs. Compare supplied
2D layout with engine-owned layout; verify explicit atom/bond mappings for a
calculated-property overlay, method/options/version and units. Receive supported
selection/events, anchored custom shapes, read-only enforcement, resize/redraw,
replacement/reindex invalidation and disposal on the same public controls. Record
public hooks versus private patches and the minimum required suite-owned code.
Show actual browser/Qt output and retain chemical/unknown/failure scope. Do not
claim engine superiority, source identity, 3D geometry or completed S4.3 from an
attractive static diagram. No engine prototype or new runtime is executed by the
initial documentation review.
