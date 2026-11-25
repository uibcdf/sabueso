---
summary: Speed up the first useful reading by opening verified dependencies for the current view.
issue: https://git.uibcdf.org/MolI/sabueso/issues/124
status: open
opened: 2026-11-24
verification: measured
area: [human-exploration, persistence, performance]
---

# Open saved workspaces by reading scope

For a workspace Sabueso has already verified on this machine, admit the
smallest dependency set that can serve the current view. Start with the
ordered Deck, an original Card overview and the Card's literal sources.
Keep complete independent admission for an original received for the first
time and for explicit verification. Keep the principal metric at the first
requested result and its source. An early Deck screen alone can conceal most
of the remaining wait. [Owning issue](https://git.uibcdf.org/MolI/sabueso/issues/124)

**Design review (2026-11-24).** Start with a narrow, opt-in reader using the
existing Qt launcher. Make the normal **Open reading…** and **Reopen
workspace** actions part of the next acceptance step. Measure reopening
directly into the saved active reading before expanding the scientific
catalog. The first experiment needs an application-owned cache and exact
return and recovery. General cache adoption, portable format work and writer
changes have separate decisions below.

## What the current prototype bought

The local read-only index amortizes a full import. Its manifest makes the
saved Deck useful before touching an expensive member. The first member
still fetches and decodes a whole native Card packet, then replays the
original scientific and navigation verifiers.

| BTS public Deck | Complete reader | Current opt-in index |
| --- | ---: | ---: |
| Backend to initial Deck, median of three | 37.18 s | 0.072 s |
| First P52270 occurrence after the Deck, median of three | 0.015 s | 29.73 s |
| Backend through both occurrences, sources and exact Back, median of three | 37.73 s | 30.35 s |
| Qt launch through first P52270 when selected immediately, one observation per mode | 41.20 s | 35.38 s |

The P52270 packet is 58,213,321 bytes. Its native restore takes a median
25.76 s, roughly 87% of the indexed first action. Even an instantaneous
physical fetch would leave most of that wait. The site control shows the same
pattern at smaller scale. Its indexed first site action takes 3.84 s, of which
3.67 s is native restore. The active researcher reading also retains a
substantial startup cost, 13.68 s indexed against 26.44 s complete in one
backend observation. It needs its own exact current node and Deck-entry state.
These are warm filesystem observations. Qt and backend times have different
boundaries. [Indexed prototype receipt](../evidence/interactive_workspace_indexed_prototype_20261124.json)

The BTS first index build took 39.29 s. It produced 61.64 MiB of SQLite data
alongside the 18.68 MiB portable original. Charging the full build to the first
open gives the user another long wait. A future local reader can prepare its
index when receiving or saving already does the complete check. Measure any
extra preparation and write time independently. The prototype's native packets
provide useful fallbacks while the small scopes are implemented.

## What can be loaded independently

| Requested view | Required retained state | Work that can wait |
| --- | --- | --- |
| Open Deck | Exact occurrence directory, original order, selection, current page, query history and Back state where supported | Member content, scientific results and unrelated application nodes |
| Enter an original overview | The occurrence binding, focal capture, ordered input identities, original overview and topic availability, and required orientation fields and support | Unrelated captures, views and result objects |
| Inspect literal sources | The original ordered source records or an exact page plus counts and addresses, and the supporting capture and parent bindings | Unrelated scientific topics, other pages where the reader can prove their bounds, and unrelated captures |
| Read a source from a scientific result | The original result row or cell, its typed support edge, literal assertion and return context for the exact saved view | Other results once their independence is demonstrated |
| Open a retained site result or resume an active result | Original options, result, member locations, units, support, origin and relevant saved navigation and application state | Results, views and occurrences outside that verified closure |

The native saved `sources` route already opens the literal
`source_assertion_store` in the focal capture. It can use the existing typed
reader without restoring a scientific result. A source reached through a
scientific result also needs proof of that result's relationship to the
assertion. Treat a saved `retained` topic awaiting materialization, an original
`not_saved` topic and a failed or damaged local record as three distinct states.
Keep exact page, text selection and Back on each supported route. The active
researcher workspace must resume the recorded state, including when its focal
Card differs from the occurrence used to enter it.
[Saved topic dispatch](../../sabueso/core/card_exploration_storage.py)
[Application reading](../../sabueso/explorer/_session.py)

### Narrow-scope diagnostic on the public BTS workspace

After complete independent admission, a bounded diagnostic wrote the exact
focal capture, original overview, capabilities and input directory to one
hashed SQLite block. Each of six trials fetched and checked that block and
rebuilt the Card session with native typed reading, without materializing the
other captures or scientific graph. The original overview is a retained
reading in its own right. An earlier attempt to regenerate it from current
saved topics changed its text, view, result and item identifiers. The passing
scope carries the original selection and presentation record alongside the
separate availability catalog.

| Scoped backend measurement | Result |
| --- | ---: |
| Block read instead of the full native Card packet | 1,366,369 bytes vs 58,213,321 bytes |
| Fetch, hash check and JSON decode, median | 0.027 s |
| Through the first overview after block request, median | 0.032 s |
| First source page after the overview, median | 0.058 s |
| Through sources, next page, original assertion and two Back actions, median | 0.207 s |

The complete scoped journey ranged from 0.202 to 1.075 s. One trial spent
0.891 s in the block fetch. The cause remains unknown. All trials matched
six native panels after excluding the random revision and the capabilities
for Save, Related and Explain. The selected assertion and typed address
also matched exactly. The source list contained 598 retained records.
The prototype still needs original Related and Explain availability and
fallback when those actions are offered. Scientific panels, full workspace
reopening and Qt each require separate measurements.

The diagnostic uses an in-process already verified capability summary and
warm filesystem data. Its measurements begin at the first Card block
request and exclude Deck startup, first admission, browser rendering and
production receipt handling. Full admission took 33.19 s after decode in
this separate run. The timing and byte reduction justify a narrow product
experiment. [Diagnostic receipt](../evidence/interactive_workspace_reader_scope_20261124.json)

## Use a small verified local directory

1. **Record verification once.** After successful complete admission, prepare
   a bounded directory from that verified result. After saving, reuse the
   completed verification only when the native file has been successfully
   published. Bind the receipt to the exact encoded bytes, original bundle
   and derived manifest digests, version of the local scope, and version of
   the receiving predicates. Include changed predicate implementations in
   invalidation during editable development. Trust the receipt only from the
   application's private cache. Verify each addressed block before exposing
   its contents. Publish the receipt only after the complete cache generation
   exists. A crash or concurrent preparation can leave a cache miss, and the
   original remains independently usable. Use the same admission result to
   build the index and return the original reading.
2. **Share exact captures and preserve separate sessions.** Store original
   capture bytes and ordered sources by content. Key read scope by original
   component, record and required origin. Within that proof, share detached
   immutable records across the Deck and the active Card. Snapshot IDs alone
   omit derived fields and normalize the order of some stores. The receipt
   also binds the exact bytes, units, typed support and ordered membership.
   Keep occurrence, result and view references, route availability, page
   offsets, Back and query generations distinct. Changing a rule, verifier or
   one of its inputs must invalidate the affected proof.
3. **Reuse the native reader for the requested operation.** Materialize the
   verified focal capture and retained overview first. Open the literal source
   list and detail with existing Card and Deck predicates. Keep capability
   availability and action validation tied to the original view. Use the full
   original reader for unsupported options, views and query histories during
   the prototype. Preserve the exact current reading through the transition
   described below.
4. **Keep the cache small and optional.** SQLite is available and sufficient
   for the next experiment. Measure how many bytes are fetched and parsed,
   record reuse between scopes, and whether chunking unusually large stores
   is warranted. Start with one focal capture in a compact block and reuse
   the existing native formatter. Avoid materializing every rendered page
   during the import. The portable original remains sufficient to rebuild
   the derived cache and all its supported fallbacks. Start with a private
   cache per exact original and keep it bounded by bytes. Evict disposable
   generations outside active sessions and reuse one preparation result when
   requests for the same generation overlap. A preparation failure leaves an
   otherwise successful import or save usable through the complete reader.

This approach can also benefit sessions that change the active view several
times without rereading the original capture. Defer background work until
there is evidence it helps real navigation. Prefetch of the existing 30 s
packet can spend substantial time and memory on a Card the user never opens.
After a verified current view is visible, a cheap bounded prefetch of one
likely dependency can be compared with demand-only access. It must yield to
explicit requests and discard obsolete work.

## Opening, return and recovery

The existing `--experimental-index` is a startup-only read-only path. The Qt
file picker sends the selected file's bytes to the service. **Reopen workspace**
uses the service's recorded save target and already has a short-lived
same-process shortcut. Preserve that shortcut. Qualify persisted cache hits
in a fresh process and after that shortcut has expired. Keep the byte-based
file-picker boundary and reuse the uploaded bytes for identity and reading.
[Launcher](../../sabueso/explorer/__main__.py)
[Reading service](../../sabueso/explorer/_service.py)
[Existing reopen control](../../tests/explorer/test_workspace_offline.py)

| Situation | Expected behavior |
| --- | --- |
| A private receipt matches the exact requested original | Open the recorded active view and its return context. When the saved state is a Deck, let the researcher enter the chosen occurrence. Verify opened blocks against the pinned cache generation |
| First import, unavailable cache, incompatible receipt or changed bytes | Use the complete receiver on the exact selected input. A copied file with identical bytes may use the same valid receipt. A previously selected save must still match its recorded identity |
| Retained action needs dependencies outside the implemented scope | Prepare a full candidate from the same original, reconstruct the visited typed actions and page positions, and verify the current view and return context. Apply the requested action once and adopt the candidate only on success |
| Cache block fails during navigation | Keep the current reading usable. Attempt recovery from the same verified generation of the original. If the bytes are unavailable or have changed, give a recoverable diagnostic and let the user choose another input |
| Explicitly verify a portable original | Apply complete independent admission to that original, including unopened data. A check of the derived cache serves a different purpose |

Bind fallback to the verified bytes used at opening and try it once per
action. When reading a path again, confirm the digest of the bytes actually
passed to the receiver.
Preserve the existing unsaved-replacement guard, previous save target and
explicit save intent. Record the bounded trail of typed actions and positions
required to reconstruct the current session. A view identifier alone can
coincide across distinct navigation origins. Preserve the originating Deck
occurrence, source or result binding, and current page or text offset as
applicable. For the opt-in slice, keep saving disabled and preserve the exact
availability of retained Related or Explain actions through the fallback.
Before a default change, demonstrate existing save and reopen behavior from
an indexed reading with the original writer and independent verification of
the saved output. Exercise normal launching with the existing 2D and 3D
components and preserve reference reading behavior.

The current indexed action discards late results when cancelled. Until that
worker finishes, it rejects a new indexed action. Keep already materialized
Back and page operations usable after cancel. Validate new work with the
current request and workspace generation, and publish the completed candidate
together with its navigation state.
Keep expensive work bounded to the existing small worker budget. Measure
release of the UI separately from when a cancelled worker stops.
[Indexed action and cancellation](../../sabueso/explorer/_service.py)

## Make first import faster in its own right

An older portable workspace is a single compressed envelope with a shared
native graph. The first read on another installation still checks its
original semantics independently. Prioritize the measured redundant header
seal work, then exact reuse of checked physical records and immutable captures
within one admission. Verify root membership, options, source support and
original navigation independently at each use. On the researcher input,
29,972 of 29,973 native value records coincide between the active and Deck
roles while their roots differ. That is an opportunity for reuse without
merging the two reading states. The isolated header probe identifies 2.71 s
on BTS and 4.17 s on the researcher input for removal. End-to-end savings
remain unmeasured. [Complete-reader optimization plan](interactive_workspace_save_optimization_20261124.md)

Evaluate a new self-contained format if first import remains a common pain
point after optimization or the existing storage limits affect real work.
A successful local prototype supplies evidence about the required scopes.
A future portable directory can declare bounded members and scope-specific
closures with exact digests. An independent reader checks each requested
closure and its global bindings before displaying it. It needs an explicit
archive-wide verifier for every component, budget, edge, root and dependency.
Checksums alone establish byte integrity. Independent semantic validation
still needs completeness, original schemas and producer rules, support,
cycles, navigation and exact selection. Preserve unread sections in exports
and keep versioned receiving of genuine historical originals.

Changing compression, storage engine or Python runtime comes after the above
work. Earlier transport decoding alone took 0.72 s in the BTS full-read
profile. The larger parse and physical verification work is worth revisiting
once the first logical scope is small. The current application already slices
the item display, but the view identifier and saved capability checks traverse
the selection. Panel construction also detaches the native payload, including
the source list when that is the current view. Profile these costs separately.
Reusing one capability result per panel and proving when it is safe to avoid
copying large underlying data can matter for source-heavy Cards. Measure Qt
shell initialization independently if the data path stops dominating the
wait. [Opening cost profile](interactive_workspace_save_optimization_20261124.md#where-the-wait-goes)

## Receiving checkpoint

| Step | State | Observable exit |
| --- | --- | --- |
| Attribute delayed first access | Measured | Complete and indexed readers, first useful result and Qt launch timings on the same originals |
| Demonstrate a narrow local scope | Measured for BTS | Exact detached overview, two source pages, original assertion and Back in six trials, within the diagnostic capabilities above |
| 1. Implement the opt-in literal slice | Ready to start | Publish and open an application-owned generation after complete admission. Use native actions for the two BTS Deck occurrences, overview, source pages, exact assertion and Back. Exercise one full-reader fallback mid-trail and recover from a missing block |
| 2. Receive the normal reopening paths | Proposed | Open a known original from the Qt file picker. Reopen the latest save after the recent shortcut expires and an earlier selected save after an intervening save. Verify current view, page, entry Deck occurrence, Back and unsaved replacement on the active researcher reading |
| 3. Expand supported retained views | Proposed | Qualify scoped reopening into the saved active view, then the site result with options, units, source and Back. Use the complete reader for query history until its dependencies and returns are verified |
| Improve independent first import | Ready for a separate increment | Same originals and negative controls after the header seal change. Profile exact shared-record reuse as a separate change |
| Choose default use | Pending | Native action and save parity on normal Qt workflows, recovery and supported-platform receiving, with faster complete journeys and controlled memory and storage |
| Revisit the portable format | Pending | Remaining first-import delay or an evidenced storage limitation justifies an independently verifiable portable format |

Compare the current complete reader, the whole-Card index and the candidate on
the same originals and actions. Use alternating fresh-service and Qt trials
in the same launch configuration. Measure from user action to rendered,
usable reading, as well as backend time. Record shell readiness, first
requested result, source and Back, complete elapsed time, median and observed
range, fetched bytes, peak working memory and retained cache bytes. Compare
three conditions explicitly. A cache miss includes first admission and any
extra preparation.
A valid persistent hit starts in a fresh service without the recent-save
shortcut. Repeated use measures the in-session and recent-save routes.
Record the filesystem cache state separately. Include the five-occurrence
BTS Deck, the active researcher workspace, the retained site reading and
small and historical controls as the corresponding scopes are supported.
Use matched trials to decide whether the cumulative savings justify creation
and storage of the local index.

The proposed target for the first slice is a median under one second for each
of the overview and first source page after the Deck is visible in Qt on
this machine. Retain the observed range and the 1.075 s diagnostic outlier
when interpreting it. Require a faster complete journey and compare the small
workspace and a genuine historical original for regressions. Assess extra
work on import and save in successful and failed-cache cases. The benchmark
target qualifies this experiment and can be revised from measurements.

Compare original values and units, topic and action availability, positions,
source support and Back. Exercise duplicate occurrences, cancellation with a
subsequent cheap action, replaced inputs, missing blocks, an altered block,
a stale receipt, an interrupted cache publication, unsupported state and
explicit verification of unopened data. Use the existing Card, Deck and
workspace receiving controls and keep the candidate opt-in during these
checks. S6.2 remains partial. [Workspace tests](../TESTS.md)
