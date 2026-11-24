---
summary: Temporary independent reading in the interactive Sabueso workspace.
issue: https://git.uibcdf.org/MolI/sabueso/issues/124
status: open
opened: 2026-11-23
verification: local_python_and_qt
area: [human-exploration, deck, standalone]
---

# Keep a reference reading visible

A researcher can pin the current reading beside their main Knowledge panel.
For example, pin a protein annotation and its source, then use the main panel
to follow a supplied ligand's activity and assay. Either panel can return to
its own prior reading. The temporary panel is available in the
[0.16.0 explorer](interactive_implementation_0160.md#provider-independent-next-block).
See the [receiving record](../evidence/interactive_reference_reading_checkpoint_20261123.json)
for local Python and Qt results.

## Interaction and ownership

- Use **Pin as reference** on the current Card or Deck reading. Keep one
  reference panel. The user explicitly closes it or replaces it with the
  current reading. Keep it through primary navigation and captured source
  result adoption. A successful explicit input replacement or workspace
  reopen clears it, as does returning to a query context without a reading.
  A refused replacement keeps both readings.
- Preserve the captured reading, exact view/result references, prior trail,
  and page or text offset at pin time. Preserve the Deck capture, selected
  occurrence and outer selection/return point when present. Equal Card IDs
  can represent different captured revisions or Deck occurrences.
- Give each panel its own action revision, trail, page, focus and scroll state.
  The serialized Python service routes each action to its panel and checks
  the current revision before dispatch. A reference shares detached Card
  inputs and owns its native navigation and save registries. This separation
  matters because the original writer retains visited native views.
- Start with original item and source inspection, paging, Back and exact Deck
  return. Apply a reference action allowlist in the service and show the same
  controls in the UI. Source queries, result adoption and file write/reopen
  actions belong to the main panel. Keep the existing distinctions between
  an available original, a missing value and an unvisited saved route.
- Use the existing Qt window and Dockview, with separate keyboard and position
  state for each panel. Support float and reset without changing either
  reading. Keep model controls on the main workspace.

## Persistence and resource scope

The reference lasts for the current session, as indicated when it is pinned.
Workspace and reading saves store the primary context. Reference navigation
and layout changes preserve the primary workspace's save status. **Save layout**
stores the primary presentation while both panels stay open.
Existing saved workspace and layout files use their current formats.

## Compare readings

With a reference pinned, use **Compare readings** to give Knowledge and
Reference equal space. Open **Context** as a tab beside Reference and use the
Reference tab to return. **Exit comparison** restores the previous dock and
floating layout. Closing the reference also exits comparison. The two readings
keep their own navigation and scroll positions, subject to the visible space.
An open molecular preview stays available under **Molecular model** beside
Knowledge and retains its live session.
**Save layout** during comparison saves the usual arrangement without the
temporary reference. The [receiving record](../evidence/interactive_comparison_checkpoint_20261124.json)
documents actual Qt behavior.

## Reference and workspace limits

The service retains one reference and copies its navigation state with current
page and history limits. Replacement and closure release the old reference.
The feature uses the existing service and renderer. The Qt receipt records
baseline, pin, repeated replacement and closure samples for the public Deck.
Process RSS stayed above the baseline after closure during the sampled window.
Releasing the reference discards its state. The short samples cannot establish
long-run memory behavior.
The complete workspace still uses the original 64 MiB decoded limit.
The public Deck's deeper BTS activity trail reaches that limit both with the
reference open in Qt and in a service replay without a reference. In the Qt
refusal, both readings remained available and the workspace stayed unsaved.
The successful save/reopen check saves the original Deck at its return point
while the reference still shows the activity reading. Forgejo #124 tracks
the deeper save limit for the workload and recovery review.
That successful workspace exceeded the former 16 MiB file picker limit.
The fresh service run through `--reading` restored the original Deck. The
[subsequent picker correction](interactive_researcher_review_0160.md#saved-reading-picker-correction)
aligns **Open reading** with the native encoded admission limit.

## Acceptance checks

1. Add the backend reference lifecycle and route retained actions by panel.
   Verify both directions of isolation with a Deck that repeats one Card.
   Pin one occurrence and explore the other. Check exact source/Back and
   outer Deck return, then refuse stale, foreign and closed-panel requests.
2. Receive ordinary Card and original saved Card/Deck inputs while blocking
   source acquisition. Confirm a refused action or replacement preserves
   both readings. Check that ordinary and complete workspace saving, reopen
   and close status preserve the existing primary contract.
3. Add the Dockview panel and independent controls. Receive the public
   protein and ligand activity route in Qt. Check keyboard navigation,
   separate scroll and Back, float/reset, close/replace, and layout save
   and reopen with the temporary reference open. Run a regression with the
   molecular panel present.

The [prepared researcher review](interactive_researcher_review_0160.md) now
includes the reference panel. Integration of provider-owned 2D and mapped 3D
continues through the existing provider handoffs.
