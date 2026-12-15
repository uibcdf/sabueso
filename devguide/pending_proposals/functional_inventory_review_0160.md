---
summary: Trace the accepted interactive 0.16.0 journeys to implementation, receiving and concrete remaining work.
issue: uibcdf/sabueso#154
status: open
opened: 2026-11-15
verification: functional_inventory_review
area: [human-exploration, acceptance, visualization, interoperability]
---

# Functional inventory toward 0.16.0

Reviewed 2026-11-15, from implementation parent `c778768` and the navigation
increment linked below. This is the first S6.3 reconciliation, not functional
acceptance, a release checklist completed by an agent or a change to the accepted
scope. The [living plan](interactive_implementation_0160.md) owns its 33 microstages;
the [experience requirements](interactive_exploration_0160.md) own the product
objective. The accepted 0.15.0 milestone remains separate. The BTS handoff and
first guided researcher walkthrough update the relevant rows on 2026-11-24.

Here `implemented` means the named bounded behavior exists with applicable
receiving; `partial` identifies a working part and a material remainder; `pending`
means the stated result or human decision has not been received. These twenty
journey rows overlap plan stages and are not a percentage, effort estimate or
replacement acceptance rule. Historical receipts qualify their own source,
provider, artifact and platform epochs, not every later commit.

| ID and accepted journey | State and inspectable implementation | Receiving and concrete remaining work |
| --- | --- | --- |
| F01 — Open and orient | `implemented`: light opening, supplied Card/Deck/original-reading entry and captured entity overview; optional Qt host and separate Python service | [S1 receipt](../evidence/interactive_card_app_checkpoint_20261113.json), [source-entry receipt](../evidence/interactive_entry_checkpoint_20261113.json). Checkout/diagnostic artifact behavior; public installation and human first-use acceptance are separate |
| F02 — Discover pertinent topics | `implemented`: scrollable native topic index, descriptions, local search and complete access beyond curated previews | [Native/source query and presentation receiving](../evidence/interactive_rich_workspace_checkpoint_20261113.json); [navigation increment](interactive_reading_navigation_0160.md). No acquisition follows from ordinary browsing |
| F03 — Read values, units and scope | `implemented`: source-linked original overview, native bounded cell cards/tables, quantity units and visible retained/unknown/missing states | [Presentation tests](../../tests/explorer/test_presentation_offline.py), [rich receipt](../evidence/interactive_rich_workspace_checkpoint_20261113.json). Previews retain explicit limits; original readers own complete values and scientific meaning |
| F04 — Inspect complete original sources | `implemented`: native items, original scope, complete text pages, source statements and Support remain available | [Application session tests](../../tests/explorer/test_session_offline.py), [navigation receipt](../evidence/interactive_reading_navigation_checkpoint_20261115.json). Compact headings disclose the complete original heading; neither labels nor display position select a source |
| F05 — Navigate and return exactly | `implemented`: Back, Overview, exact indexed trail return, older-point keyboard access and transient parent scroll/control return | [Navigation increment](interactive_reading_navigation_0160.md), [position/focus receiving](interactive_reading_position_0160.md), [backend presentation/history controls](../../tests/explorer/test_presentation_offline.py). Native results, history indices and original text remain authoritative; human accessibility review stays open |
| F06 — Explore a Deck | `implemented`: original membership/metadata, filters/order, repeated occurrences, supplied related Cards and exact Card/source/Deck return | [Deck contract](deck_exploration_contract_0160.md), [cross-member receipt](../evidence/interactive_cross_member_checkpoint_20261113.json), [original Deck receipt](../evidence/interactive_deck_saved_checkpoint_20261113.json). A shared label or sequence establishes no identity or membership |
| F07 — Enter identifiers and retain ambiguity | `implemented`: explicit UniProt/PDB/SMILES/MONDO-ID queries, candidate/alternative follow-up and original query return | [Candidate receipt](../evidence/interactive_source_candidates_checkpoint_20261113.json), [referenced-record receipt](../evidence/interactive_record_queries_checkpoint_20261113.json). PDB is a structure record with related proteins; disease free-text search and arbitrary source controls are outside the delivered bounded entry |
| F08 — Choose further acquisition | `implemented`: identity-only default, explicit InterPro/AlphaFold scope, observed source outcomes and one background query with cancellation/discard/late-result adoption | [Source-enrichment receipt](../evidence/interactive_source_enrichment_checkpoint_20261113.json), [query tests](../../tests/explorer/test_queries_offline.py). An active provider HTTP request may finish after discard; fixture delays do not measure live source speed |
| F09 — Investigate a protein | `implemented`: source-linked sequence/annotations, structures, ligands, changes, associations and supporting records | [Bounded S4.2 reconciliation](interactive_record_queries_0160.md#reconcile-the-bounded-s4-criteria), [rich presentation receipt](../evidence/interactive_rich_workspace_checkpoint_20261113.json). Sequence-strip positions index retained text; mapped structural annotations belong to F14 |
| F10 — Investigate a small molecule | `partial`: source-stated identity/representations, properties with units, targets, activity, assay and publication are readable | [Chemical context](card_chemical_context_reading.md), [scientific workspace receipt](../evidence/interactive_rich_workspace_checkpoint_20261113.json). Qualified 2D belongs to F15; available 3D requires supported coordinates and mapping, without an invented conformer |
| F11 — Investigate a disease | `implemented`: definition/hierarchy, retained associations, literal directed graphs, original support and exact related-Card/Deck return | [Disease receipt](../evidence/interactive_disease_associations_checkpoint_20261113.json). Native association scope is finite; missing supplied context does not establish global absence, causality or clinical judgment |
| F12 — Follow a scientific Knowledge journey | `implemented`: public protein → source-bound BTS → activity quantity → original assay/full publication → exact repeated Deck return, including workspace saving/reopening | [Rich workspace receipt](../evidence/interactive_rich_workspace_checkpoint_20261113.json), [guarded composition receipt](../evidence/interactive_workspace_composition_checkpoint_20261115.json). This closes the bounded Knowledge route, not S4.5's separate mapped structural route |
| F13 — Use a live molecular workspace | `partial`: experimental Viewer drawing, rotation, retained float/reset viewport and explicit owned close/reopen from the initial copy | [Molecular receipt](../evidence/interactive_molecular_checkpoint_20261113.json), [lifetime receipt](../evidence/interactive_model_lifetime_checkpoint_20261114.json), [longer-session receipt](../evidence/interactive_model_scale_checkpoint_20261115.json). Models remain correspondence-not-established; supported lifecycle/background/shared-session contracts and scene recovery remain open |
| F14 — Follow annotation ↔ molecular selection | `partial`: the optional pinned 1BRS example receives bidirectional 2D/3D selection, exact source return and repeated-occurrence refusal on Linux Qt. It binds one captured Card, Deck occurrence and prepared model | [1BRS admission](interactive_2d_component_0160.md#admit-the-providers-native-controls-handoff). General annotation mapping, current model identity and the supported embedding contract remain under [MolSysViewer #358](https://git.uibcdf.org/MolI/molsysviewer/issues/358) |
| F15 — Explore chemical 2D and interaction views | `partial`: Linux Qt receives the retained BTS and PGA drawings, first preparation of SO4 with the development renderer, and the pinned 1BRS interaction view with native Studio controls | [Linux graphical receiving](interactive_2d_component_0160.md#receive-the-updated-drawings-in-linux-qt), [1BRS admission](interactive_2d_component_0160.md#admit-the-providers-native-controls-handoff). [Development acceptance](interactive_2d_component_0160.md#development-acceptance-on-2026-12-15) covers the editable Linux handoff under [Sabueso #149](https://git.uibcdf.org/MolI/sabueso/issues/149). General distribution remains separate |
| F16 — Save and independently reopen | `implemented`: original Card/Deck/whole-workspace readings, exact inner trails, query history and independent layout persistence | [Whole-workspace contract](interactive_workspace_persistence_0160.md), [composition receipt](../evidence/interactive_workspace_composition_checkpoint_20261115.json), [navigation artifact/original receiving](../evidence/interactive_reading_navigation_checkpoint_20261115.json). Pending jobs, model scene/camera and provider capabilities are separate; original verifiers stay mandatory |
| F17 — Recover and stay responsive | `partial`: owned service-loss/restart, pending-query shutdown, original saved recovery, bounded workload/model lifetime and isolated larger-model correction receiving exist | [Researcher/workspace receipt](../evidence/interactive_rich_workspace_checkpoint_20261113.json), [received #763/#766 correction](interactive_model_scale_0160.md#received-provider-correction-2026-11-16-utc). Both unchanged originals now draw with 38 installed Qt checks each on exact fixed source; shared adoption, agreed workload/session targets and expanded native platforms remain open. Finite RSS/USS/PSS changes do not establish or exclude a leak |
| F18 — Deliver the optional application | `partial`: compiled frontend/resources, headless separation and noneditable diagnostic wheel/source closure receive | [Application receipt](../evidence/interactive_card_app_checkpoint_20261113.json), [navigation artifact receipt](../evidence/interactive_reading_navigation_checkpoint_20261115.json). Exact-final-source full/hosted/candidate, claimed installed platforms and public distribution remain separate uncompleted gates |
| F19 — Obtain actual researcher feedback | `partial`: Nauta receiving covers repeated Deck return, BTS publication and assay return, native zoom, site/original-source reopening and the current 1BRS controls. The BTS retry followed earlier guided practice | [Desktop review](interactive_researcher_review_0160.md#resume-linux-participant-receiving), [1BRS observation](interactive_2d_component_0160.md#use-the-native-molsysviewer-controls). Independent researcher receiving remains open |
| F20 — Accept the version's scope | `pending` | The [ligand aggregation decision](../DECISIONS.md#use-the-entity-investigation-rule-for-new-ligand-groupings-2026-12-01) adopts @1. Review [#194](https://github.com/uibcdf/sabueso/issues/194) macOS scope and workload/human receiving before recording functional acceptance. S6.4 owns exact-candidate delivery |

## Immediate order and completion boundary

The [normal-close increment](interactive_workspace_close_0160.md) extends F16/F17
with complete-workspace save status, save/discard/cancel, failed-save retention,
pending-query exclusion and owned signal shutdown. The [reference reading](interactive_reference_reading_0160.md)
and the guided walkthrough later supplied their own observations. The
[Linux recovery checkpoint](interactive_workspace_close_0160.md#recover-the-latest-verified-checkpoint)
extends F17 with verified recovery after abrupt host exit. Automated Linux
receiving continues while
[native Windows and macOS testing](../DECISIONS.md#defer-native-windows-and-macos-testing-2026-11-30)
and [participant testing](../DECISIONS.md#defer-interactive-testing-with-participants-2026-11-28)
are deferred.

The navigation increment completes the concrete long-heading/older-trail polish
item, with original-reference and keyboard receiving. The later
[position/focus increment](interactive_reading_position_0160.md) receives fresh
top/heading and matching parent scroll/control on Back, with separate page/Deck
occurrence scope and a pending-response focus guard. The cache is ephemeral;
actual human accessibility and cross-query/cross-execution position recovery stay
separate. Keep the native scientist/agent/saved contracts
shared. Do not replace open provider requirements with a consumer imitation.

The reviewed MolSysMT #763/#766 correction now has independent native/original
and two larger-model installed Qt receiving on isolated source `b8c798474`.
Preserve that cohort and arrange its controlled development/adoption route;
the shared prefix is unchanged. Receive the supported Viewer #368 surface in
its actual cohort. The verified BTS ZIP covers the current development route.
Broader MolSysSketcher preparation and installed artifact qualification still
require provider and consumer receiving.

S6.3 remains **partial**. F14, F15 and F19 have bounded product or researcher
observations. F20 still requires a version scope decision. At version review,
identify the exact source and artifacts, repeat the applicable final
qualification, and record the maintainer's scope decisions against these rows.
