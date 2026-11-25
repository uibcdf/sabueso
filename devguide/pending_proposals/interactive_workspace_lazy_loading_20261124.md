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
chunks. These two inputs contain a retained activity route. Use the existing
saved ligand-site original as a separate deferred sites case.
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

## First end-to-end prototype

Use a public retained Deck overview and a second original with an actual sites
result. Record how many captured blocks the root, first source, first sites
request and Back require under a real independent verifier. Keep both the
legacy reader and the explicit full-validation control. Compare cold and warm
time to a usable panel, first section latency, revisits, return, total journey,
database size and process-tree memory. Exercise two Deck occurrences of the
same Card, an unavailable topic, a damaged unused block, the failed first
visit to that block, coherent resealing of wrong original content and replacement
of an opened file. Use the result to decide whether to introduce a versioned
lazy workspace reader as a new default.
