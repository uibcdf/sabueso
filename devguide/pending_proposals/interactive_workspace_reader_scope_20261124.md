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

1. **Record verification once.** Have the full reader produce a bounded local
   directory from a successful import, or reuse the verification of an
   exact, successfully published save. Pin it to the encoded original digest,
   workspace and manifest identities, receiving predicates and scope revision.
   Publish the local directory and receipt only when their dependencies are
   complete. Reopen uses the app-owned receipt and checks the addressed blocks
   as needed. An index and adjacent receipt supplied together by an arbitrary
   file are outside that authority. Keep the original file open or otherwise
   bind the selected generation throughout each check. Detect changed, stale
   or incomplete state and use normal receiving to rebuild it.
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
   verified focal capture and overview first. Add literal source list and
   detail and verify their exact return path. Preserve catalog semantics and
   action validation. Use the full original receiving route for unsupported
   options, reads and query histories during the prototype. Map a request
   across the fallback using its stable original context. Never adopt a stale
   action completion after cancellation or after the user changes scope.
4. **Keep the cache small and optional.** SQLite is available and sufficient
   for the next experiment. Measure how many bytes are fetched and parsed,
   record reuse between scopes, and whether chunking unusually large stores
   is warranted. Start with one focal capture in a compact block and reuse
   the existing native formatter. Avoid materializing every rendered page
   during the import. The portable original remains sufficient to rebuild
   the derived cache and all its supported fallbacks.

This approach can also benefit sessions that change the active view several
times without rereading the original capture. Defer background work until
there is evidence it helps real navigation. Prefetch of the existing 30 s
packet can spend substantial time and memory on a Card the user never opens.
After a verified current view is visible, a cheap bounded prefetch of one
likely dependency can be compared with demand-only access. It must yield to
explicit requests and discard obsolete work.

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

Evaluate a new self-contained format only if first import remains a common
pain point or the local prototype establishes the required independent scopes.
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
| Receive the first product slice | Proposed next | Exact Deck occurrence → overview → literal sources → original assertion → Deck in the real Qt app, with a full receiving fallback |
| Expand to saved findings and active state | Proposed | Existing site result with exact options, units, source and Back, plus the active researcher workspace and query history |
| Optimize first import | Proposed independently | Same originals and resealed negative controls after header and shared record changes, with paired elapsed time and memory |
| Decide local default or portable format | Pending | Better researcher journeys, reliable recovery, supported platform receiving and cost measured for import, reopening, saving and full verification |

Use alternating fresh-service and actual Qt runs on the BTS mixed Deck, the
retained site reading and the active researcher workspace. Record shell ready,
initial useful reading, first unopened topic, the source and Back, plus
end-to-end time, tail observations, fetched bytes, peak memory, cache growth and
first import cost. Record natural cache state and warm repeats. The first
product slice should demonstrate a Card overview and the first source page in
under one second each after the Deck is visible on this machine. Treat that as
a testable target for the bounded path, with native parity and a faster complete
journey as acceptance criteria. Include small and genuine legacy originals so
new caching overhead remains visible.

Compare exact original values and quantities, topic availability, positions,
source support and Back in every supported path. Include duplicate occurrences,
stale receipts, tampered or missing blocks, damage outside the current scope,
unsupported states, cancellation and changed source bytes. A failure to load
must leave the prior reading and report the failure. Use the current full
reader as the reference and keep the experiment opt-in until those controls
and the real journey pass. S6.2 remains partial.
