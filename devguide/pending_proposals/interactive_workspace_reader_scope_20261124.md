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

**Implemented opt-in scope (2026-11-24).** The app-owned cache can receive
the original Card overview, literal sources and Back through the Qt
launcher, file picker and workspace reopening. A bounded saved active trail
opens at the exact recorded position. The initial retained scientific scope
receives the single-capture site result and its recorded source navigation.
General cache adoption, portable format work and writer changes have
separate decisions below.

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

The original `--experimental-index` is a startup-only read-only path.
`--experimental-scope` also enables cached reads through **Open reading…**
and **Reopen workspace**. The first complete read or save can prepare the
scope under the supplied output directory. A hit uses the same exact
original bytes and receiving revision. The file picker continues to send
bytes. Reopening a recent save first tries the existing in-process shortcut,
then the persisted scope or complete reader.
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

### Run the opt-in scope

```bash
python -m sabueso.explorer --experimental-scope --output-directory /path/to/local/readings
```

Use **Open reading…** with a saved workspace. Repeat with the same input and
output directory to use a previously prepared scope. **Save workspace**
publishes a complete original from that session. **Save reading** still
requires the complete reader for the separate native Card or Deck export.
The launcher accepts one independent reading session in this mode. Source
queries are still explicit. Pass the verified local BTS ZIP with
`--sketcher-handoff` to enable its source-linked 2D drawing on either reader.
With an explicit `--card`, `--deck` or `--reading` input, the local
`--experimental-model` preview can run beside either reader. It has its
own lifetime and application origin. The startup-only
`--experimental-index` prototype remains a separate option.

The app owns a private `.sabueso-reader-cache/managed` under the output directory.
An exact encoded digest and receiving implementation revision select an
immutable generation. Its receipt pins a manifest separate from the SQLite
blocks. A miss can publish the cache after the existing complete read or
save. An invalid block triggers complete reading of the original and permits
preparation of a replacement. Preparation uses a soft 256 MiB budget for the
managed block and lease databases. The complete reader remains available if
the cache is unavailable or cannot prepare within that budget.

The native scope uses the original Card capture, view membership and typed
locations. An optional single-capture site scope retrieves its result on first
access. Its Related and Support actions also fetch their own checked blocks.
Reopening a saved active site view retrieves its scientific scope directly.
For active trails outside that scope, the cache stores up to
16 admitted application positions and their native identity. Back reopens
those exact positions. A new action that needs additional data resumes the
complete original at the recorded position before applying the action.
The prepared cache can also reopen saved query histories, including
literal source reports and the reading associated with each context.
When a reading exceeds the prepared scope or the local budget, opening
uses complete admission.

[Local scope implementation](../../sabueso/explorer/_workspace_scope.py)
[Native scope implementation](../../sabueso/explorer/_literal_scope.py)

### Product receiving on public originals

Fresh Linux Qt processes used **Open reading…** on the same BTS archive.
The complete run and both scoped runs matched all 15 panels after excluding
session revisions and the experimental saving flags. The timed journey
started at the file picker and reached both P52270 occurrences, two source
pages, the selected assertion in each occurrence and both exact Deck returns.

| BTS Qt phase | Complete reader | Verified local scope |
| --- | ---: | ---: |
| File picker to Deck | 35.06 s | 0.41–0.43 s |
| First Card overview | 0.20 s | 0.41–0.45 s |
| First source page | 0.30 s | 0.34–0.42 s |
| Opening and complete two-occurrence journey | 38.13 s | 4.85–5.09 s |

Shell readiness was 2.97–3.24 s and is measured separately. The active
researcher workspace opened at the retained activity view in 0.48 s after
selection and returned in 0.26 s. Its original Deck entry and active focal
Card differed and were preserved. The site workspace opened in 0.95 s and
its first result in 0.21 s. It reached the original source and returned.
These are local Linux software-rendered observations on a warm filesystem.

Across three backend trials on each input, the scoped journey matched the
fully admitted reader without needing fallback. The BTS cache occupied
1.70 MiB, down from 61.64 MiB for the whole-Card index. The single-capture
site cache occupied 14.28 MiB, up from 4.62 MiB for the whole-Card index.
Its retained result, Related and Support records made that initial cache
larger. The later [deferred site scope](#deferred-site-scope) measures a
smaller representation and the cost of the first site action.
First complete opening plus preparation took 31.50 s for BTS, 21.66 s for
the active researcher archive and 4.80 s for sites. These are individual
observations, without a paired estimate of cache preparation overhead.
[Product receipt](../evidence/interactive_workspace_scope_product_20261124.json)

### Deferred site scope

The local cache version 2 stores the overview and literal source scope
separately from the compressed site scope. The original stays the same.
The private receipt binds each stored block, its application metadata and
the independently admitted original. The index checks the stored bytes
before decoding and bounds both the encoded and decoded size. A missing
site block leaves literal reading available and uses the same complete
original when the researcher requests the site.

| Public single-capture site fixture | Prior eager site scope | Deferred site scope |
| --- | ---: | ---: |
| SQLite cache | 14.28 MiB | 1.20 MiB |
| Backend opening, median | 0.588 s | 0.021 s |
| First site action, median | 0.004 s | 0.379 s |
| Open, literal sources and assertion, Back, then sites, median | 0.639 s | 0.451 s |

Five alternating backend pairs used the same fully admitted original. All
visible frames and source returns matched. The new reader fetched 383,340
bytes at opening and 862,839 on first opening sites. Revisits reused the site
scope in the same Card session. Preparation took 0.45 s and 0.42 s in the
individual eager and deferred observations, after complete admission.

Four fresh Linux Qt processes opened the fixture from the file picker in
eager, deferred, deferred and eager order. All seven panels through the
result, its source and Back matched. Opening fell from 0.81–0.89 s to
0.31–0.50 s. The first site action took about 0.75 s with deferred data
and 0.17–0.19 s with eager data. The direct route from file selection through
the first site took 1.06–1.25 s deferred and 1.00–1.06 s eager. The benefit
applies to opening and reading the literal content. Direct site access
absorbs the cost of the first materialization.
[Deferred site receipt](../evidence/interactive_workspace_deferred_sites_20261124.json)

### Retained site views by action

The cache version 3 separates each retained Related or Support view for an
unvisited site result. On the public fixture, the previous site block
reconstructed six Related views and six Support views while opening the
result. The product now loads the result, then the selected operation when
requested. It reuses an operation when visited again. Availability stays
bound to the independently admitted original. If a selected operation block
is unavailable, the same complete original supplies that view and its return
context.

| Public site fixture, backend median | Bundled site scope | Site views by action |
| --- | ---: | ---: |
| First site result | 0.547 s | 0.070 s |
| First Related view | 0.009 s | 0.037 s |
| First Support view | 0.011 s | 0.020 s |
| From opening through the first original source | 0.580 s | 0.130 s |

Five alternating pairs used the same admitted original and matched the
complete reader through the site, original source, support and Back.
The first site action fetched 249,476 bytes versus 862,847 bytes before.
The selected Related and Support views fetched 56,869 and 37,343 bytes.
Revisited views required no further fetch. Total SQLite storage rose from
1,257,472 to 1,273,856 bytes.

Six fresh Linux Qt runs used the same file picker and matched all seven
panels. The median first site action moved from 0.75 to 0.39 s. The first
Related action moved from 0.35 to 0.39 s. The journey from selecting the file
through the original assertion moved from 1.62 to 1.35 s.
[Site operations receipt](../evidence/interactive_workspace_site_operations_20261125.json)

### Open a retained activity context and assay

The opt-in reader now prepares the recorded links from the visible activity
rows of a saved Deck reading. The original activity context and its retained
assay endpoints carry the exact action, origin and Deck occurrence. A missing
or changed block uses the complete original reader and repairs the local
generation. Other destinations use the complete reader when they are outside
the prepared scope.

On the same public BTS workspace, one automated Linux Qt run per version put
prepared opening at 0.54 s in both versions. The path from the activity
records to the assay changed from 26.38 to 0.36 s. The earlier backend spent
24.43 s completing the original admission when opening the activity context.
The new prepared route reads both panels with complete admission forbidden in
the diagnostic. A scoped regression uses an exact repeated Deck occurrence and
checks both Back actions and recovery from a missing assay block.
The background writer also receives the prepared assay as a save position.
It independently verifies the portable output and recovers the assay, the
activity context and the original record list at the same Deck occurrence.
[Receiving receipt](../evidence/interactive_prepared_activity_assay_20261128.json)

### Return to the assay after prepared reopening

When the saved Deck assay has a recorded activity context and preceding
activity list in its Back trail, complete admission prepares the visible
activity links at that exact list position. Reopening with the prepared
generation can then go Back twice and follow the same original links at
the same Deck occurrence.

One matched backend run per version returned to the assay in 27.23 s
and 1.7 ms respectively. The earlier route reread the complete original.
The new route kept the prepared reader and both versions received
byte-identical portable output. A fresh automated Linux Qt session
opened the saved assay in 0.55 s, returned from the activity list to the
assay in 0.38 s and verified both exact Back steps again. The two selected
offline groups passed 11 cases, including the repeated Deck occurrence.
[Receiving receipt](../evidence/interactive_prepared_assay_restart_20261128.json)

### Query a record from a prepared Deck

Open a retained link at the second occurrence of a public Card in a filtered
Deck. Query the MONDO parent `MONDO:0000940` from `MONDO:0001444` and the
PDB chemical component `BTS` from the retained P52270 structure context.
The receiver checks each link on its original visible page. Each explicit
query uses its declared fixture client once. The complete and prepared
routes preserve the same original link and Back trail and receive the same
source outcomes.

In automated Linux Qt, prepared openings took 0.39 s for MONDO and 0.41 s
for PDB CCD. Fresh sessions opened the saved workspaces in 6.04 s and 5.44 s
via the complete reader. Each exact query report remained readable, and
**Return to previous query** and **Back** restored the original occurrence
and filtered Deck. The fresh sessions issued no source queries.
[Receiving receipt](../evidence/interactive_prepared_record_queries_20261129.json)

### Reopen a saved query with its original return

Private scope format `@10` keeps the acquired Card's reading, the original
query report and the single previous reading with no report of its own.
The active Card and previous reading each keep their position in the
portable workspace. Back, reference copies and complete fallback use
the position belonging to the selected reading. A missing report block
triggers complete admission and a replacement cache generation. The
portable workspace format stays the same.

After an unchanged prepared opening, saving verifies both recorded
positions and the original query report before writing the original
portable payload. Both tested gzip files are reproduced byte for byte.
Saving after returning to the prior reading saves that current position
and its native trail.

The comparison reuses the two portable query outputs from the earlier
MONDO and PDB CCD receiving. A fresh service and Qt session receive each
report and return to the exact repeated Deck occurrence and filter without
source access. In one Qt opening per condition, MONDO moved from 9.40 to
1.08 s and PDB CCD from 8.77 to 0.58 s. First preparation still receives
the complete originals.
[Receiving receipt](../evidence/interactive_prepared_query_reopen_20261129.json)

### Reopen and save a chain of queries

Private scope format `@11` keeps the workspace's ordered query contexts.
A context can have a reading, a report, or both. Two reports can refer to the
same saved reading when a source query returns a report without a Card.
The directory stores an exact repeated application scope once and restores
an independent reading position for each context. Reports preserve their
original answers and source choices. A missing historical report block
triggers complete admission and replacement of the cache generation.

An unchanged save verifies the original workspace once and preserves its
portable payload. After returning to an earlier context, a save from
unchanged retained readings keeps the earlier contexts and the original
native packets they reference. If an edited reading needs complete replay,
the background writer shares one admission of the same original across
all its captured positions before verifying the new workspace.

The public chain adds CCD `BTS` and PDB `1TCD` to the original MONDO
reading. The PDB report preserves the CCD reading. Three returns recover
the CCD report, MONDO report and original filtered Deck in order without a
source request. In one automated Linux Qt opening per condition, complete
opening took 5.62 s and prepared opening took 0.75 s. Saving after two
returns took 4.12 s and a fresh complete opening verified the remaining
MONDO report and exact Deck return. The offline control also covers a
historical report with no reading, repeated reading isolation and cache repair.
[Receiving receipt](../evidence/interactive_prepared_query_history_20261129.json)

### Compare larger saved workloads from the checkout and a wheel

The public activity workspace has 6,378,625 encoded bytes and 27,253,269
decoded bytes. The other workload extends the public MONDO, CCD and PDB
chain to twelve original query reports using frozen clients. Use the
same portable inputs in the editable checkout and a separate Linux
environment with Sabueso installed from the local diagnostic wheel.
The installed environment uses the dependencies from `MolI_dev@3.14`.

Each backend phase starts a fresh Python process. Observe the complete
reader, first preparation and three prepared openings on a fixed CPU
per workload. Record elapsed opening time, peak process RSS and the
managed SQLite cache size. Delete the BTS trail block and a historical
query report block in the owned caches and check their replacement
generations. After recovery, save the original BTS assay and the query
history after six returns. Verify both outputs in an independent complete
reader. Automated Linux Qt also receives the prepared and saved routes.

The comparison keeps the original report texts, Deck occurrence, filters
and Back trail in its checks. Backend source connectors and Qt source
entry points are disabled during receiving. The receipt records the wheel
digest, package location, individual measurements and exact saved bytes.

| Input and environment | Complete open | First preparation | Prepared open, median of three |
| --- | ---: | ---: | ---: |
| BTS, editable checkout | 29.14 s | 29.60 s | 27 ms |
| BTS, installed wheel | 27.96 s | 33.74 s | 48 ms |
| Twelve-query history, editable checkout | 5.32 s | 5.60 s | 160 ms |
| Twelve-query history, installed wheel | 4.96 s | 5.23 s | 61 ms |

The original cache directories occupy 1.66 MiB for BTS and 0.87 MiB for
the twelve-query history after first preparation. The measured BTS repair
takes 28.85 s in the checkout and 60.33 s in the installed run. A repeat
with a copy of the installed cache that also contains the saved assay
takes 47.79 s. Each repair recovers the same reading and replaces the
rejected generation. The cause of the elapsed difference is open.
[Receiving receipt](../evidence/interactive_s62_saved_workloads_20261129.json)

#### Attribute BTS cache repair cost

Repeat first preparation and missing-trail repair on the same BTS bytes
and installed Linux wheel, in four fresh processes on one fixed CPU.
Use cold, repair, repair, cold order and start the repairs from copies of
the same cache generation. Record elapsed time and process CPU separately.

| Opening | Elapsed | Native admission | Cache preparation |
| --- | ---: | ---: | ---: |
| First preparation, two observations | 26.71–27.49 s | 24.35–25.09 s | 1.35 s |
| Repair, two observations | 27.28–28.03 s | 24.91–25.60 s | 1.32–1.39 s |

Every opening makes one native admission. Each repair replaces the rejected
generation and a fresh prepared opening follows the original assay and both
Back steps without another admission. Process CPU is within 24 ms of elapsed
time in the four openings. The earlier 48–60 s elapsed range did not recur.
Those runs lack phase and CPU timings, so the earlier difference remains
unattributed.
[Timing receipt](../evidence/interactive_bts_cache_repair_cost_20261129.json)

#### Reuse exact scientific replay in packed BTS originals

The attached Card and a Deck member in the public BTS activity workspace
use historical format @24. Both bind the same captured Cards, ordered inputs
and all six original scientific result records. An instrumented complete
opening counts 12 historical materializations. They account for 15.98 s of
cumulative profiler time, with overlapping calls and profiler overhead.

Use the existing admission-local result replay for verified @24 packets.
Each packet independently checks its physical records and logical limits
before looking up an expectation by the exact capture and result tokens.
The original result wire, manifest, views, root and navigation are verified
for each packet.

| Public BTS opening, two fresh processes per variant | Previous replay scope | With packed @24 replay |
| --- | ---: | ---: |
| Complete opening, median | 27.31 s | 24.69 s |
| Native admission, median | 26.17 s | 23.54 s |
| Historical materializations per opening | 12 | 6 |
| Sampled peak RSS | 319 MiB | 332–333 MiB |

The two variants alternate on one CPU. The comparison disables @24 replay
only in the baseline processes. All openings preserve the original Deck
occurrence, activity, Related, assay CHEMBL5138431 and both Back steps with
source clients blocked.

First preparation takes 25.31 s in a separate editable run. Deleting the
active trail block triggers one complete admission in a fresh process and
finishes repair in 25.79 s, including 1.09 s of cache preparation. The next
fresh service opens the replacement without another admission. In automated
Linux Qt, the repaired opening takes 0.53 s and the independently saved
assay opens in 24.85 s through the complete reader. Both render the original
assay, Deck occurrence and Back trail. The twelve-query control also
preserves all 16 backend reading points.

The 116 selected offline cases pass. The workspace gate reports the
intentional truncation of its single-activity ChEMBL fixture. The
SDK211/SDK218 test facade now uses the production capture dataclass for
typed record locations. Both packed SDK218 orderings verify replay and
reject a foreign expected digest.
[Native replay receipt](../evidence/interactive_bts_packed_replay_20261129.json)

#### Verify packed BTS headers after the physical checks

The format-24 decoder verifies the original packet seal, each shared record
address and the complete logical charge before reconstructing its format-23
payload. The header path then created and checked two temporary seals, one
for the format-23 header projection and one for its format-21 projection.
Pass the already verified packed data to the historical header predicates.
They still check format, producer, capabilities, object membership and the
origin manifest. The complete native views and original navigation are then
checked against the decoded packet. Literal format-21 and format-23 readers
verify their own supplied seals through their original entry points.

| Public BTS opening, median of two fresh processes | Temporary header seals | Verified packed projection |
| --- | ---: | ---: |
| Complete process CPU | 25.21 s | 15.86 s |
| CPU for both header projections | 9.78 s | 0.94 s |
| Peak RSS | 331 MiB | 300 MiB |

The four processes run in candidate, baseline, baseline, candidate order on
one CPU. One baseline takes 43.37 s elapsed with 25.27 s of CPU. In the
adjacent pair with under 1 ms of measured scheduler delay in each process,
elapsed time moves from 25.15 to 16.06 s. All samples charge 151,560,547
logical bytes and preserve the same Deck occurrence, Related panel, assay
CHEMBL5138431 and both Back steps. The twelve-query control retains all
16 reading points.

The editable service repairs a missing active trail block in 16.44 s.
A fresh backend opens the repaired cache in 53 ms. Saving the original
assay reproduces the previously verified gzip file byte for byte. An
independent complete reopen receives its assay, occurrence and both Back
steps. Automated Linux Qt opens the repaired reading in 0.51 s and the
saved assay through the complete reader in 17.05 s. Four selected SDK216
and SDK218 cases pass, including the refusal of a resealed origin policy
or changed view membership.
[Packed header receipt](../evidence/interactive_bts_packed_headers_20261129.json)

#### Share enclosed format-24 Card record encodings

The public BTS attached Card and Deck member each contain 23,385 physical
records. The existing format-36 encoder produces the exact canonical
bytes, packet digest and member digests for both historical format-24
packets. In isolated measurements, the sum of the median CPU times for
the two packets falls from 1.52 to 0.69 s.

Use the common encoder for recognized packed Cards inside a workspace
or its Deck. The encoded records feed their individual addresses, the
pool and packet seals and the enclosing hashes. The native decoder
checks the calculated binding against the same packet, its declared
seals and any independent expected digest. The original logical charges
and all header, scientific and navigation checks apply. If a record
address differs, the enclosing reader computes the full workspace seal
before native admission diagnoses the record.

| Public BTS complete opening, median of two fresh processes | Independent encoding | Shared encoding |
| --- | ---: | ---: |
| Elapsed | 14.09 s | 13.59 s |
| CPU | 14.08 s | 13.59 s |
| Peak RSS | 300 MiB | 295 MiB |

All four processes run on one CPU in baseline, candidate, candidate,
baseline order. Each charges 151,560,547 logical bytes and preserves
the exact original Deck occurrence, assay CHEMBL5138431 and both Back steps
with source access blocked. The twelve-query control retains all 16
reading points.

The public cache repairs its missing trail block in 14.18 s. Saving the
assay reproduces the previously verified gzip bytes, and independent
complete reopening receives the original assay and Back trail. Automated
Linux Qt opens the repaired reading in 0.53 s and the saved assay through
the complete reader in 14.22 s. All 121 selected offline cases pass. The
two deliberately altered public packets are rejected at their original
record addresses after resealing the containing documents. An invalid
workspace seal takes precedence in both controls.
[Packed wire receipt](../evidence/interactive_bts_packed_wire_20261129.json)

#### Receive the packed readers from a local wheel

Build a local wheel from the current working sources and install it in a
separate Linux Python 3.14 environment using the dependencies from
`MolI_dev@3.14`. Verify the import outside both source trees and compare
the package files in the wheel, in the working checkout and after
installation. Versioningit generates the installed version file. The
other package entries match the checkout, including the shared wire
encoder, explorer assets and seven historical source manifests.

Receive the historical BTS activity, the twelve-query history and the
public five-entry Deck with a repeated HsTIM. The latter is the retained
51,579,685-byte decoded Sources workspace recorded in the November 28
S6.2 backend observations. It charges 148,699,421 logical bytes. The
64,562,385-byte BTS Deck remains pending recovery for installed
qualification.

| Installed Linux backend, one observation per condition | Complete opening | Repair | Prepared reopening |
| --- | ---: | ---: | ---: |
| Historical BTS activity | 13.92 s | 14.79 s | 0.023 s |
| Twelve-query history | 4.57 s | 5.04 s | 0.059 s |
| Five-entry public Deck | 12.02 s | 11.51 s | 0.112 s |

Fresh processes exercise each condition. The larger Deck repairs a
missing active panel block. Its prepared route reads Sources offset 40
at the second HsTIM occurrence, reopens the exact assertion and returns to
the Card and Deck without another complete admission. The backend
compares the original source payload and the four panels with the
previous verified receipt.

All three saves match their existing verified gzip counterparts byte for
byte. Automated Linux Qt opens each repaired cache in 0.52–0.55 s (the
BTS sample takes 0.53 s) and independently reopens the saved files
through the complete reader. For the larger Deck, the prepared and
complete routes display the same Sources page, assertion, Card overview
and five-entry Deck. Eight packed-wire cases pass against the installed
wheel from a copied test file outside the checkout.
[Installed reader receipt](../evidence/interactive_installed_packed_readers_20261129.json)

### Pending human inspection

The maintainer deferred the opt-in reader walkthrough on 2026-11-24 and
confirmed the deferral of interactive participant testing on 2026-11-28.
Automated receiving and cache work continue. When the walkthrough
resumes, use the same original and output directory for the initial
preparation and the later reopen. Follow an occurrence into P52270, open
one literal assertion and return to the same Deck position. Also reopen
the saved active researcher reading and observe its retained view and
Back. Record the human observations alongside the automated timings.

### Operational review of prepared reading

Keep prepared reading opt-in after the saved-view comparison increment.
The first opening of a portable original still verifies it completely and
can prepare a local generation. Reopening through the picker can use
that generation. The public five-entry Deck journey checks both openings,
then visits the second TcTIM occurrence, enters Sources, saves at offset
40 and opens the new portable file through the picker. Back returns to
the same Card occurrence and then the original Deck. The backend also
opens that output with independent complete verification.

In one Linux Qt/Xvfb run with the existing verifier, the first picker
opening took 27.83 s and the prepared picker took 0.57 s. From the
prepared Deck, opening the second TcTIM occurrence and its Sources
panel took 0.44 s and 0.54 s respectively. Saving the second Sources
page took 33.82 s, and opening that saved file through the prepared
picker took 0.56 s. The independent complete backend reopen of those
same bytes took 28.63 s. These are observations on one public Deck.

The local failure cases cover a missing prepared block, a changed original,
a bad manifest and interrupted publication. A bad local generation can be
rebuilt from the verified original. If that original fails verification,
the service retains the current reading. The portable save remains the
input for independent complete receiving.
The four selected recovery cases passed. The broader offline batch reached
its time limit without a receptor result.

Use this route in the next unaided inspection. Record time to the first
requested source as well as picker time, and exercise the same route
with a fresh output directory. Default adoption remains open pending
broader workload and provider coverage and the human observations.
[Timing and receiving receipt](../evidence/interactive_workspace_view_cost_20261127.json)

### Cache repair and retirement

The managed cache replaces a rejected generation after complete admission of
the same original. A missing block at opening uses complete receiving. A
missing Related block during navigation also recovers the exact return point
and continues the requested action from the complete reading. The next
session can use the new generation. Actions outside the prepared scope use
the complete reader without requesting cache repair.

Each scoped session and its forks retain a shared SQLite lease. A cache
writer serializes preparation across processes, and a short catalog lock
coordinates lookup, retirement and receipt publication. Retiring an
obsolete generation requires an exclusive lease and a valid ownership
marker. A later preparation collects unleased generations from superseded
revisions, prior repairs and interrupted publication. Current receipts
and generations still leased account against the budget. If those fill the
budget, preparation can wait for a later open. Releases of the leases and
retirement leave the portable originals untouched.

Managed format 4 adds the lease database to each generation. The prior
cache directories remain outside the managed budget because older clients
opened them without leases. The first managed opening therefore requires
complete admission. The new format has been exercised with independent
processes on the receiving Linux filesystem. Other filesystem and platform
configurations remain unqualified.

Twenty selected offline controls pass. On the public site workspace, a fresh
Qt process reopened after manifest loss in 4.40 s, including complete
admission and replacement. The next fresh process opened the repaired cache
in 0.30 s. The original digest and all seven panel comparisons, including
the source assertion and Back, matched. These are two observed openings on
one fixture under software rendering.
[Cache recovery receipt](../evidence/interactive_workspace_scope_recovery_20261125.json)

### Save and reopen from the scoped reader

Navigation in the scoped reader updates the workspace save state. When
**Save workspace** runs, the ordinary writer reads the original portable
bytes retained at opening, replays the accepted action journal, and checks
the exact active position, Deck occurrence, page and Back trail. Scoped
readings in opened query history use the same handoff. If an earlier action
has already materialized the complete reading, the writer uses a detached
copy of that session. The writer checks and publishes the complete workspace
with the existing portable format and writer limits.

Saving leaves the live scoped session in place. Failed replay or saving
keeps the current reading and the previous saved file. The workspace guard
uses the same save path when replacing a dirty reading. **Save workspace
and reopen** retains the file selected before saving as the reopen target.
The same-process recent-save shortcut still serves matching latest outputs.
The saved file can also be reopened from a checked scope with the file picker
or reopened by the complete reader on its own.

The sidebar follows the original route catalog's order after reopening.
Canonical mapping order in a saved file does not determine the button order.

In actual Linux Qt, the public site workspace saved the active source
assertion in 11.26 s. Cancelling a reopen preserved the changed panel and
save state. **Save workspace and reopen** then retained the changes in a new
file, reopened the previously selected original, and preserved the earlier
file's bytes. The complete reader independently matched seven panels across
the two portable outputs. A Deck made with two occurrences of the frozen
public P52270 Card preserved the second occurrence and the second source
page, including Back to the exact Card and Deck. In that Qt run saving took
28.59 s and reopening from the prepared scope through the picker took 0.52 s.

[Scoped save and reopen receipt](../evidence/interactive_workspace_scope_save_20261125.json)

### Save large Deck source pages

The earlier public BTS source-page save exceeded the 64 MiB decoded limit
when the composer stored a Deck packet of 64,561,969 bytes and an additional
active Card of 58,326,205 bytes. The active Card shared 135,586 exact value
records with its retained member packet. The common entries occupied
52,419,238 canonical JSON bytes. Keeping only the different value records
would still need more than the approximately 2.43 MiB of remaining space,
before the cost of identifying removed records.

Workspace @2 refers to the exact Deck occurrence, its original overview
and the sources view produced from that already verified member. The
writer uses this representation for the bounded overview-to-sources trail
of a retained Deck member. The complete reader checks the full native Deck,
both view handles, page bounds and retained support before restoring the
application trail. The scoped cache and the local index receive the same
workspace. A separate native Card component still carries other trails.
Ordinary workspace @1 files remain readable.

The public BTS save added 350 decoded bytes to the original workspace,
for a total of 64,562,735 bytes. The scoped and complete writers produced
identical transport bytes. The final Linux Qt run saved in 85.96 s and
reopened through the picker in 0.78 s with the prepared cache. Independent
complete receiving matched the second P52270 occurrence, its second
sources page and Back through the Card to the Deck.

The BTS assertion detail opened from this page lacks the explanation and
link closure required by the original writer. When the scoped literal
view establishes this condition from its retained operation keys, saving
reports it before reopening the portable original. Qt reported the refusal
in 0.20 s and preserved the exact current reading and save state.

[Large Deck save receipt](../evidence/interactive_workspace_large_save_20261125.json)

### Next increment for the reader

The [save optimization plan](interactive_workspace_save_plan_20261125.md)
receives a narrow composition from retained bytes and exact scoped position
with independent output verification. The retained-view follow-up reduces
repeated native verifier work. Remaining save cost and broader trail reuse
can be reassessed alongside the scoped-reader feature checks.

Extend measured coverage of the native actions and provider workflows beyond
the verified BTS drawing and reference actions below. Test actual available
provider routes on the same originals and compare complete reading, scoped
reading and fallback.
Wider coverage and provider parity remain prerequisites for default adoption.
Measure early size feedback and exact component reuse for larger active trails
beyond the retained Deck sources route.

Exact shared-record reuse for the first portable admission remains a separate
performance experiment. The deferred human walkthrough can resume alongside
this work when the maintainer is available.

#### Reference and drawing parity check

The backend opened the exact BTS Deck occurrence both from an empty scope
cache through complete verification and from an existing verified scope.
Both retained the Card view identity and returned to the same Deck. On the
complete route the temporary reference pinned that exact occurrence and
kept its position while the main pane opened the original PDB CCD drawing
assertion and returned. On the scoped route, the service declined the
reference and the reading had no drawing descriptor or original drawing
source action. This uses the verified development ZIP and exercises the
consumer's public reading data without a new Qt rendering run.

The [initial receipt](../evidence/interactive_workspace_retained_view_verification_20261125.json)
records both gaps under [Sabueso #124](https://git.uibcdf.org/MolI/sabueso/issues/124).

#### Scoped BTS drawing and independent reference

The drawing descriptor uses the scoped focal Card and validates the same
PDB CCD assertion and provider binding as the complete route. The scoped
action opens that typed location locally and retains it for exact replay
when an action later requires complete verification.

Pinning a scoped reading restores a fresh leased scope and replays the
primary pane's typed actions. The new reference gets its own reading revision
and mutable navigation registries. If a verified scope cannot recover the
exact point, the original complete reader reconstructs an independent
reference and checks its position before publication.

One cold and one warm Linux Qt run opened the same public BTS Deck with the
verified local handoff. Both displayed the drawing, selected an atom, opened
its exact PDB CCD assertion, restored drawing selection with Back, navigated
the reference independently and returned to the same Deck. The reference
could also be pinned from the open assertion and return to the same Card
while the primary pane kept its own position.

From file selection to the visible Deck, the empty-cache run took 28.81 s
and the prepared-cache run took 0.47 s. Pinning the BTS Card took 2.26 and
0.29 s respectively. Opening the drawing source took 0.32 and 0.44 s.
These are individual observations in Linux Qt under Xvfb. The offline
checks verify a local drawing-source action without complete replay and
the exact reference fallback when the scope cannot be acquired.
[Scoped parity receipt](../evidence/interactive_workspace_scoped_parity_20261125.json)

#### Save and recover the structural BTS trail

The public researcher archive retains the ligand-instance list and the
original BTS instance J in 1SUX. Opening that retained topic from the
verified overview transfers to the complete reader. The instance menu
exposes its original structure declaration and sources. To reach the
captured BTS Card from here, search retained content for BTS, open the
typed entity's Ligand context and choose Open retained ligand. The exact
protein occurrence remains the entry for Back. The direct instance-to-Card
action remains a separate design question.

The larger public original explicitly marks the ligand-instance topic as
`not_saved`. The verified scope now presents the same original unavailable
result locally. A retained instance list still goes through the complete
reader. This distinction preserves the original absence and gives immediate
feedback on the unavailable route. On the larger original, the observed
backend action fell from a 29.24 s complete fallback to 0.002 s with the
same unavailable panel and exact Back.

For a cached multi-view Deck trail, the active panel identifies the exact
focal Card even when the selected Deck occurrence belongs to a protein.
The BTS drawing now checks its original PDB CCD assertion against that
focal Card's verified member block. Opening the assertion can recover the
complete reading and check its position before applying the action.

The earlier researcher file refuses a save of the extended trail because
the required explanation and link closure was never retained. The refusal
keeps the current reading, the original file and its Back path. A fresh
exploration from the same captured public Deck supplies the full trail
without contacting sources.

Linux Qt saved that exploration in 29.95 s. The saved file reopened in
0.31 s with its prepared cache and in 16.79 s after removing the trail
block from an owned test copy. Both reopened the same drawing and
recovered all six Back steps, including the original 1SUX instance J and
the same ordered Deck. The complete reader rebuilt the test cache and the
next scoped lookup succeeded on the same unchanged file. Opening the PDB
CCD assertion from the warm restored trail took 17.39 s through complete
verification and then returned to the same Card. The two offline route
controls and the full 60-case selected gate cover the new bindings.
[Structural trail receipt](../evidence/interactive_workspace_structural_bts_return_20261125.json)

#### Open the original BTS assertion from a prepared trail

Prepare a single drawing-source continuation during complete admission
of the small saved Deck trail. Use the handoff's checked source locator
and the native action in an independent Card reading. Store the resulting
panel separately, with its origin and destination identities. Opening
the drawing source checks the same locator and origin and reads that
block. Back returns to the same Card in the same Deck occurrence.
If the continuation is unavailable, use complete replay. If the block
is damaged, rebuild the local generation after verifying the original.

Two pairs in Linux Qt, with independent processes and empty initial
caches, measured median source opening of 15.64 s before and 0.27 s
after the change. Median warm file reopening was 0.21 and 0.22 s.
The first file opening, including complete admission and cache
preparation, was 16.05 and 16.75 s. Every trial used the same portable
file, exact source, returned Card, Deck occurrence and 18-bond drawing.
The 62 selected offline cases include missing and damaged blocks and
complete replay after the fast action. The scope remains opt-in and
specific to the verified provider and retained trail.
[Paired Qt receipt](../evidence/interactive_workspace_drawing_source_20261125.json)

#### Bind a direct ligand Card route to the original instance

The two public protein occurrences each retain the same exact
`has_structure` declaration `REL_22f9c2e7d3c2b615` for `pdb:1SUX`.
Its RCSB PDB source describes the BTS nonpolymer declaration and the
retained instance J. The supplied BTS Card retains a separate CCD
`same_as` statement from `pdb.ligand:BTS` to
`inchikey:XBNHRNFODJOFRU-UHFFFAOYSA-N`. These statements support
navigating from an occurrence to a captured description of its declared
component. The occurrence and component retain their respective identities.

**Open ligand Card** appears in the native instance detail when the two
source bindings resolve a unique supplied capture. The versioned
`ligand_instance_component_links@1` route verifies the exact typed
instance location, the RCSB PDB component and instance declaration,
and a direct PDB CCD statement identifying the molecule. The application
keeps the original Deck occurrence and returns directly to the instance.
Missing structural support, missing CCD support, an unsupplied destination
and competing captures have explicit states. The link neither queries
sources nor compares display labels.

Saving the traversed route retains the two source bindings and the
actual destination as native navigation. The reader verifies them on
admission. On a small prepared trail, Back and the next opening can reuse
the previously verified adjacent points. An older archive keeps its
original recorded operations, including the original
`ligand_instance_context_links@1` parent navigation. A new saved route
requires a reader that supports its rule.

The final public Linux Qt walkthrough reached the supplied BTS drawing in
0.24 s from the exact 1SUX instance. Workspace saving took 22.29 s. In the
prepared cache, reopening took 0.29 s and the action after Back took
0.27 s. The same run also opened the previous portable original and
verified its unchanged path back to the instance. These timings describe
one public Deck with private Xvfb and software rendering.
The 106 distinct selected offline cases passed across the main selection
and a separate local-loopback replay for the three upload cases that
the sandbox could not start.
[Qt and offline receipt](../evidence/interactive_ligand_instance_card_20261125.json)

#### Keep a live 3D preview beside a scoped reading

The same portable BTS trail can accompany an explicitly supplied local
model. The launcher now allows `--experimental-scope`,
`--experimental-model` and the verified drawing handoff together. The
scope contains retained Card/Deck knowledge and navigation. MolSysViewer
owns the separate live viewport, model input copy and close/reopen
operations. The portable workspace keeps the reading and its original
bindings. A later launch needs an explicit model input to open a preview.

Receive the public 1TCD model beside the BTS instance of 1SUX. The two
contexts are intentionally distinct. Both readers keep the model's
correspondence visibly unestablished. The local combination uses the
existing experimental provider surface. Mapped selection, supported
embedding and the provider's installed-artifact route remain separate.

In Linux Qt the exact instance, ligand, source and Back panels agreed on
the complete and scoped paths. The warm run retained the viewport and its
camera through complete fallback, saving and reopening the reading. The
saved file carries the reading without the model's runtime fields. Closing
the preview and reopening the explicit input gave a fresh runtime at the
same owned origin. A rejected model left the cached reading and the BTS
drawing available.

One launch per condition reached the usable reading in 20.51 s complete,
22.76 s with an empty cache and 6.87 s with a prepared cache. The reading
and model were both ready in 25.59, 27.96 and 12.27 s respectively.
The warm original drawing-source action took 0.31 s. The Properties
action still paid 14.05 s for complete fallback under the same live model.
The 60 selected offline cases include both pending-close routes.
[Qt and offline receipt](../evidence/interactive_scoped_molecular_preview_20261125.json)

#### Open Properties from a verified retained trail

The original BTS workspace returns `not_saved` for Properties. The
complete reader spent 1.17 s decoding the original, 11.51 s verifying
it and 0.03 s resolving the topic in an isolated single-CPU profile.
The earlier combined Qt run measured 14.05 s for the same operation.

During complete admission or cache repair, prepare the native
Properties result for the active point of a small retained trail. It
shares the isolated reading used to prepare the original drawing-source
action. Each cached continuation carries its typed action, exact origin
and destination. The reader verifies those bindings on use. An original
retained Properties result keeps its values, units and source context.
The saved absence keeps its original result and reason. In a literal
member scope, the verified topic catalog can also prove absence.

Property row detail and actions outside the prepared scope use the
complete reader. Complete replay checks the exact new position and
preserves Back. If a prepared block is damaged, the complete reader
uses the original and replaces the local generation. The portable file
uses its original format throughout.

Two matched Linux Qt pairs used the same public workspace, active 3D
model and 2D handoff. The median Properties action fell from 14.05 s to
0.73 s, and Properties plus Back from 14.73 s to 2.23 s. Back by itself
took 0.69 s before and 1.50 s after; the sample leaves that difference
unattributed. Cold launch to a usable reading was 21.57 and 19.86 s
respectively and still includes complete verification. The cache
database grew by 16 KiB. The 64 selected offline cases include exact
complete replay, a retained dalton quantity and damaged-block repair.
[Paired Qt and offline receipt](../evidence/interactive_scoped_properties_20261125.json)

## Make first import faster in its own right

An older portable workspace is a single compressed envelope with a shared
native graph. The first read on another installation still checks its
original semantics independently. Prioritize the measured redundant header
seal work, then exact reuse of checked physical records and immutable captures
within one admission. Verify root membership, options, source support and
original navigation independently at each use. On the researcher input,
29,972 of 29,973 native value records coincide between the active and Deck
roles while their roots differ. That is an opportunity for reuse without
merging the two reading states. The earlier isolated header probe identified
2.71 s on BTS and 4.17 s on the researcher input as seal work. The format-36
reader now checks its bounded projection with the frozen format-35 header
predicates directly. Standalone format-35 input still checks both its bundle
and member digests. The portable path applies the full physical and semantic
predicates. [Complete-reader optimization plan](interactive_workspace_save_optimization_20261124.md)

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

### Reuse component bytes at first import

Canonical JSON encoding was the largest individual function in the
instrumented researcher import. The workspace previously encoded
its body for the envelope digest, then encoded each nested sealed
Card or Deck again for its workspace address. The reader now emits
the same canonical field and component bytes in order while counting
the original UTF-8 length. It hashes each component encoding into both
bindings and releases its bytes before encoding the next component.

The envelope must still match the original seal. The component address,
native seals, role-specific original views, ordered captures and total
logical work budget are checked independently. A changed component at
its old address is refused even if the caller recomputes the workspace
seal. Both workspace versions keep their existing portable representation.
The complete native verification remains the main cost.

Two fresh-process observations per version on each original preserve the
same panel, result and Deck context. Median decode and complete admission
fell from 30.45 s to 26.55 s on the larger BTS archive and from 19.40 s
to 18.67 s on the researcher archive. These timings include transport
decode and all native verifiers. The reuse of verified records between
native components remains a separate candidate.

One pair through the fresh Qt file picker opened the larger archive in
28.85 s before and 26.64 s after. Both committed the same native panel.
All 94 selected offline cases passed, including canonical byte-count
parity and refusal of resealed substituted Card or Deck components.
[First-import and Back receipt](../evidence/interactive_workspace_first_open_and_back_20261125.json)

### Reuse scalar lengths in native shared-value decoding

The initial probe on the researcher and larger BTS archives spent about
0.68 and 0.66 s on captured Card schema, quantity seals and snapshot
checks. Reuse keyed by verified shared records would chiefly help the
researcher archive, where two native packets use the shared format.
Both archives spend more time in the current shared-value decoder.

During native format-36 unpacking, keep a bounded per-packet cache of
canonical lengths for exact strings and integers. JSON null and boolean
lengths are fixed. Each floating-point encoding keeps its own length,
including the different representations of signed zero. The decoder
still verifies record and packet digests, references and their reachability,
mapping keys, expanded logical length, and per-component size limits.
Each logical occurrence keeps its full byte charge. Reuse of complete
validated records across native packets remains a separate experiment.

Two headless observations per version on each original gave a median
native unpacking time of 5.59 s before and 5.24 s after for the larger
BTS archive. Its median complete admission, measured after transport
decoding, was 25.96 and 25.17 s. The researcher archive moved from
2.42 to 2.38 s in native unpacking, with complete admission near 18 s
in both versions. All samples restored the same panel and logical
byte count. All 159 selected offline cases passed.
[Native decoding receipt](../evidence/interactive_workspace_native_scalar_lengths_20261125.json)

### Reuse verified Card captures across native components

Use one bounded cache of schema, quantity and snapshot checks during a
complete Deck or workspace admission. Its key binds the canonical stored
Card, including its quantities seal and original store order. An equal
snapshot pin alone cannot transfer those checks. Each component retains
independent data, record positions, focal scope and saved navigation. The
Deck and any independently restored Card trail still have to agree on the
complete original capture pool and ordered inputs. Each component also
keeps its full logical-byte charge. A separate admission repeats the checks.

Two fresh-process observations per version on each public original retain
the exact displayed result, item order, Deck context and total logical charge.
The researcher archive goes from 20 to 4 Card checks. Their median combined
time falls from 0.69 to 0.45 s, and complete backend admission after transport
from 16.96 to 16.22 s. The larger BTS archive goes from 16 to 4 Card checks
and from 0.63 to 0.47 s for those checks, with complete admission near 23.5 s
on both versions. A single Linux Qt/Xvfb file-picker pair renders the same
BTS panel in 27.63 and 26.64 s. This pair checks visible parity. More pairs
would be needed to estimate a Qt speedup. All 184 selected offline cases
pass. Complete native view and result validation remains the larger cost.
[Capture verification receipt](../evidence/interactive_workspace_capture_verification_20261125.json)

### Compare retained-view cells and typed locations

An instrumented first opening attributes 5.01 s of researcher admission
and 7.83 s of larger BTS admission to the original format-35 view
verifier. The generic state checks account for 1.62 and 4.20 s of those
observations. The larger archive runs 65,906 generic cell checks, while
typed location resolution accounts for 1.04 s across the whole admission
including support lookups. These profiled intervals overlap.

During read-only validation, the location walker keeps the original
format, ownership, pin and type checks and avoids copying the retained
location after lookup. Public callers keep detached results. Format-35
verification checks JSON cell membership and exact fields individually.
Strings, Booleans, integers, null and empty containers have direct
comparisons only when their types match. Floats and nonempty containers
keep canonical comparison. Quantity records keep the original
PyUnitWizard units and value verifier. Each view checks its own state,
support, display request and source/navigation bindings.

In two alternating fresh-process pairs per original, the BTS median state
check falls from 3.91 to 3.31 s, and complete view verification from 7.52 to
6.85 s. Complete backend admission after transport falls from 23.29 to
22.43 s. On the researcher original, median admission falls from 16.10 to
15.91 s. Each run preserves the exact displayed result, item order, Deck
context and logical byte charge. One fresh Linux Qt/Xvfb file-picker pair
renders the same BTS panel in 27.53 and 26.86 s. The pair checks visible
parity. The local gate covers 326 distinct cases, including the three
public SDK243 originals. Two serial attempts reached their elapsed
ceilings. The bounded partitions and a rerun of the updated test
counter establish the result on the same production code.
[Retained-cell and location receipt](../evidence/interactive_workspace_retained_cells_and_paths_20261125.json)

### Reuse reconstructed item references

The reconstruction profile attributes 0.44 s on the researcher archive
and 1.15 s on the larger BTS archive to building native view nodes.
The profile observes 27,919 and 70,953 item-reference calls across the
respective admissions. Rebuilding retained activity expectations accounts for
1.21 and 1.75 s in the two profiles. These sampled phase timings can
overlap.

The packed reader already hashes each selection entry's result and typed
location to reconstruct membership. Use the resulting references in
selection order for generic state verification. The selected references
already bound to those entries feed the unchanged view-identity hash.
Each view still checks its original request, display operation, item
closure, source support and navigation. Views with occurrence-aware rules
continue through their original membership functions. Reference
reuse stays within the current decoded Card bundle.

Two alternating fresh-process pairs per original preserve the visible
result, ordered items, Deck context and logical byte charge. Median
reconstruction falls from 1.16 to 0.81 s for larger BTS and from 0.44 to
0.30 s for the researcher archive. Complete backend admission after
transport falls from 23.36 to 22.42 s and from 16.79 to 16.24 s,
respectively. A fresh Qt file-picker run reproduces the BTS panel at
the previous verified head. All 248 selected cases pass, including
the public mapped original and the eight packed-view controls. The two
public unmapped originals remain in the complete qualification scope.
[Item-reference receipt](../evidence/interactive_workspace_item_refs_20261125.json)

### Compare complete and scoped Qt journeys

Counting both historical activity adapters separately finds six distinct
reconstructions on each large public original. The researcher archive
also has six exact repeat requests, all served by the existing replay
cache. The measured reconstruction work is 2.84 s on the researcher
archive and 3.13 s on BTS. The site archive uses neither adapter.
Retain the current replay rule and verify each distinct result independently.

On Linux Qt/Xvfb, open each unchanged public original from a fresh
application using the complete reader, the opt-in reader with an empty
scope cache and the opt-in reader with a prepared scope cache. The cold
opt-in route includes publication of the cache. Each condition follows
the same source and returns to the same reading. Open the saved portable
file through the picker, which bypasses the in-session recent-save shortcut.
Keep exact displayed content, order, occurrence, effective reference
availability and Back in the receiving checks.

Observed file-picker-to-result times on the current checkout, in seconds:

| First useful result | Complete reader | Empty scope cache | Prepared scope cache |
| --- | ---: | ---: | ---: |
| Second P52270 occurrence, source statements | 26.66 | 28.01 | 1.27 |
| Researcher activity panel | 18.74 | 20.63 | 0.31 |
| Researcher ligand source statements | 19.16 | 21.12 | 19.22 |
| Retained site comparison | 4.05 | 4.49 | 0.83 |

In this comparison the prepared researcher activity panel and immediate
Back were fast. Selecting Sources moved the delay to the next action by
requiring complete native admission. The following increment addresses that
action. Ordinary workflow parity, platform qualification and the unaided
researcher exercise still inform the default-use decision.

| Workspace action | Complete reader | Empty scope cache at original opening | Prepared scope cache at original opening |
| --- | ---: | ---: | ---: |
| Save BTS at the second source page | 34.47 | 35.69 | 31.43 |
| Open that saved BTS page through the picker | 27.49 | 0.33 | 0.40 |
| Save the recovered researcher activity panel | 35.74 | 54.39 | 52.48 |
| Open that saved activity panel through the picker | 19.99 | 0.27 | 0.26 |
| Save the retained site assertion | 6.51 | 6.66 | 10.17 |
| Open that saved site assertion through the picker | 3.44 | 0.27 | 0.24 |

One complete journey per condition establishes the observed comparisons.
The prepared cache improves reopening. Its save-time effect varies with
the original and the action. The two opt-in researcher recovery saves
used a prepared cache at the recovered activity panel.

The researcher activity archive permits the Sources branch to be read.
Saving from that branch refuses because its original explanation/link
closure is incomplete. The guard preserves the current reading and
existing files. The recovery test reopens the original activity panel,
saves it and returns to the same Card overview after reopening.
The time for the successful save in this scenario belongs to the
recovered activity panel. In that comparison the workspace-level Save
control allowed the attempt and the writer detected the missing closure.
See the later [save guidance](interactive_workspace_close_0160.md#explain-when-the-sources-branch-cannot-be-saved).
[Comparison receipts](../evidence/interactive_workspace_qt_journeys_20261125.json)

### Open Sources from the prepared researcher trail

During complete admission, keep the native literal Sources result for each
eligible retained position in a separately verified block. Bind it to the
native origin and the exact Card, snapshot and Deck occurrence. Private
scope cache format `@8` rebuilds older local caches from the portable
workspace. The portable format and its original assertions are unchanged.

The prepared activity reading can now return to the Card, select Sources,
page through the original items, open the exact assertion and go Back
without a complete restore. The original closure determines whether a
workspace can be saved from this branch. If the closure is absent, the
service reports it before restoring the workspace. The attempted save
leaves the reading and existing files intact. The later
[save guidance](interactive_workspace_close_0160.md#explain-when-the-sources-branch-cannot-be-saved)
shows the reason before a save attempt. Actions outside the retained scope
continue through complete admission.

The selected offline gate passed 68 cases including complete-reader parity
for a Card and a repeated Deck occurrence, second-page selection, off-page
refusal, exact Back, early save refusal and fallback. The latest backend
check on the unchanged researcher file measured 0.034 s to reopen the
prepared activity reading, 0.0065 s to open Sources, 0.0042 s to open the
original ChEMBL assertion and 0.0079 s to return to the list. The same run's
first preparation took 20.72 s. Two fresh Qt/Xvfb sessions with that prepared
cache reached the source list 0.71 and 1.01 s after using the file picker.
The previous observation on the same input was 19.22 s. The five compared
panels have the same content, exact assertion and return position. Qt showed
the missing-closure diagnostic in 0.25 and 0.26 s and left the reading intact.
These measurements cover the prepared path and this archive.
[Receiving and timing receipt](../evidence/interactive_workspace_trail_sources_20261125.json)

### Attribute Back with an active model

An instrumented Qt loop repeated Properties and Back on the same
verified public BTS trail. Each return restored the same original
Card, occurrence and 2D drawing. Timing separates the service handler,
browser response headers, reading DOM update and the external
receiver's panel comparison. These are bounded Linux/Xvfb observations
with an optional live 1TCD viewport in the same window.

Six returns per condition gave median service time of 3.3 ms with 2D
and 7.5 ms with 2D and 3D. From browser request to committed reading,
the medians were 58.5 and 72.5 ms. The external click-to-panel probe
measured 250.4 and 918.9 ms respectively. Most of the observed probe
gap lies outside the actual request-to-reading interval. Its native
click automation and follow-up panel query are included in that probe,
so the earlier end-to-end figure alone does not diagnose a Back
regression. Keep the instrumentation scope explicit in further Qt runs.
[Service and browser timings](../evidence/interactive_workspace_first_open_and_back_20261125.json)

## Receiving checkpoint

| Step | State | Observable exit |
| --- | --- | --- |
| Attribute delayed first access | Measured | Complete and indexed readers, first useful result and Qt launch timings on the same originals |
| Demonstrate a narrow local scope | Measured for BTS | Exact detached overview, two source pages, original assertion and Back in six trials, within the diagnostic capabilities above |
| 1. Implement the opt-in literal slice | Implemented and measured | App-owned generation, exact BTS occurrences, original assertions and Back. Regressions cover full fallback mid-trail, missing blocks and Back after cancellation |
| 2. Receive the normal reopening paths | Implemented | Qt file picker with the public originals. Service controls reopen the latest save after expiry and the earlier selected save. Real active workspace restores its current view and original Deck context |
| 3. Expand supported retained views | Implemented at bounded scope | Exact saved active trail and single-capture site result, Related, original source and Back. Prepared query histories preserve each report and its reading. Out-of-scope readings and actions use complete admission |
| Repair and retire managed cache generations | Implemented at bounded scope | Complete recovery, cached reopen, interrupted publication and retirement with live leases held across processes |
| Save and reopen through the original writer | Implemented at bounded scope | Complete portable save from scoped navigation, guarded replacement and independent receiving of saved results |
| Save a large retained Deck sources page | Implemented at bounded scope | The original Deck stores the retained capture once. The exact member occurrence, source page and Back trail round-trip independently |
| Improve independent first import | Direct header and envelope verification, scalar-length reuse and exact capture checks | Same logical header predicates, workspace seal, native component addresses and logical budget. Reuse across native records outside the Card capture remains prospective |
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
checks. The exact-source increment uses selected offline controls and actual
Linux Qt. The broader attempts reached their elapsed budgets and leave the
remaining qualification open. S6.2 remains partial. [Workspace tests](../TESTS.md)
