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

In the Card overview, choose **Open interaction preview**. **Open retained
1BRS reference** opens the original assertion. Back returns to the same live
preview. Closing the preview, choosing a different occurrence or reopening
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
