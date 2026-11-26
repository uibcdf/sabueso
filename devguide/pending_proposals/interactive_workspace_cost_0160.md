---
summary: Measured workspace save and reopen costs with complete original verification.
issue: uibcdf/sabueso#153
status: open
opened: 2026-11-15
verification: implementation_receiving
area: [human-exploration, persistence, performance]
---

# Original workspace cost and guarded composition

The [current optimization order](interactive_workspace_save_optimization_20261124.md)
compares logical header digest work, exact outer encoding and native graph
overlap on the current source, with a separate first-save control.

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

## Optimization analysis for opening, saving and reopening

### Measure the current paths

The [phase receipt](../evidence/interactive_workspace_phase_analysis_20261124.json)
replays both original workspaces against `eb801393`. Each backend process
opens the original, saves a new copy and reopens that copy offline. The
reading, item and text pages, Deck occurrence and navigation trail match.
Coarse timers wrap the real code paths. The earlier cProfile runs identify
where those paths spend time. The two kinds of timing have different
overheads.

| Backend phase | Researcher workspace | Five-occurrence BTS |
| --- | ---: | ---: |
| Open original | 27.88 s | 39.80 s |
| Verify and restore on open | 26.66 s | 37.17 s |
| Format 35 views within open verification | 7.99 s | 14.22 s |
| Decode and validate the shared-value graphs on open | 2.82 s | 6.56 s |
| Shared header verification on open | 5.43 s | 2.91 s |
| Historical scientific object verification on open | 4.56 s | 3.79 s |
| Save again | 42.74 s | 51.18 s |
| Compose the saved components | 13.94 s | 7.23 s |
| Verify and restore the new envelope before writing | 25.84 s | 38.95 s |
| Encode and write the gzip stream | 1.11 s | 2.50 s |
| Reopen the new copy | 27.75 s | 44.24 s |

The open verification rows include nested phases. The save totals also
include sealing, serialization, file synchronization, publication and the
application response. Each column is one consecutive run. The large
workspace takes 39.80 s to load and 44.24 s to reopen despite identical
file bytes, so compare timing distributions before attributing differences
of this size to a code change.

The researcher file contains two format-36 Card graphs, each with 647 views,
29,973 stored value records and 76.68 MB logical content. Saving adds two
nodes to the active Card graph and preserves 29,365 of its original value
addresses. Preparing and packing that Card takes 11.14 s, including 6.83 s
in packing. The large BTS file has one format-36 graph with 4,135 views,
140,982 stored value records and 124.73 MB logical content. Its saved copy
is byte-for-byte identical to the original. The decoded BTS envelope is
61.57 MiB, leaving about 2.43 MiB under the existing 64 MiB decoded ceiling.
Archive admission, logical verifier work and process memory each need
their own accounting.

Verification and restoration account for 93–96% of opening in these
backend runs, and about 60% and 76% of saving. Even an instantaneous gzip
write would save only about 3% and 5% of the respective save times. For
changed workspaces the largest opportunity spans the verifier and producer,
with a separate large opportunity when the entire saved envelope matches.

### Reduce common verification work first

1. **Build the expected item state once per item.** Start with the generic
   format-35 state verifier and Card freeze path. Compute the exact item
   reference and support once, then pass that support into cell construction
   where the existing layout uses the same support for every cell. Carry an
   already resolved item location into cell encoding when its context is
   identical. Some scientific cells determine support per column and quantity
   records have their own typed validation. Preserve those branches, the
   original item and cell closure, and public defensive copies. Use the
   original entry sequence for validation even when two entries have equal
   handles. The profiled 2.62 and 2.64 s under support construction are
   inclusive costs, including support that the verifier must still generate.
   This is a small first change with a measurable call-count check.
2. **Index admitted source and relationship records per capture.**
   `CardAccess._resolve` scans a literal store to resolve a typed `Record`
   segment. The state verifier scans for the record's original ordinal
   again. On the large file `_resolve` runs 120,815 times and accounts for
   9.89 s in the instrumented profile, including 5.48 s in its direct
   defensive copies. Build an ID-to-record-and-ordinal index once for each
   validated relevant store. A lookup remains bound to its exact capture
   and typed path. An input occurrence list remains ordered even when
   multiple positions select that capture. Keep mutable metadata and lookup
   registries scoped to each access. Measure record scans and copies
   separately. Scope an internal fast path to readers and call sites with
   established ownership before generalizing it. The version-35 link
   dispatcher also reads the same view's defensive `native_payload`
   repeatedly to select a rule. Resolve the rule once inside the verifier
   and keep the public payload getter's copy semantics.
3. **Separate integrity checks from the original semantic header
   predicates.** The format-36 decoder verifies the physical records,
   references, member hashes and logical byte budgets. Its format-35 header
   adapter builds a reduced logical view projection, seals it in memory and
   asks the format-35 verifier to verify the generated seal. Extract a
   private semantic header validator that both paths can call after their
   own integrity check. Preserve the exact projection predicates, including
   observed catalogs, origin witnesses and scientific manifests. Standalone
   format 35 still compares its original seal and expected digest. Keep the
   complete per-view semantic replay on both paths. Independently measure
   bounded reuse of canonical lengths/digests within each layer and typed
   scalar-size memoization in the shared decoder. The fields explicitly
   counted by each existing byte limit must remain the same.

These changes share verification work across opening, saving and reopening.
Keep the historical expectation cache keyed to the full captured inputs,
focal pin, original wire and verifier. The large BTS Deck has one shared
scientific graph, so extending that cache alone targets the wrong part of
its fresh-open wait. A faster exact JSON comparison must preserve booleans,
integer/float kinds, signed zero, Unicode, ordered sequences and error
semantics. Python container equality merges some of those values.

### Reduce save-specific work next

- **Compose exact wire data once.** Profile the active Card freeze and
  pack separately from the Deck's already saved member packets. In the
  large BTS resave, the producer reuses those native members and still
  spends time serializing and parsing the containing component. Reuse
  canonical bytes and measured lengths inside one private composition
  where ownership makes this safe. Preserve the existing unique-member,
  typed JSON and byte-budget boundaries. The researcher's nearly unchanged
  active graph also makes incremental packing worth a separate experiment.
  Retain identical verified records only after proving how the new view
  manifests, origins, captured objects and IDs bind. Measure on a changed
  save and a first live save as well as on the two saved originals.
- **Prototype exact resave reuse as a separate design decision.** The BTS
  copy repeats 38.95 s of admission for the same encoded and decoded
  bytes. A process-local completed proof for exactly the same canonical
  envelope and validation policy could avoid work in this case. Match the
  prepared envelope's exact canonical content. The researcher replay adds
  views while preserving the visible reading. Bound any completed proof by
  lifetime and memory, require the
  original successful semantic admission, and repeat the full path on a
  mismatch. Keep the current independently verified admission contract
  for a fresh process or input and preserve atomic final publication and
  refusal semantics. Evaluate the proof path against the existing per-save
  verification rule before adoption. For reopening, separately cost
  building a fresh session from verified data. Active navigation, cursor,
  source, query and reference registries have independent lifetimes.
  An explicit copy of an already verified original is a narrower
  alternative if saving continues to require independent revalidation
  on every operation.
- **Measure the remaining file boundary.** A workspace opened from the
  file picker already passes its decoded form to its reader. Uploaded
  standalone original Card and Deck readings still decode once for
  dispatch and again through the native file path. Compare those formats
  separately. A shared internal decoded admission path could preserve the
  transport receipt and limits while removing the temporary-file round trip.
  A codec change targets the measured transport part of the current wait,
  which is 0.33–0.72 s on reading and 1.11–2.50 s on writing here.

### Address responsiveness and format growth independently

At this baseline the HTTP handlers kept the service lock while their worker
validates the file or saves the workspace. Qt can paint the current
operation message, while application actions stay busy. For startup with
`--reading`, the service opens the file before it publishes its bootstrap
address and the launcher allows 60 s for bootstrap. Measure service
readiness separately from original verification. A bounded, cancellable
operation can eventually show verified phase progress and keep the prior
reading available. Keep one such job per workspace. Adopt a completed
replacement under the lock after rechecking the reading, resolution and
workspace revisions. Save an explicitly frozen revision and acknowledge
that revision only after successful publication. If the user has continued
navigating, the newer workspace state still needs saving. Cancel safely
before commit and keep the original reading, reference and saved artifacts
until the new action succeeds.

The [picker verification increment](interactive_workspace_save_optimization_20261124.md#verify-a-picker-reading-in-the-background)
implements the independent opening lane. Its timing is separate from the
whole-workspace writer and command-line startup.

The format-1 workspace repeats Card capture values across component roles.
If the unchanged-format changes leave substantial duplicate work or hit
the decoded ceiling, prototype a versioned workspace pool of immutable
records with separately bound Card, Deck and application roots. Share exact
values at that layer while preserving original input occurrences, reference
ownership, query history and distinct navigation instances. Keep the
existing native readers as compatibility controls. A first-panel-first reader
or a smaller export would change when and which meanings have been admitted.
Evaluate that product contract separately from a faster complete read. If
packing, canonical traversal or typed record indexing remains dominant after
the Python changes, compare a bounded native helper on the same bytes and
checks. Measurements of the Qt wait and codec work favor improving the
Python reader before replacing the host, adding workers or porting science.

### Verify each increment

- Use the same immutable public inputs and include a small legacy reading,
  a changed save with an active Card, a Deck with many distinct and repeated
  focal members, and an input near the decoded ceiling. Compare a fresh
  backend open, fresh Qt Open reading, save, and in-place reopen separately.
  Alternate baseline and candidate, record host headroom and report median
  and range for repeated runs. Carry forward the observed run-to-run spread
  when judging a small result. Collect phase times, work counts and peak
  process-tree RSS with the bounded local observer.
- Check typed values and quantities, complete source support, distinctions
  between unavailable and unknown results, exact request and result handles,
  Card and Deck occurrences, pages, back trails, and original source-query
  choices. Exercise copied original formats, plain/gzip/zstd, coherent
  resealing of changed sources, membership or units, scalar edge cases,
  duplicate JSON members, invalid record indices, cycles and over-budget
  graphs. Test caller isolation and failures between preparation, verification
  and final publication in the actual application.
- Match each experiment to its claimed result. Measure call counts before
  accepting a cache or index, then confirm wall-clock time and memory with
  the same input. Check that an old and a new pane cannot mutate each other's
  proof or cursor state. Measure against noise before accepting extra
  complexity. In particular, verify that an exact-save proof misses when a
  retained route changes behind the same visible panel, an owned file is
  replaced, or the validation policy changes. Agree a workload budget for
  S6.2 after these comparisons.

## Second review of the optimization order

Distinguish reopening a workspace just written by this process from opening
an original in a fresh process. Support reuse within an item remains a small
experiment for both paths. Reusing completed admission can remove more work
from the first path. The second needs a cheaper full verifier.

### Reopen a recent save from its private verified reading

The workspace writer already carries out complete semantic admission and
receives a reconstructed reading, resolution and history before publishing.
It discards the reconstructed state. The writer also computes the exact
encoded SHA-256 while writing the new file. A limited reopening path can
keep that state private until the write has succeeded, then consume it once
after a bounded read confirms the same published bytes. This design retains
full verification during saving and moves reuse to the subsequent reopen.
It can apply after a changed save as well as after an identical resave.

The [review receipt](../evidence/interactive_workspace_optimization_review_20261124.json)
records an isolated offline probe. The normal save publishes a file. The
probe retains the result already returned by its verifier, navigates in the
active reading, then times the byte check and first panel from the private
candidate. It compares the exact panel to a subsequent normal reopen.
Changing a byte in a task-owned file of the same size misses the match.

| Backend probe | Ordinary reopen | Byte check and panel from the retained candidate |
| --- | ---: | ---: |
| Researcher workspace | 27.40 s | 0.075 s |
| Five-occurrence BTS | 43.46 s | 0.067 s |

Each row is one probe. The right column times only the proposed backend
operations. Qt adoption, lock handling and memory retention still need
receiving. Both sample workspaces omit literal query history, which needs
its own full-path case.

The resident-memory control uses fresh processes for an ordinary save and
a save retaining the candidate. After the save, process RSS is 393 versus
480 MiB for the researcher workspace and 520 versus 821 MiB for the large
Deck. These single paired snapshots describe the trade-off on this host.
Retention should be selective because the user can keep working for a long
time between saving and reopening.

For a product experiment, keep one candidate for a recent successful save.
Tie it to the selected saved file, recorded transport receipt and validation
scope. Keep the active pane and the candidate independent. On an exact
match consume the private candidate and apply the normal replacement
transition. Changed, expired and previous destinations take the existing
reader path, including a legitimate repack under a different compression.
In particular, “save and reopen the previously chosen file” must reopen
that previous file. Use a bounded memory policy and qualify resident
memory against an otherwise identical ordinary save before retaining this
graph in the application. Test actual Qt, nonempty resolution history,
reference isolation, and writer/read failure with the normal close guards.

### Avoid rebuilding identical item state across views

The two physical format-36 graphs in the researcher workspace each contain
647 retained views, with 254 distinct complete state records and 4,172
recorded item occurrences. In one such graph those occurrences yield
1,238 distinct tuples when grouped by focal capture, stored selection,
flags, native payload, recorded context/schema, item handle and item-state
record. In the large BTS graph the same grouping gives **13,261 tuples
across 22,754 item occurrences**. It has 2,645 distinct state records
across 4,135 views. These are counts of retained data, including specialized
views. Navigation origins need their own checks.

For the fresh read, benchmark the typed record index from the earlier
analysis independently of an expected-item-state memo. Start any memo
with a literal profile that can enumerate the dependencies of its values,
units and source support. Bind the result to the exact admitted capture,
focal and typed location, verifier and display policy, and any relevant
origin context. Still check each recorded item against the expected state.
Membership, order, selected position and both origin links belong to
each view instance. Reuse verified expected computations within one
admission, and measure the cache's actual time, hit count and memory.
The physical file already shares equal records, so this tests sharing
semantic work over the decoded content.

### Consider a smaller verification representation at scale

Count references before moving to a different working store. The large
BTS graph uses 298,656 reference tokens taking 26.88 MB of the 64.56 MB
decoded workspace. Replacing just those tokens with a tagged numeric
index into a record table would use about 3.33 MB for the tokens. This is
a static encoding estimate before the new table and integrity metadata.
Keep each target and occurrence bound, verify the table and ordered
reference graph, and select shorter references through a separately
versioned physical codec with the same logical Card reader. Measure
its actual decoded size and validation time before introducing a more
complex storage engine.

The current verifier materializes an extensive graph of Python views and
items to check the original. Explore validating the full graph over typed
records and compact navigation indices while instantiating interactive
objects only as the user visits them. That would preserve complete
admission and reduce reconstruction work. A staged admission that exposes
the root earlier needs a separate reading contract with pending state
for unverified branches and failure behavior for later verification.

If portable snapshots remain expensive to write as histories grow, compare
a default working store with verified incremental updates and a separate
portable snapshot export. A local working store introduces an ownership,
recovery and invalidation contract. Compare that cost with a versioned
portable pool of shared captures and state records before adopting it.

Start with the cold-read record-index comparison and a bounded,
selectively retained same-process reopen experiment. Use the repeated-item
observations to select the first independent semantic reuse case. Keep
header serialization, first changed saves and the compact codec as
separately measured targets.

## Implement the record index and recent-save reopening

Saved Card verification builds an index of original source and relationship
record ordinals as it checks their IDs. Typed record resolution uses that
index within the exact capture. The format-35 item check also uses it to
check the recorded ordinal. A resolved location has a single defensive
copy. Generic item checks compute the item reference and support once per
entry. Cell construction shares item support where the existing adapter
uses it. Scientific per-column support and quantity checks continue to
receive their own inputs.

The service retains at most one detached reading from the last successful
save, for up to 60 s. Eligibility is at most 32 MiB of decoded workspace
bytes and 208 MiB of already checked logical receiving bytes. These
values bound retained work rather than estimating process RSS. Successful
publication establishes the encoded size and SHA-256. Reopening that
destination consumes the candidate once after checking its bytes and
original digest binding. The ordinary verifier handles previous saves,
expiration, larger workspaces and content changes. A legitimate
recompression can still receive through that verifier. Reopening applies
the usual session replacement with its query reports and return points.

The [receiving record](../evidence/interactive_workspace_index_reopen_20261124.json)
binds the offline verification, the paired public workspace comparisons
and close/replacement controls in Linux Qt. The cold BTS index comparison
observed 39.62 to 36.56 s. A separate pair on the final implementation
observed 40.81 to 34.96 s. The effective original panel keys and bytes
match in both pairs. In the researcher Qt journey, recent reopening took
0.18 s after 29.49 s in the baseline. Saving took 42.46 and 42.99 s,
and opening took 27.47 and 29.33 s. Each pair is a single observation.
The selected offline suite passes 245 cases. The separate native close
and replacement journey passes 49 controls.

An isolated reversible reference encoding reduces the BTS envelope from
64.56 to 41.02 MB decoded and from 19.59 to 11.07 MB with gzip level 6.
Converting its numeric references back produces the exact original
decoded bytes. This trial measures the representation only. A separate
integrity verifier and format receiving are needed for product adoption.

### Reuse identical literal item checks across saved views

The shared format-36 decoder can supply the exact same item record to several
format-35 views. The verifier now remembers successful kind, support and cell
checks for up to 8,192 items during one Card restore. Reuse requires the same
decoded item, entry location, key and value and the same focal capture. Each
view still verifies its own request, display, item closure and navigation. Each
entry still resolves its typed location and checks its focal binding, original
value, key and ordinal. Quantity-shaped values, direct source-assertion labels
and specialized panels keep their full checks. Standalone format-35 files and
the historical comparison literal route keep their existing verification path.

The paired comparison opens the two retained public workspaces, navigates,
saves the changed reading and reopens it in a fresh service. It compares the
initial and changed reading panels and rechecks the input checksum after each
run. Synthetic controls also verify that changing an item value, support or
ordinal is refused even after all container hashes have been regenerated.

The [receiving record](../evidence/interactive_workspace_shared_literals_20261124.json)
binds the 129 selected offline cases and the two public backend journeys to
the final source. Cold open moved from 37.56 to 36.70 s for the five-occurrence
BTS Deck and from 27.68 to 25.87 s for the researcher reading. Changed save
moved from 45.82 to 49.24 s and from 42.42 to 42.22 s, respectively. These are
individual observations. The measured opening improvement is modest and the
save benefit remains unestablished.

An instrumented run of the same final source counts 91,246 → 65,906 literal
cell checks for BTS and 32,846 → 17,710 for the researcher reading. The
instrumented elapsed timings vary in direction. The saved BTS archive is
byte-identical. The researcher's saved Card compares exactly after resolving
per-access lookup aliases and excluding the producer version. The checkout's
generated egg-info and the editable environment provide different version
metadata in the two runs. Both fresh services restore the same reading panels.

The [subsequent analysis](interactive_workspace_save_optimization_20261124.md)
separates active Card and retained Deck preparation, and measures repeat header
hashing and exact reuse of canonical component bytes. It sets the order for the
next implementation experiments. S6.2 continues to need broader workloads and
human/platform observations.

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
