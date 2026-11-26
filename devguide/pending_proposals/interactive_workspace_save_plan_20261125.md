---
summary: Measured options and implementation plan for reducing workspace save latency.
issue: https://git.uibcdf.org/MolI/sabueso/issues/124
status: open
opened: 2026-11-25
verification: measured
area: [human-exploration, persistence, performance]
---

# Reduce workspace save latency

Start with the retained Deck sources route in workspace @2. Compose the
candidate from the original Deck packet and the current scoped position.
Independently verify the candidate with the complete reader before publication.
This targets an entire verification pass on the input while retaining the
complete check of the output. The [large BTS save checkpoint](../evidence/interactive_workspace_large_save_20261125.json)
established the exact route, file size and compatibility through both readers.

The plan covers **Save workspace** and the same writer behind saving before
reopening or closing. Native reading exports and layout saves have their own
writers and performance baselines.

## Implementation checkpoint

The scoped sources writer binds its retained input to the acquired cache
receipt and live lease. It composes the existing @2 record against the
original Deck, then compares the independently received position before
publication. An unchanged reopened @2 trail can also save directly.
Unrecognized states continue through full replay. Tests exercise replacement
of the original file path, unchanged re-save and a mismatched candidate
with the current reading and previous save intact.

Workspace encoding now derives the digest and sealed bytes from one
canonical serialization. The independent verifier also derives the
exact envelope size from the representation it hashes. In three alternating
component trials on BTS, encoding fell from 2.32 to 1.45 s and the outer
verifier digest-and-length calculation from 2.25 to 1.34 s. The paired
operations produced identical bytes and accounting. These timings isolate
the two operations inside the complete writer and reader.

Both save controls show preparation, verification, writing and cache
preparation as the backend reaches them. A status read can respond while
the operation owns the service lock. Workspace navigation and close retain
their existing serialization and guard behavior.

Three matched Linux Qt pairs reduced the median BTS save from 82.15 to
38.76 s, about 53%. All six writers produced the same bytes. The file
returned to the second P52270 occurrence and source offset 40, with exact
Back. An independent complete reader admitted the same output under the
64 MiB limit. A backend phase control took 37.95 s, including one complete
verification of 30.61 s. The remaining native checks are the next measured
cost rather than a reason to change portable capacity.

The guarded Qt site case showed verification in the reopen dialog. The
earlier output kept its bytes while the current position saved separately.
The site, mixed Deck and researcher controls each completed a save and
fresh complete reopen through both versions. Their single observations
cover other routes and support no broad speed claim. Sixty-two selected
offline cases passed through pytest-receptor.
[Implementation receipt](../evidence/interactive_workspace_save_implementation_20261125.json)

### Native verification follow-up

The profile of the remaining BTS save admission spent 21.98 s verifying
retained views and 12.43 s receiving shared values in one instrumented
run. The enclosing native Deck receiver also spent 1.98 s in its direct
canonical JSON calls, including digest and byte-budget calculations. These
are inclusive cProfile timings used to select work.

The format-36 receiver now canonically encodes each physical value record
once. It verifies the record ID and streams those same bytes through the
independent value-pool and outer digests. The Deck receiver derives the
sealed UTF-8 length from the canonical body it verifies. Versioned byte
representations, logical charges for repeated values, budgets and original
Card, Deck and navigation predicates are preserved. Cold reads exercise
these changes as well as save-time admission.

Three alternating pairs of shared-value admission reduced median CPU time
from 7.14 to 5.22 s on the 140,982-record public BTS packet. Two matched
backend pairs reduced median save time from 37.58 to 33.37 s, complete
save-time verification from 29.93 to 26.17 s and complete reopening from
33.55 to 28.64 s. Each backend run reproduced identical gzip bytes and
the same second P52270 occurrence, source page at offset 40 and two Back
panels. The tests add independent record, pool and outer seal refusals and an
exact UTF-8 Deck logical limit. The two local offline gates passed 331 cases.
These are backend observations for one journey. Retained-view and request
verification remain the next measured area to investigate.
[Native verification receipt](../evidence/interactive_workspace_native_verification_20261125.json)

### Retained-view verification follow-up

The format-35 view verifier compares the recorded payload and the captured
target independently against one canonical encoding of the reconstructed
view. Literal requests reuse the same typed target resolution. Saved
navigation checks copy the payload once for rule selection and still use
the original rule-specific predicates. Exact string, Boolean and null
entry comparisons avoid JSON encoding. Numeric and structured values keep
canonical comparison, including distinct numeric types and signed zero.

The median wall times below come from two alternating backend pairs for each
public workload.

| Workload | Save | Save-time verification | Complete reopen |
| --- | ---: | ---: | ---: |
| BTS Deck sources | 32.68 to 31.32 s | 25.92 to 24.47 s | 28.50 to 28.05 s |
| Researcher reading | 32.74 to 32.94 s | 17.23 to 18.04 s | 21.14 to 19.73 s |

Every run recovered the exact current panel and Back steps. BTS writer
outputs matched byte for byte. The researcher writer builds new portable
components and its bytes differed between runs while restoring the same
panels. The save improvement is bounded to the BTS example, and the
researcher save-time verifier took longer in these trials. Continue with
scoped-reader feature parity before another broad performance change.
The focused gate passed 53 cases after retaining the existing request call
used by the knowledge-comparison verifier. The observer ended the wider
selection at its eight-minute ceiling.
[Retained-view receipt](../evidence/interactive_workspace_retained_view_verification_20261125.json)

The later [first-opening follow-up](interactive_workspace_reader_scope_20261124.md#compare-retained-view-cells-and-typed-locations)
attributes literal cell and location work on the same public originals.
Its measured timings cover opening. The save still uses the complete
admission verifier.

## What the baseline did

The measured baseline checks the active reading and resolution revisions.
On a scoped cache hit it decodes the retained portable input, admits its
native content, replays the accepted navigation and compares the resulting
position with the open reading. A complete session already has the original
native components. A first save from a live Card or Deck prepares them.

The composer assembles and seals the candidate. It runs the complete reader
on that candidate before encoding and syncing a temporary file and publishing
the destination atomically. The service updates the saved workspace only after
the writer succeeds. An eligible save can also prepare the optional cache
before the service responds. The front end currently marks itself busy and
the save request holds the service lock across the worker operation.
[Writer](../../sabueso/explorer/_workspace.py)
[Scoped handoff](../../sabueso/explorer/_workspace_scope.py)
[Service](../../sabueso/explorer/_service.py)
[Close and replacement guard](../../frontend/explorer/src/workspace_close.tsx)

## Measurements

The baseline is `c2eebdf3` in editable `MolI_dev@3.14`. These are individual
offline observations on the local Linux host. The backend clock starts at the
save call, after the reading has opened and the user position has been reached.
The BTS comparison uses the same original, the second P52270 occurrence, source
offset 40, the same gzip encoder and the same process. Each candidate derives
its cache in a separate owned output directory. The clock includes verification,
encoding, sync and cache preparation. The candidate additionally checks its
new cache inside the timed region. Other small workloads measure the current
writer. The previous actual Qt trial remains a separate receiving record.

| Save phase | BTS current scoped | BTS Deck reuse probe | Public sites scoped | Mixed Deck first save |
| --- | ---: | ---: | ---: | ---: |
| Decode and parse retained input | 3.02 s | 3.58 s | 0.14 s | — |
| Complete input admission | 28.35 s | — | 3.28 s | — |
| Native composition after the scoped handoff | 6.38 s | — | 2.69 s | 2.75 s |
| Complete output verification | 29.45 s | 28.31 s | 3.60 s | 2.94 s |
| Encode and write compressed stream | 2.25 s | 2.51 s | 0.20 s | 0.14 s |
| Prepare a derived scope | 0.18 s | 0.19 s | 0.07 s | — |
| **Total elapsed** | **72.16 s** | **37.00 s** | **10.22 s** | **6.17 s** |

The totals also include envelope sealing, UTF-8 serialization, sync and
other small work. The full scoped handoff includes both input timings and
navigation replay. The probe assembles its @2 record directly and keeps the
same complete output verifier. It independently checked the captured
position, matched the baseline file and matched the preceding Qt-qualified
file byte for byte. The output remained 64,562,735 decoded bytes.

This single pair saved 35.17 s, about 49%. Final verification accounted for
about 77% of the remaining probe time. The ordered trial gives an estimate
for the implementation and leaves warm-order effects for the paired
qualification. Earlier Qt saving took 85.96 s. The previous complete-writer
diagnostic took 45.40 s from save to publication with the input already open,
including 32.76 s of output verification. The Qt and backend observations
have distinct instrumentation and should each keep their matching baseline.
The new BTS observer run used two CPUs and peaked at about 930 MiB owned RSS.
[Large BTS save receipt](../evidence/interactive_workspace_large_save_20261125.json)
[Measurement receipt](../evidence/interactive_workspace_save_route_plan_20261125.json)

The existing [assembly experiment](interactive_workspace_save_optimization_20261124.md#2-assemble-the-workspace-from-canonical-component-bytes)
reduced just the outer canonical assembly median from 7.87 to 4.66 s on an
earlier BTS journey and from 3.43 to 2.05 s on a researcher journey. These
savings cover a different phase and some assembly work disappears through
direct Deck reuse. The [native profiles](interactive_workspace_save_optimization_20261124.md#where-the-wait-goes)
also place significant verification time in the format-36 value graph and
the retained view/item checks. Profile those again on the candidate that
we actually intend to ship.

## Options and trade-offs

| Option | Expected effect | Cost and decision |
| --- | --- | --- |
| Compose workspace @2 directly from the verified original Deck and exact open position | Removes full verification and replay of the input during this save. Keeps one independent verification of the complete output | Highest priority. Narrow eligibility, an exact position check and a fallback through the existing composer bound the change |
| Reuse canonical JSON bytes and digests within one operation | Saves serialization, hashing and temporary allocations in composition and receiving | Lower risk where a detached normalized component already exists. Preserve duplicate-key refusal and the exact JSON form of values, including signed zero, numeric types and UTF-8. Measure cold receiving and first saves separately |
| Reuse exact physical and semantic work inside one full verification | Targets the remaining dominant phase and also applies to cold opening. Examples include record encoding and length calculations and exact immutable result reuse between component roles | Keep historical verifiers, total logical charges and per-role root, capture, support and navigation checks. Use the existing operation-local replay where its keys already express the full proof. Measure each hotspot independently |
| Retain a full verified component or verified canonical packet across saves | Could accelerate resuming a large workspace or saving it repeatedly | A whole restored graph uses more memory and can contain shared mutable session state. A later private receipt design would need exact artifact bytes, receiving revision, bounded lifetime, original resource charges and fresh handling of changed state |
| Prepare the new scope cache outside the response or show save phases | Can improve time to feedback or other UI interaction during multi-second work | Scope preparation is optional and can make later reopening faster. Separately measure click to feedback, publication and readiness for cached reopen. Preserve file and session ownership across close, failure and cancellation |
| Tune gzip or evaluate the existing optional Zstandard transport | Can reduce the encoding phase or the stored file size | Encoding is a small measured phase on these inputs. The decoded and logical limits remain independent of the codec. Evaluate equivalent portable receiving and CPU/RSS if this phase becomes material |
| Store changed navigation separately or redesign portable storage with shared records | Can help local recovery or larger edited applications | A local recovery checkpoint and a portable export have distinct durability and compatibility contracts. A new container would need a versioned verifier, historical receiving and logical budget accounting. Revisit if repeated oversized saves persist after exact reuse |
| Parallelize or move selected routines to a native helper | May speed a demonstrated, isolated CPU hotspot | Measure sequential phase costs and CPU/RSS first. Multiple workers can duplicate large graphs and introduce serialization and queue overhead. Reconsider after the Python path removes redundant work |

An unchanged reading may offer another short path. The current **Save
workspace** creates a new output, so a future shortcut would need to preserve
that behavior or expose a deliberate UX decision. Reusing a prior artifact
would require matching the exact reading state and verifying that the saved
bytes still belong to it. The current recent-save shortcut covers some
reopens, with smaller retention budgets and an expiry.
[Recent workspace](../../sabueso/explorer/_workspace.py)

## Implementation plan

| Stage | State | Result that closes it |
| --- | --- | --- |
| 0. Attribute the waiting time | Measured locally | Current BTS and two smaller paths profiled. The direct composition probe produced the same file as the current writer for the public BTS route |
| 1. Use the exact Deck packet for one scoped save route | Implemented | Current position and portable bytes match the complete writer. Qt saves and reopens the public BTS fixture with one verified output and the existing guards |
| 2. Reduce the remaining common verification and assembly costs | Implemented at measured scope | One canonical encoding supplies the output and seal. Independent verification reuses its own canonical representation for the envelope budget |
| 3. Improve feedback while saving | Implemented | Qt shows verification and writing during the serialized save. The guarded site journey publishes changes and reopens the previously selected file |
| 4. Review wider coverage and capacity | Reviewed | The final native verification is the next shared cost. Broader trail reuse and capacity changes remain conditional |

### 1. Save the retained Deck sources position with one complete verification

1. Start with the experimental scoped reader and an independently admitted
   original containing one Deck with its exact outer application state. Use
   @1 Deck-only input and compatible @2 re-saves. Bind the immutable input
   bytes to the verified cache receipt, bundle digest and receiving revision.
   Use the active lease and the current workspace revision. Save the
   captured bytes from opening even if the source path was later replaced.
   Use the existing composer
   when this fast-route proof is unavailable.
2. Reuse the original Deck component and the existing @2 record shape. Check
   exact member occurrence, the original overview, a full retained sources
   view, page bounds and both offsets. Capture the exact current and Back
   identities. Require the existing bounded overview-to-sources trail, with
   the same outer Deck selection, page and history. Established missing
   closure can still be reported before any complete replay.
3. Keep the existing composer for cases outside this proof. Cover live
   input, a separately constructed active Card, changed Deck state, other
   views, materialized fallback, opened query history and unsupported source
   closure. Pending query work retains its current save behavior.
4. Route both compositions through the same seal, byte budgets, full output
   verifier and atomic publisher. Compare the independently restored output
   with the exact captured position before writing. Preserve the selected
   previous saved target and current session until successful response.
   Recoverable absence of eligibility uses the normal writer. Reject a
   failed verification before publication and keep the previous output intact.
5. Verify the large public BTS path in real Qt and in an independent complete
   process. Exercise candidate fallback, a replaced source path, malformed
   or misbound retained input, a repeated occurrence, valid and invalid
   offsets, resealed wrong bindings, a cancelled reopen, save before
   reopen, and failure before publication.
   Check matched canonical bytes and exact panels and Back. Include @1 and
   @2 opening, repeated save/reopen, site and first-save controls. Keep the
   owning explorer workspace, scope, upload and status regression gates.

Use repeated paired observations on the same input and host for
qualification, alternating the order over at least three comparable pairs.
A sensible first target on this host is a median BTS save of about 50 s or
less, with at least a 30% decrease against the matched current writer. These
are proposed local targets grounded in the probe. Review the spread and
peak owned RSS as well as elapsed time, and keep the unsupported routes
within normal variation. Record the same file size and verify the original
bytes and previous outputs after the trial. The 64 MiB encoded and decoded
bounds and the logical receiving budget apply throughout.

### 2. Profile and improve the common path

1. Use the same benchmark matrix after stage 1. Include the large BTS save,
   the retained researcher Card/Deck trail, the public site route, the first
   mixed Deck save and a fresh complete reopen. Count full verifications,
   canonical encodes, render time and sampled RSS. Compare fresh processes
   with and without prepared derived caches and record filesystem conditions
   without changing shared system caches.
2. Measure one local change at a time. First check redundant encoding of
   retained Deck members and the resulting envelope. Reuse canonical bytes,
   byte lengths and hashes only inside the same operation when the normalized
   data is owned. Test integer/string mapping keys, tuple normalization,
   Unicode, floats and exact signed zero in the canonical path.
3. Measure what remains in final admission. Isolate value-record
   integrity and size accounting, graph traversal and typed view/item
   verification. Share independently computed expectations for exact
   matching records when they keep each role's original membership and
   logical charge. Prove each performance change on its own and verify
   the full reader and writer together before considering persistent receipts.

### 3. Keep long saves understandable

Expose real preparing, verifying and writing phases with prompt status
feedback while retaining one bounded save worker. The status path must be
able to respond while a save holds the current operation lock. The state
labels should reflect publication and scope readiness at their actual
completion times. Preserve the current guard for reopening or closing.

If independent interaction during saving becomes a priority, capture an
immutable reading and workspace revision before the worker starts. Publish
through the same guarded writer and apply the completion only to the saved
revision. If the user has navigated since that capture, the newer reading
remains unsaved. A cancellation before publication must discard the temporary
output. A completed publication must be reported as saved. Exercise the
save-and-reopen target and the close path when navigation, failures or
retries are possible. Measure the time until the window responds separately
from the time until a file is committed.

### 4. Reassess format capacity and repeat saves

Use the measured residual phase to choose the next effort. Wider reuse
across directly saved Card trails needs exact verified navigation and
support for those trails. A large Deck with an active Card from a separate
native capture can still hit the decoded limit. Measure the original
closure and distinct reachable records before proposing a new envelope,
larger bounds or an alternate store. Check whether an exact byte bound can
explain known size refusals before expensive composition. Treat global or
cross-process verification reuse as a separate design.

Provider and reference-pane parity remain part of S6.2. The scheduled
human inspection remains deferred. Scope readiness, packaged receiving,
platform support and wider adoption retain their own evidence.
[Reader checkpoint](interactive_workspace_reader_scope_20261124.md#receiving-checkpoint)
