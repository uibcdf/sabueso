# Issue tracking

Use the [private Forgejo tracker](https://git.uibcdf.org/MolI/sabueso/issues) for internal work.
GitHub continues to receive [public reports](https://github.com/uibcdf/sabueso/issues) and holds
historical references. Cite internal work as `MolI/sabueso#number` or use the
full Forgejo URL. Retain `uibcdf/sabueso#number` in existing source records.
Numbers cited in the imported source text retain their GitHub meaning.

## Development review

At the [January 2 pause](CHECKPOINT.md#resume-here), Forgejo listed
45 open issues and zero open pull requests. The design decisions
[#1](https://git.uibcdf.org/MolI/sabueso/issues/1),
[#2](https://git.uibcdf.org/MolI/sabueso/issues/2) and
[#18](https://git.uibcdf.org/MolI/sabueso/issues/18) closed on
[`c8ae162f`](https://git.uibcdf.org/MolI/sabueso/commit/c8ae162fe0f63387d9a9f64ebc55d6cd3be5495b).
The tables below retain the original migration snapshots. Use the live
tracker for current issue state.

The [ten issue checks](CONTINUATION_PLAN_20261104.md#ten-issue-checks)
retest the recovered reports and the current reading workflow.
The [checkpoint](CHECKPOINT.md#ten-checks-on-saved-readings-and-source-identity-2027-01-01)
records the scope of the code fixes, local timings and unresolved
chemical representation. Review of a recovered report does not
establish the original issue's status.

The [January 2 review](CHECKPOINT.md#captured-navigation-and-source-scope-2027-01-02)
records the decisions for #1, #2 and #18. The 1TCD replay under #128 and
the synthetic Foldseek result checks under #183 have bounded scope.
The five recovery dossiers (#133, #134, #138, #139 and #140) retain their
historical reconciliation task. See the [work order](CONTINUATION_PLAN_20261104.md#captured-navigation-and-source-scope).

The [January 1 audit](GLOBAL_AUDIT_20270101.md) found 49 open issues
and no open pull requests. [#128](https://git.uibcdf.org/MolI/sabueso/issues/128)
tracks the original 1TCD reconstruction failure. See the
[replay and workload](CHECKPOINT.md#reopen-the-original-tim-inputs-2027-01-01)
for the fix and checks under [#23](https://git.uibcdf.org/MolI/sabueso/issues/23),
[#9](https://git.uibcdf.org/MolI/sabueso/issues/9) and
[#19](https://git.uibcdf.org/MolI/sabueso/issues/19).

The 2026-12-15 review found downstream confirmations for
[5ZFX assembly scope](https://git.uibcdf.org/MolI/sabueso/issues/176)
(`de3a0986`), [1MO0 construct spans](https://git.uibcdf.org/MolI/sabueso/issues/177)
(`0ca10086`), [omitted UniParc accessions](https://git.uibcdf.org/MolI/sabueso/issues/178)
(`181a8bb2`) and [WormBase ParaSite](https://git.uibcdf.org/MolI/sabueso/issues/179)
(`064389be`). Each has a separate consumer receipt. See the
[ClinVar checkpoint](CHECKPOINT.md#clinvar-coverage-and-saved-comparisons)
for the cut reported in [Forgejo #180](https://git.uibcdf.org/MolI/sabueso/issues/180).

On 2026-12-11 the [development audit](GLOBAL_AUDIT_20261211.md) found
51 open issues and no open pull requests after the closure of #127, #170
and #171 and the arrival of [#172](https://git.uibcdf.org/MolI/sabueso/issues/172)
on oligomer support.
Seventeen of the 51 are partial recovery records (#132–#148). Preserve
their historical identifiers and reconcile their original status when
access returns. The table below records the outcome of the selected
code and receipt checks. The [work order](CONTINUATION_PLAN_20261104.md#current-priorities)
tracks the remaining decisions.

Since that snapshot, [#172](https://git.uibcdf.org/MolI/sabueso/issues/172)
closed with [the annotation support API](CHECKPOINT.md#annotation-dependencies)
in [383d2439](https://git.uibcdf.org/MolI/sabueso/commit/383d243987728cc713965daeb2b60fffd6023bd4).
The [audit follow-up](CHECKPOINT.md#development-audit) records the bounded
archive and API changes under [#20](https://git.uibcdf.org/MolI/sabueso/issues/20)
and [#23](https://git.uibcdf.org/MolI/sabueso/issues/23).

| Forgejo issue | What to carry forward |
| --- | --- |
| [#184](https://git.uibcdf.org/MolI/sabueso/issues/184) | [PyUnitWizard 0.29.8](CHECKPOINT.md#pyunitwizard-0298-quantity-checks) is the development minimum. Public build verification remains pending. The earlier GitHub #184 at the bottom of this page concerns bioactivity interpretation. |
| [#2](https://git.uibcdf.org/MolI/sabueso/issues/2) | The [Card, Deck and Tile decision](DECISIONS.md#cards-decks-and-tiles-2026-12-05) places entry facts on a shared PDB Tile. The molecular Deck retains occurrences. The [complex and reopening tests](../tests/core/test_pdb_entity_deck_offline.py) exercise that choice. |
| [#14](https://git.uibcdf.org/MolI/sabueso/issues/14) | [Stored property history](CHECKPOINT.md#stored-property-history) covers two local Card revisions. The [optional reference comparison](CHECKPOINT.md#independent-reference-histories) preserves [UniProt](CHECKPOINT.md#comparing-uniprotkb-annotations) and [PDB](CHECKPOINT.md#comparing-pdb-reference-segments) release dates, statements and unknowns separately. |
| [#16](https://git.uibcdf.org/MolI/sabueso/issues/16) | [Terms profiles](../tests/core/test_terms_offline.py) exclude unapproved retrievals and [refresh](../tests/core/test_refresh_scope_offline.py) retains the request and profile. Broader rights and source coverage remain under [#4](https://git.uibcdf.org/MolI/sabueso/issues/4). |
| [#24](https://git.uibcdf.org/MolI/sabueso/issues/24) | Closed after the review above. The seven reported fixture modules and adjacent readers now close their files. [Strict warning checks](CHECKPOINT.md#source-and-fixture-checks) passed on `84e21639`. |
| [#124](https://git.uibcdf.org/MolI/sabueso/issues/124) and [#153](https://git.uibcdf.org/MolI/sabueso/issues/153) | Both source tags are available. Preserve source and package qualification separately. The Explorer still needs an independent task-only researcher session under #153. |
| [#149](https://git.uibcdf.org/MolI/sabueso/issues/149) and [#152](https://git.uibcdf.org/MolI/sabueso/issues/152) | [Sketcher decisions D53–D55](https://git.uibcdf.org/MolI/molsyssketcher/src/commit/e481cdfafa736b1ac73338589f8d84173c175b3c/devguide/DECISIONS.md) cover editable preparation and the accepted 1BRS Qt budgets. [Development acceptance and verified CCD revisions](pending_proposals/interactive_2d_component_0160.md#development-acceptance-on-2026-12-15) resolve the editable integration. Speech was retired. Keep the earlier Orca observations as historical results. |
| [#155](https://git.uibcdf.org/MolI/sabueso/issues/155) | The [January 2 closeout](CHECKPOINT.md#shared-data-at-the-pause) verified 28 shared manifests and 3,053 payload files. The stopped PDB entity Deck run is archived and the scratch tree retired. Authorized recovery of the protected inputs remains separate. |
| [#174](https://git.uibcdf.org/MolI/sabueso/issues/174) and [#175](https://git.uibcdf.org/MolI/sabueso/issues/175) | Closed after Praxis received the [local construct comparisons](CHECKPOINT.md#constructs-by-chain-and-assembly-occurrence) in [713c129a](https://git.uibcdf.org/MolI/sabueso/commit/713c129a8e21ff7e6c0847df6ab089238b9004c7). Assembly selection remains with [Praxis #23](https://git.uibcdf.org/MolI/praxis/issues/23). |

The recovered reports for [typed qualifiers #137](https://git.uibcdf.org/MolI/sabueso/issues/137),
[retained filters #143](https://git.uibcdf.org/MolI/sabueso/issues/143),
[ligand flags #144](https://git.uibcdf.org/MolI/sabueso/issues/144) and
[Deck envelopes #147](https://git.uibcdf.org/MolI/sabueso/issues/147)
have passing regressions on the reviewed source. The comparison change in
[#145](https://git.uibcdf.org/MolI/sabueso/issues/145) is available as
`card_knowledge_diff@2`. Native calls now use it by default under
[#127](https://git.uibcdf.org/MolI/sabueso/issues/127). The SPDX licence
change for [#148](https://git.uibcdf.org/MolI/sabueso/issues/148)
is in [pyproject.toml](../pyproject.toml).

## New internal continuations

[Forgejo #124](https://git.uibcdf.org/MolI/sabueso/issues/124) records
0.16.0 explorer work and [workspace continuity](FORGEJO_HANDOFF_20261119.md) after
receiving the unpublished local checkpoints. This is a new issue, not a migrated
copy or renumbering of GitHub #148/#153/#154. Their original records and missing
comments remain in the recovery inventory below. The imported snapshot counts
and source-to-destination mappings are unchanged by this new internal work.

The [interim recovery plan](ISSUE_RECOVERY_PLAN.md) records three completed
batches of active follow-ups. The [local issue review](ISSUE_RECOVERY_INVENTORY.md)
covers all identified missing issue references and partial comment threads while
GitHub access is paused.
The [maintainer's authorship confirmation](ISSUE_RECOVERY_PLAN.md#maintainer-confirmation-of-authorship)
identifies LMMV as the author of the locally preserved material missing from Forgejo.

| Historical GitHub issue | Current continuation or summary | Current action and evidence |
| --- | --- | --- |
| [#192](https://github.com/uibcdf/sabueso/issues/192) | [Sabueso Forgejo #125](https://git.uibcdf.org/MolI/sabueso/issues/125) | Closed after adopting the [entity investigation rule](pending_bugs/ligand_investigation_flag_ordering.md#use-the-approved-entity-rule-by-default) for new groupings |
| [#194](https://github.com/uibcdf/sabueso/issues/194) | [Sabueso Forgejo #126](https://git.uibcdf.org/MolI/sabueso/issues/126) and [MolI Forgejo #62](https://git.uibcdf.org/MolI/MolI/issues/62) | Track [deferred native Windows/macOS testing](DECISIONS.md#defer-native-windows-and-macos-testing-2026-11-30) and keep the [macOS exception and requalification](pending_proposals/macos_support_exception.md) available for platform and candidate review |
| [#193](https://github.com/uibcdf/sabueso/issues/193) | [Sabueso Forgejo #127](https://git.uibcdf.org/MolI/sabueso/issues/127) | Adopted [native @2 with explicit @1 compatibility](pending_proposals/card_knowledge_comparison_exploration.md) |
| [#108](https://github.com/uibcdf/sabueso/issues/108) | [Source coverage summary in Forgejo #22](https://git.uibcdf.org/MolI/sabueso/issues/22#issuecomment-8655) | Retain acquisition and bibliography scope and two original comment IDs |
| [#112](https://github.com/uibcdf/sabueso/issues/112) | [Release coordination summary in Forgejo #23](https://git.uibcdf.org/MolI/sabueso/issues/23#issuecomment-8656) | Carry the accepted functional milestone and exact-source candidate requirements forward; retain two original comment IDs |
| [#173](https://github.com/uibcdf/sabueso/issues/173) | [Sabueso Forgejo #128](https://git.uibcdf.org/MolI/sabueso/issues/128) | Carry the [bounded assembly interoperability gate](pending_proposals/structural_journey_acceptance_20261104.md) and remaining B3 review |
| [#186](https://github.com/uibcdf/sabueso/issues/186) and [#188](https://github.com/uibcdf/sabueso/issues/188) | [Sabueso Forgejo #129](https://git.uibcdf.org/MolI/sabueso/issues/129) | Adopted [measurement grouping @2](pending_proposals/measurement_correspondence_review_20261104.md#review-record) and [target scope @2](pending_bugs/bioactivity_target_scope.md) with explicit @1 replay and preserved saved results |
| [#167](https://github.com/uibcdf/sabueso/issues/167) and [#178](https://github.com/uibcdf/sabueso/issues/178) | [Transport context in Forgejo #124](https://git.uibcdf.org/MolI/sabueso/issues/124#issuecomment-8666) | Apply the existing [saved-file bounds](pending_proposals/exploration_file_transport.md) when aligning save and reopen in the explorer |
| [#174](https://github.com/uibcdf/sabueso/issues/174) | [Sabueso Forgejo #130](https://git.uibcdf.org/MolI/sabueso/issues/130) | Closed with [bounded JSON responses](SOURCE_ACCESS.md#json-response-budgets), including archive reuse and HTTP errors |
| [#157](https://github.com/uibcdf/sabueso/issues/157) and [#182](https://github.com/uibcdf/sabueso/issues/182) | [Sabueso Forgejo #131](https://git.uibcdf.org/MolI/sabueso/issues/131) | [Verified historical replay](CHECKPOINT.md#legacy-card-integrity) covers both controls. Preserve the original pin for legacy input with incomplete conflict seals or coerced glossary records. |

## GitHub to Forgejo

The 2026-11-19 export yielded **123 internal issues** (26
open and 97 closed) and **344 comments**
verified in Forgejo. The table records the state at import. Imported
threads include the original author, dates and links. The comment column
shows the number copied and the count reported by GitHub.

| GitHub | Forgejo | Imported state | Comments copied / reported |
| --- | --- | --- | ---: |
| [#1](https://github.com/uibcdf/sabueso/issues/1) | [#27](https://git.uibcdf.org/MolI/sabueso/issues/27) | closed | 1 / 1 |
| [#2](https://github.com/uibcdf/sabueso/issues/2) | [#28](https://git.uibcdf.org/MolI/sabueso/issues/28) | closed | 0 / 0 |
| [#3](https://github.com/uibcdf/sabueso/issues/3) | [#29](https://git.uibcdf.org/MolI/sabueso/issues/29) | closed | 2 / 2 |
| [#5](https://github.com/uibcdf/sabueso/issues/5) | [#30](https://git.uibcdf.org/MolI/sabueso/issues/30) | closed | 0 / 0 |
| [#6](https://github.com/uibcdf/sabueso/issues/6) | [#31](https://git.uibcdf.org/MolI/sabueso/issues/31) | closed | 8 / 8 |
| [#7](https://github.com/uibcdf/sabueso/issues/7) | [#32](https://git.uibcdf.org/MolI/sabueso/issues/32) | closed | 3 / 3 |
| [#10](https://github.com/uibcdf/sabueso/issues/10) | [#33](https://git.uibcdf.org/MolI/sabueso/issues/33) | closed | 3 / 3 |
| [#11](https://github.com/uibcdf/sabueso/issues/11) | [#34](https://git.uibcdf.org/MolI/sabueso/issues/34) | closed | 1 / 1 |
| [#13](https://github.com/uibcdf/sabueso/issues/13) | [#35](https://git.uibcdf.org/MolI/sabueso/issues/35) | closed | 1 / 1 |
| [#14](https://github.com/uibcdf/sabueso/issues/14) | [#36](https://git.uibcdf.org/MolI/sabueso/issues/36) | closed | 1 / 1 |
| [#19](https://github.com/uibcdf/sabueso/issues/19) | [#1](https://git.uibcdf.org/MolI/sabueso/issues/1) | open | 6 / 6 |
| [#20](https://github.com/uibcdf/sabueso/issues/20) | [#2](https://git.uibcdf.org/MolI/sabueso/issues/2) | open | 2 / 2 |
| [#21](https://github.com/uibcdf/sabueso/issues/21) | [#37](https://git.uibcdf.org/MolI/sabueso/issues/37) | closed | 4 / 4 |
| [#22](https://github.com/uibcdf/sabueso/issues/22) | [#3](https://git.uibcdf.org/MolI/sabueso/issues/3) | open | 0 / 0 |
| [#23](https://github.com/uibcdf/sabueso/issues/23) | [#38](https://git.uibcdf.org/MolI/sabueso/issues/38) | closed | 2 / 2 |
| [#24](https://github.com/uibcdf/sabueso/issues/24) | [#39](https://git.uibcdf.org/MolI/sabueso/issues/39) | closed | 0 / 0 |
| [#25](https://github.com/uibcdf/sabueso/issues/25) | [#40](https://git.uibcdf.org/MolI/sabueso/issues/40) | closed | 4 / 4 |
| [#26](https://github.com/uibcdf/sabueso/issues/26) | [#41](https://git.uibcdf.org/MolI/sabueso/issues/41) | closed | 1 / 1 |
| [#27](https://github.com/uibcdf/sabueso/issues/27) | [#42](https://git.uibcdf.org/MolI/sabueso/issues/42) | closed | 1 / 1 |
| [#28](https://github.com/uibcdf/sabueso/issues/28) | [#43](https://git.uibcdf.org/MolI/sabueso/issues/43) | closed | 4 / 4 |
| [#29](https://github.com/uibcdf/sabueso/issues/29) | [#4](https://git.uibcdf.org/MolI/sabueso/issues/4) | open | 4 / 4 |
| [#30](https://github.com/uibcdf/sabueso/issues/30) | [#5](https://git.uibcdf.org/MolI/sabueso/issues/5) | open | 1 / 1 |
| [#31](https://github.com/uibcdf/sabueso/issues/31) | [#44](https://git.uibcdf.org/MolI/sabueso/issues/44) | closed | 8 / 9 |
| [#33](https://github.com/uibcdf/sabueso/issues/33) | [#45](https://git.uibcdf.org/MolI/sabueso/issues/45) | closed | 1 / 1 |
| [#34](https://github.com/uibcdf/sabueso/issues/34) | [#46](https://git.uibcdf.org/MolI/sabueso/issues/46) | closed | 6 / 7 |
| [#35](https://github.com/uibcdf/sabueso/issues/35) | [#47](https://git.uibcdf.org/MolI/sabueso/issues/47) | closed | 1 / 1 |
| [#36](https://github.com/uibcdf/sabueso/issues/36) | [#6](https://git.uibcdf.org/MolI/sabueso/issues/6) | open | 0 / 0 |
| [#37](https://github.com/uibcdf/sabueso/issues/37) | [#48](https://git.uibcdf.org/MolI/sabueso/issues/48) | closed | 2 / 2 |
| [#38](https://github.com/uibcdf/sabueso/issues/38) | [#49](https://git.uibcdf.org/MolI/sabueso/issues/49) | closed | 1 / 1 |
| [#39](https://github.com/uibcdf/sabueso/issues/39) | [#50](https://git.uibcdf.org/MolI/sabueso/issues/50) | closed | 1 / 1 |
| [#40](https://github.com/uibcdf/sabueso/issues/40) | [#51](https://git.uibcdf.org/MolI/sabueso/issues/51) | closed | 1 / 1 |
| [#41](https://github.com/uibcdf/sabueso/issues/41) | [#52](https://git.uibcdf.org/MolI/sabueso/issues/52) | closed | 2 / 2 |
| [#42](https://github.com/uibcdf/sabueso/issues/42) | [#53](https://git.uibcdf.org/MolI/sabueso/issues/53) | closed | 1 / 1 |
| [#43](https://github.com/uibcdf/sabueso/issues/43) | [#54](https://git.uibcdf.org/MolI/sabueso/issues/54) | closed | 1 / 1 |
| [#44](https://github.com/uibcdf/sabueso/issues/44) | [#55](https://git.uibcdf.org/MolI/sabueso/issues/55) | closed | 1 / 1 |
| [#45](https://github.com/uibcdf/sabueso/issues/45) | [#56](https://git.uibcdf.org/MolI/sabueso/issues/56) | closed | 1 / 1 |
| [#46](https://github.com/uibcdf/sabueso/issues/46) | [#57](https://git.uibcdf.org/MolI/sabueso/issues/57) | closed | 1 / 1 |
| [#47](https://github.com/uibcdf/sabueso/issues/47) | [#58](https://git.uibcdf.org/MolI/sabueso/issues/58) | closed | 1 / 1 |
| [#48](https://github.com/uibcdf/sabueso/issues/48) | [#59](https://git.uibcdf.org/MolI/sabueso/issues/59) | closed | 1 / 1 |
| [#49](https://github.com/uibcdf/sabueso/issues/49) | [#60](https://git.uibcdf.org/MolI/sabueso/issues/60) | closed | 1 / 1 |
| [#50](https://github.com/uibcdf/sabueso/issues/50) | [#61](https://git.uibcdf.org/MolI/sabueso/issues/61) | closed | 1 / 1 |
| [#51](https://github.com/uibcdf/sabueso/issues/51) | [#62](https://git.uibcdf.org/MolI/sabueso/issues/62) | closed | 1 / 1 |
| [#52](https://github.com/uibcdf/sabueso/issues/52) | [#63](https://git.uibcdf.org/MolI/sabueso/issues/63) | closed | 1 / 1 |
| [#53](https://github.com/uibcdf/sabueso/issues/53) | [#7](https://git.uibcdf.org/MolI/sabueso/issues/7) | open | 0 / 0 |
| [#54](https://github.com/uibcdf/sabueso/issues/54) | [#64](https://git.uibcdf.org/MolI/sabueso/issues/64) | closed | 1 / 1 |
| [#55](https://github.com/uibcdf/sabueso/issues/55) | [#65](https://git.uibcdf.org/MolI/sabueso/issues/65) | closed | 1 / 1 |
| [#56](https://github.com/uibcdf/sabueso/issues/56) | [#66](https://git.uibcdf.org/MolI/sabueso/issues/66) | closed | 1 / 1 |
| [#57](https://github.com/uibcdf/sabueso/issues/57) | [#67](https://git.uibcdf.org/MolI/sabueso/issues/67) | closed | 1 / 1 |
| [#58](https://github.com/uibcdf/sabueso/issues/58) | [#68](https://git.uibcdf.org/MolI/sabueso/issues/68) | closed | 1 / 1 |
| [#59](https://github.com/uibcdf/sabueso/issues/59) | [#69](https://git.uibcdf.org/MolI/sabueso/issues/69) | closed | 1 / 1 |
| [#60](https://github.com/uibcdf/sabueso/issues/60) | [#8](https://git.uibcdf.org/MolI/sabueso/issues/8) | open | 2 / 2 |
| [#61](https://github.com/uibcdf/sabueso/issues/61) | [#70](https://git.uibcdf.org/MolI/sabueso/issues/70) | closed | 1 / 1 |
| [#62](https://github.com/uibcdf/sabueso/issues/62) | [#71](https://git.uibcdf.org/MolI/sabueso/issues/71) | closed | 1 / 1 |
| [#64](https://github.com/uibcdf/sabueso/issues/64) | [#72](https://git.uibcdf.org/MolI/sabueso/issues/72) | closed | 1 / 1 |
| [#65](https://github.com/uibcdf/sabueso/issues/65) | [#73](https://git.uibcdf.org/MolI/sabueso/issues/73) | closed | 1 / 1 |
| [#66](https://github.com/uibcdf/sabueso/issues/66) | [#74](https://git.uibcdf.org/MolI/sabueso/issues/74) | closed | 2 / 2 |
| [#67](https://github.com/uibcdf/sabueso/issues/67) | [#75](https://git.uibcdf.org/MolI/sabueso/issues/75) | closed | 1 / 1 |
| [#68](https://github.com/uibcdf/sabueso/issues/68) | [#76](https://git.uibcdf.org/MolI/sabueso/issues/76) | closed | 1 / 1 |
| [#69](https://github.com/uibcdf/sabueso/issues/69) | [#77](https://git.uibcdf.org/MolI/sabueso/issues/77) | closed | 1 / 1 |
| [#70](https://github.com/uibcdf/sabueso/issues/70) | [#78](https://git.uibcdf.org/MolI/sabueso/issues/78) | closed | 0 / 0 |
| [#71](https://github.com/uibcdf/sabueso/issues/71) | [#9](https://git.uibcdf.org/MolI/sabueso/issues/9) | open | 7 / 7 |
| [#72](https://github.com/uibcdf/sabueso/issues/72) | [#79](https://git.uibcdf.org/MolI/sabueso/issues/79) | closed | 0 / 0 |
| [#73](https://github.com/uibcdf/sabueso/issues/73) | [#80](https://git.uibcdf.org/MolI/sabueso/issues/80) | closed | 0 / 0 |
| [#74](https://github.com/uibcdf/sabueso/issues/74) | [#81](https://git.uibcdf.org/MolI/sabueso/issues/81) | closed | 0 / 0 |
| [#75](https://github.com/uibcdf/sabueso/issues/75) | [#82](https://git.uibcdf.org/MolI/sabueso/issues/82) | closed | 0 / 0 |
| [#76](https://github.com/uibcdf/sabueso/issues/76) | [#83](https://git.uibcdf.org/MolI/sabueso/issues/83) | closed | 4 / 4 |
| [#77](https://github.com/uibcdf/sabueso/issues/77) | [#84](https://git.uibcdf.org/MolI/sabueso/issues/84) | closed | 1 / 1 |
| [#78](https://github.com/uibcdf/sabueso/issues/78) | [#85](https://git.uibcdf.org/MolI/sabueso/issues/85) | closed | 1 / 1 |
| [#79](https://github.com/uibcdf/sabueso/issues/79) | [#86](https://git.uibcdf.org/MolI/sabueso/issues/86) | closed | 0 / 0 |
| [#80](https://github.com/uibcdf/sabueso/issues/80) | [#87](https://git.uibcdf.org/MolI/sabueso/issues/87) | closed | 2 / 2 |
| [#81](https://github.com/uibcdf/sabueso/issues/81) | [#88](https://git.uibcdf.org/MolI/sabueso/issues/88) | closed | 2 / 2 |
| [#82](https://github.com/uibcdf/sabueso/issues/82) | [#89](https://git.uibcdf.org/MolI/sabueso/issues/89) | closed | 3 / 3 |
| [#83](https://github.com/uibcdf/sabueso/issues/83) | [#10](https://git.uibcdf.org/MolI/sabueso/issues/10) | open | 5 / 9 |
| [#84](https://github.com/uibcdf/sabueso/issues/84) | [#11](https://git.uibcdf.org/MolI/sabueso/issues/11) | open | 2 / 2 |
| [#85](https://github.com/uibcdf/sabueso/issues/85) | [#90](https://git.uibcdf.org/MolI/sabueso/issues/90) | closed | 4 / 4 |
| [#86](https://github.com/uibcdf/sabueso/issues/86) | [#91](https://git.uibcdf.org/MolI/sabueso/issues/91) | closed | 1 / 1 |
| [#87](https://github.com/uibcdf/sabueso/issues/87) | [#12](https://git.uibcdf.org/MolI/sabueso/issues/12) | open | 0 / 0 |
| [#88](https://github.com/uibcdf/sabueso/issues/88) | [#13](https://git.uibcdf.org/MolI/sabueso/issues/13) | open | 6 / 6 |
| [#89](https://github.com/uibcdf/sabueso/issues/89) | [#92](https://git.uibcdf.org/MolI/sabueso/issues/92) | closed | 1 / 1 |
| [#90](https://github.com/uibcdf/sabueso/issues/90) | [#93](https://git.uibcdf.org/MolI/sabueso/issues/93) | closed | 4 / 4 |
| [#91](https://github.com/uibcdf/sabueso/issues/91) | [#14](https://git.uibcdf.org/MolI/sabueso/issues/14) | open | 17 / 20 |
| [#92](https://github.com/uibcdf/sabueso/issues/92) | [#15](https://git.uibcdf.org/MolI/sabueso/issues/15) | open | 12 / 15 |
| [#93](https://github.com/uibcdf/sabueso/issues/93) | [#94](https://git.uibcdf.org/MolI/sabueso/issues/94) | closed | 1 / 1 |
| [#94](https://github.com/uibcdf/sabueso/issues/94) | [#16](https://git.uibcdf.org/MolI/sabueso/issues/16) | open | 1 / 1 |
| [#95](https://github.com/uibcdf/sabueso/issues/95) | [#17](https://git.uibcdf.org/MolI/sabueso/issues/17) | open | 0 / 1 |
| [#96](https://github.com/uibcdf/sabueso/issues/96) | [#18](https://git.uibcdf.org/MolI/sabueso/issues/18) | open | 0 / 0 |
| [#97](https://github.com/uibcdf/sabueso/issues/97) | [#95](https://git.uibcdf.org/MolI/sabueso/issues/95) | closed | 2 / 2 |
| [#98](https://github.com/uibcdf/sabueso/issues/98) | [#19](https://git.uibcdf.org/MolI/sabueso/issues/19) | open | 3 / 5 |
| [#99](https://github.com/uibcdf/sabueso/issues/99) | [#96](https://git.uibcdf.org/MolI/sabueso/issues/96) | closed | 1 / 1 |
| [#100](https://github.com/uibcdf/sabueso/issues/100) | [#20](https://git.uibcdf.org/MolI/sabueso/issues/20) | open | 6 / 6 |
| [#101](https://github.com/uibcdf/sabueso/issues/101) | [#21](https://git.uibcdf.org/MolI/sabueso/issues/21) | open | 1 / 1 |
| [#102](https://github.com/uibcdf/sabueso/issues/102) | [#97](https://git.uibcdf.org/MolI/sabueso/issues/97) | closed | 4 / 4 |
| [#103](https://github.com/uibcdf/sabueso/issues/103) | [#98](https://git.uibcdf.org/MolI/sabueso/issues/98) | closed | 2 / 2 |
| [#104](https://github.com/uibcdf/sabueso/issues/104) | [#99](https://git.uibcdf.org/MolI/sabueso/issues/99) | closed | 3 / 3 |
| [#105](https://github.com/uibcdf/sabueso/issues/105) | [#100](https://git.uibcdf.org/MolI/sabueso/issues/100) | closed | 3 / 3 |
| [#106](https://github.com/uibcdf/sabueso/issues/106) | [#101](https://git.uibcdf.org/MolI/sabueso/issues/101) | closed | 2 / 2 |
| [#108](https://github.com/uibcdf/sabueso/issues/108) | [#22](https://git.uibcdf.org/MolI/sabueso/issues/22) | open | 62 / 91 |
| [#110](https://github.com/uibcdf/sabueso/issues/110) | [#102](https://git.uibcdf.org/MolI/sabueso/issues/102) | closed | 9 / 9 |
| [#112](https://github.com/uibcdf/sabueso/issues/112) | [#23](https://git.uibcdf.org/MolI/sabueso/issues/23) | open | 33 / 168 |
| [#113](https://github.com/uibcdf/sabueso/issues/113) | [#103](https://git.uibcdf.org/MolI/sabueso/issues/103) | closed | 2 / 2 |
| [#114](https://github.com/uibcdf/sabueso/issues/114) | [#104](https://git.uibcdf.org/MolI/sabueso/issues/104) | closed | 2 / 2 |
| [#115](https://github.com/uibcdf/sabueso/issues/115) | [#105](https://git.uibcdf.org/MolI/sabueso/issues/105) | closed | 2 / 2 |
| [#116](https://github.com/uibcdf/sabueso/issues/116) | [#106](https://git.uibcdf.org/MolI/sabueso/issues/106) | closed | 1 / 1 |
| [#117](https://github.com/uibcdf/sabueso/issues/117) | [#107](https://git.uibcdf.org/MolI/sabueso/issues/107) | closed | 1 / 1 |
| [#118](https://github.com/uibcdf/sabueso/issues/118) | [#108](https://git.uibcdf.org/MolI/sabueso/issues/108) | closed | 1 / 1 |
| [#119](https://github.com/uibcdf/sabueso/issues/119) | [#109](https://git.uibcdf.org/MolI/sabueso/issues/109) | closed | 3 / 3 |
| [#120](https://github.com/uibcdf/sabueso/issues/120) | [#110](https://git.uibcdf.org/MolI/sabueso/issues/110) | closed | 3 / 3 |
| [#121](https://github.com/uibcdf/sabueso/issues/121) | [#111](https://git.uibcdf.org/MolI/sabueso/issues/111) | closed | 6 / 6 |
| [#122](https://github.com/uibcdf/sabueso/issues/122) | [#112](https://git.uibcdf.org/MolI/sabueso/issues/112) | closed | 1 / 2 |
| [#123](https://github.com/uibcdf/sabueso/issues/123) | [#113](https://git.uibcdf.org/MolI/sabueso/issues/113) | closed | 1 / 2 |
| [#124](https://github.com/uibcdf/sabueso/issues/124) | [#114](https://git.uibcdf.org/MolI/sabueso/issues/114) | closed | 1 / 2 |
| [#125](https://github.com/uibcdf/sabueso/issues/125) | [#115](https://git.uibcdf.org/MolI/sabueso/issues/115) | closed | 1 / 2 |
| [#126](https://github.com/uibcdf/sabueso/issues/126) | [#116](https://git.uibcdf.org/MolI/sabueso/issues/116) | closed | 1 / 2 |
| [#127](https://github.com/uibcdf/sabueso/issues/127) | [#117](https://git.uibcdf.org/MolI/sabueso/issues/117) | closed | 1 / 2 |
| [#128](https://github.com/uibcdf/sabueso/issues/128) | [#118](https://git.uibcdf.org/MolI/sabueso/issues/118) | closed | 3 / 4 |
| [#147](https://github.com/uibcdf/sabueso/issues/147) | [#119](https://git.uibcdf.org/MolI/sabueso/issues/119) | closed | 2 / 2 |
| [#149](https://github.com/uibcdf/sabueso/issues/149) | [#120](https://git.uibcdf.org/MolI/sabueso/issues/120) | closed | 3 / 3 |
| [#150](https://github.com/uibcdf/sabueso/issues/150) | [#121](https://git.uibcdf.org/MolI/sabueso/issues/121) | closed | 1 / 1 |
| [#151](https://github.com/uibcdf/sabueso/issues/151) | [#122](https://git.uibcdf.org/MolI/sabueso/issues/122) | closed | 2 / 2 |
| [#152](https://github.com/uibcdf/sabueso/issues/152) | [#24](https://git.uibcdf.org/MolI/sabueso/issues/24) | open | 0 / 0 |
| [#187](https://github.com/uibcdf/sabueso/issues/187) | [#123](https://git.uibcdf.org/MolI/sabueso/issues/123) | closed | 1 / 3 |
| [#195](https://github.com/uibcdf/sabueso/issues/195) | [#25](https://git.uibcdf.org/MolI/sabueso/issues/25) | open | 0 / 0 |
| [#196](https://github.com/uibcdf/sabueso/issues/196) | [#26](https://git.uibcdf.org/MolI/sabueso/issues/26) | open | 0 / 0 |

## Historical references awaiting recovery

These references occur in versioned documents or commits and were absent
from the authenticated GitHub listing. The evidence identifies the reference.
Verify authorship and availability when the source becomes accessible.

| GitHub | Type | Evidence |
| --- | --- | --- |
| [#32](https://github.com/uibcdf/sabueso/issues/32) | Issue | [sabueso, quantities.md:3](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/archive/quantities.md#L3) |
| [#109](https://github.com/uibcdf/sabueso/issues/109) | Issue | [moli, python_314_workspace.md:130](https://git.uibcdf.org/MolI/moli/src/commit/42363d57e809727b6cd228b944d4638b4796c23f/devguide/archive/python_314_workspace.md#L130) |
| [#129](https://github.com/uibcdf/sabueso/issues/129) | Issue | [sabueso, CHECKPOINT.md:235](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/archive/consolidation_2026-10-08/CHECKPOINT.md#L235) |
| [#130](https://github.com/uibcdf/sabueso/issues/130) | Issue | [sabueso, CHECKPOINT.md:219](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/archive/consolidation_2026-10-08/CHECKPOINT.md#L219) |
| [#131](https://github.com/uibcdf/sabueso/issues/131) | Issue | [sabueso, CHECKPOINT.md:204](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/archive/consolidation_2026-10-08/CHECKPOINT.md#L204) |
| [#132](https://github.com/uibcdf/sabueso/issues/132) | Issue | [sabueso, DECISIONS.md:1840](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/DECISIONS.md#L1840) |
| [#133](https://github.com/uibcdf/sabueso/issues/133) | Issue | [sabueso, RISKS_AND_OPEN_QUESTIONS.md:475](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/RISKS_AND_OPEN_QUESTIONS.md#L475) |
| [#137](https://github.com/uibcdf/sabueso/issues/137) | Issue | [sabueso, RISKS_AND_OPEN_QUESTIONS.md:435](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/RISKS_AND_OPEN_QUESTIONS.md#L435) |
| [#138](https://github.com/uibcdf/sabueso/issues/138) | Issue | [sabueso, comparative_explanations.md:54](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/pending_proposals/comparative_explanations.md#L54) |
| [#139](https://github.com/uibcdf/sabueso/issues/139) | Issue | [sabueso, comparative_tissue_scope.md:84](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/pending_proposals/comparative_tissue_scope.md#L84) |
| [#140](https://github.com/uibcdf/sabueso/issues/140) | Issue | [sabueso, uniref_pagination.md:3](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/archive/uniref_pagination.md#L3) |
| [#141](https://github.com/uibcdf/sabueso/issues/141) | Issue | [sabueso, gnomad_observation.md:5](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/pending_proposals/gnomad_observation.md#L5) |
| [#142](https://github.com/uibcdf/sabueso/issues/142) | Issue | [sabueso, RISKS_AND_OPEN_QUESTIONS.md:407](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/RISKS_AND_OPEN_QUESTIONS.md#L407) |
| [#143](https://github.com/uibcdf/sabueso/issues/143) | Issue | [sabueso, RISKS_AND_OPEN_QUESTIONS.md:408](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/RISKS_AND_OPEN_QUESTIONS.md#L408) |
| [#144](https://github.com/uibcdf/sabueso/issues/144) | Issue | [sabueso, RISKS_AND_OPEN_QUESTIONS.md:422](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/RISKS_AND_OPEN_QUESTIONS.md#L422) |
| [#146](https://github.com/uibcdf/sabueso/issues/146) | Issue | [sabueso, scientific_dossier_criterion_integrity.md:3](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/archive/scientific_dossier_criterion_integrity.md#L3) |
| [#148](https://github.com/uibcdf/sabueso/issues/148) | Issue | [sabueso, CHECKPOINT.md:1170](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/CHECKPOINT.md#L1170) |
| [#153](https://github.com/uibcdf/sabueso/issues/153) | Issue | [sabueso, CONTINUATION_PLAN_20261104.md:824](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/CONTINUATION_PLAN_20261104.md#L824) |
| [#154](https://github.com/uibcdf/sabueso/issues/154) | Issue | [sabueso, CHECKPOINT.md:149](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/CHECKPOINT.md#L149) |
| [#155](https://github.com/uibcdf/sabueso/issues/155) | Issue | [sabueso, CONTINUATION_PLAN_20261104.md:826](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/CONTINUATION_PLAN_20261104.md#L826) |
| [#156](https://github.com/uibcdf/sabueso/issues/156) | Issue | [sabueso, RISKS_AND_OPEN_QUESTIONS.md:324](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/RISKS_AND_OPEN_QUESTIONS.md#L324) |
| [#157](https://github.com/uibcdf/sabueso/issues/157) | Issue | [sabueso, RISKS_AND_OPEN_QUESTIONS.md:331](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/RISKS_AND_OPEN_QUESTIONS.md#L331) |
| [#158](https://github.com/uibcdf/sabueso/issues/158) | Issue | [sabueso, CHECKPOINT.md:1511](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/CHECKPOINT.md#L1511) |
| [#160](https://github.com/uibcdf/sabueso/issues/160) | Issue | [sabueso, card_annotation_regions.md:17](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/pending_proposals/card_annotation_regions.md#L17) |
| [#162](https://github.com/uibcdf/sabueso/issues/162) | Issue | [sabueso, RISKS_AND_OPEN_QUESTIONS.md:307](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/RISKS_AND_OPEN_QUESTIONS.md#L307) |
| [#163](https://github.com/uibcdf/sabueso/issues/163) | Issue | [sabueso, RISKS_AND_OPEN_QUESTIONS.md:298](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/RISKS_AND_OPEN_QUESTIONS.md#L298) |
| [#164](https://github.com/uibcdf/sabueso/issues/164) | Issue | [sabueso, CONTINUATION_PLAN_20261104.md:828](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/CONTINUATION_PLAN_20261104.md#L828) |
| [#165](https://github.com/uibcdf/sabueso/issues/165) | Issue | [sabueso, quaternary_interpretation_scope.md:3](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/pending_bugs/quaternary_interpretation_scope.md#L3) |
| [#166](https://github.com/uibcdf/sabueso/issues/166) | Issue | [sabueso, selected_value_source_alias.md:3](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/pending_bugs/selected_value_source_alias.md#L3) |
| [#167](https://github.com/uibcdf/sabueso/issues/167) | Issue | [sabueso, GLOBAL_AUDIT_20261104.md:403](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/GLOBAL_AUDIT_20261104.md#L403) |
| [#168](https://github.com/uibcdf/sabueso/issues/168) | Issue | [sabueso, structure_relationship_scope.md:3](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/pending_bugs/structure_relationship_scope.md#L3) |
| [#169](https://github.com/uibcdf/sabueso/issues/169) | Issue | [sabueso, experimental_structure_admission.md:3](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/pending_bugs/experimental_structure_admission.md#L3) |
| [#170](https://github.com/uibcdf/sabueso/issues/170) | Issue | [sabueso, experimental_structure_coordinates.md:3](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/pending_bugs/experimental_structure_coordinates.md#L3) |
| [#171](https://github.com/uibcdf/sabueso/issues/171) | Issue | [sabueso, DECISIONS.md:5774](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/DECISIONS.md#L5774) |
| [#172](https://github.com/uibcdf/sabueso/issues/172) | Issue | [sabueso, dossier_active_site_selection.md:3](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/pending_bugs/dossier_active_site_selection.md#L3) |
| [#173](https://github.com/uibcdf/sabueso/issues/173) | Issue | [sabueso, assembly_nonpolymer_binding.md:3](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/pending_proposals/assembly_nonpolymer_binding.md#L3) |
| [#174](https://github.com/uibcdf/sabueso/issues/174) | Issue | [sabueso, GLOBAL_AUDIT_20261104.md:405](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/GLOBAL_AUDIT_20261104.md#L405) |
| [#175](https://github.com/uibcdf/sabueso/issues/175) | Issue | [sabueso, RISKS_AND_OPEN_QUESTIONS.md:249](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/RISKS_AND_OPEN_QUESTIONS.md#L249) |
| [#178](https://github.com/uibcdf/sabueso/issues/178) | Issue | [sabueso, card_compressor_comparison.md:3](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/pending_proposals/card_compressor_comparison.md#L3) |
| [#180](https://github.com/uibcdf/sabueso/issues/180) | Issue | [sabueso, structure_ligand_inputs.md:3](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/pending_bugs/structure_ligand_inputs.md#L3) |
| [#181](https://github.com/uibcdf/sabueso/issues/181) | Issue | [sabueso, entity_qualifier_parents.md:3](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/pending_bugs/entity_qualifier_parents.md#L3) |
| [#182](https://github.com/uibcdf/sabueso/issues/182) | Issue | [sabueso, entity_qualifier_parents.md:54](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/pending_bugs/entity_qualifier_parents.md#L54) |
| [#183](https://github.com/uibcdf/sabueso/issues/183) | Issue | [sabueso, CHECKPOINT_before_onboarding_20261106.md:312](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/archive/CHECKPOINT_before_onboarding_20261106.md#L312) |
| [#184](https://github.com/uibcdf/sabueso/issues/184) | Issue | [sabueso, GLOBAL_AUDIT_20261104.md:268](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/GLOBAL_AUDIT_20261104.md#L268) |
| [#185](https://github.com/uibcdf/sabueso/issues/185) | Issue | [sabueso, GLOBAL_AUDIT_20261104.md:269](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/GLOBAL_AUDIT_20261104.md#L269) |
| [#186](https://github.com/uibcdf/sabueso/issues/186) | Issue | [sabueso, GLOBAL_AUDIT_20261104.md:270](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/GLOBAL_AUDIT_20261104.md#L270) |
| [#188](https://github.com/uibcdf/sabueso/issues/188) | Issue | [sabueso, bioactivity_target_scope.md:3](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/pending_bugs/bioactivity_target_scope.md#L3) |
| [#189](https://github.com/uibcdf/sabueso/issues/189) | Issue | [sabueso, CONTINUATION_PLAN_20261104.md:215](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/CONTINUATION_PLAN_20261104.md#L215) |
| [#191](https://github.com/uibcdf/sabueso/issues/191) | Issue | [sabueso, retained_display_filter.md:3](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/pending_bugs/retained_display_filter.md#L3) |
| [#192](https://github.com/uibcdf/sabueso/issues/192) | Issue | [sabueso, ligand_investigation_flag_ordering.md:3](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/pending_bugs/ligand_investigation_flag_ordering.md#L3) |
| [#193](https://github.com/uibcdf/sabueso/issues/193) | Issue | [sabueso, CHECKPOINT.md:1339](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/CHECKPOINT.md#L1339) |
| [#194](https://github.com/uibcdf/sabueso/issues/194) | Issue | [sabueso, README.md:104](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/README.md#L104) |
| [#197](https://github.com/uibcdf/sabueso/issues/197) | Issue | [sabueso, deck_exploration_contract_0160.md:76](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/pending_proposals/deck_exploration_contract_0160.md#L76) |
| #107 | Unclassified | [moli, restore_live_codecov_badges.md:27](https://git.uibcdf.org/MolI/moli/src/commit/42363d57e809727b6cd228b944d4638b4796c23f/devguide/archive/restore_live_codecov_badges.md#L27) |
| #135 | Unclassified | [sabueso, gtex_observation_checkpoint.json:7](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/pending_proposals/gtex_observation_checkpoint.json#L7) |
| #136 | Unclassified | [sabueso, shared_source_terms_checkpoint.json:4](https://git.uibcdf.org/MolI/sabueso/src/commit/bf4fb0c25264b9269c0fbd6113923dec30779520/devguide/pending_proposals/shared_source_terms_checkpoint.json#L4) |
| #161 | Unclassified | [sabueso@f206474](https://git.uibcdf.org/MolI/sabueso/commit/f206474847fd15dece0dd6341449d5473b0b7930) |

Numbering gaps without a documented reference (9)

#63, #111, #134, #145, #159, #176–#177, #179, #190.

188 comments remain pending across 17 imported threads.
Append recovered comments to the mapped thread using their original IDs and
provenance. Extend the table with the source ID and Forgejo number when a
missing issue is recovered.
