---
summary: Measured workspace save and reopen costs with complete original verification.
issue: uibcdf/sabueso#153
status: open
opened: 2026-11-15
verification: implementation_receiving
area: [human-exploration, persistence, performance]
---

# Original workspace cost and guarded composition

## Phases on the first researcher workspace (2026-11-24)

The [internal milestone receipt](../evidence/interactive_development_milestone_0160_20261124.json)
records a single offline backend replay of the researcher session's 8.34 MB
original. Saving again took 45.7 s. Composition took 13.3 s, verification and
restoration took 30.0 s, and the compressed write took 1.2 s. Reopening took
35.1 s, with 32.6 s for verification and restoration and 0.32 s to decode the
transport. The exact reading, Deck context, page and trail were restored. The
original input hash matched after the run.

Most of the measured verification time was in validating the retained Card
and Deck components. This observation describes one instrumented backend replay.

### Reuse historical scientific replay within one workspace

The profile found the same expanded scientific content in the active Card and
the Deck member. In the saved copy, their views, navigation and literal object
catalogs can differ even while the captured Cards, ordered inputs and individual
scientific results remain exact. The workspace receiver reuses private expected
bioactivity and molecule-activity results after the shared-value reader has
verified those exact records. A different capture pool, ordered input list,
focal pin, verifier or scientific wire requires its own calculation.

The receiver keeps at most eight expected results for one capture pool during
one admission. Each component still verifies its digests, ordered occurrences,
scientific wire, manifest, opening root, views and original navigation. Logical
size is charged separately for every component, using an already verified
logical byte count where available. No file format or admission limit changes.

On the original 8,341,212-byte workspace, paired fresh offline service runs
observe 29.66 to 24.60 s for the initial open, 42.45 to 39.37 s for saving again,
and 29.98 to 26.29 s for reopening the new save. Both sessions preserve the
exact reading, page offset, Deck occurrence and navigation trail. The original
input hash is unchanged. Peak sampled RSS is 504 MiB before and 515 MiB after.
These are individual backend measurements on Ixtlilton. The next section
measures Qt opening. Qt saving and in-place reopening still need measurement.
The [replay receipt](../evidence/interactive_saved_result_replay_checkpoint_20261124.json)
records the input, source and local verification.

### Measure retained views and actual Qt opening

The two-workspace [view cost receipt](../evidence/interactive_workspace_view_cost_20261124.json)
compares fresh Linux Qt sessions from `747db4c5` and `9ac226ff`. Timing
starts with **Open reading** and ends when Qt displays the admitted panel. In
each pair, the original file hash, the displayed reading and the native Qt
capture match. The retained panel comparison covers selected items, Deck
context and the navigation trail.

The researcher workspace's 8.34 MB file opens in 31.51 s before the change
and 27.63 s after it. The earlier 18.7 MiB, five-occurrence BTS workspace
takes 42.35 and 43.02 s, then 43.17 and 42.06 s when the run order is
reversed. Its single shared Card component supplies no duplicated historical
calculation to reuse. The two pairs show no consistent change on that input.

The current source's offline profiles separate the view work from total
reading time. Instrumented elapsed and cumulative times include profiling
overhead and are distinct from the Qt observations.

| Workspace | Full instrumented read | Format 35 views | Generic view state | Generic cell checks |
| --- | ---: | ---: | ---: | ---: |
| Researcher | 45.65 s | 15.42 s | 7.54 s across 1,264 views | 32,846 |
| Five-occurrence BTS | 76.48 s | 31.25 s | 19.56 s across 4,120 views | 91,246 |

The next experiment should measure reuse of an item's support while building
its cells. The generic state verifier already generates that support to
check the item, and several layouts generate it again for each cell. Keep
the independent checks for typed values, units, source support and original
ordering, and keep the defensive copies exposed by the public cell API.
Use both workspaces again to see whether a view-specific change helps
beyond the duplicated scientific calculation case.

## Reopening the public BTS workspace (2026-11-23)

[Forgejo #124](https://git.uibcdf.org/MolI/sabueso/issues/124) tracks the public
five-occurrence BTS workspace used in the researcher walkthrough. The explorer
had decompressed and parsed the full 18.7 MiB file to identify its format, then
written the input to a temporary file for a second decoding and parse. The
picker now passes the parsed workspace to the same native verifier that checks
explicit file-path reopening. Duplicate JSON members still cause refusal, and
the reader of the shared-value representation counts each scalar's canonical
bytes once per token. Original hashes, content verification and file limits
apply before the active reading is replaced.

The [reopening receipt](../evidence/interactive_workspace_reopening_checkpoint_20261123.json)
binds the same saved bytes, the backend comparison, actual fresh Qt receiving
and the native-reader and application regressions. The backend measurement
goes from 46.6 to 41.2 s. The file-picker observations in fresh Linux/Xvfb
sessions go from 50.9 to 41.2 s. Each timing is a single observation on the
same host and file. The original profile found 4,120 version-35 view state
checks. After removing the duplicate opening work, repeated reads of immutable
captured locations and canonical comparisons were the next candidates for
measurement inside the verifier. The
[selection-target result](#reuse-the-selection-target-within-each-saved-view)
records the first of those changes.

The full historical comparison test selection reached its elapsed ceiling
on the archived public cases. The selected transport, shared-value, historical
reader and application checks have separate complete receipts. Keep the full
historical comparison matrix pending for a longer dedicated run.

### Reuse the selection target within each saved view

The format-35 verifier now passes the resolved selection target through request,
state and profile checks. The historical comparison reader does the same for
its replayed literal views. Each entry still resolves its own typed location
and verifies its focal capture, value, key, ordinal, support and cells.
Delegated historical predicates still run.

On the same public BTS workspace, the fresh service observations were
40.0 and 39.0 s before and after the change. The fresh Linux/Xvfb file picker
observed 41.2 and 40.8 s. The file-picker difference is small for a single
observation per version. An instrumented comparison counted 146,347 and
120,815 location resolutions across the complete service opening. The
[selection-target receipt](../evidence/interactive_saved_view_target_checkpoint_20261123.json)
records the instrumented resolution counts, exact restored members and selected
original-verifier and workspace tests.

## In-memory composition increment (2026-11-15)

Native Card packet preparation now has an internal in-memory boundary, reused by
Deck and application workspace composition. These packets remain unverified.
Every public save still independently restores its complete containing envelope
before creating the destination's temporary file. The final native verifiers,
logical/byte admission and atomic publication remain mandatory. No validation
cache or public validation-bypass flag is introduced.

Composition retains the former canonical JSON boundaries, including exact scalar
types and capture order, without intermediate Card/Deck files or nested gzip
round trips. Deck application state is shared by independent Deck saving and
workspace composition. Existing original formats and scientific reader rules
remain unchanged.

The paired unprofiled public workload observes **94.28 → 57.93 seconds** to save
(38.6% less elapsed time) and **29.73 → 29.66 seconds** to read and verify, using
the same inputs, two CPU-affinity slots and native-thread limits. Complete native
publication/context digests and exact original Deck return match. Peak sampled
RSS rises from about 0.39 to 0.45 GiB; the declared ceiling remains 4 GiB. These
are individual workload observations, not a general scaling or budget claim.

The [composition receipt](../evidence/interactive_workspace_composition_checkpoint_20261115.json)
owns final selected regression, original-producer, artifact and actual Qt receiving,
failed controls, exact source hashes and resource/cleanup records. S6.2 remains
partial: broader workloads, agreed targets and human acceptance stay open.

## Initial diagnostic checkpoint (7278d77)

Sabueso continues workspace/navigation work while the separate MolSysSketcher
team develops the supported 2D surface. The initial increment added a reproducible
developer diagnostic, not a runtime optimization. The [living plan](interactive_implementation_0160.md)
retains **20 done, 10 partial and 3 todo**; S6.2 and chemical depiction remain open.
The [source-bound receipt](../evidence/interactive_workspace_cost_checkpoint_20261115.json)
owns the observations, failed receiver, exact hashes and retained raw evidence.

## Workload and result

`devtools/measure_explorer_workspace.py` consumes the existing prepared public
five-occurrence Deck: P52270, source-bound BTS, a compound, a disease and the
repeated protein. It follows protein → BTS → native activity quantity → original
target assay/publication and saves the whole workspace. Setup is excluded from
the save/reopen timings; no source is queried.

The corrected unprofiled observation uses Python 3.14.10, two CPU-affinity slots,
single-thread native libraries and a monitored 4 GiB owned-RSS ceiling:

| Observation | Result |
| --- | --- |
| Save workspace | 98.92 s |
| Read and verify workspace | 26.88 s |
| Peak sampled owned RSS, complete execution | 438,214,656 bytes (about 0.41 GiB) |
| Minimum host available RAM | 49,195,986,944 bytes (about 45.8 GiB) |
| Saved gzip / decoded size | 8,301,578 / 31,652,045 bytes |

The process constructs no Card/Deck and reacquires no source while reopening.
Exact node/result references, pages, complete native publication/context digests,
the repeated entry, filtered Deck items and original Back survive. Input and saved
bytes stay unchanged. The owning 16-case workspace regression also passes through
published pytest-receptor 1.2.0 with a complete, integrity-verified artifact.

One observation does not establish an accepted budget, latency distribution or
regression against the earlier 84/25 s installed Qt cohort. Environment and
execution scope are recorded separately. No new Qt, independent-process, installed
artifact, platform, thermal, candidate or full-suite qualification is claimed.

## Profile and next optimization target

A preliminary cProfile execution observes **five native Card saves and fourteen
Card `_restore` calls**, plus two enclosing Deck `_restore` calls. Nested native
serialization, packing and verification dominate that instrumented run. Its
199.39 s save includes substantial instrumentation overhead and briefly overlaps
the baseline regression; do not compare it with unprofiled latency. Cumulative
function times overlap and must not be added.

This identified redundant-work investigation as the next step under
#153/#154. It does not prove that all calls admit equivalent components or may
be omitted. Any composition optimization must preserve independent native
verification, exact focal/capture/navigation binding, per-admission byte/logical
limits, caller isolation, atomic failure and historical meanings. A global cache
or a digest alone is not a substitute for those checks. Compare the same explicit
public workload before/after, then receive affected original-reader regressions
and actual Qt/installed behavior before claiming a product improvement.

## Failed control and reproduction

The first unprofiled receiver compared live and saved presentation text verbatim.
Saved text deliberately adds its original-reading banner, so that assertion
failed despite equal original view/result references. The corrected receiver
compares exact native content and navigation independently of the banner. The
failed execution and diagnosis remain separate from the passing observation.

Prepare inputs with `devtools/prepare_explorer_walkthrough.py`, then run
`devtools/measure_explorer_workspace.py --inputs <prepared-public-inputs>
--output-directory <new-owned-directory>` through the existing bounded observer.
Use a finite elapsed limit and check shared resources first. Optional
`--profile-save` writes profiling artifacts; that later command option has not
received a separate profiled execution in this checkpoint. Timings survive a
later failed content check, but only `observation.json` records a completed
passing journey. Resource logs and partial outputs are not qualification alone.

Useful public evidence has an owner and a review trigger in the receipt. Retire
only task-owned scratch and the isolated receptor overlay after their final use;
the shared environment is not modified.
