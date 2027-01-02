# Sabueso — Developer Guide

**Start at [Resume here](CHECKPOINT.md#resume-here).** The January 2
handoff gives the implementation revision, a reproducible offline check,
the [shared inputs](#shared-development-data) and the
[next development tasks](CONTINUATION_PLAN_20261104.md#current-priorities).
Use the [source and navigation results](CHECKPOINT.md#captured-navigation-and-source-scope-2027-01-02)
for the latest technical checks.

[Issue tracking](ISSUE_TRACKING.md) records the internal tracker,
GitHub issue mappings and recovery status.
The [January 1 audit](GLOBAL_AUDIT_20270101.md) compares the independent
review inputs with a fresh Deck and records the producer mismatch in 1TCD.
The [follow-up](CHECKPOINT.md#reopen-the-original-tim-inputs-2027-01-01)
checks the original Deck, the Python routes and repeated reading costs.

The [December 28 API review](GLOBAL_AUDIT_20261228.md) covers property
discovery, compact protein tables and the checks for retained observations.
The [small-molecule review](pending_proposals/compound_properties.md)
compares measured and calculated properties. Three of six reviewed sources
now supply [pKa means and limits](SOURCE_ACCESS.md#sampl7-pka),
[buffer stability](SOURCE_ACCESS.md#chemical-stability-in-buffer),
[microsomal clearance by species](SOURCE_ACCESS.md#liver-microsomal-clearance),
[intrinsic estimates and kinetic limits](SOURCE_ACCESS.md#solubility-tables)
or [partition, distribution and pKa data](SOURCE_ACCESS.md#experimental-octanolwater-readings).
The [transport and free fraction checks](SOURCE_ACCESS.md#transport-and-free-fractions)
complete this set. [Three candidates](pending_proposals/compound_properties.md#additional-source-decisions)
remain deferred. The [TcTIM coverage audit](GLOBAL_AUDIT_20261229.md)
counts supported identities, affinities, sites and descriptors and
checks the [compound readers](SOURCE_ACCESS.md#compound-observations).
The [PDB inventory](GLOBAL_AUDIT_20261229.md#all-seven-pdb-entries)
accounts for every P52270 entry and its nonpolymer scope.
The [assay comparison](GLOBAL_AUDIT_20261229.md#which-form-was-tested)
checks cross-source chemical keys, article IDs and structured times.
The [human transthyretin comparison](TTR_LIGANDS_20261229.md) follows
tafamidis from the reported Kd values to individual ligand copies.
The [December 11 audit](GLOBAL_AUDIT_20261211.md) records the earlier baseline.

Work on Forgejo `main` in `MolI_dev@3.14`. Start with the
[current checkpoint](CHECKPOINT.md), [next steps](CONTINUATION_PLAN_20261104.md#current-priorities)
and [review of open work](ISSUE_TRACKING.md#development-review).
The [pause/restart handoff](PAUSE_HANDOFF_20261120.md) and
[Forgejo workspace handoff](FORGEJO_HANDOFF_20261119.md) record recovered commits,
local resources and the old checkout's retirement. GitHub access and
publication remain paused.

Sabueso is MOLI's molecular Knowledge component. It builds traceable Cards and
Decks from what scientific sources state and lets researchers and agents explore
that knowledge. **Sabueso knows; it does not discover.** Source assertions,
scientific interpretation, runtime provenance and project Evidence stay distinct.

## Where to start

If you are joining the project, read [ONBOARDING](ONBOARDING.md). It explains the
purpose, architecture, development history, working practices and a first offline
task. On a fresh checkout, start from Forgejo `main` and use the
[shared development data](#shared-development-data) for external inputs and
validation receipts. The [November workstation handoff](WORKSTATION_HANDOFF_20261106.md)
records the earlier recovery procedure.

| Your question | Authoritative starting point |
| --- | --- |
| What does Sabueso do, and why? | [VISION](VISION.md), [ARCHITECTURE](ARCHITECTURE.md), [DATA_FLOW](DATA_FLOW.md), [GLOSSARY](GLOSSARY.md) |
| What is published, what is local, and what is next? | [CHECKPOINT](CHECKPOINT.md) |
| In what order do we work? | [Current priorities](CONTINUATION_PLAN_20261104.md#current-priorities) and the [integrated B0–B8 plan](CONTINUATION_PLAN_20261104.md#execution-order) |
| What must the complete Card experience deliver? | [Broad exploration inventory](pending_proposals/card_exploration_completion_0150.md) and [observable wow criteria](CONTINUATION_PLAN_20261104.md#required-wow-experience-in-0150) |
| How can an independent researcher review it? | [Participant invitation and tasks](../docs/content/user/researcher_review.md), [blank worksheet](../docs/_static/researcher_review_worksheet.txt) and [maintainer preparation](pending_proposals/researcher_acceptance_0150.md); the maintainer defers this trial until after 0.15.0, with no independent acceptance claimed |
| What are the long-term goals and dependencies? | [Accepted six-stage program](ROADMAP.md#accepted-long-term-execution-stages) and [its execution](CONTINUATION_PLAN_20261104.md#accepted-six-stage-program) |
| Which Explorer workflows have been received? | [0.16.0 source milestone](CHECKPOINT.md#0160-forgejo-source-milestone), [0.17.0 source milestone](CHECKPOINT.md#continue-from-the-0170-forgejo-source-milestone) and [remaining researcher tasks](https://git.uibcdf.org/MolI/sabueso/issues/153) |
| Where are the original Explorer requirements? | [Interactive Card/Deck design](pending_proposals/interactive_exploration_0160.md), [implementation plan](pending_proposals/interactive_implementation_0160.md) and [twenty-journey inventory](pending_proposals/functional_inventory_review_0160.md) |
| What decisions explain the design? | [DECISIONS](DECISIONS.md), the owning issue and its feature analysis; use the [onboarding history map](ONBOARDING.md#how-the-project-reached-this-point) rather than reading the full log sequentially |
| How do I change and verify something? | [Root instructions](../AGENTS.md), [API conventions](API_CONVENTIONS.md), [TESTS](TESTS.md) |
| How do I resume on another machine without losing work? | [Current checkpoint](CHECKPOINT.md) and [shared development data](#shared-development-data) |

## Shared development data

Develop code, documentation and tracked fixtures in the checkout for `main`
or a temporary Forgejo branch. Put the reusable test inputs, benchmark data
and validation artifacts kept outside Git in the team's shared data tree.

Use the active MolI site profile to locate Sabueso's off-Git development data.
On Ixtlilton the directory is `/fast_data_2/MolI/sabueso/local_data`.
The `/storage/ssd-work/MolI` mount reaches the same data. Access is shared
through `moli-users`. Use setgid directories and `umask 0007` when depositing
files for the team. [MolI site profile](https://git.uibcdf.org/MolI/MolI-git/src/branch/main/devguide/entornos/uibcdf/README.md#datos-de-desarrollo-compartidos) ·
[Infrastructure #2](https://git.uibcdf.org/MolI/MolI-Infraestructura/issues/2)

Use the shared path directly. The [development tools](../devtools/verify_shared_data.py)
and the Python examples accept `SABUESO_DATA_ROOT` as the full path to
Sabueso's data directory. An existing checkout-local data directory
remains a fallback for earlier installations. With neither override,
the tools use Ixtlilton's path. A new checkout needs no local link.
The `--data-root` argument takes precedence where available.

```bash
export SABUESO_DATA_ROOT=/fast_data_2/MolI/sabueso/local_data
python devtools/verify_shared_data.py
```

Pass saved workspaces to Explorer with `--reading`, Deck files with
`--deck`, and the 1BRS `sabueso-link.json` with
`--linked-sketcher-handoff`. The H5BDM receiving revision in Sabueso #154
uses `--experimental-model` for the reconstructed 3PTB archive.

Each row gives a versioned path relative to Sabueso's shared data directory,
the size of its payload files in bytes, and the SHA-256 of its `SHA256SUMS`
file. The listed digests pin the contents used for those checkpoints.

| Shared bundle path | Contents and owner | Bytes | `SHA256SUMS` SHA-256 |
| --- | --- | ---: | --- |
| `sources/ttr-3tct-2027-01-02` | [3TCT entry and PDBML header](TTR_LIGANDS_20261229.md#compare-the-deposited-protein-with-the-assay-sequence). Sabueso [#23](https://git.uibcdf.org/MolI/sabueso/issues/23). Review on entry revision, source terms or comparison rule changes. | 62,223 | `52188d48f24a6018615701065422fd43ee2c952fdb6539aab67de227fcdb247c` |
| `sources/tctim-assays-2026-12-31` | [Selective ChEMBL and PubChem requests](../examples/user_journeys/selected_assays.py) and reverse lookup. Sabueso [#19](https://git.uibcdf.org/MolI/sabueso/issues/19) and [#23](https://git.uibcdf.org/MolI/sabueso/issues/23). Review on source projection, terms or release changes. | 58,517 | `b546ebd9f04cf598af92ac6bc1ce5d388ac67a935204d922aa65126ca06f4ffd` |
| `sources/bindingdb-egfr-2026-12-31` | [EGFR and TcTIM](BINDINGDB_EGFR_20261231.md), three original responses, BindingDB 202612 index, release manifest and source notice. Sabueso [#19](https://git.uibcdf.org/MolI/sabueso/issues/19) and [#21](https://git.uibcdf.org/MolI/sabueso/issues/21). Review when replacing the mirror or provider projection. | 706,328,315 | `ce7befd83adfe44f976da74967d2ad5fc2bc2bf206224a80bc71ac6185d36267` |
| `sources/protcid-tim-2026-12-31` | Internal [TIM chain clusters](pending_proposals/protcid.md#tim-chain-cluster-replay) and access note. Sabueso [#10](https://git.uibcdf.org/MolI/sabueso/issues/10). Review on clarification of data terms or a change to the group. | 19,792 | `f0a49a9388fe0ac1d27fcf9e6fb8b34ed8a3714e44f6bd448011301c199f6b58` |
| `validation/python-review-2026-12-30` | [Python review](pending_proposals/python_researcher_review.md), public participant inputs from `0f5f743a`, loader, task sheet and manifest. Sabueso maintainers under [#23](https://git.uibcdf.org/MolI/sabueso/issues/23). Recheck before the session or after changes to the input APIs. | 5,906,555 | `5e49ebade47b3a9553a0c894eb6961743002f4b6cd1dfb69610a7df2daebb545` |
| `sources/ttr-ligands-2026-12-29` | Human transthyretin [ligand comparison](TTR_LIGANDS_20261229.md), 478 original responses, licence and replay notes. [Sabueso #23](https://git.uibcdf.org/MolI/sabueso/issues/23) | 1,718,802 | `b60734022a66e1968677068625b0381a18bafdb40b18aa5bb015e80b802d5a90` |
| `validation/explorer-view-2026-12-24` | [Explorer with View](CHECKPOINT.md#molecular-view-in-explorer), Qt receipts for both original 3PTB files, 1TCD and invalid gzip. [Sabueso #154](https://git.uibcdf.org/MolI/sabueso/issues/154). | 69,773 | `1cb7edc07f6b84bf03c8e870015499ac902585fb0ad69278a78c97ac4941218d` |
| `validation/q-biolip-2026-12-14` | [Q-BioLiP](CHECKPOINT.md#tctim-ligands-and-activity), ten public search pairs, checks and offline report. Sabueso [#10](https://git.uibcdf.org/MolI/sabueso/issues/10) and [#23](https://git.uibcdf.org/MolI/sabueso/issues/23). | 285,246 | `fc36afc60378fadcbc032fdfa99ebfc3bbe097af30f60c5e908b9b3ad29954e4` |
| `validation/road-1sux-2026-12-14` | [ROAD, PDBe and Q-BioLiP comparison](CHECKPOINT.md#tctim-ligands-and-activity), original responses and offline check. Sabueso [#10](https://git.uibcdf.org/MolI/sabueso/issues/10). | 2,407,690 | `a295520ad42541fd998b82b0d404169d9759e933f9dff24fff5e1c758ee3d487` |
| `validation/tctim-brenda-2026-12-14` | [TcTIM modulator controls](CHECKPOINT.md#tctim-ligands-and-activity), BRENDA table, HTML and UniProt/BRENDA replay. Sabueso [#10](https://git.uibcdf.org/MolI/sabueso/issues/10). | 222,946 | `fed3ec3e277e5c9460c3e8006cefe20bd6601a2836bbd2ca2dbbd256c6fe2ded` |
| `sources/wormbase-parasite-wbps19-2026-12-14` | Internal WBPS19 BioMart and four project archives for the [family replay](CHECKPOINT.md#wormbase-parasite-translations). Sabueso [#179](https://git.uibcdf.org/MolI/sabueso/issues/179). | 12,720,558 | `982f0875ad198f1d9030358ec73f18db2a1ec6cc8fa1282a332e061dfdbd9107` |
| `sources/ppi3d-1tcd-2026-12-15` | [PPI3D numbering control](pending_proposals/protcid.md#ppi3d-numbering-control), three public originals and offline result. Sabueso [#10](https://git.uibcdf.org/MolI/sabueso/issues/10). Recheck on provider clarification or before adoption. | 370,029 | `ae3300f6dbc2c860d9ff89d8e7ac021e5b6c33eaf3c0dc1241ed1539cb1de53d` |
| `sources/eppic-sequences-1tcd-2026-12-14` | Precomputed EPPIC 1TCD chain clusters and residue numbering for the [canonical comparison](CHECKPOINT.md#residue-correspondence-and-active-sites). Sabueso [#10](https://git.uibcdf.org/MolI/sabueso/issues/10). | 42,509 | `c89a75bf43ec382972f584bf401eff862e061d0032e4709e255063ca5427aa5d` |
| `sources/eppic-1tcd-2026-12-14` | Four public EPPIC REST v3 response bodies for the [1TCD comparison](CHECKPOINT.md#eppic-and-pdbepisa-on-1tcd), plus a local access note. Sabueso [#10](https://git.uibcdf.org/MolI/sabueso/issues/10). | 138,554 | `5f0c616ef9ed754cb3a1acfe48eaa1b3174cf6219f99984054f1e42249c1ebef` |
| `validation/prediction-confidence-164-20261211` | Original AF-P52270-F1 v6 ModelCIF, PAE and prediction API response from EMBL-EBI. [Sabueso #164](https://git.uibcdf.org/MolI/sabueso/issues/164) | 364,570 | `7257cdb2c0af7b33b8ac018ba23f39d0675ca5631c481c35e31ba51bedbb45d6` |
| `explorer/visual-receiving-2026-12-01` | Public BTS, PGA/SO4 and 1BRS inputs, 1TCD and pinned Sketcher/Viewer handoffs. The received native-controls site is under `inputs/linked-1brs-native-controls-v1/site`. [Sabueso #124](https://git.uibcdf.org/MolI/sabueso/issues/124) · [#149](https://git.uibcdf.org/MolI/sabueso/issues/149) | 50,688,415 | `c498eceb8e4cce44e277e873a258e7df0124f646619eac79071580623ed02290` |
| `explorer/sketcher-receiving-0.16.0` | Repeated BTS Deck used in the Sketcher receiving checks. [Sabueso #149](https://git.uibcdf.org/MolI/sabueso/issues/149) | 22,806 | `f249e95ecc893fc619683e4bb2a440856c79e743d2130baeb20757d927a19b9f` |
| `explorer/researcher-workflows-0.17.0` | Verified BTS source and TcTIM/HsTIM comparison workspaces with their Qt receipts. [Sabueso 0.17.0](https://git.uibcdf.org/MolI/sabueso/src/tag/0.17.0) · [#153](https://git.uibcdf.org/MolI/sabueso/issues/153) | 4,755,761 | `877a0fcec771df34bc3913982022a3017a99ea377002508203bd05984e19aaf5` |
| `explorer/linked-1brs-reopen-2026-12-05` | Qt complete and prepared receipts for saving with an active 1BRS selection and reopening with exact source binding and a fresh preview. [Sabueso #149](https://git.uibcdf.org/MolI/sabueso/issues/149) · [PR #150](https://git.uibcdf.org/MolI/sabueso/pulls/150) | 5,235 | `71a4c9cd597c67ff45ea6302348c30da9200bf27765f5c9ce936cd524d0a82a3` |
| `bindingmt/h5bdm-receiving-2026-12-04` | Reconstructed 3PTB inputs and controls, plus Sabueso's Qt and native receipts for the exact 3PTB and 181L archives. BindingMT owns those original archives. [Sabueso #154](https://git.uibcdf.org/MolI/sabueso/issues/154) | 27,107,659 | `3d60e7e2fde46eff9b4faca081ae5568e1c103502c2e488ae0e385bfeaa2a9f5` |
| `bindingmt/h5bdm-viewer-390-2026-12-05` | Qt receipts and screenshots for the corrected Docking Explorer on both original 3PTB files and the four named 181L entries. Includes exact input digests and ordered maps. [Sabueso #154](https://git.uibcdf.org/MolI/sabueso/issues/154) · [MolSysViewer #390](https://git.uibcdf.org/MolI/molsysviewer/issues/390) | 2,897,725 | `98f086e4b3729f18196f20e7fda9e37fdb2ddda2d72182929d6e3af2791a39e2` |
| `bindingmt/h5bdm-viewer-390-controller-2026-12-05` | Qt controller and reconstruction recipe for the fixed Viewer profile. [Sabueso #154](https://git.uibcdf.org/MolI/sabueso/issues/154) | 26,910 | `34b940b61877b6c4566dd2d4abc3cdf9f77dc6ea5983128da28befaa1706aebb` |
| `bindingmt/h5bdm-native-controls-2026-12-05` | Native archive receiving scripts and selected historical receipts from the removed clone-local build tree. [Sabueso #155](https://git.uibcdf.org/MolI/sabueso/issues/155) | 42,946 | `d8089444b034308a98d6e5a4a1919464e06110ea3a09ade4ab820a13200ec0ec` |
| `sources/openplbind-v2-assessment-2026-12-05` | Three-case source comparison with exact acquisition URLs, SHA-256 fingerprints and recorded outcomes. [Assessment](pending_proposals/openplbind_source_assessment.md) · [Sabueso #151](https://git.uibcdf.org/MolI/sabueso/issues/151) | 27,515 | `fe81f8d4de1c67e0ef6ae8e56fefdee06134defa425aac5c0f5abc242fff575a` |
| `validation/0.16.0-linux-2026-12-02` | Linux source-tag qualification, Receptor streams and selectors, workspace recovery receipts, and the internal diagnostic wheel and preliminary Linux Conda artifact. [Sabueso #124](https://git.uibcdf.org/MolI/sabueso/issues/124) | 87,225,690 | `61e826c66aa7871fa12870ac8e9b982d0da608e95910046b1031b6ccc4b08df7` |
| `validation/0.17.0-linux-2026-12-04` | Linux source-tag qualification with exact-source Receptor streams, selectors, and Qt publication, reference and announcement receipts. [Sabueso #153](https://git.uibcdf.org/MolI/sabueso/issues/153) | 17,770,932 | `512b3371cddaa4cb22dc71a54a661979c177ad723a74ed6e9484920574363aac` |
| `validation/closeout-2027-01-02` | December Explorer receipts, preserved workspaces, earlier assay variant and migration records. Sabueso [#155](https://git.uibcdf.org/MolI/sabueso/issues/155). Review when replacing the Explorer controls or reconciling the source milestones. | 68,785,852 | `13bccc2b6c978a3cbdd78e82017f81167add6adfccf3e2eaf2235eaa88d49cc5` |
| `validation/pdb-entity-deck-2026-12-06` | Stopped PDB entity Deck run, 57 original files, link inventory and scope note. Sabueso [#155](https://git.uibcdf.org/MolI/sabueso/issues/155) and [#156](https://git.uibcdf.org/MolI/sabueso/issues/156). Review before candidate qualification. | 79,856,309 | `c0d61ce9ed53b48327baf1d1c326d07f2d9241e0e6f976d070dfe9ebb03d2fea` |

The [January 2 closeout](CHECKPOINT.md#shared-data-at-the-pause) consolidates
the remaining local validation material. The bundle's `references.tsv`
locates already shared copies and links. For the historic assay variant,
run `git bundle verify "$SABUESO_DATA_ROOT/validation/closeout-2027-01-02/history/assay.bundle"`
from a checkout containing `4043ff26`. Use the tagged source for a new
working tree. Historical scripts may contain paths from the original host.

Use `python devtools/verify_shared_data.py` to verify all listed manifests,
files and payload byte counts. Pass `--data-root` for a different site path.
The file sizes exclude the manifest itself.

Verify the pinned manifest and its files before a receiving run. For example,
from the checkout, verify the 0.17.0 workspaces as follows.

```bash
(
  set -eu
  bundle="$SABUESO_DATA_ROOT/explorer/researcher-workflows-0.17.0"
  manifest=877a0fcec771df34bc3913982022a3017a99ea377002508203bd05984e19aaf5
  printf '%s  %s\n' "$manifest" "$bundle/SHA256SUMS" | sha256sum --check
  cd "$bundle"
  sha256sum --check SHA256SUMS
)
```

Keep deposited revisions immutable. Record the source revision, provenance,
usage terms, checksum and owning issue with each new bundle. Review old
bundles with their owner when a new provider delivery supersedes them. Use
the owning component's shared copy for provider inputs. Put writable test
outputs and regenerable caches in an ignored local path or owned scratch
when they only serve the current work. At closeout, place reusable receipts
and outputs in the shared data tree and remove owned temporary copies once
they are no longer useful. Frozen fixtures in `temp_data/` and
`tests/core/data/` follow the [fixture delivery policy](sources/FIXTURE_DELIVERY.md).
Keep confidential pilot data with the authorized project. [MolI #73](https://git.uibcdf.org/MolI/MolI/issues/73)

## Current development boundary

Routine development uses `MolI_dev@3.14`, with editable Sabueso and participating
components under `repos@MolI`. Use the [shared inputs](#shared-development-data)
and local Linux checks. The [fixed-cohort Explorer workspace](pending_proposals/interactive_development_workspace_0160.md)
documents an earlier environment. The [current checkpoint](CHECKPOINT.md)
distinguishes the Forgejo tags from subsequent development and public packages.

## Historical implementation notes

The following November notes describe each workflow at its original checkpoint.
Use the [development review](ISSUE_TRACKING.md#development-review) when deciding
whether to resume a task.

The [normal-close increment](pending_proposals/interactive_workspace_close_0160.md)
now adds complete-workspace save status, save/discard/cancel, failed-save retention
and explicit pending-query exclusion. The
[reference reading](pending_proposals/interactive_reference_reading_0160.md)
adds a temporary independent panel for source inspection and exact Deck return.
Crash recovery and researcher review are open.

The [written functional closeout plan](pending_proposals/functional_closeout_0150.md)
has reached its implementation decision. The
[21-row reconciliation](pending_proposals/functional_inventory_review_0150.md)
identifies actual routes, owning tests and remaining limits; its selected 821-case
technical receipt and explicit #192 deferral are recorded in CHECKPOINT.
The maintainer has [accepted the functional milestone](evidence/functional_milestone_acceptance_20261112.json).
That implementation review is closed; the tag/delivery decision and independent
acceptance states remain separate, and authorized independent development can continue.

The maintainer now accepts [interactive Card and Deck exploration](pending_proposals/interactive_exploration_0160.md)
as the 0.16.0 product objective, advancing a bounded part of long-term stage 6.
After the MolSysViewer review and actual host comparison, the maintainer selects
PySide6 + QWebEngine, a portable web workspace and a separate Python backend.
Continue the real explorer implementation while qualifying provider embedding,
native delivery and exact dependencies. The complete release contract remains
open; the accepted 0.15.0 scope and other roadmap goals persist.

The first optional Qt Card application now delivers local topic/search/source/
Back/save/reopen navigation and movable reading panels. The
[navigation increment](pending_proposals/interactive_reading_navigation_0160.md)
adds compact/full headings and keyboard access to all older backend-retained
trail points, preserving exact source/native return. The
[position increment](pending_proposals/interactive_reading_position_0160.md)
adds fresh-reading heading focus, exact parent scroll/control return and protection
of focus moved by the user during a pending action, with separate page/Deck occurrence
keys. These positions are transient and never change original readings. The
[functional inventory](pending_proposals/functional_inventory_review_0160.md)
starts partial S6.3; the current ledger is 20 done, 11 partial and 2 todo.
The native Deck contract
and Qt Deck workspace add repeated occurrences, complete metadata and exact return. Its
[implementation checkpoint](pending_proposals/interactive_implementation_0160.md)
records actual checkout/installed-wheel receiving. Explicit four-kind source
entry and exact query return now pass with public frozen clients. An opt-in
live model panel now passes actual Qt receiving, with explicitly unestablished
Card correspondence. Presentation layouts now save/restore independently of Knowledge and the model,
including explicit unavailable-context fallback. Supplied Deck members now share
one validated Card context pool, enabling source-declared related-Card navigation
and exact entry/Deck return without choosing an identity or revision. Independent original Deck readings now retain full metadata, occurrences, selection and Deck Back/page state through unchanged Card bundles. Supported mapped molecular
integration, scene recovery and broader lifecycle receiving, chemical depiction and acceptance work remain.
The [rich workspace increment](pending_proposals/interactive_workspace_persistence_0160.md)
now adds readable native values/units, sequence strips/relationship graphs,
nonblocking source queries and original whole query/Card/Deck history saving.
Its public protein/BTS/activity/assay/publication journey has actual Qt receiving;
[guarded native composition](pending_proposals/interactive_workspace_cost_0160.md)
now removes intermediate files and repeated nested admission while preserving
mandatory complete-envelope verification before atomic publication. The matched
public save takes 38.6% less time, with exact native-content/Back, historical and
installed Qt receiving; no workload budget or whole-version acceptance is implied;
[source-candidate follow-up](pending_proposals/interactive_source_candidates_0160.md)
now preserves ambiguity and original source context through explicit record
queries and saving, with usable reading space while queries run;
[explicit protein source scope](pending_proposals/interactive_source_enrichment_0160.md)
adds InterPro sites or AlphaFold prediction records as new captures, with observed
access outcomes and exact original return;
[referenced-record queries](pending_proposals/interactive_record_queries_0160.md)
add fresh explicit cross-entity acquisition, MONDO obsolete choices and exact
original/Deck return; S4.1/S4.2 close at their bounded entry/protein presentation
scopes, while [Viewer receiving requirements](pending_proposals/interactive_viewer_receiving_0160.md)
concretize the remaining molecular dependency;
[retained disease associations](pending_proposals/interactive_disease_associations_0160.md)
add original scope/support, public protein/indication and native target/drug Deck
journeys with exact return, and compact Deck labels with full pins. S4.4 closes
at bounded retained-presentation scope, with a separately labelled fictitious
phenotype control and unvisited original topics still `not_saved`;
[owned molecular runtime close/reopen](pending_proposals/interactive_model_lifetime_0160.md)
adds fresh views from the same initial copy, fixed-origin failure/retry and an
independently surviving real Qt window. General provider pending/background and
mapped model contracts remain open. The later
[eight-cycle resource observations](pending_proposals/interactive_model_lifetime_0160.md#extended-bounded-observations-2026-11-15)
add two public installed profiles, one-minute idle windows, per-cycle RSS/CPU and
bounded/early-failure receiving logs. Retained RSS is recorded without a leak or
general scaling verdict. The subsequent
[longer-session and larger-input receiving](pending_proposals/interactive_model_scale_0160.md)
passes twelve 1TCD cycles with process-memory observations. The original larger
mmCIF cohort fails under MolSysMT #763, retaining useful Knowledge/source access;
the later [isolated correction receiving](pending_proposals/interactive_model_scale_0160.md#received-provider-correction-2026-11-16-utc)
now draws unchanged 3WU2/5XNL with 38 installed Qt checks each, plus 106 focused
and eight original provider cases. Shared-prefix adoption, mapped identity and
broader scaling remain separate. [Viewer #387](https://github.com/uibcdf/molsysviewer/issues/387)
records the source-bound chemical 2D need; the later [MolSysSketcher consumer handoff](pending_proposals/interactive_2d_component_0160.md)
now records the separate development team and owned-scene design under
[MolSysSuite #199](https://github.com/uibcdf/molsyssuite/issues/199),
with provider-owned science separate from both molecular and interaction views.
Sabueso continues independent workspace/navigation work while the supported 2D
surface is developed; no renderer is duplicated or dependency adopted here;
the [first Sketcher Qt probe](pending_proposals/interactive_2d_component_0160.md#first-actual-qt-molecular-surface-receiving)
now receives the experimental packed molecular surface with 27 checks over twelve
frozen real-provider preparations. [Sketcher Forgejo #4](https://git.uibcdf.org/MolI/molsyssketcher/issues/4)
tracks readiness for the source-linked ligand view. Actual source-Card integration and supported
delivery remain open;
[human review materials](pending_proposals/interactive_researcher_review_0160.md)
are prepared, with actual acceptance still open. This is development implementation,
not a public GUI installation or platform-support claim.

The [current overview orientation](pending_proposals/card_orientation.md) exposes
curated original protein/molecule/disease fields, source versions and exact
value/support locations through `overview().orientation`. Null, empty, missing
and malformed scope remain distinct. It changes presentation only; CHECKPOINT
owns qualification and independent acceptance remains separate.

The [chemical-context presentation](pending_proposals/card_chemical_context_reading.md)
retains source representations, native parent/formal-charge declarations and
selected property records with units and field-scoped method/determination
metadata. Missing scientific meaning remains explicit; CHECKPOINT owns current
qualification.

The [historical presentation contract](pending_proposals/card_orientation.md#historical-presentation-and-resaving)
keeps original default text/HTML stable through resaving. New sessions record
orientation, chemical-preview and molecule saving-guidance policies separately
from scientific results; explicit current detached readings remain available on
old captures. The [context navigation correction](pending_bugs/molecule_activity_context_display.md)
also preserves exact visited molecule source routes through display and resaving.

In November the latest published package was **0.14.0**. Work targeted **0.15.0**, including the
entire agreed human/agent Card exploration design. The maintainer explicitly
defers the independent researcher trial until after 0.15.0; it no longer blocks
this version and remains `not_reviewed`. The [bounded decision](pending_proposals/researcher_acceptance_0150.md#post-0150-scheduling-decision--2026-11-12)
preserves its post-release follow-up and the other B7 requirements. Completing one
adapter or passing technical tests does not close those requirements.
Candidate selection, schema freezing, staging and publication remain
paused; this documentation update does not authorize them.

The maintainer has resumed the entire [six-stage program](ROADMAP.md#accepted-long-term-execution-stages).
The functional 0.15.0 profiles are accepted; remaining B7 decisions and authorized
B8 delivery retain their recorded route. Advance the bounded 0.16.0 interactive
slice while retaining semantic/temporal, interoperability and scientific/source
goals and their actual dependencies. These products do not enlarge 0.15.0.
Independent authorized work continues while a reviewer or remote
runner is unavailable; dependent acceptance and exact-candidate qualification
remain open. B2 scientific/default review remains explicitly deferred.

Destination restoration and earlier corrected-source receipts retain their
[recorded scope](WORKSTATION_HANDOFF_20261106.md). Exact current state belongs
to [CHECKPOINT](CHECKPOINT.md); execution budgets belong to the
[current workstation profile](TESTS.md#current-workstation-profile). The
[current action plan](CONTINUATION_PLAN_20261104.md#destination-review-and-next-actions)
uses applicable local checks and authorized CI batching. Historical green
receipts do not qualify a changed working tree or later candidate artifacts.

The next B6 [protein comparative/association profile](pending_proposals/card_protein_context_exploration.md)
now implements LIVE retained orthology/cluster and disease/pathway/interaction
panels, shared with typed compact agents. Explicit supplied sequence comparison
reuses the original equal-position native rule without establishing correspondence
or identity. Its clean SDK239
[genuine original](evidence/protein_context_live_original_20261109.json) now has
independent logical @33 / shared @34 reading and public saving. The
[saved checkpoint](evidence/protein_context_saved_checkpoint_20261109.json) owns
original human/source/agent preservation, exact actual access instances and local
qualification. The next [knowledge/map comparison profile](pending_proposals/card_knowledge_comparison_exploration.md)
now shares explicit `card_knowledge_diff@2` typed field, relationship and state
results between LIVE human and compact-agent routes. Exact caller maps retain
uncertain and ambiguous scope. Its clean SDK243 [genuine original](evidence/knowledge_comparison_live_original_20261110.json)
now preserves all 37 complete public/synthetic cases, actual source/access graphs
and finite requests. Independent logical @35 / shared @36 reading and public saving now preserve those
observations. The [saved receipt](evidence/knowledge_comparison_saved_checkpoint_20261110.json)
owns local source/copied/diagnostic receiving and limits; earlier rules/defaults
and saved meanings remain fixed.
CHECKPOINT owns qualification; full B6 and B7 acceptance remain open.

The [combined protein-context review](pending_proposals/protein_context_review_walkthrough.md)
now connects seven existing B6 routes with public TcTIM/Q4DV43/HsTIM inputs,
complete typed agent requests and separate-process saved/source reading. It
prepares explicit researcher tasks and an acceptance record. Its integration
exposes the [sequence source-context display refusal](pending_bugs/sequence_context_display_saved.md);
the current receiving correction and [schema CLI status fix](pending_bugs/schema_validator_exit_status.md)
have their own regressions. CHECKPOINT owns qualification; this preparation does
not supply independent scientific, researcher, workload or consumer acceptance.

The same integration review reproduces the
[current protein catalog refusal](pending_bugs/current_protein_catalog_saved.md)
on the unchanged parent source. Current menus and molecular target navigation
use @35/@36 while explicit historical session formats retain their old catalog
meaning. The complete molecule LIVE cohort remains an owning regression.

The [combined structural source review](pending_proposals/structural_source_review_walkthrough.md)
connects exact annotation/region, per-chain gaps/numbering, all original 1SUX
ligand/contact collections, sources and assembly declaration positions. It keeps
historical missing scope, unresolved components and uncomputed physical membership
explicit. Its human assembly destination is now the saved root; the
[request-retention correction](pending_bugs/assembly_machine_request_retention.md)
preserves the original finite agent requests and actual access instances. This complements the
bounded 1TCD MolSysMT control and prepares B7 tasks; CHECKPOINT owns qualification.

The first B6 [variant/isoform tissue-context profile](pending_proposals/card_variant_tissue_exploration.md)
now shares existing scoped native results between human and typed agent access.
It preserves original genomic/transcript/CDS scope, per-tissue unknowns, source
membership and exact navigation. All 44 owning cases pass; the
[LIVE receipt](evidence/variant_tissue_context_live_checkpoint_20261108.json)
owns broader selected/copy qualification and limits. Its clean SDK230
[genuine original](evidence/variant_tissue_context_live_original_20261108.json)
now preserves all 33 observed cases, original source/actual-origin graphs and
1,415 finite agent requests. Its 140 selected and 39 copied original cases pass.
Independent @29/@30 reading and saving pass the
[saved checkpoint](evidence/variant_tissue_context_saved_checkpoint_20261108.json):
1,715 distinct selected source cases and all 200 copied owning cases outside
checkout. The next [natural-variant/mutagenesis profile](pending_proposals/card_sequence_change_exploration.md)
now implements LIVE shared annotation projection and original source/structural
questions; its [1,680-case selected checkpoint](evidence/sequence_change_live_checkpoint_20261109.json)
and all 44 copied owning cases retain their source epoch. The scoped question
continuity fix passes 49 owning and 1,636 adjacent cases. Its clean SDK234
[genuine original](evidence/sequence_change_live_original_20261109.json) now
preserves 31 cases and all actual source/parent/agent graphs: 146 selected and
38 copied original cases pass. Independent logical @31 / shared @32 reading now
preserves those immutable values, source/question routes, finite requests and
distinct actual access instances. Public sequence-change saving is enabled;
the [saved checkpoint](evidence/sequence_change_saved_checkpoint_20261109.json)
owns current qualification and limits. Remaining comparative/association and
B7 acceptance scope stays open. CHECKPOINT owns actual current results.

The [retained disease association profile](pending_proposals/card_disease_association_exploration.md)
is a delivered B5 increment: human and typed agent routes share original
relationship, indication and condition occurrences in explicitly supplied
captures. Source-supported MONDO/MedGen identity paths, direction, unknowns and
exact source/back context stay visible. The [1,031-case selected LIVE checkpoint](evidence/disease_association_live_checkpoint_20261108.json)
and all 43 copied owning cases pass. The clean SDK227 [genuine original](evidence/disease_association_live_original_20261108.json)
preserves 21 complete observed cases, exact multi-access origin graphs and
294 machine requests. The independent logical @27 / physical @28 reader now
preserves those original values, sources, finite requests and actual navigation.
All 178 owning cases pass; copied and adjacent qualification are recorded in the
[saved checkpoint](evidence/disease_association_saved_checkpoint_20261108.json).
Public human, machine and detail saving is enabled in the working implementation.
Definition, identity and hierarchy remain separate. [CHECKPOINT](CHECKPOINT.md)
owns current results and next actions.

The [clinical LIVE profile](pending_proposals/card_clinical_exploration.md) now
shares native indications, individual cited-trial occurrences and retained
registry contexts between human and compact-agent routes. Its
[576-case selected checkpoint](evidence/clinical_live_checkpoint_20261108.json)
and all 40 copied clinical cases pass. The clean SDK224 producer's
[genuine complete original](evidence/clinical_live_original_20261108.json)
is captured and byte/graph-verified before the independent @25/@26 reader.
That reader now implements original clinical values, source roles, finite typed
requests and exact navigation. Its [selected saved checkpoint](evidence/clinical_saved_checkpoint_20261108.json)
passes 805 distinct offline cases and all 91 copied clinical cases; diagnostic
wheel/sdist resource bytes also agree. Installed/hosted and human/scientific
acceptance remain open. [CHECKPOINT](CHECKPOINT.md) owns current source and actual results.
The preceding full reader receipt retains its source epoch and does not qualify
this new clinical implementation.

The [live protein activity journey](pending_proposals/card_bioactivity_exploration.md)
connects molecules, native groups, original activity records and exact retained
assay/citation/publication support. Its separately versioned original saved reader
passes its selected 1,109-case local checkpoint, committed at `276160a`, after a clean SDK200 live capture;
the [saved receipt](evidence/bioactivity_saved_checkpoint_20261106.json) owns the
scope and limits. The broader B4 and human/scientific acceptance remain open.

The [molecule-to-supplied-target activity journey](pending_proposals/card_molecule_activity_exploration.md)
connects exact source-stated molecule identities to explicitly supplied target
captures, native measurements and full source/publication context. Its genuine
SDK205, SDK208 and SDK211 originals remain immutable. The original @21/@22 writer
and independent saved reader preserve source-instance operation history, exact
cross-focal destinations and original inherited questions; current Cards,
scientific readers and clients are forbidden during original receiving.

The current implementation passes **44 complete original-file/boundary cases**,
**264 joined private/LIVE cases** and **443 adjacent cases** on their recorded
source epoch. The [capability receipt](evidence/molecule_activity_saved_capabilities_checkpoint_20261107.json)
owns those results and their earlier red epochs; the
[first real-file receipt](evidence/molecule_activity_real_file_checkpoint_20261107.json)
retains the SDK211 transport/resave and semantic-refusal foundation. Human/agent
catalogs recognize retained activity, and support/save capabilities require the
actual retained operation closure. A public LIVE round trip uses production byte
limits; complete original-file controls explicitly declare their larger scope.

All 54 copied molecule cases pass outside the checkout with complete accounting
and byte-identical inputs. The package-data correction and actual artifact
inspection pass; the [complete local checkpoint](evidence/molecule_activity_full_checkpoint_20261107.json)
qualifies 9,786 distinct offline cases with an exact discovery union.
The installed delivery wiring is applied and locally checked; actual installed
OS/Python, hosted and human/scientific acceptance remain open. The
[numeric root-return correction](pending_bugs/molecule_activity_root_selection_equality.md)
now binds LIVE navigation to the exact initiating instance and typed request;
its selected 515-case local checkpoint passes. Genuine older @21/@22 files retain their
original meaning. The corrected clean SDK218 originals preserve both operand
creation orders. The working independent @23/@24 reader adds an exact originating
node manifest and typed root-return checks while reusing unchanged frozen
scientific predicates. Public LIVE saving is restored; all 69 owning LIVE cases
pass with eight workers and a 10 GiB combined RSS ceiling. All 24 actual-file
cases and the full copied LIVE consumer also pass. Complete copied exact-origin
receiving passes all 254 cases with thirteen byte-identical inputs. The
[901-case selected checkpoint](evidence/molecule_activity_root_exact_saved_checkpoint_20261108.json)
records its selected qualification. The [complete preceding root-reader checkpoint](evidence/molecule_activity_root_exact_full_checkpoint_20261108.json)
now verifies all 10,050 discovered offline cases with an exact union, actual
historical-file receiving and verified worker placement. Installed/hosted and
scientific/human acceptance remain open. The
older 9,786-case receipt does not qualify this changed source.
[CHECKPOINT](CHECKPOINT.md) owns the exact active source, results and next action.
These clinical/root receipts retain their recorded source epochs. Independent
disease association saved reading is implemented; B6 retains its full accepted plan.

The [shared literature catalog](pending_proposals/card_literature_exploration.md)
has its B4 LIVE producer committed: four new modules and their dispatch wiring
across Card natures pass the selected
[1,202-case local checkpoint](evidence/literature_live_checkpoint_20261107.json).
The clean producer is committed as `1145ea3` / SDK202 and its
[genuine original](evidence/literature_live_original_20261107.json) was captured
and independently hash-verified before reader implementation. Independent saved
reading passes the [9,466-case full local checkpoint](evidence/literature_saved_checkpoint_20261107.json)
and copied receiving. New @19/@20 saves also bind SDK202 activity bibliography;
older formats and their resaves stay fixed. Hosted/artifact/human acceptance
remains separate; continue molecule-target/context and the broader profiles.

## Design

| Document | Role |
| --- | --- |
| [VISION](VISION.md), [USE_CASES](USE_CASES.md) | Purpose, intended users and scientific uses |
| [ARCHITECTURE](ARCHITECTURE.md), [DATA_FLOW](DATA_FLOW.md), [GLOSSARY](GLOSSARY.md) | Responsibilities, objects, information flow and terminology |
| [SCIENTIFIC_POTENTIAL](SCIENTIFIC_POTENTIAL.md), [FUTURE_EXPANSIONS](FUTURE_EXPANSIONS.md) | Long-term directions; they are not automatic release commitments |
| [Human exploration plan](pending_proposals/card_human_exploration_api.md) and [nature-specific detailed design](pending_proposals/card_exploration_detailed_design.md) | Accepted interaction design; original staged sequences are read through the current completion inventory |
| [Molecular query API and property census](MOLECULAR_QUERY_API_DRAFT.md#queryable-property-census) · [Direct lookup](MOLECULAR_QUERY_API_DRAFT.md#direct-molecular-property-lookup) | Captured and direct getters, molecular copy order and property validation by type |
| [Agent access contract](pending_proposals/card_agent_access_v1_contract.md) | Compact structured access with full scientific support and explicit budgets |
| [Shared publication exploration](pending_proposals/card_literature_exploration.md) | Current B4 literature increment, original support/navigation and the clean-capture boundary before saved reading |
| [Global audit](GLOBAL_AUDIT_20261104.md) | Dated engineering/scientific findings, limitations and acceptance evidence requirements |
| [Continuation plan](CONTINUATION_PLAN_20261104.md) | Current B0–B8 order and required human/scientific/workload gates |
| [RISKS_AND_OPEN_QUESTIONS](RISKS_AND_OPEN_QUESTIONS.md) | Outstanding risks and decisions to revisit |

## Contracts and conventions

| Document | Role |
| --- | --- |
| [SCHEMA](SCHEMA.md), [FIELD_PATHS](FIELD_PATHS.md) | Stored Card contracts, schema versioning and canonical paths |
| [PUBLIC_API](PUBLIC_API.md), [API_CONVENTIONS](API_CONVENTIONS.md), [INTERFACES_MINIMAL](INTERFACES_MINIMAL.md) | Public interfaces and conventions; development additions are distinguished from published delivery |
| [RESOLVER](RESOLVER.md), [SELECTION_RULES_EXAMPLES](SELECTION_RULES_EXAMPLES.md) | Selection without lost alternatives or silent identity merging |
| [SOURCE_ACCESS](SOURCE_ACCESS.md), [SOURCE_ARCHITECTURE](SOURCE_ARCHITECTURE.md) | Clients, fixture/online implementations, mappings, declared enrichers and acquisition observation |
| [ARGUMENT_CONTRACTS](ARGUMENT_CONTRACTS.md), [DIAGNOSTICS](DIAGNOSTICS.md), [DIAGNOSTIC_RECEIVING](DIAGNOSTIC_RECEIVING.md) | ArgDigest contracts, SMonitor outcomes and diagnostic checks |
| [LICENSING_AND_COMPLIANCE](LICENSING_AND_COMPLIANCE.md), [TESTS](TESTS.md) | Source rights, fixture boundaries and behavior-based local/CI gates |
| [LOCATION_EXAMPLES](LOCATION_EXAMPLES.md), [UNIPROT_ENUMS](UNIPROT_ENUMS.md) | Reference examples and source vocabulary |

## Sources, storage and size

| Document | Role |
| --- | --- |
| [Source registry](sources/registry.yaml) and [source process](sources/README.md) | Source adoption/status/terms authority and evaluation workflow |
| [DATA_SOURCES_STATUS](DATA_SOURCES_STATUS.md), [SOURCE_COVERAGE](SOURCE_COVERAGE.md) | Source-specific behavior and scientific coverage; `in_use` does not mean every Card is enriched |
| [Native access](sources/NATIVE_ACCESS_REFERENCE.md), [development native APIs](sources/DEVELOPMENT_API.md), [native mapping](sources/NATIVE_MAPPING_CONVENTIONS.md) | Source-specific protocols, normalization and exact limits |
| [Fixture delivery](sources/FIXTURE_DELIVERY.md) and [inventory](sources/fixture_delivery.json) | Original bytes, protected local inputs and public/local qualification scopes |
| [STORAGE_LAYOUT](STORAGE_LAYOUT.md), [CACHE_POLICY](CACHE_POLICY.md), [CARD_SIZE_RISKS](CARD_SIZE_RISKS.md) | Persistence, reuse, costs and ownership |
| [DOCS_GAPS](DOCS_GAPS.md) | Remaining user-guide work; the user guide itself lives in [docs](../docs/index.md) |

## Working folders

- [pending_bugs](pending_bugs/README.md) and [pending_proposals](pending_proposals/README.md)
  contain issue-backed analyses. A file's presence does not imply unimplemented
  work: read its current status, original receipts and remaining acceptance.
- `evidence/` contains scoped receiving records and reproducible controls. A receipt
  proves only its named source, inputs, behavior and environment.
- [archive](archive/README.md) preserves superseded plans and chronologies. The
  [previous guide index](archive/README_before_onboarding_20261106.md) retains the
  complete older feature/receipt catalogue; it is reference, not today's queue.
- `DECISIONS.md` records accepted decisions; the owning issue carries follow-up.
  [Report template](templates/report.md) and [MolI reporting policy](../MOLI_GUIDE.md#reporting-bugs-and-proposals)
  govern new findings. External disclosure still needs its applicable authority.
- Ignored local evidence is not automatically disposable or public. Follow each
  owner's retention note and the handoff; private pilots never enter this guide.

## Keeping the guide true

A change that makes a line false updates the affected guide in the same commit.
After every implementation increment, update CHECKPOINT with its actual source,
changes, selected gate outcomes, unresolved limits and next action before
continuing. Keep unqualified work explicit and preserve earlier receipts.
Keep current state in CHECKPOINT, scheduling in the continuation plan, breadth in
the completion inventory and long-term objectives in ROADMAP. Update API/schema/
field/test/source contracts with their behavior; do not append the same chronology
to every entry page. Archive superseded explanations with a replacement link,
without rewriting original scientific results or receipt claims.

A decision goes to DECISIONS; a future risk goes to RISKS_AND_OPEN_QUESTIONS and
an owning issue when it needs later review. Every release reviews both roadmap
routes. Public documentation uses generic needs and public systems; confidential
pilot content stays private. Read [devguide instructions](AGENTS.md) before edits.

The [November onboarding review](evidence/onboarding_review_20261106.json) records
its navigation/example checks, preserved history and known follow-ups; it does
not replace runtime, scientific or researcher acceptance.
