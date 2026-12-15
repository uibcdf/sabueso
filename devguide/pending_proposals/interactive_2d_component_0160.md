---
summary: Track the separately developed MolSysSketcher dependency and Sabueso's source-bound 2D receiving requirements.
issue: https://git.uibcdf.org/MolI/sabueso/issues/124
status: open
opened: 2026-11-14
verification: local_bts_card_deck_qt
area: [human-exploration, visualization, interoperability, architecture]
blocked_by: [uibcdf/molsyssuite#199]
---

# Reusable molecular 2D component: MolSysSketcher consumer handoff

## Development acceptance on 2026-12-15

The [MolSysSketcher decisions D53–D55](https://git.uibcdf.org/MolI/molsyssketcher/src/commit/e481cdfafa736b1ac73338589f8d84173c175b3c/devguide/DECISIONS.md)
define the current scope for [Sabueso #149](https://git.uibcdf.org/MolI/sabueso/issues/149)
and [#152](https://git.uibcdf.org/MolI/sabueso/issues/152). The dated
packaging and announcement plans below describe earlier checkpoints.

- D53 accepts the Linux editable profile for development. The
  [worker receipt](https://git.uibcdf.org/MolI/molsyssketcher/src/commit/8861c19a54340cb05da9e673834c66f37515835a/devguide/evidence/sabueso_editable_receiving_20261203.json)
  covers both BTS occurrences and process retirement. The BTS ZIP and
  1BRS site each verify their own resources. Distribution remains separate.
- D54 retired spoken reading. Preserve the earlier [Qt, AT-SPI and Orca
  observations](https://git.uibcdf.org/MolI/molsyssketcher/src/commit/a01fd4a054eb996e710559b511c255bfbbf9b28c/devguide/evidence/sabueso_linked_inspector_orca_20261203.json)
  as historical results. [Sketcher #22](https://git.uibcdf.org/MolI/molsyssketcher/issues/22)
  covers the remaining keyboard and visible inspection scope.
- D55 accepts [the connected Qt budgets](https://git.uibcdf.org/MolI/molsyssketcher/src/commit/6f0c05a6d53984a84361718e994e8b6044394dfd/devguide/evidence/nauta_sabueso_0170_budget_repeat_20261205.json).
  The [shared 1BRS reopen receipts](../README.md#shared-development-data)
  passed digest verification again. The 29 complete and 30 prepared
  checks preserve the source and occurrence while clearing visual
  selection on restart. The independent 1TCD dock survives preview close.

Adding the CCD formula mass in `8f8ae408` changed the current fixture
Card pins. Removing only that field and its assertion and restoring the
older schema reproduces the original PGA and BTS pins. The original
`relationships.same_as` assertion, component and descriptors are unchanged.
Admit the two exact additional fixture pins. Keep every previous admission
and reject an otherwise identical Card carrying a new label.

On Ixtlilton the pinned worker `3c57a3bb` reproduced the complete documents
through the authenticated local service for current PGA (9 atoms, 8 bonds)
and BTS (17 atoms, 18 bonds). It rejected stale requests and the service
declined SO4 with the optional first-drawing renderer disabled. The
repeated-member check also received the archived PGA and each current
PGA occurrence. This was a headless service check. Independent participant
tasks remain under [#153](https://git.uibcdf.org/MolI/sabueso/issues/153).

## Local BTS integration (2026-11-24)

MolSysSketcher [delivered the development handoff](https://git.uibcdf.org/MolI/molsyssketcher/issues/4#issuecomment-11127)
at `81520178b63dc035e4c515e43ba6b9733dc90476`. Sabueso mounts the verified
ESM module within the Card overview in QWebEngine. The authenticated Sabueso
service serves the module and its imports from the exact ZIP. MolSysSketcher
currently ships this drawing API as JavaScript. `MolI_dev@3.14` supplies the
editable Sabueso workspace and the native tools for reproducing the provider
preparation from its own checkout.

Run from Sabueso with `MolI_dev@3.14` active and fresh output paths.

```bash
python devtools/prepare_explorer_walkthrough.py --output-directory /tmp/sabueso-bts-inputs
python -m sabueso.explorer \
  --deck /tmp/sabueso-bts-inputs/public-mixed-deck.jsonl \
  --sketcher-handoff ../molsyssketcher/devguide/evidence/bts_handoff_20261124.zip \
  --output-directory /tmp/sabueso-bts-readings
```

Open the public BTS Card (Deck occurrence 2). The optional route admits the
exact fixture-derived BTS Card pins and checks their retained PDB CCD assertion
and the complete captured `chem_comp` and descriptor groups. The provider's
raw source SHA256 identifies its 511-byte fixture. The Card stores the mapped
assertion, and Sabueso binds it to the current Card snapshot and Deck occurrence.
Equal SMILES in another capture does not enable the drawing. Selecting an atom
or bond enables **Open original drawing source**, which opens that exact native
assertion. Back retains the drawing, camera and selection. A reopened workspace
restores original knowledge and starts a fresh depiction. A pinned reference
continues to have its own history. See the [local receiving record](../evidence/interactive_bts_sketcher_checkpoint_20261124.json).

This route covers one public ligand for development and researcher receiving.
General preparation and artifact qualification, mapped 2D/3D coordination and
interaction diagrams have their own acceptance gates.
The provider [closed the bounded handoff](https://git.uibcdf.org/MolI/molsyssketcher/issues/4#issuecomment-11167)
after reviewing the consumer receipt. The accepted development ZIP stays pinned
to `81520178`.

## Optional 1BRS interaction and structure preview

The explorer can open the installed MolSysSketcher bidirectional profile from
the exact retained P00648 Card and 1BRS assertion in one declared Deck
occurrence. The second occurrence of that Card receives the ordinary reading.
MolSysMT owns the prepared subset and atom correspondence. The action that
opens the retained 1BRS reference uses Sabueso's original source navigation.
This is a development control for the prepared source, with its own 3D view
and lifecycle. The independent molecular dock keeps its own unbound model.

Provide `--linked-sketcher-handoff <site>/sabueso-link.json` to the Qt
launcher. The development binding from
[the original review bundle](https://git.uibcdf.org/MolI/molsyssketcher/issues/21)
keeps its original Card, assertion, prepared source and occurrence identifiers.
Use the [current bidirectional receipt](https://git.uibcdf.org/MolI/molsyssketcher/src/commit/81f76ea1465f739b5ba7ffd4bd36ebd4d706a76f/devguide/evidence/reverse_link_20261125.json)
to install the exact private Conda archive in an isolated prefix, regenerate
the prepared control and stage the installed resources from that commit.
The resulting `handoff-manifest.json` must match its recorded SHA-256
`ff797e2591fb5905398ff1767f890b409ea047591d0e58b93894d1ef11e4fc53`.
Set that value as `handoffSha256` in the binding and place the binding beside
the staged manifest. The earlier prototype's manifest has its own digest.

In the Card overview, choose **Open interaction preview**. The preview uses
the workspace width and keeps its close, original reference and Deck
controls above the linked frame. **Open retained 1BRS reference** opens the
original assertion. Back returns to the same live preview. Closing the
preview, returning to the Deck, choosing a different occurrence or reopening
the workspace retires the live preview. Its visual state remains temporary.
The complete and prepared readers both verify the binding before offering it.

The staged profile uses its own URL namespace and verifies each served byte
against the pinned manifest. The ordinary BTS drawing keeps the module from
its independently verified ZIP. A missing or incompatible linked resource
leaves the ordinary Card/Deck and BTS reading available and gives a startup
diagnostic. [Sabueso #149](https://git.uibcdf.org/MolI/sabueso/issues/149)

Linux Qt/Xvfb passed 20 checks with the complete reader and 21 with the
prepared reader and a separate 1TCD dock. Both clicked the original linked
controls, selected the exact 2D and 3D participants, reopened the same
workspace from the file picker and refused the repeated occurrence. The
missing-resource and incompatible-manifest controls passed seven checks
each. MolSysViewer logs an unknown exported camera-sync record while the
tested selection and focus still work. [Receiving receipt](../evidence/interactive_linked_sketcher_20261125.json) ·
[MolSysViewer #373](https://git.uibcdf.org/MolI/molsysviewer/issues/373)

### Admit the updated 1BRS overlay in the reading service

Use the provider ZIP delivered in `6db9253b6e1f9ea06c34874abb533d29629e57ff`.
Verify its SHA-256 `a3cdd24c70f2af10071a4f433cf4f3dd11f3d50530dd686b8b09521930a9ffed`.
Apply its files to a separate copy of the original verified site. Check the
delivered `SHA256SUMS` and all 67 files in the resulting manifest.
The updated digest is
`506ed7ce0b7f603e9ae4e10f02d3ffa4ba809efd588019f1838d2a8c217c88b9`.
The overlay replaces the two controller scripts and supplies the matching
manifest and binding. The source assertion and Deck occurrence retain their
original identifiers. [Provider delivery](https://git.uibcdf.org/MolI/molsyssketcher/src/commit/6db9253b6e1f9ea06c34874abb533d29629e57ff/devguide/TESTS_AND_VALIDATION.md#current-1brs-overlay-for-sabueso-admission)

The Linux CLI service accepts both delivered manifests with their own exact
binding. The remote receiver uses the updated binding and the original
public Deck. It saves at the Deck root and opens the same portable workspace
through the complete reader and a fresh service with a prepared cache.
Both requests reach the same native assertion through `drawing_source`
and return to the same Card and Deck. The service offers the preview only
in the linked occurrence and serves all 34 expected resources byte for byte
to an authenticated client in that occurrence. It refuses the stale source
action and the repeated occurrence.

The diagnostic wheel installed outside the checkout reproduces both readers
from the byte-identical portable workspace. With a modified
`structure.mjs`, the service reports the integrity failure and withholds
the linked preview. In both readers, **Sources** still opens the same
retained assertion. **Back** restores the Sources page and the linked
Card occurrence, and the Deck return restores the original Deck.
[Installed headless receiving](../evidence/interactive_1brs_installed_headless_20261130.json)

This pass covers manifest admission, asset serving and reading navigation.
The [December 1 graphical checkpoint](#receive-the-updated-drawings-in-linux-qt)
exercises visual 2D/3D selection and disposal during a held reload.
[Headless receiving record](../evidence/interactive_1brs_headless_admission_20261130.json)

## Proposed production preparation and native Qt receiving

For P1.2, carry versioned preparation requests through asynchronous JSON jobs
on the existing Sabueso loopback HTTP origin. Sabueso resolves the exact
retained source and reading occurrence and owns the job lifetime. An installed
MolSysSketcher Python companion would run the pinned RDKit provider in an
owned child process using structured stdio. MolSysSketcher owns preparation
and document validation. Its development worker at `519027e3` returned a
version 1 document for the public BTS source with RDKit `2026.09.2` and a
typed `MSS-RDKIT-MALFORMED` result for invalid source text.

Map the web adapter's abort signal to explicit job cancellation. Keep the
worker slot until the process settles or is reaped. Only apply a validated
result to the exact current request and reading. The first joint Qt check
should cover BTS preparation, malformed data, missing companion, timeout,
cancellation, occurrence change and independent dock lifetime.
[Sabueso #149](https://git.uibcdf.org/MolI/sabueso/issues/149)

### Prepare retained BTS in the Linux Qt receiver

To repeat the original standalone trial, use the public fixture-derived BTS
Card twice in a Deck, the pinned
`bts_handoff_20261124.zip`, and the provider's private
`molsyssketcher-preparer.pyz`. Generate the Card with
`devtools/prepare_explorer_walkthrough.py`. Its `ligand-card.json` can be
read through `Card.from_dict` and saved as a repeated Deck with
`save_deck_jsonl`. Follow the provider's
[relocated worker instructions](https://git.uibcdf.org/MolI/molsyssketcher/src/commit/c92dcd0a586778e5e21b35a58c6ca553c4e81ad8/devguide/SABUESO_HANDOFF.md#relocated-private-worker-trial)
to reproduce the worker artifact and its SHA-256.

```bash
node devtools/deck_explorer_journey.mjs --offscreen \
  --python "$(command -v python)" --deck "$repeated_bts_deck" \
  --sketcher-handoff "$bts_handoff_zip" \
  --receive-sketcher-preparation "$sketcher_preparer_pyz" \
  --output "$new_output_directory"
```

The Linux Qt receiver passes the exact retained declaration to the
relocated worker. RDKit 2026.09.2 reproduces the accepted BTS document with
17 atoms and 18 bonds. The module served by Sabueso admits and draws that
document in the running Qt page. The malformed control returns
`MSS-RDKIT-MALFORMED` while the accepted reading stays available. Both Deck
occurrences retain independent bindings. The ordinary source action refuses
the first occurrence's stale revision and returns from the exact SMILES
field to the second occurrence.

The direct developmental receiver invokes the worker outside the application.
[Linux receiving record](../evidence/interactive_sketcher_preparation_20261130.json)

### Prepare the drawing in the Explorer

Pass the existing BTS visual ZIP and the
[currently admitted worker](#receive-the-updated-worker-from-a-private-wheel).

```bash
python -m sabueso.explorer --deck "$repeated_bts_deck" \
  --sketcher-handoff "$bts_handoff_zip" \
  --sketcher-preparer "$sketcher_preparer_pyz" \
  --output-directory "$new_output_directory"
```

**Prepare drawing** asks the existing authenticated loopback service to prepare
the current retained ligand source. The request carries the reading revision.
The service resolves the exact captured Card, Deck occurrence and asserted
descriptor. It stages only the pinned worker bytes and gives that child the
versioned structured stdio request. The child slot remains occupied until exit
and reaping. The result must match the admitted document for that exact Card
before the page can offer it to the Sketcher module.

**Cancel preparation** retires the running job. Navigating to a different
reading revision and exiting the host also retire pending jobs.
After 15 seconds of worker execution, a timed-out child is killed and reaped.
Cancellation and failures keep the accepted drawing, its current selection,
zoom and source navigation. Missing or changed worker bytes show an immediate
drawing-panel diagnostic. The independent MolSysViewer dock keeps its own
lifetime. The job and the drawing operation stay outside saved Knowledge.

The first application trial uses the earlier worker and covers the verified
public BTS capture. [Checkout receiving](../evidence/interactive_sketcher_jobs_20261130.json)

### Receive the updated worker from a private wheel

Use the private worker ZIP delivered in MolSysSketcher commit
`152737795d4e53ef7664130000cacecfda609af9`. Its outer SHA-256 is
`bad68f66352582b40319a19a72dbf1aba9afcad076de09a26057676bfcf5ba9d`.
Extract the verified ZIP into a new directory and run
`sha256sum -c SHA256SUMS` there. Use the enclosed
`molsyssketcher-preparer.pyz` with `--sketcher-preparer`. The admitted
zipapp SHA-256 is
`3c57a3bb795cb5f0024b411efc884a80ee32d1969752040d4ec59be78b8774d3`.
[Provider instructions and archive](https://git.uibcdf.org/MolI/molsyssketcher/src/commit/152737795d4e53ef7664130000cacecfda609af9/devguide/SABUESO_HANDOFF.md#current-worker-for-sabueso-admission)

A noneditable diagnostic Sabueso wheel runs the verified zipapp from an
isolated Linux environment that uses the provisioned `MolI_dev@3.14`
dependencies. The included public request returns the same BTS document with
17 atoms and 18 bonds. Five malformed decoder inputs return
`MSS-RDKIT-ARGUMENT`. The Qt application receives preparation in the second
Deck occurrence after cancellation, timeout and retirement in the first.
The independent 1TCD viewport stays live. A separate Qt run with the earlier
worker shows its refusal and preserves the drawing and source return.

The original installed trial covered BTS.
[Installed receiving](../evidence/interactive_sketcher_installed_worker_20261130.json)

### Prepare a second retained ligand without a desktop session

The same visual ZIP and worker prepare the exact public fixture-derived
PGA Card (2-phosphoglycolic acid). Use `FixtureCCDClient("temp_data")` with
`single_molecule_card(ccd=client.components(["PGA"]))`. The admitted drawing
uses the `SMILES_stereo` from the Card's `pdb.ligand:PGA` assertion. The
bundled profile records the exact Card pins for the original 0.3.14 and
schema-only 0.3.15 rebuilds, their shared assertion ID, the public source
digest, and RDKit's version 1 drawing. Each admitted reading resolves the
CCD assertion in its own Card snapshot. The underlying wwPDB CCD fixture
and its licence are recorded in [the fixture notice](../../temp_data/NOTICE.md).
Sabueso presents the provider result as a depiction outside the Card's Knowledge.
[Bundled profile](../../sabueso/explorer/_assets/pga_drawing.json)

Headless HTTP receiving checks the standalone Card and the first and third
occurrences in a PGA/SO4/PGA Deck. The admitted worker produces the exact
nine-atom, eight-bond document. SO4 stays readable and refuses preparation.
The service rejects a stale reading revision, retires the previous job when
the reading changes, opens the original assertion, and returns to the exact
occurrence. The prepared reader repeats the source and Back path after
reopening the portable workspace. The same checks, including a BTS control,
pass in the editable checkout and in a noneditable Linux diagnostic wheel.
The pinned JavaScript module also accepts the prepared document directly in Node.
[Headless receiving receipt](../evidence/interactive_pga_preparation_20261130.json)

P1.2 remains open for preparation across other retained declarations and
supported companion distribution. The comparison still requires the complete
admitted result, including provider metadata. The PGA graphical lifecycle
can be received when a desktop session is available.
[Sabueso #149](https://git.uibcdf.org/MolI/sabueso/issues/149)

### Validate a first drawing against its retained declaration

The headless receiving probe starts with unbundled public SO4 and a second
capture of the same Card. For this trial, Sabueso selects one retained wwPDB
CCD `same_as` assertion supporting the Card's identity, reads its literal
`SMILES_stereo`, and binds the request to a digest of the exact Card pin
and assertion. It refuses absent support, a mismatched identity, missing
stereochemical text and competing declarations. The Deck occurrence and
reading revision remain application job state.

The pinned worker prepares SO4 with five atoms and four bonds.
MolSysSketcher's `receiveMolecularPreparation` validates the full version 1
response against the request, including the document ID, original source,
molecular context and depiction generation. It also verifies graph shape,
depiction and export structure. It refuses a result from another capture
even when the text is identical. A deliberate control supplies a structurally
valid unrelated graph with matching request fields and passes this validator.
Scientific graph correspondence therefore still relies on the pinned worker
and its qualified RDKit runtime. The service now rejects duplicate JSON names
and non-finite numbers before accepting a worker response.

The validator is present in the tested clean MolSysSketcher source build.
The original BTS visual ZIP exposes supplied-document validation. The
[experimental Explorer route](#receive-a-first-drawing-through-explorer)
serves the newer module from a separately verified local ZIP.
[Headless probe receipt](../evidence/interactive_sketcher_first_drawing_20261130.json)

### Receive a first drawing through Explorer

Pass `--experimental-sketcher-renderer "$renderer_zip"` with the verified BTS
ZIP under `--sketcher-handoff` and worker under `--sketcher-preparer`.
The experimental option is for development with the clean MolSysSketcher
build at `bfd6901bd0995336fc1091d11259b0e6371f0b9f`. It serves the 41 ESM files
from the exact renderer ZIP. The ordinary path continues using the BTS ZIP
and the exact BTS and PGA drawing profiles. Both bundled profiles also work
with the experimental renderer.

For a first drawing, the authenticated service returns the exact request when
starting the job. It exposes the full response only for the current reading
after checking the request and matching the qualified provider profile. The
frontend calls `receiveMolecularPreparation` before replacing the drawing.
Cancellation or navigation retires the result. The original CCD assertion is
available from the overview before preparation. The depiction stays out of
the Card and the portable workspace.

Headless receiving covers the standalone SO4 Card, both SO4 Deck occurrences,
prepared reopening, exact Sources and Back, cancellation and a Card lacking
the supporting relationship. It verifies each served module and executes the
validator from the served bytes in Node. The checkout and noneditable Linux
wheel produce matching results. The native visual lifecycle and
supported provider delivery remain under [Sabueso #149](https://git.uibcdf.org/MolI/sabueso/issues/149).
[Application receiving receipt](../evidence/interactive_sketcher_app_first_drawing_20261130.json)

### Receive the renderer from staged Conda resources

The same experimental flag accepts a prefix containing
`share/molsyssketcher/asset-manifest.json`. Use the resources staged from clean
MolSysSketcher `8a602281b132f7a91aadd5cdb7235344b8c75df6`. Sabueso admits the
exact manifest, verifies its complete payload, and serves immutable copies
of the 41 JavaScript modules. The separately verified worker remains required.
The verified development ZIP remains an alternative input.

The historical Conda archive `molsyssketcher-0.0.0-res_0.tar.bz2` with
SHA-256 `9dc48d2586b1799a91e2461523e35fa95ef2cd364a263777f41da6569c71b222`
reinstalls offline and passes the generic-resource inventory check. It exports
supplied-document validation and lacks `receiveMolecularPreparation`. The staged
prefix provides that export and passes the headless Explorer route from the
editable checkout and, after relocation, an independently installed Sabueso
wheel. Both receive SO4, exact source and Back, prepared reopening and
cancellation. BTS and PGA keep their exact drawings.

The provider continues to defer qualifying and delivering a new Conda archive.
The staged prefix and historical archive remain separate evidence. The publisher
still owns the supported package and companion pairing.
[Provider delivery #1](https://git.uibcdf.org/MolI/molsyssketcher/issues/1) ·
[Prefix receiving receipt](../evidence/interactive_sketcher_conda_prefix_20261130.json)

### Receive the updated drawings in Linux Qt

On 2026-12-01 the editable `MolI_dev@3.14` checkout ran the actual Qt window
at 1280×900 in Linux Xvfb with software rendering. The staged renderer and
verified worker draw PGA (9 atoms and 8 bonds) and SO4 (5 atoms and 4 bonds)
from the original CCD declarations. SO4 starts without a drawing. Both
keep the selected atom and zoom after opening the original assertion and
going Back. The second occurrence prepares independently in each case.
To regenerate the public Deck, use `devtools/prepare_retained_sketcher_probe.py
--visual-deck <deck.jsonl>`. Run `devtools/deck_explorer_journey.mjs` with
`--receive-retained-drawing`, the Deck and the documented renderer, BTS ZIP
and worker inputs.

The updated 1BRS overlay passes 2D pointer mapping (source atom 431 to
Viewer index 29), inverse selection through THR 42, focus, frame retirement,
exact source and Back, native close and fresh preview, and reopening the
portable workspace at the bound occurrence. The repeated occurrence refuses
the link. The first receiver sampled THR 42 while Studio was still settling.
The failure capture shows it visible by capture time. The receiver now waits
for a hit-tested position before dispatching the pointer.

With the provider's held-reload receiver, two warmups and one held cycle
pass in the experimental prepared reader beside the independent 1TCD model.
Closing during `clear_all` emits one pagehide in each frame, completes one
Viewer disposal and issues zero commands after close. The model dock stays
active. Supported provider delivery remains under Sabueso #149 and native
announcement receiving is below.
[Receiving receipt](../evidence/interactive_linux_visual_20261201.json)

### Receive linked 1BRS on the desktop

In a Nauta session with X11 forwarding from `MolI_dev@3.14`, the participant
opened **Open interaction preview** on the first `P00648` occurrence, the
second entry in the public Deck. They confirmed a visible highlight in the
3D subset after selecting a participant in the 2D diagram. On expanding
Studio, they reported that the panel filled the embedded viewer and they
could no longer continue the reverse-selection task. At 1280×900 the
original 511 px viewport placed the expanded Studio collapse control at
x=560–586 px. The collapsed Studio control was at x=0–26 px.

Sabueso now gives this preview the workspace width. For moderately narrow
windows, the staged 1BRS document uses its single-column layout to keep
the Studio control within the 3D viewport. The top-level Close and Return
to Deck remain accessible independently of the embedded controls. Source
and Back preserve the same live frame. The standalone embedding follow-up
is with MolSysViewer, under the narrow-viewport use case in the
[embedding discussion](https://git.uibcdf.org/MolI/molsysviewer/issues/358).
The complete and prepared paths measure a 649 px 3D viewport and receive
native THR 42 selection and Studio collapse. The participant confirmed the
retry in the expanded preview on Nauta. Follow-up stays under
[Sabueso #149](https://git.uibcdf.org/MolI/sabueso/issues/149).
[Studio embedding receipt](../evidence/interactive_1brs_studio_preview_20261201.json)

### Identify the Viewer runtime and Studio mode

The admitted 1BRS `viewer.js` matches the generated MolSysViewer file in
`2a58c31d1eb6a190401d6b77f86d6e738992526e` (2026-11-19). The example's
`structure.mjs` creates the controller with `hasInitialStructures: true` and
leaves `panelModeStyle` unset. The current constructor retains the legacy
drawer when the example uses those options.

The local Viewer checkout `acf2edd211def5e3c9180a6c6849566694f3a894` and
verified Forgejo `main` `3d817eae0ef1da7cba31e593c9805c97de0793b8` have
identical TypeScript runtime source and `viewer.js`. The current shared
Studio includes the docked-canvas correction in `628a1951`.
[MolSysViewer #385](https://git.uibcdf.org/MolI/molsysviewer/issues/385)

A default `MolSysView()` resolves to `standard`, `compact` and `integrated`
with the panel-style preference unset. The provider's local standalone Qt
launcher on public 1TCD emits the integrated layout and opens Studio with
the visible Close control of the shared card.

In standalone copies of the same staged example, Linux Qt compares the
admitted and current runtimes at a 513 px inner viewport. Both runtimes
with the original options leave the drawer close control at x=560–586 px
and reduce the canvas width to zero while Studio is open. With the current
runtime and explicit `integrated` or `split`, the shared Studio has an
accessible Close control. Both modes pass forward source atom 431 to
Viewer index 29, reverse THR 42 to source atom 2400, and keep that selection
after closing Studio. `split` leaves a 246 px canvas beside Studio. The
diagnostic supplies an explicit Open Studio control and disables Python
authority. A new versioned handoff needs those host choices and the exact
consumer source/Back and lifetime receiving.

The independent `--experimental-model` route imports the editable Viewer
Python checkout and serves its own current file through `RemoteSessionService`.
The client-rendered session starts with `drawer`, and the provider documents
remote sessions as an unsupported post-1.0 preview. This is a separate
integration from the pinned 1BRS handoff.
[Viewer audit](../evidence/interactive_1brs_viewer_review_20261201.json)

### Receive the split Studio candidate in Sabueso

A local development handoff uses the committed MolSysViewer runtime from
`acf2edd211def5e3c9180a6c6849566694f3a894`. The embedded host explicitly selects
`split`, declares a read-only Viewer session and exposes Open Studio above the
canvas. The provider staging function preserves the verified MolSysSketcher
module and the original 1BRS model, Card, occurrence and SourceAssertion.
Only an isolated Sabueso copy admits the candidate manifest.

The complete Qt journey keeps a 314 px model canvas beside Studio in the
649 px viewport. The native Close control preserves the reverse selection of
THR 42 (source atom 2400). The original source and Back, save/reopen and refusal
for a second occurrence all pass. The scoped native-close probe retires a
held reload with one Viewer disposal and no late commands. The independent
1TCD dock survives. The first scoped save/reopen run times out when the 1BRS
frame starts again. All 27 checks pass on a standalone retry with a higher
memory threshold. The cause of the first timeout remains undetermined.
One window opened at the original P00648 reading on Nauta for participant
confirmation. Provider packaging and admission remain under
[Sabueso #149](https://git.uibcdf.org/MolI/sabueso/issues/149).
[Candidate receipt](../evidence/interactive_1brs_split_candidate_20261201.json)

### Use the native MolSysViewer controls

The maintainer asked to keep the MolSysViewer canvas and its own top-right
controls. The revised candidate restores the original frame HTML and mounts
the runtime's compact controls on the canvas host. The native hover target
reveals the overlay. The panel icon opens the shared split Studio and its
Close control keeps the selected 3D group and linked diagram highlight.
The Viewer controller owns the controls and releases them on disposal.

All 28 checks in the complete Qt journey pass, including the native hover
and panel click, selection in both directions, source and Back, and exact
save/reopen. The scoped held-reload run passes with the independent 1TCD
dock and one disposal. The maintainer confirmed the native hover controls,
split Studio and highlight preservation on Nauta.
[Native controls receipt](../evidence/interactive_1brs_native_controls_20261201.json)

### Admit the provider's native-controls handoff

MolSysSketcher delivered the local development handoff
`1brs-native-controls@1` using staging revision
`f5ac0f5bcf9ba100caee97c808586b9e82439b68`. The delivered site matches the
Nauta candidate byte for byte. Its manifest SHA-256 is
`52273eff7f7a1f9cdc962453c99a164fd081e876b4e4cdaaf7f10b6322476a6c`.
The optional Sabueso receiver admits that exact manifest and its binding
through `--linked-sketcher-handoff`, alongside the two prior development
manifests. The original 1BRS source bytes and the exact P00648 occurrence and
SourceAssertion carry forward. This receiving covers the local Linux Qt
development handoff under
[Sabueso #149](https://git.uibcdf.org/MolI/sabueso/issues/149).

The normal Linux Qt launcher passes the complete and scoped journeys with
28 and 29 checks. From both the editable checkout and a diagnostic wheel,
the loopback service verifies the 34 authenticated resources, exact source
and Back, and refusal at the repeated Deck occurrence. A modified controller
file is refused in both readers. The same SourceAssertion stays reachable
through ordinary Sources, with the same Card and Deck return.
[Provider admission receipt](../evidence/interactive_1brs_provider_admission_20261201.json)

### Native accessibility in Qt

For P5.1, the checked `MolI_dev@3.14` Qt 6.11.2 installation declares
`QT_FEATURE_accessibility_atspi_bridge=-1` in its QtGui headers and CMake
metadata. The next receiver needs a compatible Linux Qt and PySide build
with the bridge enabled. Run the public 1BRS inspector in the actual desktop
host with a native AT-SPI observer and record the platform event before
querying the updated tree. Record synthesized speech and participant
receiving separately.
[MolSysSketcher #22](https://git.uibcdf.org/MolI/molsyssketcher/issues/22)

## Internal readiness tracking (2026-11-23)

[MolSysSketcher Forgejo #4](https://git.uibcdf.org/MolI/molsyssketcher/issues/4)
asks the provider team to post a commit, tag or reproducible development
artifact when the source-linked read-only ligand view is ready for Sabueso.
It requests the preparation and module entry points, exact atom/bond mapping,
local assets and an example for the QWebEngine BTS journey. Sabueso tracks the
integration in [Forgejo #124](https://git.uibcdf.org/MolI/sabueso/issues/124).

The [historical GitHub #6](https://github.com/uibcdf/molsyssketcher/issues/6)
issue body and initial receiving comment are preserved locally in
`recovered_work/checkpoint_recovery_20261106/molsyssketcher-consumer-handoff-20261116-1/`.
Their SHA-256 values match the recorded publication readback.

## Current decision and consumer receiving (2026-11-16 UTC)

The maintainer assigns MolSysSketcher to another development team. Its local
repository at `../molsyssketcher` contains the reviewed staged design for an owned
TypeScript scene, initially SVG, with molecular and interaction views as equal
product pillars. Scientific preparation remains delegated to qualified providers;
chemical editing is staged after exploration. The design supersedes the earlier
renderer-selection experiment recorded below. The provider now implements a
finite experimental molecular surface; the receiving below does not qualify a
complete, published or admitted dependency. Shared coordination remains in
[MolSysSuite #199](https://github.com/uibcdf/molsyssuite/issues/199).

The original direct provider request was published as
[MolSysSketcher #6](https://github.com/uibcdf/molsyssketcher/issues/6). It records
Sabueso's exact molecular/source journey, both primary views, Qt lifecycle and
delivery receiving, scientific ownership and future correspondence-backed 2D/3D
navigation. This complements the suite admission issue instead of leaving the
provider's consumer requirements only in downstream documentation.

Sabueso resumes independent workspace durability, measured performance and
researcher navigation. Do not implement a second 2D engine here while waiting.
S4.3 stays partial until a supported provider surface receives the actual
source-bound journey. Integration should first receive:

- One retained molecular declaration, its exact input/capture identity and
  provider capabilities; unsupported preparation remains visible.
- Read-only zoom/pan/selection with explicit stable atom/bond mappings, generation
  and stale-event refusal; no chemical mutation or automatic conformer creation.
- Return from the visual selection to its original retained source and Back,
  without inferring correspondence from order, labels or coordinates.
- Owned replacement/disposal, host resizing, keyboard access and bounded resource
  observations in the actual Qt host; a picture alone does not qualify the route.

Interaction views use domain-owned results and explicit coverage/method/units;
their equal importance in MolSysSketcher does not authorize Sabueso to calculate
interactions or import project conclusions as knowledge. Coordinated 2D/3D
selection also needs qualified mappings on the separate Viewer #368 surface.
Dependency admission, artifacts and concrete API receiving follow the provider
team's implemented contract; no speculative adapter is committed here.

## First actual Qt molecular-surface receiving

The [receipt](../evidence/interactive_sketcher_qt_checkpoint_20261116.json)
receives provider source `bda182df54091ebf0138695f22aed5ffeb4d3a5f` through its
public ESM entry in an isolated packed `0.0.0` diagnostic artifact. The unchanged
provider source is copied from an exact Git archive and built outside its
checkout with the existing pinned tools; no provider file or shared environment
is modified. This is a private tooling version, not publication or dependency adoption.

The existing Sabueso Qt window hosts two independent molecular views. **27 checks
pass over twelve frozen synthetic controls prepared by real RDKit**: rendered
label metrics, original context and declared atom/bond counts, exact selection
through pointer/keyboard, hover, actual wheel and drag, public pan/zoom/fit,
resize/reparenting, failed replacement, stale generation refusal, contextual
export, disposal and fresh remount. Native QWidget and renderer captures record
light/dark views with each drawing's own original reference. Summed owned RSS
peaks at about **0.81 GiB** over **9.28 s**, with over 39 GiB host available;
this finite software-rendered control is not a throughput or comparative-memory claim.

The first launch omitted the established system Mesa driver path and aborted
before any drawing check. The receiving environment matching Sabueso's existing
graphics probes completes. That failed launch, an initial build from the wrong
working directory and the preliminary 23-check execution remain distinct records.
No provider rendering defect is inferred from the launch failure.

This first probe loads actual packed provider modules and frozen preparations;
it does not run the chemistry provider afresh, integrate the React Card workspace,
establish a source-Card/atom correspondence, or qualify Interaction View or 3D.
Its owned loopback developer server is not the product authenticated service.
All 954 tracked Sabueso runtime package files remain byte-identical to `2e5d1ca`.
The next step is a provider-supported, attributed preparation/module contract and
actual source-Card selection/source/Back receiving under #6, with admission and
delivery coordinated under suite #199. S4.3 and the main ledger remain partial.

## Historical source screening (superseded execution direction)

The remaining sections preserve the initial alternatives and their inspected
basis. Their proposed prototype order and D1–D3 are historical, not Sabueso's
current execution queue. Use the handoff above and the provider's living design
for new work.

### Original direction and boundary

The maintainer proposes a separate reusable **MolSysSketcher** component rather
than placing general 2D depiction in MolSysViewer's 3D core. Sabueso is the first
concrete consumer; BindingMT and PharmacophoreMT are prospective consumers, not
received integrations. The name retains the suite's full `MolSys` prefix.
The [living plan](interactive_implementation_0160.md) still owns Sabueso S4.3.
The shared ownership/evaluation proposal is
[MolSysSuite #199](https://github.com/uibcdf/molsyssuite/issues/199).

At that screening checkpoint this was a proposed comparison protocol, not a created or
registered repository, chosen engine, new dependency or implemented 2D product.
The earlier [Viewer #387](https://github.com/uibcdf/molsysviewer/issues/387)
records the consumer need; its ownership direction needs the separate suite
proposal. Supported 3D embedding/current-model work stays under
[Viewer #368](https://github.com/uibcdf/molsysviewer/issues/368).

## Chemical science and visual scene are separate layers

The proposed division is:

| Responsibility | Proposed owner |
| --- | --- |
| Molecular model, chemical interpretation, scientific operations and explicit atom/index mappings | MolSysMT and its supported chemical providers, including RDKit; inventory actual public capabilities before adoption |
| Specialized interaction or pharmacophore definitions/results | The relevant domain component; drawing a feature does not transfer its scientific ownership |
| 2D scene, overlays/shapes, selection, navigation, presentation state, events and supported embedding | MolSysSketcher; the original existing-toolkit hypothesis is superseded by the owned-scene design above |
| Card/source knowledge, original assertions, conflict/ambiguity and investigator navigation | Sabueso |
| 3D molecular representation and its existing scene | MolSysViewer, with explicit mappings for any coordinated 2D/3D selection |

RDKit can provide chemical characterization and graphical resources even if
another toolkit supplies the interactive view. Reuse supported scientific tools
through their owner rather than putting a new descriptor/feature engine inside
the sketcher. Possible inputs include a chemical graph, a generated 2D layout,
source stereo declarations, molecule-level descriptors and explicitly indexed
atom/bond/feature results. Their actual supported provider routes remain to be
qualified; this proposal does not claim that every RDKit API already has a
MolSysMT facade.

The [RDKit feature reference](https://www.rdkit.org/docs/RDKit_Book.html#the-feature-definition-file-format)
and [partial-charge API](https://www.rdkit.org/docs/source/rdkit.Chem.rdPartialCharges.html)
illustrate the scientific-provider role. Choosing a different visual toolkit
does not require giving up those resources. Their comparative scientific coverage
and actual suite exposure still need an inventory; renderer choice alone does
not settle which provider is best for every characterization.

For example, a provider may supply calculated atom charges, a molecule descriptor
or domain-owned donor/acceptor features; the sketcher displays a color scale,
labels or regions. Preserve method, parameters, tool/version, input/state and
applicability. Physical quantities retain their value/unit records. Unknown
parameters and failed computations must not become a numerical zero. Atom-level
contributions, molecule-level values and group features keep their distinct scope.

Two transfer routes should be tested rather than assumed:

- Give the renderer a declared chemical graph and existing RDKit-generated 2D
  coordinates, retaining the input layout where requested.
- Use an RDKit SVG depiction as a base layer under a controlled scene/overlay
  surface, if the candidate supports exact anchors and hit testing.

The graphic engine may need an internal chemical representation. It must not
silently become another scientific authority, normalize the input differently
or compute substituted properties. Atom order, canonical SMILES, matching element
labels and drawing coordinates do not establish cross-engine correspondence.
Keep exact model/input generation and explicit atom/bond mappings; reject stale
events after replacement/reindexing. A changed layout updates visual transforms;
a changed chemical graph invalidates applicable scientific results.

Drawing coordinates are layout, not measured 3D geometry. Reusing a 2D depiction
does not generate or validate a conformer. Calculated overlays remain separate
from source assertions and do not silently enter a Sabueso Card as source facts
or project Evidence.

## What the reusable component should add

Reuse a molecular layout/rendering toolkit. Keep the suite-owned layer small:
host-independent scene composition, stable selection/event context, optional
Python access and an embeddable web surface. Prototype generic circles, arrows,
regions and labels attached to exact atoms/groups, with theme/style controls and
application-defined interactions. Domain consumers supply the scientific meaning
of those shapes and tooltips.

Selection, hover, zoom/pan and annotations are required for exploration. Chemical
editing is a separate explicit capability; the name Sketcher leaves room for it,
but Sabueso starts in a mode that preserves its original molecular declaration.
Hiding editing buttons alone is not proof of a read-only contract.

Prefer public extension hooks and a bounded adapter. Retain source access and
license-compatible modification as an escape route; measure the patch and
maintenance burden if private hooks or a fork are needed. An open-source label
alone does not demonstrate a stable extensibility API. Prototype alternatives
do not require shipping or maintaining all engines in the final product.

## Source-screened candidates

The maintainer's expanded candidate list is an inventory, not an executed
ranking. RDKit as chemical support is compatible with selecting a different
visual/interaction toolkit. WASM by itself does not establish identical versions,
options, supported APIs, atom indexing or chemistry with the Python backend.

| Candidate | Inspected basis | Question for the prototype |
| --- | --- | --- |
| RDKit.js / RDKit drawing | Official [RDKit.js documentation](https://github.com/rdkit/rdkit-js/blob/master/readme.md) describes MinimalLib/WASM and SVG/canvas drawing; high-level UI remains application work. The actual engine/build source is [RDKit MinimalLib](https://github.com/rdkit/rdkit/tree/master/Code/MinimalLib) | Use as a chemical/depiction reference. Measure how much scene/interaction code would remain ours before considering it a complete visual foundation |
| Butlerov | Source [e4e64ae4](https://github.com/eizemazal/butlerov/tree/e4e64ae461832ce63bfeb5ff260ac8501edbac80/packages/core) supplies a TypeScript/Konva editor; its package declares Konva as a runtime dependency and MIT licensing | Test custom layers/shapes, nonmutating selection, stereo/input scope, import/export maps and supported lifecycle; TypeScript and a small dependency list do not prove chemical completeness or low runtime cost |
| Kekule.js | The [viewer tutorial](https://partridgejiang.github.io/Kekule.js/documents/tutorial/content/chemViewer.html) separates interaction and editing controls. Source [336b6271](https://github.com/partridgejiang/Kekule.js/blob/336b6271b9a394b7cc8a48ec0aa12f7d85167a27/src/render/2d/kekule.render.renderer2D.js) contains rendering primitives/registration | Test a maintainable third-party extension route, exact bindings and portable embedding; library age or default appearance alone is not a rejection criterion |
| Ketcher / Indigo | [Ketcher](https://github.com/epam/ketcher) provides an embeddable editor and a standalone Indigo-backed route | Receive a supported exploration-only mode and custom scene extension; retaining RDKit science does not make the renderer's chemical model automatically equivalent |
| OpenChemLib.js | Source [a365da1d](https://github.com/cheminfo/openchemlib-js/blob/a365da1d195d55cc942d40561be179ddb6301efb/lib/index.d.ts) provides molecular/SVG APIs and CanvasEditor. readOnly suppresses user interactions; editor actions mutate the supplied model. The JavaScript distribution is built from Java with GWT | Test a selectable nonmutating scene and modification/build effort rather than assuming editor readOnly supplies interactive exploration |
| SmilesDrawer | The [official drawing API](https://reymond-group.github.io/smilesDrawer/getting-started/) provides SVG drawing and atom highlighting | Consider a depiction-focused alternative. Measure required scene/picking extensions and resource use; fastest/lightest claims are unqualified |
| ChemDoodle Web Components | The [published licensing route](https://web.chemdoodle.com/installation/license) offers GPLv3 or proprietary licensing | Review exact artifact/redistribution/branding terms and extension scope before adoption; no legal compatibility conclusion or proprietary purchase is made here |
| JSME | The [project](https://jsme-editor.github.io/) is distinct from Kekule.js and supplies a molecular editor | Inspect actual source/build accessibility and supported interaction/extension scope separately; do not inherit a judgment from a combined aesthetic category |

### Bounded prototype order

Keep RDKit/MolSysMT as the proposed common scientific reference, subject to
actual supported API receiving. Begin interactive prototypes with **Butlerov and
Kekule.js**, because their inspected source exposes concrete scene/graphics
mechanisms worth testing. Add **Ketcher/Indigo** only if its source/API screening
justifies a third comparison. This order is an architectural hypothesis, not a
winner or a runtime/chemical-quality ranking. The suite owner may replace a
candidate after the first controls.

Use a bounded RDKit depiction as a reference, without building a fourth full
application. Retain OpenChemLib.js and SmilesDrawer as alternatives if required
capabilities or integration cost justify substitution. Final scientific results
still carry exact methods/definitions, versions, input mappings and limitations;
"same RDKit" is not a conformance test.

Repository/license inspection is preliminary. Final chosen artifacts, optional
dependencies, licenses, source/build identity, consumed API minima and Python/
browser compatibility need their own receiving. No packages have been installed
or adopted for this design review.

## Trial stages and acceptance

| ID | State | Observable result |
| --- | --- | --- |
| D0 | done | Source inspection, ownership proposal, science/scene split and comparison criteria recorded; no executed engine claim |
| D1 | todo | Two or three bounded prototypes use the same minimal host, supplied molecule and declared interaction path; record all runtime versions and limits |
| D2 | todo | Receive chemical fidelity, indexed selection, anchored shapes, redraw/resize, replacement/stale events, disposal and one source-linked Sabueso journey; capture actual native output |
| D3 | todo | Select a primary engine and the minimum suite-owned layer; record tradeoffs, patch burden and remaining gaps; decide component admission/repository and qualify the initial consumer API |

Start each prototype with one exact declared molecular input: show it, zoom/pan,
select an atom/group, draw an anchored shape, change its style, emit a bounded
event and return to the original source. Repeat with a replacement input and
retire the old scene. No network or hidden scientific preparation merely to draw.

Then use the same public small molecule, declared stereo pair, charged/salt
example, isotope/explicit-hydrogen case, congested or macrocyclic example and
invalid/unsupported input. Preserve original bytes, atomic/bond scope, visible
ambiguity and failures. Compare fixed supplied layout and engine-owned layout
separately. Receive a public calculated-property overlay with its exact method,
units and mapping, while keeping it distinct from retained source assertions.

Assess visual legibility with the maintainer, extension effort, mapping/event
correctness, read-only enforcement, accessibility, host portability, resource
use, lifecycle and reproducibility. Screenshots alone cannot qualify interaction,
chemical fidelity or ease of modification. Record supported hooks versus private
patches and the quantity of suite-owned glue; reject a candidate that requires
rebuilding its chemical renderer to satisfy the basic use case.

Use conservative bounded sequential runs first. Select only one production
engine unless a real consumer capability justifies more; keep an internal
adapter boundary that permits later replacement. Actual BindingMT/PharmacophoreMT
adoption, supported platforms, publication and full 0.16.0 acceptance remain
separate from this evaluation.
