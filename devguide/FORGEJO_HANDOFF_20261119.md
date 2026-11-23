# Forgejo development workspace — 2026-11-19

**Historical handoff.** Development resumed on 2026-11-23. See
[CHECKPOINT](CHECKPOINT.md#development-resumption--2026-11-23) for the next task.
The [November 20 handoff](PAUSE_HANDOFF_20261120.md) records the retirement and
supplemental original-file archive. The transfer and cleanup facts below retain
their dated scopes. The [retirement receipt](evidence/legacy_retirement_checkpoint_20261120.json)
removes the old directory after verified preservation of its useful files and
locally present Git metadata.

The maintainer resumes internal Sabueso development in `~/repos@MolI/sabueso`,
with Forgejo as `origin` and **`MolI_dev@3.14`** as the routine Conda environment.
GitHub access and publication remain paused. Current Git/issue procedures are
owned by the [MolI Git operations guide](https://git.uibcdf.org/MolI/MolI-git/src/branch/main/MOLI_GIT_GUIDE.md),
also available in the sibling `../MolI-git` checkout. The
[2026-11-16 pause](PAUSE_HANDOFF_20261116.md) remains a historical checkpoint.

## Git continuity

The old checkout under `repos@uibcdf/sabueso` contains two commits after the
last locally recorded GitHub base `bf4fb0c`:

- `5fc23eb53b6b8aec66698328e5dce73c2fb7241a`: complete-workspace save status and
  protected normal Qt close, with its original receiving.
- `c550efb754b5af0a041041baa3216cd203b3523a`: the local pause/restart handoff.

Forgejo already contains `132c2ca66d647aa4fc0e4b0971614790be912553`, which adds
the issue-migration inventory on the same base. Integrate the two histories
without rewriting their commits/authorship or discarding that inventory. The
only content conflict concerns the developer-guide introduction, where both the
tracker guidance and the recovered work are retained. The current handoff then
supersedes the old operational pause for internal development.

The [receiving record](evidence/forgejo_relocation_checkpoint_20261119.json)
binds the actual parents, current source/environment, selected gates and final
local publication record. No comparison with live GitHub was made. Git network
operations use only the verified Forgejo origin; a local recovery bundle supplies
the unpublished commits. The later authorized retirement preserves old Git/source
and protected records through current copies and local archives, then removes
the old checkout.

## Local files and provenance

The selected transfer contains **133,567 payloads**, approximately **20.59 GiB**:
local frozen fixtures, protected originals, captured readings, useful diagnostics
and evidence, prepared public inputs, and the lock-matched frontend toolchain.
Every selected regular file is hashed against its source; symbolic links retain
their literal targets. **133,566 payloads remain at the same relative paths.**
One operational ownership descriptor is deliberately rebound to the new prefix;
its original bytes are preserved separately in the local receiving record.
Scientific originals, source assertions, units, frozen formats and producer
records are not rewritten to look as though they were generated at the new path.

Repeated pytest scratch, bytecode/cache directories, completed host-comparison
build inputs and absolute-path virtual environments are omitted from the copy.
They were left untouched during the November 19 transfer, with exclusion
roots/reasons recorded locally. The November 20 cleanup below retires selected
disposable paths. This selected handoff preserves the development inputs and
useful records. Private local material stays ignored and is never included in
the Git push or issue body. No source file is deleted by the transfer.

Detailed manifests and SHA-256 proofs are in
`recovered_work/forgejo-relocation-20261119-1/`, with an owner and review trigger.
Keep them local: inventories may contain private path metadata. The declared
37 local-only source inputs keep their existing rights/NOTICE and delivery scope.
The later retirement reviews the manifest and historical symbolic links, receives
all useful remaining files and Git metadata, then removes the old tree under
separate explicit authorization. Keep the current copies and local archives
through their recorded ownership/review triggers.

## Authorized legacy scratch cleanup — 2026-11-20

The maintainer authorizes removal of disposable resources from the old checkout.
The [cleanup receipt](evidence/legacy_cleanup_checkpoint_20261120.json) binds the
reviewed deletion plan, actual outcomes and retained-artifact checks. It removes
**672 planned targets**, containing about **63.86 GiB of logical file data**:
completed test scratch, Python/tool caches, obsolete comparison-build inputs,
nonproduct dependencies and retired environments. Tracked source and the legacy
Git head remain unchanged; provider sources, useful logs and copied originals stay.

At cleanup time, eight saved artifacts cited by tracked receipts remained in old
`pytest-scratch` roots. They were explicitly preserved at their original paths,
with about **2.44 GiB** of content and identical before/after hashes. Four retained
diagnostic source files and three kept-link targets also survive. A scratch name
or historical `--basetemp` argument alone is not a deletion decision. All 37
protected local-only fixtures remain unchanged in both checkouts.

The pre-pause closeout also archives these retained files and ten historical
packaging-metadata files into this workspace, with **25 original-path bindings**
and **22 immutable objects**. See the [pause receipt](evidence/pause_checkpoint_20261120.json)
and [local archive map](PAUSE_HANDOFF_20261120.md#code-and-local-resource-continuity).
These originals are no longer held only by the old checkout.

Raw plans, process-path observations and deletion logs remain ignored under
`recovered_work/legacy-cleanup-20261120-1/`, owned by Forgejo Sabueso #124. The
old tree was retained after the initial cleanup, then removed by the subsequent
authorized retirement. Its useful files and locally present Git metadata are
preserved here; original migration receipts describe their earlier epoch. Available
space is a shared-filesystem observation, not an attribution of every freed byte
to this cleanup. MolI-git #2 owns the reusable procedure follow-up.

## Routine environment

`MolI_dev@3.14` already installs Sabueso and participating components editable
from `repos@MolI`. Receiving checks their actual imports/metadata outside this
checkout, including the current MolSysMT/Viewer native and runtime cohort.

```bash
conda activate 'MolI_dev@3.14'
python -m sabueso.explorer --output-directory build/explorer-readings
```

Use the existing `--card`, `--deck` or `--reading` entry when supplying a local
input; an experimental model remains explicitly unestablished against the Card.
The launch needs a graphical session. This is a development route, not a public
package-installation claim. If a tool session inherits the previous activation,
invoke `conda run --no-capture-output -n MolI_dev@3.14 python ...` explicitly.

The old fixed provider cohort is separately retained under
`build/explorer-development/` for historical comparison. Its owned prefix uses
independent local provider copies and the exact previously received native
artifact; no missing historical GitHub blob is fetched to materialize its sparse
MolSysMT checkout. Its old metadata/build receipts keep their producer epochs.
The [fixed-cohort helper](pending_proposals/interactive_development_workspace_0160.md)
deliberately selects that prefix and is not the routine environment. Qualification
of one cohort does not qualify the other.

The restored code is received with the existing applicable offline application
gate and actual Qt journeys in `MolI_dev@3.14`. Published receptor streams,
module origins, native digests, failed controls and resource limits are recorded
in the receipt. The local tests do not supply hosted CI, native Windows/macOS,
independent human acceptance, supported mapped 3D or production 2D acceptance.
Existing candidate/CI recovery remains due under its established scope;
intermediate `[skip ci]` commits do not replace those gates.

Current receiving passes **215** application/launcher cases, **29** actual
normal-close checks and independent inert reopening of the genuine pre-change
workspace. The public TcTIM/1TCD molecular journey adds **56** actual Qt checks:
source/Back, scroll/focus, retained camera, layout and two runtime reopen cycles,
with an independent second view. This is software rendering and does not establish
Card/model correspondence. The earlier normal-close synthetic Card was unsuitable
for the source-rich journey; its failed attempt remains visible in the receipt.
Xvfb was absent from the new environment: four exact cached Conda
packages were added without replacing existing packages. An initial startup
failure and an offline solver attempt that selected uncached versions remain
recorded; neither is counted as an application pass.

The reusable workspace-handoff improvements are proposed to
[MolI-git #2](https://git.uibcdf.org/MolI/MolI-git/issues/2). Raw inventory and
private local material are excluded from that report.

## Tracker and next product work

Use [Forgejo #124](https://git.uibcdf.org/MolI/sabueso/issues/124) for new internal
explorer work. It is a new continuation, not an imported replacement for the
inaccessible GitHub threads. [ISSUE_TRACKING](ISSUE_TRACKING.md) retains the exact
source-to-destination mapping and recovery inventory. Do not reinterpret an old
GitHub number as a Forgejo number or recreate missing author/comment history.
The deferred normal-close report is delivered through this forward-looking
thread; recovering its original GitHub context remains a later task.

The accepted 0.15.0 functional milestone and its unpublished delivery state stay
separate from the 0.16.0 explorer. The plan remains **20 done / 11 partial /
2 todo**. Next scope two separate read-only Knowledge views, each preserving
its original revision, source/Back and Deck occurrence. No second reading view
is implemented by this relocation. Provider surfaces, actual researcher review,
workload/platform choices and final version acceptance remain open under the
[living plan](pending_proposals/interactive_implementation_0160.md).

Keep the owned prefix, caller readings and ignored originals until their stated
review triggers. Owned installation/build/test scratch can retire after receiving;
protect active sessions, shared environments, sibling sources and caller outputs.
