# Sabueso — Checkpoint

## Resume here

**Pause on 2027-01-02.** Start from [Forgejo main](https://git.uibcdf.org/MolI/sabueso/src/branch/main).
The last implementation checkpoint is [`c8ae162f`](https://git.uibcdf.org/MolI/sabueso/commit/c8ae162fe0f63387d9a9f64ebc55d6cd3be5495b).
This handoff updates the guide and shared inventory. The dated entries
below preserve earlier results and their original scope.

- **Development.** Use the editable `MolI_dev@3.14` environment on Linux.
  The checkpoint used Python 3.14.10 and PyUnitWizard
  `0.29.8+1.g0185077`. The live Card schema is [0.3.15](SCHEMA.md).
  The editable imports were verified outside the checkout. At the replay,
  MolSysMT was at `9d591881b`, PyUnitWizard at `0185077`, ArgDigest at
  `6401c8d`, DepDigest at `00703b0` and SMonitor at `6f402c2`.
  Record the checkout SHA separately from the installed distribution
  label. The Sabueso and MolSysMT labels still referred to earlier builds
  (`d21c8605` and `02cc0e455`). Refresh editable metadata before producing
  a new version-qualified capture. Keep the labels on existing readings.
- **Delivery.** The latest public package is 0.14.0. The latest internal
  source tag is [0.17.0](https://git.uibcdf.org/MolI/sabueso/src/tag/0.17.0)
  at `0dda8844`. GitHub automation, package publication, native Windows
  and macOS checks and independent human sessions remain paused. Public
  PyUnitWizard build verification remains due under
  [#184](https://git.uibcdf.org/MolI/sabueso/issues/184).
- **Verification.** The January 2 implementation passed 751 directed
  offline tests. A further 21 of these ran on the committed revision.
  The documentation build and local governance, format, property census,
  dependency and fixture checks passed. Use the [test guide](TESTS.md)
  to select checks for the next change.

### Restore the working context

From the repository root, compare the checked-out SHA and branch to
Forgejo. On a new machine follow the [editable setup](TESTS.md#running-the-tests)
and [shared data instructions](README.md#shared-development-data) first.
Verify imports from outside the checkout. The [onboarding guide](ONBOARDING.md)
explains the scientific boundaries.

```bash
git status -sb
git rev-parse HEAD origin/main
python devtools/verify_shared_data.py
python tools/fixture_delivery.py --check
python -m examples.user_journeys.python_review_routes
```

The offline example checks the original inputs and reopens a reading in
a second process. Expect 1TCD groups 92, 164, 341 and 413, two BTS site
rows for 1SUX and distinct BindingDB and ChEMBL assertions. The two
33 µM reports have unresolved independence. This route passed again
after the local cleanup. The [original replay](#reopen-the-original-tim-inputs-2027-01-01)
records the input and coordinate basis.

### Shared data at the pause

Ixtlilton uses `/fast_data_2/MolI/sabueso/local_data` directly. Set
`SABUESO_DATA_ROOT` to the site's Sabueso data path on another host.
The [inventory](README.md#shared-development-data) pins 28 bundles and
3,053 payload files. The closeout bundle contains
the unique December Explorer receipts, workspaces, historical candidate
material and a verified incremental Git bundle for the earlier assay
variant. Its `references.tsv` maps 55 former paths to existing shared
inputs. The implementation reached main in `64f4235e`. The checkout copy
of the 0.17.0 source tree, temporary environments and generated caches
were removed. Use the shared paths to find the original records.

The [fixture check](sources/FIXTURE_DELIVERY.md) covers 242 tracked inputs.
The 37 protected originals are absent from their declared paths. Full
native qualification requires authorized recovery.

The January 2 cleanup removed the checkout link and the generated
`sabueso/_version.py` fallback. The editable installation supplies the
distribution version. For frontend development, restore the
[locked dependencies](../frontend/explorer/README.md) with `npm ci`
in `frontend/explorer`. Remove generated outputs at closeout.

Under [#155](https://git.uibcdf.org/MolI/sabueso/issues/155), the stopped
December 6 run now lives in `validation/pdb-entity-deck-2026-12-06`.
All 57 original files matched the previous scratch tree byte for byte.
The inventory `links.tsv` preserves the 434 temporary link targets,
including 424 dangling links, as text. The old tree was retired. Its
resource report records a stop after 900 seconds on a modified tree based
on `5dbc8037`. It records an interrupted run, with no passing result.

### When development resumes

The [current work order](CONTINUATION_PLAN_20261104.md#current-priorities)
distinguishes the next investigations from completed checks. The
[tracker review](ISSUE_TRACKING.md#development-review) records 45 open
issues and zero open pull requests at the pause. Start with the cost of
the accumulated P52270 reading under
[#138](https://git.uibcdf.org/MolI/sabueso/issues/138). Keep the original
support, saved outputs and independent verification intact. The next
scientific question is whether the two 33 µM reports trace to one
measurement. Preserve the unresolved status until a source supports a
decision.

## Captured navigation and source scope (2027-01-02)

The [ten local checks](CONTINUATION_PLAN_20261104.md#captured-navigation-and-source-scope)
cover identity, original support and navigation. The [decisions](DECISIONS.md#relationship-storage-and-deposit-navigation-2027-01-02)
retain complete molecular Cards and independent PDB Tiles.

- The [store](../tests/core/test_knowledge_store_offline.py) now checks
  the requested keys against the pinned row. A synthetic index change
  previously returned a false positive. The two structural baseline Cards
  for P52270 and P60174 held 531 and 154 relationships (673,453 and 200,996
  canonical bytes). On local SQLite, five warm calls after one initial query
  gave medians of 351 ms for two domain hits, 358 ms for 36 structure hits
  and 364 ms for 529 bioactivity hits. Each request verifies both snapshots.
- [Deck navigation](../tests/core/test_pdb_entity_deck_offline.py) follows
  the occurrence's entry even after filtering and reopening. The five
  members of 4HHB share one entry pin. An in-memory system with a known
  protein can still have no deposit. [Selection](../tests/core/test_deck_exploration_offline.py)
  keeps the original return path after 1,200 sorts. Each view binds its
  parent reference at construction.
- The [1TCD replay](../tests/core/test_pdb_entry_replay_offline.py) checks
  groups 92, 164, 341 and 413 against reference positions 96, 168, 96 and
  168 and verifies the construct report against the same entry. The
  [assembly checks](../tests/explorer/test_pdb_assembly_tiles_offline.py)
  reject a resealed field with missing generators. Declared occurrences
  remain separate from physical copies. Further model, fragment and region
  navigation and independent researcher review remain under #128.
- [Literal search](../tests/core/test_card_exploration_offline.py) reaches
  the same original statements as the canonical name field. [Glossary replay](../tests/core/test_legacy_card_integrity_offline.py)
  keeps the historical pin and rejects nontext aliases in new states.
  The [disease controls](../tests/core/test_disease_cards_offline.py)
  keep the related EFO:0001360 record distinct. The [EFO decision](DECISIONS.md#disease-equivalence-and-efo-2027-01-02)
  concerns the documented import table.
- [Foldseek](../tests/tools/test_foldseek_offline.py) rejects malformed
  truncation flags before reporting an empty result. The local result
  examples are synthetic. The original catalogue receipt is in
  [#183](https://git.uibcdf.org/MolI/sabueso/issues/183). An authorized
  original web result is still needed. No search was submitted.

### Repeated saving of one P52270 view

[Reproduction](TESTS.md#check-captured-navigation-and-source-scope)
used the same frozen Card (SHA-256
`797e77018947dcd5ee606e59fe83df79541c8274a2411466467cc5ffccaf3d0b`)
and the same `quaternary_structure` view reference in all eight reads.
Medians in seconds exclude the first run of each scope. The files are
plain JSON. The counts refer to the logical reading.

| Session | Format | Bytes | Views | Objects | Locations | Save | Verified read |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| One topic | @1 | 3,326,602 | 98 | 78 | 94 | 1.605 | 0.959 |
| Four prior visits | @13 | 25,396,465 | 1,723 | 1,439 | 1,732 | 30.121 | 13.085 |

For one additional mixed session, the unsealed logical @8 representation
took 59,738,851 canonical bytes. Packing and sealing it as @13 reduced
this to 25,396,465 bytes in 12.42 s. Unpacking and comparing canonical
JSON took 5.91 s and reproduced the complete logical value. These two
intervals exclude independent original-result verification.

The process high-water mark rose from 161,956 to 471,972 KiB including
inspection and unpacking. The separate 1SUX agent selection produced
7,699 canonical page bytes and a 1,330,741-byte session. Median times
were 49 ms for capture, 79 ms for materialization and selection, 1.2 ms
for a cached page, 700 ms for save and 449 ms for verified read.
These are local observations with warm caches. History and format both
differ. The measurements cannot assign costs to the encoding alone.
The [mixed-topic regression](../tests/core/test_card_saved_quaternary_offline.py)
checks stable counts on repeated saves. Broader workloads and researcher
budgets remain under [#138](https://git.uibcdf.org/MolI/sabueso/issues/138).

## Source integrity and local distribution (2027-01-01)

The [ten checks](CONTINUATION_PLAN_20261104.md#source-integrity-and-local-distribution)
cover the acquisition path, saved knowledge and local distribution.
The new controls reproduce distinct faults at the previous revision.

- The [archive](../tests/core/test_retrieval_integrity_offline.py)
  rejects damaged compressed data, incomplete streams and trailing bytes
  with a storage error. The same rule applies with a response budget.
  The [ChEMBL controls](../tests/core/test_chembl_acquisition_offline.py)
  refuse missing or changing totals, inconsistent offsets and oversize
  batches before retrieving assay context. Expected cuts remain explicit.
- [Packet attribution](../tests/core/test_attribution_offline.py) keeps a
  detached acquisition record. [Property comparisons](../tests/core/test_property_history_offline.py)
  check the cited source and record at each saved pin and retain request
  gaps on both sides. The coverage comparison still uses status, reason
  and source rows.
- [Terms checks](../tests/core/test_terms_offline.py) require support for
  each input of a derived relationship. A per-record profile excludes a
  source before access when no known depositor permits the requested use.
  The terms report remains a statement of recorded conditions.
- The [registry](../tools/source_registry.py) checks 169 entries, including
  97 in use, and diagnoses missing parent modules and Boolean limits.
  The [shared data verifier](../devtools/verify_shared_data.py) verified
  26 pinned manifests and 693 files in Ixtlilton. Manifest paths are
  relative to their bundles. The registry is a catalogue of declarations.
- The [ArgDigest experiment](ARGUMENT_CONTRACTS.md#optional-type-checking-on-thresholds)
  measured the extra checker cost locally. Production keeps the existing
  value digesters. [Package metadata](../pyproject.toml) now uses MIT as
  an SPDX expression with the original licence file and setuptools 77
  as its build floor. Local artifact checks remain separate from release
  qualification.

## Ten checks on saved readings and source identity (2027-01-01)

The [work order](CONTINUATION_PLAN_20261104.md#ten-issue-checks) links
the ten Forgejo issues to their tests. For the historical reports the
result concerns current source behavior. The original recovery dossiers
still require their separate reconciliation.

### Repeat an assay query

The [reading workload](../examples/user_journeys/reading_workload.py)
runs three consecutive calls on one CPU with the same public inputs.
For a narrow TTR request, timing the original reader at `d632c8a5`
attributed 1.746 s of 2.130 s to hashing the complete reading. Restoring
the typed answer took 0.355 s. This was a single-protein reading with
no counterpart lookup. The new reader reuses the digest verified at
capture or opening. It still checks the original counterpart indices
and source citations. Each public result has detached data.

| Local query | Rows | Previous median (s) | New median (s) | New range (s) |
| --- | ---: | ---: | ---: | ---: |
| TIM IC50 by form | 5 | 0.335 | 0.054 | 0.051–0.055 |
| TTR Kd by form | 30 | 2.426 | 0.437 | 0.431–0.684 |
| TTR full reading | 3,052 | 2.681 | 0.836 | 0.640–0.922 |

The timings cover the read only. The checks compare quantities, full
measurements, citations and coverage after the timed section. The
[isolation regression](../tests/core/test_reading_assays_offline.py)
mutates caller inputs and returned records, verifies the complete pin
independently and blocks a second hash. No threshold is imposed.

### Reopen the TcTIM form discrepancy

The [saved assay test](../tests/core/test_ligand_assay_offline.py)
starts from CHEMBL5198783. Its single IC50 row now leads to a local
query for PMID 35189560 across forms. The 2022
[review](https://pubmed.ncbi.nlm.nih.gov/35189560/) is the common
citation. ChEMBL activity 24815544 reports 13000.0 nM and a two-hour
assay. BindingDB monomer 50597991 reports 13000 nM without a time
in this capture. The retained keys are XMRUGIFDPFFCIV-UHFFFAOYSA-N
and IAFAANQPDPWPHK-UHFFFAOYSA-N respectively. The two rows remain
distinct. The capture gives no explicit copy link or evidence of
experimental independence.

The [2010 paper](https://pubmed.ncbi.nlm.nih.gov/20889239/) has its
own records, ChEMBL 5108671 and BindingDB 50332793, both with the
second key. The subsequent [study](https://doi.org/10.3109/14756366.2013.765415)
links compound 3 to the earlier work and reports 13 µM for a
thiadiazine. This supports the historical comparison. The accessible
material does not settle the exact sulfur representation intended in
the 2022 review. Keep the discrepancy open to the original figure or
provider clarification. This literature check adds no source assertion
to either Card.

## Reopen the original TIM inputs (2027-01-01)

The [audit](GLOBAL_AUDIT_20270101.md) reproduced a failure in the
unmodified Python kit prepared at `0f5f743a`. The
[replay tests](../tests/core/test_pdb_entry_replay_offline.py) now
verify the original 1TCD Deck, snapshot
`sha256:32e255d5984cfd5a256dfab1cd1c91b8dbc4ee4105687481f858c70d8c27e3ed`.
The same report pin supports both directions of the mapping.
A changed chain, rule, missing producer or conflicting application
still fails. The saved BTS identity survives a producer change in 1SUX.
See [#128](https://git.uibcdf.org/MolI/sabueso/issues/128).

The [three questions](../examples/user_journeys/python_review_routes.py)
recover 1TCD groups 92, 164, 341 and 413 and their HIS, GLU, HIS, GLU
names. A separate interpreter recovered the same groups on the original
model. On 1SUX, local Praxis `select_molecules` and Sabueso
`find_molecules` both returned molecule 9 for `pdb.ligand:BTS` without
a remote request. This is a local consumer check. The independent review
remains open under [#23](https://git.uibcdf.org/MolI/sabueso/issues/23).

The [reading transfer](../docs/content/user/protein_questions.md#three-questions-with-the-same-inputs)
reopens the digest in a separate interpreter and new store. The four
active-site citations point to UniProt positional declarations. The
BindingDB record 50597989 gives 33000 nM and ChEMBL activity 24815542
gives 33000.0 nM. Both are IC50 for the same verified form and cite
PMID 35189560. Neither retained record declares a copy. Independence
remains unresolved. The 10.4 µM Kd belongs to CHEMBL567076. The
reading summary exposes the packet question and missing view inputs
alongside the supplemental answers. See [#9](https://git.uibcdf.org/MolI/sabueso/issues/9).

### Repeated offline cost

The [workload](../examples/user_journeys/reading_workload.py) timed
three consecutive reads per operation on one CPU in MolI_dev@3.14.
Times include the respective public read and exclude input preparation
and result comparison. The EGFR calls read the REST archive, the TTR
calls use a saved reading. These local measurements under
[#19](https://git.uibcdf.org/MolI/sabueso/issues/19) set no threshold.

| Operation | Rows or citations | Median seconds | Range |
| --- | ---: | ---: | ---: |
| EGFR monomer 50029668, IC50 | 285 | 0.625 | 0.601–0.720 |
| EGFR target P00533 | 32,728 | 3.350 | 3.233–3.373 |
| TIM ligand Deck extension | 7 requested records | 2.415 | 2.379–2.550 |
| TIM one form, IC50 | 5 | 0.335 | 0.324–0.480 |
| TTR one form, Kd | 30 | 2.426 | 2.206–2.514 |
| TTR full reading | 3,052 | 2.681 | 2.669–2.757 |
| TTR source recovery | 3 | 0.001 | 0.001–0.003 |

Repeating the extension with the original Deck preserved the complete
reading snapshot. Applying the detached Deck to the initial reading
preserved answers, ligand changes and the Deck pin. The new reading
has a different snapshot because the detached input carries no runtime
acquisition trace. Preserve the original reading to retain that record.
The narrow TTR read still takes about 90% of the full read. Profile
restoration and selection before changing storage or adding a cache.

## Compare the deposited protein with the assay sequence (2027-01-01)

The [3TCT control](../examples/user_journeys/ttr_constructs.py) verifies
both chains on the P02766 interval 21–147. Each of three V50M assay
sequences differs at one mapped residue. The assay has M50 and both
deposited chains have V30 at that reference position. The deposited
scheme reports that residue as observed on each chain. The source
separately records nine contacts for 3MI C with A and nine for D with B.
The remaining 27 Kd records lack a supported substitution for comparison.

The [1SUX check](../tests/core/test_reading_constructs_offline.py) retains
one BTS instance J across both protein chains. Selecting 1TCD on the same
reading keeps the original site observations and returns no 1TCD contacts.
See the [source scope](TTR_LIGANDS_20261229.md#compare-the-deposited-protein-with-the-assay-sequence).

## Check the assay sequence and the chain numbering (2027-01-01)

The [TTR replay](../examples/user_journeys/ttr_variants.py) reopens the
P02766 reading and checks every direct assay against its retained source.
Of 3,052 measurements, 615 have V50M and 25 have V142I with a complete
sequence match. The other 1,734 ChEMBL rows lack a structured variant.
The 678 BindingDB rows lack this sequence field. These are counts of
records. See the [source scope](TTR_LIGANDS_20261229.md#check-the-assay-sequence).

The three tafamidis Kd rows carrying V50M match UniProt VAR_007554.
The chain starts at 21, giving V30M in chain numbering. The description
of CHEMBL5375281 includes a histidine tag. The comparison verifies the
provider sequence and leaves the complete experimental construct open.
The [synthetic controls](../tests/core/test_reading_variants_offline.py)
exercise mismatched accessions, multiple changes and missing inputs.

## Follow the assays of one chemical form across proteins (2027-01-01)

The [paired assay example](../examples/user_journeys/paired_assays.py)
reopens two TIM readings before and after acquiring seven identifiers.
The initial ChEMBL selection gives two IC50 records. With support for
the full key `XXKKENPLAPXKFL-UHFFFAOYSA-N`, each of three provider
references selects the same five IC50 rows across both proteins.

| Protein | Records | Reported values | PMIDs | Assay descriptions |
| --- | ---: | --- | --- | ---: |
| P52270 | 4 | 3.5 µM | 20889239, 35189560 | 2 |
| P60174 | 1 | 100 µM | 23406473 | 0 |

The two TcTIM papers each have one ChEMBL and one BindingDB row.
Their experimental independence remains unresolved. CHEMBL1641188
describes two hours in text. The corresponding structured time is
missing. The two inhibition percentages remain separate. The control
also distinguishes the BTS site in 1SUX from the two measurements
and the GOL profiles with sites only. The [regression](../tests/core/test_reading_assays_offline.py)
checks all 533 measurement pointers and their item citations.
The independent interpretation review remains pending.

## From a reference position to each observed copy (2026-12-31)

The [offline 1TCD example](../examples/user_journeys/protein_positions.py)
checks His96 and Glu168 in MolSysMT. Groups 92 and 164 belong to
molecule 0, groups 341 and 413 to molecule 1. Each inverse lookup
recovers the original reference position. Within the retained chain B
fragment, Asn12 maps to local group 3 and Lys14 is outside the fragment.
The BTS annotation at Arg71 cites 1SUX. Mapping the residue in 1TCD
preserves that source. The [controls](../tests/core/test_protein_positions_offline.py)
also cover mixed members, selections, unassigned molecules and
disagreements between retained maps.

The two TIMs report active positions 96 and 168 on P52270, 96 and
166 on P60174. The example explicitly supplies two pairs for
inspection. Reopening retains the individual annotations and the
full source statement for the human variant at 105. Site, mutation,
interface and activity observations keep their original scope.
The [independent Python review](pending_proposals/python_researcher_review.md)
remains pending.

## Chemical coverage of paired protein readings (2026-12-31)

The [offline comparison](../examples/user_journeys/ligand_coverage.py)
starts with the three BTS references. It selects 306 additional
records across both roles, including shared GOL just once. The first
assay and site pass covers 296 of the 309 distinct references.
The [seven CCD responses](../temp_data/NOTICE.md#human-tim-component-identities)
and an existing ChEMBL response for CHEMBL5172018 bring this to 304.
Five human TIM monomers (BindingDB 50664044 through 50664048)
retain their assays without a UniChem mapping.

| Captured protein | Tested records with a key | Measurements with a key | Site components with a key | Site observations with a key |
| --- | ---: | ---: | ---: | ---: |
| P52270 | 272/272 | 510/510 | 6/6 | 14/14 |
| P60174 | 17/22 | 18/23 | 10/10 | 10/10 |

The two shared forms describe distinct contexts. GOL occurs in sites.
The second form has IC50 observations on both proteins. Its separate
Inhibition observations occur on P52270. No potency comparison follows
from this indexing. The separate BRENDA pass links 80996 and leaves
three multi-structure records unresolved. Both revisions reopen with
the same packet. Independent user review remains pending.

A separate transfer control added GOL to the original mixed reading,
exported it and serialized the next plan for NA. Outside the checkout,
a second interpreter imported the reading into an empty store and
applied that plan. The verified snapshot matched. It retained the
first two acquisition traces, added the third, recovered the human
UniProt citation and kept the same packet, role indices and PDB Tile.
Both processes blocked network access.

## Transfer of a protein reading (2026-12-31)

The [public example](../examples/user_journeys/protein_questions.py)
selects TcTIM at member 2 and human TIM at member 1 in a mixed Deck.
The reverse lookup keeps both protein members and identifies the
excluded small molecule at index 0. In a separate
[1TCD check](../tests/core/test_molecular_query_offline.py), groups
341 and 92 mapped to reference position 96 in copies 1 and 0. The
repeated group retained its position and an unknown index stayed unmapped.

A second Python process outside the checkout imported the paired
reading into a clean store with network access blocked. The logical
digest matched. The [typed reader](../tests/core/test_protein_reading_offline.py)
returned the 21 and 14 site observations and recovered a cited
UniProt assertion. The retained chemical support covers BTS only.
Of 280 and 32 profiles, respectively, one and zero carry a unique
supported key in this example. ChEMBL and BindingDB retain separate
IC50 reports of 33000 nM for BTS with the same PMID. The scope on
human TIM is insufficient to infer selectivity.

The [coverage check](../tests/core/test_scoped_assays_offline.py)
distinguishes one complete match in ChEMBL from one of two retained
PubChem matches under a smaller limit. Current source terms for the
packet, Cards and statements are separate from original attribution.
The entire file still needs a recipient-specific review before sharing.
See the [transfer example](../docs/content/user/protein_questions.md#how-can-i-move-the-reading-to-another-workspace).

## Protein readings in both directions (2026-12-31)

The [offline example](../examples/user_journeys/protein_questions.py)
follows BTS from TcTIM and from the small-molecule Card. Both IC50
records cite PMID 35189560. The two site observations and the Kd
of a different form remain distinct. Reverse lookup preserves both
protein coverage entries. The ChEMBL molecule response in the
[direct control](../tests/core/test_direct_chemical_links_offline.py)
is synthetic. The native input in that control requires an explicit
assignment. For conditional imports see the
[BindingDB mirror](BINDINGDB_EGFR_20261231.md#compare-the-mirror-with-the-service).

The [two-protein reading](../docs/content/user/protein_questions.md#how-can-i-reopen-the-comparison)
reopened in a separate Python process with sockets blocked. It
retained 21 and 14 site observations, 13 and 1 enzyme activity
observations and both homodimer statements. Both ligand profile
readings have partial coverage. The HsTIM Card has eight site mutation
records. The corresponding TcTIM status is `not_stated`. The two
sequence axes remain independent.

The [1TCD check](../devtools/qualify_tim_interface.py) covers the
assembly, PISA, EPPIC and overlapping reference annotations.
The two ProtCID observations remain entry candidates pending
operator correspondence and data terms under [#10](https://git.uibcdf.org/MolI/sabueso/issues/10).
The [source selection controls](../tests/core/test_scoped_assays_offline.py)
use retained data and simulated transports. The separate
[original-response replay](../examples/user_journeys/selected_assays.py)
reproduced all three live queries with sockets blocked. ChEMBL 37
returned activity 24815542 for CHEMBL1161789 on CHEMBL5834, one
of 493 target rows. PubChem returned AIDs 548112 and 548113 for CID
637760, two of 493 rows for P52270. The reverse ChEMBL query for
CHEMBL1161789 retained CHEMBL2026 and CHEMBL5834 with both assays
and documents. The 14 GET responses are in the
[shared inventory](README.md#shared-development-data).

## Protein questions and large-target access (2026-12-31)

The [Python and Jupyter questions](../examples/user_journeys/research_questions.ipynb)
recover the TcTIM Kd from a site exclusion, follow BTS on both 1TCD
copies, compare two TIMs and read the tafamidis assay descriptions.
The [TIM packet](../examples/user_journeys/tim_comparison.py) reopens
both reference axes, the complete E105D annotation, assay groups,
coverage and citations. The [tafamidis trace](../examples/user_journeys/tafamidis_trace.py)
uses the direct report's own protein pin, a separate ligand Deck and
the captured ChEMBL bibliography. The [independent session](pending_proposals/python_researcher_review.md)
remains open in [#23](https://git.uibcdf.org/MolI/sabueso/issues/23).

The [EGFR replay](BINDINGDB_EGFR_20261231.md) checks a selective
BindingDB request against the full response. It retains 285 source
rows and 270 distinct relationships. The monthly mirror gives the
same 285 values with their PMIDs. The TcTIM control uses 17 mirror
rows and 15 molecular Cards. Keep the full native inventory on the
capture and the acquisition reference on each bibliographic use.

## Residue placement, ligand readings and recurrence (2026-12-31)

1. [2V5B](../docs/content/user/sites_and_interfaces.md#locate-2v5b-sites-across-two-reference-intervals)
   reopens with four placements on the full model and one in the
   fragment. The [offline control](../tests/core/test_card_find_in_offline.py)
   preserves the gap, checks the modified residue and rejects inconsistent
   spans. Follow [#128](https://git.uibcdf.org/MolI/sabueso/issues/128).
2. Both assay tables reproduce the original text, units and support
   for the [3,052 TTR readings](TTR_LIGANDS_20261229.md#compare-the-assay-descriptions).
   The 534 unconverted numbers remain available with their status.
3. The [site table](../docs/content/user/bioactivities.md#filter-the-site-table)
   resolves BTS in 1SUX and the two 3TCT instances to their original
   assertion and ligand copy. Keep these observations on the Card.
4. The [focused tafamidis reading](TTR_LIGANDS_20261229.md#read-only-the-tafamidis-profiles)
   reproduces the 30 Kd records with one archived UniChem request.
   Filtering the original Deck preserves all three identity statements.
   Track the ligand work in [#23](https://git.uibcdf.org/MolI/sabueso/issues/23)
   and [#19](https://git.uibcdf.org/MolI/sabueso/issues/19).
5. [ProtCID](pending_proposals/protcid.md#tim-chain-cluster-replay)
   supplies two distinct 1TCD observations. The internal check verifies
   75 clusters. Distribution terms remain open in
   [#10](https://git.uibcdf.org/MolI/sabueso/issues/10).

## PyUnitWizard 0.29.8 quantity checks

The editable `MolI_dev@3.14` installation imported
`0.29.8+1.g0185077`. The provider diff from
[0.29.8](https://git.uibcdf.org/MolI/pyunitwizard/src/tag/0.29.8)
contains only documentation. The [scale checks](../tests/core/test_quantities_offline.py)
cover 2 nm, 2 pM, a Card field, bioactivity measurements, ordered
columns and reopening with the same pin. Pint supports explicit
picomolar output. With `quantities` 0.17.0 the concentration is
available in mol/m³. The backend rejects `picomolar` as a native
conversion target. Use Pint for that target. See
[Sabueso #184](https://git.uibcdf.org/MolI/sabueso/issues/184).

## Python review preparation

The [participant sheet](../examples/researcher_review/tasks.md) uses
public TcTIM, BTS, 1TCD and human TIM captures. The
[observer guide](pending_proposals/python_researcher_review.md)
covers scientific interpretation, source recovery and assistance.
The offline rehearsal checks input integrity and reopening.
Independent reader observations remain pending.

## Reusing the 1TCD responses

The [direct query and Deck](../docs/content/user/quickstart.md#reuse-responses-when-building-a-deck)
each made four client calls in the offline transport control. The second
used the same four retrieval references with zero new transport attempts.
The original Deck pin recovered the same Card, Tile and detailed sequence
after a fresh Card build. The [HTTP controls](../tests/core/test_http_offline.py)
exercise server recovery and pinned error replay.

## From a site to each native molecule

The [1TCD notebook](../examples/user_journeys/native_sites.ipynb)
checks two active annotations on two copies. H96 and E168 map to
MolSysMT groups 92 and 164 on A, 341 and 413 on B. A five-group
fragment of B places N12 at local group 3 and keeps K14 outside
the fragment. The [site view](PUBLIC_API.md#site-placements-by-input)
preserves index order and the individual source records. The
[CLI example](../examples/user_journeys/molecular_system_query.py)
also checks a sequence candidate without a deposited model.

## Recovering an affinity after a site filter

The [notebook](../examples/user_journeys/first_look.ipynb) and
[reopening example](../examples/user_journeys/affinity_sites.py)
keep the linked-site selection empty while recovering the 10.4 µM
Kd for CHEMBL567076 and PMID 19733070. The first comparison lacks
chemical identities. The completed comparison finds no matching
site record in this capture. Inspect [the seven PDB entries](GLOBAL_AUDIT_20261229.md#all-seven-pdb-entries)
separately from the assay. Both ligand tables expose the
[excluded rows and their scope](PUBLIC_API.md#observations-excluded-by-site).

## First use in Python and Jupyter

The [notebook](../examples/user_journeys/first_look.ipynb) reads the
public P52270 and 1TCD fixtures offline. Card, Deck and Tile displays
show selected retained content and example calls. A Card or Tile
also offers a collapsible list of property descriptions by type.
The [preview checks](../tests/core/test_subject_preview_offline.py)
cover source status, conflict, supplied sequences, native molecules,
filtered membership and reopening. The [work order](CONTINUATION_PLAN_20261104.md#consolidate-the-research-workflow)
keeps independent usability assessment separate from replay.

## Human transthyretin and tafamidis

The [P02766 replay](TTR_LIGANDS_20261229.md) reproduced 1,073 tested
identities and 99 with a reported site in the selected sources. The
30 tafamidis Kd rows include 15 cross-source matches. Check the
measured interaction, variant and site order before comparing values.
The tables now flag overlap and partial variant labelling. An identical
UniChem compound returned by two monomer lookups survives reopening
with both retrieval times. The [example](../examples/user_journeys/ttr_ligands.py)
uses the [shared capture](README.md#shared-development-data) offline.
On 2026-12-29 the Ixtlilton verification covered all 21 shared
bundles and 674 payload files. The TcTIM control retained its 38
IC50 rows, 15 matching chemical keys and two key disagreements.

Use [`rows.review_assays()`](TTR_LIGANDS_20261229.md#compare-the-assay-descriptions)
on either ligand table to inspect the measured interaction. The two
reviews agreed on all 3,052 relationships before and after reopening.
The source descriptions remain essential for identifying participants.

## Tested forms and assay conditions

The [assay review](GLOBAL_AUDIT_20261229.md#which-form-was-tested)
found 15 cross-source matches on a complete key and two disagreements
among the 37 IC50 equality rows. ChEMBL supplied four structured times
on individual activities. The [example](../examples/user_journeys/tctim_ligands.py)
uses `--assays` to repeat the comparison offline. The 13 µM sulfur
representation remains unresolved. Both records and the separate
2010 citation remain available.

## Compound coverage and TcTIM

On 2026-12-29 the census reached 30 small-molecule properties.
[Transport and free fractions](SOURCE_ACCESS.md#transport-and-free-fractions)
account for 38,090 cells. E-0011890 and E-0010600 gave identical answers
through public SMILES and native MolSys, including units, blank cells,
locators and partial coverage. The [compound readers](SOURCE_ACCESS.md#compound-observations)
returned 67 activities for CHEMBL1800159 (release 37) and 72 PUG-View
annotations with linked references for caffeine. LogD activities
6284277 and 25555739 keep 1.27 and 1.24 separately. Nine caffeine
solubility annotations include a numeric 2.17 g/100mL (21.7 g/L).
The Caco-2 annotation of −4.41 lacks an explicit unit and stays raw.
A socket-blocked replay reproduced the public records and observations.

The [TcTIM audit](GLOBAL_AUDIT_20261229.md) found 257 anchored tested
identities, one with a Kd and another with a site link. The
[seven-entry check](GLOBAL_AUDIT_20261229.md#all-seven-pdb-entries)
repeated that result with the complete PDB list from UniProt versions
120 and 121. The two ligand tables now report the entry scope and can
preview just the remaining IDs. The [additional source review](pending_proposals/compound_properties.md#additional-source-decisions)
records the decision for each of the three candidates.

## Liver microsomal clearance

On 2026-12-28 the small-molecule census reached 27 properties with
[microsomal clearance](../docs/content/user/decks.md#compare-clearance-by-species).
The [ExpansionRx check](pending_proposals/compound_properties.md#microsomal-clearance-controls)
covered all 7,618 rows. A live query for E-0010600 returned human
112.1 and mouse 273.4 mL/min/kg, a blank rat cell and a separate kinetic
solubility bound of less than 1.56 µM. Socket-blocked replay for its
literal SMILES and native MolSys reproduced the values, locators, coverage,
identity checks and explanations. Exact ID reads retained the independent
limits in E-0017321 and flagged E-0017007 for review.

## SAMPL7 pKa

On 2026-12-28 the existing [pKa getter](../docs/content/user/decks.md#means-standard-errors-and-lower-bounds)
gained a second optional source. At that point the census had 26 small-molecule
properties. Verified 20 mean and SEM pairs against the SAMPL7 1.1
macrostate table and two strict lower bounds against the main CSV.
SM30 and SM39 used cosolvent extrapolation. See the [ID and graph checks](pending_proposals/compound_properties.md#ionization-controls).

One live SM26 query with response reuse and its offline replay gave
pKa 4.91 with SEM 0.01, 91.4% remaining at five hours and an intrinsic
estimate of 0.0865 mol/L. The original SMILES and native MolSys agreed
on values, source citations, coverage, assignments and explanations.
The source reader retained the SM28 and SM33 limits without a CID.

## Chemical stability in buffer

On 2026-12-28 the [small-molecule census](../docs/content/user/decks.md#how-much-compound-remained-in-buffer)
reached 26 properties. A direct online SM26 query and its offline replay
gave one experimental reading of 91.4% remaining after five hours and
a separate intrinsic solubility estimate of 0.0865 mol/L. The values,
source citations, checked rows, identity decisions and explanations
agreed for both the original SMILES and its native MolSys. A Card
query for both properties reused the three CSVs and
one check of the deposited SMILES.

All 22 stability percentages match the published table. The
[cross-check](pending_proposals/compound_properties.md#solubility-controls)
identified two differences in the adjacent solubility column. The
release documents the SM28 correction. SM27 remains unexplained.

## SMILES input and native copies

The [bond evidence decision](DECISIONS.md#read-producer-evidence-for-aromatic-bonds-2026-12-28)
uses MolSysMT [922550d1d](https://git.uibcdf.org/MolI/molsysmt/commit/922550d1d65ce7dd6dae3275733a16afd32ec760)
on the development route. The aromatic ibuprofen SMILES supplies eight
default, one explicit and six aromatic bond declarations. All 15 have
explicit origins. Six integer orders remain absent. Direct lookup,
the captured Card and a reopened native Deck agree on pKa values and
citations for repeated selections. `find_molecules` returns index 0.
An independent H5MSM 1.0 round trip retained the same 15 bond origins
and pKa rows 30, 139, 140 and 141.
An inferred aromatic ring and an arbitrary RDKit object remain
unresolved. SM26 and E-0010600 also agree between the literal SMILES
and the converted system.

## Solubility definitions

On 2026-12-28 the [small-molecule census](../docs/content/user/decks.md#read-small-molecule-solubility)
reached 25 properties. Direct online reads for SM26 and E-0010600
gave 0.0865 mol/L (estimated) and < 1.56 µM (kinetic assay) respectively.
Offline replay reproduced values, sources, identity decisions, coverage
and explanations. The independent PubChem acquisition traces describe
each execution. BigSolDB now retains all original rows in detailed
coverage even with a solvent and temperature filter.

The [offline example](../examples/user_journeys/molecule_properties.py)
also recovers a strict lower bound by source ID. The
[source review](pending_proposals/compound_properties.md#solubility-controls)
records scope, indexing checks and unresolved identities.

## Reported pKa

On 2026-12-28 the [compound example](../examples/user_journeys/molecule_properties.py)
reached 23 properties in the small-molecule census. A live ibuprofen
lookup followed by offline replay returned four pKa rows and two logD
rows at pH 7.4 with identical values, citations, coverage and explanations.
The [reporting rule](DECISIONS.md#preserve-reported-pka-occurrences-2026-12-28)
indexes repeated statements. The trimethoprim control keeps differing
type labels and missing reference codes visible. Species, dissociation
step and experimental conditions remain unknown in this collection.

Direct SMILES, explicit SDF and an independently assigned CID worked.
On MolSysMT `4cf46dee`, a MolSys converted from the ibuprofen SMILES
had unassessed bond origins. Automatic identity remained unresolved.
[MolSysMT #805](https://git.uibcdf.org/MolI/molsysmt/issues/805) subsequently
added [producer evidence for this route](#smiles-input-and-native-copies).

## Experimental distribution by pH

On 2026-12-28 the compound census reached 22 properties. The
[walkthrough](../examples/user_journeys/molecule_properties.py) added
ibuprofen to the vincristine and caffeine examples. The
[experimental reader](SOURCE_ACCESS.md#experimental-octanolwater-readings)
checked the public Zenodo CSV and obtained CID 3672 from PubChem for its
original SMILES. A second Zenodo request timed out. Reusing the first
capture and recording the PubChem response yielded two logD readings at
pH 7.40 and eight logPN/logPI readings. Offline replay reproduced both
detailed answers. The native file retains all 297 rows. The checks
include benzoic acid CID 243 at pH 7.4 and a stereochemical mismatch.
The [review](pending_proposals/compound_properties.md#acceptance-order)
tracks remaining work on ionization and additional measurements.

## Compound readings and missing inputs

On 2026-12-28 the [offline example](../examples/user_journeys/molecule_properties.py)
started with vincristine CHEMBL90555 and obtained seven ChEBI roles.
Reopening preserved the UniChem links. PubChem alone supplied the next
record. Both logP methods and their citations survived. Returning to
minimal scope reproduced the original Card pin.

The initial [census control](../tests/core/test_molecule_enrichment_offline.py)
checked the then available 20 properties before and after reopening four captures.
Minimal vincristine and BTS yielded seven and sixteen planning options
respectively across separate questions. Enriched vincristine and
caffeine both identified two reads requiring a BigSolDB snapshot.
For caffeine the repeated water question selected rows 26581 and 30310,
with the full 103 rows available in the same query. A synthetic CID
conflict now stops both reads before accessing the snapshot.

The [source review](pending_proposals/compound_properties.md) covers six
candidates, two live ChEMBL assays and the current limits of PubChem
and BigSolDB. See the [guidance decision](DECISIONS.md#guide-incomplete-compound-readings-2026-12-28).

## Guidance for an incomplete answer

On 2026-12-28 the [TcTIM example](../examples/user_journeys/affinity_sites.py)
ran with sockets blocked. Starting with the P52270 UniProt Card, the
[filtered question](../docs/content/user/bioactivities.md#what-would-complete-this-comparison)
identified the unchecked assay and site sources. With BTS already
checked, the next plan requested ChEMBL CHEMBL567076 and the five
CCD components GOL, HEX, PEG, PGE and SO4. The same endpoint without
a ligand Deck also requires BTS.

The linked-site selection stayed empty throughout. Its explanation
changed from unchecked sources through `unresolved_identity` to
`not_linked` in the compared site inventory. The reopened Card and
Deck retained the 10.4 µM Kd. Repeating the question offered no further
chemical lookup. See the [guidance rule](DECISIONS.md#guide-protein-queries-to-existing-plans-2026-12-28).

The same minimal Card returned local planning options on 23 of 46
protein properties. All 23 passed the Card planner without acquiring
data. Incompatible filters, such as a direct assay group restricted
to kinetic participants, describe the conflict and offer no source request.

## Compact protein tables

On 2026-12-28 the [API review](GLOBAL_AUDIT_20261228.md) compared
1,130 full rows across five projections of P52270, P60174 and P52789.
Reopening the Cards and ligand Deck retained the original detailed
answers, source citations and row order. The [BTS walkthrough](../examples/user_journeys/reported_sites.py)
shows four observations, 13 compact columns and 101 full fields per row.
The [table guide](../docs/content/user/bioactivities.md#choose-a-protein-table)
connects the catalogue to the five tables and explains empty selections.
The offline run used the archived public inputs without optional kinetics.
The earlier experiment below used a broader source selection.

## Ligand profile table

On 2026-12-28 UTC a [filtered reading](../docs/content/user/bioactivities.md#filter-the-ligand-profile-table)
of P52270 reproduced all 526 rows after reopening the protein Card
and its selected ligand Deck with sockets blocked. The 281 profiles
combined the [BTS example](../examples/user_journeys/reported_sites.py)
with the [kinetic control](#sabio-rk-participant-identities) and
selected SABIO-RK compounds 27 and 28 with PubChem enabled.

| Category | Rows | Scope |
| --- | ---: | --- |
| `assay` | 510 | 493 ChEMBL and 17 BindingDB observations |
| `deposit` | 1 | BindingDB value relayed by 1SUX |
| `role` | 4 | BRENDA declarations |
| `kinetics` | 6 | Three substrate constants and three product occurrences |
| `site_only` | 5 | Ligands with sites and no other observation |

Selecting `pdb.ligand:BTS` gives two assays, one relay and one role.
The two source definitions of its site leave the row count unchanged.
With the separate [complete Deck control](../tests/core/test_ligand_site_placement_offline.py),
the single Kd for CHEMBL567076 has `site="not_linked"`. With only
the selected records that comparison stays `unresolved`.

The [kinetic replay](../devtools/qualify_sabio_rk.py) checked every
entry, participant and parameter index. Filtering Km by `Wildtype`
and `single_accession` selects 3497 alone. The mixed complex in 3499
has the same label. The other single-accession entry, 3500, is a
mutant. Human TIM kept 60 participant rows, including all 28 assigned
constants and the inhibitor with unresolved chemical identity. The
[projection rule](DECISIONS.md#filter-ligand-profiles-without-assigning-an-effect-to-a-site-2026-12-28)
keeps these observations separate from the direct assay groups.

## SABIO-RK participant identities

On 2026-12-28 UTC the [qualification script](../devtools/qualify_sabio_rk.py)
checked five SABIO-RK pages, six compound responses and four cited PubChem
records. Replaying the acquisition with sockets blocked reproduced the
six-compound selection snapshot. The [identity rule](DECISIONS.md#identify-chemical-participants-of-an-enzyme-experiment-2026-12-27)
checks one native key and four exact full standard InChI comparisons
with PubChem. The [user example](../docs/content/user/bioactivities.md#identify-the-participant-behind-a-kinetic-constant)
shows the two distinct opt-ins.

| Protein | Verified experiments | Participant occurrences | Assigned constants | Chemical identities |
| --- | ---: | ---: | --- | --- |
| P52270 | 3 | 6 | 3 Km | 2 of 2 |
| P60174 | 28 | 60 | 22 Km, 2 kcat/Km and 4 Ki | 5 of 6 |
| P00001 | 0 | 0 | None | No selection |

The [TcTIM study](https://pubmed.ncbi.nlm.nih.gov/12641463/) spans
three constructs. Their unassigned turnover rates remain on the
experiments. All four human TIM inhibitor constants from
[PMID 1128275](https://pubmed.ncbi.nlm.nih.gov/1128275/) retain their
participants. Compound 20046 lacks a native key and a PubChem compound
link. A separate ChEBI comparison resolved nine cited IDs to five
primaries. The [acid](https://www.ebi.ac.uk/chebi/CHEBI:18231) matches
the recorded InChI. Three charged forms differ and the
[ion class](https://www.ebi.ac.uk/chebi/CHEBI:22629) has no single structure.
This diagnostic comparison leaves the original Ki on the SABIO-RK record.
Assigning a charge state to the experimental species would need independent
support. Review [the source terms](SOURCE_ACCESS.md#sabio-rk-kinetic-laws)
before repeating this check. Only synthetic SABIO-RK cases ship in Git.

Combining the TcTIM replay with the [1SUX example](../examples/user_journeys/reported_sites.py)
gave 281 profiles, 493 ChEMBL and 17 BindingDB measurements and 13
inhibitor declarations. The two additional profiles retained all six
participant occurrences after reopening in KnowledgeStore. A direct
accession query reproduced those counts. The ordinary example still
works without selecting SABIO-RK.

The targeted Linux Python 3.14 checks passed 800 distinct offline cases
across 35 modules. Two initial registry checks saw an outdated generated
catalogue. Regeneration and the 229-case repeat passed. The schema,
fixture, governance, dependency, property census and shared data checks
passed. Card shape stays at 0.3.15.

## BRENDA compound identities

The [TcTIM walkthrough](../examples/user_journeys/reported_sites.py)
starts with BTS, CHEMBL1161789 and BindingDB 50597989. Adding
`brenda.compound:80996` to that Deck links its inhibitor role through
BRENDA structure 127532 and the full standard InChIKey
`XBNHRNFODJOFRU-UHFFFAOYSA-N`. See the [identity decision](DECISIONS.md#identify-a-brenda-role-through-its-stated-structure-2026-12-27)
and the [user example](../docs/content/user/bioactivities.md#read-one-profile-per-ligand).

The 1SUX reading with BRENDA now gives 279 profiles after selection,
down from 280. It keeps 493 ChEMBL and 17 BindingDB measurements and
all 13 inhibitor declarations. Both IC50 records for BTS cite PMID
35189560. The BRENDA enzyme and role share PMID 15321726. No IC50
transfers to that role. Both site definitions remain independent of
the effect. The profile still lacks a Kd, Ki and reviewed site effect.

On 2026-12-28 UTC the [online reader](../sabueso/tools/db/brenda.py)
and a separate GET produced byte-identical responses for all four
P52270 compounds. [The inventory](sources/fixture_delivery.json)
records their original hashes. Replaying the four lookups with sockets
blocked preserved the mappings and returned zero network attempts.
Compounds 107236, 1690 and 64951 returned 2, 18 and 2 structure links
respectively. Each set includes missing descriptors. All three remain
unresolved under [the native checks](../tests/tools/test_brenda_compounds_offline.py).

The Linux Python 3.14 selections passed 858 distinct offline cases
across 40 modules. This includes the [profile controls](../tests/core/test_ligand_profiles_offline.py)
for a direct accession, separate citations, changed support, conflicts
and reuse of a selected Deck. The walkthrough passed in a fresh process
after a running test had imported the earlier supplement signature.
The documentation built with warnings as errors. The inventory check
covered 212 repository inputs and the Git exclusions for 37 local-only
originals. All 20 shared data bundles passed verification. Card shape
remains 0.3.15.

## TcTIM ligand profiles

The [profile reader](../docs/content/user/bioactivities.md#read-one-profile-per-ligand)
implements the [identity and scope rule](DECISIONS.md#group-observations-by-supported-ligand-identity-2026-12-27).
The initial [offline example](../examples/user_journeys/reported_sites.py)
used a protein Card and three selected chemical records.
The PDBe-KB aggregate and RCSB instance J both report R71, F75 and
Y102. Two direct IC50 records and the BindingDB annotation relayed
by 1SUX stay separate. In the initial three-record selection, only
ChEMBL declares inhibition. No retained Kd, Ki or reviewed site
assignment accompanies BTS.

The [P52270 controls](../tests/core/test_ligand_profiles_offline.py)
with 1SUX and 1TCD give 276 profiles, 14 identified site observations,
493 ChEMBL and 17 BindingDB assays, nine explicit ChEMBL roles and one
Kd of 10.4 µM for CHEMBL567076. Adding BRENDA in the 1SUX walkthrough
gives four more inhibitor records. Compound 80996 keeps its own
identity until its [structure is requested](#brenda-compound-identities).
These counts describe records under a limited ligand Deck.
Two UniProt substrate labels have no compound identifier. Direct
1SUX lookup with selection 1, 0, 1, 9 reuses one entry response,
places contacts at groups 350 and 69/73 on the respective protein
copies and marks the ligand itself inapplicable as a protein.

The P52789 control retains eight ATP features with two labels under
one ChEBI record. The 2026-12-27 Linux Python 3.14 selections passed
809 distinct cases across 35 modules. The direct 1SUX check exposed
an incorrect test assumption about shared assertion IDs. It now
compares the values and revision and verifies each capture separately.
Strict HTML, formatting, lint, property census, schema, shape, fixture,
source registry, governance and dependency checks passed. Shared data
verification covered 20 bundles and 672 payload files.

## TcTIM entry measurements

[The new property](../docs/content/user/bioactivities.md#measurements-relayed-by-a-pdb-entry)
reads [RCSB inputs](SOURCE_ACCESS.md#rcsb-entry-measurements) under
[the component scope decision](DECISIONS.md#read-rcsb-measurements-at-entry-and-component-scope-2026-12-27).
The [two captures](../temp_data/NOTICE.md#rcsb-entry-measurements)
are both revision 1.4. A second live request for both entries on
2026-12-28 UTC produced one 45,323-byte response. A P52270 Card built
from that batch and the public UniProt fixture reproduced its values,
assertion IDs and coverage with sockets blocked during pinned replay.

1TCD returns null. 1SUX relays one BindingDB IC50 of 33,000 nM for
BTS with null symbol and 100 percent reference sequence identity.
The separate neighbor observations put BTS J next to Arg71 and Phe75
on chain A and Tyr102 on chain B. The [offline controls](../tests/core/test_deposited_measurements_offline.py)
keep 17 directly acquired BindingDB rows, no direct Kd or Ki and no
curated site effect. The independent [BindingDB notice](LICENSING_AND_COMPLIANCE.md)
now reflects the provider's current attribution text.

The 2026-12-27 Linux Python 3.14 checks covered 698 distinct offline
cases in 34 modules. The first runs exposed stale census ordering in a
test and an outdated generated fixture count. The affected tests passed
after updating both. The final focused selection passed 121 cases.
Full offline collection, strict HTML, schema, shape, registry, property
census, dependency and governance checks passed. Fixture verification
covered 208 repository inputs. Shared validation covered 20 bundles
with 672 payload files.

## SIGNOR activity regulators

The [two protein properties](../docs/content/user/bioactivities.md#who-regulates-the-activity-of-this-protein)
share an [explicit source request](SOURCE_ACCESS.md#signor-regulatory-relations).
The [AKT1 control](../tests/core/test_regulatory_relations_offline.py)
uses UniProt P31749 entry 275 and the original 456-row SIGNOR response
for 9606. The query protein is the regulator in 330 rows, the target
in 124 and both in two. Of 71 incoming statements explicitly about
activity, 45 match the requested taxon, 14 report another taxon,
eight have in-vitro context and four lack a taxon. The selected 30
increases and 15 decreases include 31 direct and 14 indirect statements.
Three rows specify a complex alongside the named regulator.
See the [selection rule](DECISIONS.md#select-explicit-activity-statements-on-the-regulated-side-2026-12-27).

P60174 retains one incoming quantity statement and two outgoing
relations. Its activity subset is empty. P52270 and both copies in
1TCD leave SIGNOR unqueried with the taxon restriction recorded.
The [native reader](../tests/tools/test_signor_offline.py) rejects
a zero-byte response and an injected empty declaration for another
request. The original SIGNOR responses were replayed locally. The
[UniProt control](../temp_data/NOTICE.md#uniprot-reference-for-signor-activity-statements)
was retrieved separately.

On 2026-12-27 the targeted Linux Python 3.14 runs passed 666 distinct
offline tests across 30 modules after correcting the field index
and the fixture notice. The final focused run passed 123 tests. Checks
covered saved catalogues, JSON and SQLite reopening, incremental requests,
pruning, refresh and replay with sockets blocked. Strict HTML and the
repository gates passed. The shared data check verified 20 bundles with
672 payload files. The fixture check verified 206 repository inputs.

## Reviewed site effects and exact records

The [record selectors](../docs/content/user/bioactivities.md#link-a-passage-to-a-measurement-or-change)
use the [reviewed site rule](DECISIONS.md#link-a-reviewed-site-claim-to-exact-source-records-2026-12-27).
The [TcTIM walkthrough](../examples/user_journeys/reported_sites.py)
reopened two IC50 records of 33 micromolar with PMID 35189560.
ChEMBL 24815542 and BindingDB 50597989 retain separate relationship
IDs. The primary paper of 1SUX is PMID 15321726. The retained records
supply no reviewed assignment of either measurement to BTS instance J.

All passages in the [link tests](../tests/core/test_site_effect_links_offline.py)
are synthetic. They exercise claim replay, independent rejection of a
changed input, the original human TIM feature at 105 outside the 1HTI
contacts and a joint selection with two alternative residues. The
[native control](../tests/core/test_ligand_site_placement_offline.py)
retains ligand copy 9 and contact groups 69 and 73 on chain A and
350 on chain B. Selecting protein copies 1, 0 and 1 returns one passage.

On 2026-12-27 the targeted Linux Python 3.14 runs covered 573 distinct
offline tests in 31 modules. The final focused run passed 120 cases.
The strict HTML build and repository checks passed. The public input
check verified 205 files. The separate full local input audit found
all 37 protected originals absent on this checkout. These inputs are
outside the selected tests.

## Reported sites across protein copies

The [site table](../docs/content/user/bioactivities.md#filter-the-site-table)
uses the [source definition rule](DECISIONS.md#keep-reported-site-definitions-on-their-original-axes-2026-12-27).
The [public controls](../tests/core/test_reported_sites_offline.py)
recover ten observations from the UniProt and PDBe-KB fixtures for 1TCD.
Selecting copies 1, 0 and 1 retains the same ten rows. The Card with
1SUX and InterPro adds eight deposited ligand instances and three
family annotations. UniProt H96 and E168 remain separate from the
InterPro definition that includes K14. Human hexokinase 2 retains
eight ATP features under the two labels of the same ChEBI record.

In the [native checks](../tests/core/test_ligand_site_placement_offline.py),
1SUX instance J of BTS is molecule 9. RCSB reports A:71, A:75 and
B:102 on the polymer sequence axis. These contacts map to groups 69
and 73 of molecule 0 and group 350 of molecule 1. Selecting group 69
retains that contact alone. Reading the 1SUX observation on 1TCD places
the canonical positions and leaves the contacts and ligand unassigned.

The [offline walkthrough](../examples/user_journeys/README.md#from-a-tctim-site-to-a-tested-ligand)
checks exact reopening. Both assay records report an IC50 of
33 micromolar. Of those assays, only ChEMBL states inhibition.
The link to BTS supplies no assignment of that measurement
to the observed residues. Synthetic ROAD and Q-BioLiP controls retain
the original chain, negative numbers and insertion codes. A failed
PDBe-KB lookup leaves the retained UniProt observations readable with
partial status.

On 2026-12-27 the Linux Python 3.14 editable run passed 430 offline
cases in 18 modules in 299 seconds. Three diagnostics exercised the
unavailable, incomplete and unanchored identity controls. An additional
15-case run included the walkthrough, outage and catalogue checks.
Strict HTML documentation and the local repository gates passed.

## Enzyme activity statements and experiments

The [activity reading](../docs/content/user/bioactivities.md#filter-enzyme-activity-records)
uses the [source scope rule](DECISIONS.md#preserve-the-scope-of-each-enzyme-activity-statement-2026-12-27).
The [offline tests](../tests/core/test_enzyme_activity_offline.py) recover
nine ChEMBL declarations and four BRENDA roles for TcTIM, including
repeated selections of 1TCD. The human TIM annotation at 105 retains both
the negative statement and the temperature dependence. Synthetic passages
about one deposited ligand keep independent locators and citations.

On 2026-12-27 the [SABIO-RK check](../devtools/qualify_sabio_rk.py) recorded
five pages for the three public controls and replayed them with sockets
blocked. The table reproduced each supported constant once, including
the four assigned inhibitor constants for human TIM. The
[specific activity comparison](#verified-catalytic-comparison-in-human-tim)
retained the original parameter pair and the publication locator.
Combining the three [TcTIM experiments](../docs/content/user/bioactivities.md#which-kinetic-parameters-were-measured-for-each-construct)
with the public fixtures gave 13 declarations and six constants.
The DataFrame retained all 19 source references. Selecting the three
turnover rates allowed unit conversion. A request to express the mixed
column as inverse seconds failed as intended.
Pruning SABIO-RK restored the original observations while preserving
the retrieval manifest. The temporary archive stays outside the fixtures
under the [source terms](SOURCE_ACCESS.md#sabio-rk-kinetic-laws).

On Linux with editable Python 3.14, 652 offline cases passed across
26 selected modules in 385 seconds. The run included eight diagnostics
from unavailable or incomplete source controls and unanchored records.
Strict HTML documentation, the property census and the schema, fixture,
source, dependency, shared data and governance checks passed.

## Mutation tables and the TcTIM ligand export

The [mutation table](../docs/content/user/bioactivities.md#filter-the-mutation-table)
applies the [feature rule](DECISIONS.md#keep-each-reported-mutation-intact-in-tables-2026-12-27)
to a captured Card, a protein query or the detailed answers from one read.
The [comparisons](../tests/core/test_site_mutations_offline.py) retain
16 human hexokinase 2 changes. Three descriptions mention activity. Two
of those features share binding positions, 209 and 657, each with two
ligands. The human TIM change at 105 retains its statement of no effect,
temperature dependence and references. The retained TcTIM entry states
no changes. Synthetic features on two TcTIM copies test the positional
checks independently of that result.

The [offline example](../examples/user_journeys/README.md#tctim-ligand-report)
previously displayed the group's site on a BindingDB measurement before
its tested form had independent chemical support. Both HTML and TSV now
follow each tested record. In the initial Deck, 17 forms covering 18
measurements remain unresolved. After supplementation, BindingDB 50597989
and CHEMBL1161789 each link to BTS. Only the ChEMBL measurement declares
inhibition. The other 270 tested records have no match among the compared
sites. The two exports retain the same 510 source measurements, five
site-only components and four independent BRENDA roles.

Both pages passed an offscreen Qt WebEngine 6.11.2 check of filtering,
search and expansion to the publication link. The saved data support a
chemical link to BTS. Assigning an assay result to a particular binding
site still requires an explicit source.

On 2026-12-27 the Linux Python 3.14 editable run passed 434 offline
tests in 21 selected modules, strict HTML documentation and the
repository checks. A separate offline query over TcTIM, human TIM and
human hexokinase 2 produced 24 features and four binding overlaps. Two
of the four descriptions mention activity. The DataFrame kept both
original references and the detailed answers retained the source text.

## Incremental ligand Decks

The [protein Card and public tool](../docs/content/user/bioactivities.md#enrich-an-existing-ligand-deck)
now acquire a scoped supplement under the [identity and history rule](DECISIONS.md#enrich-a-ligand-deck-by-exact-molecular-identity-2026-12-27).
The saved TcTIM example starts with one BTS Card. Asking for affinity
adds six Cards. Repeating the request keeps the same snapshot. The
[acquisition controls](../tests/core/test_ligand_enrichment_offline.py)
verify two successive additions of support to BTS, retention of the
mass disagreement, a failed request followed by a selective retry and
reopening in JSONL, SQLite and KnowledgeStore. Synthetic substitutions
of ChEMBL and CCD records fail before they can enter the Deck.

The [larger control](../tests/core/test_ligand_report_offline.py) starts
with 261 Cards. Sixteen BindingDB lookups support 15 existing molecules.
The first ChEMBL capture lacks CHEMBL5172018. Only that exact form
is requested from the second capture. The [1SUX control](../tests/core/test_ligand_site_placement_offline.py)
also acquires the 17 records in one supplement. Both paths keep 262
distinct molecular Cards, 272 tested records and 510 measurements.
Only two tested records link to a reported site in this comparison.

On 2026-12-27 the Linux Python 3.14 editable run passed 432 offline
tests in 21 selected modules, strict HTML documentation, schema,
property census, sources, dependency and shared data checks.
An independent replay outside the checkout reproduced the same Deck
from the direct call and a JSON plan. The comparison remains scoped
to captured responses. For another protein revision or a native
coordinate reading, review a new plan on its own Card before acquiring
records. Keep original runtime traces separately.

## Selective ligand Deck planning

The [preview](../docs/content/user/bioactivities.md#plan-a-ligand-deck-before-fetching-records)
uses the [chemical record rule](DECISIONS.md#plan-the-chemical-records-for-one-site-comparison-2026-12-27).
On the [TcTIM fixtures](../tests/core/test_ligand_report_offline.py)
the complete comparison starts with 256 ChEMBL forms, 16 BindingDB
monomers and six CCD components. Selecting affinity requires only
CHEMBL567076 and the six components. A Deck with BTS reduces the
request to six records. In both cases the 10.4 µM Kd has no linked
site among the comparable components. The protein reading remains
partial for other forms.

The default parent Deck with all structure ligands leaves 17 exact
forms pending. Selecting BindingDB 50597989 requests just that monomer
through UniChem and recovers the BTS link. The
[synthetic controls](../tests/core/test_reaction_ligand_links_offline.py)
keep unavailable sites, missing observations, conflicts, unsupported
references and parent-only matches separate. The [1SUX check](../tests/core/test_ligand_site_placement_offline.py)
retains both selected protein indices in one plan.

## Ligand measurements across protein copies

The [ligand table](../docs/content/user/bioactivities.md#filter-the-ligand-table)
reads one comparison on a Card, Deck, bound query or detailed getter result.
The [1SUX controls](../tests/core/test_ligand_site_placement_offline.py)
select molecules 1, 0 and 1. The [counting rule](DECISIONS.md#count-source-measurements-once-across-protein-copies-2026-12-27)
keeps 510 measurements on 272 tested records. Both BTS records retain
contact pairs `1:9; 0:9` and the same PubMed reference. Only the ChEMBL
row carries an explicit inhibitor action. Direct lookup verifies the
chemical form without a deposited contact when only aggregates are available.

The small Deck leaves 508 measurements with unresolved site comparisons.
With the complete chemical input, the same 508 have no link among
comparable sites. The 471 single-point readings include 185 undetermined
results. [Endpoint controls](../tests/core/test_ligand_effects_offline.py)
cover a measured zero and different protein pins. The
[range test](../tests/core/test_ranges_uncertainty_offline.py) checks
both limits on the constructed ChEMBL example.

## Ligand copies on protein queries

The [native controls](../tests/core/test_ligand_site_placement_offline.py)
join [assays and deposited copies](../docs/content/user/bioactivities.md#which-ligand-copy-in-my-model-matches-a-tested-compound)
on the original 1SUX revision 1.4 model. The complete P52270 comparison
returns 272 tested records with 471 inhibition readings, 38 IC50 and
one Kd. CHEMBL1161789 and BindingDB 50597989 both match molecule 9,
BTS J (author B 401). Both cite PMID 35189560 and report IC50 of 33 µM.
The other 270 have no linked site in the checked records. This includes
CHEMBL567076, which retains the Kd of 10.4 µM. Repeated display on A
and B leaves the measurement count unchanged per reading.

On the protein Card with 1SUX selected, J contacts groups 69 and 73
on molecule 0 and group 350 on molecule 1. SO4 instances C–G match
indices 2–6 on the A contact rows and H–I match 7–8 on B. Direct lookup
finds the tested BTS form using either the PDB ID or a supplied system
and original file. Its PDBe-KB aggregates have no instance placement.
The [two scopes](DECISIONS.md#locate-tested-forms-and-deposited-ligand-instances-separately-2026-12-26)
also keep a chemical match available when sites were never requested.

## Named ions and lipids

The [native source checks](../tests/core/test_named_compound_types_offline.py)
cover seven 1SUX sulfates and the MolSysMT POPC PSF. The Deck already
accepted explicit assignments, but direct and captured getters returned
`not_applicable`. Both now retain the caller's source and the original
molecule type. The family getter preserves selection order and repeats.

The [independent SO4 definition](DECISIONS.md#use-named-sources-for-native-ions-and-lipids-2026-12-26)
verifies copies 2–8 in 1SUX. The neutral projection from missing local
charges still disagrees. The SO4 selector stays partial because it
cannot compare the independent BTS copy at 9. A simultaneous BTS selector
keeps its original match. The two 4HHB phosphates at 5 and 8 lack O1–O4
and fail before CCD retrieval. Monatomic ions remain outside the
bonded-template check. The [lipid example](../docs/content/user/direct_properties.md#read-a-named-ion-or-lipid)
uses the public MolSysMT topology and an explicit POV assignment.

## Deposited ligand recognition

The [original deposit controls](../tests/core/test_deposited_copy_limits_offline.py)
exercise [4W55 and 1U19](../temp_data/NOTICE.md#deposited-ligand-limits)
through direct PDB input, a native system with its file, the captured
Deck and a reopened Deck supplied with the same file. A reopened Deck
alone cannot establish this correspondence. The tests keep the original
MolSysMT warning for covalent bonds across chains.

| Entry | Native indices and label asym IDs | Observation |
| --- | --- | --- |
| 4W55 1.6 | 1 B, 2 C | 3H0 has alternate sites A and B. EPE retains its own CCD identity. |
| 1U19 2.2 | 13 N, 24 Y | RET has external links covale4 and covale10. |
| 1U19 2.2 | 14 O, 15 P, 25 Z, 26 AA | PLM has external links covale5, covale6, covale11 and covale12. |
| 1U19 2.2 | 16 Q, 28 CA | PLM lacks O1 and O2 relative to its heavy-atom template. |

For PLM the selector explains the rejection at 14 while retaining the
earlier unrelated gap at 13. The [user example](../docs/content/user/sites_and_interfaces.md#why-did-a-particular-copy-stay-unassigned)
shows where to read both the original connection and the missing atoms.

The [per-copy decision](DECISIONS.md#explain-compound-recognition-on-each-native-copy-2026-12-26)
now covers native inventory, direct and captured getters and
`find_molecules`. In the 4HHB control, changing one charge leaves HEM
copies 4, 7 and 9 matched. With the original model, copy 6 retains
label G, the model digest and the changed field `formal_charge` even
when the caller also assigns HEM. The selection and its Recorda summary
distinguish this gap from a negative graph comparison. A native Deck
alone reports insufficient chemistry. An independent user assignment
without the model remains visible as such.

Simulated changes to the captured 4HHB and 6TIM tables cover alternate
locations, an external covalent connection and a missing heavy atom.
These controls test rejection and attribution to the affected copy.

On 2026-12-26 the [independent component controls](../tests/core/test_deposited_definitions_offline.py)
checked four HEM copies from 4HHB and one G3P from 6TIM. The RCSB GraphQL
request and both component files replayed from RetrievalArchive with
sockets blocked. Their CIF digests matched the independent files in
[fixture delivery](sources/fixture_delivery.json). The result describes
the CCD reference and leaves charge and stereo gaps visible on the copy.

| Component | Verified native indices | Scope |
| --- | --- | --- |
| 4HHB HEM | 4, 6, 7, 9 | E, G, H, J on A, B, C, D. Each has 43 heavy atoms, 50 internal bonds and one external metal connection. FE charge is unknown. Five atom and five bond aromatic flags differ between sources. |
| 6TIM G3P | 2 | Label C on author chain B, residue 300. Ten heavy atoms and nine bonds. Both sources declare R at C2. The native field is missing. |

A charge edit at index 6 left 4, 7 and 9 verified and the answer partial.
With a changed stereo declaration or descriptor the G3P match failed.
The [definition rule](DECISIONS.md#check-the-original-ccd-definition-for-individual-copies-2026-12-26)
also applies to direct and reopened reads. A resolved ligand definition
can retain the Deck's coordinate reference independently of UniProt.

On 2026-12-26 the [offline 1SUX controls](../tests/core/test_deposited_compounds_offline.py)
located BTS at molecule index 9. The original BinaryCIF declares entity 3,
instance J, author chain B and residue 401. All 17 heavy atoms and 18
internal bonds matched. The direct getter, a fresh Deck, a reopened Deck
with the original file and a separate CCD Card with its PDB entry Tile
returned `XBNHRNFODJOFRU-UHFFFAOYSA-N`. The native graph remains
insufficient on its own. The [selection example](../docs/content/user/sites_and_interfaces.md#which-copy-corresponds-to-a-deposited-ligand)
shows how to inspect the distinction.

The acceptance scope is the original single model and an intact component
without alternate sites. Repeated selectors share a coordinate fetch.
The Recorda summary retains both pins and the model hash. A missing
PubChem response leaves the CCD properties readable. Edited copies,
conflicting declarations, changed assertions and distinct matching pins
cannot silently produce a unique identification.

## Property discovery and incomplete answers

On 2026-12-26 the [public catalogue](../docs/content/user/decks.md#how-can-i-get-a-property)
covered 91 canonical names across four Card types and eight Tile kinds.
54 names support direct lookup. Every advertised enrichment option was
checked with a local plan. The generated reference uses the same public
descriptions as a caller.

The [TcTIM example](../docs/content/user/bioactivities.md#why-is-the-ligand-list-empty)
starts with two UniProt binding annotations and no identified ligand.
The three providers selected by the flag give 263 retained ligand groups.
The RCSB entry details and PubChem BioAssay rows remain unchecked.
The BindingDB-only control yields 17 IC50 measurements and zero Kd or Ki
records. These counts apply to the fixture scope and its identity links.

The [regressions](TESTS.md#property-discovery-and-request-coverage) also
cover two defects. A missing PDBe-KB interface query used to mark a ligand
answer partial. A successful ChEMBL target could hide another requested
target missing from replay. The detailed getter distinguishes these cases
without changing the stored coverage rows.

## December 26 audit follow-up

The review of [`c75be3c1`](https://git.uibcdf.org/MolI/sabueso/commit/c75be3c192bcb3e2682813fc16fe95f311549909)
found two failures beyond the selected passing cases. The
[offline controls](TESTS.md#december-audit-regressions) now exercise both.

- In a 1TCD Deck any explicit entity assignment suppressed all captured
  coordinate checks. Assigning only water lost both protein sequences.
  With an additional human TIM Card, a contradictory assignment could
  return P60174 as known on both copies. Each copy now checks the
  independent coordinate assignment and reports conflicts even when
  the requested Card is present. Matching assignments retain group indices.
- Saving protein literature failed for P52270 and P60174. The SDK202
  verifier expected 93 coverage rows for inputs that now produce 99.
  Recompute the complete retained catalogue from the captured Card
  before binding the literature result and its publication locations.
  The historical SDK202 predicates and the file format remain unchanged.
- The editable installation still labelled new derivations with build
  `19d9ce72`, 104 commits behind the audited checkout. The
  [attribution record](DECISIONS.md#distinguish-editable-source-from-the-installed-build-2026-12-26)
  can now carry both identities.

On Ixtlilton the 20 listed shared bundles (672 payload files) and 186
reviewed repository inputs verified. The 37 protected originals required
for [native qualification](sources/FIXTURE_DELIVERY.md#full-local-native-qualification)
were absent at the recorded paths. [#155](https://git.uibcdf.org/MolI/sabueso/issues/155)
tracks authorized recovery. Keep this qualification separate from the
public checks.

## Molecular View in Explorer

On 2026-12-24 the experimental panel and the standalone probe adopted
[`molsysviewer.viewer.View`](DECISIONS.md#one-view-per-molecular-session-2026-12-24).
The Linux development check used MolSysViewer `d7821ed7`, BindingMT
`de20049f`, MolSysMT `4c120436` and Qt WebEngine 6.11.2 offscreen.
The [shared receipts](README.md#shared-development-data) pin the source
files, provider revisions and input hashes.

Both original 3PTB files passed the [reopen check](TESTS.md#3ptb-reopening).
Closing removed the iframe. Reopening showed the same five rows and
`pose_1` at frame 0, position 4 for the reordered file and 1 for the
retained file. Enter opened the score inspector. Filtering hid both
hydrophobic segments while preserving their observations and all three
hydrogen bonds. Neither invalid H5BDM input displaced the open model.
The runs recorded no content security policy errors.

With 1TCD, the camera, viewport and reading survived three float/reset
cycles. A malformed gzip input left the original source readable.
The standalone backend also opened and closed an independent view
without losing the first binding. This check covered the backend only.
Manual desktop review and release qualification remain separate.

## Reopening protein coverage in disease associations

On 2026-12-24 two Explorer tests also failed on `a7f4d9fd`. The
P60174 walkthrough saved 99 coverage rows. Its SDK227 verifier expected
93, omitting the later BRENDA, Q-BioLiP, ROAD, SABIO-RK, ClinVar VCV
and Rhea entries. The reader now checks the [retained catalogue](TESTS.md#retained-disease-associations-and-deck-orientation)
against the captured inputs. The SDK227 files, saved results and source
assertions remain unchanged. Reopening requires no source requests.

## Binding sites on individual protein copies

On 2026-12-26 the [native controls](../tests/core/test_ligand_site_placement_offline.py)
checked the [site and contact queries](../docs/content/user/bioactivities.md#where-are-these-sites-in-my-system)
on the archived 1TCD and 1SUX originals. The P52270 reference positions
71, 75 and 102 map to 1TCD groups 67, 71 and 98 on A and 316, 320 and
347 on B. A fragment containing B groups 316–320 maps the first two
to local groups 0 and 4 and marks the last one outside the fragment.
The original measurements stay on their tested ligand records.

The 1SUX revision 1.4 capture reports BTS instance J contacts A71, A75
and B102. The native groups for those contacts are 69, 73 and 350.
The older source capture has no matching revision declaration.
Its sequence positions remain usable and its contacts stay unassigned.
1TCD receives no contacts from 1SUX. The
[copy check](DECISIONS.md#separate-sequence-positions-from-deposited-contacts-2026-12-26)
uses archived statements and never computes new contacts.

In the initial 1SUX check with `get_missing_bonds=False`, selecting
`pdb.ligand:BTS` found molecule 9 by component code. The independent
compound Card check returned `insufficient_chemical_state` on that native
graph. The [deposition check](#deposited-ligand-recognition) now supports
the copy separately when the original coordinates and CCD Card are available.

## Tested ligands and independent sites

On 2026-12-26 the [TcTIM control](../tests/core/test_ligand_report_offline.py)
checked the [per-record comparison](../docs/content/user/bioactivities.md#which-tested-ligands-have-a-reported-binding-site)
against 493 ChEMBL and 17 BindingDB measurements. With the parent and
all-component Deck, `missing_ligand_refs` identified the 17 outstanding
records [listed below](#tctim-tested-forms-and-conjugate-acids). With
the supplement the 256 ChEMBL forms and 16 BindingDB monomers could
all be compared with six site components. Two generic UniProt annotations
remained outside the identity comparison.

Two of the 272 rows link to BTS via the full standard InChIKey.
CHEMBL1161789 and BindingDB 50597989 both report an IC50 of 33 µM
and cite PMID 35189560. Retain both records without counting them as
independent experiments. The PDBe-KB site includes positions 71, 75
and 102. Selecting 1SUX adds RCSB contact instances. Neither observation
assigns the assay to those residues. The 270 other rows have no link
within this comparison.

## TcTIM tested forms and conjugate acids

The 2026-12-24 [offline comparison](../tests/core/test_reaction_ligand_links_offline.py)
revisited the [earlier control](#reaction-participants-and-ligand-observations).
The ligand Deck with `structure_ligands="all"` and the default parent
selection covered six CCD components and 255 of 256 tested ChEMBL
records. It included CHEMBL5221269, the parent of CHEMBL5172018.
It did not request the 16 BindingDB monomer records.
A source count alone could not establish tested-form coverage.

The [selective Deck](../docs/content/user/bioactivities.md#build-cards-for-selected-ligands)
adds CHEMBL5172018 and the 16 requested BindingDB records from the
[ChEMBL 37 supplement](../temp_data/NOTICE.md#tctim-comparison-with-conjugate-acids-and-tested-forms)
and retained UniChem responses. Each of the 278 identifiers now has
one supported key. They represent 262 distinct standard InChIKeys.
BindingDB 50597989 and BTS share a key. BindingDB 50597994 and
CHEMBL5172018 differ. The 510 measurement rows retain their own scope.

ChEBI explicitly identifies [29052](https://www.ebi.ac.uk/chebi/CHEBI:29052)
and [16108](https://www.ebi.ac.uk/chebi/CHEBI:16108) as conjugate acids
of 59776 and 57642 respectively. Neither pair matched the measured
forms or CCD components, even on a diagnostic comparison of the
[initial InChIKey block](https://www.inchi-trust.org/technical-faq/).
The latter check never establishes identity. UniProt's two generic
substrate annotations at positions 12 and 14 remain unassigned to a
particular compound. Kinetic experiments, additional deposits and the
literature fall outside this comparison.

## Reaction participants and ligand observations

On 2026-12-16 the [offline controls](../tests/core/test_reaction_ligand_links_offline.py)
linked ATP in RHEA:17989 to the two UniProt features on O75716 at
26–34 and 49 through CHEBI:30616. Two other Rhea records were outside
the retained fixtures. The result stayed partial.

For P52270 the captured inventory held eight site records and 510
direct measurements. Reconstructing the activities from the original
assertions verified 493 ChEMBL and 17 BindingDB rows. The ligand Deck
held 261 Cards from 256 ChEMBL and six CCD requests. Adding both
ChEBI participants of RHEA:18585 supplied no exact match to those sites
or tested forms. Both UniProt binding features said “substrate”.
This outcome describes the available captures only.

Synthetic links exercise positive PDBe-KB, ROAD, Q-BioLiP, literature,
ChEMBL and BindingDB cases, independently pinned molecular support,
conflicts, damaged records, pruning and repeated copies. The constructed
assays carry no claim about TcTIM. A ChEBI-only Card now returns the
source's full key via `get(inchikey=True)`, fixing the missing value
that prevented its use in a literature engagement.

## Reaction participants on protein Cards

On 2026-12-16 [offline controls](../tests/core/test_reaction_participants_offline.py)
reproduced the two P52270 memberships with one Rhea read. The
[local getter](../docs/content/user/bioactivities.md#which-compounds-participate-in-the-reactions-of-this-protein),
direct lookup, Card construction, incremental enrichment, refresh and
archive replay agreed. The 1TCD selection `[1, 0, 1]` returned the same
two participants for each requested copy with one Rhea read. Pruning
restored the base Card pin. P60174
retained separate references for the master and both directions.
A simulated interruption on its other reaction left six supported
rows. A retry requested only the missing ID. The empty retry response
was synthetic. The Rhea inputs used here came from the captures below.

## Direct Rhea and ChEBI lookup

On 2026-12-16 the [reaction reader](SOURCE_ACCESS.md#rhea-reactions)
received eight Rhea 2026_04 records and two ChEBI responses. All
eight projections, assertion IDs and source hashes reproduced from the
retrieval archive with sockets blocked. The [public controls](../tests/tools/test_rhea_offline.py)
use the [original responses](../temp_data/NOTICE.md#rhea-reactions-and-chebi-participant-records)
for 18585–18588, 10136, 10192 and 17989. A separate lookup verified
22741 as left-to-right. The participant order on 18585 is the reverse
of the ChEBI list in the UniProt P52270 fixture. 10136 contains two
glyoxylates. 10192 retains separate In and Out occurrences of CHEBI:16189.
The generic polypeptides in 17989 have no small-molecule reference.

The two [explicit participant Cards](../docs/content/user/bioactivities.md#open-a-participant-card-on-demand)
opened as CHEBI:59776 and CHEBI:57642 with their stated standard
InChIKeys. Each saved Card reopened at its exact pin. Rebuilding
from the same responses reproduced the content apart from the
recording versus replay mode in `quality.retrievals`. That difference
changes the snapshot ID. The protein Card stayed unchanged.

## UniProt reaction references

The [catalytic activity getter](../docs/content/user/bioactivities.md#which-compounds-does-uniprot-reference-for-a-reaction)
preserves all three cross-references on the P52270 fixture and both
physiological directions of the first P60174 reaction. In P52789,
`RHEA:22740` carries three literature references. Its left-to-right
`RHEA:22741` entry cites only two of them. The [offline tests](../tests/core/test_uniprot_catalytic_references_offline.py)
check the native UniProt comment, separate ECO qualifiers, component
identifiers, repeated and competing identifiers, getters and reopening
of current and frozen protein Cards.

## Verified catalytic comparison in human TIM

The [SABIO-RK qualification](../devtools/qualify_sabio_rk.py) checks
two original P60174 assertions against the reviewed specific activity
column of [Orosz et al., Table 1](https://doi.org/10.1182/blood.V98.10.3106).
See the [user example](../docs/content/user/bioactivities.md#example-with-human-triosephosphate-isomerase)
and the [capture commands](#tctim-ligands-and-activity). On 2026-12-15
the live capture and disconnected replay gave the same five page digests.
The 28 human experiments initially gave `no_explicit_pair`. A local copy
with a located literature claim for parameter 0 of entries 26956 and 26957
reopened with the two original quantities, the claim and three citations.
The authors distinguish recombinant Phe240Leu TPI from hemolysates.
Keep the microtubule incubation footnote separate from specific activity.
This comparison retains the construct description and the paper's numbering.

The optional [ClinVar reading](SOURCE_ACCESS.md#versioned-clinvar-alleles)
linked F240L to UniProt P60174 F241L, VAR_007541, on the same control.
On 2026-12-15 the live UniProt and ClinVar Card and its disconnected
replay returned the same feature, sequence version 4 and five citations.
The VCV000012470.2 EFetch response had XML SHA-256
`94169d3077e4077029f2429d488901392d5d0363221bcd51da7f2d2c6ddf0e7b`.
The [NCBI record](https://www.ncbi.nlm.nih.gov/clinvar/RCV000013287/)
flags the conflicting P60174:p.Phe278Leu expression. The XML still
contains it. The [regression tests](../tests/core/test_variant_references_offline.py)
check the original allele, distinct numbering systems and two observations
in SCV000033534.4. The linked comparison reopened with eight citations.
Removing this enrichment restored the earlier kinetic Card's pin.

## Protein changes and reported sites

[Site mutations](../docs/content/user/bioactivities.md#which-reported-changes-overlap-a-site)
retain every change. In the [offline controls](../tests/core/test_site_mutations_offline.py)
two of 16 P52789 changes share positions with two ligand annotations
each. Two of eight P60174 variants overlap PDBe-KB observations. P52270
has no stated change in its UniProt capture. Synthetic coordinate probes
exercise the ligand Deck, independent assay and site support, native copy
selection and rejection of uncertain positions. They supply no biological
claim about P52270.

## Molecular enrichment and Deck selection

[Small molecules and Decks](../docs/content/user/resolving.md#enrich-a-small-molecule)
extend explicit requests to ChEBI, PubChem and ChEMBL records. The
[offline controls](../tests/core/test_molecule_enrichment_offline.py)
exercise independent occurrences, changed anchors, failed reads,
refresh and projection back to the initial pin. On proteins NCBI
Taxonomy and Reactome can also be requested independently.

## Ligand selection and catalytic comparisons

[Selected ligands](../docs/content/user/bioactivities.md#build-cards-for-selected-ligands)
use exact protein records before acquisition. [Kinetic pairs](../docs/content/user/bioactivities.md#compare-two-source-linked-catalytic-measurements)
are available through the local property census. The
[synthetic tests](../tests/core/test_catalytic_comparisons_offline.py)
complement the [original human TIM comparison](#verified-catalytic-comparison-in-human-tim).
See the [coverage check](pending_proposals/ligand_source_review.md#december-15-coverage-check)
for the separate OpenPLBind v2 reception.

Current working-state checkpoint is **2026-12-15**. Start from `main` in
Forgejo with `MolI_dev@3.14` and the [shared development data](README.md#shared-development-data).
See [ONBOARDING](ONBOARDING.md) for project context and the November
[workstation handoff](WORKSTATION_HANDOFF_20261106.md) for recovery history.
Use [current priorities](CONTINUATION_PLAN_20261104.md#current-priorities)
to resume and the [development review](ISSUE_TRACKING.md#development-review)
to distinguish completed work from pending decisions.

## Reopen the public Explorer controls

[The shared review launcher](pending_proposals/interactive_researcher_review_0160.md#resume-linux-participant-receiving)
verifies the seven service inputs. The [worker check](pending_proposals/interactive_2d_component_0160.md#development-acceptance-on-2026-12-15)
includes the exact BTS and PGA revisions with CCD formula mass.
[Independent structural review](https://git.uibcdf.org/MolI/sabueso/issues/128)
and [researcher navigation](https://git.uibcdf.org/MolI/sabueso/issues/153)
remain open.

## PPI3D contact numbering

The [1TCD comparison](pending_proposals/protcid.md#ppi3d-numbering-control)
reproduced an axis discrepancy at all 280 contact endpoints. The local
control preserves the three original inputs and performs no assignment.
The separate ProtCID group requests timed out without returning a table.

## Foldseek interface search

[Forgejo #183](https://git.uibcdf.org/MolI/sabueso/issues/183) has a
[verified catalogue and replay](sources/NATIVE_ACCESS_REFERENCE.md#foldseek-interface-search).
The [local reader](sources/DEVELOPMENT_API.md#foldseek-interface-search)
uses supplied web JSON. Verification against an authorized original result
is open. No search jobs or molecular inputs were sent. ProtCID recurrence
remains separate under [#10](https://git.uibcdf.org/MolI/sabueso/issues/10).

## Incremental UniProt protein Cards

[The user example](../docs/content/user/resolving.md#enrich-and-prune-a-protein-card)
starts with a minimal Card and adds only the requested optional knowledge.
[Offline controls](../tests/core/test_card_enrichment_offline.py) cover
source sharing, retrieval replay, storage and local projection. The TcTIM
fixture retains two UniProt site observations, eight with PDBe-KB and
sixteen with 1SUX as well. These counts are specific to the captured inputs.
Other Card types and sources outside the documented set remain outside
the incremental API.

## ClinVar coverage and saved comparisons

For [Forgejo #180](https://git.uibcdf.org/MolI/sabueso/issues/180),
[90b75397](https://git.uibcdf.org/MolI/sabueso/commit/90b753971e4a21c4a13da4ff31f62c6254097e7c)
preserves limits on the selected variants. The
[offline control](../tests/core/test_clinvar_offline.py) for P60174 reads
21 of 249 variants. The new capture is partial and cites all 21 original
assertions. A conflict still takes precedence. An earlier pin lacking a
selected cut keeps its original interpretation. Saving the coverage and
a comparison against the earlier representation also exposed a catalogue
gap. The verifier now supports the original catalogue and the extended
one with BRENDA, ROAD, Q-BioLiP and SABIO-RK. Both views reopened with
the original decisions and without a live lookup. The later ClinVar VCV
catalogue adds a separate coverage row. Earlier readings keep their
original row count. Refresh requires an explicit override if the VCV
accessions and versions are missing.

A separate [gnomAD control](../tests/core/test_gnomad_offline.py) for
P60174 reproduced the same gap with `gnomad={"limit": 5}`. The selected
list retains five of 15 protein changes, its GRCh38 scope and partial
coverage. The complete control retains all 15. The other gnomAD fields
remain unqueried.

## WormBase ParaSite translations

[Forgejo #179](https://git.uibcdf.org/MolI/sabueso/issues/179) adds
[explicit family queries and protein reads](../docs/content/user/sequence_candidates.md#find-translations-by-family-in-wormbase-parasite).
On 2026-12-15 UTC the four WBPS19 projects returned four Pfam rows
and twenty InterPro rows. Both searches gave the same four distinct
supplied Card pins in online acquisition and disconnected replay.
Both Wuchereria projects kept their own translations (247 and 481
residues). All four original FASTA headers agreed with the BioMart
gene identifiers. No canonical identity was assigned.

The [shared internal capture](README.md#shared-development-data) contains
eight responses and a replay example. Check its manifest before use.
See [source checks and limits](pending_proposals/wormbase_parasite.md).

## Exact archive sequences without a listed accession

For [#178](https://git.uibcdf.org/MolI/sabueso/issues/178), the
[UniParc controls](../tests/tools/test_sequence_candidates_offline.py)
ran against 2026_04 on 2026-12-15 UTC and replayed with networking blocked.
Both returned one exact archive sequence. UPI002E8FD3CF retained common
taxon 100269, omitted the UniProtKB list and required zero entry checks.
UPI001D5D8D4B had a listed reference and verified A0A8T0DDY8 under taxon
34504. The [public API](../docs/content/user/sequence_candidates.md)
leaves selection to the caller. See also the separate
[WormBase ParaSite control](pending_proposals/wormbase_parasite.md).

## Explicit Europe PMC abstracts

On 2026-12-16 the [abstract lookup](../docs/content/user/literature_and_curation.md#read-an-abstract-from-europe-pmc)
followed the BTS instance of 1SUX on the P52270 Card to
[PubMed 15321726](https://pubmed.ncbi.nlm.nih.gov/15321726/).
Europe PMC service 6.9 returned one article with DOI
`10.1016/j.jmb.2004.06.056`. Its abstract contained 1,626 Unicode
characters with UTF-8 SHA-256
`799648fafe4128fcc6d1bbda7c509cb71a2079bde135c9c6764850fb1d4efd56`.
The response supplied no article licence. Keep the text out of fixtures.

A disconnected replay preserved the text and Card pin. The
[synthetic controls](../tests/core/test_article_abstract_offline.py)
check identifiers, missing text, incomplete pages and the reuse of
the same core response for bibliography. [Automated interpretation](DECISIONS.md#separate-publication-access-from-interpretation-2026-12-16)
is deferred.

## Deposited sites and primary publications

On 2026-12-15 the [site effects getter](../docs/content/user/bioactivities.md#which-paper-reports-an-effect-at-a-deposited-site)
returned 21 ligand instances for P52270 after explicit RCSB acquisition.
1SUX supplied eight and 2OMA thirteen. Both polymer instance neighbor
fields in 1TCD were retained as null. Coverage includes the 1TCD
SourceAssertion even though that entry contributes no site row.

For [1SUX](https://www.rcsb.org/structure/1SUX), BTS label asym J
carried [PubMed 15321726](https://pubmed.ncbi.nlm.nih.gov/15321726/)
and positions 71, 75 and 102. An explicit Europe PMC lookup returned
one record with the same PMID and DOI. No human curation was added.
KnowledgeStore reopened the exact Card and answer. Replay with sockets
blocked preserved the original retrieval IDs, values, coverage and all
six source bindings at the reconstructed revision. The bibliography
also replayed unchanged.

A separate synthetic curation on the fixture
`SA_RCSB PDB_1SUX_1d87250deb41c43a` remained unresolved on the new
`SA_RCSB PDB_1SUX_09bc3b7bb2098aa4`, even with matching positions
and publication. These IDs identify different retained source records.
They do not establish a change in the scientific finding. The
[offline checks](../tests/core/test_site_effects_offline.py) also cover
unrelated papers, missing inputs, an explicit null effect, different
instances, altered claims and preservation across a matched rebuild.

## TcTIM ligands and activity

On 2026-12-15 the [ligand effects check](../devtools/qualify_ligand_effects.py)
verified 13 inhibitor declarations and 23 source bindings for P52270.
The [public example](../docs/content/user/bioactivities.md#what-was-measured-for-a-reported-inhibitor-or-activator)
links activity 24815542 (IC50 of 33 µM, assay CHEMBL5138431,
[publication](https://pubmed.ncbi.nlm.nih.gov/35189560/)) to the tested
form CHEMBL1161789. PDBe-KB reports positions 71, 75 and 102 for BTS.
The [offline control](../tests/core/test_ligand_effects_offline.py) adds
a separate [1SUX](https://www.rcsb.org/structure/1SUX) contact observation
and verifies that BindingDB measurements stay outside the assay.

To repeat, use a new directory for the public responses and snapshots.
The second command blocks socket connections.

```bash
python devtools/qualify_ligand_effects.py --record "$work/tctim"
python devtools/qualify_ligand_effects.py "$work/tctim"
```

Reopening the protein and ligand Cards in KnowledgeStore reproduced
the exact answer. The protein and ligand requests read ChEMBL status
at different times. Use `archive.replaying(of=stored)` for the protein
to select its original responses. Unscoped replay can select the later
status response. The script checks the retrieval IDs, ligand revisions,
values, coverage and every citation. The reconstructed protein revision
records replay mode, so its pin changes even with the same source records.
Use KnowledgeStore when an exact Card revision is required.

On 2026-12-15 the [site getter](../docs/content/user/bioactivities.md#read-binding-sites-by-source)
returned 44 source observations for P52270 in a combined offline read.
The UniProt and PDBe-KB fixtures gave two annotations and six aggregates.
The 1SUX deposit added eight ligand instances. The [shared originals](README.md#shared-development-data)
added one ROAD record and 27 Q-BioLiP rows. ROAD reported three residues
for BTS and Q-BioLiP two. These are observations under different source
definitions. Preserve both lists. With ChEMBL, BindingDB and UniChem
fixtures the entire answer, including citations, reopened identically
from SQLite with networking blocked.

On 2026-12-15 the [direct protein getter](../docs/content/user/direct_properties.md#ask-for-reported-effects-by-accession)
returned nine inhibitor declarations from ChEMBL and four from BRENDA for
P52270. Neither source stated an activator in these results. Count
original declarations separately from distinct compounds. A first BRENDA
read exceeded the 30 second timeout. The following call succeeded and
blocked-network replay preserved values, citations and status. Replaying
the incomplete capture retained the nine ChEMBL declarations with partial
coverage. SABIO-RK was outside the scope of both calls.

```python
import sabueso as sab
from sabueso.tools.db.brenda import OnlineBrendaClient

answers = sab.get(
    "P52270",
    inhibitors=True,
    activators=True,
    output="both",
    brenda_client=OnlineBrendaClient(timeout=120),
)
```

The [functional report](../docs/content/user/bioactivities.md#what-effects-are-reported-for-changes-and-ligands)
retains the tested form and site for BTS, including the action in
CHEMBL5138431. It preserves both roles for the BRENDA control with
an unnamed compound. P60174 variant 105 retains all clauses and their
common support. P52789 has one regulatory statement with its PubMed ID.
The internal SABIO-RK control on 2026-12-15 linked nine parameters to
participants in P52270 and 45 in P60174. Three and 21 respectively
lacked a species key. The four P60174 inhibitor roles each led to one
Ki in the same experiment. Acquisition and blocked-network replay
agreed. The test uses the qualification commands below.

On 2026-12-15 the [SABIO-RK client](SOURCE_ACCESS.md#sabio-rk-kinetic-laws)
read five original JSON pages. P52270 returned three entries from
[PMID 12641463](https://pubmed.ncbi.nlm.nih.gov/12641463/). Entry
3497 is a homodimer. Entry 3499 has the wild-type label together with
components P52270 and P04789. Entry 3500 describes multiple changes in
one construct. Preserve the three contexts when reading Km and kcat.
Both 1TCD protein copies returned the same inventory on disconnected
replay. P60174 returned 28 entries over three pages. P00001 returned
a valid empty result. The P52270 page matched the [previous digest](pending_proposals/ligand_source_review.md#recheck-identifiers).

Use the [qualification script](../devtools/qualify_sabio_rk.py)
under the [HITS terms](https://sabiork.h-its.org/ui/terms) for internal
non-commercial research. The first command requires a new path, records
the five responses and verifies replay with network access blocked.
The second uses an existing archive. Keep any retained capture within
its authorized scope. Only invented examples are distributed for tests.

```bash
python devtools/qualify_sabio_rk.py --record "$archive"
python devtools/qualify_sabio_rk.py "$archive"
```

The two runs yielded identical response hashes and entry counts.
The [public example](../docs/content/user/bioactivities.md#which-kinetic-parameters-were-measured-for-each-construct)
also ran against live UniProt and SABIO-RK. Exact replay using the
Card's archive manifest preserved the source assertion IDs. The same
report reopened from SQLite. Attribution of an effect to one substitution
remains open.

The [Q-BioLiP reader](../docs/content/user/bioactivities.md#which-assembly-sites-does-q-biolip-report)
returned 32 records for P52270 on 2026-12-14 in Mexico City. A live
search and disconnected archive replay yielded identical source mappings.
The public `sab.get_card("P52270", q_biolip=True)` example used live
UniProt and Q-BioLiP. Replay preserved the sites, the 27 supporting
assertion IDs and all ligand groups.
Five records describe assemblies without a reported interaction. The
27 interactions comprise 17 SO4, three HEX, three PEG, two GOL, one BTS
and one PGE. Only HEX in 1CI1 and BTS in 1SUX carry the provider's
positive relevance flag. A direct query on both 1TCD protein copies
returned the same accession inventory. The 1TCD entry alone reports
zero interactions.

Run the [offline controls](../devtools/qualify_q_biolip.py) using the
[shared inputs](README.md#shared-development-data) from the checkout root.

```bash
d="$SABUESO_DATA_ROOT/validation/q-biolip-2026-12-14"
(cd "$d" && sha256sum -c SHA256SUMS)
python devtools/qualify_q_biolip.py "$d"
```

Compare stdout with `qualification.json`. The P60174 partial warning
accounts for 11 of 99 interactions that name multiple accessions.
The Card retains 88. The other controls include 1B5C (empty), 1BRS
(protein only), 1AAY (DNA), 1HHO (four heme copies), 5ZFX (one
assembly with two magnesium records and one with no interaction)
and 4KQR (VPP in two assemblies). In 4KQR assembly 2, the VPP
locator is B601, the provider list starts at B:S279 and its PDB list
starts at A:S294. The reader preserves that discrepancy for review.

The [ROAD reader](../docs/content/user/bioactivities.md#which-ligand-instances-and-residues-does-road-report)
validated all 27,164 native site rows. Exact P52270 selected data index
2390, `1SUX_B401BTS`, online and on archive replay. Both 1TCD protein
copies returned the same declaration for 1SUX. A Card with BRENDA,
PDBe-KB, 1SUX and ROAD reopened with the same report from SQLite.

Run the [offline comparison](../devtools/compare_1sux_sites.py) from
the checkout root with the [shared data](README.md#shared-development-data).

```bash
python devtools/compare_1sux_sites.py "$SABUESO_DATA_ROOT/validation/road-1sux-2026-12-14"
```

The output matches `comparison.json` byte for byte. PDBe bm8 and ROAD
include A71, A75 and B102. Q-BioLiP BS06 includes A71 and B102.
The PDB locator in the Q-BioLiP query response connects its export to
BTS B401. The CSV alone lacks this locator. The control preserves
separate waters and the seven sulfate observations. It verifies PDB
labels only. Assembly equivalence remains unknown.

The [ligand source review](pending_proposals/ligand_source_review.md)
checked BindingDB online against the frozen 17 rows and compared the
13 PubChem assay depositors with ChEMBL. It records the exact ROAD entry
for BTS in 1SUX, alternate site definitions, four accession-linked BRENDA
inhibitor records and three distinct SABIO-RK construct contexts.

The [BRENDA reader](../docs/content/user/bioactivities.md#which-inhibitors-or-activators-does-brenda-report)
returned the same four inhibitor records and source IDs for P52270 online
and on disconnected replay. The [controls](../tests/tools/test_brenda_modulators_offline.py)
include activation, an unresolved label shared by both effects, an empty
result, and a cut. The native graph links inhibitor 1690 to many papers.
Only reference 749118 also links to enzyme 294748. Keep that intersection
separate from assay-specific citations and chemical identity links.

The [shared bundle](README.md#shared-development-data) at
`validation/tctim-brenda-2026-12-14` in the shared data root contains the updated
HTML, `tctim_modulators.tsv` and an independent UniProt/BRENDA archive.
The assay and site TSV still matches the earlier file byte for byte.
Chrome opened the four roles and retained one Kd match in 262 entries.

The [report](../docs/content/user/bioactivities.md) and
[offline export](../examples/user_journeys/tctim_ligands.py) use P52270.
On 2026-12-14 in Mexico City, the online read and disconnected replay
of ChEMBL 37, UniProt, PDBe-KB, RCSB, CCD and InterPro 111.0 returned
493 activity rows, including 185 undetermined results. Six structural
components had sites, nine tested forms had an explicit inhibitor action,
20 had IC50 values or bounds and one had Kd. The [1SUX](https://www.rcsb.org/structure/1SUX)
contact linked BTS to CHEMBL1161789 through the supported CCD identity.

The [offline controls](../tests/core/test_ligand_report_offline.py)
include InterPro 110.0 and 17 additional BindingDB records. The 262 rows
are forms or source records. Of these, 257 have assay records and six have
structural sites, with BTS in both. There are 21 entries with IC50.
BindingDB 50597994 links to CHEMBL5221269, the parent of tested
CHEMBL5172018. Preserve both even though the reported values and publication
agree. The mixed input exposed 16 BindingDB identifiers being sent to
ChEMBL by `ligand_deck`. The client now receives only ChEMBL identifiers.

The [shared data](README.md#shared-development-data) path
`validation/tctim-ligands-2026-12-14` in the shared data root contains the offline
HTML and TSV plus a separate online RetrievalArchive and replay instructions.
The SHA-256 of `SHA256SUMS` is
`f22b3fed90ebe07ec63d957423e4189e3703c7f5fa1d9fd010b5dbf15993d3f5`.
Ten filter and search checks passed in Qt WebEngine 6.11.2 offscreen.

## Interfaces from captured assemblies

The [interface Tile](../docs/content/user/sites_and_interfaces.md#keep-one-interface-as-a-tile)
opens one numbered report on a PDBePISA-enabled assembly. It retains the
RCSB declaration, original PISA summary, selected assertion and exact parent
reference. The [offline tests](../tests/core/test_pisa_interface_offline.py)
exercise the public 1TCD capture, detached storage and Explorer navigation,
plus synthetic checks of multiple reports, zero interfaces, incomplete
columns and substituted sources. The positive-burial filter selects
40 of 248 rows on A and 37 of 249 on B. This result describes PISA 2.0
on the retained assembly. No overlap with a second provider or biological
classification is inferred.

The [work order](CONTINUATION_PLAN_20261104.md#interface-work-and-the-return-to-recognition)
tracks provider comparisons separately from the native recognition work.

## PDBePISA assembly identifiers on 5ZFX

For [Forgejo #176](https://git.uibcdf.org/MolI/sabueso/issues/176) the
[PISA-lite API](https://www.ebi.ac.uk/pdbe/news/improved-macromolecular-interactions-data-pisa-lite)
returned the following results on 2026-12-14 in Mexico City.

| RCSB 5ZFX revision 1.1 | Outer ID | Inner ID | Composition | Interface 1 | Area |
| --- | --- | --- | --- | --- | --- |
| [Assembly 1](https://www.ebi.ac.uk/pdbe/api/pisa/assembly/5zfx/1) | 1 | 1 | `AB[MG](2)` | A/B | 1612.98 Å² |
| [Assembly 2](https://www.ebi.ac.uk/pdbe/api/pisa/assembly/5zfx/2) | 2 | 1 | `CD` | C/D | 1646.17 Å² |

The grouped [first](https://www.ebi.ac.uk/pdbe/api/pisa/interfaces/5zfx/1)
and [second](https://www.ebi.ac.uk/pdbe/api/pisa/interfaces/5zfx/2) responses
matched each individual interface in full after JSON decoding. All shared
summary fields agreed, including `mmsize` against `macromolecular_size`.
The grouped response bytes had SHA-256
`fb4247ada0d2e02c06b304554dccf882eff61dbc6f72f42ad34661d0612a2bbb`
and `4fbb436817ad1be81d015674b6ae09b8e671a8da402ca5b6116e6175474ceb49`.
Only the standalone captures and RCSB entry are required for replay.
The public `sab.get_tile("pdb_id:5ZFX")` call and both
`entry.assembly(number, pisa=True).interface(1)` selections also ran
against the live services. Replaying that recording through
`RetrievalArchive` with socket connections blocked reproduced both
interface pins exactly. Fresh independent retrievals have their own
timestamps and pins.

The three 1TPD summaries also repeated inner ID 1. The monomer in
[1TPD/2](https://www.ebi.ac.uk/pdbe/api/pisa/assembly/1tpd/2) remains
readable on its own and falls outside the [dimer check](../docs/content/user/sites_and_interfaces.md#read-the-two-pdbepisa-assembly-identifiers).
The [regression tests](../tests/core/test_pisa_assembly_scope_offline.py)
cover both 5ZFX captures, exchanged reports, incorrect copies, altered
operations and resealed assembly and detached interface Tiles.

## EPPIC and PDBePISA on 1TCD

The [offline comparison](../docs/content/user/sites_and_interfaces.md#look-for-eppic-candidates-for-a-pisa-interface)
received four [precomputed EPPIC responses](https://eppic.rcsb.org/downloads)
on 2026-12-14. The entry names EPPIC 3.5.7, build
`f574c68352a763d07c98f39f7b08d2768a6c6397`, with UniProt 2026_04.
It reports a release date of 2024-05-22. The calculation's input coordinate
revision remains unverified. The [shared control](README.md#shared-development-data)
keeps response bytes outside Git and distribution artifacts.

| Retained result | PDBePISA | EPPIC |
| --- | --- | --- |
| Scope | PDB assembly 1, interface 1 | Interface 1 of 9, cluster 1 in EPPIC assembly 2, excluding the unit cell |
| Native partner order | A, B | B, A |
| Reported area | 1482.22 Å² | 1485.17 Å² rounded |
| All rows in native partner order | 248, 249 | 249, 248 |
| Rows with strictly positive reported burial | 40, 37 | 37, 40 |

Of nine EPPIC rows, five have another pair of partners. Three more
use A and B with a nonidentity operator. The remaining candidate has
the EPPIC call `bio`. Its method calls, order and area remain independent
of PISA. Equal counts establish no residue-level agreement. The PISA
input is the public 1TCD Tile from the [interface tests](../tests/core/test_pisa_interface_offline.py).

Verify the shared manifest against the [registered digest](README.md#shared-development-data)
and run `sha256sum -c SHA256SUMS` in its directory. Replay from the checkout
with the following calls.

```python
from pathlib import Path

import sabueso as sab
from devtools.verify_shared_data import shared_data_root
from sabueso.mappings import eppic as mapping
from sabueso.tools.db import eppic, pdbe_pisa, rcsb

client = eppic.FixtureEPPICClient(
    shared_data_root() / "sources/eppic-1tcd-2026-12-14", retrieved_at="2026-12-14"
)
entry = sab.get_tile(
    "1TCD",
    rcsb_client=rcsb.FixtureRCSBClient(Path("temp_data/rcsb_structural_context")),
)
assembly = entry.assembly("1", pisa=True, pisa_client=pdbe_pisa.FixturePDBePISAClient())
bundle = eppic.get_annotations("1TCD", client=client)
result = assembly.interface(1).eppic_candidates(bundle)
(hit,) = result["candidates"]
assert hit["pisa_sides"] == [1, 0] and len(result["excluded"]) == 8
assert [a["assembly_id"] for a in hit["cluster_assemblies"]] == [2]
residues = eppic.get_interface_residues("1TCD", hit["interface_id"], client=client)
assert residues["record"]["interfaces"] == bundle["record"]["interfaces"]
assert len(mapping.map_interface_residues(residues)) == 497
for side, counts in [(False, (249, 37)), (True, (248, 40))]:
    rows = [row for row in residues["record"]["residues"] if row["side"] is side]
    assert (len(rows), sum(row["bsa"] > 0 for row in rows)) == counts
```

The [ProtCID assessment](pending_proposals/protcid.md) remains open in
the [source coverage plan](https://git.uibcdf.org/MolI/sabueso/issues/10).
The TIM metadata requests returned HTTP 522. No cluster count is available.

## Residue correspondence and active sites

On 2026-12-14 the [1TCD comparison](../docs/content/user/sites_and_interfaces.md#compare-burial-by-residue-on-the-canonical-sequence)
paired 248 A and 249 B occurrences on UniProt P52270 sequence version 1.
The [cluster record](https://eppic-rest.rcsb.org/rest/api/v3/job/sequences/1tcd)
names A as representative. Its missing PDB number for serial 1 leaves
the independently verified Ser3 on B intact. The two proteins share
the label 1–249 to reference 3–251 declaration. PISA and EPPIC agree
on the positive burial positions in this control. There are 40 on A
and 37 on B. Positions 12, 14 and 96 appear in both sets. Position
168 has zero reported burial on each copy.

After the [candidate replay](#eppic-and-pdbepisa-on-1tcd), verify the
separate sequences manifest in [shared data](README.md#shared-development-data).

```python
sequences = eppic.get_sequences(
    "1TCD",
    client=eppic.FixtureEPPICClient(
        shared_data_root() / "sources/eppic-sequences-1tcd-2026-12-14",
        retrieved_at="2026-12-14",
    ),
)
card = sab.create_protein_card("P52270", data_dir=Path("temp_data"))
comparison = assembly.interface(1).compare_eppic_residues(
    bundle, residues, sequences, pdb_entry=entry, protein_card=card
)
assert comparison["status"] == "complete"
assert [len(c["matched"]) for c in comparison["chains"]] == [248, 249]
assert [c["positive_burial"]["both"] for c in comparison["chains"]] == [40, 37]
```

The live public reading and a network-blocked RetrievalArchive replay
agreed. The first attempt received 40,252 of 52,181 PDBePISA bytes.
The two interface clients now surface premature EOF as a ConnectorError.
The shared transport excludes incomplete responses from the archive.
The current 1HTI control read nine interfaces, three assembly records and
496 surface rows under EPPIC 3.5.7 and UniProt 2026_04. These responses
differ from the historical local-only 1HTI inputs.

The [site and activity plan](pending_proposals/protein_sites_and_activity.md)
tracks explicit functional consequences beyond the available site getters.

## Recognition across native getters

The 2026-12-26 [recognition controls](../tests/core/test_native_recognition_offline.py)
cover direct reads, native Deck construction, captured getters and
`find_molecules`. They verify both copies of 1TCD with P52270 and the
same CCD rule for a complete BTS input. The original 1SUX label selects
index 9, while the graph alone leaves that copy unresolved. In a
caffeine, ethanol, caffeine input both the Card and CID selectors find
`[0, 2]`. Removing a bond order on the first copy gives a partial result
with index 2 verified and index 0 unresolved.

An incompatible assignment used to reach the wrong provider. A CCD-only
Card selected by InChIKey could also accept a different complete graph.
Both now fail before a value can be returned. A synthetic control covers
agreeing and conflicting PubChem and CCD descriptors for one anchor.
The [selection checks](../tests/core/test_find_molecules_offline.py)
also cover all three PDB prefixes with a stable stored reference.

[Whole-molecule lookup](../docs/content/user/sites_and_interfaces.md#find-whole-molecules-on-the-loaded-system)
from [PR #181](https://git.uibcdf.org/MolI/sabueso/pulls/181) passed the
[17 offline checks](../tests/core/test_find_molecules_offline.py).
An additional disconnected reading of the 1SUX BinaryCIF with the
P52270 Card and `pdb.ligand:BTS` returned indices 0, 1 and 9.
The protein selector used Card verification. The BTS selector used
a single-group code. In the separate functional report, the ligand
Deck linked the deposited code to ChEMBL and BindingDB records.
The supported site and assay are described [above](#tctim-ligands-and-activity).
See [#182](https://git.uibcdf.org/MolI/sabueso/issues/182) for consumer adoption.

The [offline controls](../tests/core/test_native_recognition_offline.py)
exercise both recognition objectives in the [getter review](https://git.uibcdf.org/MolI/sabueso/issues/23).
Native caffeine returns CID 2519 in order `[0, 1, 0]` from the direct getter,
one Card and a reopened Deck. The same binding selects the 103 original
BigSolDB rows for each copy. An explicit BTS assignment in 1SUX cites the
same CCD link across all three paths. Distinct Card pins stay ambiguous.
An explicit conflicting CID leaves the native inventory local and retains
the rejected candidate for inspection. Reassigning two molecules to the
same entity keeps empty entity slots and checks each copy separately.
The [MolSysMT membership fix](https://git.uibcdf.org/MolI/molsysmt/commit/7525d6a1308d5139831ba9a82f4d3e7310a734fc)
was received on `9412a2ec9`. For three caffeine molecules with membership
`[0, 0, 2]`, the entity column is `["2519", None, "2519"]` and the native
molecule column has three CIDs. The empty entity has no chain or molecule.

The 1TCD controls cover a primary UniProt assignment and a contradictory
coordinate reference. All routes preserve the original native indices.
The [decision](DECISIONS.md#recognize-native-copies-at-the-available-source-coverage-2026-12-14)
distinguishes the evidence available to each getter. No additional
database is queried when matching an existing capture.

## Direct properties and native annotation placement

The [direct getter](../docs/content/user/direct_properties.md) accepts 66
distinct properties, including 41 protein and 26 small-molecule flags.
Both families support `name`. The protein route uses UniProt records.
Exact RefSeq accessions and supplied FASTA sequences remain scoped to their
own Cards. The chemical route checks the PubChem representation once and
consults BigSolDB only for solubility. Solvent and temperature filter the
original measurements and the source-derived concentrations separately.
The [small-molecule Card census](../docs/content/user/decks.md#inspect-a-small-molecule)
and the direct getter cover the same 26 properties. The
[linked record reader](SOURCE_ACCESS.md#linked-chemical-records) checks
UniChem and only the requested ChEMBL or ChEBI records. The
[offline controls](../tests/core/test_direct_chemical_links_offline.py)
use public vincristine captures and local HTTP responses. They cover
repeated native selections, source-specific citations, conflicting
identifiers, missing role scope and replay gaps. The controls include
a simulated lookup for the normalized SMILES and an explicit native
assignment. They do not qualify live service availability.

For the [getter review](https://git.uibcdf.org/MolI/sabueso/issues/23),
the direct and captured routes reuse the chain verification from
[#174](https://git.uibcdf.org/MolI/sabueso/issues/174) for exact UniProt
references. [Native placements](../docs/content/user/decks.md#reading-native-positions)
distinguish explicit deletion, absent observations and unmapped ranges.
The original file supplied to a reopened Deck must match the native
coordinates. The check runs locally and independent sequence matches retain
candidate status. No Card schema or stored Deck format changed.

The [archive follow-up](https://git.uibcdf.org/MolI/sabueso/issues/20)
covers the optional [Deck coordinate reference](SOURCE_ACCESS.md#pdb-model-transport-for-native-queries).
The previous download via MolSysMT could attempt network access during
replay. Sabueso now applies its archive, offline policy and response limit
before MolSysMT reads the original. A disconnected replay of the public
5ZG4 records returned `coordinate_reference_not_archived` for the missing
model. Supplying the original BinaryCIF file verified all four copies,
including the declared deletion at 157–159. The original 5ZG4 file is
separate from the tracked 1TCD tests.

## Constructs by chain and assembly occurrence

For [#177](https://git.uibcdf.org/MolI/sabueso/issues/177), the tracked
[1MO0](https://www.rcsb.org/structure/1MO0) revision 1.4 and
[Q10657](https://www.uniprot.org/uniprotkb/Q10657/entry) sequence version 2
give one declared reference interval, 2–247. Its 246 letters have SHA-256
`18a1799f002f2f1fad34261786b293fb3a0363fd051793e9a5ac60e73f5290a0`.
Both chains align construct positions 22–267. Tags 1–21 and terminal
insertions 268–275 retain their reported types. The [BinaryCIF controls](../tests/core/test_construct_comparison_offline.py)
give these zero-based MolSys group indices in the original system.

| Copy | Observed reference | Binding sites 10, 12 | Active sites 94, 164 |
| --- | --- | --- | --- |
| A | 2–247 | 17, 19 | 101, 171 |
| B | 3–247 | 264, 266 | 348, 418 |

The complete-reference control 5ZFX retains 244, 248, 243 and 243
mapped groups on A through D. [Fixture delivery](sources/fixture_delivery.json)
records both original file hashes, headers, entries and UniProt inputs.

For [#174](https://git.uibcdf.org/MolI/sabueso/issues/174) and
[#175](https://git.uibcdf.org/MolI/sabueso/issues/175),
[`Card.compare_constructs`](SOURCE_ACCESS.md#deposited-construct-correspondence)
checks a supplied PDB entry locally. The original PDB declarations remain
on their native axes. No identity transfer or assembly selection occurs.
The [offline regressions](../tests/core/test_construct_comparison_offline.py)
cover the native 1TCD groups, altered coordinates, 3QST generation, 3KRS
reopening and the unresolved 1MSS length difference. In 1MSS the stated
six deletions leave one position unexplained in the 243-to-250 span.

On 2026-12-14 UTC, Linux checks in `MolI_dev@3.14` also replayed public
entry records without network access. MolSysMT `31874772` read the
original 3KRS and 5ZG4 BinaryCIF files. The additional public entry
checks are separate from the tracked fixtures. The directed Linux
selection passed 587 cases, including the 27 construct regressions.
Two warnings came from the unavailable UniRef control. The strict
HTML build and Card shape check passed.

| Entry | Result |
| --- | --- |
| 5ZG4 1.1 | Four chains and two assemblies. Construct 21–176 and 177–269 map to 1–156 and 160–252. Positions 157–159 are declared deletions. The single GraphQL span differs. The original model verified 245, 243, 241 and 242 groups on A through D. |
| 5ZFX, 5ZG5, 5ZGA 1.1 | Each chain has four, six and five supported substitutions respectively. Only 5ZGA among these controls has the same deletion range. |
| 3KRS 1.3 | Both chains map 22–271 onto the complete versioned RefSeq axis. Each has 249 observed reference positions and lacks coordinates for position 1. All 18 occurrences remain visible, including two sodium and twelve UNX instances. |
| 4FF7 1.3, 1NEY 1.4 | An independent RefSeq control verified both 4FF7 chains with one declared substitution each. A different declared taxon prevents assignment of either 1NEY chain. |

Praxis confirmed receipt of [713c129a](https://git.uibcdf.org/MolI/sabueso/commit/713c129a8e21ff7e6c0847df6ab089238b9004c7)
in both issues on December 14. The consumer reported 208 passing
tests, seven disconnected comparisons and 41 unchanged decisions.
Sabueso verified the receipt digest and all 136 file checksums.
The consumer used local changes on top of `34f6c23`. That commit alone
does not identify the tested consumer. [Praxis #23](https://git.uibcdf.org/MolI/praxis/issues/23)
tracks downstream work. Both Sabueso issues are closed.

## Independent reference histories

For [Forgejo #14](https://git.uibcdf.org/MolI/sabueso/issues/14),
[`compare_reference`](SOURCE_ACCESS.md#comparing-both-ends-of-a-reference)
now reads both sources on request. On 2026-12-14 UTC the default clients
made five requests for P52270 and 3Q37 across September 1–2, 2026.
UniProt entries 119 and 120 differ in their chain ranges. PDB revision
1.3 ends the audit on September 13, 2023, so the PDB comparison remains
unknown. The three versioned files matched the [fixtures](../temp_data/NOTICE.md)
byte for byte. A disconnected replay reproduced both reports exactly.

The directed Linux selection passed 742 cases with two expected UniRef
warnings. A further same-day control retained the selection of UniProt
version 115 despite its missing file. All 23 [paired checks](../tests/tools/test_reference_history_offline.py)
passed, including a current 1TCD Deck and sequence with archives blocked.
The strict HTML build passed.

## Comparing PDB reference segments

For [Forgejo #14](https://git.uibcdf.org/MolI/sabueso/issues/14),
`rcsb.compare_annotation` now compares
[deposited reference segments](SOURCE_ACCESS.md#comparing-pdb-reference-segments)
across two calendar days. On 2026-12-14 UTC, the public client recorded
seven requests for the first and last cases below. Both reports replayed
exactly with transport blocked. The 4HHB 1.2 and 2.0 files matched the
[original gzip fixtures](../temp_data/NOTICE.md). A separate capture of
all advertised 4HHB versions supplied the other checks.

| Entry and reference | Revisions | Result |
| --- | --- | --- |
| 4HHB P69905 | 1.2 to 2.0 | Across June 16–17, 2020, chains A and C retain entity positions 1–141. Database positions change from 1–141 to 2–142. |
| 4HHB P68871 | 1.2 to 2.0 | Chains B and D retain entity positions 1–146. Database positions change from 1–146 to 2–147. |
| 4HHB P69905 | 2.0 to 3.0 and 2.0 to 4.3 | Equal reference segments despite different revisions. |
| 1TCD P52270 | 1.3 to 1.4 | Unknown. The request for 1.3 returned 404. The 1.4 header still supplies both chains. |

The [offline example](../examples/user_journeys/pdb_history.py) uses
the 2.0 audit directly. [Regression tests](../tests/tools/test_rcsb_history_offline.py)
also preserve both P52270 reference rows and all eight linked segments
of 3Q37 independently of P04789. The directed Linux selection passed
720 tests in `MolI_dev@3.14` with the two expected UniRef warnings.
The strict HTML build and Card shape checks passed.

## Comparing UniProtKB annotations

On 2026-12-14 UTC, [Forgejo #14](https://git.uibcdf.org/MolI/sabueso/issues/14)
added [comparison by release day](SOURCE_ACCESS.md#comparing-unisave-annotations).
For P52270 on September 1 and 2, 2026, the online client acquired one
UniSave index and versions 119 and 120. All three responses matched
the [frozen originals](../temp_data/NOTICE.md) byte for byte. The 3Q37
comparison replayed exactly with transport blocked. Reusing that capture
also verified 1TCD and the sequence without additional requests.

| Compared annotation | Result |
| --- | --- |
| 3Q37 chains | Changed on line 62. Both original DR lines survive. |
| 1TCD chains | Unchanged on line 59, `A/B=3-251`. |
| Canonical sequence | Same 251 residues, sequence version 1 in both entries. |

The [offline example](../examples/user_journeys/uniprot_history.py)
and [tests](../tests/tools/test_uniprot_history_offline.py) include
missing and conflicting statements, unavailable files, replay gaps,
shared revisions and cutoffs outside the recorded history. The directed
Linux selection passed 619 tests in `MolI_dev@3.14`, including PDB date
selection, stored properties, argument contracts, acquisition and archive
checks. Two expected warnings came from the unavailable UniRef control.
The strict HTML documentation build passed. PDB coordinate changes
remain outside the comparison.

## UniProtKB entries by release date

For [Forgejo #14](https://git.uibcdf.org/MolI/sabueso/issues/14),
the [TcTIM example](../examples/user_journeys/uniprot_history.py)
now selects the exact UniSave record by day. On 2026-12-14 UTC, the
public service returned 121 consecutive versions for P52270. The index
and the two selected files matched the [frozen originals](../temp_data/NOTICE.md).
The four requests replayed with transport blocked, preserving both
retrieval times for the index and the full selection results.

| Requested day | Entry version | First release day | Sequence version | Coverage |
| --- | --- | --- | --- | --- |
| 2026-09-01 | 119 | 2026-06-10 | 1 | `between_revisions` |
| 2026-09-02 | 120 | 2026-09-02 | 1 | `on_revision_date` |

The public P60174 and P00938 indexes were also checked separately.
They ended at versions 213 and 52 respectively. A query for 2026-12-14
gave `last_recorded` for each. The last reported release for P00938 was
2003-12-15. See [scope and limits](SOURCE_ACCESS.md#uniprotkb-entry-by-release-date).

## PDB revisions by release date

[Forgejo #14](https://git.uibcdf.org/MolI/sabueso/issues/14) now has
[a calendar-day query](SOURCE_ACCESS.md#pdb-revision-by-date).
On 2026-12-12 UTC, `rcsb.get_entry_as_of("1TCD", "2024-01-01")`
selected 1.3 (2023-08-09), followed by 1.4 (2024-05-22). The file
returned 404. The report retained the selection with `entry=None`.
For 4HHB on 2015-01-01, 1.2 (2011-07-13) preceded 2.0 (2020-06-17).
Its verified header matched the [original 1.2 fixture](../temp_data/NOTICE.md).

Replay of all six requests with network access blocked reproduced the
two reports, including the missing file. Additional selection checks
covered 1TCD on both release days and 4HHB immediately before and on
the 2.0 release day. The [offline checks](../tests/tools/test_rcsb_history_offline.py)
also cover conflicting histories and the limits of older captures.

## Exact PDB revisions

Under [Forgejo #14](https://git.uibcdf.org/MolI/sabueso/issues/14),
`rcsb.get_entry_versions` reads the advertised PDBML header versions
and `rcsb.get_entry_version` verifies the requested file independently.
On 2026-12-12 UTC the RCSB mirror returned the following results.

| PDB entry | Verified versioned headers | Additional check |
| --- | --- | --- |
| [1TCD](https://files-versioned.rcsb.org/pdb_versioned/data/entries/tc/pdb_00001tcd/) | 1.4 | Five audit rows. Direct retrieval of 1.3 returned HTTP 404. |
| [3Q37](https://files-versioned.rcsb.org/pdb_versioned/data/entries/q3/pdb_00003q37/) | 1.3 | The final model revision is dated 2023-09-13. The [offline comparison](../examples/user_journeys/pdb_history.py) keeps the two 2026 UniProt annotations separate. |
| [4HHB](https://files-versioned.rcsb.org/pdb_versioned/data/entries/hh/pdb_00004hhb/) | 1.2, 2.0, 3.0, 4.3 | The 1.2 header ends on 2011-07-13. The 4.3 gzip differs from the stored current-service fixture, with identical expanded XML. |

The public client recorded all ten requests. Replay with transport
blocked gave the same three listings, six headers, retrieval times,
hashes and 404 outcome with zero network attempts.
[Scope and limits](SOURCE_ACCESS.md#exact-pdb-revisions) cover header
metadata only. Use the [original files](../temp_data/NOTICE.md) for
the 3Q37 and earlier 4HHB checks.

## Supplied protein records

The [offline FASTA builder](../docs/content/user/resolving.md#a-protein-card-from-a-supplied-fasta-record)
for [Forgejo #173](https://git.uibcdf.org/MolI/sabueso/issues/173) adds
`supplied_sequence` to the protein property census. Preserve the separate
subject namespace and unknown canonical sequence. The
[synthetic checks](../tests/core/test_supplied_fasta_offline.py) exercise
selection, raw and normalized digests, altered support, independent labels,
JSON and SQLite reopening and absence of source calls. Consumer acceptance
of a particular reference remains with the receiving workflow.

## Exact historical UniProt entries

For [Forgejo #14](https://git.uibcdf.org/MolI/sabueso/issues/14), the
[UniSave example](../examples/user_journeys/uniprot_history.py) uses
the UniProt assertion on the second frozen TcTIM Card to retrieve entry
version 120. Version 119 is a separate explicit control. Both state
sequence version 1. The UniProt chain ranges for 3Q37 differ at line 62.
This observation concerns UniProt annotation alone.

On 2026-12-12 UTC the public client recorded both responses and matched
the [two original files](../temp_data/NOTICE.md) byte for byte. Offline
replay restored both SHA-256 values, timestamps and statements with
zero network attempts. The endpoint served both with release `2026_04`.
The records carry entry dates 2026-06-10 and 2026-09-02 respectively.
See [verification and limits](SOURCE_ACCESS.md#exact-uniprotkb-entry-versions).

## Stored property history

Under [Forgejo #14](https://git.uibcdf.org/MolI/sabueso/issues/14),
`store.compare_property(card.id, "canonical_sequence")` compares the
last two local saves. The [offline example](../examples/user_journeys/property_history.py)
reopens the original UniProt statements from frozen P52270 Cards
0.3.0 and 0.3.9. Both give the same 251 residues and sequence version 1.
Only the second captures entry version 120. For `biological_assemblies`,
coverage progresses from `not_queried` to `partial`. Six PDB entries
including 1TCD have support and 1CI1 remains unqueried. The value
comparison therefore stays unknown.

The [regressions](../tests/core/test_property_history_offline.py) cover
local cutoffs, exact pins, repeated snapshots, a concurrent save, integrity,
unknowns, quantities, alternatives and retrieval-only differences.
With networking blocked, 205 additional comparisons covered every
registered getter across consecutive frozen Cards for each protein
(15 snapshots in schema order) and a PubChem 3717450 self-comparison.
The [rule](DECISIONS.md#compare-a-captured-property-across-local-revisions-2026-12-11)
uses the current getters on captured data. Historical provider access
is a separate explicit operation as described above.

## Measurement grouping and saved activity questions

[Forgejo #129](https://git.uibcdf.org/MolI/sabueso/issues/129) now uses
`measurement_identity@2` with target scope @2 for new queries.
The [six-case record](pending_proposals/measurement_correspondence_review_20261104.md#review-record)
separates both decisions and reports distinct groups and per-item counts.
Direct classes stayed fixed on all four public controls. With indirect
records included, four copy-only summaries changed from `weak` to
`inconclusive`. In the other two cases only the original votes.

At `f971a552`, reopening a file containing both grouping rules could
display the correct root and then answer the same question under @1.
The reader now inherits both policies from the verified root for that
subject and adapter. The regression saves all four combinations, checks
the catalog, human and machine requests, and forbids current science on
reopening. A separate run used eight files produced by `f971a552`, four per
subject type. With network and native activity calls blocked, all eight
restored the same request and payload digest on the repeated question.
The on-disk schemas and original verifiers are unchanged.

A separate process using `f971a552` built the four public fixture Cards,
16 direct and wider answers across both grouping rules, and full @17
packets. With networking blocked, the new code restored each exact Card
pin and matched all 16 canonical answer digests. Explicit @1 reproduced
the former default and the new default reproduced explicit @2. Every
@17 and @18 packet was verified by pin in the same KnowledgeStore per
input. Different mappings remained incomparable. Original protein
comparison @3 and molecule target @2 reports from that revision reopened
unchanged. New reports use @4 and @3 respectively.

Targeted Linux checks passed for activity and ligand rules (541), packet
and mapping behavior (130), both live activity exploration modules (112),
the prepared workspace and integration selection (138), earlier saved
readers (9), isolated copied test modules (2) and public example journeys
(30). The three user guide examples ran offline on all four public Cards.
These selections overlap. Offline collection found 11,021 tests. The
complete suite was not run for this change.
No hosted, installed-package or independent experimental validation is
claimed.

## Direct activity selection

[Forgejo #129](https://git.uibcdf.org/MolI/sabueso/issues/129) adopted
[target scope @2](pending_bugs/bioactivity_target_scope.md) for new
queries and packet mapping @17. The six reviewed copies remain individually
inspectable. This first step retained grouping @1. The separate adoption
above supersedes that grouping default.

Four public fixture Cards built with `9996533a` were read under both grouping
rules. Across all eight comparisons, explicit @1 reproduced the previous
default and the new default reproduced the previous explicit @2. Full @16
and @17 packets round-tripped through KnowledgeStore. These were fresh
controls on the same inputs, separate from the November producer files.
Independently, the original `ca9e0f3` implementation produced eight
pre-policy views on the four fixture combinations. With each original
whole-Card pin supplied to `Card.from_dict`, explicit @1 matched all eight
canonical result digests. The three-source P60174 Card needs its original
pin for the earlier quantity seal.

Linux offline checks passed for the native rules and ligand views (515),
packet and mapping selection (130), two live exploration modules (112),
historical bioactivity readers (9), isolated receiving and saved defaults
(97), and the integration selection including the prepared Deck workspace
(138). The selections overlap. The full offline suite was collected only
(11,008 tests). The [standalone regression](../tests/core/test_bioactivity_target_scope_offline.py)
also covers saving both policies in one session and reopening each root
without current activity calls.

## Annotation dependencies

[Forgejo #172](https://git.uibcdf.org/MolI/sabueso/issues/172) adds the
[source support reading](../docs/content/user/sites_and_interfaces.md#which-statements-share-a-source-or-a-rule).
Two independent Card captures reproduced the shared automatic rule key,
the original Card references and the unchanged oligomer explanations in
strict replay. JSON reopening with each expected pin preserved the new
report offline. The [tests](../tests/core/test_annotation_support_offline.py)
use synthetic declarations and public fixtures for mixed support, missing
qualifiers, shared publications, competing claims and molecule scope.

## Development audit

The [2026-12-11 audit](GLOBAL_AUDIT_20261211.md) describes `355c6068`.
The follow-up restored collection by selecting PubChem examples by their
original outcome. The packet regression now checks both refusal of a stale
glossary and a coherent change of the source record. All 102 selected tests
passed, including the Explorer loopback check on a socket-enabled host.
[Archive verification](SOURCE_ACCESS.md) now covers metadata, request
binding, response integrity and ordered retry. The 179 selected archive,
transport and provider cases passed. Two existing consumer captures
still reopened with exact original pins.

The [direct property census](../docs/content/user/direct_properties.md)
and `sab.get` shared nine flags at that checkpoint. Both knowledge comparison
rules require Cards of the same declared molecular type in either order.
Only two protein Cards can take a residue map. The
[offline walkthrough](../examples/user_journeys/direct_to_deck.py) follows
two 1TCD occurrences to one protein Card, the entry Tile and a saved Deck.
The comparison, property, support and activity selection passed 373 tests.
Offline collection found 11,002 tests. These checks cover selected modules,
with the full suite only collected.

When replaying an existing capture, check the imported path and installed
version from both the checkout and a different working directory. A stale
generated `sabueso.egg-info` in this checkout shadowed the editable
installation metadata. Removing that obsolete copy restored the original
Card pins without changing saved data. Record the Git revision separately
from the version assigned at installation.

## Native knowledge comparisons

[Forgejo #127](https://git.uibcdf.org/MolI/sabueso/issues/127) now defaults
new comparisons to `card_knowledge_diff@2`. The
[migration guide](../docs/content/user/concepts.md#comparing-two-cards)
covers explicit legacy calls and the result shape. The six targeted offline
modules passed 163 tests. Four original SDK243 cases (typed zero, competing
matches, caller map and quantity units) and the Explorer Deck comparison
passed separately. The [0.17.0 workspace](evidence/knowledge_comparison_default_review_20261205.json)
reopened at the same third occurrence with both pins and the original result
digest intact while Card construction, comparison and HTTP were blocked.

## Repository files and template search

[Forgejo #170](https://git.uibcdf.org/MolI/sabueso/issues/170) and
[#171](https://git.uibcdf.org/MolI/sabueso/issues/171) have independent
[provider operations](SOURCE_ACCESS.md#existing-models-and-sequence-search).
Offline reception of the original public P60174 occurrence 29 and
A0A8R1TZW0 occurrence 0 reproduced both reported file hashes and their
pinned replay. E0SA87 had an empty array. Coordinate handling belongs to
[MolSysMT #735](https://git.uibcdf.org/MolI/molsysmt/issues/735).
Synthetic search pages exercise the protocol independently of original
PDB GraphQL and header records. For 1TPD entity 1 the three assemblies
retain two, one and two copies. No live search or scientific selection
is claimed. [Praxis #18](https://git.uibcdf.org/MolI/praxis/issues/18)
owns downstream review. Both provider issues closed after independent
consumer replay on `679e38f6` with the same boundary on synthetic search.

## Legacy Card integrity

On 2026-12-11 [Forgejo #131](https://git.uibcdf.org/MolI/sabueso/issues/131)
was reproduced on `1bec6bc1` with synthetic changes to the public P52270
0.3.9 Card, keeping the 1SUX relationship. The
[regression cases](../tests/core/test_legacy_card_integrity_offline.py)
retain the complete pre-change reference strings.

| Control | Before | Current reader |
| --- | --- | --- |
| Conflict resolution edited from 3 to 4 angstroms | The original seal did not cover the edit. Raw loading accepted it. The pin changed from `9d0cf0e4` to `ada813b9`. | Raw input with the historical gap requires an independent original pin. The edited input fails against that pin. A fresh seal covers both alternatives. |
| Numeric component identifier `17` | A glossary entry appeared as `pdb.ligand:17`. Dropping that entry during replay would change `98d361ad` to `a0fb0d9a`. | Verified replay preserves the original serialized entry. Live lookup excludes the inferred record. A changed or migrated revision uses the typed projection. |
| Original 0.3.0 Card without `entities` | Serializing the reopened Card added the derived glossary and changed its pin. | The unchanged snapshot keeps the field absent. Live lookup remains available. |

All 15 public frozen forms and pins survived. No published fixture was
edited. The [reader contract](SCHEMA.md#historical-card-integrity)
also covers explicit migration, original saved reading and what a
trusted pin can verify. On Linux Python 3.14, 587 targeted cases passed.
These covered 539 cases with resource and unraisable warnings treated
as errors, 13 additional migration cases, the mixed historical column
control, 24 saved Deck cases and 10 Explorer and package-data checks.
The unit guard now examines complete calls, including explicit nested
conversions. Its former line scan had flagged an angstrom request split
across lines in `deposited_alternates.py`. The shape remains at 2,161
paths. Complete-suite and installed-platform receipts retain their prior scope.

## Structural references for exact RefSeq Cards

On 2026-12-11 the Linux editable checkout in `MolI_dev@3.14` received
two live controls through [the public lookup](SOURCE_ACCESS.md#refseq-structural-references).
For each, reopening the input Card from storage and replaying the
lookup with the network blocked reproduced its Card pin, provider
statements and retrieval record references.

| RefSeq | MMDB | UniProtKB and AlphaFold DB |
| --- | --- | --- |
| `XP_628120.1` | 78490 points to 3KRS | Zero exact matches in UniProtKB 2026_04. Model inventory remains unknown. The withdrawn accession in the separately supplied entry stays historical. |
| `NP_010335.1` | Eight PDB references | A single pointer to P00942 led to AF-P00942-F1 v6 and AF-0000000066251772 v1. |

The captured `NP_000356.1` search has three alternatives. The lookup
keeps all three without choosing a preferred accession. The 333 targeted
offline checks passed with resource and unraisable warnings treated as
errors, including 32 [reference cases](../tests/core/test_refseq_structures_offline.py).
Two enrichment warnings came from the existing unavailable UniRef fixture
test. These checks cover source metadata and replay. No coordinate or
assembly policy changed.

## Source and fixture checks

On 2026-12-11, starting from `9e319dd4`, the retrieval test reproduced
the failure recorded in [#167](https://git.uibcdf.org/MolI/sabueso/issues/167).
The registry already included PDBePISA. The test now reads actual
`stamp()` calls and resolves each client's local or imported `SOURCE`.
It checked 111 calls and 79 distinct names. Substituting an unregistered
name in memory failed at the PDBePISA call site as expected.

Treating resource warnings as errors reproduced the eight reader failures
in [#24](https://git.uibcdf.org/MolI/sabueso/issues/24) and exposed another
open frozen Card in the terms tests. The tests now close the files they
open. Fixture bytes, scientific assertions and the global warning policy
are unchanged.

The Linux Python 3.14.10 editable checkout passed three disjoint offline
selections through Pytest Receptor.

| Cases | Scope |
| ---: | --- |
| 200 | Seven fixture modules from #24 plus retrieval archive, HTTP, quaternary properties, source registry and terms, with `-W error::ResourceWarning -W error::pytest.PytestUnraisableExceptionWarning` |
| 214 | Deck envelope admission, retained filtering, relationships, ligand flags, comparison v2, literature terms and two molecular Deck cases |
| 21 | Assembly source support, AlphaFold complexes, RefSeq Cards and refresh of a terms-excluded request |

These checks cover the changes and the selected historical cases. The
earlier complete-suite and installed-package receipts retain their own scope.

## Assembly inventory and prediction confidence for Praxis

Praxis confirmed the five deliveries in Forgejo #165–#169, closed on
2026-12-11. It received the assembly and construct reports at `c4163b99`,
versioned complex retrieval and replay at `b3f0d526`, the RefSeq Card at
`de8329fc` and gzip paths at `9e319dd4`. The two gzip replays passed the
original paths to MolSysMT and preserved coordinates for 3,824 and 3,812
atoms respectively. See the linked issues below for the consumer results.

`Card.assembly_candidates()` gives the biological assembly inventory,
target copies, source-backed residue coverage and ligand membership before
loading coordinates. `get_prediction_confidence()` opens a digest-bound
Tile for one supplied model and its confidence artifacts. Local confidence,
oriented PAE blocks and reported interface metrics have explicit axes.
[Usage](../docs/content/user/structures.md) ·
[Sabueso #163](https://git.uibcdf.org/MolI/sabueso/issues/163) ·
[Sabueso #164](https://git.uibcdf.org/MolI/sabueso/issues/164)

Praxis received the assembly inventory API in `095ebfbc`. It selected
1TCD assembly 1, reproduced 3,818 protein-atom coordinates from the
explicit extraction and replayed 41 decisions offline. #163 is closed.

The follow-up under #164 verified the archive-format PAE of AlphaFold DB
AF-P69905-F1 v6 and both orientations in the AlphaFold Server AURKA–TPX2
example. The latter includes atom tokens for modified residues and ligands.
The reader retains their original offsets when returning verified standard
protein residue blocks. EMBL-EBI Dbfetch supplied the exact TcTIM ModelCIF
and PAE. The original DRAM2 workshop bundle qualified the native chain-pair
summary, and Praxis verified an AlphaFold 3 donor through H5MSM and Recorda.
[Sources, hashes and receiving controls](evidence/prediction_confidence_receiving_20261211.md)

The assembly reading now retains deposited construct differences with their
original archive axes and reviewed publication statements at a declared
scope. The offline controls cover 1MSS with no canonical projection, the
two independent 1TPD dimers and 2JK2 with stoichiometry only.
[Sabueso #165](https://git.uibcdf.org/MolI/sabueso/issues/165) ·
[Sabueso #166](https://git.uibcdf.org/MolI/sabueso/issues/166)

The AlphaFold DB provider now offers `get_prediction_candidates()` with
explicit complex scope. The P48499 control retains the original monomer
and both chain statements for `AF-0000000066251434` v1. The confidence
Tile binds the original chain axes and retains both PAE directions, local
pLDDT and reported interface metrics. `open_prediction_bundle()` retrieves
and verifies the selected version into temporary files, with retrieval
archive replay or an injected artifact client. For gzip responses the
returned paths use `.cif.gz` or `.json.gz`, so readers such as MolSysMT
can interpret the original bytes. [Sabueso #169](https://git.uibcdf.org/MolI/sabueso/issues/169)
[Sabueso #167](https://git.uibcdf.org/MolI/sabueso/issues/167)

## Read exact RefSeq protein versions

`get_card("refseq:XP_628120.1")` anchors the Card to the exact RefSeq
protein version. An explicit 3KRS entry capture preserves both
construct comparisons and the original withdrawn UniProt reference.
Praxis reproduced the exact Card offline. Its automatic selection reported
`reference_source_inventory_unavailable`. A candidate inventory derived
from a RefSeq reference alone remains a separate proposed capability.
[Sabueso #168](https://git.uibcdf.org/MolI/sabueso/issues/168)

## Verify the two 2V5B assemblies against the same deposited model

`Card.find_in` locates the author-defined monomer at molecule index 0.
For the PQS homodimer it identifies that same chain A and the required
symmetry copy. The coordinate archive and RCSB agree on P52270 for the
protein and retain different residue spans. Independent scientific and
researcher review remains open in [#128](https://git.uibcdf.org/MolI/sabueso/issues/128).
[Reproduce the comparison](../docs/content/user/sites_and_interfaces.md#which-2v5b-assembly-can-i-extract-from-the-deposited-model)

## Locate a canonical annotation on a deposited protein fragment

In the archived 1TCD chain B, native groups 254–258 contain the UniProt P52270
binding-site annotation at position 12. Its local group is 3. Position 14 is
present elsewhere on the parent chain. Both the reopened Deck and the direct
getter report the same two placements when supplied with the original
coordinate file. The technical and participant scopes are recorded in the
[B3 follow-up](pending_proposals/structural_journey_acceptance_20261104.md#canonical-annotations-on-an-extracted-1tcd-fragment).

## Optional per-call Recorda provenance

[Sabueso #162](https://git.uibcdf.org/MolI/sabueso/issues/162) adds
`return_recorda=True` to `sab.get_card` and `Card.find_in`. Local development
uses editable Recorda `90017534c0d4019111f143f5b25c0301a901bb5a` in
`MolI_dev@3.14`. The scoped operation record carries Card and source
references, scientific outcome and selection rules, and native index groups
for a match. The two calls join an active session with the default flag.
The selected offline receptor run passed 269 tests, including borrowed and
private journals, policy filtering, unresolved matching and native failures.
[Usage](../docs/content/user/resolving.md#record-a-card-lookup)

## Locate a Card in a native molecular system

[Sabueso #160](https://git.uibcdf.org/MolI/sabueso/issues/160) verifies the
deposited 1SUX copies and assembly across alternate observations. The fixture
has 13 two-observation sites and one singleton with label B. Its BTS component
remains an independent molecule at index 9.
[Sabueso #161](https://git.uibcdf.org/MolI/sabueso/issues/161) adds local
sequence compatibility. 1SUX gives two 250/250 observations against the
251-residue P52270 reference. 1TCD gives 248/248 and 249/249. The verified
6TIM deposit identifies P04789, which Auto mode reports separately from the
sequence comparison with P52270.

[Sabueso #159](https://git.uibcdf.org/MolI/sabueso/issues/159) adds
`Card.find_in`. The archived UniProt `TIM` search for taxon 5693 and deposited
1TCD coordinate and graph records give two native copies, `[0]` and `[1]`,
and one assembly-1 homodimer, `[0, 1]`. Each reported group passed MolSysMT
molecule extraction. Detailed outcomes retain the source declarations,
operators and detected gaps. The source-defined symmetry control preserves its
required operator and leaves the unrepresented copy without a native index.
[Extraction example](../docs/content/user/sites_and_interfaces.md#find-the-represented-copies-and-assemblies-in-a-molsys)

## BRENDA synonym lookup

[Sabueso #158](https://git.uibcdf.org/MolI/sabueso/issues/158) adds optional
lookup from an index of a supplied BRENDA JSON release. Qualification used
the official 2026.1 archive with SHA-256
`f58eb18241837fda0c9f8c2009ae593b101fb81fbd8398858329a969f15f6cd3`.
The index contains 129,653 synonym rows. Bare, scientific-name-scoped and
taxon-5693 calls returned `P52270` for `TcTIM` with live UniProt. Card
reopening retained the original pointer `/data/5.3.1.1/synonyms/26`,
PubMed `15321726`, and the exact Card pin. `TIM` returned 27 candidate
accessions. `TbTIM` returned no indexed synonym, and `GlTIM` retained an
unresolved source row. [Opt-in setup](../docs/content/user/resolving.md#optional-enzyme-synonyms-from-brenda)

## Python property census

The direct `sab.get` API uses the same census. A live
1TCD lookup returned `P52270` and the 251-residue canonical sequence for
both native protein copies. A live PubChem lookup followed by the pinned
BigSolDB 2.0 mirror returned the same 103 caffeine measurements from its
SMILES and from a native system converted from the public SDF. The PDB
3PTB component BEN gave an unresolved result because its CCD depiction
specifies imine stereochemistry that the PubChem record leaves unspecified.
The direct lookup closeout verified all three output projections and their
source requests, plus scientific and citation parity with the captured
getters for shared records. A supplied CID and a structure match now share
the same BigSolDB read. UniProt selections preserve source errors when the
sequence needed to apply the selection is unavailable.
[Direct query design and acceptance](MOLECULAR_QUERY_API_DRAFT.md#direct-molecular-property-lookup)

The Python getter exposes 47 named properties across four Card types and
six Tile kinds. The same registry supplies keyword admission, property
discovery and the generated user reference. The earlier census extension exposed
MONDO synonym types and declared equivalences plus ClinicalTrials.gov study
phases and the reported enrollment count and type. The selected query, Tile
and saved disease journey checks passed 85 cases. The clinical acquisition
and new getter cases passed a separate 57-case selection. Sphinx built the
updated reference with warnings fatal.

The quaternary getters add protein subunit states, deposited biological
assemblies and PDBe-KB partner residues. The assembly Tile can explicitly
acquire the PDBePISA summary and complete named interfaces. The public 1TCD
capture exercises separate RCSB and PISA citations, physical quantities,
original contact arrays and source-free reopening.

For the preceding 39-property checkpoint, Linux Python 3.14.10 in the
editable `MolI_dev@3.14` profile passed 179 selected offline cases across
the molecular query, entity Deck, Tile transition, argument, isoform,
PubChem resolution, sequence-change and ligand-site modules. The public
caffeine BigSolDB fixture and source registry passed their delivery checks.
Sphinx built the user reference with warnings fatal. This is an intermediate
development checkpoint under the weekly Linux validation policy.
[Query design and acceptance cases](MOLECULAR_QUERY_API_DRAFT.md#queryable-property-census)

## Continue from the 0.17.0 Forgejo source milestone

Forgejo source tag [0.17.0](https://git.uibcdf.org/MolI/sabueso/src/tag/0.17.0)
points to `0dda8844`. The [release notes](../devtools/conda-build/release_notes_0.17.0.md)
cover direct publication-to-assay navigation, exact source workspace reopening,
and the comparison of two captured protein Cards. The Linux x86-64 and Python
3.14 public offline run selected 10,595 cases, with 10,585 passes and ten
expected skips. The exact-source receipt and original Receptor streams are in
`validation/0.17.0-linux-2026-12-04` under the shared data root. The remaining
researcher review is tracked in [Sabueso #153](https://git.uibcdf.org/MolI/sabueso/issues/153).

The [OpenPLBind v2 assessment](pending_proposals/openplbind_source_assessment.md)
joins the three release metadata assets by PDB ID and reviews three public
BindingMT references. The selected 7U2Z affinity adds a source link in the
examined routes. The 7QC5 and 7LA9 affinities match existing ChEMBL records.
The supplied-snapshot reader now verifies all three original metadata assets
and returns the selected affinity and the exact indexed nonpolymer instance
for one explicit PDB ID. BindingMT independently received all three instances
and their provenance and repeated four rejection checks.
[Sabueso #151](https://git.uibcdf.org/MolI/sabueso/issues/151)

The BindingMT H5BDM receiver is integrated in `main` from `2bb4bcb5`. The
offscreen Linux Qt 6.11.2 qualification covers reopening both original 3PTB
archives and all four named 181L entries. BindingMT `a127e0db` supplies the
original maps and MolSysViewer `843b802f` restores the embedded Docking Explorer
with the original pose table. In 3PTB, Enter opens the score of an unmapped
pose without changing the active pose, and the native filter retains the
saved observations. The shared `bindingmt/h5bdm-viewer-390-2026-12-05`
bundle records the exact profile, input digests, receipts and screenshots.
The separate shared controller and native-control bundles preserve the
scripts used to reproduce the qualification. The obsolete nested checkouts
and test environment were removed from `build/bindingmt-h5bdm-154` after
verifying the source revisions remained recoverable.
[Sabueso #154](https://git.uibcdf.org/MolI/sabueso/issues/154) ·
[MolSysViewer #390](https://git.uibcdf.org/MolI/molsysviewer/issues/390)

The [JSON response budget](SOURCE_ACCESS.md#json-response-budgets) defaults
to 64 MiB on the common JSON path, including final HTTP errors and archive
reuse. A refusal retains the status and limit as a failed request and keeps
partial bodies out of the retrieval archive.
[Sabueso #130](https://git.uibcdf.org/MolI/sabueso/issues/130)

`resolve()` accepts `pdb_id:`, `pdb:` and `pdbid:` for PDB entry queries and
returns the established `pdb:<accession>` reference. The 117 selected offline
resolution, argument and structure tests passed. The [entity Deck plan](pending_proposals/pdb_entity_deck.md)
starts with the text route. Both routes use the same Card ID for a resolved
molecule. The requested PDB entry can supply additional molecular assertions
and yield another revision of that Card. The Deck records the named entry
or the supplied MolSys topology as its origin.
The reviewed default asks for the full deposited inventory. On `1TCD`, the
revision-matched archive declares protein and water. Both unnamed native
chains match `P52270` over their full observed lengths in a 13-record search.
Automatic assignment of that accession from the bare object remains open.
The [native identity study](pending_proposals/pdb_entity_deck.md#identifying-molecules-when-the-entity-name-is-missing)
also documents a match for an unnamed small molecule using the existing PubChem resolver.
The development checkout implements the public RCSB reader, PDB and native
MolSys Decks, and typed Tile storage. The frozen `1TCD` case declares protein
and water. The frozen `4HHB` case declares two protein entities, HEM, PO4
and water. Explorer can open the original entry, inspect its sources and
return to the exact Deck occurrence from a saved reading. Python can open a
disease Tile, build target or drug Decks from it and read original disease
Cards. The first assay, publication and clinical study Tile profiles read
the records and provenance in their respective source captures.
The offline `1KLG` journey now saves from a molecular Card overview and
reopens at the same occurrence. Linux Qt WebEngine 6.11.2 verified reopening
chain C in a new process and returning through the pinned PDB Tile to the
original chain A Card. The frozen RCSB response supports distinct chain
ranges and leaves the inventory partial.
[Explorer acceptance](pending_proposals/card_deck_tile_transition.md#4-receive-the-same-objects-in-explorer)
The identifier forms of `disease_targets()` and `disease_drugs()` now retain
the original disease Tile in the molecular Deck, including its terms and
its exact assertion references. The development reader reopened the disease
Card, mixed Deck and source-linked Explorer workspace produced by the
`0.17.0` tag. Explicit conversion preserved the original Card pin and
produced a separately citable Tile.
[Disease Tile migration](pending_proposals/card_deck_tile_transition.md#5-migrate-disease-workflows)
The public BTS publication and assay Tiles now verify the native ChEMBL
document binding in both directions. In Explorer, the saved publication
opens assay `CHEMBL5138431` and its retained molecule Card. A new Qt
process reopened the saved Card and returned to activity `24815542` and
its original measurement in the same Deck occurrence.
[Publication, assay and Card route](pending_proposals/card_deck_tile_transition.md#6-add-further-kinds-by-scientific-workflow)
Explorer also opens a standalone study Tile with explicitly retained
publications. Linux Qt WebEngine reopened the `NCT00123916` workspace at
PMID `18585495`, checked its original `BACKGROUND` citation and returned to
the same study view. The shared `validation/clinical-tile-citation.kqsApN6f`
receipt fixes both captures and the registry statement.
[Transition plan](pending_proposals/card_deck_tile_transition.md#implementation-order-and-acceptance) · [Public source exploration](SOURCE_ACCESS.md#public-exploration-of-a-source-result-planned)
The [candidate study](pending_proposals/tile_candidates.md)
verified eleven direct subject lookups and four context-bound profiles in its
first survey, with 26 selected offline cases passing. The second survey
examined five more subjects using existing readers. The two deposited
assemblies of `2V5B` now reopen as separately citable Tiles. Qt recovered
each native declaration and the same source view after reopening the
workspace. [Assembly Tile receipt](pending_proposals/card_deck_tile_transition.md#choosing-the-next-tile-after-those-workflows) ·
[Additional profiles](pending_proposals/tile_candidates.md#five-additional-profiles)
[Sabueso #156](https://git.uibcdf.org/MolI/sabueso/issues/156)

The [integrated #156 checklist](pending_proposals/card_deck_tile_transition.md#compatibility-and-completion)
records the source, inventory, storage and Explorer handoffs. The targeted
Linux reception passed 170 offline tests. It exercised deferred entry
acquisition, typed references, repeated Card pins at different occurrences,
and deposited and represented `1TCD` inputs. The native comparison retains
distinct isomeric queries and the original atom pairs and order values.
MolSysMT `7ca43bc90` added explicit origin for the integer orders declared
in SDF. Sabueso verifies the 25 pairs and origins for caffeine. With the
frozen PubChem CID 5978 lookup, a matching SDF capture resolves to the
source Card, while the SMILES-derived MolSys retains a local Card and its
exact candidate. Ambiguous provider hits still remain unresolved.
[MolSysMT #718](https://git.uibcdf.org/MolI/molsysmt/issues/718)
The four automated Qt journeys and the offline reader of the original
0.17.0 disease workspace passed on the integrated code. Their receipts
and the first full Linux offline run's source inventory are under
`validation/tile-transition-final-2026-12-07` in the shared data.
The first full run executed 10,679 cases with 10,666 passes, ten expected
skips and three failures. The corrections list the eight fixtures in the
licence index, close the SQLite handles opened by Deck envelope tests and
admit both exact PGA Card pins with the original CCD assertion. The four
affected test modules pass all 53 cases with strict resource warnings. Sphinx
and the fixture delivery and Card shape checks also pass. The next run
completed its ordinary phase with 8,968 passes, ten skips and one failure
after the editable MolSysMT checkout began reporting explicit SDF origins.
Its raw result is under `validation/tile-transition-recovery-2026-12-07`.
The updated acceptance cases and the checkpoint with detached Sabueso
and MolSysMT revisions are tracked under
`validation/tile-transition-bond-provenance-2026-12-07`.

The [native comparison review](pending_proposals/card_knowledge_comparison_exploration.md#default-compatibility-review-2026-12-05)
reopened the original 0.17.0 TcTIM/HsTIM workspace and compared `@1` and `@2`
over its exact captures. All 34 field states and nine relationship partitions
agreed. Return shapes differ for quantities, source support and knowledge-state
rows. Three genuine saved-reader cases passed. See the subsequent
[native adoption](#native-knowledge-comparisons) under [Sabueso #127](https://git.uibcdf.org/MolI/sabueso/issues/127).

MolSysSketcher accepted the P5.2 timing and memory budgets on its connected
Nauta profile with Sabueso `0.17.0`. The acceptance covers 24 cycles per
reading mode and includes a per-process memory trace.
[MolSysSketcher #23](https://git.uibcdf.org/MolI/molsyssketcher/issues/23) ·
[Exact receiving receipt](https://git.uibcdf.org/MolI/molsyssketcher/src/commit/6f0c05a6d53984a84361718e994e8b6044394dfd/devguide/evidence/nauta_sabueso_0170_budget_repeat_20261205.json)

The Explorer uses the original BTS ZIP and verifies its linked 1BRS module
against the 1BRS manifest. This supersedes the shared-ESM route in the
[MolSysSketcher review draft](https://git.uibcdf.org/MolI/sabueso/pulls/150).
The Qt regression saves with the original 1BRS selection mapped from source
atom 431 to Viewer atom 29. Reopening through the picker preserves the exact
Card, snapshot, assertion and Deck occurrence and starts a new preview with
empty 2D and 3D selections. The shared `explorer/linked-1brs-reopen-2026-12-05`
receipts record 29 complete and 30 prepared reading controls, with independent
1TCD in the prepared run.

## 0.16.0 Forgejo source milestone

Forgejo source tag [0.16.0](https://git.uibcdf.org/MolI/sabueso/src/tag/0.16.0)
points to `9d12db2b`. The initial `4043ff26` review ran 10,587 public offline
cases with 373 failures and setup errors. The recovery supplied the capture
index to historical test fixtures, corrected the saved-workspace reseal and
current ligand assertions, and rejected malformed exploration formats before
dispatch. The final composed qualification accounts for 10,589 selected
cases, with 10,579 passes and ten expected skips. The preliminary installed
Conda writer froze Card schema `0.3.14`.
[Initial Linux review](evidence/interactive_0160_linux_functional_review_20261201.json) ·
[0.16.0 release notes](../devtools/conda-build/release_notes_0.16.0.md) ·
[Sabueso #124](https://git.uibcdf.org/MolI/sabueso/issues/124)

## Resume after the 2026-12-01 checkpoint

The [desktop BTS follow-up](pending_proposals/interactive_researcher_review_0160.md#resume-linux-participant-receiving)
confirms Back to the second P52270 occurrence after a source example and
records the participant's difficulties with density, text size and assay
navigation. The Explorer now offers native Qt zoom, raises the exact assay and
publication actions and keeps the full reading under disclosures. On Nauta
the participant confirmed the larger default text and both zoom shortcuts,
then opened the assay and returned to the publication with guidance. On a
later retry the same participant reported `CHEMBL5138431` and confirmed the
return without receiving navigation hints during that attempt. Linux Qt verifies
the original saved file, keyboard zoom, the retained assay and publication
values and exact Back with focus.
[Reading and zoom receipt](evidence/interactive_bts_reading_usability_20261201.json)

In the same desktop exercise, the participant saved the BTS contact detail
from the public P52270 site comparison and closed its window. A fresh Nauta
window restored the detail and the participant confirmed Back to the comparison
list. A second participant save restores the exact InterPro source record and
the route through the BTS context to the comparison list. The participant
confirmed the comparison-list heading after the second reopening.

The [Linux graphical receiving checkpoint](pending_proposals/interactive_2d_component_0160.md#receive-the-updated-drawings-in-linux-qt)
records seven actual Qt journeys. PGA and the first SO4 drawing pass preparation,
keyboard selection, zoom, original-source Back and a second Deck occurrence.
The updated 1BRS preview passes selection in both directions, exact source
return and portable reopening. Native close retires one held reload while the
independent 1TCD model stays live. The public BTS publication and its Deck trail
also reopen in a fresh Qt application. The [participant launch bundle](pending_proposals/interactive_researcher_review_0160.md#resume-linux-participant-receiving)
is ready for a graphical session. Native AT-SPI requires a different Qt build.
[Receiving receipt](evidence/interactive_linux_visual_20261201.json)

The [1BRS desktop follow-up](pending_proposals/interactive_2d_component_0160.md#receive-linked-1brs-on-the-desktop)
confirms the visible 3D highlight after a participant selection in the 2D
diagram on Nauta and records the clipped Studio toggle in the old embedded
view. The preview now uses the workspace width and exposes its close and
Deck controls outside the frame. The participant confirmed the updated
preview retry. The [Viewer runtime audit](pending_proposals/interactive_2d_component_0160.md#identify-the-viewer-runtime-and-studio-mode)
binds the old bundle and initialization options. Isolated Qt sampling shows
that the current bundle also uses the legacy drawer with those options.
Explicit shared Studio modes preserve both selection directions and make
Close reachable. The [revised Studio candidate](pending_proposals/interactive_2d_component_0160.md#use-the-native-molsysviewer-controls)
uses the native top-right MolSysViewer controls and passes the complete Qt
journey and the held-reload close probe. The maintainer confirmed the revised
canvas and Studio behavior on Nauta. The [provider's versioned development handoff](pending_proposals/interactive_2d_component_0160.md#admit-the-providers-native-controls-handoff)
matches that candidate byte for byte and is admitted by the optional 1BRS
receiver.

The [saved ligand crossing](pending_bugs/ligand_investigation_flag_ordering.md#save-the-selected-moleculestructure-crossing)
now reopens the explicitly selected flag rule from the original target
crossing through the Python Explorer API. Format @38 binds exact CCD scope,
ordered molecule occurrences, retained target assertions and Back. The
[approved @1 default](pending_bugs/ligand_investigation_flag_ordering.md#use-the-approved-entity-rule-by-default)
applies to fresh Card groupings and Explorer investigation readings under
[Sabueso #125](https://git.uibcdf.org/MolI/sabueso/issues/125). The
[public impact audit](pending_bugs/ligand_investigation_flag_ordering.md#measure-the-impact-on-retained-public-cards)
finds no changes across 30 grouped site flags and 28 grouped crossing flags
on 14 frozen and five rebuilt Cards. A separate synthetic control shows
that the earlier RCSB mapping collapsed contradictory validation scores.
[Native score retention](pending_bugs/ligand_investigation_flag_ordering.md#retain-native-validation-scores)
keeps those original rows on new RCSB Cards and in saved source readings.
The [instance rule at @2](pending_bugs/ligand_investigation_flag_ordering.md#group-instance-validation-scores)
groups those rows in the direct Card APIs. Historical summaries contribute
unknown at @2. The
[saved instance reading](pending_bugs/ligand_investigation_flag_ordering.md#save-instance-validation-score-readings)
binds @2 sites and molecule crossings under format @39. Earlier formats
@37 and @38 retain the original @1 interpretation.

## Resume after the 2026-11-30 checkpoint

Native Windows and macOS testing is deferred indefinitely. Continue Explorer
development and automated receiving on Linux in `MolI_dev@3.14`.
[Platform decision](DECISIONS.md#defer-native-windows-and-macos-testing-2026-11-30)

The [ligand investigation flag audit](pending_bugs/ligand_investigation_flag_ordering.md#permutations-and-saved-readings--2026-11-30)
reproduces both native order-dependent summaries in 39 synthetic cases. It
also reproduces a saved crossing that opens or fails depending on Python's
hash seed when two CCD codes at one molecule anchor declare different flags
for the same structure. Four site packets reopen with their exact original
flags and sources. The [historical crossing correction](pending_bugs/ligand_investigation_flag_ordering.md#reopen-the-original-crossing-across-hash-seeds)
reopens the original crossing under six seeds and requires a coherent original
component order for the recorded flags. The [versioned grouping trial](pending_bugs/ligand_investigation_flag_ordering.md#try-the-versioned-grouping-rule)
implements the proposed positive-presence rule as an explicit direct Card API
option. Its sources, conflicts and unknowns stay visible. The
[saved site reading](pending_bugs/ligand_investigation_flag_ordering.md#save-the-selected-site-reading)
reopens the explicit Explorer option under format @37 with its exact original
comparison and SourceAssertion locations.

The [S5.3 recovery checkpoint](pending_proposals/interactive_workspace_close_0160.md#recover-the-latest-verified-checkpoint)
recovers the last verified unsaved reading after abrupt native host exit.
Opt-in Linux Qt receiving restores the exact HsTIM assertion, second Deck
occurrence and Back trail after relaunch. Normal discard retires the checkpoint
and preserves the portable workspace. The scope includes checkout and a local
installed wheel. Participant testing remains deferred.
[Recovery receipt](evidence/interactive_workspace_recovery_20261130.json)

The [P1.2 Explorer route](pending_proposals/interactive_2d_component_0160.md#prepare-the-drawing-in-the-explorer)
prepares the retained BTS declaration through Sabueso's own loopback service.
The Linux Qt receiver covers cancellation, timeout, a missing worker, retirement
on occurrence change and retry with the independent 3D dock active.
The [installed private wheel](pending_proposals/interactive_2d_component_0160.md#receive-the-updated-worker-from-a-private-wheel)
receives the updated MolSysSketcher worker and preserves source navigation
when the earlier zipapp is supplied. The [second retained ligand](pending_proposals/interactive_2d_component_0160.md#prepare-a-second-retained-ligand-without-a-desktop-session)
now prepares PGA from its exact PDB CCD assertion in a standalone Card,
two Deck occurrences and a prepared workspace reopening. Checkout and
noneditable wheel pass headless HTTP receiving with a BTS control. Other
retained declarations and supported companion delivery remain under
[Sabueso #149](https://git.uibcdf.org/MolI/sabueso/issues/149).
The [first-drawing probe](pending_proposals/interactive_2d_component_0160.md#validate-a-first-drawing-against-its-retained-declaration)
receives public SO4 without a precomputed document and verifies exact request
binding with MolSysSketcher's validator in Node. The [experimental Explorer route](pending_proposals/interactive_2d_component_0160.md#receive-a-first-drawing-through-explorer)
serves that validator and receives the full result for a Card, both Deck
occurrences and prepared reopening. Supported delivery and native visual
receiving remain under [Sabueso #149](https://git.uibcdf.org/MolI/sabueso/issues/149).
The [Conda resource receiving route](pending_proposals/interactive_2d_component_0160.md#receive-the-renderer-from-staged-conda-resources)
now opens the exact staged renderer prefix directly. The historical private
archive reinstalls offline and lacks the request-bound validator required for
first-time preparation. The current staged prefix passes the checkout and
installed Sabueso checks. Candidate delivery remains with the provider.

The [updated 1BRS overlay](pending_proposals/interactive_2d_component_0160.md#admit-the-updated-1brs-overlay-in-the-reading-service)
now passes admission through the remote reading service. Complete and
prepared reading return from the same assertion to the exact Card and Deck.
Both verify the 34 served resources and refuse the repeated occurrence.
The same checks pass from an independently installed diagnostic wheel.
With an altered controller resource, both readers still reach the
assertion through Sources and return to the exact Card and Deck.
The December 1 graphical receiving above exercises the updated overlay.
[Installed headless receipt](evidence/interactive_1brs_installed_headless_20261130.json)

## Resume after the 2026-11-29 checkpoint

The [prepared record-query journeys](pending_proposals/interactive_workspace_reader_scope_20261124.md#query-a-record-from-a-prepared-deck)
exercise public MONDO and PDB CCD fixture clients in automated Linux Qt.
The workspace saves preserve the new source report and the exact original
link, repeated Deck occurrence and filtered Deck.
[Receiving receipt](evidence/interactive_prepared_record_queries_20261129.json)

The [prepared query reopening](pending_proposals/interactive_workspace_reader_scope_20261124.md#reopen-a-saved-query-with-its-original-return)
preserves the original report and its separate return reading in a fresh
service. It returns to the same Deck occurrence and filter without source
access. An unchanged save retains the original portable bytes after one
complete verification on the two gzip inputs.
[Receiving receipt](evidence/interactive_prepared_query_reopen_20261129.json)

The [prepared query chain](pending_proposals/interactive_workspace_reader_scope_20261124.md#reopen-and-save-a-chain-of-queries)
receives the saved PDB, PDB CCD and MONDO reports in order and returns to
the original filtered Deck. In Linux Qt, prepared reopening took 0.75 s
and saving after two returns took 4.12 s. The reduced workspace retains
the earlier contexts and their original packets.
[Receiving receipt](evidence/interactive_prepared_query_history_20261129.json)

The [larger workload qualification](pending_proposals/interactive_workspace_reader_scope_20261124.md#compare-larger-saved-workloads-from-the-checkout-and-a-wheel)
compares the public BTS activity archive and a twelve-query history in the
editable checkout and a local wheel installed in a separate Linux environment.
It records complete opening, first preparation, repeated prepared opening,
missing-block recovery and independent reopening of the saved positions.
[Receiving receipt](evidence/interactive_s62_saved_workloads_20261129.json)

The [BTS repair timing follow-up](pending_proposals/interactive_workspace_reader_scope_20261124.md#attribute-bts-cache-repair-cost)
uses the same installed wheel and records one native admission per repair.
Repair takes 27.28–28.03 s in the two controlled trials. Cache preparation
accounts for 1.32–1.39 s of that time.
[Timing receipt](evidence/interactive_bts_cache_repair_cost_20261129.json)

The [historical BTS replay follow-up](pending_proposals/interactive_workspace_reader_scope_20261124.md#reuse-exact-scientific-replay-in-packed-bts-originals)
finds six exact scientific results shared by the attached @24 Card and a
Deck member. The complete opening median falls from 27.31 to 24.69 s in two
matched process pairs with the same rendered assay and original Back trail.
[Native replay receipt](evidence/interactive_bts_packed_replay_20261129.json)

The [packed BTS header follow-up](pending_proposals/interactive_workspace_reader_scope_20261124.md#verify-packed-bts-headers-after-the-physical-checks)
runs the original header predicates after verification of the historical
@24 packet. Median process CPU for complete opening moves from 25.21 to
15.86 s. The cache repair receives the original activity, and saving the
assay reproduces the previously verified gzip bytes.
[Packed header receipt](evidence/interactive_bts_packed_headers_20261129.json)

The [format-24 wire follow-up](pending_proposals/interactive_workspace_reader_scope_20261124.md#share-enclosed-format-24-card-record-encodings)
shares the enclosed Card record encodings with the Deck and workspace
hashes. The paired BTS opening median moves from 14.09 to 13.59 s and
the repaired cache preserves the exact assay save and Back trail.
[Packed wire receipt](evidence/interactive_bts_packed_wire_20261129.json)

The [installed reader follow-up](pending_proposals/interactive_workspace_reader_scope_20261124.md#receive-the-packed-readers-from-a-local-wheel)
receives historical BTS activity, a twelve-query history and a larger
five-entry Sources workspace from a local Linux wheel. Cache repair and
independent reopening preserve the exact original positions.
[Installed reader receipt](evidence/interactive_installed_packed_readers_20261129.json)

The [installed Viewer follow-up](pending_proposals/interactive_model_lifetime_0160.md#installed-card-and-saved-deck-with-the-current-local-viewer-2026-11-29)
receives three 1TCD lifetime cycles with a second independent Qt window.
The complete and prepared readers also agree on Sources, the original
assertion and Back in the saved five-entry Deck after model closure
and reopening.
[Installed Viewer receipt](evidence/interactive_installed_viewer_20261129.json)

The [Viewer and workspace save follow-up](pending_proposals/interactive_model_lifetime_0160.md#save-sources-with-the-model-active-or-unavailable)
preserves the live 1TCD viewport during saving and the same Sources
reading when local model loading fails. Three fresh Qt sessions recover
the original assertion and Back trail. A backend control attributes
additional save work to a reversible Sources round trip.
[Viewer and save receipt](evidence/interactive_viewer_workspace_save_20261129.json)

The [Sources return save follow-up](pending_proposals/interactive_workspace_save_optimization_20261124.md#save-after-returning-from-a-source-assertion)
keeps the visited source detail in the portable Card and admits the original
Deck once per save. The paired backend median falls from 44.32 s to 37.56 s
at the second HsTIM occurrence, with exact return after independent reopening.
[Sources return receipt](evidence/interactive_sources_return_save_20261129.json)

The [workspace composition follow-up](pending_proposals/interactive_workspace_save_optimization_20261124.md#assemble-the-normalized-workspace-once)
uses the normalized Card and Deck bytes to assemble the canonical envelope
and decodes the original once for the scoped Sources save. The paired backend
median falls from 38.10 s to 35.01 s. Complete reopening verifies the same
assertion, locations and Back trail. The automated Qt run preserves the live
1TCD viewport and reopens the saved reading in a fresh application.
[Workspace composition receipt](evidence/interactive_workspace_composition_20261129.json)

The [native Card size follow-up](pending_proposals/interactive_workspace_save_optimization_20261124.md#reuse-the-native-card-size-before-sealing)
uses the format-36 packer's exact size for the pre-seal byte limit. The same
HsTIM graph produces identical sealed packets and median native preparation
falls from 8.51 s to 7.42 s. Complete save medians are both about 33.2 s. The
local wheel passes the codec and automated Qt save/reopen checks.
[Native Card size receipt](evidence/interactive_native_card_size_20261129.json)

The [format-36 packing follow-up](pending_proposals/interactive_workspace_save_optimization_20261124.md#shorten-format-36-packing-lookups)
uses shorter typed cache keys and preserves the exact logical byte ceiling.
On a fixed HsTIM graph, median packing CPU falls from 5.46 s to 5.12 s with
identical sealed bytes. The four complete saves recover the same assertion,
typed locations and Back trail, with total medians of 35.59 s and 35.45 s.
[Format-36 packing receipt](evidence/interactive_format36_packing_20261129.json)

Continue broader automated workload and provider checks under S6.2. The
[opt-in reader review](pending_proposals/interactive_workspace_reader_scope_20261124.md#operational-review-of-prepared-reading)
tracks the evidence for default adoption. Interactive participant testing
remains deferred.

## Resume after the 2026-11-28 checkpoint

Use the Forgejo `main` branch and the editable checkout in `MolI_dev@3.14`.
The latest persistence work shares the canonical bytes of an enclosed
format-36 Card across its physical verification and the enclosing Deck
and workspace hashes. The [reader receipt](evidence/interactive_workspace_native_wire_20261128.json)
records the two public originals, their exact logical charges and
navigation, and the scope of the selected local tests.

The [prepared activity assay increment](pending_proposals/interactive_workspace_reader_scope_20261124.md#open-a-retained-activity-context-and-assay)
reaches the retained assay in 0.36 s after prepared opening in an automated
Linux Qt run, compared with 26.38 s on the same original before the change.
The local checks confirm exact Deck and source return and cache repair.
[Receiving receipt](evidence/interactive_prepared_activity_assay_20261128.json)

The [retained assay save](pending_proposals/interactive_workspace_save_optimization_20261124.md#save-the-retained-bts-assay)
uses one complete native admission and checks the new application trail before
publication. On the public BTS input one matched backend pair moves from
66.93 to 29.50 s while preserving both packet maps and exact independent
reopening. [Receiving receipt](evidence/interactive_prepared_assay_save_20261128.json)

The [prepared assay return](pending_proposals/interactive_workspace_reader_scope_20261124.md#return-to-the-assay-after-prepared-reopening)
also keeps the saved activity links after two Back actions. In a new
automated Linux Qt session, opening the saved assay took 0.55 s and returning
to it from the activity records took 0.38 s. The backend check verifies the
same assay, occurrence and Back trail with no complete read on the return.
[Receiving receipt](evidence/interactive_prepared_assay_restart_20261128.json)

1. Continue automated receiving across broader saved workloads and
   provider cases under S6.2. The
   [operational review](pending_proposals/interactive_workspace_reader_scope_20261124.md#operational-review-of-prepared-reading)
   owns the opt-in reading and default-adoption evidence.
2. The maintainer defers interactive tests with participants. On resumption,
   run the [unaided prepared-reader exercise](pending_proposals/interactive_workspace_reader_scope_20261124.md#pending-human-inspection)
   with a fresh output directory.
   Record first opening and time to the first requested source. Reopen
   with the same directory, find the second TcTIM occurrence, use Sources
   and Back, save and reopen the exact position. Repeat with the retained
   BTS activity view and record where the researcher needs help.
   Use those observations to prioritize usability and persistence work.
3. Track broader provider acceptance and exact-head qualification in
   the [0.16.0 closeout rows](pending_proposals/interactive_implementation_0160.md#s6--acceptance-and-version-closeout).
   The inspected tag below records the internal milestone.
   [Deferred validation](pending_proposals/deferred_ci.md) records
   the local checks and recovery route for current development commits.

## Internal 0.16.0 inspection milestone — 2026-11-24

The [milestone decision](DECISIONS.md#use-0160-as-the-internal-inspection-milestone-2026-11-24)
selects `6e504683` for the private Forgejo `0.16.0` tag. The
[receipt](evidence/interactive_development_milestone_0160_20261124.json) binds
fresh Linux Qt receiving, normal close and recovery, and the selected offline
gates to that source.

The [historical replay increment](pending_proposals/interactive_workspace_cost_0160.md#reuse-historical-scientific-replay-within-one-workspace)
reduces the measured workspace reopening time from 30.0 to 26.3 s after
saving, on the same researcher input. The service independently checks the
original roots and views while reusing bioactivity and molecule-activity
expectations for identical captured inputs and original result wires. The
[two-workspace measurement](pending_proposals/interactive_workspace_cost_0160.md#measure-retained-views-and-actual-qt-opening)
isolates view verification and receives both inputs through the fresh Qt file
picker. Generic item state is the largest identified phase inside view
verification. The [optimization analysis](pending_proposals/interactive_workspace_cost_0160.md#optimization-analysis-for-opening-saving-and-reopening)
also measures composition, complete admission and writing on both public
workspaces. It defines the next verifier, save and application responsiveness
experiments with separate original-integrity checks. The
[second review](pending_proposals/interactive_workspace_cost_0160.md#second-review-of-the-optimization-order)
prioritizes a bounded same-process reopen after saving and a separate
cold-read record-index experiment. The [receiving increment](pending_proposals/interactive_workspace_cost_0160.md#implement-the-record-index-and-recent-save-reopening)
implements those changes and shares item support during cell construction.
The [shared literal item increment](pending_proposals/interactive_workspace_cost_0160.md#reuse-identical-literal-item-checks-across-saved-views)
reuses completed checks within one native Card restore. The [current performance
analysis](pending_proposals/interactive_workspace_save_optimization_20261124.md)
measures three public persistence journeys. It prioritizes splitting semantic
header checks from generated projection hashes, then exact canonical encoding
reuse during composition. It records the independent follow-ups for overlapping
native graphs, responsive opening and compact reference tokens. The [on-demand
reading plan](pending_proposals/interactive_workspace_lazy_loading_20261124.md#implementation-plan-and-checkpoint)
receives an opt-in read-only index after complete admission of the original.
Paired backend and Linux Qt trials verify scope, exact occurrence and Back,
sites, source and cancellation. The first heavy Card still takes around 30 s.
The [reader scope analysis](pending_proposals/interactive_workspace_reader_scope_20261124.md)
receives six narrow backend trials on the public BTS Card, with a 0.207 s
median from verified block fetch through overview, literal sources and Back.
The [opt-in product reader](pending_proposals/interactive_workspace_reader_scope_20261124.md#product-receiving-on-public-originals)
receives the two original BTS occurrences and their sources through the Qt
file picker in 4.85–5.09 s after selection against 38.13 s complete, with
matching panels and Back. It also receives the saved active researcher view
and the single-capture site result. The full portable reader now avoids the
generated format-36 projection seal and retains independent verification.
Saved workflow and provider parity, shared first-import record reuse and
default adoption remain open under S6.2.
The [deferred site scope](pending_proposals/interactive_workspace_reader_scope_20261124.md#deferred-site-scope)
reduces the public site cache from 14.28 to 1.20 MiB. Literal reading stays
available before loading the first site. The [manual follow-up](pending_proposals/interactive_workspace_reader_scope_20261124.md#pending-human-inspection)
is deferred until the maintainer is available.
The [site views by action](pending_proposals/interactive_workspace_reader_scope_20261124.md#retained-site-views-by-action)
load the selected Related or Support view when requested. On the retained
public fixture, the backend median to the first site fell from 0.55 to 0.07 s,
with exact sources and Back.
The [cache recovery increment](pending_proposals/interactive_workspace_reader_scope_20261124.md#cache-repair-and-retirement)
replaces damaged local generations after complete admission and retires
obsolete generations once independent sessions release them. The
[scoped save and reopen increment](pending_proposals/interactive_workspace_reader_scope_20261124.md#save-and-reopen-from-the-scoped-reader)
hands the exact complete reading to the original writer and keeps dirty
navigation visible to the workspace guard. Qt receiving covers a public site
assertion and the second occurrence in a bounded public Deck. The
[large BTS save](pending_proposals/interactive_workspace_reader_scope_20261124.md#save-large-deck-source-pages)
reuses the retained Deck member for its sources page in workspace @2, within
the 64 MiB decoded limit. The [save optimization plan](pending_proposals/interactive_workspace_save_plan_20261125.md)
records the scoped sources implementation, canonical serialization reuse and
progress feedback. Three matched Qt pairs bring the median BTS save from
82.15 to 38.76 s with identical portable output. The existing complete
composer handles other trails. The [native verification follow-up](pending_proposals/interactive_workspace_save_plan_20261125.md#native-verification-follow-up)
reuses canonical value bytes for all three integrity bindings and computes
the exact sealed Deck length from its verified body. The [retained-view follow-up](pending_proposals/interactive_workspace_save_plan_20261125.md#retained-view-verification-follow-up)
reuses view encodings and typed targets. The [scoped parity increment](pending_proposals/interactive_workspace_reader_scope_20261124.md#scoped-bts-drawing-and-independent-reference)
receives the source-linked BTS drawing and independent reference in Linux
Qt on the complete and prepared-cache paths. The [structural BTS recovery](pending_proposals/interactive_workspace_reader_scope_20261124.md#save-and-recover-the-structural-bts-trail)
receives the saved drawing and six exact Back steps through a prepared
cache and a repaired test cache. The [drawing-source continuation](pending_proposals/interactive_workspace_reader_scope_20261124.md#open-the-original-bts-assertion-from-a-prepared-trail)
opens the exact CCD source from that prepared trail in under 0.30 s in
Linux Qt. The first opening still requires complete admission. The
[direct instance-to-Card route](pending_proposals/interactive_workspace_reader_scope_20261124.md#bind-a-direct-ligand-card-route-to-the-original-instance)
opens the supplied CCD-supported ligand Card from the 1SUX BTS instance
and preserves exact Back in saved workspaces. The [combined preview](pending_proposals/interactive_workspace_reader_scope_20261124.md#keep-a-live-3d-preview-beside-a-scoped-reading)
lets a supplied 3D model and the verified 2D handoff accompany complete or
scoped reading in the same window. The model remains explicitly unbound.
The [prepared Properties result](pending_proposals/interactive_workspace_reader_scope_20261124.md#open-properties-from-a-verified-retained-trail)
preserves both retained values with units and the original unavailable
result without complete verification on the active scoped trail. Continue
S6.2 with the [first-import envelope increment](pending_proposals/interactive_workspace_reader_scope_20261124.md#reuse-component-bytes-at-first-import).
The larger public BTS backend median fell from 30.45 s to 26.55 s with
the original native checks. The [Back attribution](pending_proposals/interactive_workspace_reader_scope_20261124.md#attribute-back-with-an-active-model)
separates reading-service time and the browser's committed reading.
The [native scalar-length increment](pending_proposals/interactive_workspace_reader_scope_20261124.md#reuse-scalar-lengths-in-native-shared-value-decoding)
reduces repeated size computation during format-36 unpacking with the exact
original logical budget. The [capture verification increment](pending_proposals/interactive_workspace_reader_scope_20261124.md#reuse-verified-card-captures-across-native-components)
reuses checks on exact stored Cards within a complete workspace or Deck
admission. The [retained-view increment](pending_proposals/interactive_workspace_reader_scope_20261124.md#compare-retained-view-cells-and-typed-locations)
reduces repeated copying and serialization while verifying original literal
cells, support and typed locations. The [native view identity increment](pending_proposals/interactive_workspace_reader_scope_20261124.md#reuse-reconstructed-item-references)
uses the reconstructed item references for display identity and generic state
verification. The [three-journey comparison](pending_proposals/interactive_workspace_reader_scope_20261124.md#compare-complete-and-scoped-qt-journeys)
finds exact-repeat activity replay already covered. Prepared Qt reopening
brings BTS sources and the site result close to one second. The
[retained Sources action](pending_proposals/interactive_workspace_reader_scope_20261124.md#open-sources-from-the-prepared-researcher-trail)
continues from the prepared researcher trail through the original assertion
and Back. The [save guidance](pending_proposals/interactive_workspace_close_0160.md#explain-when-the-sources-branch-cannot-be-saved)
shows a known missing save closure in the workspace bar and in the close
and replacement dialogs. The cache remains opt-in. Installed provider
receiving and the unaided researcher review precede default-use qualification.

The [background verification increment](pending_proposals/interactive_workspace_save_optimization_20261124.md#verify-a-picker-reading-in-the-background)
keeps the current reading usable during a slow **Open reading** operation.
The window can cancel the replacement, and adoption checks whether the
workspace changed during verification. The
[background startup increment](pending_proposals/interactive_workspace_save_optimization_20261124.md#show-qt-while-the-command-line-reading-opens)
uses the same opening operation for `--reading` and keeps Qt available
after cancellation or a failed original. The [background save increment](pending_proposals/interactive_workspace_save_optimization_20261124.md#save-the-starting-workspace-while-browsing)
keeps the active reading usable while **Save workspace** writes the
position captured at the start. Later navigation stays unsaved until the
user saves it. Cancel before publication preserves the previous original.
The [scoped save attribution](pending_proposals/interactive_workspace_save_optimization_20261124.md#save-a-prepared-scope-from-its-original-position)
locates the added latency in complete recovery before composition. The
toolbar now saves the original prepared position from its portable payload
with one complete admission. The [Card return increment](pending_proposals/interactive_workspace_save_optimization_20261124.md#save-a-return-within-the-original-card-trail)
also saves an earlier position within the same original Card trail by
reusing its verified native packets and sealing the shortened application
trail. The [page save increment](pending_proposals/interactive_workspace_save_optimization_20261124.md#save-a-different-page-of-the-same-card)
also reuses those packets for a list or text page in that trail. The complete
reader verifies the offsets, native support and exact return point before
publication. The [source detail increment](pending_proposals/interactive_workspace_save_optimization_20261124.md#save-an-opened-source-assertion)
composes the new Card view normally and reuses the unchanged Deck admission
within that save. It checks the literal assertion, its typed location and the
return to the exact source page.

The [retained ligand-site save](pending_proposals/interactive_workspace_save_optimization_20261124.md#save-a-retained-ligand-site-comparison)
reduces repeated scalar serialization during historical verification. The
public TcTIM backend case saves in a median 7.83 s, down from 8.68 s. A fresh
reader preserves its six result rows, Related, source, Support and Back.
Native Card verification and preparation remain the main measured costs.
The [exact retained site binding](pending_proposals/interactive_workspace_save_optimization_20261124.md#reuse-an-exact-ligand-site-node)
keeps the verified native Card packet after a single topic open in a prepared
standalone Card. The median backend save is 2.95 s in the paired workload.
The [BTS activity continuation](pending_proposals/interactive_workspace_save_optimization_20261124.md#open-and-save-retained-bts-activity)
opens the default activity topic from a prepared Deck trail. It binds the
original Deck occurrence, retains both native packets and saves the changed
application position. The cache is opt-in.
The [shared native graph verification](pending_proposals/interactive_workspace_save_optimization_20261124.md#reuse-verification-for-exact-shared-card-graphs)
reduces full verification on the BTS activity workspace from 16.40 to
12.95 s. The independently attached Card and its Deck copy use the same
verified non-root records. Each packet retains its own seals, root checks,
logical byte charge and detached navigation state.

The [saved-view cost study](pending_proposals/interactive_workspace_save_optimization_20261124.md#measure-typed-comparison-during-saved-view-verification)
measures a typed comparison trial and two cache experiments. It retains the
current verifier after the matched large Deck timing and byte-equivalence
checks. The [operational review](pending_proposals/interactive_workspace_reader_scope_20261124.md#operational-review-of-prepared-reading)
receives the second TcTIM occurrence through Qt, saves the second Sources
page and checks Back through the Card and Deck. The prepared route remains
opt-in.
The [shared-packet increment](pending_proposals/interactive_workspace_save_optimization_20261124.md#reuse-canonical-encoding-and-visit-shared-mapping-keys-once)
checks mapping keys in one pass and reuses the configured canonical JSON
encoder. Median verification of the large BTS Deck after decoding falls
from 24.01 to 23.03 s in two pairs. The original physical seals, logical
byte charge and saved occurrence are checked in both versions.
The [enclosed Deck increment](pending_proposals/interactive_workspace_save_optimization_20261124.md#reuse-canonical-deck-bytes-across-workspace-and-deck-checks)
uses one canonical encoding for the workspace address and native Deck seal.
Two matched pairs put complete verification after decoding at 20.34 s,
down from 21.63 s in the same run. Both readers produce the same saved
bytes and native logical charges. The independent Card pool still verifies
its own physical records.

The [optional installed 1BRS profile](pending_proposals/interactive_2d_component_0160.md#optional-1brs-interaction-and-structure-preview)
receives the exact Card, assertion and occurrence with complete and prepared
reopening. Native selection in both directions, camera focus, frame retirement,
source/Back and preview closure pass in Qt. The verified BTS ZIP and
independent 3D dock keep their own resources. Broader provider and
researcher acceptance remain open. [Sabueso #149](https://git.uibcdf.org/MolI/sabueso/issues/149)

## First guided researcher walkthrough — 2026-11-24

The [walkthrough](pending_proposals/interactive_researcher_review_0160.md#first-guided-researcher-walkthrough--2026-11-24)
reached the original protein fact, the BTS drawing, and the same workspace
reading after reopening. Moving from the structural ligand instance to its
Card needed a hint. The maintainer prioritizes reliable startup, persistence,
and recovery for the next block. Later use exercises will supply concrete
interface proposals. S6.1 remains partial.

## Source-linked BTS drawing in the Card — 2026-11-24

The [local MolSysSketcher handoff](pending_proposals/interactive_2d_component_0160.md#local-bts-integration-2026-11-24)
now displays the exact public BTS capture in the real Qt Card workspace.
Selection leads to its original PDB CCD assertion and Back retains the drawing.
The [receiving record](evidence/interactive_bts_sketcher_checkpoint_20261124.json)
documents the Deck occurrence, pinned reference and save/reopen checks. The
guided researcher walkthrough used this bounded BTS route. General provider
admission remains open.

## Compare retained readings — 2026-11-24

With a reference pinned, [Compare readings](pending_proposals/interactive_reference_reading_0160.md#compare-readings)
gives both readings equal space and keeps Context available as a tab. Exiting
restores the usual workspace arrangement. The
[receiving record](evidence/interactive_comparison_checkpoint_20261124.json)
documents local Qt checks. The later BTS drawing also receives with this layout.

## Public BTS navigation — 2026-11-24

The [BTS navigation update](pending_proposals/interactive_researcher_review_0160.md#bts-navigation-and-measurement)
labels the retained ligand, assay and publication actions and surfaces the
original activity measurement with its relation and unit. The
[receiving record](evidence/interactive_bts_navigation_checkpoint_20261124.json)
checks the public Qt journey with a pinned protein source, including keyboard
navigation and exact Back. See the later BTS drawing and researcher checkpoints
above.

## Reopening in place — 2026-11-24

The [workspace guard](pending_proposals/interactive_workspace_close_0160.md#protect-reopening-in-place)
now covers **Reopen saved** and **Reopen workspace**. Saving before reopening
preserves the earlier destination and the new complete save. Cancel and
refused originals retain the current reading, trail and pinned reference.
The [receiving record](evidence/interactive_workspace_reopen_guard_checkpoint_20261124.json)
binds local native and Qt checks.

## File-picker replacement — 2026-11-24

The [workspace guard](pending_proposals/interactive_workspace_close_0160.md#protect-file-picker-replacements)
now prompts before **Open Card**, **Open Deck** or **Open reading** replaces
unsaved work. Cancel and refused input preserve the reading, history and
temporary reference. Pending query results remain available for explicit
opening. The [receiving record](evidence/interactive_workspace_replacement_checkpoint_20261124.json)
checks both normal close and replacement in Qt. S5.3 remains partial.

## Development resumption — 2026-11-23

The maintainer resumes work from `~/repos@MolI/sabueso` with `MolI_dev@3.14`.
Forgejo `main` and the clean local checkout matched at `6a2ee7e4` at resumption.
An import outside the checkout confirmed Python 3.14 and the editable
Sabueso source in `repos@MolI`.

The [reference reading](pending_proposals/interactive_reference_reading_0160.md)
is implemented. Pin one Card or Deck view for the session and continue in the
main panel. Reference source and Back navigation preserve exact Deck occurrence,
focus and scroll. The complete-workspace and layout saves retain the primary
reading and primary presentation. See
[the receiving record](evidence/interactive_reference_reading_checkpoint_20261123.json)
for the offline and Qt checks and the existing native save-size limit observed
on the deeper activity trail. The
[internal BTS walkthrough](pending_proposals/interactive_researcher_review_0160.md#internal-bts-walkthrough)
records the activity and original source experience and usability follow-up.
The first guided walkthrough used the local BTS drawing route linked above.
[MolSysSketcher Forgejo #4](https://git.uibcdf.org/MolI/molsyssketcher/issues/4)
tracks the provider handoff and feedback.
The plan ledger stands at 20 done / 11 partial / 2 todo.
[Forgejo #124](https://git.uibcdf.org/MolI/sabueso/issues/124) owns this work.

The [saved-reading picker correction](evidence/interactive_reading_upload_checkpoint_20261123.json)
opens the public 18.7 MiB BTS workspace in a fresh Qt session. Saved-reading
uploads use the native 64 MiB encoded ceiling, with the existing separate
decoded limit. Card and Deck inputs use 16 MiB. Malformed and oversized inputs
preserve the current reading and temporary reference.

The [workspace reopening follow-up](pending_proposals/interactive_workspace_cost_0160.md#reopening-the-public-bts-workspace-2026-11-23)
reduces that fresh Qt opening observation from 50.9 to 41.2 s. The shared
original verifier now receives the input after one decode and parse.
The [selection-target follow-up](pending_proposals/interactive_workspace_cost_0160.md#reuse-the-selection-target-within-each-saved-view)
removes repeated resolution of the same target within a saved view. Qt opened
the same workspace in 40.8 s in a single fresh observation.

The [interim issue recovery plan](ISSUE_RECOVERY_PLAN.md) is complete at local
scope. The [local issue review](ISSUE_RECOVERY_INVENTORY.md) records the
disposition of the 53 identified references and the 17 partial comment threads.
The final batch adds verified Forgejo follow-ups for HTTP response admission
and historical Card validation. Original import remains pending GitHub access.

## Maintainer pause and retirement — 2026-11-20

Product work paused after migration, cleanup and the final resource audit.
The [pause/restart handoff](PAUSE_HANDOFF_20261120.md) records the restart order,
local archive locations, ignored-data backup limits and the next bounded task.
The supplementary archive preserves all 25 reviewed legacy original/reference/
metadata path bindings in this workspace, including eight protected saved
originals previously left only in old scratch. The
[pause receipt](evidence/pause_checkpoint_20261120.json) records the audit and
hash checks.

Subsequent authorized maintenance fully removes `~/repos@uibcdf/sabueso` after
fresh byte verification, preservation of old local branches and complete locally
present Git metadata, and confirmation that retained Git databases do not borrow
its objects. The maintainer explicitly accepts deprecated-environment impact and
an exception for identified old sessions; no process is terminated. After removal,
all 56 molecular Qt checks, inert original-workspace reading and current editable
imports pass. See the [retirement receipt](evidence/legacy_retirement_checkpoint_20261120.json).

## Forgejo restart — current development workspace

The maintainer resumes internal development through Forgejo and selects
`MolI_dev@3.14`. The [current handoff](FORGEJO_HANDOFF_20261119.md) owns the received
Git history, local resource inventory and environment qualification. The legacy
implementation `5fc23eb53b6b8aec66698328e5dce73c2fb7241a` and pause checkpoint
`c550efb754b5af0a041041baa3216cd203b3523a` retain their identities alongside
Forgejo's issue-migration commit `132c2ca6`. Original scientific/native producer
records remain unchanged. GitHub is not contacted or used for publication.

The working [Forgejo continuation](https://git.uibcdf.org/MolI/sabueso/issues/124)
is a new forward-looking thread, not a reconstruction of missing historical
issues. It now tracks the reference reading and prepared researcher review.
The main ledger stays **20 done / 11 partial / 2 todo**; acceptance, provider
integration and hosted/release gates retain their separate scope.

Receiving in `MolI_dev@3.14` passes all **215** selected application/launcher
cases through a complete published-receptor stream, **29** actual normal-close
Qt checks, **56** public TcTIM/1TCD molecular Qt checks and fresh inert reopening
of the genuine pre-change public workspace. Molecular correspondence remains
explicitly unestablished; these local checks use software rendering.
The 37 protected local-only inputs retain their verified delivery inventory.
The [receiving record](evidence/forgejo_relocation_checkpoint_20261119.json)
keeps current-cohort outcomes separate from the historical fixed-prefix checks.

The maintainer-authorized November 20 legacy cleanup removes **672** disposable
targets (about **63.86 GiB** logical data), preserving the old Git head/tracked
source, useful records, eight receipt-bound saved originals and all 37 protected
fixtures. That cleanup initially retained old code/history; the subsequent full
retirement above preserves them through current copies and local Git archives. See the
[cleanup receipt](evidence/legacy_cleanup_checkpoint_20261120.json) and
[retention details](FORGEJO_HANDOFF_20261119.md#authorized-legacy-scratch-cleanup--2026-11-20).

## Next product objective: interactive exploration in 0.16.0

The [workspace-close increment](pending_proposals/interactive_workspace_close_0160.md)
now exposes complete-workspace save status and guards normal Qt close with
save/discard/cancel. Failed saves preserve the reading; pending queries are
explicitly excluded from saving and discarded on close. Unchanged original
workspaces close without a user choice; signals invalidate pending callbacks
and retain bounded owned shutdown. Source/installed receiving and failed controls
are bound by the [receipt](evidence/interactive_workspace_close_checkpoint_20261116.json).
The [independent queue](pending_proposals/interactive_implementation_0160.md#provider-independent-next-block)
initially prioritized reviewing the available scientific journeys while the
visual-provider teams advanced. The later opt-in recovery increment covers
Linux host exit. Human/native-platform acceptance and broader source-bound
2D/mapped 3D remain open;
the main ledger stays **20 done / 11 partial / 2 todo**.

The [checked local explorer workspace](pending_proposals/interactive_development_workspace_0160.md)
now retains the received fixed MolSysMT source in `build/explorer-development/`
with editable Sabueso, exact source/native/dependency checks and a direct launcher.
The shared-prefix pause remains in force; canonical migration is unchanged.
[The receipt](evidence/interactive_development_workspace_checkpoint_20261116.json)
records refusal controls, eight original provider cases, twelve consumer cases
and actual Qt through the launcher. The owned workspace remains available for
historical comparison; disposable Cargo/receiving scratch retires. Application/scientific
bytes remain unchanged apart from generated version metadata. Main plan states
remain 20 done / 11 partial / 2 todo.

The [MolSysMT correction receiving](pending_proposals/interactive_model_scale_0160.md#received-provider-correction-2026-11-16-utc)
now draws unchanged **3WU2 and 5XNL**, with **38 installed Qt checks each**, using
isolated fixed source `b8c798474` for #763/#766. **106 focused and eight original
provider cases** pass; 12 consumer admission/lifetime cases receive with one
explicit loopback-permission rerun. Original identity/coordinates and alternate
observations remain represented. [The receipt](evidence/interactive_mmcif_fix_checkpoint_20261116.json)
records about 2.91/3.13 GiB peak summed RSS and exact source/artifact scope.
Shared sources/environment stay unchanged; this does not establish a published
provider minimum, mapped Card identity or broader scaling/platform acceptance.

The [MolSysSketcher consumer handoff](pending_proposals/interactive_2d_component_0160.md)
records the original provider request in [GitHub #6](https://github.com/uibcdf/molsyssketcher/issues/6)
and first actual Qt receiving: **27 checks over twelve frozen real-RDKit-prepared
controls** pass through a private packed experimental ESM artifact. Two independent
views receive pointer/keyboard, wheel/drag, context, replacement and disposal.
[The receipt](evidence/interactive_sketcher_qt_checkpoint_20261116.json) binds
source, package, failed launches and resource scope. This remains a separate
developer probe; actual source-Card integration, Interaction View, 3D correspondence,
supported delivery and adoption stay open. Product runtime bytes are unchanged.

The [reading-position increment](pending_proposals/interactive_reading_position_0160.md)
now starts fresh readings at their heading and restores matching parent scroll
and keyboard control on return. The transient, bounded cache distinguishes native
Card pins, Deck occurrences, pages and retained history; it is never saved as
Knowledge. Actual installed Qt controls cover source/Back, second-page return,
repeated original Deck entries and focus retained by a user typing during a pending
response. [Its receipt](evidence/interactive_reading_position_checkpoint_20261115.json)
separates earlier Python-gate payloads, final artifact/Qt receiving and failed
baseline controls. Native original readings and the live model remain intact.
This closes the local scroll/focus follow-up without changing the main ledger
or supplying human accessibility, supported mapped 3D, chemical 2D or version acceptance.

The [reading-navigation increment](pending_proposals/interactive_reading_navigation_0160.md)
now wraps long source headings, preserves complete titles in a keyboard disclosure
and exposes every older backend-retained history point beyond the five recent
buttons. Indexed source/view/result/text and parent Back remain exact; no native
reader, schema, scientific value or provider changes. **210 source application/
package-data cases and 207 copied installed runtime cases pass** through complete
published-receptor streams. Final native Qt profiles and exact artifact/original
compatibility are bound by [the receipt](evidence/interactive_reading_navigation_checkpoint_20261115.json).
The [twenty-journey inventory](pending_proposals/functional_inventory_review_0160.md)
starts S6.3 reconciliation, retaining actual mapped-3D/2D, human, workload and
#192/#194 decisions. S6.3 is now partial, so the main ledger has **20 done,
11 partial and 2 todo**; this is no version acceptance or release claim.

The [larger-model/longer-session increment](pending_proposals/interactive_model_scale_0160.md)
receives **twelve cycles and 32 checks over 611.49 s** in the noneditable
installed 1TCD control, peaking at **3.54 GiB** with about 41 GiB minimum host
available. Per-process OS observations locate the largest retained-memory change
in grouped WebEngine workers without diagnosing a leak. Two larger public
mmCIF inputs, 3WU2/5XNL, fail direct provider conversion before rendering;
[MolSysMT #763](https://github.com/uibcdf/molsysmt/issues/763) owns the reproduced
entity-index collision. An actual Qt 3WU2 failure-isolation journey passes six
checks, preserving Knowledge/source access. The receiver now detects terminal
provider failure promptly. Five memory-observer, twelve molecular Python and
four Node controls pass. [Its receipt](evidence/interactive_model_scale_checkpoint_20261115.json)
records unchanged shipped runtime/wheel/provider identities, successful and failed
scopes and remaining limits at that original cohort. The correction receiving
above adds positive larger-model journeys; S5.5/S6.2 remain partial. The historical
ledger at the first scale checkpoint was **20 done, 10 partial and 3 todo**.

The [extended model observations](pending_proposals/interactive_model_lifetime_0160.md#extended-bounded-observations-2026-11-15)
now receive two sequential noneditable installed profiles, with **eight runtime
cycles and 32 checks each**, twelve layout cycles, two 60 s idle windows and
per-cycle closed/opened resource observations. Public 1TCD and an explicitly
unrelated AlphaFold Q8WZ42 fragment peak at about **3.41/3.54 GiB** with a second
independent Qt view retained. No owned process or captured-model directory remains
after shutdown. RSS retention is quantified and remains unclassified; finite
windows neither prove nor exclude a leak. Four Node launch/log controls and twelve
existing molecular Python cases pass. The receiver now fails promptly on early
owned-child exit and bounds each child's output to 256 KiB. Shipped runtime/SOURCE
bytes are unchanged, so the earlier received wheel is reused after hash checks.
[The receipt](evidence/interactive_model_stability_checkpoint_20261115.json) keeps
Viewer `0dcdd6ce` / MolSysMT `6deb0200`, the source pilot, installed observations
and resource limits distinct. S5.5/S6.2 and supported provider/human acceptance
remain partial; the main plan still has **20 done, 10 partial and 3 todo**.

The maintainer has assigned **MolSysSketcher** to a separate development team.
Its local repository contains the staged design and first finite experimental
TypeScript molecular surface, with molecular and interaction views as equally
important pillars and chemical science delegated to qualified providers. This
supersedes the earlier renderer-comparison direction. The isolated Qt receiving
above does not adopt a supported product dependency or qualify Interaction View.
Sabueso continues independently on workspace durability, performance and
researcher navigation. The [consumer handoff](pending_proposals/interactive_2d_component_0160.md)
retains exact source/input mappings, read-only exploration and provider lifecycle
as prerequisites for future 2D integration. Shared coordination stays under
[MolSysSuite #199](https://github.com/uibcdf/molsyssuite/issues/199); Viewer #368
owns the separate supported 3D correspondence. S4.3 and the 20 done / 10 partial /
3 todo main-plan counts remain unchanged.

The [guarded workspace composition increment](pending_proposals/interactive_workspace_cost_0160.md)
now prepares unchanged native packets in memory and independently verifies the
complete final envelope before atomic publication. The matched public workload
saves in **57.93 s versus 94.28 s** (38.6% less time), with reopening unchanged at
about **29.7 s**; sampled backend RSS rises from about 0.39 to 0.45 GiB. Instrumented
Card receiving calls fall from 14 to 5. No original verifier or public validation
bypass is introduced. **648 native and 208 application cases pass**, plus 207
noneditable installed cases. Checkout and installed Qt each pass 14 complete
scientific-journey checks; a fresh Qt process and a headless installed reader also
receive the genuine pre-change workspace. [The receipt](evidence/interactive_workspace_composition_checkpoint_20261115.json)
binds exact bytes, original identity controls, artifacts, failed/interrupted
receivers and resources. S6.2 and its workload-budget/human acceptance stay open;
the initial [diagnostic receipt](evidence/interactive_workspace_cost_checkpoint_20261115.json)
retains its earlier scope.

The [owned molecular lifetime increment](pending_proposals/interactive_model_lifetime_0160.md)
adds explicit runtime close/reopen from the unchanged initial capture, fixed
admitted origin, fresh capabilities, retired listeners and occupied-port
failure/retry. Three actual cycles preserve Knowledge and an independently owned
Qt renderer. This extends partial S2.4/S5.3; reopening is a fresh view without
scene/camera/selection recovery. General provider pending/background semantics,
nonempty mapped selection and supported correspondence remain open. The
[receipt](evidence/interactive_model_lifetime_checkpoint_20261114.json) owns
202 source application cases, 201 installed runtime cases and 31 actual Qt checks
each from checkout/installed wheel, plus six failed-input controls. An independent
MolSysMT update receives a separate 31-check installed native profile; source and
provider epochs remain distinct. The earlier disease summary is
[published in #154](https://github.com/uibcdf/sabueso/issues/154#issuecomment-6880506906),
and [Viewer #387](https://github.com/uibcdf/molsysviewer/issues/387) now receives
the prepared 2D capability proposal. Issue delivery does not implement depiction.
The living plan remains **20 done, 10 partial and 3 todo**, without treating those
counts as effort/readiness or claiming whole-version acceptance.

The [retained-disease checkpoint](pending_proposals/interactive_disease_associations_0160.md)
adds visible native association scope, complete finite source/identity/support
cells, literal current-page graphs and original Support. Public disease → protein
and indication → compound journeys preserve exact supplied context and repeated
Deck return through saving/reopening. Native target/drug Decks show why members
were included; compact labels keep complete original pinned references. A separate
fictitious phenotype control asserts no relationship about a real system.
Unvisited original topics remain `not_saved`; the application never calculates
missing historical scope. [Its receipt](evidence/interactive_disease_associations_checkpoint_20261113.json)
owns **196 source application cases, 195 installed runtime cases, 34 actual Qt
checks each from checkout/installed wheel, 58 installed source-entry and 14
installed model regression checks**, artifact/original and failed-control receiving. S4.4 closes at the original bounded retained-presentation criterion:
the plan now has **20 done, 10 partial and 3 todo** microstages, an unweighted
count rather than effort or readiness. Chemical 2D, supported mapped 3D, broader
lifecycle/workload receiving, human/version decisions and delivery remain open.

The [referenced-record checkpoint](pending_proposals/interactive_record_queries_0160.md)
adds fresh explicit queries from exact current native links: public protein → BTS,
compound → declared disease and repeated disease → MONDO parent, with original
workspace saving and exact Card/Deck return. MONDO obsolete replacements also
remain separate choices; source-access failures have a visible summary. S4.1 and
S4.2 now close against their original bounded entry/protein-presentation criteria.
[The receipt](evidence/interactive_record_queries_checkpoint_20261113.json) owns
186 source application cases, 185 installed runtime cases, 58 actual Qt checks
each from checkout/installed wheel, 14 installed model regression checks and
failed controls. That earlier checkpoint recorded
19 done, 11 partial and 3 todo microstages, without treating counts as effort/readiness.
The [Viewer receiving handoff](pending_proposals/interactive_viewer_receiving_0160.md)
concretizes #368's model/index/event/lifetime requirements without adopting an
unsupported API or changing the provider. Mapped 3D, chemical 2D,
workload/human/version acceptance and delivery remain open; the later disease
presentation checkpoint above now closes S4.4.

The [explicit source-enrichment increment](pending_proposals/interactive_source_enrichment_0160.md)
adds researcher-selected InterPro sites or AlphaFold DB prediction records to a
fresh UniProt capture, with identity-only remaining the default. Original access
observations show their source, outcome, route and version/basis separately from
scientific coverage. Source failure is retained as failure, and saved reopening/
exact return never requery. [Its receipt](evidence/interactive_source_enrichment_checkpoint_20261113.json)
owns 154 source application cases, 153 installed runtime cases, 40 Qt checks each
from checkout/installed wheel and failed controls. Two further installed molecular
profiles pass 14 checks each, twelve layout cycles and bounded idle/active
observations, with peaks about 1.76/1.86 GiB on the software renderer. Coordinates,
mapping, arbitrary source options and automatic broad enrichment remain excluded;
S4, provider integration and human/version acceptance remain open.

The [subsequent source-candidate increment](pending_proposals/interactive_source_candidates_0160.md)
now exposes explicit UniProt candidates/alternatives and PubChem CID follow-up,
with bounded original source context and exact ambiguity return through saving.
No candidate is selected or merged by browsing. All **135 application cases**,
**134 installed runtime cases**, **32 real Qt checks each from checkout and
installed wheel**, and a **14-check model/layout regression** pass on its recorded
cohort. A genuine original workspace from `796d20e` reopens inertly and unchanged.
The form/reading-height correction fixes an observed pointer-navigation failure
when query controls occupied nearly the whole window. [The receipt](evidence/interactive_source_candidates_checkpoint_20261113.json)
owns source/artifact boundaries and failed controls; the prior core receipt below
retains its own source epoch. Broader enrichment, mapped molecular integration
and human/whole-version acceptance remain open.

The [rich presentation/whole-workspace increment](pending_proposals/interactive_workspace_persistence_0160.md)
now adds readable original overview fields/source versions, native cell cards and
tables with units, exact sequence strips, current-page relationship graphs and
breadcrumbs. Source queries run without blocking reading, with explicit
cancellation/discard and late-result adoption. Original whole workspaces retain
Card trails/pages, Deck entry/selection/history and original source-query return
points; layout, pending jobs and molecular scene remain separate. The public
P52270 → source-bound BTS → native activity → original assay/full publication →
exact repeated Deck return passes through saving/reopening in actual Qt and a
noneditable installed diagnostic wheel. The [source-bound receipt](evidence/interactive_rich_workspace_checkpoint_20261113.json)
owns qualification and failed controls. The new [human review materials](pending_proposals/interactive_researcher_review_0160.md)
are prepared; actual reviews and workload budget agreement remain open. Native
capture-order restoration and atomic/private bootstrap cleanup correct two
defects exposed by this work without changing scientific rules or Card formats.
All **793 distinct selected source cases** and **123 installed runtime cases**
pass through the pinned published receptor with verified complete streams.
Eight current-wheel native profiles receive nature-specific presentation,
source/query history, molecular layout regression, scientific source/Deck return,
independent startup and controlled service-loss/restart. A pending synthetic
query closes with its service in about 2.24 s. Latest mixed-workspace save/reopen
is about 84/25 s on its two-CPU profile; no workload budget is accepted by these
observations. Initial capacity, source-only 64 MiB admission and receiver-race
failures remain explicit in the receipt. This is selected changed-source
receiving, not a new full-suite, platform, hosted or candidate claim.

The first optional **Qt Card application is implemented**: blank/file entry,
scrollable topics, local search, source/item navigation, exact Back, finite
complete-text pages, save/reopen and float/reset controls. The
[S1 receipt](evidence/interactive_card_app_checkpoint_20261113.json) records 118
selected integration passes, the final 43-case application/package/dependency
gate, compiled assets/source packaging and eleven actual Qt checks each from
the checkout and an installed unpublished wheel. Original-body upload preserves
numeric types and quantity seals. The subsequent [Deck receipt](evidence/interactive_deck_checkpoint_20261113.json)
adds native captured Deck exploration and the Qt Deck workspace: 76 selected
passes and eleven real Qt checks each from checkout and installed wheel. Exact
Deck return retains filters/order and repeated occurrences; #197 corrects unknown
envelope admission. The [entry receipt](evidence/interactive_entry_checkpoint_20261113.json) adds
explicit UniProt/PDB/SMILES/disease-ID entry, source-decision inspection and exact
query return: 73 selected passes and twelve real Qt checks with public fixtures
and actual fixture clients. Its earlier requests-only network guard did not
intercept native urllib; the corrected guard and twelve-check Qt rerun are
recorded in the molecular receipt below. No live request was observed.
Interrupted full-suite attempts are not passing qualification.
[Original-file receiving](evidence/interactive_original_file_checkpoint_20261113.json)
adds file-selected original reading: 124 integrated cases and thirteen actual Qt
checks pass, with plain/gzip/zstd and inert quantity/type controls. S5.1 is complete
at Card-reading scope; original Deck persistence is received below and query persistence is now received in the whole-workspace increment above, while presentation-only
layout persistence is received below.

The [experimental molecular product receipt](evidence/interactive_molecular_checkpoint_20261113.json)
adds an opt-in live MolSysViewer panel with explicit unknown Card correspondence.
Eighty-four selected cases, eleven actual molecular Qt checks each from checkout
and an installed unpublished wheel, six failed-model checks and the twelve-check
corrected source-entry journey pass. Float/reset
retains the viewport and camera and returns panels to the main grid. Initial
input byte caps do not bound parsed model RAM; the digest is not current model
identity. Viewer #368, mapped navigation, panel close/reopen/recovery, varied
workloads and independent acceptance remain open. No public GUI, native-platform
or stable embedding qualification is claimed.

The [presentation checkpoint](evidence/interactive_layout_checkpoint_20261113.json)
adds explicit layout save, startup restoration and default reset, with 100
selected application/resolver/package cases. Actual Qt receives original-reading
continuity, floating placement, live-model saving and missing-model/unknown-format
fallbacks. S5.2 is complete at layout-only scope: the saved presentation contains
no Knowledge, query history, model/camera or provider token. Original Deck, query and scene recovery have separate scopes; Deck-selection recovery is received below. The floating-container assertion is
strengthened and its earlier limitation is retained explicitly.

The [cross-member checkpoint](evidence/interactive_cross_member_checkpoint_20261113.json)
now supplies every original Deck Card to the native context readers without a
second capture. The new delta passes **565 distinct selected cases**, with
integrity-verified receptor records. Public MONDO child → supplied parent → original source → saved
Card reading → exact Deck return passes, including missing-parent and repeated
entry controls from checkout and a separate installed-wheel environment.
The installed model/layout regression also passes. Entry occurrence and current
focal Card stay separate. Equal
names/sequences never supply identity; revisions remain explicit choices.
At that checkpoint S3.4 remained partial; original Deck-selection persistence is now received below. Existing Card formats/rules and provider implementations are fixed.

The [original Deck reading receipt](evidence/interactive_deck_saved_checkpoint_20261113.json)
adds versioned independent saving/reopening with unchanged native Card bundles.
Complete metadata, ordered/repeated/anonymous inputs, distinct revisions and exact
selection/order/Back survive; the Qt file also restores metadata mode, pages and
nonlinear Deck history. The 439 distinct selected cases pass; actual checkout (14 checks), separate-process startup (17) and noneditable
installed-wheel (17) routes pass, with fresh inert receiving outside the checkout.
S3.4 and S3 are delivered at this bounded Deck-selection scope. Focused Card UI
history, source-query history, layout and molecular scene retain separate meanings.
Unvisited science stays `not_saved`; large-Deck component duplication remains a
measured-workload follow-up under #153. Selected/current-source results do not
replace final full/candidate or hosted gates.

The [complete frozen baseline receipt](evidence/interactive_integrated_baseline_20261113.json)
receives all **10,059 collected offline nodes** at `e64c2ec`: **10,049 passed,
10 intentional local-only native-input exclusions, zero failures**, and eleven
expected fixture warnings. Eight disjoint completed invocations have verified
receptor integrity and an exact collection union; interrupted records were not
counted. Only the unfinished group was repeated after an elapsed ceiling.
The later molecular/layout code at `55f3b97` has separate 100-case, actual Qt and
installed-wheel receiving. This is not a monolithic run of the later source or
hosted/native-platform qualification. The root editable/headless environment and
protected inputs remain intact.

The [living 0.16.0 implementation plan and checkpoint](pending_proposals/interactive_implementation_0160.md)
owns granular stage/microstage progress, completion criteria, evidence and the
next action. S0 architecture/feasibility and the first S1 Card application are
complete within their explicit scopes. Supported mapped molecular integration, richer entity-specific journeys
and scene recovery and broader lifecycle receiving retain explicit product work. Richer entry/candidate and chemical depiction work remains; original query recovery is now received above. Update that plan and this summary together as
implementation advances; preserve experiment versus product qualification.

The maintainer selects **PySide6 + QWebEngine** for the 0.16.0 desktop host,
with a portable web workspace, separate Python backend and provider-owned live
MolSysViewer adapter. The [decision](DECISIONS.md#select-pyside6-and-qwebengine-for-the-0160-explorer-2026-11-13)
closes the exploratory host comparison. Electron and Tauri remain alternatives,
not parallel product implementations. Reuse existing provider Rust capabilities;
continue qualifying the implemented explorer slices and their lifetime/mapping
boundaries. Exact dependency versions, packaging/native qualification and a
public GUI remain separate work.

The [graphics/scale follow-up](pending_proposals/standalone_gpu_scale_20261113.md)
now receives all three hosts at 63,728 synthetic atoms and 32 identical structures:
seven scale checks each, exact 24,471,552 coordinate bytes in two chunks, and
public Movie draw barriers for indices 0/31/0. Qt/Electron identify NVIDIA
ANGLE/Vulkan under owned Xvfb; Tauri has owned NVIDIA contexts with a masked
WebGL label. Summed-RSS peaks are 2.46–2.62 GiB, with no final owned survivors;
these single, different profiles do not establish a performance/thermal ranking.
Original Card/input bytes and unadmitted synthetic mappings stay protected.
The accepted integration-risk order is Qt, then Electron, then Tauri; it is not
a speed ranking. Existing byte copies/eager residency,
default Electron security and native/installed/future-engine receiving retain
their owner-local scope. No additional system package or provider patch is added.

The maintainer adds Tauri to the **current** Qt/Electron comparison and requests
sharing useful conclusions with MolSysViewer. The
[development probe and method](../devtools/standalone_probe/README.md) now run a
real public TcTIM/1TCD workspace with original Card/source/save/return and live
provider-owned molecular state. The [technical receipt](pending_proposals/standalone_probe_20261113.md)
records calibration scope, sandbox failures, software-renderer differences,
optional XR rejection and actual versus future WebGPU. Provider embedding request
[#368](https://github.com/uibcdf/molsysviewer/issues/368) is delivered; consolidate
host conclusions in [#276](https://github.com/uibcdf/molsysviewer/issues/276).
Tauri/Rust/Python data-plane and thermal benefits remain hypotheses to measure,
starting from the existing binary path and provider ownership. That first probe
selected no host; the subsequent maintainer decision above does. It delivers no
public GUI, new scientific API, package or platform support.
All three final profiles pass sixteen selected checks and twenty retained-panel
cycles; Tauri uses the maintainer-installed WebKitGTK runtime and closes normally.
Electron's working profile is explicitly lab-only without its sandbox. WebGPU
has no adapter in either Chromium software profile and no exposed API in this
WebKitGTK build; none of these runs qualifies native GPU performance or thermals.

The following entries describe the preceding documentation-only review; their
absence-of-execution statements apply to those earlier checkpoints.

The maintainer confirms Python backend, live MolSysViewer embedding and standalone
experience. The [latest infrastructure evaluation](pending_proposals/standalone_infrastructure_0160.md)
now contains a second critical source/primary-documentation review. It replaces
the Qt-first presumption with a same-journey Qt/Electron comparison, keeping a
portable web workspace, Python session authority and provider-owned live
embedding. React/TypeScript and Dockview remain UI candidates. Viewer already
admits injected transports; its experimental Qt factory is a complete window,
not qualified generic embedding. The provider handoff adds explicit panel
visibility/lifetime semantics. Mol* 5.4.1, published 5.13.0 and the upstream v6
prototype remain distinct; no upgrade or v6 compatibility is selected.
These are recommendations. No runtime/dependency/provider change, graphics
execution, benchmark or installed compatibility is supplied. Documentation
validation and deferred-hosted scope are recorded in the owning
[CI record](pending_proposals/deferred_ci.md). Runtime/test/dependency trees
remain unchanged from `4d7336f`; functional 0.15.0 acceptance is unaffected.

The [topic-index/panel refinement](pending_proposals/interactive_exploration_0160.md#first-layer-topic-index-and-composable-panels)
records the requested scrollable first-layer topic tiles and user-composable
molecular, graphical and text views. Horizontal/vertical orientation remains
open; the revised static sketch shows both and an illustrative floating reading
panel. Captured availability states, direct access, context-following/fixed
panels and separate layout persistence remain design requirements/proposals,
not newly delivered runtime or multi-window compatibility.
This documentation-only refinement passes root format/lint, governance, diff,
scoped links and static SVG validation/rasterized visual review. Seven local
targets, one anchor and nineteen pinned provider paths resolve. Runtime, tests
and dependencies remain unchanged from `07c40a6`.

The maintainer's [researcher experience](pending_proposals/interactive_exploration_0160.md#researcher-controlled-assistant-experience--2026-11-12)
now specifies a light UniProt/PDB/SMILES/disease entry and visually supported,
researcher-controlled Card/Deck inquiry. The static layout sketch supplies a
reviewable composition, with no live molecular model or implemented controls.
Current resolution is reused; PDB record-to-workspace orchestration, free-text
disease lookup and qualified chemical depiction/model input remain design work.
Suggestions remain optional and source/model meanings explicit. Stack selection
and a first bounded integration prototype follow this experience design.
This documentation/sketch increment passes root Ruff format/lint, governance,
diff and scoped links (seven local targets, one anchor and nineteen pinned
provider paths). SVG structure, inertness and a rasterized visual inspection
pass; these are design-artifact checks. Runtime, tests and dependencies remain
unchanged from `8602045`, with no new application or scientific-rendering result.

The maintainer accepts the [0.16.0 objective and review](pending_proposals/interactive_exploration_0160.md)
under #154/#153/#148, coordinated by #112: a bounded visual Card/Deck experience
with source/detail/return continuity and molecular representation through
MolSysViewer where applicable. The [decision](DECISIONS.md#make-interactive-card-and-deck-exploration-the-0160-product-objective-2026-11-12)
advances a bounded part of long-term stage 6; the other stages retain their owners.
The dedicated Sabueso experience, Python backend and live molecular embedding
now constrain the design; exact host/framework and provider contracts remain
under discussion before the architecture prototype and implementation.

The maintainer additionally requires infrastructure replaceability and alignment
with MolSysViewer's future direction. The [refined application proposal](pending_proposals/interactive_exploration_0160.md#refined-recommendation-and-portability-requirement--2026-11-12)
compares dedicated local hosting with notebooks/native shells and records the
provider's host-evaluation, remote, data-plane/windowing and viewport plans.
Local-browser-first hosting and the visible name "Sabueso" are recommendations;
host/framework, provider contracts and naming are not yet selected.
This documentation-only follow-up passes root Ruff format/lint, local governance,
diff checks and scoped links, including nineteen pinned provider source paths.
Runtime/tests/dependencies remain unchanged from `e06ae09`; no new rendering or
prototype compatibility result is claimed.

The read-only sibling review uses clean MolSysViewer `0dcdd6ce574d3c99483480cb38c16c1e3cc4782f`
and live issue reads. It identifies public visualization/interaction building
blocks, internal Studio patterns, an anywidget notebook transport and experimental
Qt/browser standalone surfaces. Explicit source-to-model mappings and exact
consumer qualification are still needed. No new runtime, molecular adapter,
browser/Qt observation or installed integration is delivered by this documentation
block. Root Ruff format (1,712 files), Ruff lint, local MOLI governance and diff
checks pass. New/changed links resolve to four local targets, two local anchor
references and twelve exact provider source paths. These static checks do not
replace the technical receipts below.
The accepted functional 0.15.0 milestone and separate delivery/acceptance remain
as recorded. No new release or dependency adoption is selected.

## Functional inventory reconciled — 21 rows, 821 selected cases PASS

**The maintainer accepts the functional 0.15.0 milestone.** The
[decision and exact reviewed source](evidence/functional_milestone_acceptance_20261112.json)
bind the 21-row scope, 821 selected cases and explicit #192 limitation to `9af49bc`.
The functional review is closed; no new feature-sized implementation block is
identified. Independent review and delivery states remain separate below.

The [functional matrix](pending_proposals/functional_inventory_review_0150.md)
now maps all **21 required rows** to actual public topic/question routes, owning
tests and recorded evidence. No new feature-sized missing family is identified.
This reconciles implementation; it does not assert universal source coverage,
arbitrary transitions or independent scientific/usefulness acceptance.

The [current technical receipt](evidence/functional_closeout_checkpoint_20261112.json)
closes **821 distinct selected cases** in two disjoint gates (452 + 369), including
all **28 bounded MolSysMT journey cases**. Source/controller/worker/call accounting
and receptor integrity are complete, with zero warnings/skips/owned swap. Four
workers peak at 1,720,557,568 bytes RSS with the existing 16 GiB host reserve.
All 1,357 mapped code/test/configuration inputs, 931 production inputs and 52
protected originals/SOURCE files remain fixed.

The earlier three public walkthroughs and seven original saved readings are reused
with their own source/runtime observations: the exact production tree and all nine
runtime/configuration maps still match. They are not rerun or counted as new cases.
TopoMT advances seven guide files concurrently; its runtime/configuration tree,
editable origin and installed version remain unchanged. No provider is modified.

The maintainer explicitly [defers #192 for 0.15.0](DECISIONS.md#defer-grouped-ligand-investigation-flag-correction-for-0150-2026-11-12).
The bug remains unfixed, including the newly reproduced public site-summary
positive/negative overwrite. User documentation and the release draft carry that
limitation; original occurrences and historical results stay intact. No proposed
aggregation rule is adopted. #182 remains a separately tracked malformed-inner-input/
glossary-versioning concern; its stricter prototype is not adopted.

The next step is the separate milestone/tag and continued-development decision,
with remaining acceptance/qualification states explicit. The independent trial stays
after 0.15.0 and `not_reviewed`. Missing scientific, actual-agent, workload and real
consumer decisions are not supplied by these developer checks. Earlier 288/253
attempts remain incomplete; no full-source, exact-head hosted, installed-candidate,
schema-freeze, tag or publication result is claimed. Current repository automation
does not build packages on a tag push; publishing a GitHub Release can trigger
the existing package workflow, so those actions retain separate scope.
The older SDK266 CI batch has now finished: five jobs pass and nine fail across
14 jobs. It qualifies no current source; its terminal capture stays owned by #112.

<a id="immediate-priority-functional-0150-closeout"></a>

## Functional 0.15.0 closeout record

The maintainer prioritized conceptual completion and continued development over
further publication-process refinement. The
[written closeout plan](pending_proposals/functional_closeout_0150.md) now has its
accepted 21-row reconciliation and explicit #192 disposition above. The functional
review is closed. The separate milestone/tag decision and remaining delivery/
acceptance retain their scope while the 0.16.0 product discussion proceeds.

The code checkpoint remains `9ab6dd7` / SDK268. Its separate post-commit gate
passes eight owning scratch-lifetime, copied-reader and workflow controls with
complete valid receptor/source/worker accounting and no warnings/skips/owned swap.
The existing raw checkpoint below owns that receipt. Both large attempts remain
incomplete, and hosted/candidate acceptance is not inferred. This priority change
modifies documentation only; no new test, workflow, source selection, schema freeze,
build, tag or publication is performed. The independent trial stays after 0.15.0.

## Windows original portability and phased CI recovery

The SDK266 hosted batch also exposes [Windows input portability failures](pending_bugs/ci_windows_original_portability.md),
Linux 3.11/3.14 aggregate-memory stops and external child-ID accounting failures.
Governance and the four public-package Ackredit pilots pass separately; no
complete passing CI result is claimed. The earlier gzip correction remains in
place. Exact corrected-head native Linux/Windows receiving remains due.

Frozen history source/metadata now retain their exact bytes under Windows Git
checkout. A real `core.autocrlf=true` control preserves all **62 files**. Archive
member helpers use POSIX names, text helpers use UTF-8 and the variant independent
reader uses the platform temporary directory on Windows. **Seven actual controls**
pass under scoped Windows path and CP1252 conventions on Linux, preserving the
scientific checks and original inputs. This is not native Windows qualification.
The approved upstream report is delivered as [pytest-receptor #54](https://github.com/uibcdf/pytest-receptor/issues/54);
Sabueso supplies explicit actual roots for its copied child clients.

The source workflow now receives the exact original selection in ordinary and
serial-heavy phases under its unchanged aggregate limits. Collection drift,
duplicates and incomplete execution fail; native assertion failures remain
failures and branch coverage combines both phases. The final **73-case** resource/
dependency/platform gate passes with no warnings/skips/owned swap. Interrupted
receivers retain their true stop identity/metrics even with missing plan JSON,
and a zero exit without a passing plan cannot qualify the run. Fresh discovery
retains all previous IDs and adds exactly eight controls: **11,527** offline cases
with local originals enabled, or **9,984** repository-input cases; 26 online cases
are excluded. Discovery executes no tests.

The [local receipt](evidence/ci_portability_phases_checkpoint_20261112.json) owns
actual representative original receiving, source epochs and discovery. The first
288-case attempt remains incomplete: its ordinary 105-case phase completes, then
empty-plan decoding loses the terminal reason. The separately disclosed 253-case
core also stops at its original 900 s elapsed limit, retaining that exact reason,
2,633,617,408 bytes peak owned RSS and zero owned swap. It is incomplete; its
ordinary 105-case phase passes separately. The core omits both entire slow
molecule modules and supplies no passing claim for those 35 cases or its unfinished
heavy phase. All 931 production inputs and 52 protected originals/SOURCE files
stay unchanged. No provider source/install, scientific default, schema or frozen
verifier changes. These selected gates and collection do not establish a new
full-current-source suite PASS, B7 acceptance or installed-candidate qualification.

Raw reports and the final checked/pushed identity remain owned by #112/#148 in
`recovered_work/checkpoint_recovery_20261106/b7-ci-portability-resource-1/`.
The grouped `[skip ci]` checkpoint supersedes the unexecuted SDK267-only recovery
request; prepare one exact-head CI/governance recovery, without retrying SDK266.
The independent trial remains after 0.15.0 and B8 stays unresumed. Dated hosted
snapshots below retain their own observation times and source scopes.

## Hosted recovery exposed a gzip parameter clock dependency

The maintainer resumes the concrete one-time manual CI/governance plan for
`14a3d1a` / SDK266. [Governance](https://github.com/uibcdf/sabueso/actions/runs/43254791958)
passes with its complete full capture verified. The separate
[CI batch](https://github.com/uibcdf/sabueso/actions/runs/43254731665) has a Linux
Python 3.12 collection failure: worker-specific gzip timestamps produce different
test identifiers. Other jobs are still running at this checkpoint; no complete
passing CI claim is made.

The [test-only correction](pending_bugs/ci_gzip_parameter_clock.md) sets `mtime=0`
in eight collection-time synthetic parameters. A forced legacy-clock reproduction
fails before correction, and the complete owning selection passes **574 cases**
afterwards with different worker clocks, no warnings/skips/owned swap, unchanged
scientific test bodies and all 52 protected originals. All 931 production inputs
stay fixed. [Fresh discovery](evidence/gzip_collection_checkpoint_20261112.json)
retains exactly the same 11,519 normal offline IDs and 26 online exclusions;
collection is not a new full-suite passing execution. Native older-minor and
corrected exact-head hosted recovery remain due; no extra run is authorized by
the first pair's consumed approval.

The [current public workload observation](evidence/current_public_workload_checkpoint_20261112.json)
passes three walkthroughs and seven separate original saved readings at SDK266.
The structural maxima are 42.676 s saving, 17.411 s reopening and 484,503,552 bytes
owned RSS, within the accepted workload-only 60 s / 30 s / 1 GiB provisional
budget. These are warm nonrandomized observations, not a general speed guarantee.
The environment now uses PyUnitWizard `0.29.5+2.gcc51c8e`; its one-file provider
delta from the earlier block and initial fingerprint timing limit are explicit.
No provider source/install is changed by this work. Scientific, broader agent/
workload and actual-consumer acceptance remain separate; the independent trial
stays after 0.15.0 and B8 remains unresumed.

Raw captures, red/green tests, actual sessions and exact source/provider records
remain owned by #112/#148/#167 under
`recovered_work/checkpoint_recovery_20261106/b7-hosted-recovery-sdk266-1/`,
`b7-ci-gzip-collection-1/` and `b7-current-workload-sdk266-1/`.

## Molecule context navigation and resaving — selected current checks PASS

Saved molecule context filtering/sorting now reuses the exact recorded display
node, recovering visited assay, citation and complete publication routes. Resaving
after replay prepares original support for new view instances without current
scientific execution; unexecuted source operations stay `not_saved`. New sessions
show the saving action permitted by their actual capabilities. Original default
wording remains versioned and unchanged through historical read/resave.

The [current correction receipt](evidence/molecule_context_display_checkpoint_20261112.json)
closes **455 distinct selected source cases**: all 450 owning/adjacent cases,
four complete SDK205/208/218 original-file controls and one outside-checkout
consumer of the complete **71-case** LIVE module. Child/repeated counts add no
distinct source coverage. All gates have complete valid receptor accounting,
stable mapped inputs and zero warnings/skips/owned swap. Peak owned RSS is
5,862,367,232 bytes, under the 10 GiB ceiling with at most eight workers.

Actual original SDK265 reading recovers all three contexts and nine publication
links, then resaves with its original text/HTML and source records unchanged.
A separate explicit `start_new()` control checks current guidance and saving from
the same public captures, retaining 33,000 nanomolar and the original source.
All 52 protected originals/SOURCE resources and participating provider maps stay
fixed. No scientific rule, Card schema or original verifier changes; #192 remains
a separate limitation. The earlier red streams and stale-policy expectation
failure are retained with their own epochs.

Fresh discovery contains **11,519** normal offline IDs and excludes 26 online
cases, retaining every baseline ID and adding exactly five. Collection supplies
no fresh full-suite PASS. The complete 11,514-case baseline below precedes this
production correction. Exact-final-SHA CI/governance, installed Linux/Windows
candidate qualification and remaining B7 acceptance stay due. The independent
researcher trial remains after 0.15.0; B8 is not resumed. Raw evidence, final
committed/pushed identity and cleanup are retained under #148/#112 in
`recovered_work/checkpoint_recovery_20261106/b7-context-display-correction-1/`.

## Complete offline baseline recovered — 11,514 distinct cases PASS

The [complete baseline receipt](evidence/pre_context_display_fix_full_checkpoint_20261112.json)
closes all **11,514** discovered normal offline cases, with 26 online cases
excluded. Native (1,553), ordinary (8,335), modern-history (1,151), original
molecule (55) and remaining history/receiving (420) cohorts have complete valid
receptor artifacts and matching controller, worker and executed node sets.
All 931 production inputs stay identical across the five phases. Exactly one
retained-writer test helper changes between `4d170ce` / SDK264 and `f4850ef` /
SDK265; all other 1,352 mapped inputs stay fixed. This is explicitly composed
coverage, rather than one identical test-input epoch. The failed earlier streams
and disk refusal remain retained with their actual outcomes.

Concurrency is 8/8/6/3/5 workers, capped at 10 GiB combined descendant-tree RSS
with native pools one and a monitored 16 GiB host reserve. Peak owned RSS is
7,892,307,968 bytes, with no owned swap. Thirteen expected negative-fixture
warnings occur only in the ordinary cohort; all cases execute without skips.
Successful scratch is removed after verified closure; originals and raw receipts
remain owned by #148/#112 for B7/candidate review.

Actual [specialist developer-agent observations](evidence/developer_agent_specialist_observations_20261112.json)
cover public structural, activity and clinical tasks. The separate
[protein-context observation](evidence/developer_agent_protein_context_observation_20261112.json)
covers seven comparative/variant/isoform/association routes. They retain prior
exposure, actor errors, source gaps and receiving limitations. These observations
expose the [molecule context display and resave defects](pending_bugs/molecule_activity_context_display.md)
after the passing baseline; the separate current-source checks are recorded above.
Neither the baseline nor developer-agent observations supplies independent
scientist/researcher or real-consumer acceptance, hosted/installed qualification
or B8 resumption. The independent trial stays deferred until after 0.15.0.

## Retained original writer — two corrected independent readers PASS

The clean `4d170ce` / SDK264 attempt closes 11,039 native/ordinary/modern-history
cases, then completes the original molecule-file group with 44 failures and
eleven passes. Its stricter guard also blocks presentation needed by the cached
historical writer. The [one-helper correction](pending_bugs/history_guard_isolation.md#original-writer-presentation-under-the-stricter-guard)
restores that presentation within the writer, retaining forbidden scientific
providers, acquisition and unretained requests. Independent receivers keep their
own strict LIVE-UI guard. No production, original input or scientific assertion
changes; the other 1,352 mapped inputs and all other module ASTs stay fixed.

The [selected receipt](evidence/original_writer_guard_checkpoint_20261112.json)
records both SDK208 and SDK205 positive files passing with independent readers,
complete valid receptor accounting and zero warnings/skips/swap. The later complete baseline above receives all
55 owning cases and all 420 remaining cases successfully. Earlier failed streams
remain unchanged; any combined passing checkpoint must disclose this test-helper
correction and preserve each phase's actual input epoch. Owners #148/#112 retain
raw evidence under
`recovered_work/checkpoint_recovery_20261106/b7-current-full-checkpoint-3/`
and the fresh continuation under `b7-current-full-checkpoint-4/`.

## LIVE and historical guard follow-up — selected local recovery PASS

The clean `88b3fb2` recovery closes its native cohort, then completes the ordinary
8,335-case group with 8,324 passes and eleven variant-test failures caused by
another temporary alias retained from a LIVE fixture. There is no resource stop.
The [wider correction](pending_bugs/history_guard_isolation.md#live-fixture-and-wider-cold-consumer-follow-up)
now receives all twelve identified materializer guards across ten consumer
families, including renamed imports, and restores their LIVE consumers.

The [current selected receipt](evidence/guard_alias_followup_checkpoint_20261112.json)
records **116 cases passing together** with four workers, no warnings/skips/swap,
complete receptor integrity and exact source/worker accounting. Fifteen overlapping
cold controls also pass outside checkout with eighteen copied modules and no data
assets. The original complete ordinary failure and the earlier test-exception
mismatch remain separate nonpassing records. All 931 production inputs and 52
protected originals stay unchanged. Full baseline recovery is now recorded above;
retain its exact head/provider/input records under #112/#148 in
`recovered_work/checkpoint_recovery_20261106/b7-current-full-checkpoint-2/`.

## Historical test isolation and input lifetimes — targeted local checks PASS

A fresh complete attempt at `f772e25` / SDK262 closes 1,553 native and 8,335
ordinary cases successfully. Its modern-history cohort then reports five
[test-isolation failures](pending_bugs/history_guard_isolation.md) and stops at
its fixed 6 GiB scratch ceiling. The incomplete stream is not full qualification.

Three historical test helpers now preload and restore their LIVE consumer aliases.
Five extracted-directory fixtures and the clinical tar reader release derived
inputs after module use; explicit debugging, failed outputs and all compressed
originals remain available. SDK243 also uses module scope. The
[targeted receipt](evidence/history_guard_lifetime_checkpoint_20261112.json) records
all **13 cases passing**, including the five affected producer cases, three
fresh-child guard controls and the complete lifecycle module. All 931 production
inputs, 52 protected originals and 65 existing core test-function ASTs stay fixed.
A cold audit of eight helpers finds no retained guard aliases after correction.
The later complete baseline closes corrected-source recovery; hosted qualification
remains pending.

The [experienced developer-agent protein observation](evidence/developer_agent_protein_observation_20261112.json)
adds supplied-protein C1/C2, partial C5 and visited C6 work to the earlier molecule
and disease observations. Original annotations, source/return routes, 1SUX context
and bounded literal values survive independent saved reading with Card construction
and network forbidden. Prior exposure, an actor navigation error and unattempted
specialist scope remain explicit; this supplies no independent review or benchmark.

Release preparation now follows the accepted post-0.15.0 independent trial and
prospective Linux/Windows platform scope. Remaining B7 review and exact candidate
gates retain their scope; B8 is not resumed. Retain the original failure, corrected
gate, cleanup and current recovery under #112/#148 in
`recovered_work/checkpoint_recovery_20261106/b7-current-full-checkpoint-1/` and
its named sibling gates.

## Independent researcher trial deferred until after 0.15.0

The maintainer explicitly moves the independent/uncoached researcher session to
after 0.15.0 publication. It no longer blocks that release, remains `not_reviewed`
and supplies no completed human acceptance. Preserve the participant material,
public preparation and worksheet. The [bounded scheduling decision](pending_proposals/researcher_acceptance_0150.md#post-0150-scheduling-decision--2026-11-12)
is owned by #148/#112; revisit it after publication and before a later acceptance
decision. Record the exact 0.15.0 source/archive and limitation at candidate
preparation; this grants no automatic deferral for 0.16.0 or later releases.

The other B7 dimensions and required source/installed Linux/Windows qualification
remain open with their existing scope. B8 selection, freeze, staging and release
remain separately authorized. This is a documentation/scheduling change; earlier
technical receipts retain their source/acceptance limits and are not relabeled.

## Named literal molecule discovery — selected local receiving PASS

Small-molecule compact catalogs now expose `chemical_identity` and
`property_context` under `molecule_literal_topics@1`. They provide literal `read`
routes to original names/identifiers, complete physicochemical records, all
relationships and separate source/rule/quality stores. Values, units, original
store ordinals and assertion references are preserved. Missing, null, empty and
malformed input shapes remain distinct; no scientific selector, method/identity
inference, Card schema or original verifier changes.

The [source-bound local receipt](evidence/literal_molecule_topics_checkpoint_20261112.json)
records the complete selected gates, actual old producer/reader and post-change
developer-agent recheck, with their distinct scope and acceptance limits.

All **337** selected access/human/saved/chemical/orientation/navigation/argument/
quantity/diagnostic cases pass. Another **23** workflow/dependency/package-data
controls pass, including one fresh outside-checkout copy of the complete **17**
new public/synthetic cases. Child/repeat counts add no distinct source coverage.
Both installed workflow routes copy and select that complete module. Actual
installed public-package and hosted qualification remain separate.
The complete existing chemical exploration, original saved-chemical and native
classification modules add **95** passing cases: **455 distinct local cases**
across the three selected gates, with no warnings, skips or owned swap.

The actual clean SDK260 pre-change producer retains its original five-topic
catalog. A fresh outside-checkout reader forbids acquisition, Card construction
and descriptor regeneration, reads/resaves its exact original observation and
then explicitly discovers the two current routes. It never appends them to the
saved original. A post-change experienced developer-agent recheck follows the
named entries to original weight/logP support, executes the exact user-guide
snippet and independently reopens that saved session. Prior exposure is explicit;
no independent usability or speed improvement is inferred. Retain producer/reader hashes, source maps, selected gate logs
and technical receiving under
`recovered_work/checkpoint_recovery_20261106/b7-literal-molecule-topics-2/`,
owned by #148/#112 for B7/candidate review. Independent researcher, scientific,
broader agent/workload/consumer acceptance and B8 resumption remain open.

## Prospective macOS support exception — Linux/Windows gates retained

The maintainer selects Linux and Windows for the development line preparing
0.15.0 while no feasible macOS qualification route is available. The
[bounded exception](pending_proposals/macos_support_exception.md) is owned by
[#194](https://github.com/uibcdf/sabueso/issues/194) and reviewed before every
later release, including 0.16.0. Restore macOS only after an agreed Apple Silicon
route and applicable source/installed-archive qualification. No 16 GiB runtime
minimum is established by the earlier proposed execution headroom.

The required source and staging matrices now cover Linux/Windows on Python
3.11–3.14. CI retains twelve pytest lanes: eight source OS/Python lanes and four
installed-public-Ackredit Python lanes, plus Ruff and coverage: fourteen jobs
total, eight source codec reports. The separate manual Mac diagnostic remains
available only for separately authorized resumption. Published 0.14.0 artifacts,
twelve-lane evidence and historical claims remain intact. No runtime, dependency,
scientific selection, shared-machine limit or B7/B8 acceptance is changed.

The [local receipt](evidence/macos_support_exception_checkpoint_20261112.json)
records all 140 selected platform/resource/dependency/staging/release/codec
controls passing, warning-fatal Sphinx and 34 Bash-body syntax checks. All remaining
Linux/Windows step bodies and all 52 protected SOURCE/original inputs are preserved.
These local checks do not supply passing hosted or installed-candidate evidence.

The central MolI registry patch is prepared separately for owner review; adoption
is pending until delivered. Exact-final-head CI/governance and exact installed
Linux/Windows candidate qualification remain due. Local checks and raw receipts
are retained under
`recovered_work/checkpoint_recovery_20261106/b7-macos-support-exception-1/`.
The earlier unchanged-matrix deferral below is superseded for future support scope.

## Current shared-provider receiving and molecule agent task — selected local checks PASS

The shared Python 3.14 workspace now supplies newer canonical editable providers.
The [current receiving receipt](evidence/current_editable_receiving_checkpoint_20261112.json)
records **166** argument, diagnostic, quantity, attribution and dependency-route
cases plus **28** actual MolSysMT structural integration cases, all passing with
no skips, warnings or owned swap. Stable runtime Python/configuration fingerprints
cover nine participating components; this selected integration does not qualify
every dependency or replace the earlier full scientific checkpoint. No public
dependency pin or provider installation is changed.

The dependency preflight exposed an omitted inventory entry for the manual
capacity workflow. It now declares reuse of the checked `test_env.yaml` closure;
the existing preflight and its complete regression module pass. No independent
runtime pins are introduced. The current gh-run-receptor also replays the original
macOS capture offline, retaining its exact run/source/attempt and failure71.

The [experienced developer-agent molecule observation](evidence/developer_agent_molecule_observation_20261112.json)
adds public C3 and visited C6 work to the earlier disease observation: chemical
representations, 260.25 dalton weight with unspecified method, logP1.11 with
ALogP metadata, original source/back routes and separate-process saved reading.
The compact literal route preserves the same values, units and assertion IDs.
The user guide now has an executable bounded field-location example for LIVE
and saved reading; warning-fatal Sphinx passes. That observation motivates the
compact chemical/property descriptors implemented at the current checkpoint above.
Extensive prior actor exposure is disclosed; independent scientific/researcher,
broader agent, workload and actual-consumer acceptance remain open.

All 52 protected SOURCE/original inputs remain unchanged. Retain exact pushed
head, selected receipts, source maps and raw observations under
`recovered_work/checkpoint_recovery_20261106/b7-current-shared-closure-1/`.
Exact-final-head hosted CI/governance and installed-platform qualification remain
due. macOS stays deferred under #194; B8 candidate/schema/staging/publication is
unresumed. No new remote workflow or issue comment is authorized by this work.

## Original macOS validation deferral and diagnostic under #194

The maintainer asks to defer further macOS validation while a feasible execution
route is identified. [Sabueso #194](https://github.com/uibcdf/sabueso/issues/194)
owns the deferred work, resource/cost decision and resumption criteria. Continue
independent Linux/Windows and B7 work; keep the macOS qualification gap explicit.
That initial deferral changed no matrix or release requirement; the later bounded
support decision above now owns prospective scope.

The approved single [diagnostic](https://github.com/uibcdf/sabueso/actions/runs/43154091218)
at `d4f0171` measures three CPU slots and **7 GiB physical RAM**. Seven samples
over **30.078 s** stay between **2.923 and 2.949 GiB available**, finally
**2.929 GiB**. The unchanged one-worker criterion requires **3.400 GiB**:
2 GiB owned RSS plus the 1.400 GiB host reserve. Every sample is below it.

The [verified observation](evidence/macos_capacity_observation_20261112.json)
binds the exact source/run/attempt, full six-member receptor capture, ZIP integrity
and uploaded artifact digest. Artifact JSON equals the logged report. Setup and
installed smoke/transport succeed, then capacity is `REFUSED` before pytest or
scratch creation. This is a measured admission mismatch, not a scientific
assertion failure or a passing matrix. No retry or additional workflow follows.

Resume through #194 after an available route, appropriate resources and actual
qualification are agreed. B7 independent acceptance and B8 resumption remain open.

## Completed hosted diagnosis and manual capacity observation — local checks PASS

The authorized `74308ba`
[CI run](https://github.com/uibcdf/sabueso/actions/runs/43134542677) is terminal:
**four successful and fourteen failed jobs**. All twelve Linux/Windows source and
installed-provider executions stop at the fixed scratch ceiling. macOS refuses
RAM headroom before pytest. Coverage publication then fails because no
`coverage-xml` artifact was produced. No interrupted pytest execution qualifies
the source or installed matrix. Governance retains its verified PASS.

The full six-member receptor capture and ZIP integrity are verified. All twelve
fresh codec reports cover Linux/macOS/Windows on Python 3.11–3.14 and decode both
original payloads byte-exact through the native reader. This closes that recorded
codec receiving observation at `74308ba`, independently of the failed full CI;
it does not qualify a later source or platform package.

The launcher now supports `--preflight-only`: observe the same CPU/RAM/disk budget
and bounded grace without creating scratch or launching pytest. A fitting budget
reports `PREFLIGHT_READY`, explicitly distinct from test PASS. Refusals retain
actual capacity; a supplied command and existing caller reports are protected.
The separate manual-only `ci_capacity_probe.yml` reproduces the macOS source
setup and retains its observation. Its one 15-minute job has no pytest execution
or coverage publication and cannot qualify CI. Normal workflows, resource
ceilings, scientific selections and runtime remain fixed.

The [local receipt](evidence/ci_capacity_probe_checkpoint_20261112.json) owns
complete guard, copied-receiving and combined branch-coverage checks, the actual
local capacity observation and all 52 protected originals. That preparation
granted no hosted execution. The later single approval, observed refusal and
explicit deferral are recorded above. No further run, retry, candidate, schema
freeze, staging or release is authorized by that preparation. B7 independent
acceptance and B8 resumption remain open.

## Original-reader scratch and a scoped agent observation — local checks PASS

Further actual `74308ba` jobs stop at the fixed 6 GiB scratch ceiling with RAM
above the reserve. A separate regression reproduces five extracted original tar
copies remaining after their modules finish: 2,612,336,640 bytes. The fixtures now
close readers and unlink only their own derived copy after its last module use.
Explicit debug retention, failed-case outputs, compressed originals, scientific
assertions, other shared fixtures and all execution limits remain unchanged.

The [local receipt](evidence/original_archive_lifetime_checkpoint_20261112.json)
records the complete five-case lifecycle module, covering all five genuine reader
factories and all three changed consumer wrappers, plus the existing copied
payload wiring control. The setups retain complete original byte/member checks.
The broader 561-case exploratory selection is deliberately stopped after
1,521.541 s as long unchanged historical saving dominates it. Its partial stream
adds no passing qualification. All 52 protected SOURCE/original files and the
scientific assertions in the six changed original modules remain intact.
Actual hosted recovery remains open; this does not repeat a full scientific suite.

The [experienced developer-agent observation](evidence/developer_agent_disease_observation_20261112.json)
records public disease definition, hierarchy versus identity, missing supplied
parent context, bounded literal machine reading and separately reopened original
source/back navigation. Extensive prior developer/maintainer-answer exposure is
disclosed; broader agent, independent researcher/scientific and real-consumer
acceptance remain pending. The observed compact-catalog discovery cost has a
local #148 proposal for review. No new issue comment or hosted run is authorized
or posted; use the completed batch's actual outcomes for consolidated recovery. B8
candidate/schema/staging/publication remains unresumed.

## Preflight capacity and bounded settling — local checks PASS

The authorized `74308ba` batch has
[verified governance](https://github.com/uibcdf/sabueso/actions/runs/43134667040).
[CI](https://github.com/uibcdf/sabueso/actions/runs/43134542677) completed with failure;
its macOS source job refused before pytest because one worker plus the host RAM
reserve does not fit. The old report omits the actual RAM/CPU capacity behind
that decision. No source test ran in that job; a transient or persistent resource
condition cannot be distinguished from that report.

The launcher now records available/physical RAM, CPU slots, required headroom and
capacity samples before deciding. It may wait up to 30 seconds before the first
launch, checking at most every five seconds; `--preflight-wait-seconds` accepts
0–60, and zero keeps immediate refusal. A physically impossible budget is refused
immediately. Persistent shortage, an owned stop request or an interrupted wait
never starts pytest. The original 2 GiB per worker, host reserve, worker ceiling,
selected scientific arguments, native pools, scratch and process-tree limits stay
fixed. This is no scientific or worker retry.

The [local receipt](evidence/ci_preflight_capacity_checkpoint_20261112.json)
records **36 launcher controls** and **three existing receiving/wiring controls**.
The latter includes the complete **96-case** copied module; child/repeat counts
add no distinct source coverage. All 52 protected SOURCE/original files remain
unchanged. Synthetic pressure sequences exercise the wait; the actual macOS
resource condition and successful hosted recovery remain unmeasured. The new
local behavior does not qualify an installed platform or the active older head.

Keep the completed batch's outcomes and consolidate the next authorized recovery
under #112/#148. No new remote run,
retry, issue comment or release is authorized by this local correction. B7
independent acceptance and B8 resumption remain pending.

## Bounded CI timeout correction — local checks PASS, hosted recovery pending

The old `3c26790` installed Python 3.13 job exceeds its four-hour execution limit;
its authoritative check annotation and complete log are retained. Python 3.12
passes the same 4,103-case public scope in 13,140.39 s. Python 3.14 separately
loses runner/server communication; its underlying cause remains unknown.

The [local correction](pending_bugs/ci_serial_execution_timeout.md) preserves all
original pytest arguments and OS/Python jobs. It requests at most three outer
`loadfile` workers, reduces concurrency for available CPU/RAM, keeps native pools
one and monitors owned descendants, host RAM reserve, scratch/disk and elapsed
limits. Failed, stopped or unfinished-child executions cannot pass. Resource
reports are retained in job logs/artifacts; original hosted timeouts stay fixed.

The [selected receipt](evidence/ci_bounded_execution_checkpoint_20261111.json)
records 26 current launcher controls and 150 representative source cases,
including original archives and outside-checkout receiving. A final three-worker
163-case gate repeats guard/codec/chemical/copied/wiring controls with combined
branch coverage; overlaps add no extra cases (176 distinct local IDs overall).
The original/archive selection has its measured two-worker scope; this is no new
full suite or three-worker all-original qualification. All production modules,
scientific rules and 52 protected SOURCE/original files stay unchanged. A larger
exploratory selection was deliberately stopped; its incomplete stream remains
nonpassing and is not used as qualification.

Recover every applicable gate on the exact final authorized head through
gh-run-receptor, including public installed receiving and twelve fresh backend
reports. The older batch retains its source and actual incomplete/failed outcomes;
it does not authorize a new head or retry. Independent B7 researcher/scientific,
actual-agent/real-consumer acceptance and B8 resumption remain pending.

## Current packing runtime — local validation

The [composed receipt](evidence/packing_full_checkpoint_20261111.json) accounts
for **11,432 distinct normal offline passing outcomes** at the unchanged packing
runtime `5ae3b1e` / SDK252. Initial complete discovery/execution has one stale
receiving assertion: its child passes 96 cases while the parent still expects 56.
Only that test function is corrected, including actual outside-checkout client
and scratch placement; its final targeted repeat passes. Independent discovery
keeps the same 11,432 IDs. All production code, originals and the other 1,348
mapped inputs stay fixed. The original 418-pass/one-failure gate is retained;
the receipt combines its unchanged passing cases with the successful corrected repeat.
All seven SOURCE resources and 45 original test-data files remain byte-identical.
The ordinary group's thirteen warnings are existing negative acquisition controls.

The receipt owns source/event/worker/phase integrity and resource/cleanup records. Ordinary/native
groups use eight workers; large histories use five/four within the same 10 GiB
owned-tree ceiling, 16 GiB host reserve and native pools one. Existing copied and
installed diagnostic 96-case results retain their narrower matching-source
scope; they are not new public/platform or candidate receiving.

The user guide now describes the delivered development profiles and distinguishes
an explicitly saved machine root from retained supported requests in observed
actual accesses. Its grammar, local links and warning-fatal Sphinx qualification
are recorded separately. The accepted bounded workload targets remain in
[DECISIONS](DECISIONS.md#agree-a-scoped-provisional-structural-workload-budget-2026-11-11).

This closes the composed local runtime checkpoint, not B7 acceptance or B8.
The original `3c26790` hosted batch retains its own scope; governance passes,
while complete CI verification is separately pending, including acquisition
interruptions. Applicable exact-final-head hosted/platform/artifact gates must
actually pass before admission or release. Independent scientist/researcher,
actual-agent and real-consumer results remain pending; B2 stays deferred and
B8 candidate/schema-freeze/staging/publication remain unresumed.

## Exact packing cache and scoped workload targets — local checkpoint PASS

The current @35/@36 writer caches exact string sizes and small typed record
digests within one packing call. Each cache is bounded to 4,096 entries;
large records keep the original path. Original collision, logical-budget and
scientific checks remain mandatory. All logical positions, stored formats,
named rules, public defaults and original source support stay fixed.

The [packing receipt](evidence/exact_packing_cache_checkpoint_20261111.json)
qualifies **181 distinct selected source cases**, including forty new frozen-byte
and refusal controls. The complete changed **96-case module** also passes outside
checkout and from a separate installed diagnostic wheel. All 918 implementation
modules and seven SOURCE resources match in wheel, sdist and actual installation;
all 45 original test-data files remain unchanged. The diagnostic package uses
`0.0.0+unknown` and shared dependencies, not a clean public or platform matrix.
The previous 11,392-case result below qualifies its earlier source; it is not a
full-suite result for this cache change.

Fresh-process ABBA observations over identical public input bytes/pins reduce
current structural saving from **56.076 to 44.767 s on average (20.2%)**.
Historical saving stays near 10 s. All eight sessions pass separate original
reading with acquisition and Card construction forbidden. Warm nonrandomized
samples do not establish general speed, memory or size savings. The maintainer
[accepts provisional targets](DECISIONS.md#agree-a-scoped-provisional-structural-workload-budget-2026-11-11)
of **60 s saving, 30 s reopening and 1 GiB RSS** for this measured structural
workload on this machine. Actual independent researcher feedback is pending.

The separately authorized hosted batch targets the unchanged reference
`3c26790`: [governance passes](https://github.com/uibcdf/sabueso/actions/runs/43072515668)
with full captured verification; [CI recovery](https://github.com/uibcdf/sabueso/actions/runs/43072436424)
is not yet claimed complete here. Neither qualifies the new implementation.
This intermediate `[skip ci]` increment retains exact-final-head recovery under
#167/#148/#112. Independent scientific/researcher, actual-agent and real-consumer
acceptance remain open. B2 stays deferred; B8, schema freezing, staging and
release remain unresumed.

## Public whole-session workload observations — bounded PASS

The [workload receipt](evidence/public_session_workload_checkpoint_20261111.json)
measures the existing three-Card, structural and protein-context walkthroughs at
clean `89bdb0a` / SDK250. All seven saved sessions reopen in separate processes
with network access, Card construction and resolution forbidden. Seventeen
immediate repeated questions keep their exact result/view bindings. Runtime,
scientific rules and the 52 protected SOURCE/original test-data files stay fixed.

With one CPU and native pools limited to one, production/reading take
15.59/9.57 s, 69.01/22.66 s and 32.22/10.83 s respectively. Sampled owned RSS
stays below 503 MiB, with zero owned swap. Saving dominates the producer cost;
the [persistence analysis](pending_proposals/card_persistence_cost.md#current-combined-public-sessions)
records individual sizes, timings and limits under #167/#148/#112.
These are instrumented, warm single observations; fixture preparation is not
separately timed and no notebook timing or scaling guarantee is claimed.
At that measurement checkpoint researcher workload feedback and useful-scale
budgets were pending. The later scoped provisional decision above covers only
the measured structural workload; other B7 acceptance dimensions remain open.
B8 remains unresumed.

## Integrated saved requests and original chemical context — local checkpoint PASS

Human-root saving now retains already executed scientific requests in their
actual access instances, including native empty outcomes. The public structural
review saves its human assembly destination and replays the initial question
through the original return trail. Molecule panels expose source-bound
representations, parent/formal-charge declarations and complete property records
with units; method attribution requires the original field scope. Missing
scientific meaning remains unknown.

New sessions explicitly record their context-presentation policies. Historical
protein, comparison, variant and sequence-change readings keep their default
text/HTML through resaving; current detached readings remain available. Unknown
owned policy values are refused. Original scientific predicates, Card schema,
defaults and production byte budgets stay fixed.

The [integration receipt](evidence/card_integration_checkpoint_20261111.json)
qualifies **11,392 distinct offline cases** against one unchanged **1,349-input
map**, with independent discovery matching actual execution. All **223 cases in
seven complete modules** also pass outside checkout against the editable source
and a separate installed diagnostic wheel. The respective five/nine process
proofs bind all 24 public input files, placement and package provenance. Copied
children and repeats add no distinct source coverage.

Wheel, sdist and actual installed files preserve all **918 implementation modules**
and **seven SOURCE resources**. All 45 original test-data files remain intact.
The diagnostic version `0.0.0+unknown` uses shared/editable dependencies; this is
Linux Python 3.14 development receiving, not a clean public installation or
candidate/platform matrix. Earlier stopped/resource-calibration epochs keep
their actual incomplete outcomes and contribute no passing coverage.

Local quality, schema/shape, registry, fixture delivery and dependency/governance
checks pass. The receipt records workflow wiring and warning-fatal documentation
checks separately. This closes the local integration checkpoint; it does not
supply independent B7 scientist/researcher,
actual-agent/workload or real-consumer acceptance. Recruitment remains pending.
The [delivery worksheet](../devtools/conda-build/release_readiness_0.15.0.md)
records B8's remaining prerequisites. B2 review stays deferred; candidate selection,
schema freeze, staging and release remain unresumed. Intermediate CI is deferred
under #148/#112 with `[skip ci]`; exact-candidate recovery must actually pass,
and missing/skipped runs are not PASS.

Earlier sections retain their dated source and receiving scopes.

## Independent researcher review kit — technical preparation PASS

The [participant documentation](../docs/content/user/researcher_review.md) now
provides a recruitment invitation, core protein/molecule/disease tasks, specialist
modules and a downloadable blank worksheet. The separate
[maintainer guide](pending_proposals/researcher_acceptance_0150.md) owns setup,
expected observations and known limitations; exposure and assistance must be
recorded rather than silently treating a trained demonstration as independent.
No researcher is designated and actual B7 observations remain pending.

The offline preparer exports three public Card inputs, original pins/file hashes,
source/runtime labels and licence notices without solving exploration tasks.
Its nonempty-output refusal occurs before acquisition. A copied client outside
checkout loads all three exact pins and exercises opening/topics, original
source/return inspection, empty recovery and saving. A separate process recovers
all three original values/source routes with Card construction and acquisition
forbidden. This is development/editable rehearsal, not installed-package,
scientific or human acceptance. All 52 protected SOURCE/test-data files remain
byte-identical. Lint/format, Python 3.11 grammar, guide/governance and the
warning-fatal 76-source Sphinx build pass. No runtime, schema, dependency or
scientific behavior changes; no full-suite result is claimed for this scope.

The [kit receipt](evidence/researcher_review_kit_checkpoint_20261110.json) owns the
bounded source/input/rehearsal observations. The
[three closure fronts](CONTINUATION_PLAN_20261104.md#three-remaining-closure-fronts)
make the functional gaps, B7 results and B8 delivery dependencies explicit. At
that kit checkpoint the human-root/distinct-access limitation remained open.
The current integration above corrects it; the kit itself supplied no fix.
Independent scientific, actual-agent,
workload and real-consumer acceptance remain separate. B2 review is deferred;
B8/candidate/schema freeze/release remain unresumed. CI is deferred under
#148/#112 with `[skip ci]`, recoverable on the exact authorized candidate; absent
or skipped runs are not PASS. Exact committed/remote and cleanup observations
belong to the owned handoff.

The preceding orientation update is now
[published under #148](https://github.com/uibcdf/sabueso/issues/148#issuecomment-6783511779),
with exact-body readback retained locally. It does not close acceptance.

## Original overview orientation — local checkpoint PASS

The [current orientation](pending_proposals/card_orientation.md) presents curated
original protein, molecule and disease fields through `overview().orientation`,
with exact pinned value/source/version/quality locations. Text/HTML show retained
source versions and original quality scope. Null, empty, missing, malformed,
`False` and zero remain distinct. Declared support references keep their order
and duplicate occurrences; a bounded preview defers attribution when it cannot
validate the complete declaration. Full explicit orientation stays detached.
This named presentation creates no scientific finding or SourceAssertion and
changes no schema, native rule/default, Card data or saved wire.

All **432 distinct selected source cases pass in fourteen complete modules** on
one unchanged **1,344-path map**; independent collection equals execution. All
**22 copied cases pass outside checkout**, with five byte-identical inputs,
external pytest/reader scratch and five controller/worker input/import/editable
metadata proofs. All **22 cases also pass against a separate installed diagnostic
wheel** outside checkout, with five independent installed-origin/module/archive/
metadata proofs. Its dependencies remain shared/editable; the diagnostic label
`0.0.0+unknown` is not a release/candidate/public package qualification.

Wheel and sdist contain all **915 implementation modules** and all **seven SOURCE
resources** byte-identically. All 45 protected test-data files and original
capsules stay fixed. Strict separate-process readers forbid current science,
Card construction, acquisition, fixture reads and new assertion/derivation
creation. Earlier setup/lookup-handle calibrations remain separate from final
qualification; original addresses now use typed captured locations.

The [receipt](evidence/card_orientation_checkpoint_20261110.json) owns hashes,
resource/receiving scope and limits. Both installed workflows copy/select the
complete new module once. Local quality, schema/shape/registry, fixture delivery,
dependency/governance and warning-fatal documentation checks pass; declared
fixture cuts/conflicts remain visible. Exact committed
metadata/code, remote and cleanup observations belong to the owned handoff.

Broader B6 profile integration and independent B7 scientist, uncoached researcher,
actual agent/workload and consumer acceptance remain open. B2 review is deferred;
B8/candidate/schema freeze/release remain unresumed. Intermediate CI stays
deferred under #148/#112 with `[skip ci]`; missing/skipped runs are not PASS.

## Combined structural source review — local checkpoint PASS

The [public review](pending_proposals/structural_source_review_walkthrough.md)
connects TcTIM's original position-96 annotation with exact 1SUX chain gaps and
author numbering, all eight BTS/SO4 instances and original contact collections,
source/back routes and twelve separate assembly declaration positions. The
deliberate `[1, 96]` question keeps a coordinate gap; K/L remain unresolved and
physical membership stays `not_computed`. A separate historical session keeps
missing original annotation scope distinct from source absence. The full linked
structure inventory remains retained with its original receiving limits.

All **132 distinct selected source cases pass in seven complete modules** on an
unchanged **1,342-path map**. Independent collection equals execution. All **four
new copied cases pass outside checkout**, with six byte-identical copied inputs,
external pytest/script scratch and five controller/worker placement/import/
editable-metadata proofs. Strict independent reading forbids current science,
Card construction, acquisition, fixture reads and MolSysMT imports. Complete
finite literal reads retain values/units; the assembly agent page retains the
same selected cells and original support as the human view. CP1252 parent I/O
with an explicit UTF-8 child wire is a portability control, not Windows receiving.

That checkpoint saved its finite assembly agent request as root, as the
existing 1TCD example does. The current integration instead saves the human
assembly destination and retains its observed machine requests. An earlier human-destination-root
calibration did not recover that distinct original access request; its observation
then had no isolated cause. The current request-retention report explains and
corrects it without promoting the earlier calibration to qualification.
The maintainer-approved [report is published in #148](https://github.com/uibcdf/sabueso/issues/148#issuecomment-6782871860),
with exact-body readback; publication does not establish a general architectural diagnosis.
The [receipt](evidence/structural_source_review_checkpoint_20261110.json) records
scope and limits. No runtime module, dependency metadata, Card schema, scientific
rule/default, production byte budget or original input changes; all seven SOURCE
resources and 45 protected test-data files remain byte-identical.

Lint/format, guide/governance, fixture delivery and the warning-fatal 75-source
Sphinx build pass. Both installed routes copy/select the complete new module and script; local
editable receiving does not qualify a clean installed artifact or hosted/platform
gate. Explicit participant tasks prepare independent review without supplying it.
B2 review is deferred; broader B6 orientation/transitions and B7 independent
scientist/researcher/actual-agent/workload/consumer acceptance remain open.
B8/candidate/schema freeze/release remain unresumed. Intermediate CI stays
deferred under #148/#173/#112 with `[skip ci]`; missing/skipped runs are not PASS.
Exact committed metadata/code, remote and cleanup observations belong to the
owned handoff.

## Combined protein review and current saved catalogs — local checkpoint PASS

The [public review](pending_proposals/protein_context_review_walkthrough.md)
connects seven existing B6 routes across TcTIM/Q4DV43 and HsTIM: comparative
records, explicit sequence/knowledge differences, variants, isoform/tissue usage,
sequence annotations and biological associations. Human and complete finite
agent requests retain values, units, states and original support. Two saved
sessions reopen in separate processes with current science, Card construction
and acquisition forbidden. Explicit participant tasks prepare B7; no researcher
or scientific acceptance is inferred from the script.

The integration fixes two real save refusals: a displayed sequence-source link
was treated as a link click, and a current protein target menu was checked against
a pre-B6 17-route catalog. The latter also fails on isolated unchanged parent
`cd98ad6` / SDK245. Current @35/@36 binds complete SDK243 menus and original
molecule/target/source/navigation context; explicit earlier session formats keep
their receiving choice. Source-owned lookalikes stay literal and unexecuted
science stays `not_saved`. The schema CLI also now exits 1 for path mismatches;
seven subprocess controls preserve aligned and wildcard behavior.

All **852 distinct selected source cases pass**: **24 complete modules plus one
explicit installed-payload wiring case**, on one unchanged **1,341-path map**.
Independent collection equals the disjoint executed union. All **22 copied
cases pass outside checkout** with 22 byte-identical inputs, external process/
pytest scratch and five controller/worker placement/import/metadata proofs.
They include the complete three new modules and the exact formerly failing
molecular/Bio route. UTF-8 subprocess communication is tested with inherited
CP1252 I/O. This is editable receiving, not clean installed/platform qualification.
One source warning identifies the declared partial STRING fixture; static shape
checks retain their existing cut/conflict notices.

The [receipt](evidence/protein_context_review_checkpoint_20261110.json) records
scope, hashes, source groups, baseline reproduction and limits. All seven SOURCE
resources and 45 protected test-data files remain byte-identical; no Card schema,
scientific rule, published default or production byte budget changes. An earlier
expanded failing epoch was stopped and remains unqualified; two full nested
legacy payload rehearsals remain pending expanded scope. Code/guide/governance/
workflow/static checks and the warning-fatal 75-source Sphinx build pass.
Committed metadata/code, remote and cleanup observations belong to the owned
handoff.

B2 review remains deferred; broader profile completion and B7 independent
scientist/researcher/agent/workload/actual-consumer acceptance remain open.
B8/candidate/schema freeze/release remain unresumed. Intermediate CI stays
deferred under #148/#112/#193 with `[skip ci]`; missing/skipped runs are not PASS.
The maintainer-approved concrete reports are now published in
[#148](https://github.com/uibcdf/sabueso/issues/148#issuecomment-6782367677) and
[#112](https://github.com/uibcdf/sabueso/issues/112#issuecomment-6782369822), with
exact-body readback recorded locally. Their publication does not close acceptance.

## Independent knowledge-comparison saved reading — local checkpoint PASS

Logical `sabueso.card_exploration@35` / shared @36 independently reads all **37
unchanged SDK243 originals**. It preserves 22,929 observed views, 4,352 actual
access instances, 579 finite compact requests and 1,410 pages. Frozen native @2,
knowledge state/source declarations, typed selection, presentation and navigation
retain original values/units, every candidate/state occurrence, map pairs and pins,
source/alternative/conflict context and exact source/back/question boundaries.
Current human/source/agent saving and observed new question catalogs are enabled;
unexecuted operations stay `not_saved`. Earlier meanings and originals stay fixed.

All **2,592 distinct selected source cases pass in 74
complete modules** on one unchanged 1,338-path map. Independent discovery
equals the disjoint executed union. All **89 copied file/LIVE cases pass outside
checkout**, and all **58 complete saved-reader cases pass against a separate local
diagnostic wheel** on Linux/Python3.14 with the shared dependency environment.
Each receiving route has five controller/worker origin/input proofs. The wheel
and sdist contain all 914 implementation modules and
seven SOURCE resources byte-identically. Copied/diagnostic repetitions add no
distinct source coverage; these are not candidate/public/OS-matrix gates.

Production byte budgets stay fixed. Exhaustive archived public callers declare a
2 GiB logical test allowance; an ordinary public save/read uses defaults. Implicit
literal support preparation covers the saved root/origin trail and scientific
rows, while every observed view stays stored. This avoids blanket expansion of
unexecuted literal support. Current nonempty bioactivity crossings and older
co-retained variant/sequence/protein profiles preserve their owning meanings.

The [saved receipt](evidence/knowledge_comparison_saved_checkpoint_20261110.json)
owns source/resource/receiving scope and earlier red/stopped epochs. The coverage
property now states `not_evaluated` retained-input scope without adding members to
original wires. [#193](https://github.com/uibcdf/sabueso/issues/193) remains the
published default-integrity report; additional local report drafts stay internal.
Broader B6/B7 acceptance, expanded historical scope and exact-candidate/hosted/
installed platform gates remain open. B2 review is deferred; B8/release unresumed.
CI remains deferred under #148/#193/#112 with `[skip ci]`; exact committed metadata,
code/remote and cleanup observations belong to the final local handoff.

## Clean SDK243 knowledge-comparison original — local checkpoint PASS

The [genuine original](evidence/knowledge_comparison_live_original_20261110.json)
captures all **37 complete public/synthetic cases** from clean `f6d8e4a` / SDK243
before independent comparison saved reading. It preserves **22,929 actual views**,
**4,352 distinct access instances**, 579 finite compact requests and 1,410 pages.
Typed values and units, every duplicate candidate/index, exact caller maps and
unavailable scope, original support/alternatives/conflicts, full relationships,
source-owned lookalikes and actual source/back graphs remain literal. Human-only
and machine-only observations stay separate; unexecuted topics remain unexecuted.

Inputs were prepared once. Four bounded independent batches use identical input
bytes and all 1,318 original source hashes; each observed case executes the shared
native comparison once. Capture takes 137.83 s at 943,546,368 bytes peak combined
RSS, with zero monitored network/acquisition/Card-reconstruction/assertion-creation
attempts. Every batch member is checked before byte-preserving assembly. SDK-free
verification checks all 27,361 members and every declared source/input/occurrence/
view/access/request binding, with zero unreferenced value members. The immutable
capsule declares its complete decoded test-ensemble scope; production budgets stay
fixed.

All **412 selected source cases pass** in 10 complete modules on one unchanged
1,313-path map, including the 42-case original and all prior native/LIVE/protein
original/history/saved/argument controls. All **42 copied original cases pass**
outside checkout with two byte-identical inputs and five controller/worker
placement/metadata-origin proofs. A fresh child verifies an actual public case
with SDK imports and network forbidden. Both installed routes copy/select the
complete module and capsule once; hosted and installed qualification remains open.

The native integrity report is now [published as #193](https://github.com/uibcdf/sabueso/issues/193).
The producer implementation, old original capsules and six SOURCE resources stay
fixed. Next implement independent frozen comparison reading, coherent alteration
refusal and exact actual-origin/finite-request preservation before enabling new
comparison saving. B6/B7 acceptance, expanded historical scope and exact-candidate
gates stay open; B2 review is deferred and B8/release unresumed. Final committed
metadata/code/remote and owned cleanup proofs belong to the local handoff.

## Cold-import test guard isolation — follow-up local checkpoint PASS

The [guard follow-up](evidence/knowledge_comparison_guard_checkpoint_20261110.json)
closes a test-order failure exposed by the exact committed-code check. A temporary
historical-reader guard could be copied into a late-imported LIVE sequence adapter
and survive restoration. Consumer adapters and their provider aliases are now
preimported through the presentation boundary, explicitly guarded and restored. A fresh-child regression proves both
that guarded LIVE entry points remain forbidden and that actual sequence, variant
and native @2 knowledge questions work afterwards. Production code, all immutable
originals and frozen resources are unchanged.

All **2,371 distinct selected source cases pass** in 71 complete modules: the
370-case owning follow-up and the unchanged 2,001-case adjacent base. The only
source-map delta is this owning historical test module, outside the adjacent
selection and its test imports. Fresh collection equals the exact executed union.
Prior 83 copied cases and diagnostic 892-module/six-SOURCE content proofs retain
unchanged inputs and production bytes; they add no new copied or installed claims.
The earlier failed committed gate and cold-instrument calibration remain explicit.
Final committed metadata/code/remote checks belong to the local handoff. Continue
with a clean producer original, then independent comparison saved reading. B6/B7
acceptance, expanded historical scope, exact-candidate hosted/installed gates and
B2 review remain open or deferred; B8/release stays unresumed.

## Typed knowledge and supplied-map LIVE comparison — local checkpoint PASS

The new [knowledge comparison profile](pending_proposals/card_knowledge_comparison_exploration.md)
shares explicit `card_knowledge_diff@2` results between `knowledge_differences` and
compact-agent `comparative_context` mode `knowledge`. Exact supplied captures,
typed values and units, complete duplicate candidate groups, original field/source
support, full relationship records and repeated state rows remain inspectable.
Caller maps retain exact pairs and both input pins; unavailable axes, uncertain
boundaries and incomplete correspondence stay explicit. No acquisition, alignment,
Card reconstruction, identity merge or SourceAssertion creation is performed.
At this checkpoint the native default was @1. The [later change](#native-knowledge-comparisons)
preserves explicit @1 and all older saved meanings.

All **2,370 distinct selected offline cases pass** in 71 disjoint complete modules
on one unchanged 1,311-path map: 369 owning/native/argument/original/history/saved
cases and 2,001 adjacent cases. Independent collection equals the exact executed
union. All **83 copied new owning cases pass outside checkout** with five
byte-identical public inputs and five controller/worker placement/import proofs.
The diagnostic wheel/sdist contain all 892 implementation modules and six frozen
SOURCE resources byte-identically. These are source/copy/content checks; installed/
hosted/scientific/human/workload/consumer qualification remains separate.

Saving the new comparison or an observed new question catalog refuses before file
creation until a clean producer original and independent reader qualify it.
Existing-mode sessions without that new catalog/result and unrelated literal
sessions retain their capability; captured Card export stays available. An
uncited alternative never becomes selected field support. Source routes, bounded
escaped previews, typed selection and atomic compact deferral pass their controls.
A temporary receiving guard is now preimported/restored correctly so it cannot
poison later LIVE annotation helpers; this was test instrumentation, not a
provider defect. Earlier red/stopped epochs remain excluded from qualification.

The [LIVE receipt](evidence/knowledge_comparison_live_checkpoint_20261109.json)
owns exact source/resource accounting and limits. Synthetic default-@1 value and
candidate-order loss also appears in the 0.14.0 source lineage; real-source
prevalence and clean installed-release impact remain unverified. Its concrete
owning-issue report is [published in #193](https://github.com/uibcdf/sabueso/issues/193). The preceding saved-profile report is
[published in #148](https://github.com/uibcdf/sabueso/issues/148#issuecomment-6759096647).
Next capture this clean qualified producer before frozen receiving. B6/B7 acceptance,
the expanded 524-case historical cohort, and exact-candidate installed/hosted gates
remain open. B8/release stays unresumed. CI is deferred under #148/#112 with
`[skip ci]`; final committed metadata/code/remote and cleanup proofs belong to the
local post-push handoff.

## Independent protein-context saved reading — local checkpoint PASS

Logical `sabueso.card_exploration@33` / shared @34 now reads the unchanged clean
SDK239 original with private frozen input/result/selection/navigation/presentation
rules. Public human, source and compact-agent saving is enabled under unchanged
production byte budgets. All 35 actual originals preserve typed values, conflicts,
original native outputs, cells, text/HTML, question/source/back context and finite
executed requests. The new `protein_context_access_origins@1` manifest preserves
all 601 actual access instances and their aliases without merging equal focal
values. Human-only and machine-only scope stays distinct; unvisited science and
unexecuted requests remain `not_saved`.

All **2,285 distinct selected offline cases pass** across explicit base/follow-up
source epochs: 68 complete modules provide 240 owning/relationship and
2,043 adjacent cases; 2 selected historical regressions also pass. The
only source delta is the historical writer test, outside the adjacent selection;
production code stays unchanged. Each gate has a stable 1,304-path map. Independent discovery
equals the exact executed union. All **224 copied owning cases pass outside checkout**
with 14 byte-identical public/support inputs and nine controller/worker placement
and editable-import proofs. Three actual public/synthetic originals also receive
in fresh outside-checkout children. Repeats add no distinct coverage.

Fully resealed logical/shared semantic alterations are refused; unchanged controls,
none/gzip/zstd resaves, nonempty bioactivity source navigation and observed older
sequence/variant questions pass. The diagnostic wheel/sdist contain all 887
implementation modules and six frozen SOURCE resources byte-identically. A real
Linux diagnostic wheel install also receives an actual original with current
science/clients/network blocked. Its `0.0.0+unknown` fallback and inherited shared
dependencies are explicit; this does not qualify clean artifacts or the OS matrix.

The [saved receipt](evidence/protein_context_saved_checkpoint_20261109.json) owns
exact source/resource accounting, guarded scope and earlier red/changed-source
dispositions. Original capsules and older predicates remain fixed. A pre-existing historical writer
test regenerated modern menus; its original-source catalog correction preserves
all 61 menu inputs/labels across 32 SDK205/208 cases and passes two actual receiving
regressions. The interrupted expanded 524-case historical cohort remains pending
for the pre-0.15 checkpoint. Continue B6's
general knowledge/residue-map comparisons and B7 scientific, uncoached researcher/
agent, workload and actual-consumer acceptance. B2 review stays deferred, B8/release
unresumed and hosted CI deferred under #148/#112. Final committed metadata/code,
remote/run verification and owned cleanup belong to the local post-push handoff.

## Clean SDK239 protein-context original — local checkpoint PASS

The [genuine original](evidence/protein_context_live_original_20261109.json)
captures all 35 complete public/synthetic cases before independent saved reading:
4,363 actual views, 601 distinct access instances, 547 finite compact requests
and 611 pages. UniProt/IntAct, UniRef and OMA source records, explicit sequence
inputs, unavailable bases, typed conflicts and ambiguous revisions stay literal.
Human-only and machine-only histories remain separate. SDK-free checks verify every
member, declared reference, actual parent and direct-input binding. Preparation and
observation make zero network or acquisition attempts; the producer stays unchanged.

All 106 selected original/LIVE/relationship cases and all 46 copied original cases
outside checkout pass. The original has 8,565 verified members; the immutable gzip
capsule is retained before implementing the independent reader. These checks do
not qualify saved-file admission, installed artifacts, hosted CI or B7 acceptance.
This capture checkpoint preceded frozen input/result/selection and original
human/source navigation reading, now recorded by the saved-reader checkpoint above.
General knowledge/residue-map comparisons remain the next B6 increment. B2 review remains
deferred and B8/release unresumed. The qualifier fix is now reported in
[Sabueso #158](https://github.com/uibcdf/sabueso/issues/158#issuecomment-6755724900).

## Typed relationship conflicts and visible sequence outcomes — local checkpoint PASS

RelationshipStore now preserves recursively typed raw qualifier alternatives,
including `0`, `False` and `0.0`, both in selected-value merging and existing
conflict-list unions. The first selected value, relationship identifier, all
SourceAssertion references and caller records remain intact. Card JSON round trips
retain these distinctions. The human protein-context table now shows native
sequence difference counts, equality and original unavailable bases directly.

All **626 distinct selected cases pass** on one unchanged 1,281-path map:
60 complete relationship/context owning cases and 566 complete adjacent cases,
including the previous 222-case sequence original/history/saved cohort. All **44
copied context cases pass outside checkout**, with eight byte-identical inputs
and five placement/import proofs. Diagnostic wheel/sdist module and frozen-resource
contents pass. The [corrective receipt](evidence/protein_context_qualifier_checkpoint_20261109.json)
owns this epoch. The preceding 1,901-case LIVE receipt retains its earlier source
scope; it does not automatically qualify the changed merge or table. Real-source
prevalence and released-version impact of the qualifier defect remain unverified.

The owning concrete issue report was published in Sabueso #158; the clean
producer original above now precedes independent saved reading. General
knowledge/residue-map comparison and B7 acceptance stay open.
B2 review remains deferred, B8/release unresumed and hosted CI deferred under
#148/#112. Final committed metadata/code/remote and cleanup proofs belong to the
local post-push handoff.

## Protein comparative and association LIVE profiles — local checkpoint PASS

The new [protein-context profile](pending_proposals/card_protein_context_exploration.md)
shares retained orthology/cluster and disease/pathway/physical/functional-association
records between human and typed agent routes. Original direction, channels,
qualifiers, recorded conflicts, derivations and exact source/input destinations
remain visible. Supplied protein occurrences are explicit inputs, not relationships;
multiple revisions remain ambiguous and repeated occurrences remain distinct.

The explicit sequence question requires an exact supplied capture and reuses
`equal_length_positions@1` over inert captured fields. It preserves the original
native output, both source bindings, typed difference count/equality and unavailable
bases, without Card reconstruction, acquisition, alignment or identity inference.
Human and compact requests share one cached native execution. New context saving
is explicitly unavailable until a clean producer original and frozen reader qualify
it; captured Card export and fresh unrelated literal saving remain available.

All **1,901 distinct selected offline cases pass** in two disjoint complete gates
on one unchanged 1,281-path source map: 179 current catalog/owning cases and the
1,722-case adjacent/historical remainder. This includes all 43 new owning cases
and the complete 222-case previous sequence saved cohort. Independent collection
equals the exact executed union. All **43 copied owning cases pass outside checkout**
with eight byte-identical inputs and five controller/worker placement/import proofs.
The diagnostic wheel/sdist contain all 869 implementation modules and five frozen
SOURCE resources byte-identically. These are source/copy/content checks; installed/
hosted/scientific/researcher/workload/consumer acceptance remains separate.

The [LIVE receipt](evidence/protein_context_live_checkpoint_20261109.json) owns
exact epochs, resources, earlier red expectations and limits. At that source epoch, the independent
synthetic qualifier-merge observation retained raw `0` but lost the `False`
alternative, while both source ids remained present. The corrective epoch above
now owns its fix and changed-source qualification.
Capture the qualified clean producer before independent original reading, then
continue general knowledge/residue-map comparisons and B7 acceptance. B2 review
stays deferred, B8/release unresumed and CI deferred under #148/#112. Final committed
metadata/code/remote and cleanup proofs belong to the local post-push handoff.

## Mixed saved contexts — local checkpoint PASS

The follow-up to the saved-reader checkpoint extends three existing new-format
@31 predicates: original disease-result admission, exact retained disease question
return, and role-bound variant explanation occurrences. An explicitly supplied
synthetic disease capture retains its original unknown association state; no
biological relationship or source conclusion is invented. Earlier formats and
all original capsules remain unchanged.

All **474 selected cases pass** on the follow-up source, including all **222 current
owning cases** and 252 affected disease/access/agent/context/argument controls.
All **222 copied owning cases pass outside checkout**, with eight byte-identical
inputs and nine controller/worker placement/import proofs. Diagnostic wheel/sdist
contents also pass. The [follow-up receipt](evidence/sequence_change_mixed_context_checkpoint_20261109.json)
owns exact source and resource accounting. Combined distinct coverage is 1,958
across the explicitly scoped base and follow-up epochs; the earlier 1,957-case
receipt below does not qualify changed code automatically. Final committed-head
metadata/code/remote verification belongs to the local post-push handoff. The
remaining B6/B7/B8 and installed/hosted limits below stay open.

## Independent sequence-change saved reading — local checkpoint PASS

Logical `sabueso.card_exploration@31` / physical shared @32 now reads the immutable
clean SDK234 original with private frozen native/source/selection/presentation
predicates. Public human/question/detail/source and compact-agent saving is enabled
under unchanged production budgets. Reading preserves original values, source
metadata, typed cells, native structural quantities, text/HTML, finite requests and
actual source/back/question context. The new `sequence_change_access_origins@1`
manifest preserves all 283 actual access instances and their aliases without
merging equal focal values. Human-only and machine-only histories remain distinct;
unvisited science and unexecuted requests remain `not_saved`.

All **1,957 distinct selected offline cases pass** on one unchanged 1,277-path
source map: 221 complete owning, 1,636 adjacent and 100 complete historical variant
cases in 50 disjoint modules. A subsequent Ruff-only condition wrap is verified
AST-identical; the final committed-head owning check is recorded separately. Independent discovery equals the exact executed
union. All **221 copied owning cases pass outside checkout**, with eight
byte-identical public inputs and nine controller/worker placement/import proofs.
All 31 complete actual original files pass guarded receiving; both public HsTIM
journeys and two synthetic boundary cases also pass fresh inert receiving. These
repeats add no distinct coverage. Fully resealed altered values, sources, cells,
questions and access aliases are refused; none/gzip/zstd resaves preserve originals.

Mixed-panel controls reproduced and corrected an unpublished dispatch gap:
observed variant and isoform questions returned `not_saved` inside the new format.
Both now use their existing frozen exact-request dispatch, preserving their original
results and refusing an incompatible mode. Older formats retain their meanings.
The diagnostic wheel and sdist contain byte-identical implementation modules and
all five frozen SOURCE resources. The isolated `0.0.0+unknown` fallback is intentional;
this is package-content inspection, separate from installed-artifact qualification.

The [saved receipt](evidence/sequence_change_saved_checkpoint_20261109.json) owns
exact source epochs, complete receptor/discovery/resource accounting, prior red or
interrupted dispositions, quality checks and limits. The original 31-case SDK234
capsule and older SDK230 capsule remain unchanged. No provider bug was demonstrated
by the corrected quantity/alias hydration instrument. A separate local handoff
records a suspected Windows `/tmp` assumption in the older variant fresh-receiver
test; its Windows consequence remains unverified.

Continue B6's explicit supplied-Card comparisons and typed biological associations.
B7 scientific, uncoached researcher/agent, representative workload and actual-consumer
acceptance remain open; B2 scientific/default review stays deferred and B8/release
unresumed. CI is deferred under #148/#112 with `[skip ci]`; installed/hosted receiving
is open. Exact final committed metadata, code, remote/run verification and owned
cleanup belong to the local post-push handoff. Retain original captures and useful
receipts through B6 closeout; remove only completed owned disposable paths.

## Genuine sequence-change original — local checkpoint PASS

The clean SDK234 producer now has an immutable 31-case original before independent
sequence-change saved reading: two public HsTIM journeys and 29 labelled synthetic
controls. It preserves all 2,952 actual views, 283 actual access instances, original
cells/source/back/question context, nine explicitly executed structural sidecars
and 483 finite agent requests / 513 pages. Human-only and machine-only histories
remain distinct. All 4,344 members, 148,237 declared references and 29,605 exact
locations pass SDK-free byte/input/graph checks, with zero detached values or
network/source acquisitions. Public HsTIM contains eight natural variants;
positive mutagenesis is synthetic.

All **146 distinct selected offline cases pass**: 38 complete original-integrity,
49 LIVE and 59 fixture/licensing/delivery/registry/package cases. All **38 copied
original cases pass** outside checkout with four byte-identical inputs and five
controller/worker placement/import proofs. Copies add no distinct coverage.
The [original receipt](evidence/sequence_change_live_original_20261109.json)
owns exact source epochs, earlier instrument errors and resource/rights limits.
The original is 6,593,645 compressed bytes and never regenerated to fit a verifier.
Both installed routes now copy/select the complete module and capsule; actual
installed/hosted qualification remains open.

This receipt precedes the separately versioned frozen reader now implemented
above. It retains its original source epoch; the new saved checkpoint owns
human/agent/actual-origin receiving and public panel saving. B6 comparison/typed associations and B7
scientific/uncoached researcher/agent/workload/consumer acceptance remain open;
B8 and release are unresumed. CI is deferred under #148/#112. Exact final committed
metadata/code/remote verification belongs to the local post-push handoff. Retain
`b6-sequence-live-original-1/original1` and the tracked capsule through independent
receiving and B6 closeout; remove only completed owned disposable scratch.

## Sequence-change source question continuity — local checkpoint PASS

Clean SDK233 capture calibration found that a sequence-change question survived
its source link and actual back edge but was lost on the returned source view.
A separate unchanged-producer synthetic reproduction confirms the same loss on
blocked structural context. No completed original was overwritten: calibration1
remains an incomplete failed instrument epoch, with zero acquisition/network attempts.

The correction inherits only the actual LIVE `sequence_changes` request during
literal/source inspection and blocked structural navigation. An executed explicit
structural question retains its own replacement request. Older generic annotation
and saved-format request behavior remains fixed. All 49 owning and 1,636 adjacent cases pass: 1,685 distinct selected offline
cases on one unchanged 1,255-path source map. All 49 copied owning cases also pass
outside checkout with three byte-identical inputs and five controller/worker
placement/import proofs. The [correction receipt](evidence/sequence_change_question_checkpoint_20261109.json)
owns exact results and resource scopes. The corrected clean SDK234 producer
now precedes the complete immutable original above. The preceding LIVE receipt keeps its source epoch.
Owner: #148/#112; local evidence is `b6-sequence-question-continuity-1` and
`b6-sequence-live-original-1/sdk233-question-reproduction.json`. The independent
reader is now implemented above; this correction receipt retains its source epoch.

## Natural variants and mutagenesis — LIVE local checkpoint PASS

The new `sequence_changes` topic/question projects retained natural-variant and
experimental mutagenesis annotations through one human/compact-agent result.
Original substitutions, alternatives, explicit deletion flags, typed positions,
modifiers, complete source support and structural-request limits stay visible.
Each row represents one retained Card annotation occurrence; multiple matching
native source statements remain explicit without inventing unique correspondence.
Existing `annotation_item_support@1` and `annotation_structure_request@1` are reused.
No acquisition, structural/tissue calculation, genomic join, source mapping,
SourceAssertion or Card schema changes occur.

All **44 complete owning cases pass**, together with **1,636 adjacent cases** in
45 complete modules. The focused owning/catalog gate overlaps eight adjacent
cases: the actual source union is **1,680 distinct selected offline cases** over
one unchanged 1,255-path source map. All **44 copied owning cases also pass outside
checkout** with three byte-identical public inputs, controller/four-worker
placement, explicit fixture root and editable import proofs. Repetitions add no
distinct coverage. The [LIVE receipt](evidence/sequence_change_live_checkpoint_20261109.json)
records exact scopes, earlier red epochs, complete receptor/node/worker accounting
and resource limits. The public HsTIM input has eight natural variants; positive
mutagenesis and boundary cases are labelled synthetic.

Eight workers use 319.13 s / 322.96 s guarded for adjacent receiving, peaking at
3,333,922,816 bytes RSS with zero warnings or swap. The owning/catalog gate uses
2.83 s / 3.79 s guarded and 426,926,080 bytes RSS; copied receiving uses 2.70 s /
3.79 s and 415,948,800 bytes. The first adjacent epoch passed 1,634 and exposed two
old exact catalog expectations; those now include the implemented LIVE protein
route. Earlier red receipts remain scoped. Global Ruff/format, Python3.11 grammar,
canonical governance and complete installed-workflow copy/select wiring pass.

The [profile](pending_proposals/card_sequence_change_exploration.md) owns behavior.
The LIVE receipt predates public panel saving. The genuine clean SDK234 original
and independent saved checkpoint above now qualify that separate capability;
unrelated literal saving and captured Card export remain available. The preceding
1,715-case receipt below retains its source epoch. B6 comparisons/typed associations
and B7 acceptance keep their remaining scope; installed/hosted qualification is
open and CI deferred under #148/#112. Exact committed-head metadata/code/remote
verification belongs to the post-push local handoff. No release or workflow was
dispatched by this checkpoint.

## Independent variant/isoform reading — local checkpoint PASS

Logical `sabueso.card_exploration@29` / physical shared @30 is implemented over
the immutable clean SDK230 original. Private frozen native/source/selection/
presentation predicates verify input-bound expectations and restore the original
wire. Current Cards, scientific engines, variant LIVE helpers, public scientific
digesters, clients and network are forbidden during original receiving. Earlier
saved formats, Card schema, scientific defaults and SourceAssertions stay fixed.

All **200 owning offline cases pass** over one unchanged 1,251-path source map:
100 history/native/human/actual-file, 39 original integrity, 45 LIVE and 16 saved
semantic/transport/catalog/route-scope cases. Independent discovery equals the
exact disjoint executed union. Every original native result, actual view, cell,
source path and finite agent page is preserved, including original text/HTML.
All 33 actual files pass guarded receiving; both public HsTIM journeys and two
synthetic boundary cases also pass fresh outside-checkout receivers. These four
repeats add no distinct coverage. The [saved receipt](evidence/variant_tissue_context_saved_checkpoint_20261108.json)
retains source epochs, resource profiles, earlier red dispositions and limits.

Human/machine/detail saving passes production-budget LIVE controls. Unexecuted
questions or selections remain `not_saved`; observed variant context is retained
and advertised consistently when saving a literal root. None/gzip/zstd resaves
preserve exact origins. The diagnostic wheel/sdist inspection passes: all 846
implementation modules and four frozen SOURCE resources match. Its isolated
`0.0.0+unknown` version is intentional; this is not an installed artifact or release.

All **1,515 adjacent cases pass** in two disjoint complete gates: the ordinary
39-module selection and the large historical exact-molecule module. Their union
equals the original selection. The initial combined gate stopped at its elapsed
ceiling and remains unqualified; its partial passing phases add no coverage.
Together with the 200 owning cases, this checkpoint covers **1,715 distinct
selected offline cases** on unchanged source.

All **200 copied owning cases pass outside checkout**, with thirteen byte-identical
public inputs, verified controller/worker placement and editable import origins.
The normalized copied union equals the source owning union and adds no distinct
coverage. Final guide, grammar, lint, package-resource and workflow-wiring checks
pass. Exact committed-head metadata/code verification belongs to the post-commit
local handoff. Installed/hosted and independent
scientific/uncoached researcher/agent/workload/consumer acceptance remain open;
CI is deferred under #148/#112. Remaining B6 rich annotations/comparisons/typed
associations, B2, #192 and B8/release keep their existing dispositions.

## B6 variant/isoform original — captured and independently verified

The clean producer `c5b573b` / `0.14.0+230.gc5b573b` now has its
[genuine LIVE original](evidence/variant_tissue_context_live_original_20261108.json),
captured before any independent variant saved reader. Its 33 cases are two
public HsTIM journeys and 31 labelled synthetic controls. They retain 8,368
named API views, all 16,470 actual runtime view instances, 33 access instances,
101 native requests and 1,415 finite agent requests / 1,461 complete pages.
Original values, source support, input revisions, typed cutoff creation orders,
actual parent/back identities, per-tissue unknowns and unavailable contexts stay
explicit. Shared bytes never merge scientific entities or actual operation nodes.

The capsule `tests/core/data/variant_tissue_context_live_sdk230.tar.gz` is
47,581,375 bytes with 25,714 byte-verified members; exact encoded/decoded/member
hashes and rights belong to the receipt and fixture README. SDK-free independent
checks resolve 564,707 declared references and 86,379 exact locations, original
cells/native frames, all finite request counts and both typed cache creation
orders. Source-owned JSON remains literal. Actual scientific-cache bindings
identify results; adapter-tagged literal metadata does not establish result
identity. Six views retain an unavailable explorer and twelve agent frames retain
atomic value/interpretation deferral. All 1,231 producer source paths remain fixed.
No network or source acquisition occurs during observation or preparation.

Capture uses one CPU for 194.30 s, peaking at 129,339,392 bytes RSS with zero swap.
Final independent byte/graph verification uses 19.13 s and 492,892,160 bytes RSS.
Packaging verifies every compressed member before deleting its owned raw tar;
this uses 28.48 s and 70,275,072 bytes RSS. No original is regenerated to correct
verification assumptions. Earlier instrument revisions retain their scope.

All **140 selected offline cases pass**, including the complete 39-case original
module, all 44 LIVE owning cases and fixture/licensing/delivery/registry controls.
Four workers use 32.04 s / 34.24 s guarded, peaking at 1,696,067,584 bytes RSS,
without warnings or swap. All **39 original cases also pass outside checkout**
with four byte-identical inputs and exact source/copy correspondence. Controller
and four workers verify placement and editable imports. This uses 29.88 s /
32.29 s guarded and 1,397,387,264 bytes RSS, without warnings or swap. Receptor,
controller/worker/call and before/after source maps agree. Repeated copied cases
add no distinct coverage. Both installed workflows copy/select the complete
new module and unchanged original capsule; actual installed/hosted receiving
remains open. The preceding 1,215-case LIVE receipt retains its source epoch.

At this clean-capture checkpoint, independent variant/native/source/selection/
presentation reading was next. The working reader above now uses this immutable
original with current Cards/scientific readers/LIVE UI/clients forbidden; its
qualified local receiving and separate acceptance limits remain explicit. Remaining B6 annotations/comparisons/typed associations
and B7 acceptance keep their full scope; B2 deferred, #192 unresolved and
B8/candidate/schema freezing/release unresumed. Exact-final-head CI/governance
stays deferred under the intermediate `[skip ci]` route owned by #148/#112.
No workflow was dispatched. Source authenticity and scientific truth are not
established by byte fidelity; a source assertion remains a source assertion.

## B6 variant/isoform tissue context — selected local checkpoint PASS

The first [B6 LIVE profile](pending_proposals/card_variant_tissue_exploration.md)
now shares original population-variant and UniProt isoform tissue context between
human questions and typed compact-agent selection. It delegates to existing
`pext_at_variant@2` and `isoform_exon_usage@3` explanations, preserving their full
native values, genomic versus protein positions, exact transcript/CDS support,
per-tissue unknowns/conflicts/zero values and original source scope. One effective
captured request evaluates once; display and source operations reuse the result.
Original conflicts/alternatives and missing/misbound assertions remain explicit.
No Card schema, scientific default, SourceAssertion or historical rule is changed.

All **44 owning cases pass**, including the public HsTIM positive example,
labelled synthetic uncertainty, exact source/input/open/back paths, typed
selection, captured revision stability, atomic machine-byte deferral and escaped
HTML. Four workers use 4.37 s / 5.32 s guarded and 496,459,776 bytes peak RSS,
without warnings or owned swap. The initial adjacent gate finds two stale LIVE
menu expectations and passes its other 1,048 cases. The exact expected protein
topic/question sets are updated; both reproduced cases pass separately.

The [LIVE receipt](evidence/variant_tissue_context_live_checkpoint_20261108.json)
verifies **1,215 distinct selected offline cases**, including all 44 owning cases,
native variants/isoforms/scoped tissue/comparative and acquisition, protein/nature/
access/human/context/navigation, agent/cell, quantity/argument, bibliography,
package-data and fixture/licensing/registry controls, plus all 157 selected older
disease cases. The final eight-worker gate uses 134.47 s / 138.15 s guarded,
peaking at 2,878,980,096 bytes owned RSS, with zero warnings or swap. It preserves
a 16 GiB host reserve and 10 GiB combined RSS ceiling. Receptor/controller/worker/
call sets and all 1,224 source paths agree before/after execution. The earlier
failed gate retains its red source epoch.

All **44 owning cases also pass outside checkout** with eight byte-identical
public inputs, verified controller/four-worker placement and editable import
origins, and exact source/copy case correspondence. This uses 4.08 s / 5.06 s
guarded and 494,260,224 bytes peak RSS, without warnings or swap. Copied cases and
earlier subsets add no distinct coverage. Lint, format, Python 3.11 grammar,
governance, guide and complete installed copy/select wiring checks pass. Owned
scratch/staged payloads are removed after verification; useful logs, maps, proofs
and native characterization retain owners and review triggers in the receipt.

New topic/questions are advertised only for LIVE protein explorers. Existing
saved menus, verifiers and interpretations stay fixed. New variant panel/detail/
source saving is explicitly unavailable before independent original saved
reading; unrelated literal saving and captured Card export remain available.
Both installed workflows copy/select the complete new owning module. Actual
installed/hosted receiving and scientific/uncoached researcher/agent/workload/
consumer acceptance remain open.

At this LIVE checkpoint, clean original capture was next; the original above
now preserves that source epoch. Continue independent saved reading over those
bytes. Remaining natural-variant/mutagenesis rich
annotations, supplied-Card comparisons and typed biological associations retain
B6's full scope. B2 stays deferred; #192 unresolved; B7 open; B8/candidate/schema
freezing/release remain unresumed. Exact-final-head CI/governance stays deferred
under the authorized intermediate `[skip ci]` route, owned by #148/#112, until
an authorized recovery is executed and inspected. No workflow was dispatched.

## Independent disease association reader — selected local checkpoint PASS

Logical `sabueso.card_exploration@27` / physical shared @28 is implemented over
the immutable clean SDK227 original. Frozen disease/native/clinical/knowledge,
MONDO/MedGen identity, source-role, selection and presentation predicates verify
private expectations, then restore the original scientific wire. Current Cards,
scientific readers, disease LIVE UI, clients, public scientific item-ref digesters
and network are forbidden during independent original receiving. Earlier saved
interpretations, Card schema and scientific defaults remain unchanged.

All **178 owning offline cases pass**, with no warnings: the complete 23-case
original, 43-case LIVE, 93-case history and 19-case saved-admission modules.
They include all 21 actual original files and fresh outside-checkout receivers,
294 finite machine requests / 333 pages, full actual view/access/parent/focal
identity, source occurrences, eight altered wires and eight resealed semantic
refusals. None/gzip/zstd resaves retain original node identities. Public human,
machine and detail saving uses production limits; complete originals explicitly
lift byte ceilings. Human-only and machine-first scope, finite missing requests,
frozen catalogs, mixed clinical/classification/activity and a second explicit
disease retain their exact original context.

The owning gate uses four workers and native threads one, a 10 GiB combined RSS
ceiling and 16 GiB host reserve. It completes in 486.01 s / 487.74 s guarded,
peaking at 2,764,607,488 bytes owned RSS with zero swap. Receptor, controller,
worker, call and before/after source accounting agrees. A subsequent fixture
README correction changes documentation only. One redundant adapter name was
then removed from a CardAccess membership tuple without changing membership;
final adjacent and postcommit owning checks cover that resulting source. Test
and original-capsule bytes remain exact.

The diagnostic wheel/sdist inspection passes: all 820 implementation Python
modules and all three frozen SOURCE.json resources match. The isolated
source-only version `0.0.0+unknown` is intentional and is not a candidate.
The final exact-source build uses one CPU for 10.23 s, peaking at 96,567,296 bytes
RSS without swap; it repeats the preceding artifact inspection after removing
the redundant tuple entry. Original capsule bytes remain immutable; no package
was published.

The [saved receipt](evidence/disease_association_saved_checkpoint_20261108.json)
verifies **1,417 distinct selected offline cases**: the 178 owning cases plus
1,239 disjoint adjacent cases covering native disease/identity, clinical,
bioactivity/literature, earlier persistence/shared formats, source/cell/navigation,
agent, quantity/argument, package-data and fixture/licensing/registry behavior.
The adjacent gate uses eight workers for 586.17 s / 587.24 s guarded, peaking at
3,792,334,848 bytes RSS with zero swap. Its one warning is the existing simulated
ChEMBL failure control. Complete source/controller/worker/call accounting agrees.

All **178 cases pass outside checkout** with twelve byte-identical public inputs,
verified controller/four-worker placement and editable import origins, and exact
source/copy case correspondence. This uses four workers for 468.74 s / 470.71 s
guarded, peaking at 2,910,912,512 bytes RSS without warnings or swap. These repeats
add no distinct coverage. Both installed workflows copy/select all four complete
owning modules and the unchanged capsule; actual installed/hosted receiving stays
open. Lint, format, Python 3.11 grammar, governance and guide checks pass.

Owned failed-test expansions, isolated build-source copies and the completed
copied stage were removed after byte verification; logs/events/maps, placement
proofs, originals and diagnostic artifacts retain owners and review triggers in
the receipt. Earlier red/interrupted epochs retain their disposition. Source truth,
authenticity and completeness outside observed requests are not established.
A source assertion remains a source assertion, never Evidence.

At this disease-reader checkpoint, the next action was the B6 native-reader
audit. The first LIVE variant/isoform tissue-context slice above now builds on
that base; preserve its clean original before independent saved reading.
Remaining annotations, comparisons and typed associations stay in B6 scope.
B2 stays deferred, #192 unresolved and B7 acceptance open; B8/candidate/schema
freeze/release remain unresumed. Exact-final-head CI/governance is deferred under
#148/#112 through the authorized intermediate `[skip ci]` route, until an
authorized recovery is executed and inspected. No workflow was dispatched.

## Disease association original — captured and independently verified

The clean LIVE producer `0e17f85` / `0.14.0+227.g0e17f85` now has its
[genuine original](evidence/disease_association_live_original_20261108.json),
captured before any independent disease saved reader. Twenty-one cases retain
3,382 named views, all 7,861 actual view instances, 1,328 actual access instances
and 294 executed machine requests / 333 complete pages. Distinct access nodes
preserve exact focal captures, input revisions and inherited questions; equal
view handles never collapse actual instances. Shared bytes use observational
packaging references without merging scientific entities or operation origins.

All 7,410 members pass byte verification. Independent SDK-free decoding verifies
135,927 value references, 3,095 cross-focal origin edges, native context/oracle
agreement and complete machine counts. The public capsule is
`tests/core/data/disease_association_live_sdk227.tar.gz`; its exact hashes and
source/rights scope belong to the receipt and fixture README. Preserve these
original bytes. Public fixture preparation forbids networking, and observation
attempts zero network/source acquisitions. All 1,201 producer source paths stay
fixed before/after capture. Synthetic controls are labelled, never scientific
observations; no private/pilot material is included.

All **123 selected offline cases pass**, including the complete 23-case original
integrity module, all 43 LIVE owning cases and fixture/licensing/delivery/registry
controls. The same **23 original cases pass outside checkout** with four
byte-identical inputs and exact source/copy case correspondence. Both gates use
one CPU with zero warnings/swap; source uses 20.70 s / 21.72 s guarded and
580,132,864 bytes peak RSS, copied uses 9.69 s / 10.93 s and 566,919,168 bytes.
Copied cases add no distinct coverage. Both installed routes copy/select the
new integrity module and capsule; actual installed/hosted receiving remains open.

Capture uses one CPU for 132.13 s, peaking at 134,250,496 bytes owned RSS with zero
swap. Packaging verifies the complete compressed member set; the disposable raw
tar is removed only after that comparison. Original byte/graph accounting is
separate from the executable original-integrity and copied-input gates recorded
in the receipt. Earlier failed accounting assumptions about display ordering and
underlying selection membership remain recorded; no original was regenerated.

At this capture checkpoint, independent reading and save admission were still
pending. The subsequent reader above now implements them over this immutable
original with current Cards/science/LIVE UI/clients forbidden during receiving.
B6 follows; B2, #192, B7 and B8/release keep their previous dispositions. Exact-head
remote CI/governance remains deferred under the intermediate `[skip ci]` route,
owned by #148/#112, until an authorized recovery route is executed and inspected.

## Disease associations — LIVE selected local checkpoint PASS

The [disease association profile](pending_proposals/card_disease_association_exploration.md)
now implements human `view("associations")` / `answer("retained_associations")`
and compact-agent `access.select("associations")`. It retains original
association/indication/condition occurrences, source roles, input revision pins
and subject/object direction. Exact MONDO and supported bounded MedGen identity
paths keep their source steps; conflicts, unfinished paths, missing/misbound
support, placeholders and foreign subjects stay explicit. Names, related xrefs,
hierarchy and shared headings do not join identities. Unknown scalar shapes and
equal repeated conditions retain their original values/locations.

The [selected LIVE receipt](evidence/disease_association_live_checkpoint_20261108.json)
verifies **1,031 distinct offline cases**, including all **43 owning disease
cases**, native disease/grouping/identity/deck/acquisition, clinical, nature,
access/exploration, source/agent/cell/navigation, argument/quantity and
fixture/licensing/registry controls. The one warning is the existing simulated
ChEMBL failure control in disease-deck support, not a live outage.
All **43 owning cases also pass outside checkout** with seven byte-identical
public inputs, verified placement/import metadata and an exact source/copy set.
The copied cases add no distinct coverage.

The selected source gate uses eight workers, native threads one, a 10 GiB combined
RSS ceiling and 16 GiB host reserve. It peaks at **2,243,813,376 bytes** in
272.79 s / 273.80 s guarded, with zero owned swap. Copied receiving uses one CPU,
114,872,320 bytes and 4.88 s / 5.79 s guarded, without warnings or swap. Complete
receptor/controller/worker/call/source/input accounting agrees. Earlier red
collection/catalog epochs remain red. Ruff, format, Python 3.11 grammar,
governance, installed copy/select and guide checks accompany this checkpoint.

Original source scores, qualifiers, raw fields and native context remain
inspectable; no source is acquired or score ranked. Cross-capture source
navigation returns to the actual initiating view/question. Disease definition,
identity and hierarchy remain separate, with term status displayed only when
retained. Native disease grouping/defaults, clinical interpretation, Card schema
and earlier saved meanings are unchanged.

The genuine clean producer original is now preserved and independently checked
above. The subsequent reader at the top now implements independent reading and
save admission over those bytes. Continue B6 afterward. This selected
local editable/copy checkpoint is not complete-repository, installed-artifact,
hosted or scientific/human admission. Exact-final-head CI/governance remains
deferred under the intermediate `[skip ci]` route, owned by #148/#112; recover
through an authorized unskipped route or separately authorized manual runs and
inspect with gh-run-receptor before block admission. No workflow was dispatched.
B2 remains deferred, #192 unresolved and B7 acceptance open; B8/candidate/schema
freeze/release remain unresumed.

## Independent clinical reader — selected local checkpoint PASS

The independent clinical reader is implemented as logical
`sabueso.card_exploration@25`, with physical shared representation @26.
It uses frozen SDK224 clinical/native/source/selection rules over the genuine
original; current Cards, scientific readers, clinical LIVE UI, clients and public
item-ref digesters are forbidden during independent receiving. The immutable
capsule and earlier @1–@24 interpretations remain unchanged.

The [clinical saved receipt](evidence/clinical_saved_checkpoint_20261108.json)
verifies **805 distinct offline cases**, including
all **91 clinical cases** across the three complete modules. It covers seven
native/source wires, 49 machine requests / 210 pages, complete original human/
source/back graphs, seven actual files and fresh outside-checkout processes.
It also covers eight altered wires, unchanged and eight altered resealed
controls, none/gzip/zstd resaves, frozen catalogs, finite missing requests,
production-limit saves, machine-first scope and mixed chemical/activity/clinical
files, alongside applicable native/access/argument/quantity/persistence gates.

The source gate uses eight workers and native threads one, with a 10 GiB combined
RSS ceiling and 16 GiB host reserve. It peaks at **3,796,492,288 bytes** in
499.54 s / 500.31 s guarded, with zero warnings or owned swap. Complete receptor,
controller/worker/call sets and source before/after maps agree. Earlier 36-case
original-file and 55-case admission gates retain their source epochs; repeated
cases add no distinct coverage.

Public human, machine and detail saving is enabled in the working implementation.
Scientific saved selection reopens exact retained requests; an unexecuted request
reports `not_saved`. Original native JSON and source-role/support membership stay
fixed. Frozen literal reading can inspect retained clinical items and their exact
source/indication/registry endpoints without acquiring knowledge, and back returns
to the actual initiating view and inherited question. Source authenticity,
scientific truth, efficacy and completeness outside captured requests are not
established. A saved source assertion remains a source assertion, never Evidence.

Small public controls retain production byte limits. Full original-file controls
explicitly lift their byte ceilings: the largest complete graph exceeds the
default encoded limit. This does not change public defaults or qualify arbitrary
large workloads. B2's scientific/default review remains deferred, including the
existing zero/null phase ordering; #192 remains unresolved.

All **91 clinical cases also pass outside checkout** with nine byte-identical
public inputs and exact source/copy case correspondence. Controller and four
workers verify staged placement, input bytes and editable imports. The copied
gate peaks at 3,185,483,776 bytes in 273.88 s / 274.61 s guarded, without warnings
or owned swap. These repeats add no distinct coverage.

The isolated diagnostic wheel/sdist inspection passes: all 796 implementation
Python modules and both frozen source resources match the qualified checkout.
Its source-only diagnostic version `0.0.0+unknown` is intentional, not a candidate.
One CPU peaks at 96,247,808 bytes in 9.20 s; the complete monitored owned tree
stays below 21 MiB. Ruff, format, Python 3.11 grammar, source lineage, governance
and workflow copy/select checks pass. The existing license-metadata warning
retains its #112/#35 handoff. Disposable isolated build trees and duplicate
artifacts (29,898,129 bytes) were removed; useful originals, logs and final
diagnostic artifacts retain owners and review triggers.

This is an authorized intermediate `[skip ci]` checkpoint. Applicable exact-final-
head CI/governance remain deferred to #148/#112 through an authorized unskipped
route or separately authorized manual runs, inspected with gh-run-receptor.
No workflow dispatch or remote PASS is claimed. Earlier red/interrupted epochs stay
recorded; the 10,050-case preceding root-reader receipt does not qualify this new
source. Continue disease and B6 after this increment. Installed OS/Python, hosted,
scientist, uncoached researcher, agent, workload and actual-consumer acceptance
remain open; B8/candidate/schema freeze/release remain unresumed.

## Clinical LIVE producer — selected local checkpoint PASS

The [clinical profile](pending_proposals/card_clinical_exploration.md) now implements
`view("clinical")`, `answer("clinical_context")` and compact-agent
`access.select("clinical")` over the same detached native `Card.clinical()` result.
Indications, individual cited-trial occurrences and retained registry contexts
keep separate grains, role-bound source subjects and original request states.
Citations navigate to their complete original indication without copying its
whole trial list into every occurrence. Typed selection, exact source/back
navigation and bounded text/HTML presentation are implemented.

The [selected clinical receipt](evidence/clinical_live_checkpoint_20261108.json)
verifies **576 distinct source cases**, including all **40 owning clinical cases**,
native clinical/registry/bibliography, nature/access/exploration, knowledge-state,
agent/cell/navigation, argument/quantity and fixture/licensing/registry controls.
All 40 owning cases also pass outside checkout with five byte-identical public
inputs. These repeated cases add no distinct coverage. Both installed workflows
copy/select the complete module once; actual installed-platform/hosted admission
remains open.

The final source gate passes in 200.43 s (201.35 s guarded), at 2,063,065,088 bytes
peak owned RSS with eight workers. Copied receiving passes in 2.32 / 3.27 s at
101,568,512 bytes with one worker. Both use native threads one, a 10 GiB combined
RSS ceiling and 16 GiB host reserve, with zero warnings or owned swap. Complete
receptor/controller/worker/call accounting and source/input maps agree. Earlier
red/partial epochs remain recorded and do not become passes. Ruff, Python 3.11
grammar, governance and guide checks accompany the commit; this selected gate
does not replace complete-repository qualification for the changed source.
No Card schema, acquisition client, native scientific/default interpretation or
earlier saved binding changed in that LIVE producer checkpoint. Clinical saving
was explicitly unavailable there; the independent reader above now enables it.

The clean producer is committed and pushed as `66989a4` / SDK224. Outside-checkout
editable metadata agrees; all 42 post-commit clinical/catalog controls pass.
Its [genuine original](evidence/clinical_live_original_20261108.json) is captured
before independent saved reading: seven cases, 1,814 named views, 3,565 actual
instances and 49 machine queries / 210 pages. Every one of 6,394 members is
byte-verified; independent decoded bytes, 153,886 value references, origin nodes
and actual machine counts agree. Existing public fixtures and labelled synthetic
uncertainty controls retain their source/rights scope. The failure case uses the
fixture client's simulated failure, not an observed live outage.

Capture uses one CPU, 31.73 s and 196,829,184 bytes peak RSS; observation attempts
no network/source acquisition. Input preparation uses offline fixture clients.
The verified capsule is `tests/core/data/clinical_live_sdk224.tar.gz`; preserve
its original bytes. The disposable verified raw tar was removed (117,739,520
bytes); original producer data, compressed capsule and receipts remain owned by
#148/#112 until independent receiving/block closeout. At that original closeout, no owned operation was active.

The subsequent independent reader above uses these fixed original bytes.
Its current source and qualification supersede this producer-only next action;
the producer receipt does not itself qualify saved reading. Disease and B6
remain next profiles, with the complete accepted six-stage program unchanged.

## Preceding complete offline root-reader checkpoint — PASS

The [complete composed local receipt](evidence/molecule_activity_root_exact_full_checkpoint_20261108.json)
verifies **10,050 distinct offline cases** and an exact union with normal root
discovery. The ten public native-original skips are all replaced by actual
native passes. Repeated/copied cases and the isolated scheduling probes add no
extra coverage. This is local Linux Python 3.14 editable-source qualification;
it does not supply installed-platform, hosted or scientific/human acceptance.

The code checkpoint remains `7257c65`. Discovery/native/public gates use
`6ae3877` / SDK221; historical-file and final grouped gates use documentation
head `f6891c3` / SDK222. The reused 901-case receipt retains its SDK219 source
epoch and earlier delivery-only differences. Every implementation, test and
original-input path agrees; the generated label is the sole later source change.
No implementation, original capsule, native default or Card schema changed
while completing this qualification.

| Actual scope | Distinct passes | Pytest / guarded time | Peak owned RSS |
| --- | --- | --- | --- |
| Earlier selected source/copied controls | 901 | Retained selected receipt; repeats count once | At most 8.414 GiB |
| Verified native originals | 1,553 | 41.87 / 42.84 s | 1.72 GiB |
| Public remainder | 7,124 | 598.47 / 599.80 s | 2.78 GiB |
| Historical SDK205/208/211/216 actual files | 55 | 1,951.92 / 1,952.75 s | 5.49 GiB |
| Remaining history/storage/copied consumers | 417 | 1,865.45 / 1,866.39 s | 6.48 GiB |

All gates have complete valid receptor/controller/worker/call accounting and
stable source/input maps. The public gate retains thirteen intentional negative
acquisition-failure/truncation warnings; the other new full-checkpoint gates
have zero warnings. Owned swap is zero throughout. Ordinary gates use eight
workers and the large cohorts four, within a **10 GiB combined owned-tree RSS**
ceiling, native threads one and a 16 GiB host-available reserve. Free capacity
is not a reservation; each launch has its own fresh preflight and supervisor.

The first 417-case launch stopped before any call because installed pytest 9.2 /
xdist 3.8 loses `loadgroup` placement, the known
[xdist #1386 defect](https://github.com/pytest-dev/pytest-xdist/issues/1386).
[Its fix is merged](https://github.com/pytest-dev/pytest-xdist/pull/1388), but is
absent from installed 3.8. That terminal error adds zero coverage. The qualified
owned controller scheduler uses unchanged original node IDs; actual assignment
confirms all thirty scopes stay on one worker. Project tests, source fixtures
and installed libraries are unchanged. The maintainer withdrew a redundant
upstream follow-up; the existing issue/fix remain the provider tracking.

Local governance and guide-path/anchor checks pass. Ruff and Python 3.11 syntax
results remain applicable to byte-identical code; only generated ignored version
metadata differs. Owned temporary-resource review removed fifteen hash-verified
disposable raw tar expansions (11,433,768,960 bytes), retaining compressed
originals, actual saved files, receiver outputs and complete receipts. No active
owned test gate remains.

Full owned receipts, source maps and scheduling proofs remain under
`recovered_work/checkpoint_recovery_20261106/b5-root-exact-full-*`. The earlier
9,786-case full and 901-case selected receipts retain their original epochs and
limits; the new complete receipt owns the current reader checkpoint.

The next clinical journey is now being qualified as described above. Its clean
producer and genuine original must precede independent saved reading. Continue
disease and B6 profiles within the complete accepted six-stage program. B2 scientific/default
review remains deferred; #192's separate aggregation defect remains open.

Exact-final-head CI/governance and installed artifact/OS/Python gates remain
owned by #148/#112, with gh-run-receptor verification before block admission.
B7 scientist/researcher/agent/workload/actual-consumer acceptance remains open.
B8, candidate selection, schema freeze, release and package publication remain
paused. Intermediate checkpoint commits retain `[skip ci]`.

## Independent exact-origin saved binding — selected local checkpoint

Code checkpoint **[`7257c65`](https://github.com/uibcdf/sabueso/commit/7257c650eeb9acc8d441bba47f086f2e3b8f03d9)**
is committed on `main` with `[skip ci]`. Its clean SDK220 editable, distribution
and generated labels agree outside checkout. Only the generated version label
differs from the tested working epoch; all other 1,175 implementation/test/input
paths remain byte-identical. The following documentation handoff changes no
runtime implementation; its SCM label may advance. Exact-head CI/governance
remain deferred under #148/#112 and are required before block admission.

The increment passes its [901-case selected local checkpoint](evidence/molecule_activity_root_exact_saved_checkpoint_20261108.json).
Validation is based on pushed `e112871` with working source and uses editable /
generated `0.14.0+219.ge112871`. This label is not a new clean producer or published
package. The complete six-stage program remains active. B2 scientific/default
review, B8, candidate selection, schema freeze and release retain their pauses.

New public saving uses logical exploration **@23**, optional shared **@24** and
`molecule_activity_root_selection_exact_origin@1`. Its complete
`molecule_activity_root_returns` manifest binds each return to the retained
initiating instance and canonical typed request. The @23 verifier checks its own
integrity before passing a private header-only projection to unchanged frozen
@21 scientific predicates, then checks the restored origin graph. Scientific,
source, quantity and view values remain unchanged. The earlier sharing algorithm,
Card schema, native defaults, old @21/@22 meanings and all five originals stay fixed.

Current closed executions under `recovered_work/checkpoint_recovery_20261106/`:

| Scope | Actual result | Pytest / guarded time | Peak owned RSS |
| --- | --- | --- | --- |
| Public LIVE, `b5-root-exact-public-live-1` | 69 pass, including production-budget human/machine saves and mixed target activity | 147.27 / 148.12 s | 2,432,856,064 bytes |
| Complete new actual files, `b5-root-exact-public-files-1` | 24 pass, both original operand orders, sixteen fully rehashed semantic refusals and all six plain/gzip/zstd transports/resaves, without a save-guard override | 666.38 / 667.33 s | 9,034,625,024 bytes |
| Old private binding and delivery/licensing, `b5-root-exact-public-adjacent-1` | 134 pass | 10.37 / 11.22 s | 3,274,563,584 bytes |
| Full adjacent access/navigation/saved/quantity scope, `b5-root-exact-public-adjacent-2` | 443 pass | 60.48 / 61.33 s | 2,002,108,416 bytes |
| Copied LIVE consumer, `b5-root-exact-public-live-copied-1` | One outer case passes and verifies all 69 child cases; these children overlap LIVE | 237.29 / 238.25 s | 1,079,197,696 bytes |
| Complete copied exact-origin cohort, `b5-root-exact-public-copied-1` | All 254 cases pass: 24 public-file and 230 private original graph controls | 972.64 / 973.63 s | 5,354,504,192 bytes |

Every closed gate has complete valid receptor accounting, stable 1,176-path
source/input maps and zero warnings/swap. Delivery-only differences between gate
epochs are explicit; current runtime and scientific bindings agree. The first
one-off adjacent launcher selected only 134 of the intended 577 cases; that
actual pass is retained, and the separate 443-case execution supplies its omitted
scope. Never infer 577 cases from the first execution.

Both installed receiving routes copy/select the complete two new modules and
fifth capsule. The copied LIVE consumer now expects the actual 69 cases. The
complete **254-case copied exact-origin cohort passes** in
`b5-root-exact-public-copied-1`: all 24 file cases and 230 private graph controls.
All thirteen inputs remain byte-identical after receiving in the fresh stage
owned by `b5-root-exact-copy-stage-2/stage.json`. The six principal gates cover
**901 distinct cases** after normalizing copied paths and removing repeats.
This is editable-source receiving; actual installed artifact/OS/Python and hosted
qualification remain open.

Parallel gates use the maintainer's **eight workers / 10 GiB combined owned-tree
RSS** profile, native threads one, nice 10, a 16 GiB host-available floor and
fresh resource preflight. The complete file gate peaks at 8.414 GiB with at least
48.305 GiB host-available RAM and no swap. The copied LIVE outer case is serial
under its separate 2 GiB tree limit; its child shares that same budget. Free
capacity is not a reservation.

Earlier development epochs retain their own scope: 359 private, 427 joined,
443 adjacent and two old-file cases passed before public saving was restored;
the twenty-case new-file and 232-case copied gates used an explicit parent save
guard override. The eighteen-case file attempt remains FAIL (15 pass / three
fail: two overly specific refusal messages and one publication-origin recipe),
and the public joined attempt remains FAIL (427 pass / one wrong source-native
filter reference). Their original red reports are retained; no original was
regenerated and no identity namespaces were merged.

Ruff lint/format, Python 3.11 syntax parsing, local governance and guide-path
checks pass. The selected receipt records the exact union, original hashes,
unchanged frozen bindings, source-epoch differences and earlier failed attempts.
This intermediate source checkpoint uses `[skip ci]`; it is not remote admission.
Next qualify the applicable broader offline scope; the older 9,786-case receipt
does not qualify this changed source.
#148/#112 own recovery of exact-final-head CI/governance, inspected through
gh-run-receptor before block admission. Clinical/disease and B6 follow this reader
increment; B7 scientific/human/agent/workload/consumer and authorized B8 keep their
full scope. No release resumes.

## Exact-origin LIVE root return — SDK218 producer checkpoint

The pre-fix control below is committed locally at `190c291` with `[skip ci]`.
The working LIVE implementation now uses
`molecule_activity_root_selection_exact_origin@1`: the actual origin instance,
retained ownership and canonical typed request must all match. Eight focused
cases pass in 12.91 s pytest / 14.08 s guarded at 175,153,152 bytes peak RSS,
zero warnings/swap and 1,170 stable hashes. They cover both numeric creation
orders, repeated no-op displays, duplicate semantic handles, three damaged
history refusals and machine-first save refusal. An initial launcher used
unsupported receptor flags and executed no tests; those usage errors are kept
separately and the corrected receptor runs own the pass.

At this producer checkpoint, new LIVE molecule saving explicitly waited for its
own independent saved binding; the descriptor and human/machine capability
checks agreed. Genuine older files
keep their existing reading/resaving and original numeric policy. Historical
writer reenactments explicitly select that policy and retain the SDK216 return
branch; no immutable original or scientific result schema changes.

The [selected local receipt](evidence/molecule_activity_root_exact_live_checkpoint_20261107.json)
passes **515 distinct cases**: all 68 LIVE cases, 443 adjacent saved/access/
navigation/quantity cases, genuine SDK216 receiving, the full SDK211 file, and
complete SDK205 BTS / SDK208 BTS-to-benznidazole file journeys. The focused eight
cases overlap the 68 and add no distinct count. All gates have complete valid
receptor accounting, 1,170 unchanged hashes and zero warnings/swap. LIVE takes
50.17 s / 51.01 s guarded at 483,143,680 bytes RSS with two workers; the 443-case
gate takes 116.01 s / 117.04 s at 1,119,453,184 bytes RSS with four workers.
The two older journeys take 353.97 s / 354.99 s at 3,768,467,456 bytes RSS.
The minimum host available RAM across these gates exceeds 51 GiB. The receipt
owns the working source against `190c291` with the SDK216 generated label;
it does not claim a new full-suite or installed-artifact checkpoint.

The corrected clean producer is now committed as **`b1bbfaa` / SDK218**, with
`[skip ci]`. Editable, generated and distribution versions agree outside checkout;
only the generated label differs from the 515-case working epoch, with all other
1,169 implementation/test/input paths unchanged. Its
[two genuine LIVE originals](evidence/molecule_activity_root_exact_original_20261107.json)
are now captured and independently byte/graph verified, before the new reader.
Fresh node-first and quantity-first sessions each retain all 96 named views,
104 actual instances and six machine requests. Capture takes 65.19 / 64.46 s
at 220,815,360 / 220,811,264 bytes RSS, with unchanged sources and zero forbidden
attempts/swap. All 1,034 losslessly packaged members are verified; SDK205/208/211/216
remain fixed. This is original capture, not new saved-file admission.

The independent reader follow-up above now restores working public saving and
qualifies it against these unchanged originals. Clinical/disease and B6 follow.
Exact-head
hosted/installed and scientific/human acceptance remain open; no release resumes.

## Typed root-return preparation — clean older file preserved

The clean SDK216 producer at `a759b1d` now supplies a genuine pre-fix @21/@22
saved control, before any LIVE root-return change. Capture retains all **96
named views, 104 actual instances and six machine requests/pages**, full public
493-record input and 9/459-link publication contexts. The actual writer's node
mapping is observed without changing serialization. Capture takes 167.99 s at
886,374,400 bytes peak RSS; a fresh inert receiver passes the complete original
in 46.79 s at 367,816,704 bytes RSS. Both have zero swap, unchanged inputs and
zero network/client attempts. The older numeric return remains intentionally
visible in this control; the following LIVE correction never rewrites it.

The [fixture notice](../tests/core/data/README.md#genuine-pre-fix-saved-molecule-control-sdk216)
owns exact bytes and scope. All 519 packaged members are verified; the first
packaging audit's incorrect 520-member assertion is retained separately and
corrected without changing the capture. SDK205/SDK208/SDK211 remain byte-identical.
The selected checkpoint passes **eight distinct source cases**: the new genuine
file regression, existing SDK211 real-file/helper-default case, original numeric
policy control, and five wiring/licensing cases. The new case also passes copied
receiving with ten byte-identical staged files. Source/copy times are 51.50 /
49.33 s pytest, 52.40 / 50.19 s guarded; peaks are 469,446,656 / 466,968,576
bytes RSS. All gates have complete receptor accounting, 1,170 stable source/input
hashes and zero warnings/swap. Both installed routes copy the fourth capsule.
All 55 file cases collect outside checkout, but only the new copied case executes
in this increment; no complete 55-case pass is claimed. Runtime code is unchanged.
The 9,786-case receipt below retains its prior code/test epoch and is not a new
full-suite claim for this test/control increment.

This control checkpoint precedes the LIVE correction above. Keep old @21/@22
reading unchanged; the
new interpretation needs its own named policy, clean LIVE original and independent
saved admission. Clinical/disease and B6 follow; B7/B8 remain open.

## Molecule saved-reader local checkpoint — navigation follow-up open

Code checkpoint **[`92d1491`](https://github.com/uibcdf/sabueso/commit/92d149180ea0c3196bbebc3a670e1d0a96111adb)**
is committed and pushed to `main` with `[skip ci]`. Its clean SDK215 editable,
distribution and generated labels agree outside the checkout. All **60 LIVE
cases repeat successfully** in 86.23 s pytest / 87.30 s guarded, at 228,638,720
bytes RSS, zero warnings/swap and stable source hashes. The only source change
from the full working epoch is its generated version label; all other 1,168
implementation/test/input paths are identical. These repeated cases add no
distinct coverage. No Actions run is observed for the exact code SHA; remote
CI/governance remain deferred under #148/#112. Following documentation-only
handoff commits do not change this validated implementation.

The [complete composed local checkpoint](evidence/molecule_activity_full_checkpoint_20261107.json)
passes **9,786 distinct offline cases** on the recorded working source against
`6c99b24` / editable SDK214. Exact normal discovery, seventeen separate public
modules and verified native-input receiving agree; copied children and repeats
add no extra cases. The corrected public remainder passes **7,609 cases with ten
expected native skips** in **633.62 s pytest / 634.90 s guarded**, at
3,084,554,240 bytes peak owned RSS and zero swap. All ten skipped public controls
pass in the 1,553-case native increment. Its thirteen acquisition warnings are
the intentional negative controls, retained in the full receptor artifact.
The source maps distinguish earlier unaffected scientific gates from later
workflow/wiring/package-data metadata; no changed epoch borrows an identical-source
claim. Actual wheel/sdist membership and separate installed diagnostic imports
also pass. Exact-head hosted, installed public-dependency/platform, independent
scientific/researcher/agent/workload/consumer and B8 qualification remain open.

The current source additionally recognizes retained `activity_context` in both
human and agent topic catalogs. New-format saved catalogs expose the independent
original descriptor and finite retained-request scope; formats @1–@20 keep their
older unavailable interpretation. Human and machine saving now agree with the
implemented dispatch. Saved row support and save capabilities bind the actual
source-instance operation history: an unrecorded nonempty display no longer
advertises another display's support closure. Machine-first molecule saving also
uses its molecule panel instead of the protein activity panel.

The newest working source additionally restores recorded protein-to-molecule
overviews by exact capture, selected candidate and complete original back history.
It distinguishes the overview operation from the separate topics operation.
Incoming activity/publication anchors are memoized only during one private @21
graph verification; each graph and each ordinary top-level view still runs its
own predicates, and the memo is discarded even on failure. Formats @1–@20 stay
unchanged. All three new exact-history and cross-graph tamper controls pass in
**40.21 s pytest / 40.97 s guarded**, at 1,610,174,464 bytes peak owned RSS,
zero warnings/swap and 1,169 stable hashes, in `b5-molecule-destination-controls-1`.
The same source repeats **443 adjacent passes** in 67.88 s pytest / 68.79 s
guarded, at 2,004,389,888 bytes peak owned RSS with zero warnings/swap and stable
hashes, in `b5-molecule-adjacent-3`.
Its **12-case actual-file/boundary gate passes** in
`b5-molecule-destination-files-1`: four complete original journeys and eight
boundary/cache controls. Explicit node order places one file and one boundary
case in each initial worker pair, preserving full selected scope while avoiding
the preceding run's two idle workers. All four complete original-file journeys
and all eight boundary controls pass in **527.03 s pytest / 527.95 s guarded**,
at 7,743,950,848 bytes peak owned RSS, zero warnings/swap and 1,169 stable hashes.
Receptor integrity, four workers, controller selection and call outcomes agree.
These 12 cases include the earlier three controls; do not count them twice.

The SDK208 receiving prototype now passes its entire original human journey,
then exposes a test-preparation gap: machine requests were hydrated on the initial
per-capture facades but not transferred to the actual second-molecule facade
created during the reenacted journey. The writer now rebinds the captured
selections to the visited facades by exact focal key and ordered inputs, without
recalculating science or generating new expectations. This is a test-hydration
correction, not a confirmed public machine-selection defect. The current complete
module has **44 cases**, and all pass in
`b5-molecule-original-files-full-2`: **1,547.00 s pytest / 1,547.87 s guarded**,
6,664,568,832 bytes peak owned RSS, zero warnings/swap and 1,169 stable hashes.
The complete original 29 SDK205 and three SDK208 scenarios retain 1,513 named
human views and 312 machine requests across 335 pages; twelve boundary controls
complete the module. Controller, four workers, calls and receptor integrity agree.
The first **54-case copied gate** in `b5-molecule-copied-receiving-1` observes
all 54 calls passing, but exits with a local observer error at session finish:
the outside-checkout configuration has no `local_source_inputs` option. Its
missing receptor footer makes the gate invalid. The observer now supplies a
default; a separate bare two-case lifecycle probe passes with complete accounting.
An eight-worker retry in `b5-molecule-copied-receiving-2` stops after 9.68 s
at 3,473,408 bytes owned swap, before any call completes; host available RAM
remains above 54 GiB. No product failure or passing gate is inferred. The full
four-worker fallback passes all **54 cases** in
`b5-molecule-copied-receiving-3`: **2,069.46 s pytest / 2,070.57 s guarded**,
6,206,197,760 bytes peak owned RSS, 9,463,223,840 bytes peak scratch and zero
warnings/swap. Controller, four workers, complete receptor and call outcomes
agree; all 1,169 protected hashes and nine byte-identical staged files remain
unchanged. This is
workspace editable receiving, not installed-artifact qualification. A
separate **264-case joined private/LIVE gate passes** in
`b5-molecule-joined-private-live-1`: 75 original-history cases, 129 human-binding
cases and then all 60 current LIVE cases run in that exact order in one process.
It takes **548.70 s pytest / 549.95 s guarded**, at 769,654,784 bytes peak owned
RSS, zero warnings/swap and 1,169 stable hashes, preserving the import guard.
Source/copy gates use separate four-CPU, 16 GiB RSS/scratch, 3,600 s budgets;
the joined gate is serial with 4 GiB RSS/scratch and 1,800 s. All retain the host
16 GiB reserve, one native thread and zero swap. Do not change protected source
until the final quality checks and code checkpoint close. The earlier 51-case copied collection belongs to
its older source. Ruff, current guide targets/anchors, local governance and
warning-fatal Sphinx pass; the latter takes 30.62 s at 281,370,624 bytes RSS.
The installed-delivery patch is applied, with evidence in
`b5-molecule-installed-delivery-plan-1`. It delivers both new modules, two
helpers and three public capsules once per installed route, runs all 54 cases,
and keeps the helpers out of the selectors. Its new structure regression passes
against the actual workflows. The finite four-hour job ceiling and
one native thread avoid the prior staging job's 45-minute cap; actual installed
OS/Python runtime qualification remains required. Only the two workflow files
and their wiring test differ from the passing 44/264/443 implementation epoch;
the source-delta receipt preserves that distinction. No remote run is dispatched.

The current full public remainder in `b5-full-public-parallel-1` is terminal:
**7,608 passed, one failed and ten expected native-input skips**, in 790.09 s
pytest / 791.85 s guarded, at 1,826,742,272 bytes peak owned RSS and zero swap.
All 7,619 selected nodes and four workers are accounted for, with stable source
hashes and a valid complete receptor. The existing package-data regression finds
`core/_molecule_activity_history_v1/SOURCE.json` missing from the distribution
declaration. This is a failed checkpoint. The explicit one-path fix is now applied,
and both existing package-data cases pass. Actual wheel/sdist inspection verifies
the exact resource bytes and all 773 Python modules; a separate Linux/Python3.14
venv imports the installed wheel and new readers outside the checkout. This
diagnostic uses workspace dependencies and is not the installed platform matrix.
The generated build label and two owned build-only directories were recorded and
restored/removed before the corrected eight-worker public repeat started in
`b5-full-public-parallel-2`. Seventeen separate heavy modules and the verified local-original
increment retain their full scope; this remainder alone is not the composed
full checkpoint.

Fresh complete local collection selects **9,786 distinct offline nodes**:
8,243 public nodes and 1,553 verified native-input nodes, with exactly ten
overlaps. The public remainder owns 7,619 nodes; the seventeen separately
qualified modules own the other 624. Their exact union is verified in
`b5-full-local-collection-1/collection-receipt.json`. Collection executes zero
cases and supplies no passing coverage.

Separate completed gates on the applied-delivery source are recorded in the
[capability receipt](evidence/molecule_activity_saved_capabilities_checkpoint_20261107.json):

| Complete selection | Actual result | Pytest / guarded seconds | Peak owned RSS bytes |
| --- | --- | --- | --- |
| Cell support | 21 passed | 43.38 / 46.05 | 745,766,912 |
| Regional reading | 13 passed | 33.53 / 36.49 | 749,801,472 |
| Original structure navigation | 2 passed | 18.16 / 19.88 | 347,238,400 |
| Verified local-original increment | 1,553 passed | 106.27 / 108.32 | 323,997,696 |
| Saved component navigation | 19 passed | 203.97 / 205.10 | 403,853,312 |
| Model fragments | 41 passed | 86.89 / 88.09 | 258,777,088 |
| Saved scientific exploration | 41 passed | 162.98 / 164.19 | 400,314,368 |
| Original saved bioactivity | 29 passed | 884.42 / 886.90 | 2,950,135,808 |
| Heavy saved-literature partition | 2 passed | 948.62 / 950.62 | 1,005,015,040 |
| Saved quaternary exploration | 41 passed | 98.90 / 100.19 | 331,632,640 |
| Saved sites | 41 passed | 42.10 / 43.32 | 245,968,896 |
| Ordinary copied outer partition | 17 passed | 544.73 / 545.65 | 331,665,408 |
| Structural journey with MolSysMT | 28 passed | 50.32 / 52.14 | 413,184,000 |
| Copied Bio-v2 outer / verified child | 1 / 22 passed | 109.63 / 110.72 | 468,045,824 |
| Copied bioactivity outer / verified child | 1 / 29 passed | 881.48 / 882.48 | 3,001,540,608 |
| Remaining saved-literature partition | 46 passed | 528.33 / 529.51 | 603,389,952 |
| Copied literature outer / verified child | 1 / 48 passed | 1,525.97 / 1,526.85 | 1,067,671,552 |

Every row has complete receptor/scope accounting, zero warnings/swap and 1,169
stable source hashes. The native increment replaces overlapping public skips;
its count must not simply be added to every public selection. The two literature
partitions cover all 48 cases without overlap. All these historical/copied gates
are terminal; the corrected public remainder also passes. Copied children and the repeated 44 molecule-original
cases add zero distinct primary coverage; the ten SDK211 cases have their exact
copied-module identity and byte manifest.
The genuine pre-fix saved control is now retained and qualified above. Continue
the typed root-return correction; keep deferred exact-head CI explicit.
Source-only inspection
has prepared the next `clinical_context`/`clinical` increment using the existing
native reader and separate source assertion subjects; no rich clinical adapter
or new original is implemented yet. Before declaring the molecule journey
complete, finish the [typed root-return follow-up](pending_bugs/molecule_activity_root_selection_equality.md)
with a corrected LIVE producer, genuine new original and independently versioned
receiving; preserve SDK211's original equality interpretation.

The [first focused source epoch](evidence/molecule_activity_saved_capabilities_checkpoint_20261107.json)
passes all **60 LIVE cases**, including a human
round trip with production byte limits, and a separate machine-first file case.
A fresh inert receiver also replays the SDK211 96-view/six-request original with
the corrected catalogs and operation capabilities. The exact scoped source maps
and receptor/resource records are retained in the `live-1`, `machine-1` and
`original-1` directories prefixed `b5-molecule-capabilities-` under
`recovered_work/checkpoint_recovery_20261106/`.

The subsequent source epoch also preserves saved machine requests through a
legitimate focal rebind, checking the exact retained request and entries rather
than requiring the same Python facade. Its **ten-case SDK211 file gate passes in
993.44 s pytest / 995.71 s guarded**, at 2,302,177,280 bytes peak owned RSS with
zero warnings/swap and 1,169 stable source/input hashes. The same receipt records
this separate source epoch; it is not combined with earlier test counts. A
two-case original-file probe passes SDK205 `unqueried` but fails SDK208
`bts-to-benz` at an incoming molecule-question transition.

The current @21 binding now checks that transition against its actual molecule
link panel, exact supplied target and original incoming question, then invokes
the unchanged SDK202 protein grammar on verification-only facade copies. Every
original question, native value and history remains stored unchanged; @17/@19
readers are untouched. The repeated SDK211 inert receiver passes all 96 views,
six requests and new capability checks in 65.16 s. All three incoming-transition
refusal controls pass. The three SDK208 file journeys then reach a second missing
@21 binding: a literal field below a protein activity endpoint inherits that
endpoint's context, while the frozen verifier expects an immediate link parent.
Those red results remain in `b5-molecule-original-files-probe-2`.

The current @21-only literal-child binding checks exact selected-child membership,
inherited context/question, unchanged focal capture, availability and original
native value/support. It delegates ordinary endpoints to the unchanged frozen
verifier. The first literal-child probe exposed an incorrectly reused molecule
question check; that check now lives at the molecule caller while the protein
caller validates its own question. The focused positive/foreign-location/context
test passes in **31.75 s pytest / 33.45 s guarded**, at 519,159,808 bytes peak
owned RSS, with zero warnings/swap and 1,169 stable source/input hashes. Keep
the intermediate red source's evidence in `b5-molecule-original-files-probe-3`.

The first **complete 36-case original-file gate finishes with 32 passes and four
failures** in `b5-molecule-original-files-full-1`: all 29 SDK205 and three SDK208
scenarios plus four boundary controls executed. It takes 1,505.24 s pytest /
1,506.23 s guarded, at 6,275,788,800 bytes peak owned RSS, with zero warnings/swap
and 1,169 stable source/input hashes. Receptor integrity, controller/four-worker
and call-phase accounting agree. It never creates a new original; its red result
does not qualify complete-module admission.
The broad gate exposes the reverse transition as well: an
intermediate molecule view inherits the protein's `measured_molecules` question
after an explicit declared-object/candidate crossing. Its current molecule-only
question check rejects it. Keep that result red and implement the reverse
@21-only binding, verifying the actual protein link,
selected exact molecule pin and original question. Do not rewrite the captured
question or accept it without its source-backed destination history.
SDK205 `multiple-aliases` also exposes an endpoint-occurrence defect: operation
registration matches an assay/citation link by role and label, which are not
unique across native members of the retained aliases. It refuses the original
journey before file writing. Bind the exact selected destination location;
equal labels must never merge source records or captured identities. Keep this failure
visible alongside the three reverse-transition failures.
The same protected source passes **443 adjacent cases** across access, human
navigation/labels/previews, earlier literal and chemical saving, activity,
literature and quantity paths: 60.90 s pytest / 61.88 s guarded, 2,045,861,888
bytes peak owned RSS, zero warnings/swap and 1,169 stable hashes. The unchanged
original @17 bioactivity module also passes all **29 cases** in 840.85 s pytest /
843.34 s guarded, at 2,949,963,776 bytes peak owned RSS, zero warnings/swap and the
same stable source map, in `b5-molecule-old-bioactivity-1`.
A staged payload outside the checkout collected
all 46 new file cases with nine byte-identical source/input copies; collect-only
is explicitly not receiving or installed-artifact qualification. Its manifest
and delivery plan are in `b5-molecule-copied-preparation-1`.
Keep the first red source's evidence in
`b5-molecule-original-files-probe-1` and do not borrow its tests across source
epochs. The preceding 214-case result keeps its original hashes. Original
capsules, frozen predicates and formats @1–@20 remain fixed.

The next working correction validates the reverse incoming protein question only
through its verified original protein object/candidate link, exact molecule pin,
snapshot and ordered inputs. It keeps the original question unchanged. Endpoint
verification and operation registration share exact-location disambiguation for
equal labels. Read-only retained diagnostics check the three incoming molecule
instances and four ambiguous assay/citation endpoints before the correction;
they are not file-admission passes. The **nine-case focused gate is terminal but
incomplete** in
`b5-molecule-transition-fixes-1`: four previously red original-file journeys and
five new exact-origin/question/focal/candidate/location controls. The complete
module now has 41 cases; its previous 36-case result remains bound to the red
source. The supervisor stops the focused gate at its declared **1,800.20 s**
ceiling: six completed passes, two completed failures and the third SDK208
journey interrupted. Its receptor has no complete final record. The six observed
passes include the entire SDK205 multiple-alias original file journey and all
five new boundary controls; do not claim a nine-case pass. Source maps remain
stable at 1,169 files, with 5,148,803,072 bytes peak owned RSS and zero swap.
The corrected source separately repeats all **443 adjacent cases successfully**
in 64.79 s pytest / 65.82 s guarded, at 2,019,373,056 bytes peak owned RSS,
zero warnings/swap and 1,169 stable hashes, in `b5-molecule-adjacent-2`. Its
controller, eight workers and receptor call records agree. This repeat adds no
distinct cases and does not replace the pending original-file qualification.
The corrected copied payload collects **51 cases** (ten SDK211 and 41 complete
original/boundary cases) outside the checkout, with nine byte-identical copies
and valid receptor stream integrity. Its execution is correctly `INCOMPLETE`
because collection executes zero cases. Retain the staged directory named in
`b5-molecule-copied-preparation-2/stage.json` for full copied receiving; the
earlier 46-case preparation keeps its own source and scope.

The focused gate has now written the first two SDK208 files (58,269,859 and
55,070,851 bytes), and fresh readers pass integrity/semantic admission and the
first part of the original journey. Both then fail the unchanged
`second/destination` view-reference comparison: the generic source-backed return
creates a newly annotated saved overview instead of replaying the captured
destination. Preserve the original comparison; bind this recorded generic
destination to its exact original history/capture in @21. The interrupted third
file also exists for retained receiving diagnosis; it still needs a complete
passing gate. All three owned files remain #148/#112 evidence.

Owned phase diagnostics locate substantial work in shared packing and incoming
activity/literature navigation verification. The baseline diagnostic reaches its
declared 480 s ceiling during restore; this is diagnostic termination, not a
passing file gate. An experimental larger pack memo takes 138.79 s versus
130.41 s baseline packing and uses more RSS, so there is no evidence to adopt
that change. A separate bridge-only per-restore incoming-anchor memo experiment
finishes restore in **66.17 s** and the complete save in **275.76 s guarded**,
at 2,236,997,632 bytes peak owned RSS with zero swap. It fully verifies each
incoming activity/publication anchor once; the ordinary top-level predicates
remain active. This is a candidate for an explicitly scoped @21 implementation
with fresh-read/tamper controls, not a product or complete-original replay pass.
Separate writer sessions have session-specific lookup aliases and are not
byte-identical controls. These experiments change only their own process and
produce no new original expectations.
Raw graph inspection also confirms the exact original `second/destination`
overview already exists as N18 with its protein source-link origin N15. A
process-only receiving prototype first found both the topics and overview
operations, then passed the complete human journey when it selected the recorded
overview operation. Its subsequent machine failure exposed the test-preparation
gap described above. Keep unrelated/historical generic navigation unchanged
and never choose a destination by a shared label or molecular name.

After these checks, finish complete SDK205/SDK208 file replay,
copied receiving and affected adjacent/historical gates. B4–B8 and the full
six-stage objective remain open; release/consolidation and remote workflows
remain unresumed.

## Preceding real molecule file checkpoint — admission unfinished

The preceding @21/@22 writer and independent reader pass the
[nine-case actual-file gate](evidence/molecule_activity_real_file_checkpoint_20261107.json).
A **31,505,022-byte file** retains the complete SDK211 graph. A fresh process
outside the checkout replays all **96 named human views and six machine
requests/pages**, including typed quantity filters, exact source/native/back
routes, 493 public target records and the full 9/459-link publication contexts.
Current Cards, science, clients, digesters and LIVE molecule UI helpers are
forbidden during receiving. Three further isolated receivers resave as plain,
gzip and zstd and repeat the same original replay. Six fully rehashed semantic
alterations are rejected. Positive file cases explicitly remove invocation byte
budgets; production limits stay unchanged.

Operation histories bind actual source-view instances, rather than equal semantic
handles. Only actual visited endpoints register native crossings. Explicit
molecule/target source children retain their original context/back/focal scope;
generic foreign-capture inspection still refuses. The original numeric
root-return limitation below remains unfixed and explicitly preserved.
The distinct [source-child finding](pending_bugs/molecule_activity_source_child_scope.md)
has an internal owning-update draft awaiting authorization to publish.

All **nine cases pass in 702.51 s pytest / 704.67 s guarded**, at 2,284,380,160 bytes
peak owned RSS, with zero warnings or owned swap and 1,168 stable scoped source/
input hashes. The source is a dirty implementation against `6c99b24` with editable
SDK214 metadata, not a clean-source qualification. Its preceding committed
checkpoint is `6c99b24` below; the latest code checkpoint is recorded at the top.
All original capsules and formats @1–@20 stay
fixed. Successful per-case transport scratch is released by pytest; the module
file, original tar and main independent-reader report remain owned evidence.

The same unchanged source also passes **205 private-original/older-discovery
cases in one process**, for **214 distinct selected cases** with the new file
module. This regression takes 392.61 s pytest / 393.74 s guarded at 781,889,536
bytes peak owned RSS, zero warnings/swap and the same 1,168 stable source hashes.
It deliberately does not select the old LIVE save-refusal expectation: resolve
that changed public contract below. Lint, formatting, guide paths/anchors and
warning-fatal Sphinx also pass; none substitutes for the pending profile gates.

Four further SDK205 receiving diagnostics now pass outside the checkout with
the same current helpers forbidden: BTS, benznidazole (including percentage/null
values), two exact target snapshots and missing context. They replay **265
original named views and 46 machine requests across all 51 pages**. Original
menu nodes are retained and checked separately from newly generated saved topic
menus, which intentionally add availability and have different handles. The first
full diagnostics incorrectly equated those distinct menu values; their red
receipts remain visible. These diagnostics add no pytest case count and do not
qualify the other 25 SDK205 scenarios or the SDK208 routes.

That source's new saved menu marked retained `activity_context` as `not_saved`;
the current working correction above addresses its inventory and public catalog.
It also checks capabilities of newly requested display histories against their
actually retained operation routes. Keep original menu nodes, source values and
history fixed while completing this integration.
All diagnostics are terminal; their files, scripts, source maps and reports remain
owned #148/#112 evidence for full-original/copied qualification. Seven ended owned
scratch/build directories were removed (847,107,491 bytes), with no cleanup failure.

**Next:** complete every SDK205/SDK208 original journey and copied receiving,
then the affected adjacent/historical gates and public descriptor/default-budget
contract. At that preceding source epoch the descriptor still advertised
`save=False`; the current working contract and its qualification are described
above. This selected gate does not finish public admission, B4/B5, full offline,
hosted/artifact qualification or B7 acceptance. B8 remains paused. Keep the full
six-stage objective and exact-final-head CI/governance recovery under #148/#112;
no remote workflow has been dispatched.

## Joined human/LIVE guard qualification — 2026-11-07

The clean `5422dac` / SDK213 check exposed an import-isolation defect in the new
test guard: importing the LIVE UI after patching its provider retained a forbidden
`materialize` alias. The following LIVE test failed. The guard now imports the UI
before patching providers. Product code, original capsules and frozen predicates
are unchanged. This is a test correction, not a provider defect.

The [corrected joined receipt](evidence/molecule_activity_human_binding_isolation_checkpoint_20261107.json)
passes all **206 cases in one fresh process**: both private modules followed by
the two public refusal/discovery cases. It verifies exact receptor/nodes and
1,164 stable scoped source/input hashes, with zero warnings or owned swap.
Qualification takes 383.35 s pytest / 384.46 s guarded at 782,995,456 bytes peak
owned RSS. The focused 131-case repeat adds no distinct coverage. The original
red artifact remains visible; the corrected source uses editable SDK213 metadata
against `5422dac`, with the changed test bound separately.

The separately approved numeric root-return report is now
[published in #148](https://github.com/uibcdf/sabueso/issues/148#issuecomment-6713763040)
with its exact reviewed body. LIVE behavior remains unfixed. At that checkpoint,
public saving and @21/@22 dispatch remained disabled. Its **next deliverable** was a complete real-file
journey for the SDK211 original, with source operations bound to their actual
retained history, transport/resave and a fresh inert reader. Then extend that
file qualification over all SDK205/SDK208 journeys and copied receiving. Equal
item/view handles must not silently select the last link panel from a different
display request. The selected real-file result above now supersedes that draft
status; full admission remains open. The full
six-stage objective, B7/B8 and cumulative exact-final-head CI/governance recovery
stay open under #148/#112; no remote workflow has been dispatched.

## Private original molecule human binding — 2026-11-07

`card_exploration_molecule_activity.py` now implements original human/machine
row, quantity, question, source/link/support and visited-endpoint predicates,
with retained routing/manifest scaffolding. The
[selected receipt](evidence/molecule_activity_human_binding_checkpoint_20261107.json)
passes **206 distinct cases**: 129 new human-binding cases, all 75 prior private
object/restoration cases and two public save-refusal/older-saved-discovery cases.
The earlier 123-case source epoch adds no distinct coverage. Complete receptor
integrity, exact nodes, 1,164 stable scoped source/input hashes and zero warnings
or owned swap are verified. The main 204-case gate takes 368.80 s pytest /
369.92 s guarded at 769,396,736 bytes peak owned RSS. The two public cases take
7.04 s pytest / 8.05 s guarded.

The new gate hydrates all **104 actual SDK211 instances**, their exact flags,
parent/explorer-parent identities and six machine requests from the immutable
original. Current Cards, science, clients, digesters and LIVE molecule UI helpers
are forbidden during human verification. Full 493-record input and 9/459-link
publication scopes remain intact. Eighteen alteration controls reject foreign
support, units, membership, payloads, questions, navigation scope and presentation
flags. Original quantities and source-owned values are never regenerated.

A separate [confirmed LIVE return limitation](pending_bugs/molecule_activity_root_selection_equality.md)
conflates integer `33` and floating `33.0` through Python equality. The original
graph contains that behavior; its historical predicate explicitly preserves it
without normalizing either operand. A bounded SDK212 probe reproduces it with
unchanged inputs and zero source/network attempts. It remains unfixed, with a
separately approved [report published in #148](https://github.com/uibcdf/sabueso/issues/148#issuecomment-6713763040).
The previously approved
quantity-navigation report is already
[published](https://github.com/uibcdf/sabueso/issues/148#issuecomment-6712960392).

Qualification uses editable SDK212 metadata against parent `9c29eb4`, with the
new implementation and tests bound by their own hashes. Public saving and
@21/@22 storage dispatch remain disabled. Untested manifest/routing helpers and
internally staged verifier/shared-value copies do not constitute file admission.
**Next:** finish complete SDK205/SDK208 human replay, original literal descendants
and record-detail display bindings, explicit @21/@22 dispatch, whole-bundle
semantic resealing, transport/resave and fresh inert/copied file receiving.
Formats @1–@20, all three capsules, frozen predicates and scientific defaults
stay fixed. This is selected local verification; full offline, hosted,
installed-artifact, scientific/researcher and actual-consumer gates remain open.
Cumulative exact-final-head CI/governance recovery stays under #148/#112; no
remote workflow is dispatched for this intermediate block. The six-stage
objective and B7/B8 boundaries remain open.

## Genuine corrected quantity-display original — 2026-11-07

The corrected clean **`af5180b` / SDK211** producer is committed and pushed with
`[skip ci]`; all 60 LIVE cases pass again on its exact clean editable runtime,
after the selected 735-case correction checkpoint. The
[new original receipt](evidence/molecule_activity_quantity_original_20261107.json)
byte-verifies **516 members / 123,460,582 member bytes**. Its
[5,304,482-byte public capsule](../tests/core/data/README.md#corrected-quantity-display-live-original-sdk211)
retains 96 named views, all 104 observed instances and six machine requests/pages
across JSON/PyUnitWizard quantities and target/group/record grains.

The original records full flags, overrides and exact parent/explorer-parent
instance identities. A separate audit verifies the acyclic graph, every back
reference, all 104 flag sets and 16 quantity cells with explicit field/unit
bindings. Equal semantic view handles retain their distinct actual instances and
typed original operands. All 493 public target records, the complete 9/459-link
bibliography and supplied-input order remain intact. Whole-capture persistent
network/client counters are zero; capture takes 63.91 s at 220,577,792 bytes peak
owned RSS, with zero swap. Packaging and member verification take 5.36 s.

This observation follows private foundations and incomplete internal prototype
work, and precedes full installed saved admission. The SDK205/SDK208 capsules
remain byte-identical. **Next:** finish explicit independent saved admission over
all three originals, full human/source/origin replay, semantic resealing,
transport/resave, fresh inert file reading and copied receiving. Public saving
remains false; no complete saved-reader or researcher gate is claimed. Broader
B4–B6, B7/B8, cumulative exact-final-head CI recovery and the full six-stage goal
remain open under #148/#112.

## PyUnitWizard display-filter navigation correction — 2026-11-07

Full-reader integration exposed a public LIVE boundary defect: a PyUnitWizard
measurement filter selects the correct molecule activity row, then source
navigation fails because the generated display request contains a non-JSON
quantity object. The [owning report](pending_bugs/molecule_activity_quantity_display.md)
records the complete public reproducer and its
[approved issue update](https://github.com/uibcdf/sabueso/issues/148#issuecomment-6712960392).
The correction stores an explicit finite value/unit node for this operand while
preserving existing JSON operands, source values and scientific policies.

The [selected correction receipt](evidence/molecule_activity_quantity_display_checkpoint_20261107.json)
passes **735 distinct cases**: all 60 LIVE cases, 291 shared, 383 native/profile
and one isolated copied-consumer case. The copied 60 child cases and six focused
red/green repeats add no distinct coverage. Complete receptor integrity, exact
controller/worker accounting, 1,157 stable source/input hashes and zero owned swap
are verified. Two expected offline UniChem warnings remain visible. Qualification
uses editable SDK210 metadata with changed code/tests bound separately against
`75a7533`. This is selected local receiving, not a full offline, hosted, installed
artifact or human/scientific checkpoint.

**Next:** qualify the corrected clean producer and preserve genuine positive
quantity-display navigation controls, then finish explicit independent saved
admission and full original human/source/origin, semantic resealing, transports/
resave, fresh inert reading and copied receiving. The private 75-case restoration
foundation retains its own source binding. Current saving remains false; original
capsules, frozen predicates, scientific defaults, Card schema and formats @1–@20
stay fixed. Cumulative exact-final-head CI/governance recovery remains under
#148/#112; the six-stage objective stays open.

## Retained molecule-result restoration foundation — 2026-11-07

The current increment adds private retained-result restoration to
`card_molecule_activity_history_v1.py`. It reconstructs rows from recorded entry
order and native member occurrences in the original nested target wires, without
new activity/ligand calculation. Native crossings expose only separately retained
wrappers in the exact focal/target/input/policy scope; missing endpoints fail
explicitly. This helper does not admit a saved format or enable public saving.

The [selected receipt](evidence/molecule_activity_retained_checkpoint_20261107.json)
passes **75 distinct cases**: the prior 39 independent predicate cases, retained
restoration of all 29 SDK205 and three SDK208 scenarios, and four foreign-scope
controls. Restoration uses all 119 original molecule wires, original member/order
witnesses and 312 typed machine requests across 335 pages. Current Card/science/
client/digester APIs and expected-result/materialization functions are blocked
during restoration. The full gate has complete receptor integrity, exact node
accounting, 1,157 stable source/input hashes and zero warnings/swap. It takes
358.68 s pytest / 359.66 s guarded at 759,013,376 bytes peak owned RSS. The earlier
36-case source epoch adds no distinct cases. Original capsules and frozen
predicate packages remain byte-identical; qualification uses editable SDK209
labels with changed restoration/test source bound separately against `f48c669`.

An incomplete admission-binding prototype is retained internally under
`recovered_work/checkpoint_recovery_20261106/b5-molecule-saved-admission-work-1/`.
It is staging, not installed runtime code or a qualified @21/@22 reader.

Continue explicit saved admission/restoration, human/source/origin bindings,
whole-bundle semantic tampering, transport/resave, fresh inert reading and copied
receiving. Formats @1–@20 remain fixed; the full six-stage objective stays open.

## Corrected multi-focal LIVE original — 2026-11-07

The corrected clean producer **`142618d` / SDK208** is committed and pushed with
`[skip ci]`; import/distribution/generated labels agree outside the checkout.
Its selected 765-case correction checkpoint and 90 clean-head repeats retain
their recorded scope. The new
[supplemental original receipt](evidence/molecule_activity_multifocal_original_20261107.json)
byte-verifies **1,740 members / 452,807,056 member bytes**, containing three complete
multi-focal journeys, 176 named human views and 24 machine requests/pages. The
[public capsule](../tests/core/data/README.md#corrected-multi-focal-live-molecule-activity-supplement-sdk208)
is 18,491,162 bytes and preserves each molecule's complete native crossing,
wrapper pin, source/support and back context. Every case retains the public
493-record target and full 9/459-link bibliography. The same-ID second snapshot
is explicitly synthetic metadata; source statements stay unchanged.

The full capture has persistent zero network/client-attempt counters, 1,154
stable producer-source hashes and zero owned swap. Capture takes 176.52 s at
399,732,736 bytes peak owned RSS; byte packaging/verification takes 17.29 s.
This supplement follows the independent private kernel and precedes full new
saved admission. The original SDK205 capsule remains byte-identical.

The three new independent predicate controls pass with current Cards, science,
public digesters and source clients blocked. They compare both focal scopes,
all retained molecule wires, complete native wrappers/locations and typed machine
frames. The complete expanded private module passes **39 cases**, with complete
receptor integrity, exact node accounting, 1,157 stable source/input hashes and
zero warnings/swap. It takes 180.46 s pytest / 181.48 s guarded at 635,138,048
bytes peak owned RSS. The new controls compare all 20 supplemental molecule
wires, six complete crossings and every machine frame; the 176 human views still
require independent saved UI/source/origin replay. Focused repeats add no
distinct cases. No runtime or frozen predicate implementation changes here.

**Next:** implement explicit independently versioned saved admission/restoration
over both originals, full human/source/origin replay, semantic resealing,
transport/resave, fresh inert file reading and copied receiving. Public saving
remains false. Formats @1–@20, scientific defaults and Card schema stay fixed.
Broader B4–B6, B7/B8 and the six-stage goal remain open; cumulative exact-final-head
CI/governance recovery remains under #148/#112.

## Exact-focal molecule crossing cache correction — 2026-11-07

Cross-focal receiving exposed a [LIVE cache defect](pending_bugs/molecule_activity_cross_focal_cache.md):
after explicit molecule → target → molecule navigation, the explorer could
retain the second molecule while returning the first one's native crossing.
The cache now includes the exact focal capture alongside the target, ordered
inputs and policies. Three regressions cover both compound orders and explicit
selection of a separate same-ID snapshot; target activity evaluation stays shared.

The [selected correction receipt](evidence/molecule_activity_cross_focal_checkpoint_20261107.json)
verifies **765 distinct passes**: 54 LIVE, 36 private original, 291 shared,
383 native/profile and one isolated copied-consumer case. Its 54 child cases and
focused repeats add no distinct coverage. All five phases have complete/integrity
receptor artifacts, exact controller/worker accounting, 1,156 stable source/input
hashes and zero owned swap. Two expected offline UniChem warnings remain visible.
Qualification used editable SDK207 metadata with the changed source separately
bound against parent `4859afb`; it is selected local QA, not a full-source,
installed-artifact or human/scientific checkpoint.

**Next:** qualify the corrected clean producer and capture supplemental genuine
multi-focal routes before new saved admission. The SDK205 original stays
byte-identical: its one-focal-per-case scope does not exercise this transition.
Then finish independent saved admission, complete human/source/origin replay,
semantic resealing, transport/resave, fresh inert reading and copied receiving.
Public saving remains false. Native policies, schema and formats @1–@20 stay fixed.
The report draft awaits concrete publication permission; code work continues.
Intermediate CI remains deferred under #148/#112 to the agreed cumulative
exact-final-head CI/governance recovery through gh-run-receptor. Broader B4–B6,
B7/B8 and the full six-stage goal remain open.

## Independent molecule activity predicate checkpoint — 2026-11-07

A new private `_molecule_activity_history_v1` package freezes the SDK205
identity/result/selection and complete ligand/site/crossing predicates, with
inert captured inputs and a Deck facade. `card_molecule_activity_history_v1.py`
compares original wires and supplies independent selection expectations. The
[selected receipt](evidence/molecule_activity_frozen_checkpoint_20261107.json)
verifies **87 distinct passes**: all 36 private owning cases plus the unchanged
51-case LIVE profile. Every one of the original 29 scenarios is retained, with
all 99 complete molecule-activity wires, 26 distinct native crossing payloads,
288 typed machine requests and cells across 311 complete pages. Six modified-field
controls and opaque False/int0/float0/null metadata pass. Mutable Card/Deck
construction, scientific readers, public digesters and clients are blocked.

Both phases have complete/integrity receptor artifacts, exact node accounting,
1,156 stable source/input hashes, zero warnings and zero owned swap. The owning
phase takes 136.69 s pytest / 137.60 s guarded, at 592,568,320 bytes peak owned
RSS; LIVE takes 51.51 s / 52.58 s, at 208,510,976 bytes. The earlier 36-case
source epoch is retained separately and adds no distinct cases. This is selected
private predicate qualification, not a repeated full offline checkpoint or saved
bundle admission. Qualification used editable SDK206 labels; source hashes bind
the changed implementation separately from its `8341221` parent.

**Next:** integrate explicit independently versioned saved admission, restore
retained originals, verify human/source/return and origin bindings, whole-bundle
semantic resealing, transport/resave, fresh inert file reading and copied
receiving. All 1,337 original named human routes still need independent saved
replay. Public saving remains false; formats @1–@20 and native defaults stay
fixed. Broader B4–B6, B7/B8 and the full six-stage goal remain open.

## Complete molecule activity LIVE original — 2026-11-07

The corrected clean producer is **`ddc1fc8` / SDK205**, committed and pushed
with `[skip ci]`. Import, distribution and generated labels agree outside the
checkout at `0.14.0+205.gddc1fc8`. Its
[genuine original receipt](evidence/molecule_activity_live_original_20261107.json)
verifies all **6,035 members / 1,715,663,795 bytes** before any independent
molecule-activity saved reader exists. The byte-identical
[public capsule](../tests/core/data/README.md#complete-original-live-molecule-activity-capture-sdk205)
retains 29 scenarios, 1,337 named human views, 288 exact machine requests with 311 pages,
complete native/access/source objects, quantities and raw public inputs.
The full public 493-record target and original 9/459-link bibliography remain
intact; the explicitly synthetic copy's additional citation stays in its
complete ten-link context. Identity, uncertainty and source/query states are
separate; native scientific defaults and Card schema are unchanged.

A capture-helper expectation stopped the initial phase after 21 complete cases.
The explicit continuation verifies all 4,893 prior member hashes unchanged and
adds the remaining eight cases without regenerating earlier observations.
The stopped log/resource receipt, both scripts and prior-member inventory are
inside the capsule. Both phases install network/client-construction guards;
the resumed phase records zero attempts. Initial in-memory counters were not
persisted on failure and are not claimed as measured zeros. The earlier separate
partial attempt is retained locally, outside this complete original.

**Next:** implement independent original saved reading, full transport/resave,
semantic tamper refusal, inert fresh-process and copied receiving. Saving is
still refused for this profile. Formats @1–@20 and all earlier originals remain
fixed. Continue from the
[profile contract](pending_proposals/card_molecule_activity_exploration.md).
No remote CI, installed artifact, human acceptance or release is established by
this original capture. The full six-stage program, broader B4–B6, B7 acceptance
and authorized B8 delivery remain open; B2 default review stays deferred.

## Corrected molecule identity code checkpoint

The earlier `69c0914` / SDK204 selected receipt retains its 1,133-case source
scope. Pre-capture receiving then found literal source records being admitted
through broader native copy/parent context. The correction at `ddc1fc8` projects
membership through selected explicit identities, retains complete native context
and preserves source-record focus across parent-normalized native keys.
The [identity report](pending_bugs/molecule_activity_identity_membership.md)
records the exact counterexample and
[authorized owning update](https://github.com/uibcdf/sabueso/issues/148#issuecomment-6710936650).

The [selected correction receipt](evidence/molecule_activity_identity_checkpoint_20261107.json)
verifies 726 distinct passes: 51 owning, 291 shared, 383 native/profile and one
copied outer case. Its 51 child cases overlap and add no distinct coverage.
Two expected UniChem fixture warnings and zero owned swap are recorded. All 51
owning cases pass again on the clean SDK205 runtime. Root Ruff, fixture delivery,
governance and warning-fatal Sphinx passed at that code checkpoint. The new
original capture and its integrity checks are a separate qualification scope;
they are not a repeated full offline suite or independent saved-reader pass.
Hosted CI/governance remains deferred under #148/#112 to the agreed cumulative
exact-head checkpoint through gh-run-receptor.

## Last complete checkpoint and next action

The last complete checkpoint implements independent saved reading for the shared literature
catalog and SDK202 activity bibliography, under semantic @19 / optional sharing
@20. The [full local receipt](evidence/literature_saved_checkpoint_20261107.json)
verifies **9,466 distinct passing cases** across 19 actual phases. This supersedes
the selected checkpoint as the current local qualification; it does not establish
hosted, installed-artifact or independent human acceptance.

Fresh collection contains 7,923 public nodes and 1,553 marked native nodes. The
public phases pass 7,913 cases and skip exactly ten local-original controls; the
native phase passes all 1,553, replacing those skips once. The composition has
9,476 primary executions and 9,466 distinct passes, with no failures, errors,
unexecuted cases, reruns, xfails or xpasses. Thirteen warnings are reported. All
owned gate trees report zero swap within their declared resource limits. Copied
29/48/22-case child workloads overlap source cases and add no distinct coverage;
their temporary child streams are indirect passing-outer evidence.

Saved browsing preserves original native values, typed requests, membership,
ordering, complete source support, uncertainty and publication/source/locator/back
navigation without current scientific readers or acquisition. The literature
cohort replays all 65 original machine queries, thirteen complete wires and the
full 459-link publication. That graph uses explicit 128 MiB transport allowances;
the product's default 64 MiB refusal and 256 MiB logical budget remain unchanged.
Original @1–@18 meanings and controls remain fixed; @17/@18 reads and resaves
retain SDK200 Bio-v1. See the [literature contract](pending_proposals/card_literature_exploration.md).

The clean LIVE producer is **`1145ea3` / SDK202**. Its
[genuine literature original](evidence/literature_live_original_20261107.json)
contains 3,818 independently verified members and predates reader implementation.
The additional clean SDK202 Bio scalar original has 755 verified members and
predates Bio-v2, not the initial literature reader. Earlier selected receipts
retain their own scope: [LIVE 1,202](evidence/literature_live_checkpoint_20261107.json)
and [saved 1,274](evidence/literature_saved_selected_checkpoint_20261107.json).
Never regenerate an original to pass a later reader.

Full receiving used coherent imported/distribution/generated label
`0.14.0+202.g1145ea3` with changed implementation bound separately by hashes; that
label is not a clean producer claim for the reader. The receipt carries 1,273
public source hashes and separate generated metadata. All 1,311 internal target
hashes were verified; 37 local-only originals remain omitted from the public map.
Earlier stopped/failed attempts are preserved, including the monitor deletion
race and the stale generic-catalog expectation. A one-literal test correction
retains the structure/identity/no-acquisition controls; its 40-case owning gate
and the repeated full public phase pass. No failed coverage enters the union.

Continue with the exact molecule-to-supplied-target activity-context journey,
then the remaining molecule, clinical and disease profiles and B6. Its uncommitted
implementation reuses explicit source identity edges, captured target pins and
existing native measurement/group/record/assay/publication readers; it has not
passed its complete qualification. Keep both foundational and pilot-driven routes and the full B0–B8
inventory in the [continuation plan](CONTINUATION_PLAN_20261104.md#destination-review-and-next-actions).
B2 scientific/default review is explicitly deferred; B7 independent acceptance
remains open and B8 consolidation/publication remains paused.

Intermediate commits use `[skip ci]` as requested. #148/#112 own recovery at the
agreed cumulative exact-head CI/governance checkpoint through gh-run-receptor.
No new remote run, release, tag, freeze or staging is authorized or claimed by
this local result. Every increment updates this page, its feature contract and
applicable API/test guidance in the same change.

## Published and development state

| Scope | Current state and evidence |
| --- | --- |
| Published package | **0.14.0**, source/tag `78623d0`; installed OS/Python gates, public install and Zenodo archive are recorded in the [release receipt](../devtools/conda-build/receipts/sabueso_0.14.0_public_2026-10-09.json) |
| Public Conda package schema | **0.3.13** in Sabueso 0.14.0 |
| Forgejo source candidate schema | **0.3.14**, frozen for 0.16.0, with 1,985 recorded paths; see [SCHEMA](SCHEMA.md) |
| Packet mapping | Current development default **`packet_aspects@18`** as declared in `sabueso/core/packets.py`. Original mappings retain their own meanings. Packet mapping, Card schema and exploration file format are separate versions |
| Clean pre-reader LIVE source | `1145ea3` / SDK202: LIVE shared literature; [1,202 selected cases](evidence/literature_live_checkpoint_20261107.json), plus separately scoped post-commit controls. Its genuine capture precedes independent saved reading |
| Earlier complete local baseline | `7ec81ce`: 9,276 distinct passed with [exact hashes](evidence/destination_checkpoint_20261106.json) against transferred parent `0e4d7d4a80e3a32437acea25204bef80b185f981`. This historical result does not qualify the current reader |
| Producer labels during full receiving | Imported/distribution/generated label `0.14.0+202.g1145ea3`; changed source is bound separately by hashes, not claimed as a clean producer. Generated metadata is separate from versioned public source. Original controls retain their actual producer labels |
| Saved reading checkpoint | Chemical semantic @15 and sharing @16 are committed with 705 selected local cases plus independent whole-session receiving; exact-final-source hosted, artifact, scientist and researcher acceptance remain separate |
| Earlier SDK200 activity checkpoint | Independent activity semantic @17 and sharing @18 pass **1,109 distinct selected local cases**; the [receipt](evidence/bioactivity_saved_checkpoint_20261106.json) preserves the genuine SDK200 live control, complete saved workload, exact node accounting and deferred remote/artifact/human acceptance |
| Current local shared saved reader | Semantic @19 / sharing @20: [9,466 distinct passing local cases](evidence/literature_saved_checkpoint_20261107.json), exact 19-phase composition and preserved older formats. Copied literature/Bio receiving passes; exact-head hosted, installed-artifact and independent human acceptance remain open |
| Machine migration | All 10,654 declared payload files were restored and independently hash-verified, including 37 protected originals. Both ZIPs and auxiliary staging were removed at the maintainer's request. Retained manifests/receipts remain local; the active released receptor checkout is now `../pytest-receptor-1.2.0` |
| Hosted receiving | Latest read-only metadata observation, 2026-11-07 03:27 UTC: corrected `896eaf8` run `42311030582` has 13 successful jobs and four queued macOS jobs; overall conclusion remains pending. This observation starts no CI and does not supply missing full logs or qualify newer code. The earlier `7ec81ce` Windows encoding failure and its original receipts remain preserved |
| Release target | **0.16.0** for the Forgejo source release. Public package delivery and the other native platform lanes remain pending |

## Implementation and qualification at the November handoff

The [chemical profile contract](pending_proposals/chemical_classification_exploration.md)
connects source-bound native classification, readable molecule classes/roles,
compact typed agent selection and original source/open/back routes. Chemical
membership or a source-stated role does not establish target activity or efficacy.
The locally validated saved checkpoint preserves original native inputs/interpretation, exact
executed requests, typed flags, uncertainty and navigation under independent
original reading. Original scientific rules and earlier saved formats stay fixed.

| Receiving scope | What is actually established |
| --- | --- |
| Earlier candidate | 81 native/live/saved and 428 adjacent cases passed, **before** the extra literal metadata correction; 509 distinct cases are not final-current-source qualification |
| Corrected literal routes | 14 focused regressions pass, including false/null/array metadata, source-looking names, related/back continuity and refusal of a resealed scientific-manifest claim |
| Registry/licensing/delivery | 57 cases and fixture/registry/schema/governance tools pass on the committed source blobs; shape and warning-fatal Sphinx also pass |
| Static checks | Complete root Ruff format/check pass; guide links/examples retain their own scoped receiving |
| Complete corrected source | **95 passed**: saved 38 + live 27 + native 30; source blobs match committed `0f197e5` |
| Historical scientific reading | **123 passed**, three separate 41-case modules. The earlier combined host-reserve stop remains a failed historical attempt |
| Copied payload | Both outer isolated consumers pass, with nested saved 38 and live 27 cases; nested counts are not added to distinct totals |
| Frozen original controls | 101 original files rechecked byte-identical; original SDK192/SDK193 capsules retained. Never regenerate them to make a newer reader pass |

The [new local checkpoint receipt](evidence/chemical_saved_checkpoint_20261106.json)
records **705 distinct selected cases**, source blob identity, separate gates and
public whole-session save/read/resave: two molecules, 114 source/context routes,
zero source queries and preserved original science. All guards observed zero owned
swap. The saved agent page comparison follows resolved typed nodes and values;
opaque session-local lookup tokens are not portable global IDs.

The [earlier candidate receipt](evidence/chemical_saved_candidate_20261106.json)
and [literal routing report](pending_bugs/chemical_literal_metadata_routing.md)
preserve the original stopped/failing and narrower receiving scopes. Do not rewrite
those observations as success. Independent scientist/researcher/consumer and
exact-final-source hosted qualification remain open.

<a id="destination-receiving-and-current-regressions"></a>

## Destination receiving and corrected regressions

The final destination gate passes **95 chemical cases plus two outer copied
consumers**. Their nested 38/27-case runs and an initial repeated 95-case run are
not additional distinct cases. Pip closure, original fixture delivery (81 public
plus 37 protected), registry, schema, governance and C/Rust toolchain checks pass.
Full shared-suite receiving remains incomplete for missing/noninstalled siblings;
this does not invalidate the declared Sabueso scope or certify the whole suite.

The review reproduced **eight failures** locally in 1.98 s: seven older no-row
filter expectations contradicted the explicit current #191 refusal contract, and
one experimental-layout refusal reached display validation before reporting its
unsupported format. The correction retains explicit no-row refusal and adds
logical-format admission after wrapper decoding/resource checks, before display
inspection. The old eight cases and five new malformed/unknown-format controls
pass. Frozen verifiers, scientific rules, original source inputs and schema stay
unchanged. The [review receipt](evidence/destination_review_20261106.json)
preserves the failures; the
[new checkpoint receipt](evidence/destination_checkpoint_20261106.json) owns the
subsequent result.

The complete public scope has **7,723 passed and 10 expected local-input skips**.
The local-original increment has **1,553 passed**, including those ten cases;
exact node accounting establishes **9,276 distinct passed** for the composed
local scope. This is not two independent full-suite executions. All 26 online
cases remain deselected, and nested copied-consumer cases are not added again.
The public parallel phase reports 13 warnings from intentional acquisition
failure/truncation controls; the other phases report none. All phases stay within
their declared resource limits with zero owned swap. B3's actual MolSysMT journey
passes all 28 cases, including positive, uncertain and incompatible contexts;
independent scientist/researcher acceptance remains open.

The workstation exposes 20 physical cores and 60.516 GiB RAM, without an observed
cgroup CPU/RAM quota. Eight-worker calibration passes the same 95 chemical cases
in 23.57 s at about 1.013 GiB peak owned-tree RSS and zero owned swap. The earlier
serial observation is 60.42 s; this warm, nonrandomized comparison does not
qualify every workload. Use the [current profiles](TESTS.md#current-workstation-profile).

## Historical restart instructions (2026-11-06)

1. Preserve the complete shared saved-reader checkpoint, its exact source map,
   original controls and failed/stopped attempts. Proceed to the molecule-to-target
   activity-context adapter using the already prepared public cohort and existing
   native readers. Qualify and commit its clean LIVE producer before capturing
   the original for its next independent saved reader.
2. Keep hosted CI/governance deferred to the agreed batched checkpoint, owned by
   #148/#112. Verify that checkpoint's exact SHA through the receptor. Earlier
   passing receipts or queued jobs cannot qualify a newer source or installed
   artifact. No new remote run has been dispatched for this increment.
3. Continue B4's molecule-target/context work and B5's remaining molecule,
   clinical and disease profiles, alongside B3's remaining structural transitions
   and B6 in the [current plan](CONTINUATION_PLAN_20261104.md#destination-review-and-next-actions).
   Broad inventory and independent scientist/researcher/consumer gates remain
   required. B2 review is explicitly deferred; B8 publication remains paused.

Two native observations are prepared for the next increment: [order-dependent
ligand flags](pending_bugs/ligand_investigation_flag_ordering.md) (#25/#23) and
[zero/null clinical phase ordering](pending_bugs/clinical_phase_zero_ordering.md)
(#81). Both have synthetic reproductions; public prevalence and journey impact
are unmeasured. Their internal handoffs leave the current source unchanged and
do not adopt a new scientific policy.

### Windows test-fixture follow-up — 2026-11-06

CI `42304034292` at `7ec81ce` reveals three chemical original-reader cases that
write unescaped Unicode through the Windows CP1252 default; the copied-payload
outer case consequently fails too. The runtime reader already uses UTF-8.
Explicit UTF-8 on two test writes and one test read preserves the original
capsule bytes, values and all scientific assertions. A bounded CP1252 pathlib
reproduction fails the same three cases before the correction; all **27 owning
cases pass** afterwards, and the **one isolated copied gate passes** with its
nested 27 cases. Nested counts are not added to distinct totals. Ruff passes.
The [follow-up receipt](evidence/windows_chemical_fixture_recovery_20261106.json)
records this narrower scope, not a new complete-suite run or Windows OS emulation.
The library source remains byte-identical to the 9,276-case baseline; a new
exact-source hosted checkpoint is still required. The corrected `896eaf8` source's
actual [Windows 3.14 job](https://github.com/uibcdf/sabueso/actions/runs/42311030582/job/128212230174)
now passes 7,702 cases, with 31 declared skips, 26 online deselections and nine
reported warnings. Its full job log and six capture members have verified byte
counts/hashes; other matrix jobs remain pending. This qualifies that lane only,
not a new source or the entire workflow.

### Live activity journey — 2026-11-06

The [B4 live adapter](pending_proposals/card_bioactivity_exploration.md) shares
captured molecule, group and original source-record results between human and
compact-agent access, including assay/citation/source and full publication
context. The [local receipt](evidence/bioactivity_live_checkpoint_20261106.json)
binds **1,023 distinct passed** selected cases, without warnings or skips, from
one eight-worker cohort and four separate historical-module gates. The copied
public payload also passes its owning **40 cases** outside the checkout; these
repeat cases and are not added to the distinct total or promoted to installed
artifact acceptance. A first grouped historical run reached its declared 600 s
ceiling and is retained as incomplete, separate from the complete partition.

Intermediate commits use `[skip ci]` as the maintainer requested. #148/#112 own
the deferred hosted scope and recovery checkpoint after original saved reading.
The clean live producer `2eb6114` and its genuine SDK200 pre-reader capture are
retained unchanged. The subsequent independently frozen original reader is
implemented as semantic format @17 and separate shared representation @18;
selected local receiving is complete. The measured complete public session has 709,616,078
logical bytes and needs an explicit 1 GiB allowance; default refusal remains.
Broader B4 and scientific/researcher acceptance remain open.

The [original-reader receipt](evidence/bioactivity_saved_checkpoint_20261106.json)
records **1,109 distinct passed**: 881 affected parallel cases, 198 separate
historical cases, 29 saved-activity cases and one copied outer case. The nested
29 and copied LIVE40 are repeated receiving, not extra distinct coverage. All
selected tests report zero warnings/skips and every owned process tree reports
zero swap. The 29-case gate takes 841.07 s with about 2.75 GiB peak RSS; copied
receiving takes 840.71 s with about 2.78 GiB. The earlier strict 69-case combined
selection also passes in 877.79 s under its original 900 s / 240 s child controls.
The longer new elapsed allowances provide margin for this measured workload;
data and process-tree RSS budgets stay fixed. This is a composed affected
checkpoint, separate from the earlier full repository baseline and from remote,
installed-artifact or independent human/scientific qualification.

## Open work and boundaries

| Block | Current position / next obligation |
| --- | --- |
| B0/B1 | Preview and conservative activity corrections are in technically qualified earlier checkpoints, including accumulated `c5b8af1`; independent scientific/consumer acceptance remains separate |
| B2 | Target scope @2 is the default since 2026-12-11. Measurement correspondence @2 remains opt-in pending [summary review](pending_proposals/measurement_correspondence_review_20261104.md#review-record). |
| B3 | The accepted [bounded positive/uncertain MolSysMT gate](pending_proposals/structural_journey_acceptance_20261104.md#accepted-assembly-scope--2026-11-06) passes all 28 destination cases. Remaining structural transitions and independent scientific/researcher/workload acceptance stay open |
| B4 | The [activity journey](pending_proposals/card_bioactivity_exploration.md) connects molecules, native groups, original records, assay/citation/support and full publication context. Shared literature and independent saved reading pass the full local 9,466-case composition and copied receiving. Continue molecule-target/context and broader profiles, then independent human/scientific acceptance |
| B5 | Continue from the local chemical checkpoint to independent acceptance and the remaining molecule, clinical and disease profiles, positive/uncertain public tasks and human/agent/saved parity. Review the reproduced [zero/null phase ordering handoff](pending_bugs/clinical_phase_zero_ordering.md) in that clinical increment |
| B6 | Rich variant/isoform/tissue/comparative and association profiles remain required with exact supplied identity/axis/source context |
| B7 | Scientist, uncoached researcher, agent, workload, private-pilot and actual-consumer acceptance remain open; passing tests alone cannot establish the wow experience |
| B8 | Consolidation/publication stays paused until accepted scope, preceding gates and maintainer resumption; the release is not authorized by migration |

## Inputs, environment and retained resources

The [historical handoff manifest](evidence/workstation_handoff_20261106.json)
records the transferred source, original controls, protected input hashes and
participating checkout identities. Its documentation hashes describe the original
snapshot; later guide edits do not authorize regenerating that proof.
The fixture inventory currently declares 81 repository inputs and 37 local-only
originals; the originals are private transfer material under their existing terms.
Keep private pilots and external-report drafts within their disclosure authority.

All Sabueso/participating installed workspace packages use local editable sources
in compatible Python 3.14 development. Installed-artifact qualification is separate.
Current destination/cleanup evidence is retained under
`recovered_work/destination_receiving_20261106/`; this review's probes and logs are
under `recovered_work/devguide_review_20261106/`. Corrected complete receiving is
under `recovered_work/checkpoint_recovery_20261106/`, owned by #112/#148/#191
with a retention note. Historical paths/session IDs are not current jobs. Clean only
owned disposable output after actual jobs terminate.

## History and evidence

The [full preceding checkpoint](archive/CHECKPOINT_before_onboarding_20261106.md)
preserves every former receipt and dated pending/source statement. The
[2026-11-04 audit](GLOBAL_AUDIT_20261104.md) remains a dated review; the continuation
plan owns follow-through. Feature contracts/receipts and [DECISIONS](DECISIONS.md)
explain individual changes. Earlier qualified sources such as `c5b8af1` and
`913aad1` keep their exact evidence; qualification never transfers automatically
to the current working candidate.
