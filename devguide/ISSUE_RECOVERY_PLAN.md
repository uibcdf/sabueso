# Interim recovery of Sabueso issue context

**Interim recovery completed on 2026-11-23.** The three batches produced seven
new Sabueso follow-ups and one owning MolI issue, with targeted additions to
existing Sabueso threads. The [local issue review](ISSUE_RECOVERY_INVENTORY.md)
records the disposition of all 53 identified issues, four unclassified
references, nine numbering gaps and 17 partially imported threads. Use the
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
technical context and sometimes a recorded decision or test result.

### Maintainer confirmation of authorship

The November 19 migration imported the records accessible at the time. The
maintainer confirms that the issue and comment material preserved locally and
missing from Forgejo was authored by LMMV. The original GitHub account IDs,
timestamps, states and full discussion remain to be reconciled at import.
Numbering gaps and references without a retained record remain in the
[historical inventory](ISSUE_TRACKING.md#historical-references-awaiting-recovery).

The local material currently supports the following attributions:

| Material | Verified examples | Use during the pause |
| --- | --- | --- |
| Initial body with publication readback or a captured issue response | #192 ligand flag aggregation, #193 typed comparison and #194 macOS qualification | Carry the exact report and its date into triage; pair it with the subsequent decision and latest verified implementation status |
| Published comment with local body or readback | #148 Card exploration, #153 Deck semantics, #154 interactive application and #158 protein context; also #166 and #167 | Recover decisions or evidence from each identified comment. Record its source URL and ID when available |
| Draft and independently documented implementation | #197 Deck envelope format admission | Summarize the fix and link its receiving record. Keep the draft attribution until its published wording can be verified |
| Technical reference or guide only | For example #173 assembly scope and #186/#188 measurement review | Date the summary to the available evidence, then check any present-day work against the current scope |

## First batch

The November 23 baseline had 124 Sabueso issues, including the existing explorer
continuation. The new issues were checked against the tracker and verified by
readback. Reuse a matching owning issue for later follow-up.

| Historical GitHub issue | Interim disposition | Source and next observable result |
| --- | --- | --- |
| #192 — Order-dependent ligand investigation flags | [Sabueso Forgejo #125](https://git.uibcdf.org/MolI/sabueso/issues/125) | The [reproduced defect](pending_bugs/ligand_investigation_flag_ordering.md) and recorded 0.15.0 deferral carry forward. Review the grouped crossing explanation and ligand-site outcomes before a later release. Agree positive, negative and unknown semantics before changing the result. Check permutations and original-reader compatibility |
| #194 — Deferred macOS qualification | [Sabueso Forgejo #126](https://git.uibcdf.org/MolI/sabueso/issues/126) and [MolI Forgejo #62](https://git.uibcdf.org/MolI/MolI/issues/62) | Review the [prospective support exception](pending_proposals/macos_support_exception.md) before each candidate and qualify a feasible Apple Silicon route for resumption. The observed Forgejo registry blob `37c29d7f13365b5b881a34131852898ceb182f35` still includes macOS for Sabueso. Its owners have the registry follow-up |
| #193 — Typed values and duplicate comparison candidates | [Sabueso Forgejo #127](https://git.uibcdf.org/MolI/sabueso/issues/127) | The [native API](../sabueso/core/card.py) defaults to `card_knowledge_diff@1`; the [exploration route](../sabueso/core/card_knowledge_comparison_exploration.py) uses `@2`. B2 deferred the default decision. On `9496c2c6`, 13 [focused offline cases](../tests/core/test_card_knowledge_diff_v2_offline.py) passed for typed values, explicit legacy compatibility and duplicate candidate retention |
| #148, #153, #154 — Card, Deck and interactive exploration | The active [Sabueso Forgejo #124](https://git.uibcdf.org/MolI/sabueso/issues/124#issuecomment-8661) links the recovered decisions | Preserve the scopes of the [accepted 0.15.0 functional milestone](evidence/functional_milestone_acceptance_20261112.json), [Deck contract](pending_proposals/deck_exploration_contract_0160.md) and [living 0.16.0 plan](pending_proposals/interactive_implementation_0160.md). [Sketcher Forgejo #4](https://git.uibcdf.org/MolI/molsyssketcher/issues/4) owns notification for ligand 2D readiness |
| #197, #191 — Deck envelope admission and retained scalar filtering | Record as implemented in source at the observed scope | Preserve the [Deck receiving](evidence/interactive_deck_checkpoint_20261113.json) and [filter regression record](pending_bugs/retained_display_filter.md). Revisit if a current regression or pending delivery task needs its own action. Historical GitHub closure and release qualification require their own evidence |

## Second batch

| Historical issues | Current Forgejo owner | Evidence and next action |
| --- | --- | --- |
| #173 — Assembly and source correspondence | [Sabueso #128](https://git.uibcdf.org/MolI/sabueso/issues/128) | The [accepted B3 scope](pending_proposals/structural_journey_acceptance_20261104.md) had 28 passing destination cases for bounded MolSysMT interoperability. Broader structural routes and reviewer observations remain due. The current-model 3D correspondence route has its own acceptance in the [explorer plan](pending_proposals/interactive_implementation_0160.md) |
| #186 and #188 — Copied activity records and direct-only target selection | [Sabueso #129](https://git.uibcdf.org/MolI/sabueso/issues/129) | Recover the [six public review cases](pending_proposals/measurement_correspondence_review_20261104.md) and [qualified opt-in selectors](pending_bugs/bioactivity_target_scope.md) together. A scientific review with a rationale for each case is due when the maintainer resumes B2. Record decisions on defaults and original-reader compatibility afterward |
| #167 and #178 — Workspace costs and saved-reading transport | [Transport context in Sabueso #124](https://git.uibcdf.org/MolI/sabueso/issues/124#issuecomment-8666) | The [transport contract](pending_proposals/exploration_file_transport.md) supplies the separate encoded and decoded bounds and original verification for the known Qt reopen failure. Use the same public saved workspace in a fresh Qt picker test, along with malformed and oversized controls. Track elapsed time and memory under the [workspace cost plan](pending_proposals/interactive_workspace_cost_0160.md) |

The tracker review covered all 127 visible Sabueso issues before adding the two
continuations. Published bodies and exact readback are retained in
`recovered_work/issue-recovery-20261123-2/`.

### Preserved comment evidence for future reconciliation

The following original comment IDs and local bodies are ready to match to
their original threads at import. Use their exact technical scope in interim
work and reconcile original account metadata and dates when accessible.

| Original comment | Local evidence and scope |
| --- | --- |
| [#158 comment 6755724900](https://github.com/uibcdf/sabueso/issues/158#issuecomment-6755724900) | `recovered_work/checkpoint_recovery_20261106/b6-protein-context-qualifier-1/issue158-publication.json` names the body and SHA-256. The retained body matches the digest; the report records the qualifier correction at `738a422` |
| [#166 comment 6452095824](https://github.com/uibcdf/sabueso/issues/166#issuecomment-6452095824) | `recovered_work/source_observations_166_20261027/audit-comment.json` captures the comment body. The [source-observation correction](pending_bugs/source_observation_identity.md) records later closure of the insertion issue; [selected-value source aliases](pending_bugs/selected_value_source_alias.md) have a distinct receiving scope |
| [#167 comment 6667961487](https://github.com/uibcdf/sabueso/issues/167#issuecomment-6667961487) | `recovered_work/alphafold_archive_control_20261105/issue167-publication-receipt.json` verifies `issue167-published-body.md`. This is the AlphaFold archived-workload report. The Qt workspace upload findings have their own receipt and current owner above |

## Final interim batch

| Historical issues | Forgejo continuation | Current evidence and action |
| --- | --- | --- |
| #174 — Source HTTP response buffering | [Sabueso #130](https://git.uibcdf.org/MolI/sabueso/issues/130) | At `b0a34447`, the JSON acquisition path still reads whole response bodies without a byte limit. The separate release-file downloader streams. Review bounded admission and explicit incomplete outcomes with small controls |
| #157 and #182 — Legacy quantity seals and typed glossary inputs | [Sabueso #131](https://git.uibcdf.org/MolI/sabueso/issues/131) | Preserve the two observed compatibility cases and decide their versioned admission separately. Review original raw Card loading, stored pins and genuine historical replay |

The [local issue review](ISSUE_RECOVERY_INVENTORY.md#original-comment-matching)
also records 90 historical comment references without import markers, including
five IDs with bodies in structured local captures. All 17 Forgejo lists matched
their current comment counters and the recorded original import counts. Captured
references support reconciliation while access is paused. The historical migration
still records 188 pending comments. Submitted bodies, readback and the local
matching inventories are retained in `recovered_work/issue-recovery-20261123-3/`.

## Coordination summaries and later work

1. Start with #112 → [Forgejo #23](https://git.uibcdf.org/MolI/sabueso/issues/23)
   and #108 → [Forgejo #22](https://git.uibcdf.org/MolI/sabueso/issues/22).
   These account for 164 of the 188 missing comments in the migration snapshot
   (135 and 29). The [coordination summary](https://git.uibcdf.org/MolI/sabueso/issues/23#issuecomment-8656)
   records the functional milestone and candidate and CI boundaries. The
   [source coverage summary](https://git.uibcdf.org/MolI/sabueso/issues/22#issuecomment-8655)
   records the acquisition and bibliography boundaries for the explorer. Each
   summary links two verified historical comment IDs for future import. The 188
   pending original comments are still counted in the migration inventory.
2. Use the B3 and B2 continuations above when their reviews resume. The
   [local issue review](ISSUE_RECOVERY_INVENTORY.md) records where other topics
   can resume and the scope of earlier corrections.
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
| First batch applied | Four owning issues read back with exact submitted bodies and links to original reports and evidence |
| Targeted coordination retained | Three summaries read back with exact submitted bodies. Four historical comment IDs recorded in the mapped threads |
| Second batch applied | Two owning issues and one existing-thread update read back with exact submitted bodies. Three further original comment bodies are indexed for later reconciliation |
| Interim recovery completed | Two final owning issues read back. All 53 identified issues have a local disposition. The 17 mapped comment threads and their local candidates are reconciled by original ID |
| Original access restored | Pending. Fetch records through the agreed migration route. Compare original issue and comment IDs, authorship, dates and text with the retained copies. Import missing originals, link them to any interim continuation, and retain current decisions and discussion in Forgejo. Reconcile duplicate material before adding it. Update the migration inventory to reflect verified imports |

## Local evidence for the first batch

Paths below are relative to `recovered_work/checkpoint_recovery_20261106/` in
the development workspace.

New issue bodies, exact Forgejo readback and the complete 13-case receptor
artifact are under `recovered_work/issue-recovery-20261123-1/`.

| Historical item | Preserved material |
| --- | --- |
| #192 | `b5-ligand-flag-issue-draft-1.md`, with exact publication confirmation in `b5-ligand-flag-report-published-2.json` |
| #193 | `b6-knowledge-comparison-1/knowledge-comparison-issue-draft-1.md`, with exact confirmation in `b6-knowledge-comparison-1/issue193-publication.json` |
| #194 | API capture `b7-ci-capacity-d4f0171-1/issue194-readback.json`; compare current decision against the tracked macOS exception |
| #153 and #154 | `interactive-cross-member-20261113-1/publication-receipt.json` and `interactive-implementation-20261113-1/published-checkpoint-updates.json` identify local bodies and published comment IDs |
| #197 | `interactive-implementation-20261113-1/deck-envelope-issue-draft.md`; the tracked Deck contract links the GitHub ID and the implementation receipt |
