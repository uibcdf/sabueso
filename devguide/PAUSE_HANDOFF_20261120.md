# Maintainer pause and restart — 2026-11-20

**Resumption recorded on 2026-11-23.** See
[CHECKPOINT](CHECKPOINT.md#development-resumption--2026-11-23) for the active task.
This handoff records the November 20 pause, recovery and retirement.

The maintainer requests a pause after receiving the Forgejo workspace and
cleaning reviewed legacy scratch. Product implementation stops here. Resume
only when the maintainer asks; no polling, provider adoption, CI dispatch,
release or package publication is scheduled by this handoff.

**Later maintenance on the same date:** the maintainer explicitly authorizes
retiring the complete old checkout, accepts impact on the deprecated
`molsyssuite@uibcdf_3.14` environment and exceptionally waives protection of the
identified old sessions. The old directory is now removed. The
[retirement receipt](evidence/legacy_retirement_checkpoint_20261120.json) records
fresh file/Git receiving and post-removal application checks. This maintenance
does not resume product implementation.

## Where to restart

Read [CHECKPOINT](CHECKPOINT.md), this handoff, the
[living 0.16.0 plan](pending_proposals/interactive_implementation_0160.md) and
the [MolI Git operations guide](https://git.uibcdf.org/MolI/MolI-git/src/branch/main/MOLI_GIT_GUIDE.md).
Use `~/repos@MolI/sabueso`, its private Forgejo `origin`, and **`MolI_dev@3.14`**.
Verify `git status --short --branch` and the push URL before any future push.
GitHub remains unavailable and must not be contacted during this pause.
Historical issue numbers and unavailable author records retain their meaning
in [ISSUE_TRACKING](ISSUE_TRACKING.md). New work continues under
[Forgejo Sabueso #124](https://git.uibcdf.org/MolI/sabueso/issues/124).

The environment's editable sources are under `repos@MolI`. If a tool session
inherits an older activation, use
`conda run --no-capture-output -n MolI_dev@3.14 python ...`. For graphical use,
activate that environment and run `python -m sabueso.explorer` with an explicit
owned output directory and a graphical session. The prefix under
`build/explorer-development/` remains a separately received historical cohort;
its helper deliberately selects that prefix rather than the routine environment.

## Code and local resource continuity

Forgejo merge `da861abcbd4deea5080d9dce89472db175eefe3f` retains both unpublished
legacy commits (`5fc23eb5` and `c550efb7`) and Forgejo's issue inventory. Cleanup
record `6defd01b3b1d058ccc65e89dd8ed59b88a8922e9` adds its verified retention state.
The pause commit changes documentation only; the final SHA/origin readback is
recorded locally in `recovered_work/pause-checkpoint-20261120-1/final-state.json`.

The [migration handoff](FORGEJO_HANDOFF_20261119.md) and its
[receiving record](evidence/forgejo_relocation_checkpoint_20261119.json) account
for 133,567 selected payloads, about 20.59 GiB. The pre-pause audit checks all
133,476 regular files and 91 literal symlink targets against that inventory;
only the previously declared active ownership descriptor is intentionally rebound.
This metadata check complements the original complete SHA-256 receiving; it is
not a new full-payload rehash.

A supplemental local archive now also receives the eight saved originals kept
inside legacy scratch, four diagnostic source files, three retained executable
reference files and ten historical packaging-metadata files: **25 original-path
bindings**. Its immutable objects are stored under
`recovered_work/legacy-retained-originals-20261120-1/objects/`. The adjacent
`manifest.json` maps each original relative path to its object, byte count and
SHA-256. Identical bytes may share one immutable object. Every object is verified
after copying; producer paths and source files remain unchanged. The
[pause receipt](evidence/pause_checkpoint_20261120.json) binds this archive and
the remaining-resource audit. No unreviewed project input remains solely in
the legacy tree outside the independently received Git/provider sources;
reproducible root version/packaging metadata is explicitly accounted for.

Eighty-eight historical pytest `*current` aliases retain their literal old
targets and are now dangling after retirement. They are producer diagnostics,
not application entrypoints. Use direct retained paths or the supplemental
archive manifest when inspecting artifacts. Routine application receiving does
not rely on these aliases. Do not retarget them to make old provenance appear
to have been produced at the new path.

**Git cleanliness is separate from local-data backup.** All tracked code,
documentation and sanitized receipts are committed and pushed to Forgejo.
Fixtures with local-only delivery, private local material, archives, manifests,
diagnostic payloads and reconstructed dependencies stay ignored here. A fresh
Forgejo clone alone does not restore those resources. Preserve their local
ownership/retention records and arrange appropriate backup before retiring this
workspace. Do not upload private payloads as part of an ordinary Git push.

## Legacy cleanup and retention

The [cleanup receipt](evidence/legacy_cleanup_checkpoint_20261120.json) records
all **672** reviewed disposable targets removed without failures: about
**63.86 GiB of logical file data**. The pre-pause check verifies those targets
remain absent. At that checkpoint, legacy source/Git and protected records were
retained. The later full retirement supersedes the old-directory-presence state:
useful files and provider material were verified against their current copies,
and both locally present Git metadata stores were archived before removal.

The supplemental archive closes the identified original-file gap in the current
workspace. Retirement additionally preserves both old local branches under
`refs/archive/legacy-sabueso-20261120/heads/` in this clone and the complete locally
present Git metadata in two ignored tar archives beneath
`recovered_work/legacy-retirement-20261120-1/`. This preserves draft/dangling
objects that were not in the canonical main history; draft code is not merged
or published by retirement. Raw Git configuration/objects stay private locally.
The current Git database passes full integrity checks and borrows no objects
from the removed tree. No process was signalled. Existing migration, cleanup
and pause receipts retain their original epochs; future archive retirement
requires the recorded history/backup review.

## Verified state and next work

The routine cohort passes 215 selected application/launcher cases, 29 normal-close
Qt checks and inert reopening of the genuine pre-change workspace. After legacy
cleanup, all 56 public TcTIM/1TCD Qt/MolSysViewer controls pass again, including
two runtime reopen cycles, independent-view survival and source/Back/position.
Graphics are software rendered and Card/model correspondence remains explicitly
unestablished. These results retain their actual producer/source bindings.
The pause closeout adds archive/inventory/hash and documentation checks, without
repeating unrelated suites or claiming hosted, installed-package or native
Windows/macOS qualification.

The 0.15.0 functional milestone remains accepted with delivery separate. The
0.16.0 ledger remains **20 done / 11 partial / 2 todo**. On resumption, first scope
the proposed second read-only reference view: each view retains its own original
revision, source/Back, trail and Deck occurrence. Define persistence and resource
bounds before implementation. No second view has been implemented in this block.
Receive actual implemented MolSysSketcher/Viewer contracts through their existing
handoffs when available; preserve scientific ownership and identity refusal.
Human observations, workload/platform decisions, mapped 3D, product 2D and version
acceptance stay open. Future candidate receiving still owes its applicable
exact-source CI/governance and installed/platform gates. This documentation-only
pause checkpoint uses `[skip ci]`; it does not resume GitHub or waive those gates.
