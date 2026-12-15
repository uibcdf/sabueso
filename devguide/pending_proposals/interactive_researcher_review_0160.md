---
summary: First guided public BTS walkthrough and prepared researcher tasks for 0.16.0.
issue: https://git.uibcdf.org/MolI/sabueso/issues/124
status: open
opened: 2026-11-13
verification: guided_researcher_walkthrough
area: [human-exploration, acceptance, standalone]
---

# Interactive 0.16.0 researcher review

Status: **first guided researcher walkthrough complete.** Further task-based
researcher exercises will provide concrete interaction and design proposals.
The review covers usability and Deck semantics from historical #154 and #153. Use
[Forgejo #124](https://git.uibcdf.org/MolI/sabueso/issues/124) for current
observations and the [implementation plan](interactive_implementation_0160.md)
for S6 status.

## First guided researcher walkthrough — 2026-11-24

The participant operated Sabueso `94a90c84` over SSH/X11 with the public Deck
and the verified MolSysSketcher `81520178` development handoff. After correcting
the login account and using explicit paths, the Qt window opened on the
participant's workstation.

| Task | Observation |
| --- | --- |
| Read the Deck | The first impression was two proteins, two small molecules and a disease. The two protein entries are occurrences of the same P52270 capture. Check how clearly the Deck communicates that distinction in a later exercise. |
| Find an original fact and its source | The participant found *Trypanosoma cruzi*, identified UniProt and inspected the value and source. The detail view exposed technical labels including `Literal` and `source_assertion_ids`. |
| Go from a structural ligand instance to its Card | The participant found BTS in the structural instance list and needed guidance to open the Card via retained-content search. Replaying that path confirmed the instance actions lead to its fields and structural support. A direct action from an instance with an exact retained Card destination is a candidate for a later design exercise. |
| Inspect the ligand drawing | The BTS drawing was visible alongside the Card's molecular fields. The participant confirmed that selection and zoom survived returning to the drawing. |
| Save and reopen | The participant noticed the wait, and confirmed that the workspace reopened in the same reading. The session produced an 8,341,212-byte workspace. The participant's report gives a perceived delay. A timed run is still needed. |

The participant saw potential in the explorer and found parts of the workflow
confusing. They want a clearer, more intuitive and calmer interface. They prefer
to bring concrete proposals from later use exercises. Activity and assay task
outcomes, exact Back after reopening, and temporary reference behavior still
need participant observations. This guided session contributes to S6.1.

The next development block prioritizes reliable launch, persistence and
recovery. A single offline backend replay of the retained 8.34 MB workspace
took 29.2 s for the initial open, 42.5 s to save again, and 30.2 s to reopen
the new file. The original reading, Deck context, offset and trail matched.
The replay used two CPUs, peaked at 512 MiB of sampled process-tree RSS,
and preserved the original file hash. These timings describe the backend
replay. The participant's wait was reported without a stopwatch.

Profile the phases of save and reopen against this workspace and continue to
verify exact restoration. Check what launch and recovery diagnostics an
operator needs. The raw notes, original workspace and replay logs stay in the
owned local inspection folder through the operational follow-up.

## Internal BTS walkthrough

On 2026-11-23, the public Deck in Qt at 1280 × 900 supported keeping a
retained protein source pinned from its fifth occurrence.
Searching for `BTS` and taking **Sources / questions** on `pdb.ligand:BTS`
led to the captured ligand. **Activity Context** led to activity `24815542`,
whose retained measurement displays `33000.0 nanomolar`. The assay context
(`CHEMBL5138431`) and full original publication context (`35189560`) opened in
the primary pane while the reference remained visible. The procedure used
both pointer and keyboard input.

After returning to the original five-occurrence Deck, saving took 93.9 s and
reopening in the same Qt session took 45.3 s. The pinned source remained visible
through the save and cleared on reopen. A new Qt window rejected the generated
19,590,793-byte file through **Open reading**, showing the 16 MiB opening limit.
Launching Qt with `--reading` on the same bytes restored all five occurrences,
including the repeated protein, with the reference cleared. The picker check
used the actual saved file and the normal file-input handler.

| Observed on screen | Follow-up to evaluate |
| --- | --- |
| **Open reading** refused a workspace emitted by **Save workspace**. | The [picker correction](#saved-reading-picker-correction) aligns save and reopen admission and receives the same file in a fresh Qt session. |
| The same **Sources / questions** label opens the route to the captured ligand and the route to assay/publication context. **Open** and **Support** sit beside it. | The [BTS navigation update](#bts-navigation-and-measurement) gives these retained routes specific names. |
| The measurement appears below several technical fields in the default card. The context panel also occupies a third of the workspace after pinning, and compact headings split technical role names in the remaining reading columns. | The [BTS navigation update](#bts-navigation-and-measurement) brings the original measurement forward. Reading widths and compact titles remain topics for participant observation. |

These developer observations inform later unaided tasks. Track the follow-up in
[Forgejo #124](https://git.uibcdf.org/MolI/sabueso/issues/124). Local captures,
logs and the generated workspace are retained under
`recovered_work/interactive-internal-walkthrough-20261123-1/` on the development
machine. The walkthrough used source `93d212349ae8f0ba81e212ef65fea21e7050f5fa`
with editable Sabueso, Python 3.14.10, PySide6 6.11.2 and aiohttp 3.14.5.

## BTS navigation and measurement

In the public Deck, **Ligand context** on the typed ligand entity leads to
**Open retained ligand**. The activity record's **Activity sources** menu
offers **Open original assay** for the source-linked assay and
**Open full publication** for the retained publication context. These labels
follow existing original item actions and preserve the Deck occurrence and
its trail. An ordinary field containing a ligand-like key keeps its usual
actions.

Cards show a reported activity quantity with its retained relation and unit.
A single visible activity record shows this measurement below the reading
title, including in compact values mode. With several records, each applicable
card leads with its own measurement. Table keeps its native preview column
order and the original item remains available for complete detail.

The [Qt receiving record](../evidence/interactive_bts_navigation_checkpoint_20261124.json)
binds the original activity `24815542`, the `= 33000.0 nanomolar` display,
assay `CHEMBL5138431`, publication `35189560`, exact Back and the separate
pinned reference. The local source-linked drawing was also used in the first
guided walkthrough.

## Saved-reading picker correction

The loopback service supplies per-file opening limits to the renderer.
**Open reading** uses the native 64 MiB encoded ceiling. Native decoding keeps
its separate 64 MiB byte ceiling and existing complete original validation.
**Open Card** and **Open Deck** use a 16 MiB input budget. The service checks the
active revision before admitting a saved upload. Oversized or invalid input
leaves the current workspace and temporary reference available.

The [local checkpoint](../evidence/interactive_reading_upload_checkpoint_20261123.json)
binds the fresh Qt checks on the original 19,590,793-byte workspace and the
small controls for exact, oversized, malformed and chunked requests. The
picker restored all five Deck occurrences in 50.9 s in a fresh Linux/Xvfb
session after the other Sabueso test gates finished. Peak summed RSS across
the complete UI check was 1.46 GiB. The same picker took 98.1 s while pytest
shared the two allowed CPUs. These are observations for this file and host.

## Maintainer preparation

Use the editable `MolI_dev@3.14` environment and the
[local BTS launch instructions](interactive_2d_component_0160.md#local-bts-integration-2026-11-24).
For an SSH session, verify that the intended login account resolves the
checkout, that **--help** lists **--sketcher-handoff**, and that the forwarded
display accepts X11 clients. Use explicit paths for inputs and outputs when
launching outside the checkout.

Choose new owned paths; do not reuse or overwrite another session's directories.
Record source SHA, dependency cohort, screen/input accessibility needs and the
prepared `inputs.json`. Prepare the save/restart task from the returned Deck or
a bounded reading. The full deep BTS activity trail can reach the decoded
workspace limit. Note any refusal and whether the participant recovers.
Open the saved workspace from **Open reading** in a fresh session. The launcher
also accepts `--reading <saved-workspace>` with a new output directory. The
supplied Card/Deck tasks run offline.
Molecular tasks require a separately supplied public model and the experimental
provider cohort; keep their unestablished correspondence visible. Do not present
the experimental panel as mapped annotation navigation.

## Tasks without coaching

| Task | Observe, without supplying the answer |
| --- | --- |
| Orient in the Deck | Can the participant explain the repeated protein occurrence, original membership and the selected versus complete Deck? |
| Explore P52270 | Can they find organism/sequence/annotations and their original source, and distinguish text positions from structural coordinates? |
| Follow BTS | Search retained content for BTS, inspect its original related Entity, open the supplied small-molecule Card and explain why a matching label would not suffice |
| Explore the ligand in 2D | Launch the [local BTS development route](interactive_2d_component_0160.md#local-bts-integration-2026-11-24). Ask the participant to select an atom or bond, follow its original declaration and return to the same ligand reading. |
| Inspect activity | Open Targets, measurements and assay context, the supplied target, native group and record; read value/unit and original assay/full publication |
| Consult a reference while reading activity | Keep an original protein source visible while following BTS activity. Observe whether the participant finds the pin and [comparison](interactive_reference_reading_0160.md#compare-readings) controls, reads both panels with the keyboard, finds Context and returns to their previous arrangement. Ask what they expect to find after reopening the workspace. |
| Return exactly | Return to the original Deck selection and repeated occurrence without silently querying a source or changing the original revision |
| Compare presentations | Choose Cards/Table, inspect complete fields beyond previews, and use a disease relationship graph without treating its edges as new Evidence |
| Save and restart | Save workspace, close and reopen using the prepared route. Identify retained query/history scope and which parts of the previous workspace are absent |
| Handle uncertainty | Explain `not_saved`, missing source statements, unavailable supplied context and an explicit failed source outcome without interpreting absence as a negative finding |

Separate explicit source-query tasks may use the public fixture receiving service
under maintainer observation. Distinguish frozen-client behavior from live-source
availability, and synthetic latency from a source-speed measurement. Check that
reading stays possible, cancellation discards, and a late result needs explicit
opening after a reading change. Do not require credentials or an LLM.

### Short follow-up on opening and returning to a source

The 2026-11-28 deferral is lifted for Linux visual work. Use the
[local launch bundle](#resume-linux-participant-receiving) for the next
participant session.

Use the public BTS Deck, the saved researcher activity reading and the
single-Card site reading from the [three-reader comparison](interactive_workspace_reader_scope_20261124.md#compare-complete-and-scoped-qt-journeys).
Keep the portable originals fixed. Prepare a separate output directory for
the opt-in reader, open the corresponding original once, and restart the
application before the participant's cached opening. Let the participant
act unaided and withhold expected times and gestures.

1. In the Deck, find the second occurrence of P52270, read a retained
   source statement and return to the same occurrence. Explain how the
   two appearances relate to their Card.
2. Reopen the saved activity reading. Find one original source for the
   ligand, then return to the point where you started. Report when the
   reading first felt usable.
3. From a site comparison, find an original assertion, save the workspace,
   close the application and reopen your saved file. Return to the parent
   reading and explain what stayed available.

Record any coaching, mistaken destination, fallback wait, save or reopen
refusal, and the participant's explanation of the source and return point.
Record outcomes for each task in the worksheet.

### Resume Linux participant receiving

Use the [tracked launcher](../../devtools/explorer_review.py) in
`MolI_dev@3.14` with the [shared inputs](../README.md#shared-development-data).
The offline check verifies the manifests and opens the seven original
inputs in the application service without launching Qt. It gives no
participant, worker or rendering result.

```bash
python devtools/explorer_review.py --check
```

For [#153](https://git.uibcdf.org/MolI/sabueso/issues/153) start with
`sources` or `comparison` for the 0.17.0 workspaces. In a graphical Linux
session run one case at a time. The parent below is an example for
disposable local sessions. Keep any authorized reusable results according
to the shared storage policy.

```bash
python devtools/explorer_review.py sources --output-parent build/reviews
```

Other cases open the public mixed Deck (`bts`), BTS publication
(`bts-reading`), site comparison (`sites`), PGA and SO4 Deck (`ligands`)
or linked 1BRS with independent 1TCD (`1brs`). Use `--data-root` for
a shared data directory outside the checkout. Each launch uses the
active Python and a separate output directory.

The automated BTS journey follows the retained ligand from the second
P52270 occurrence to the original activity with units, original assay and
publication. It saves the workspace and restores the same publication,
Card trail and filtered Deck from the original saved bytes in a fresh Qt
application. Use the worksheet for unaided task observations when a person
has access to the graphical session.
[Automated graphical receipt](../evidence/interactive_linux_visual_20261201.json)

On 2026-12-01 a participant used the public mixed Deck on a Linux desktop
with X11 forwarding from the editable development checkout. They identified
the second `UniProt:P52270` entry from `Occurrence 1` and `Occurrence 5`,
and interpreted those numbers as positions in the full Deck. They asked
what the exercise meant by consulting an original source statement. After
an example and directions to **Sources**, they confirmed that **Back**
returned to `Occurrence 5`. A further discoverability check needs a concrete
prompt that leaves the choice of control to the participant. Opening time
and the specific record remain unrecorded.

In the saved BTS publication exercise, the participant asked whether the
PubMed ID was the requested record. The facilitator explained the difference
between PubMed `35189560` and ChEMBL assay `CHEMBL5138431`. The participant
reported that they could not locate the assay and accidentally closed the
second window. The facilitator reopened the same saved publication for a
guided retry. Replaying Back on the same saved file shows the ChEMBL assay
source statement as the second item and **Open original assay** on item 12
of 18. The position is a candidate explanation for the missed action. The
opening time remains unrecorded.

The participant reported that navigation was hard, the first view contained
too much small text, and Ctrl++ did not enlarge it. The follow-up increases
reading and control text sizes and uses Qt's native window zoom. Activity sources
starts with the exact assay and publication actions. Activity details keeps the
original order and the complete reading, and Reading history keeps the return
points. The assay and publication start with their retained descriptive fields.
Context help is available through its disclosure. After reopening the revised
window on Nauta, the participant confirmed that the default text appeared larger
and that **Ctrl++** and **Ctrl+-** enlarged and reduced it. The participant
recognized the publication title, PubMed ID, journal and year, then asked
where to find the related ChEMBL assay. After being directed to **Back** and
**Open original assay**, they confirmed that they saw the assay and returned
through **Open full publication**. Finding the route from the article still
required guidance.
[Qt reading and zoom receipt](../evidence/interactive_bts_reading_usability_20261201.json)

In a later Nauta session with one window, the maintainer started at the same
saved BTS publication. Given the scientific task, the maintainer reported
`CHEMBL5138431` and confirmed returning to the publication. The facilitator
gave no navigation hints during the retry. The same participant had received
guidance in the earlier session. Time and any remaining hesitation are
unrecorded.

In the site comparison follow-up, the participant saved and closed the
separate P52270 window. The portable file restores the detail reading for
the BTS ligand contact comparison. The current reader verifies Back to the
comparison list and then to the Card overview. The participant confirmed
that the same file opened at the contact detail in a fresh Qt window on Nauta
and that Back returned to the comparison list. The participant then saved
with the InterPro record `SA_InterPro_P52270_9d04577149e50b10` open. The reader
verified that the new file opens at the exact assertion, with Back through the
original BTS context, the comparison list and the Card overview. In the fresh
Nauta window the participant confirmed the comparison-list heading after Back.

## Worksheet and decision

Record one row per participant/task:

| Participant role | Task | Completed unaided / assisted / not completed | Time | Expected versus understood meaning | Navigation/accessibility obstacle | Follow-up owner |
| --- | --- | --- | --- | --- | --- | --- |
| Researcher | First guided BTS walkthrough | Reported in the [session summary](#first-guided-researcher-walkthrough--2026-11-24) | Perceived delay on save | Same reading recovered | Technical source labels and indirect route from structural instance to Card | Forgejo #124 |
| Maintainer | Locate the second P52270 occurrence, inspect an original source and return | Second occurrence identified before coaching, exact return confirmed after coaching | Unrecorded | Occurrence numbers identify Deck positions | The task wording for consulting a source needed a concrete example | Forgejo #124 |
| Maintainer | Find the ChEMBL assay from the reopened BTS publication and return | Completed with guidance on the revised interface | Unrecorded | Recognized the citation fields, saw the assay and returned to the publication | Asked where to find the assay on the publication view | Forgejo #124 |
| Maintainer | Retry the saved BTS publication-to-assay round trip | Completed without navigation hints during this attempt, following earlier guided practice | Unrecorded | Reported `CHEMBL5138431` and confirmed return to the publication | Unreported | Forgejo #124 |
| Maintainer | Adjust text size in the reopened BTS reading on the desktop | Confirmed on the revised interface | Unrecorded | Default text is larger and Ctrl++ and Ctrl+- adjust it in both directions | Small text and inactive zoom on the original interface | Forgejo #124 |
| Maintainer | Save and reopen a site comparison and verify source and Back | Contact detail reopen and Back confirmed, followed by a guided InterPro source save and return to the comparison list after reopening | Unrecorded | The source save retains the assertion and its three parent views | Opening the source used a named example and directions | Forgejo #124 |

Use public or sanitized observations. Collect task success and understanding,
including keyboard focus, scroll/panel discoverability and confusion between
source declarations, interpretations and project Evidence. Automated screenshots
and passing assertions cannot fill these human fields. The maintainer records
functional acceptance or concrete revisions separately from independent review,
workload budget agreement, exact-source CI, installed artifacts and publication.
No review or acceptance is claimed by creating this worksheet.
