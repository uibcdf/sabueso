# Interim recovery of Sabueso issue context

**Proposed on 2026-11-23.** Restore enough technical and decision context to
continue work in Forgejo while GitHub access is paused. Use the
[migration inventory](ISSUE_TRACKING.md#historical-references-awaiting-recovery)
as the record of missing original material and the
[MolI Git operations guide](https://git.uibcdf.org/MolI/MolI-git/src/branch/main/MOLI_GIT_GUIDE.md)
for the eventual import.

## What survives

The November 19 migration verified 123 issues and 344 comments in Forgejo.
The inventory records 53 further issue references, four unclassified references,
nine gaps in numbering and 188 comments pending on 17 already imported issues.
At least 22 of the 53 issues have a local developer-guide document whose
metadata explicitly names the original issue. Those documents establish
technical context and sometimes a recorded decision or test result. The
inventory still needs the original GitHub metadata to establish authorship,
thread completeness and original status.

The local material currently supports the following attributions:

| Material | Verified examples | Use during the pause |
| --- | --- | --- |
| Initial body with publication readback or a captured issue response | #192 ligand flag aggregation, #193 typed comparison and #194 macOS qualification | Carry the exact report and its date into triage; pair it with the subsequent decision and latest verified implementation status |
| Published comment with local body or readback | #148 Card exploration, #153 Deck semantics, #154 interactive application and #158 protein context; also #166 and #167 | Recover decisions or evidence from each identified comment. Record its source URL and ID when available |
| Draft and independently documented implementation | #197 Deck envelope format admission | Summarize the fix and link its receiving record. Keep the draft attribution until its published wording can be verified |
| Technical reference or guide only | For example #173 assembly scope and #186/#188 measurement review | Date the summary to the available evidence, then check any present-day work against the current scope |

## First batch

The November 23 Forgejo inventory has 124 Sabueso issues, including the existing
explorer continuation. A title check found no dedicated thread for #192, #193 or
#194. Check the tracker again before opening any follow-up and reuse a matching
owning issue where available.

| Historical GitHub issue | Disposition to apply | Source and next observable result |
| --- | --- | --- |
| #192 — Order-dependent ligand investigation flags | First proposed dedicated continuation | Use the [reproduced defect](pending_bugs/ligand_investigation_flag_ordering.md) and the recorded 0.15.0 deferral. Keep the grouped crossing explanation and ligand-site findings distinct. Before deciding a change, agree the semantics for positive, negative and unknown declarations and add permutation and original-reader controls. The decision for 0.15.0 schedules a fresh review for a later release |
| #194 — Deferred macOS qualification | First proposed dedicated continuation | Use the [current prospective support exception](pending_proposals/macos_support_exception.md) and [measured capacity receipt](evidence/macos_capacity_observation_20261112.json). Record the affected release scope, the review before each candidate and the acceptance criteria for a feasible Apple Silicon route. The previously considered 16 GiB machine was a capacity option. Record any central registry follow-up with its owning project |
| #193 — Typed values and duplicate comparison candidates | Review after the first two; propose a focused continuation if the legacy default still needs a decision | The [current native API](../sabueso/core/card.py) defaults to `card_knowledge_diff@1`; the [exploration route](../sabueso/core/card_knowledge_comparison_exploration.py) uses `@2`. Check the current B2 decision against the [comparison contract](pending_proposals/card_knowledge_comparison_exploration.md). Carry the open compatibility and default-adoption question to its owning issue, with the original defect report and exact tests |
| #148, #153, #154 — Card, Deck and interactive exploration | Reuse [Sabueso Forgejo #124](https://git.uibcdf.org/MolI/sabueso/issues/124) for active explorer work | Point to the [accepted 0.15.0 functional milestone](evidence/functional_milestone_acceptance_20261112.json), [Deck contract](pending_proposals/deck_exploration_contract_0160.md) and [living 0.16.0 plan](pending_proposals/interactive_implementation_0160.md) for their respective scopes. Bring over only observed decisions needed for an active task. [Sketcher Forgejo #4](https://git.uibcdf.org/MolI/molsyssketcher/issues/4) already owns notification for ligand 2D readiness |
| #197, #191 — Deck envelope admission and retained scalar filtering | Record as implemented in source at the observed scope | Preserve the [Deck receiving](evidence/interactive_deck_checkpoint_20261113.json) and [filter regression record](pending_bugs/retained_display_filter.md). Revisit if a current regression or pending delivery task needs its own action. Historical GitHub closure and release qualification require their own evidence |

## Next batch: recover decisions only when they serve current work

1. Start with #112 → [Forgejo #23](https://git.uibcdf.org/MolI/sabueso/issues/23)
   and #108 → [Forgejo #22](https://git.uibcdf.org/MolI/sabueso/issues/22).
   These account for 164 of the 188 missing comments in the migration snapshot
   (135 and 29). Read the current Forgejo thread and relevant local receipts.
   Recover decisions needed for the candidate, hosted gates or active source
   routes as a concise dated summary in the existing issue. Preserve any
   separately identified original comment text and IDs for future import.
2. When the roadmap takes up assemblies or measurement review, use the
   [#173 preparation](pending_proposals/structural_journey_acceptance_20261104.md)
   and [#186/#188 review](pending_proposals/measurement_correspondence_review_20261104.md).
   Carry forward the bounded assembly scope, the deliberately deferred scientific
   review and the opt-in scope of qualified rules. Apply the same triage to other
   missing issues using their references and current code or decision record.
3. Use the inventory alone for resolved historical topics, unclassified references
   and numbering gaps until there is new evidence or an actionable task. For a
   GitHub issue connected to a private pilot, use the component's generalized
   technical requirement and keep pilot materials in their authorized location.

## How to record a continuation

Give each ongoing topic a single current Forgejo owner. In the existing issue
or a new continuation, include the historical GitHub URL, what the available
material actually supports, the current scope and state, and the next action
or decision. Link the code, test or maintainer decision that supports that state.
When the owner is another component, use that component's tracker and link it
from Sabueso.

Record `historical link → interim Forgejo link → evidence and next action` below
the new internal continuations in [ISSUE_TRACKING.md](ISSUE_TRACKING.md).
Attribute exact quotes to the captured text with its origin and date. Sign
local summaries as new contributions and keep uncertain attributions explicit.
Keep the migration table for actual imports and the interim links for active work.
Put report bodies and readback receipts with their local evidence under
`recovered_work/`; track only the shareable technical summary and references in Git.

| Checkpoint | Completion evidence |
| --- | --- |
| Study and proposed batch | This plan and the November 23 read-only inventory check |
| First batch applied | Owning Forgejo links read back, exact historical origin and evidence recorded, current decision or next action visible for each selected issue |
| Targeted comments recovered | Relevant decisions noted in their existing Forgejo thread, with original IDs and content checks where available |
| Original access restored | Fetch records through the agreed migration route. Compare original issue and comment IDs, authorship, dates and text with the retained copies. Import missing originals, link them to any interim continuation, and retain current decisions and discussion in Forgejo. Reconcile duplicate material before adding it. Update the migration inventory to reflect verified imports |

## Local evidence for the first batch

Paths below are relative to `recovered_work/checkpoint_recovery_20261106/` in
the development workspace.

| Historical item | Preserved material |
| --- | --- |
| #192 | `b5-ligand-flag-issue-draft-1.md`, with exact publication confirmation in `b5-ligand-flag-report-published-2.json` |
| #193 | `b6-knowledge-comparison-1/knowledge-comparison-issue-draft-1.md`, with exact confirmation in `b6-knowledge-comparison-1/issue193-publication.json` |
| #194 | API capture `b7-ci-capacity-d4f0171-1/issue194-readback.json`; compare current decision against the tracked macOS exception |
| #153 and #154 | `interactive-cross-member-20261113-1/publication-receipt.json` and `interactive-implementation-20261113-1/published-checkpoint-updates.json` identify local bodies and published comment IDs |
| #197 | `interactive-implementation-20261113-1/deck-envelope-issue-draft.md`; the tracked Deck contract links the GitHub ID and the implementation receipt |
