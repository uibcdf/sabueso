---
summary: Expose complete-workspace save status and protect normal Qt closing without blocking owned shutdown.
issue: uibcdf/sabueso#154
status: open
opened: 2026-11-16
verification: implementation_checkpoint
area: [human-exploration, persistence, lifecycle]
---

# Workspace save status and normal closing

This implements the first [provider-independent increment](interactive_implementation_0160.md#provider-independent-next-block).
The application now distinguishes an empty workspace, a complete workspace last
saved or opened unchanged, and readings/navigation not covered by that save.
The status concerns the application session, not scientific truth or file backups.

## Researcher-visible behavior

A normal Qt window close checks the service's current state. Unsaved work offers
**Cancel closing**, **Close without saving**, or **Save workspace and close**.
Cancel retains the original reading and restores the initiating keyboard control.
A failed save leaves the window and unsaved status available for retry. A complete
successful save permits closing; an unchanged original workspace or empty window
needs no user choice. Saving a Card/Deck reading alone does not save the complete
workspace's query/history context and does not clear its unsaved marker.

A pending source query or unopened result gets an explicit discard warning.
Saving before closing includes only the already opened readings and query
history; it neither waits for nor adopts the pending answer. Automatic query
adoption pauses while close confirmation is active. Canceling closing permits
ordinary query handling again. With no service available, save is disabled and
the user can keep the visible reading or explicitly close without saving.

## Protect file-picker replacements

**Open Card**, **Open Deck** and **Open reading** check the current workspace
after file selection. A dirty workspace offers **Save workspace and open**,
**Open without saving** and **Cancel opening**. Cancel returns keyboard focus
to the picker button. Discard is permission to replace the current workspace
once the selected file passes validation. A rejected upload leaves the reading,
its navigation history and the temporary reference visible. A failed save
allows retry or cancellation before the upload starts.

Empty and saved workspaces proceed directly. The guard reads current service
revisions after issued operations finish. The file routes still check those
revisions at admission. Pending source results stay available separately, with
automatic adoption paused while the decision or upload is active. A ready
result from the previous reading can be opened explicitly after replacement.
A complete save retains its original readings and history on disk. A pinned
reference stays temporary and clears after successful file replacement.

The [local receiving record](../evidence/interactive_workspace_replacement_checkpoint_20261124.json)
binds the Qt close and replacement controls and selected native regressions.

## Protect reopening in place

**Reopen saved** and **Reopen workspace** use the same unsaved-work guard.
The user can save the complete workspace first, reopen without saving or
cancel. Cancel and refused files preserve the visible reading, history and
temporary reference. A clean workspace can reopen directly.

**Reopen saved** binds the native Card or Deck reading to its current revision.
**Reopen workspace** retains the selected workspace filename through the
confirmation and any preceding save. The service recognizes its latest and
immediately previous completed workspace saves and validates the selected
file against its original digest. A save before reopening remains the latest
workspace on disk and can be opened from the same window. A pinned reference
clears after successful reopening, as it does after a successful upload.

The [reopening receiving record](../evidence/interactive_workspace_reopen_guard_checkpoint_20261124.json)
binds the selected native tests and actual Qt journeys.

## Explain when the Sources branch cannot be saved

The workspace bar and the close and replacement dialogs show a reason when
the service can establish that a Sources branch lacks original explanation
or link closure. The current branch points the user to Back. A blocked
branch retained by a previous query points to that query and its trail.
The workspace remains marked unsaved, and reading and cancellation remain
available. The save controls become available again when the user leaves
the blocked branch.

The prepared reader uses the already verified source binding. The complete
reader recognizes the same literal Sources operation and original closure.
Direct save requests recheck the reason before touching output files.
The writer retains its normal checks for other kinds of save failure.

On the original public researcher workspace, Linux Qt showed the notice
about 0.2 s after selecting Sources with either reader. Both runners still
opened the same ChEMBL assertion and cancelled close and file replacement
at the same point. Back enabled saving. The prepared-reader run saved
from the recovered Card overview and reopened that exact overview through
the picker. The original file remained byte-identical.

[Receiving record](../evidence/interactive_workspace_save_guidance_20261126.json)

## Recover the latest verified checkpoint

Start the Linux Qt application with `--experimental-recovery` and an output
directory. After the unsaved position settles, the service snapshots detached
workspace state and uses the portable writer to admit a private checkpoint.
The recovery worker publishes atomically after verification if the captured
position is still current. Navigation can continue during writing. The previous
checkpoint stays available while a new one is being prepared or when a reading
lacks save closure. The interface reports whether a checkpoint covers the
current position.

After an abrupt exit, launch with the same flag and directory. **Recover
workspace** runs complete original verification before adopting that checkpoint.
The restored workspace is marked unsaved. **Discard checkpoint** removes the
offered file. A rejected recovery leaves the current reading available. If the
launcher receives an explicit input, its normal opening proceeds while the
previous checkpoint stays available for a decision.

An owner-only directory and an exclusive SQLite lease keep two sessions from
publishing into the same recovery area. Recovery includes exact Card/Deck
positions, navigation and opened query history under the workspace contract.
Pending jobs and temporary reference, layout and model state have their usual
workspace scope. An explicit workspace save, accepted replacement or normal
close retires the active session's checkpoint. An unresolved checkpoint from
an earlier session remains available until a decision.

The launcher gives its reading service a private pipe for its lifetime. An
accepted normal close marks the pipe before shutting it. Abrupt host exit closes
the pipe and retires the service while retaining the latest published checkpoint.
The first receiver covers process exit on Linux Qt and uses the original
portable file unchanged. A position newer than the last completed checkpoint
remains unsaved.
[Recovery receipt](../evidence/interactive_workspace_recovery_20261130.json)

The 2026-12-01 Linux review prepared a checkpoint in an isolated public Deck
session and confirmed native process retirement. On Nauta the maintainer
reported reaching **Source statements** after recovery. The live reading
service confirmed the exact retained list, the P00648 Card pin and its Deck
occurrence. The workspace remained unsaved. The diagnostic wheel independently
recovered the exact 1BRS assertion before the same Back step.
[Linux review receipt](../evidence/interactive_0160_linux_functional_review_20261201.json)

## Operational boundary

One private service generation tracks accepted Card/Deck/original-file changes,
navigation and source-result adoption/return. Only successful complete-workspace
publication or admitted original-workspace reopening marks the generation saved.
Failed/stale actions leave it alone. Successful navigation conservatively marks
work unsaved even when the user later returns to a visually familiar page.
Scroll, hover, layout and molecular camera/selection are outside this generation.
No Card schema, saved format, assertion, unit or scientific verifier changes.

The authenticated `GET /api/workspace-state` takes the ordinary session lock and
reports only finite operational state/current revisions. It does not serialize
Cards or query sources. The frontend waits for already issued mutations before
checking clean status. The existing workspace publisher still verifies the full
native envelope and atomically creates its new output. An output-directory
failure now receives an ordinary storage diagnostic.

The thin native host requests a close decision from the portable frontend and
polls only while that close attempt is active. A missing/unresponsive frontend
falls back to a native cancel/discard question; no unknown state silently permits
closing. Callback generations prevent late replies from affecting a newer close.
SIGTERM/SIGINT explicitly invalidate callbacks and bypass the human question so
owned termination remains bounded. Normal accepted closing delegates to the
underlying WebEngine close handler before retiring the existing page/profile.

## Receiving and limits

The [receipt](../evidence/interactive_workspace_close_checkpoint_20261116.json)
binds source, the locally built diagnostic wheel/sdist, copied installed tests,
native Qt controls and actual resource observations. The source gate passes
215 cases and the copied installed gate passes 212; source and installed Qt
each pass 29 checks. Published pytest-receptor
1.2.0 records complete, integrity-verified streams; the shared development
receptor and shared environment are unchanged.

`devtools/workspace_close_journey.mjs` uses actual Qt close events, pointer controls,
an owned output obstruction, service loss and restart from the saved original.
Its optional frozen-client query control holds a synthetic latency fence, checks
the pending warning and cancellation, then saves the already opened reading
without adopting the pending result. Synthetic Cards assert no biological facts.
The receiver records owned process identities and waits a bounded cleanup window;
no foreign process is stopped. Actual Qt/software-rendered screenshots and DOM/focus checks
do not supply independent human understanding or native Windows/macOS acceptance.

Earlier failed controls remain evidence: an initial guessed title expectation,
an unfocusable test control, blocked signal shutdown, and a termination abort
leaving an owned child. Those executions are not passes. Callback invalidation
and the base close handler correction receive subsequent clean process retirement;
their individual contributions to that abort were not separately isolated.

The shared guard covers user-confirmed file-picker replacement, in-place
reopening and ordinary window close. The opt-in Linux checkpoint covers the
observed abrupt host exit. Provider operation and lifetime work continues on
Linux under partial S5.3. Native Windows/macOS and participant tests are
deferred. The main 33-row ledger remains 20 done / 11 partial / 2 todo.
Supported 2D/3D integration stays with the existing provider handoffs.
[Platform decision](../DECISIONS.md#defer-native-windows-and-macos-testing-2026-11-30)
