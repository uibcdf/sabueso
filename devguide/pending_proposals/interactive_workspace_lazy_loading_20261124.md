---
summary: Open the initial verified workspace reading and resolve retained sections on demand.
issue: https://git.uibcdf.org/MolI/sabueso/issues/124
status: open
opened: 2026-11-24
verification: measured
area: [human-exploration, persistence, performance]
---

# Load retained workspace sections on demand

Opening a saved workspace can defer both data retrieval and the semantic work
for sections the researcher has yet to visit. The first usable panel needs a
verified root and its dependencies. Navigation then verifies and prepares each
requested section. A full validation operation can still check the complete
archive for export, delivery and troubleshooting.

The [implementation plan and checkpoint](#implementation-plan-and-checkpoint)
specifies the first prototype, the evidence needed at each stage and the
decisions that follow it.

## What determines the opening cost

The current workspace is one compressed JSON envelope. The reader decodes the
envelope, verifies the native Card and Deck packets, expands the shared value
graphs, constructs the retained views and checks their original meanings before
showing the first panel. A cached file or a copy in RAM still takes the same
verification path. On the five-occurrence BTS workspace, the measured transport
read takes 0.72 s and complete backend admission takes 34.03 s. An index makes
the physical read selective. The main performance opportunity comes from
making materialization and independent semantic verification selective as well.
[Current phase measurements](interactive_workspace_save_optimization_20261124.md#where-the-wait-goes)

An out-of-tree experiment moved one actual format-36 Card packet from each
retained workspace into read-only indexed SQLite records. It fetched each
requested subtree, verified the address hash of every fetched record, parsed
the JSON with the existing duplicate-key guard, and followed its physical
references. Fresh connections used a warm OS page cache. The first case
follows the native Card root, which is an overview in the BTS Deck and is
already a large activity reading in the researcher workspace. The second case
includes the complete captured Cards and common object, location and scientific
result tables. These timings cover physical retrieval and integrity of those
records. They leave the domain, original navigation and Qt predicates for an
end-to-end prototype.

| Physical retrieval | BTS Card, 140,982 total records | Researcher active Card, 29,973 total records |
| --- | ---: | ---: |
| Native root header | 1 record, 0.39 ms | 1 record, 0.30 ms |
| Stored root view | 257 records, 14.22 ms | 11,248 records, 288.36 ms |
| Root view with common inputs | 30,707 records, 0.94 s | 20,281 records, 0.56 s |
| Stored activity view | 11,248 records, 0.33 s | 11,248 records, 0.29 s |

The eager first Card can be expensive when reopening directly into a large
result. The appropriate unit of retrieval is a view or page and the scope
required to verify it. The SQLite store in this experiment keeps canonical
JSON records uncompressed. The BTS Card alone occupies 70.49 MB in the test
store. Random access, archive size and logical work therefore need separate
measurements. A portable implementation can compare independently compressed
chunks. These two inputs contain a retained activity route. The existing saved
ligand-site original is a historical control that opens directly at its result.
Prepare a separate public reading for the deferred sites journey.
[Indexed receipt](../evidence/interactive_workspace_save_analysis_20261124.json)
[Saved sites control](../../tests/core/test_card_saved_sites_offline.py)

## Interaction and verification model

1. **Open the manifest and current reading.** Bind the archive version,
   manifest digest, Card and Deck occurrences, current navigation, declared
   capabilities and route index. Load the exact root view, its needed parent
   bindings and the original records that support the visible facts. Present
   available sections in the normal scrollable navigator. Keep saved page and
   Back destinations addressable without expanding each destination.
2. **Request a section.** Resolve its native address and its required inputs,
   fetch the corresponding groups and verify their physical and semantic
   bindings before showing the saved reading. For sites and contacts this can
   include a capture pin, structure or occurrence, position numbering, the
   original relationship and source assertion records, quantity metadata and
   the exact historic selection or result. Group related data and fetch in
   batches to avoid one storage request for every field. Treat complete-source
   or cross-Card dependencies as explicit inputs when a predicate needs them.
3. **Reuse the admitted slice.** Keep the currently visible slice and a bounded
   cache of recent verified slices for Back and revisiting. Bind cache and
   outstanding requests to the opened archive revision and request scope.
   Invalidate on replacement and keep separate navigation states for repeated
   Deck occurrences. Consider one low-priority prefetch for a common next step
   after measuring navigation, pressure and the cost of computing unused work.
4. **Report availability accurately.** A retained section may be unopened,
   loading, verified, or refused by its verifier. A section absent from the
   original has a distinct unavailable state. Preserve conflicts, unknowns and
   scopes from the original. A new source query or calculation remains an
   explicit operation. If a deferred section fails, keep the last verified
   panel, mark that section's failure and allow a complete validation report.

Physical integrity proves that a block matches its anchored digest. The reader
still validates the scientific relationships, stored original types and units,
source support and navigation at their owning scope. A locally modified packet
with recalculated hashes must still fail semantic checks when its affected
section is admitted. The manifest and each exposed slice need explicit bounds,
including repeat logical use and closure depth. Use a stable read-only archive
revision and the same recorded digest across the full lazy session. In SQLite,
`immutable=1` disables change detection and is appropriate only when the
underlying bytes are actually immutable. [SQLite file URI parameters](https://www.sqlite.org/uri.html#uri_parameters)

## Storage options

| Option | What it gives the explorer | What to measure |
| --- | --- | --- |
| Current file with deferred materialization | Existing interchange. A strict import can build an owned index once for future opens. The first import still reads the compressed envelope | First import vs subsequent open, invalidation and cache footprint |
| SQLite with indexed canonical record groups | Direct lookups by view, capture, occurrence or digest and a local read-only file. Python exposes SQLite directly in the development environment | Database size, chunk grouping, joins and batches, cold first view, per-section verification and atomic portable export |
| Chunked HDF5 through h5py | Natural slices over dense arrays such as coordinates or grids. A sliced dataset reads and decodes its touched chunks | Layout aligned to the actual slice, semantic key index for irregular records and compatibility on supported platforms |
| Versioned packed file with index and compressed blocks | Direct offsets, compact record groups and explicit file boundaries | Index integrity, exact physical/logical accounting, root and graph validation, portability and maintenance |

Use SQLite to prototype the record workflow because the current data is a graph
of named relations, views and source records. Keep the application's request
and verification interface independent of the storage engine. Compare HDF5
where existing or future arrays actually need that access pattern. An engine
choice follows measurement with representative semantic scopes and a portable
file design. [SQLite query planner](https://www.sqlite.org/queryplanner.html)
[Python sqlite3](https://docs.python.org/3.14/library/sqlite3.html)
[h5py datasets and chunk layout](https://docs.h5py.org/en/stable/high/dataset.html#chunked-storage)

## What improves and what still needs its own change

- **First usable view and memory.** Work follows the requested reading and its
  dependencies. Opening a Deck overview can stay small. Restoring straight into
  a large saved result requires its inputs and verification first.
- **First visit to a new section.** That visit pays retrieval, verification and
  rendering. Revisited sections can benefit from their verified cache. Visiting
  every section can approach the full workload, so compare complete journeys
  and test cancellation and feedback as well as initial latency.
- **Compatibility and saving.** Existing original files may need one full
  import. Incremental saving could keep unchanged verified blocks and publish
  a new small manifest for navigation changes. It needs a separate ownership,
  meaning and publication contract for a self-contained archive. Current
  canonical composition and simpler header verification remain useful for
  full validation, old files and exports.
- **Responsiveness and capacity.** Bootstrap readiness and the service worker
  still determine how quickly the interface reacts during a slow operation.
  An indexed store can reduce working memory while increasing on-disk size.
  Measure both and keep bounded background work.

## Implementation plan and checkpoint

**Prototype checkpoint (2026-11-24).** The local read-only index has actual
backend and Linux Qt receiving. The dependency inventory and paired measurements
are recorded below. The complete reader is the reference for scientific values,
support, navigation and archive-wide validation. Keep the indexed route opt-in
while the cost of admitting an individual large Card remains substantial.
The later [verified scope reader](interactive_workspace_reader_scope_20261124.md)
adds app-owned local scopes under a separate opt-in flag and follows the
first requested Card through its original assertion and Back.

| Stage | State | Result required to advance |
| --- | --- | --- |
| Physical feasibility | Done | Indexed retrieval of real retained records with exact physical digests and byte and record counts |
| 1. Verification scope | Done for prototype | Captured Deck, source and site routes bind to native readers and the admitted original |
| 2. Backend prototype | Done for prototype | Owned index, manifest digest, exact native component replay and physical and semantic refusals |
| 3. Qt journey | Done locally | Linux Qt opening, exact Back and repeated occurrences, retained site and source, read-only state and cancellation |
| 4. Evaluation and design decision | Done for prototype | Keep the local index opt-in. Profile narrower semantic receiving before considering default use |
| 5. Adoption and saving | Pending | Choose a portable format or writer only after qualifying the required independent receiving and interactions |

### Received scopes and timings

| Reading step | Uses the completed import | Checks performed on demand |
| --- | --- | --- |
| Deck overview and ordering | Exact ordered capture pins and snapshots, member metadata, original Deck requests, views and application state | Hash the original encoded file and manifest. Rebuild the Deck selection and replay its original positions, page and history with the native navigation predicates |
| Enter a Deck occurrence | Exact member-to-packet mapping and verified capture pool | Verify the referenced native Card packet with its historical reader. Check focal key and ordered input bindings. Keep occurrence and Deck return state distinct even across the same Card |
| Card overview with retained sites | Exact panel produced by the complete reader after import and stored in the pinned manifest | Check the manifest before presenting the overview. Retrieve and verify the native Card on the first navigation action |
| Site or source inside a Card | Capture, support, result and request bindings in that Card packet | Apply the exact original adapter and its complete focal input scope on first admission. Follow the native site and source routes. Back and revisits use the admitted reading |
| Already inside a saved Card | Active native application positions and, for a Deck, its entry occurrence | Verify the active Card packet immediately, bind its page and history, and defer the other native Deck members |
| Explicit indexed verification | Pinned original digest and manifest | Visit every indexed packet and apply its full historical verifier |

The genuine format-3 sites original remains the historical receiving control.
The separate deferred fixture uses public P52270, an overview as the active
reading and retained ligand-site comparisons with an original source. The
paired benchmark compares ordered panels after removing transient revisions
and the prototype's read-only save controls. The sites journey reads the
manifest at the overview and fetches the Card at the first sites request.
The current granularity is a native Card packet. A first source request in a
Card can therefore admit its other retained topics as part of that packet.

| Backend journey | Complete reader | Local index |
| --- | ---: | ---: |
| BTS open to Deck overview | 37.18 s | 0.072 s |
| BTS first P52270 occurrence | 0.015 s | 29.73 s |
| BTS overview, both occurrences, sources and Back | 37.73 s | 30.35 s |
| P52270 sites fixture open to overview | 4.06 s | 0.009 s |
| P52270 first sites request | 0.006 s | 3.84 s |
| P52270 overview, sites, source, Back and revisit | 4.10 s | 3.92 s |

These are medians of three alternating pairs with the OS cache warm. The
complete BTS journey saves roughly seven seconds on the indexed route.
Its first member request remains near 30 seconds. The sites journey largely
redistributes the work. The first index build pays complete admission. The
paired warm timings apply to existing indexes. The fresh Linux Qt runs observed
41.04 s and 3.40 s to the BTS overview, then 0.16 s and 31.98 s to enter its
first large Card, respectively. The sites route returned exactly after visiting
the original source and retained the overview when the pending visit was
cancelled. The deeper researcher workspace took 26.44 s and 13.68 s to open
in one backend comparison with identical readings and Back. Its Deck entry
context is preserved separately from the active focal Card. The receipt records
the import costs, comparison digests and resource controls.
[Receiving receipt](../evidence/interactive_workspace_indexed_prototype_20261124.json)

### Run the local development prototype

```bash
python -m sabueso.explorer._workspace_index original.json.gz /existing/private/path/derived.sqlite
python -m sabueso.explorer --reading original.json.gz --experimental-index /existing/private/path/derived.sqlite --output-directory /existing/private/path/readings
python -m sabueso.explorer._workspace_index original.json.gz /existing/private/path/derived.sqlite --check
```

Keep the generated receipt next to its database. Treat both as local products
of the complete importer. A different original digest or receipt version
requires a new index. The supported prototype input is a saved Card or Deck
workspace without a retained query history. The session is read-only. To save,
open the original with the complete reader. Cancellation prevents adoption of
the interrupted navigation while its one owned worker finishes verification.
File replacement also invalidates a late result.

### What the prototype can establish

First measure a **local derived index** built after full admission of the
original. Document which checks the import establishes and which the reader
repeats on demand. Bind the index to the exact original digest, index schema
and verifier revision. Keep the expected index manifest digest outside the
mutable index, in the receipt from the completed import. Check read records
against that anchor. Measure the original identity check and any index rebuild in the
journey that pays for them. A path or modification time can help find a
candidate index. Reuse requires the exact binding.

A **portable indexed archive** is a later option. An independent receiver
would need to verify the manifest, membership, relevant source and view
bindings, and required global checks without an earlier local import. A
successful derived-index trial establishes only the local access model.
Require fresh receiving and coherent-resealing tests on the portable format
before selecting it.

### 1. Map the exact verification scope

1. Use the five-occurrence BTS Deck to map **Open → Deck overview → Card →
   original source → Back**. Record the capture pins, input order, exact
   occurrence, view and recipe identifiers, source assertions, page and
   navigation state. Include both occurrences of a repeated Card.
2. Use the genuine [saved sites original](../../tests/core/data/card_exploration_sites_v1.json.gz)
   for historical receiving and exact result and support comparison. Its
   format-3 root is the ligand-site result. Prepare a separate reading from
   frozen public inputs, with a retained sites result and the overview as the
   saved active view. Verify both conditions before timing **Open → first
   request for retained sites → supporting source → Back → revisit sites**.
   Record the original result, selection and scientific rule, focal capture,
   typed positions and units, outcome and source bindings. Keep distinct
   controls for a topic absent from the saved original and a retained empty result.
3. List the required records and checks for each step, including any complete
   input set needed to verify membership, ordering, absence or a conflict.
   Distinguish the archived view record from the captured inputs needed to
   verify its meaning. Where a historic verifier needs a broader scope, load
   that scope and account for it in the measurement. Use an existing
   historical predicate wherever it can operate on the exact inputs.
4. Check two concrete dependencies first. The complete Deck reader verifies
   that member packets agree on the capture pool. A saved filter or sort can
   depend on the labels or kinds of every candidate occurrence. The historical
   sites adapter reconstructs the result from the focal capture, including
   contact declarations and source support. Measure the required captured
   input scope for those checks alongside the bytes of the visible view.
   [Deck verifier](../../sabueso/core/deck_exploration_storage.py)
   [Historical sites adapter](../../sabueso/core/card_ligand_site_history_v1.py)

Deliver a route-to-dependency table stating which checks apply at manifest
open, on each navigation step and during full verification. Give each row a
reference reading from the complete path. Compare typed values and units,
source IDs and rule versions, result status, occurrence, view and return
positions. Identify transient differences such as UI revision tokens before
comparing the two paths. Pin the public input digests, source revision and
ordered actions for the benchmark. [Saved sites controls](../../tests/core/test_card_saved_sites_offline.py)
[Deck controls](../../tests/core/test_deck_exploration_offline.py)
[Workspace controls](../../tests/explorer/test_workspace_offline.py)

### 2. Build a read-only backend prototype

1. Run the existing complete verifier on the immutable public originals and
   derive a disposable, owned index. Publish a usable index only after the
   original and index have been bound. Exercise interruption during index
   construction, a missing index and invalidation after a verifier revision
   changes. Keep a narrow storage interface that receives a pinned manifest
   and fetches named record groups. Put scientific checks in the reader above
   the SQLite candidate.
2. Admit the manifest, active root and its actual dependency closure. Resolve
   a source or sites request through the same staged sequence and compare its
   result with the complete reader. Verify physical bytes and semantic scope
   before returning values. Charge repeated logical occurrences within the
   applicable bounds. Trace which groups each step requested and which groups
   remain deferred.
3. Exercise a missing or damaged requested record and a correctly resealed
   change to a scientific value, source or route. For the resealed control,
   confirm that the fixture reaches the semantic check with valid physical
   digests. Include a valid record substituted from a different capture or
   Deck occurrence and a locator that points to a different archived view.
   A failing current root prevents adoption. A deferred failure is reported
   when the section is visited or during a complete check. Both cases
   preserve the previous verified panel. Test replacing the source or index
   during the session and bind adopted results to a single archive revision.
   Exercise limits on traversal and repeated logical use with a malformed or
   excessive closure.

Deliver an isolated prototype and a receipt for exact semantic parity,
deferral and refusal. Report retrieval and semantic verification times
separately. If a route needs the complete graph, show which predicate requires
it and use the complete path for that route. Proceed to Qt once the selected
first reading genuinely defers measurable work beyond the physical lookup.
If every initial route requires nearly the whole graph, narrow the candidate
to a useful route with a smaller scope or continue the complete-reader work.

### 3. Verify the real Qt journey

1. Connect the verified backend prototype through the existing explorer
   boundary for an opt-in receiving run. Present the first verified panel and
   its retained routes. Show a loading state only for the requested section
   and report failures beside that section. Preserve the distinction between
   a section that was never retained, an empty result and one still to be
   verified. Preserve exact source links and occurrence-specific Back.
2. Bind outstanding work to the archive and navigation revision. Exercise
   Back, cancellation, file replacement and a late response across two Deck
   occurrences. Keep a bounded cache for verified recent sections and compare
   the revisit with the first access. Measure responsiveness with the initial
   panel still visible during a slow request.
3. Keep the opt-in session read-only. Define Save, close and exit behavior
   before enabling it in Qt. Route any supported export through explicit
   complete verification. Check that closing or cancelling a deferred request
   leaves the saved original intact and releases owned resources. Distinguish
   cancellation of adoption from termination of the worker. Keep the work
   bounded during rapid navigation or close.

Record the actual Deck/source/sites journey in Qt and compare it with the
native reference. Treat opening directly into the saved researcher activity
view as a separate heavier first-panel case. Any prefetch experiment follows
the measured request path and is accounted for separately.

### 4. Decide from paired measurements

Compare the existing complete path, first legacy import including index build,
and subsequent indexed open with the same inputs and navigation end points.
Run BTS overview, the heavier researcher reading, the deferred sites case and
a small Deck control. Include a short journey and one that visits most sections.
Separate fresh startup from a chooser open in an already running application.
Record process-cold and repeated opens, with the OS cache condition stated.
Alternate the comparison order and report median and spread. Measure time to
the first usable verified panel, first source and sites response, Back and
revisit, the total journey, records and bytes read, index size and peak
process-tree RSS. For the derived index, report how many comparable opens
recover the cost of first import, or whether the observed savings ever do.
Before expensive runs, follow the current shared-resource policy, inspect
headroom and bound the run and its workers. [Resource-aware execution](../../MOLI_GUIDE.md#resource-aware-execution)

Set an acceptable first-click and full-journey latency from the measured
reference before comparing candidates. Recommend adoption only when the first
usable reading improves reproducibly beyond measured variation, the actual
navigation meets those limits and the original-integrity controls pass.
Report where deferred work shifts time to a first click or the first import.
Use the results to choose among a derived local index, a versioned portable
indexed archive or continued use of the complete reader. A benefit limited to
some routes can justify a bounded opt-in. If a result justifies an indexed
archive, select data grouping, storage engine and compatibility strategy
together. Record the decision and its evidence in the owning issue and
developer guide.

### 5. Close the adoption and saving design

For an accepted reader design, specify archive-wide validation, compatible
original import and the transition to any new version. Decide what a save
from a partially visited reading means. It must retain untouched sections and
exact lineage and still produce an independently receivable archive. Compare
complete export with incremental reuse of immutable blocks, including atomic
publication and failed-save recovery, before selecting a writer. Qualify
supported platforms and compatibility before choosing a default.

The [complete-reader and writer optimization plan](interactive_workspace_save_optimization_20261124.md)
tracks the header-verification and canonical-byte experiments separately.
Their results qualify the legacy import, full-validation and export paths.
Keep their measurements separate from the on-demand benefit. Update this
checkpoint after each stage with the input digests, source, actual results and
the next open decision. [Owning issue](https://git.uibcdf.org/MolI/sabueso/issues/124)
