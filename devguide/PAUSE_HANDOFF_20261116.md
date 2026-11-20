# Local pause and restart handoff — 2026-11-16 UTC

**Superseded for current internal operations, 2026-11-19.** The maintainer has
resumed work through Forgejo and `MolI_dev@3.14`. Use the
[current workspace handoff](FORGEJO_HANDOFF_20261119.md). GitHub remains unavailable;
the pause instructions and observations below preserve the 2026-11-16 snapshot,
not a requirement to wait for GitHub before continuing internal development.

**Execution is paused at the maintainer's request because GitHub access is
unavailable.** Finish only this local handoff, then stop development. Do not
attempt push/fetch/pull, remote probes, GitHub API/`gh` calls, issue updates,
workflow dispatches or publication while paused. Do not automatically test
whether access has recovered. Wait for the maintainer to resume work explicitly.

This is an operational checkpoint, not a change to the accepted product scope,
component ownership or permanent contributor policy. No runtime changes or new
scientific/GUI test runs are part of preparing this handoff.

## Exact local state

| Item | State at pause preparation |
| --- | --- |
| Branch | `main` |
| Last implementation commit | `5fc23eb53b6b8aec66698328e5dce73c2fb7241a` — `Protect explorer closing with workspace save status [skip ci]` |
| Previous plan commit | `bf4fb0c25264b9269c0fbd6113923dec30779520` |
| Locally cached `origin/main` | `bf4fb0c25264b9269c0fbd6113923dec30779520`; read from local Git only, not a verified current remote state |
| Interrupted push | Started before the pause instruction; no successful update for `5fc23eb` is recorded in the local tracking ref. No matching Git push/transport process was running during the local pause inspection. Its remote outcome is unconfirmed; do not retry during the pause |
| Working tree before this handoff | Clean; the implementation is committed, not left in scratch or a stash |
| Pause documentation | A separate local-only descendant commit; its exact final SHA and clean state are recorded in the local receipt below |
| Version authority | Source/artifact hashes and their recorded epochs. Editable installation metadata is not a release or a substitute for the source SHA |

The final local record and recovery bundle live under
`recovered_work/checkpoint_recovery_20261106/pause-checkpoint-20261116-1/`:
`final-state.json` records the documentation commit; `local-checkpoint.bundle`
preserves commits after the cached `bf4fb0c` base. This incremental bundle needs
that base history and does not include ignored local resources. It is a local
recovery aid, not evidence that anything was pushed or a replacement for keeping
the whole workspace.

## What is implemented and verified

The latest [normal-close increment](pending_proposals/interactive_workspace_close_0160.md)
implements complete-workspace save status, normal-close save/discard/cancel,
failed-save retention/retry, unchanged original/empty closing, pending-query
exclusion and bounded owned signal shutdown. It changes the optional application;
Card schemas, native original formats, scientific rules and provider code remain
unchanged. Crash recovery, guards before every replacement/reopen and external
saved-file deletion monitoring are not implemented.

The [immutable implementation receipt](evidence/interactive_workspace_close_checkpoint_20261116.json)
records **215 source cases**, **212 copied installed cases**, and **29 actual Qt
checks each from source and a noneditable diagnostic wheel**. The source Python
gate preceded the final Qt shutdown correction; final installed and native Qt
receiving bind the corrected runtime. Complete published-receptor 1.2.0 streams
have valid integrity. Four expected frozen-source warnings remain explicit.
Earlier failures, including the termination abort and test-expectation mistakes,
are retained and do not count as passes.

All **954 package files** agree across source/wheel/sdist/install at that artifact
epoch. The genuine pre-change workspace remains byte-identical and reopens with
its original source/content/Back behavior without Cards, queries or GUI providers.
Final native receivers leave no owned running descendants. About **291.53 MiB**
of owned disposable scratch was removed; useful development resources remain.
No candidate, public package, release/tag, hosted CI or independent human
acceptance is implied. The diagnostic artifact's `0.14.0+306.gbf4fb0c.dirty`
identifier is not a published 0.15.0/0.16.0 version.

## Retained environment and local resources

The [checked explorer workspace](pending_proposals/interactive_development_workspace_0160.md)
remains at `build/explorer-development/`. Its local `check` passed during pause
preparation. It owns editable Sabueso from this checkout and fixed MolSysMT
`b8c7984748f2ca87d19911f4cc3bf63b688d3641`, with native digest
`c8f907c0feafbec6fd9f68b83b9aa521c70e489307315dc98d8f5789ed38108a`.
Viewer remains at `0dcdd6ce574d3c99483480cb38c16c1e3cc4782f` in the received
cohort. Full support/dependency pins are in [the cohort](../devtools/explorer_cohort.json).

Editable Sabueso distribution metadata in this owned prefix still reports its
installation epoch, `0.14.0+305.gbe001b1`; imports use the current local checkout.
No reinstall or shared-prefix mutation was performed for this pause. Before a
future qualification, refresh metadata only in an authorized owned prefix if
needed and recheck origins. The shared-prefix/canonical migration pause under
MolSysSuite #82 remains separate; #175's closure did not migrate that prefix.

Preserve these resources when backing up or moving the checkout:

- `.git/`, including the local implementation and pause commits.
- `build/explorer-development/`, its `workspace.json`, `OWNERSHIP.json`, provider
  source and compiled extension; preserve any caller-created `readings/` too.
- `recovered_work/`, especially the latest `interactive-workspace-close-20261116-1`
  artifacts/logs/negative controls and the pause record. These are ignored by Git.
- Existing protected originals, `temp_data/` and migration manifests described in
  the [workstation handoff](WORKSTATION_HANDOFF_20261106.md). Preserve confidentiality;
  do not add private migration/pilot material to tracked documentation or bundles.
- Participating sibling checkouts used by editable dependencies. They remain
  owner-controlled and are not backed up by the Sabueso bundle.

Do not bulk-clean ignored paths. A normal clone does not reconstruct this local
state. The prefix is qualified on this machine only; a new machine/cohort needs
provisioning and actual receiving rather than copying a qualification claim.

## First actions after the maintainer resumes work

1. Read this handoff, [CHECKPOINT](CHECKPOINT.md), the
   [living plan](pending_proposals/interactive_implementation_0160.md) and its
   [twenty-journey inventory](pending_proposals/functional_inventory_review_0160.md).
   Keep the accepted 0.15.0 functional milestone separate from delivery and the
   ongoing 0.16.0 product work.
2. Inspect local state and the retained cohort before changing anything:

   ```bash
   git status --short
   git log -3 --oneline
   python devtools/explorer_workspace.py check
   ```

   These are local checks. A changed provider/check refusal needs owner review;
   do not reset sibling sources or silently fall back to shared Python.
3. Only after GitHub use is explicitly resumed, reconcile the actual remote state
   with the preserved local commits. The old tracking ref is not proof of remote
   absence/equality. Preserve local history and complete ordinary coordination
   before sending the deferred update below.
4. Resume the independent queue at **scoping two separate read-only Knowledge
   views**. Keep a reference reading visible while another is explored, each with
   its original revision, source/Back and Deck occurrence. Decide the first
   bounded pin/navigation behavior, persistence boundary and resource limit
   before implementation. This is proposed, not implemented or a new mandatory
   0.16.0 requirement. Reuse native readers; do not create a comparison engine or
   infer molecular identity.
5. Review existing public scientific journeys and obtain real human observations
   using the [prepared kit](pending_proposals/interactive_researcher_review_0160.md).
   Human fields remain `not_reviewed`; automated Qt checks do not replace them.

The ordinary graphical launch on the retained machine, **after resumption**, is
`python devtools/explorer_workspace.py run -- --output-directory build/explorer-development/readings`.
This is a source-development route, not a public installation recommendation.

## Provider, acceptance and reporting queue

The main ledger remains **20 done / 11 partial / 2 todo**. The independent queue's
normal-close increment is done at its bounded scope; the reference view is next.
S5.3 remains partial. The pause neither completes nor defers accepted requirements.

| Remaining work | Owner and next actual receiving |
| --- | --- |
| Source-bound 2D | MolSysSketcher #6 and MolSysSuite #199: supported attributed preparation/module, exact input/atom/bond mapping, lifecycle and actual Card → selection → source → Back. The separate team owns rendering; receive Interaction View separately with domain-owned results |
| Source-bound 3D | MolSysViewer #368: supported current-model/index/occurrence/event identity and nonempty bidirectional selection. The working experimental model still says correspondence not established |
| Wider sessions/platforms | Sabueso #154/#153/#112: agreed workloads, broader native receiving and remaining provider lifetime/scene semantics. Existing finite observations remain scoped |
| Human/scientific decisions | Actual researcher observations, #192 aggregation semantics and #194 macOS scope; 0.15.0 exceptions do not automatically close 0.16.0 decisions |
| Exact final validation/delivery | Full offline/candidate/hosted/platform recovery under existing owners, then functional/version/release decisions only within their authorizations. `[skip ci]` checkpoints do not complete these gates |

The latest close increment has **not been delivered as an issue update**.
Its exact local draft is
`recovered_work/checkpoint_recovery_20261106/pause-checkpoint-20261116-1/issue154-close-update-draft.md`.
After access/work resume and code reconciliation, review the existing own
consolidated #154 comment `6881055226` before updating it; its last locally
recorded body covers `bf4fb0c` and the earlier workspace/provider scopes. Preserve
concurrent edits and consolidate rather than adding repetitive reports. This
pause defers delivery; it does not publish a remote draft or require a new issue.
Do not query any provider issue now to check for newer progress.

Shared-resource precautions remain in force on resumption: inspect the actual
host/allocation/load/available RAM/swap/pressure first, preserve at least 20% RAM
and the established 16 GiB host-available floor, use bounded observed executions,
and stay within eight workers/CPUs and 10 GiB aggregate owned RSS unless the
maintainer changes that budget. Slurm is not assumed operational. Never interfere
with another user's jobs to meet a local target.
