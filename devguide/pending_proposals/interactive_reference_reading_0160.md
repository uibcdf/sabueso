---
summary: Scope for a second independent reading in the interactive Sabueso workspace.
issue: https://git.uibcdf.org/MolI/sabueso/issues/124
status: open
opened: 2026-11-23
verification: scoped_proposal
area: [human-exploration, deck, standalone]
---

# Keep a reference reading visible

A researcher can pin the current reading beside their main Knowledge panel.
For example, pin a protein annotation and its source, then use the main panel
to follow a supplied ligand's activity and assay. Either panel can return to
its own prior reading. This is the next independent increment in the
[0.16.0 plan](interactive_implementation_0160.md#provider-independent-next-block).
The first slice below is a proposed implementation scope.

A local probe with two occurrences of a synthetic Card confirms that the
existing Deck fork can return through its own source topic and outer Deck
while the main view stays on the second occurrence. Source connections were
forbidden during the probe. The checks below cover the service and Qt behavior
of the proposed feature.

## Interaction and ownership

- Offer **Pin as reference** on the current Card or Deck reading. Keep one
  reference panel. The user explicitly closes it or replaces it with the
  current reading. Keep it through primary navigation and captured source
  result adoption. A successful explicit input replacement or workspace
  reopen clears it. A refused replacement keeps both readings.
- Preserve the captured reading, exact view/result references, prior trail,
  and page or text offset at pin time. Preserve the Deck capture, selected
  occurrence and outer selection/return point when present. Equal Card IDs
  can represent different captured revisions or Deck occurrences.
- Give each panel its own action revision, trail, page, focus and scroll state.
  Reuse the existing serialized Python service and native navigation contracts.
  The Card and Deck sessions already provide `fork()` for retained return
  points. Reuse it after checking isolation of shared owners and nested
  navigation, and assign a fresh revision to the reference. Route each action
  to its panel and check its current revision before dispatch. Closing or
  replacing a reference invalidates its outstanding callbacks.
- Start with original item and source inspection, paging, Back and exact Deck
  return. Apply a reference action allowlist in the service and show the same
  controls in the UI. Source queries, result adoption and file write/reopen
  actions belong to the main panel. Keep the existing distinctions between
  an available original, a missing value and an unvisited saved route.
- Use the existing Qt window and Dockview, with separate keyboard and position
  state for each panel. Support float and reset without changing either
  reading. Keep model controls on the main workspace.

## Persistence and resource scope

The first reference panel lasts for the current session. State this beside the
pin control or when it is first used. Workspace and reading saves retain their
existing primary context. Reference navigation and layout changes leave the
primary workspace's save status intact. Save layout continues to store the
primary presentation. Project the transient panel out of the saved layout
without closing either live pane. Existing saved workspace and layout files
retain their current formats and reopen normally.

Keep at most one reference session and reuse the captured payload and native
owners wherever isolation permits. Copy the navigation state and retain current
page and history limits. Replacement or closure releases the old reference.
The feature uses the existing service and renderer. Measure baseline, pin,
repeated replacement and closure in one bounded local Qt run with a public
reading. Check elapsed time and owned-process memory so a growing retained
reference or payload copy is visible before expanding the scope.

## Implementation and validation order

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

This slice is ready for user review when the two readings and their source
paths remain independently navigable throughout the Qt journey. Record
developer observations and invite the prepared human review once the slice
works. Integration of provider-owned 2D and mapped 3D continues through the
existing provider handoffs.
