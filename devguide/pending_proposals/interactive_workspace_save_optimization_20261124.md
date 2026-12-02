---
summary: Ranked optimization plan for opening and saving original interactive workspaces.
issue: https://git.uibcdf.org/MolI/sabueso/issues/124
status: open
opened: 2026-11-24
verification: measured
area: [human-exploration, persistence, performance]
---

# Make original workspace opening and saving faster

The [November 25 save plan](interactive_workspace_save_plan_20261125.md)
prioritizes direct reuse of the retained Deck in the scoped @2 route,
with measured phase costs. The component and receiving measurements below
retain their original workloads and supply follow-up experiments.

The format-36 reader now checks the projected semantic header directly after
physical verification. The largest common cost is original verification.
Workspace admission now serializes each top-level Card or Deck component
once for the enclosing seal and the component address. The writer's
assembly and the inner native verifiers have their own performance scope.
An [indexed on-demand reading](interactive_workspace_lazy_loading_20261124.md)
is a separate architectural prototype for time to the first usable panel.
Deeper graph reuse and smaller storage warrant separate experiments.
[Measured analysis receipt](../evidence/interactive_workspace_save_analysis_20261124.json)

## Where the wait goes

Three offline backend journeys on `2027df3a` opened a public input, navigated,
saved the changed state and restored it in a fresh service. Initial and changed
panels and original file checksums were retained. The measurements are individual
observations with coarse inclusive timers. The last column opens captured JSONL,
then saves a workspace for the first time. The RSS samples cover the backend
journey, including coexistence of the old and newly admitted state and a fresh
service instance in the same process.

| Phase | Five-occurrence BTS | Researcher reading | Public mixed Deck first save |
| --- | ---: | ---: | ---: |
| Initial open | 36.97 s | 25.92 s | 0.92 s |
| Complete workspace admission on open | 34.03 s | 24.73 s | — |
| Transport decode on open | 0.72 s | 0.32 s | — |
| Save after navigation | 47.70 s | 43.45 s | 6.93 s |
| Prepare and compose | 7.70 s | 15.15 s | 2.97 s |
| Prepare active Card, within composition | — | 11.69 s | — |
| Prepare Deck, within composition | 1.37 s | 0.37 s | 2.39 s |
| Full admission before writing | 34.73 s | 25.88 s | 3.41 s |
| Compress and write | 2.57 s | 1.17 s | 0.17 s |
| Reopen the new save in a fresh service | 40.52 s | 27.07 s | 3.53 s |
| Peak sampled process-tree RSS across the journey | 984 MiB | 608 MiB | 192 MiB |

Admission takes 92–95% of initial workspace opening and 60–73% of the two
retained-workspace saves. The shared physical DAG is checked and expanded
before the format-35 predicates check the captured Cards, scientific objects,
retained views, requests, original values, units, support and navigation.
The workspace then binds complete Deck and application state, including its
back and query histories. Only then does a service return the admitted reading
panel. A workspace can have a compact first panel and thousands of retained
nodes. BTS has 4,135 native navigation nodes and 140,982 physical value records.
On its measured open, generic format-35 view verification takes 9.13 s,
shared-value verification and expansion takes 7.52 s and the logical header takes
3.09 s. These phases sit inside the admission total.

On the researcher save, the active Card alone takes 11.69 s to prepare,
including 7.22 s in packing. The Back action grows its retained graph from 647
to 653 nodes. In BTS the metadata action keeps the native Card packet exactly
the same. Its Deck application state changes, and the enclosing workflow still
verifies the entire Card. The mixed Deck control produces four distinct native
Card packets from an initial captured Deck. Give it a separate comparison
because it exercises first production of the native members.

The previous format-36 literal item reuse avoids 28–46% of the instrumented
cell predicate calls across these retained inputs. Measured elapsed improvement
was smaller and saving showed mixed results. Recent same-process reopening
addresses a different journey. The earlier Qt researcher observation reached
0.18 s using an eligible recent save. A cold reopen, an expired candidate and the
larger BTS file still follow full admission. Keep performance comparisons for
each route distinct. [Literal item receipt](../evidence/interactive_workspace_shared_literals_20261124.json)
[Recent reopen receipt](../evidence/interactive_workspace_index_reopen_20261124.json)

## 1. Remove generated projection hash work

After `unpack` has verified the physical format-36 member hashes, pool records,
reachability and byte budgets, `verify_header` projects the logical format-35
views down to the witnesses the header needs. The former path generated a seal
for that projection and serialized and hashed it again for the original
format-35 verifier. Genuine standalone format-35 inputs still use their
sealed verifier. The semantic predicates cover original producer and adapter
manifests, object identities, observed catalogs and the required view witnesses.

In three isolated rounds on each verified graph, the existing header path took
a median 3.32 s for BTS and 5.08 s for the researcher workspace. The generated
projection seal plus its serialization and digest recomputation accounted for
about 2.71 and 4.17 s, respectively. These are measured costs inside the existing
path and indicate the scale available to target. End-to-end savings require a
paired implementation comparison. [Header probe](../evidence/interactive_workspace_save_analysis_20261124.json)

The direct format-36 path keeps the existing bounded projection and calls
the same semantic predicates. It preserves the strict logical and physical
member sets, both formats' expected digests, exact witnesses, and complete
navigation and item replay. In a paired three-round comparison on the same
physical packets, the BTS header median moved from 3.26 to 0.55 s and the
active researcher packet from 2.63 to 0.47 s. The comparison measures the
header alone, after shared-value expansion.
[Implemented receiving path](../../sabueso/core/card_exploration_shared_values_v12.py)
[Product receipt](../evidence/interactive_workspace_scope_product_20261124.json)

## 2. Assemble the workspace from canonical component bytes

The measured baseline prepared native packets, serialized and
decoded each into detached JSON, and serialized those components again to derive
their workspace keys and account for bytes. It subsequently serialized the
envelope to seal it and to write it. Admission derives the workspace digest,
canonical size and nested component names separately. Preserve the exact digest
calculation on every external receiving path. Within one operation, multiple
checks can consume the same independently encoded canonical member bytes.

A three-pair diagnostic on normalized JSON packets retained duplicate-key
rejection and detached decoded copies. It encoded each component once and
assembled the exact original envelope and SHA-256 using those bytes. It targeted
the component attachment and outer assembly after native packets were prepared.

| Workload | Existing outer assembly median and range | Reused component bytes median and range |
| --- | ---: | ---: |
| BTS | 7.87 s, 7.60–7.89 s | 4.66 s, 4.59–4.68 s |
| Researcher | 3.43 s, 3.42–3.53 s | 2.05 s, 2.01–2.11 s |

The diagnostic preserves exact output bytes in its measured domain. Introduce
the smallest product slice around prepared retained Deck packets. Establish
ownership and normalized JSON at the point where bytes and detached data are
paired. The existing round trip can normalize mapping keys and tuple values.
For example, integer keys 2 and 11 sort differently once decoded as strings.
Keep the current normalization path for packets outside a proven invariant.
Reuse verified byte lengths and digests locally, keep the original limits and
run independent admission before syncing and publishing the destination. The
probe's 3.20 and 1.39 s reductions describe outer assembly only. Native packet
preparation, verification and compression still contribute to measured save
time. Verify peak process memory on the actual path since retained fragments
and an assembled envelope can coexist. [Exact-byte probe](../evidence/interactive_workspace_save_analysis_20261124.json)

The [composer follow-up](#assemble-the-normalized-workspace-once) uses the
normalized component bytes for the portable envelope and preserves independent
admission.

## 3. Reduce repeated native work where identity is exact

Compare the active Card and Deck member in the original researcher workspace.
Their 29,973 value records share 29,972 exact addresses. Their logical headers
differ only in `root_navigation_ref` and `root_view_ref`. Approximately 12.70 MB
of canonical pool entries occur in both physical dictionaries. After Back, the
new active Card still shares 29,365 original addresses and its views, object
registry, location registry, producer and origin manifest change. The Deck member
keeps its complete digest in both measured saves. These are two kinds of reuse
opportunity with different requirements. [Graph comparison](../evidence/interactive_workspace_save_analysis_20261124.json)

The [workspace envelope increment](interactive_workspace_reader_scope_20261124.md#reuse-component-bytes-at-first-import)
reuses each canonical component encoding during outer workspace admission.
The shared physical records and historical native views still run through
their independent receivers. The [native scalar-length increment](interactive_workspace_reader_scope_20261124.md#reuse-scalar-lengths-in-native-shared-value-decoding)
reduces repeated exact length work inside each packed component. The
[capture verification increment](interactive_workspace_reader_scope_20261124.md#reuse-verified-card-captures-across-native-components)
reuses completed checks for exact captures within an admission. Reuse
of complete physical records across components remains a separate experiment.

- **Within one admission.** Try reusing checked physical records and immutable
  semantic expectations for exact shared content. Prove membership and content
  with the receiving verifier before reusing any record. Account for every
  logical occurrence and verify each root, focal scope, capture order and
  navigation independently. Construct separate view sessions, access registries,
  cursor bindings, page state and query choices. A snapshot ID alone also omits
  some store order and derived quantity details. Use exact capture data, ordered
  input occurrences, adapter identity and independent binding where a proof
  depends on them.
- **In an active Card save.** Identify unchanged native view records with
  stable navigation IDs and their full dependencies. Prepare the changed nodes,
  update object/location and scientific manifests and pack the complete reachable
  closure. Measure continued use of the existing records and addresses separately
  from reusing packer work. A different parent trail, origin, quantity, input
  order or display request can require a fresh record even with the same visible
  title and values. Keep a full preparation path for unsupported transitions.
- **Across save operations.** Evaluate a verified native component receipt as a
  separate contract only if repeated admission remains dominant. The current
  publication contract restores the complete envelope independently. Any design
  reusing prior admission would need immutable private bytes, exact expected
  digest and verifier policy, original byte charges, bounded lifetime, independent
  application and root checks, and a fresh fallback. The BTS metadata change
  illustrates why a whole-envelope receipt alone has limited practical reach.

Profile after the first two changes and choose between scoped shared admission
and incremental active Card packing using the observed time. Treat a global
cache, sharing mutable restored views, or using shortened semantic keys as new
designs that would require distinct evidence and acceptance.

Separately profile the physical decoder on the one-graph BTS path. It checks
the pool member digest and envelope, then canonicalizes and checks each of the
140,982 records, measures their typed tokens, traverses the graph and expands
it. A local experiment can share canonical record bytes and UTF-8 lengths
between required checks or reuse validated scalar measurements with a bounded,
type-aware key. Verify the full physical records and charge repeated logical
references as before. Compare this step before introducing cross-workspace
state, especially if the BTS workload remains dominated by its single graph.

The chooser still uses a temporary file and reads the encoded input a second
time for standalone saved Cards and Decks. A separate decoded-admission path
could reuse the first strict parse and its transport receipt. Measure that case
with native saved files. The workspace chooser already uses one parse.

## Improve feedback during an expensive operation

Before background startup, `--reading` finished `load_reading` before the
service published its bootstrap address. Qt waited up to 60 s for that address.
A large valid file could miss the deadline before the user saw a window.
At the measured baseline, the HTTP handler held the application lock while its
worker finished admission or saving. Opening and saving latency, time to window
and the time until navigation responds are different product measurements.
[Startup](../../sabueso/explorer/__main__.py)
[Service](../../sabueso/explorer/_service.py)

Give open a bounded independent operation that stages the original, reports real
progress at decode, verification and adoption, and keeps the current reading
accessible while it validates. Adopt a complete result under the lock after
checking the reading, resolution and workspace revisions. The service currently
uses a single executor worker, so moving the lock alone still queues controls
behind the full read. Measure a separate bounded verification lane and keep the
control path responsive. Track cancellation and worker exit independently.
Keep the previous reading if the relevant revision changed during the job.
An explicit adoption action can handle a verified candidate that is still
useful after a reading change.

Handle save in a separate slice. The writer can register support views during
preparation, and the session's current fork only isolates some mutable state.
Capture a detached state for a specific revision before background preparation.
Only a published save marks its captured revision saved. Keep a newer revision
dirty, retain the previous saved file on failure and define the cancellation
boundary at atomic publication. Measure time to acknowledgement, time to first
response, total work and memory in actual Qt. These UI changes have their own
acceptance, independent of the two CPU reductions.

The [on-demand reader proposal](interactive_workspace_lazy_loading_20261124.md)
measures physical access to a subset of each original and defines the
semantic and interaction experiment. Pursue that prototype alongside the
current-format work. Fast startup and responsive controls also benefit the
legacy importer and full verification route.

### Verify a picker reading in the background

The Qt file picker stages one saved reading at a time under the existing
encoded and decoded limits. Its own worker decodes and verifies the portable
original while the previous reading and its reference remain usable. The
opening indicator shows the actual phase. With the opt-in cache, an admitted
original may also prepare faster reopening.

Cancel discards the pending replacement immediately. The worker finishes
its current phase and releases its slot at the next admission boundary.
A new explicit upload can replace a finished result that the host left
behind. The application adopts a result only after checking the saved
workspace, active reading, query and reference revisions. If one changed,
the user stays in the newer current reading and can select the file again.
The same portable verifier handles independent Card and Deck readings and
whole workspaces.

In the final Linux Qt run, the same public researcher workspace opened in
18.29 s. A topic change on the current Card committed in 0.45 s while
verification continued. Cancel was acknowledged in 0.09 s, and its worker
slot became available in 15.50 s. The test also exercised verified
replacement and exact Back while preserving both existing files.

This increment covers the **Open reading** picker. The
[checkpoint](../evidence/interactive_background_reading_open_20261126.json)
records actual Qt cancellation, navigation during verification, revision
refusal, ordinary adoption and portable-file preservation.

### Show Qt while the command-line reading opens

For a regular `--reading` launch, the service publishes the authenticated
loopback bootstrap and submits the initial path to the same single opening
worker as the file picker. Qt can show the opening phase and cancellation
while the worker reads and verifies the original. The worker checks the
encoded limit against the opened file descriptor and reads a bounded number
of bytes. The complete and prepared readers use the same verified adoption
operation as the picker.

On cancellation or a failed original, the open window can receive a
different file after the worker retires. Success restores the original
reading and trail.

The same public researcher original gave these individual Linux Qt/Xvfb
observations, measured from launch in seconds:

| Startup | Window ready | Verified reading visible |
| --- | ---: | ---: |
| Baseline `0554c000` | 21.36 | 21.45 |
| Background complete reader | 3.08 | 20.30 |
| Background reader with a prepared cache | 3.00 | 3.04 |

The complete and prepared paths match both original panel fingerprints,
including the return to the exact Card after Back. Cache preparation is
outside the warm timing. The cancellation and malformed-input controls
each keep the window available for opening another Card. [Startup receipt](../evidence/interactive_background_startup_20261126.json)

### Save the starting workspace while browsing

The toolbar's **Save workspace** detaches the current Card and Deck
navigation and the already-opened query history. The writer runs composition,
verification and the portable write on a separate worker. The live reading
remains navigable once capture finishes. A successful save records the
captured revision. Later navigation stays unsaved and still triggers the usual
close or replacement check. **Reopen workspace** uses the captured position.

The progress indicator offers cancellation until the verified temporary file
is ready for atomic publication. A cancelled or failed write preserves the
previous original and its receipt. The close or replacement dialog still
saves the position confirmed in the dialog and waits for its result. The
portable format and native admission criteria apply to both routes.

The same public researcher reading gave these individual Linux Qt/Xvfb
observations in seconds. Reopening immediately after the save used the
eligible verified result.

| Reader | Save to verification | Back during verification | Save to completion | Immediate reopen |
| --- | ---: | ---: | ---: | ---: |
| Complete | 15.66 | 0.48 | 34.70 | 0.65 |
| Prepared scope | 32.33 | 0.55 | 50.26 | 0.31 |

Both paths reopened the captured view, result and Deck occurrence. The
complete path acknowledged cancellation in 0.08 s and retired the worker
after 15.92 s. The previous file and receipt survived. The 290 offline cases
include paused publication, late cancellation, a failed file link and inert
query history. [Background save receipt](../evidence/interactive_background_workspace_save_20261126.json)

### Save a prepared scope from its original position

Instrument the toolbar writer on the same public researcher original. Start
timing at capture after opening the active activity view. Before the change,
a fresh prepared-cache lookup took 0.03 s. Completing the portable original
for the composer took 16.44 s, including its first full verification. The
composer then spent 13.50 s assembling the new payload before a second full
verification. The probe for the retained Sources representation had also
decoded the input before falling back.

| Reader and writer | Complete recovery for composition | Composition excluding recovery | Final portable admission | Total save |
| --- | ---: | ---: | ---: | ---: |
| Complete reader, baseline | — | 13.25 s | 15.92 s | 32.03 s |
| Prepared scope, baseline | 16.44 s | 13.50 s | 16.00 s | 48.88 s |
| Prepared scope, exact original payload | — | — | 15.74 s | 18.50 s |

The toolbar takes the existing payload when the captured scoped reading has an
empty navigation journal, a held cache lease and an admitted original digest.
The normal complete reader verifies the workspace and all native components,
then checks that the admitted position matches the capture before publication.
The writer preserves the decoded bytes and uses the requested output codec.
The measured gzip input and output also have identical encoded hashes. The
ordinary composer still handles a journaled position or an opened query history.

The paired Linux Qt/Xvfb observations on that same prepared reading went
from 50.26 s to 20.29 s for the save and from 32.33 s to 1.43 s to reach
verification. Back still committed during verification in 0.42 s, leaving
the later position unsaved. Reopening recovered the exact captured view,
result and Deck occurrence. These are individual trials on one workload.

[Phase and receiving receipt](../evidence/interactive_scoped_save_preparation_20261126.json)

### Save a return within the original Card trail

On the public researcher original, Back from the activity result to the
Card overview used the exact original Deck packet. The ordinary composer
rebuilt the Card packet and ran two complete admissions. The target was
already an address in the original Card application trail.

The toolbar can now keep both native packet maps when a prepared workspace
@1 contains a Card trail and its journal only returns to earlier points in
that same trail. It verifies the original seal before shortening the trail,
then independently admits the newly sealed candidate and checks the exact
captured position and native save closure. The writer includes the original
native packets and the shorter application trail. A return that leaves the
Card and actions outside this bounded route use the ordinary composer.

| Prepared reader after Back | Backend save | Complete admissions |
| --- | ---: | ---: |
| Original composer | 49.05 s | 2 |
| Reuse the original components | 21.30 s | 1 |

The Linux Qt/Xvfb save completed in 23.22 s. A second Back committed in
0.29 s during verification and left the newer position unsaved. Reopening
returned to the saved Card overview and exact Deck occurrence. The Qt output
matched the backend candidate. These are individual observations on the same
workload.

[Back-save receipt](../evidence/interactive_scoped_back_save_20261126.json)

### Save a different page of the same Card

A prepared workspace @1 can replay a list or text page alongside Back and
breadcrumb actions within the same original Card trail. Paging changes the
active application's offset. Back selects the original entry with its own
offsets. The writer authenticates the whole original seal before projecting
the updated context, keeps the Card and Deck packets, then completely admits
the candidate. Native page bounds, support closure and the exact captured
point are checked before publication.

The public control constructs a Deck with two occurrences of the frozen
TcTIM Card `schema_0.3.0__P52270.json`. It opens the second occurrence and
saves the second page of 72 source assertions. The original composer reused
the Deck packet and rebuilt the Card packet. The candidate reuses both and
cuts complete admissions from two to one. Backend save drops from 15.44 s
to 6.73 s in the individual observations. Synthetic controls cover Unicode
text, list paging followed by Back, and refusal of an out-of-range offset.

The corresponding Linux Qt/Xvfb observations went from 19.26 s to 7.94 s.
Back committed in 0.44 s during the candidate's verification and left the
newer position unsaved. Reopening restored all 32 rows of the saved second
page in order and the exact Deck occurrence. The candidate Qt and backend
outputs have the same portable payload.

[Card page receipt](../evidence/interactive_scoped_page_save_20261126.json)

### Save an opened source assertion

Open the first assertion on the second Sources page of the public TcTIM
Deck, then save at the detail. The first control can display the assertion
in both readers and reports that its explanation and link closure is missing.
The saveable control uses the same frozen Card and visits that assertion once
before making its original workspace. Its second occurrence and ordered
source page are identical to those in the first control.

The saveable path needs a new Card packet for the new active view and return
point. The Deck packet is identical. The toolbar composes the Card through
the ordinary writer and reuses the independently admitted Deck only inside
the same save. This path requires an independent active Card packet in a
prepared workspace @1 and a journal confined to paging the original list and
opening one literal detail. Candidate admission checks the full new seal,
the exact Deck component address, logical cost and Card-to-Deck binding. It
fully admits the new Card packet. A fresh reader verifies the whole output.

| Public TcTIM source detail | Before | After |
| --- | ---: | ---: |
| Backend save | 16.66 s | 14.01 s |
| Linux Qt/Xvfb save | 18.84 s | 14.65 s |
| Native Deck admissions per save | 2 | 1 |
| Active native Card admissions per save | 2 | 2 |

The fresh result matches the literal assertion and its resolved typed
locations. Compare native content after resolving newly allocated lookup
identifiers and accounting for the archived Qt baseline's producer version
label. In Qt, Back returned to the original 32-row page at offset 40 during
verification in 0.34 s and the saved file reopened at the exact assertion in
occurrence 1. The measurements are individual observations.
[Source detail receipt](../evidence/interactive_scoped_source_detail_save_20261126.json)

### Save after returning from a source assertion

From Sources in a prepared workspace @1 with an independently attached Card,
open an assertion and return to its list. The portable save retains the
visited detail in the Card graph, including when a page change precedes the
visit. The normal writer still builds and verifies the new Card packet. It
reuses the original Deck's admission for that save after checking the output
seal, Deck address, logical cost and Card-to-Deck binding.

On the five-entry public Deck at the second HsTIM occurrence, two paired
backend runs on Linux/Python 3.14 gave medians of 44.32 s on the ordinary
path and 37.56 s with Deck reuse, including cache preparation after writing.
Native Deck admissions fell from two to one. Both paths admitted the active
Card twice. Fresh readers recovered offset 40, the assertion and its
resolved locations, and the exact Card and Deck return points. The four
outputs carry the same Deck address and logical byte charge.

An automated Linux Qt run from the editable checkout saved in 60.53 s with
the public 1TCD model active. The reading and viewport camera stayed in place.
A fresh complete Qt reader recovered the Sources page, assertion and Back
trail with the model absent. The Qt time is a single observation.

One instrumented backend save spent 28.23 s composing the workspace,
including 9.44 s admitting the original and 9.12 s preparing the Card.
It then spent 6.12 s verifying the candidate and 1.90 s writing gzip.
[Sources return receipt](../evidence/interactive_sources_return_save_20261129.json)

### Assemble the normalized workspace once

After the native Card and Deck packets cross the JSON normalization boundary,
the composer retains each canonical UTF-8 component once. It uses those bytes
for the address, decoded-byte accounting and the sealed workspace envelope.
For a saved query, it serializes any original components absent from that
composition using their canonical JSON. The complete receiver still checks
the envelope and native content before publication.

A scoped Sources save can inspect the original for a retained shortcut before
falling back to complete composition. The same decoded bundle now reaches the
complete receiver within that save, which validates it and replays the scoped
journal with the original occurrence and page offsets.

After returning from a Sources assertion at the second HsTIM entry of the
public five-occurrence Deck, two paired Linux/Python 3.14 backend runs gave
save medians of 38.10 s and 35.01 s. Envelope assembly fell from 1.20 s to
0.20 s and peak process RSS moved from 761 MiB to 711 MiB. The original was
decoded once per save. Native Card preparation still took about 9 s. Reopening
checked the canonical output, the original Deck address, the assertion's
typed locations and the exact Sources, Card and Deck return points.

The automated Linux Qt run saved in 45.70 s with public 1TCD active and kept
the viewport and camera. A fresh complete Qt reader recovered the same Back
trail with the model absent. The Qt time is a single observation.
[Workspace composition receipt](../evidence/interactive_workspace_composition_20261129.json)

### Reuse the native Card size before sealing

In the public HsTIM Sources return, the initial profile attributed 4.59 s to
native packing, 1.75 s to preparing views and 1.17 s to a separate size walk.
The format-36 packer already measures the original and the packed candidate.
The writer uses the chosen size and adds the exact seal overhead before
applying the existing decoded-byte limit. This also covers a format-35
fallback when the original is below the packing threshold or when sharing
saves too little. The logical-byte limit and independent admission still apply.

In two paired Linux/Python 3.14 backend runs, median Card preparation moved
from 8.51 s to 7.42 s. The separate size walk took 1.19 s in the baseline.
Median total save time was 33.22 s and 33.26 s in the same runs.

For the same fixed HsTIM graph, both writers produce the same 22,021,595
sealed bytes. Complete readers recover the same typed assertion locations,
Deck address and Back trail from the independently saved workspaces. An
installed local Linux wheel passed the 113-case codec module outside the
checkout. Automated Qt on that wheel saved with the public 1TCD camera
active and reopened the same reading in a fresh complete application.
[Native Card size receipt](../evidence/interactive_native_card_size_20261129.json)

### Shorten format-36 packing lookups

The writer uses compact typed keys for previously encoded physical records.
A literal string stays distinct from a reference to the same address.
Booleans and floats keep their type markers and floats retain signed zero.
Logical size measurement reads a cached scalar length once per lookup and
checks the same ceiling as each container grows.

Two fresh Linux/Python 3.14 processes compared alternating writer orders on
the fixed HsTIM Card captured inside each process. The eight measurements
gave median packing CPU times of 5.46 s and 5.12 s. Each comparison produced
identical sealed bytes and recovered the complete logical graph. The sealed
packet has 53,548 physical records, 22,021,595 physical bytes and a logical
charge of 30,312,687 bytes.

In the four complete backend saves, median packing CPU time moved from
4.97 s to 4.56 s. Total save medians were 35.59 s and 35.45 s. Independent
complete readers checked the assertion, typed locations and original Back
trail for all four files.

The local sdist, wheel and installation retain the exact source files and
seven `SOURCE.json` resources. The 114-case codec module passes from the
installed wheel outside the checkout. Automated Qt preserves the 1TCD
camera during saving and recovers the reading in a fresh complete process.
The first reopen reaches the harness's 15-second initial render limit.
The retry passes with a 45-second allowance and the same content checks.
[Format-36 packing receipt](../evidence/interactive_format36_packing_20261129.json)

### Save a retained ligand-site comparison

Open **Ligand-site comparisons** from the prepared overview of the public
TcTIM workspace and save its six-row result. The backend measurements start
after opening and navigating. Each group contains three runs on the same
Linux/Python 3.14 checkout and CPU affinity. Fresh complete reopening reads
each output and checks the result, ordered rows, Related, the original source,
Support and Back with source connections forbidden.

| Backend phase | Baseline median | Candidate median |
| --- | ---: | ---: |
| Save from the result | 8.68 s | 7.83 s |
| Native Card verification, two admissions | 5.00 s | 3.89 s |
| Historical site comparison within those admissions | 1.44 s | 0.43 s |
| Prepare the candidate Card | 2.14 s | 2.31 s |
| Rebuild expected site results | 0.13 s | 0.14 s |

Historical verification compares exact strings, booleans, nulls and matching
small integer types directly. Other cases keep canonical JSON comparison,
including integer/float distinctions, signed zero and non-finite rejection.
Historical rule and quantity predicates still run. The original and candidate
undergo complete admission. With deterministic lookup identifiers in a
separate control, both versions produce identical gzip bytes.

One candidate Qt run on Linux/Xvfb saved in 9.26 s, accepted Back to the
overview during verification in 0.46 s and reopened the saved result in
0.38 s. It kept the later navigation unsaved after publication. The measured
comparison is the backend sample; the Qt run checks the interaction.

The remaining cost is concentrated in the native Card predicates and candidate
preparation. The retained site view and the result of replay have the same
presentation identity and different explorer instances.
[Scientific save receipt](../evidence/interactive_scoped_scientific_save_20261126.json)

### Reuse an exact ligand-site node

From a verified prepared standalone Card, open the retained ligand-site
topic directly and save. The writer fully admits the original and finds
exactly one native match. It compares the serialized view, including the
original navigation references, request, typed locations and presentation,
under the same verified access and support registries. It keeps the Card
packet, seals the changed workspace application trail and checks its new
context and logical size. Ambiguous matching uses the ordinary writer.
That fallback replays the action on the reading already admitted by this save.

| Public TcTIM save | Original composition | Exact node binding |
| --- | ---: | ---: |
| Backend median, three runs per route | 8.04 s | 2.95 s |
| Full native Card admissions | 2 | 1 |

The final Linux Qt/Xvfb run completed save in 4.52 s and reopening in 0.40 s.
Back restored the overview during verification, and reopening restored the
saved site with its six rows.

The historical five-entry BTS archive returns `not_saved` for the retained
TcTIM occurrence's ligand-site topic. A separate public BTS researcher
archive does retain its activity context. Back from activity to the BTS
overview and reopening the same topic produces three native matches by
presentation. Two have a different original parent. A private experiment
selected the remaining exact node and reproduced the initial archive bytes.
Saving in that experiment took 23.75 s, compared with 37.37 s on the normal
route. These are single backend observations. The activity action currently
enters complete reading before a save starts. A production route would first
need an exact prepared activity continuation, including its Deck occurrence.
[Exact node receipt](../evidence/interactive_retained_site_binding_20261126.json)

### Open and save retained BTS activity

The prepared Deck trail now records the default activity continuation at
its retained overview. Reading verifies the action, the original point
and the exact Deck, Card and entry occurrence. The writer admits the original
components once, binds the new current record to a unique native node, and
checks the new application trail before publication. Direct topic opening
and Back within the active Card followed by activity use this path. Other
activity operations continue through ordinary reading and saving.

The measured input starts at the BTS overview. It is derived from the public
researcher archive by moving the application position one step back and
resealing the envelope. The original native packets are preserved.
Saving after opening activity produces a different application position
from that input and reproduces the starting researcher archive byte for
byte. A fresh complete reader checks the result, Related, Support and
the exact overview return with source connections disabled.

| Public BTS journey | Previous route | Prepared activity |
| --- | ---: | ---: |
| Backend topic selection, median of two runs | 18.74 s | 0.001 s |
| Backend save, median of two runs | 36.62 s | 21.39 s |
| Native Card and Deck composition during save | 1 each | 0 |

The backend timings start after prepared reopening. The complete save still
verifies the sealed original and both native components. Fresh complete
reopening takes about 19 s in the measured case.
One Linux Qt/Xvfb run opened activity in 0.13 s, saved in 23.55 s and
reopened the recent save in 0.49 s. Back reached the exact overview both
during the save and after reopening.
[BTS activity receipt](../evidence/interactive_retained_bts_activity_20261126.json)

### Save the retained BTS assay

The background writer can save the direct route from original activity
records to their retained context and assay. It admits the original workspace
and replays both actions. Each destination must resolve to its original native
node and exact parent in the admitted Card component. The new portable
workspace uses the same Card and Deck packets and independently checks the
new application trail, expected position, save closure and logical byte charge.
A route without that binding uses ordinary composition.

On the same public BTS input, one matched backend run per version put saving
at 66.93 s before the change and 29.50 s with the reused packets. The earlier
writer spent 26.32 s verifying the original and 26.78 s verifying the
recomposed candidate. The new writer admits the native components once, in
24.63 s. An independent complete reopen preserves the assay, its original
Deck occurrence and both Back steps. One automated Qt save takes 29.97 s
on the same original and produces the same portable bytes as the measured
backend save. A fresh complete Qt reopen takes 27.35 s. The 18 selected
offline cases pass in three separately bounded runs. [Receiving receipt](../evidence/interactive_prepared_assay_save_20261128.json)

### Save a query with an unchanged prepared return point

The background writer can carry the original Card and Deck packets and
application position into the first query's return history. It binds the
original bytes to the checked cache receipt, composes the newly acquired
Card and query report, and fully verifies the resulting workspace once.
Publication requires that the verified return position match the captured
point. A moved return position or a candidate outside the reuse budget uses
ordinary composition.

The two public receiving cases are a MONDO term and a PDB CCD component.
Both save the original packets and return from a freshly opened query report
to the same native link, repeated occurrence and filtered Deck. On the
same prepared inputs, one backend run per version measured 7.06 to 3.52 s
for MONDO and 8.99 to 4.40 s for PDB CCD. The automated Qt toolbar saves
took 5.38 s and 6.87 s with the prepared cache.
[Receiving receipt](../evidence/interactive_prepared_record_queries_20261129.json)

### Reuse verification for exact shared Card graphs

The attached Card and the Deck member in the public BTS activity file
share 29,972 of 29,973 physical records. The two fields that differ in
the logical header select their native roots. The five-entry BTS Deck has
one format-36 packet and no second eligible graph.

Within one workspace admission, retain a completed graph when exactly one
independent Card and a Deck are present. For an eligible Deck member,
verify its physical packet and logical limits before looking up the
canonical non-root tokens. An exact match receives a detached graph with
its own capture data, registries and namespace for new lookup addresses.
Check the member's own root, machine-root and required support closure.
The workspace still charges the complete logical bytes of both components.
A changed non-root token or a graph that cannot be copied uses independent
verification.

| Public BTS activity workload | Independent graphs | Reused verification |
| --- | ---: | ---: |
| Complete verification after decoding, median of two runs | 16.40 s | 12.95 s |
| Save at the changed position, one paired observation | 21.18 s | 17.91 s |
| Fresh reopening of that output, one paired observation | 20.72 s | 15.11 s |

Both writers reproduce identical original gzip bytes. Full reopening
preserves the occurrence, activity, Related, Support and Back. A Linux
Qt/Xvfb candidate opened an empty-cache workspace in 19.79 s, reopened
the prepared file through the picker in 0.61 s, saved in 20.70 s and
reopened the recent save in 0.45 s. These Qt values are one observed
interaction, including Back during verification. Removing one activity block
from an owned cache caused complete recovery in 16.01 s. The service replaced
the generation and reopened the same overview and activity in 0.03 s.
The five-entry Deck follows complete verification in about 22 s with the
same rendered data and logical charge.
[Shared graph receipt](../evidence/interactive_workspace_shared_graph_20261127.json)

### Measure typed comparison during saved-view verification

On the five-entry public BTS Deck, the profiling run attributes 7.22 s to
saved views, including 3.46 s in their generic state checks. The existing
literal proof set recorded 6,335 hits. Lifting its cap experimentally cost
about as much as the bounded verifier. The six historical bioactivity
evaluations offered one exact duplicate. A replay cache with detached
results also cost at least as much as the original replay.

A format-35 trial compared small typed lists and objects directly, keeping
canonical JSON comparison for floats, mixed types and deeper records.
Format 36 exercised the same path after its independent physical checks.
The verifier was tested in parent, trial, trial, parent order on the same
CPU affinity. Its timing starts after decoding.

| Public five-entry BTS Deck | Existing comparison | Typed trial |
| --- | ---: | ---: |
| Complete verification, median of two | 24.05 s | 23.79 s |
| Saved-view verification, median of two | 7.31 s | 7.22 s |
| Guarded backend open and preparation, one pair | 26.48 s | 26.42 s |
| Backend save at Sources offset 40, one pair | 36.88 s | 33.38 s |
| Independent complete reopen of the output, one pair | 28.63 s | 30.70 s |

The small verification difference is within the spread of the trials.
Keep the existing comparator. The three matched backend journeys saved
identical gzip bytes in each pair and preserved original panels and Back.
The large Deck checked the second TcTIM occurrence and its Sources page.
The smaller controls checked the retained BTS activity with Related and
Support, and the six retained TcTIM site rows. The trial and existing
reader also received the large Deck journey in Linux Qt. The preparation,
navigation and recovery findings are in the [prepared-reader checkpoint](interactive_workspace_reader_scope_20261124.md#operational-review-of-prepared-reading).

For another cold-opening experiment, measure repeated work in the shared
physical integrity and unpack phases. The five-entry Deck charges 260.20 MB
of logical data from a 19.59 MB gzip file. Measure which calculations can be
reused while still proving each physical address, typed value and logical
byte charge. The profiler attributes about 5 s to physical unpacking and
its integrity work, a larger target than the measured comparison gain.
[Timing and receiving receipt](../evidence/interactive_workspace_view_cost_20261127.json)

### Reuse canonical encoding and visit shared mapping keys once

The five-entry public BTS Deck has one format-36 Card with 140,982 physical
records and 611,327 collection entries. Its native packet charges
124,728,653 logical bytes. Four matched repeats per variant use the same
parsed packet and verify its exact digest and logical byte count each time.

| Native packet phase, median | Parent | One mapping pass | Mapping pass and reused encoder |
| --- | ---: | ---: | ---: |
| Physical integrity | 2.11 s | 2.14 s | 1.91 s |
| Logical checks and reconstruction | 2.16 s | 1.93 s | 1.90 s |
| Complete unpack | 4.27 s | 4.12 s | 3.81 s |

The mapping pass checks each key's type, strict ascending order and UTF-8
length together. Reference tokens still require exactly one key and a
known target. Dependency traversal still charges every occurrence and
checks the graph before reconstruction. The canonical JSON writer reuses
its configured standard-library encoder. Each call retains its own
encoding state and the same sorted, compact UTF-8 representation.

Two matched pairs of complete admissions reduce median verification
after decoding from 24.01 to 23.03 s. Native unpacking within that
measurement falls from 5.44 to 4.86 s. The workspace keeps the same
260,199,209 logical bytes and exact initial Deck, second TcTIM,
Sources and second-page panels.

| Backend Sources round trip, one paired run | Parent | Candidate |
| --- | ---: | ---: |
| Initial complete opening and preparation | 26.67 s | 23.79 s |
| Save at offset 40 in the second TcTIM occurrence | 32.60 s | 32.87 s |
| Independently reopen the saved file | 27.74 s | 28.31 s |

Both writers produce the same 19,590,956 gzip bytes. An independent
reader confirms the saved panel, its exact occurrence and Back to the
Card and Deck. This pair shows mixed timing for saving and reopening.
The retained BTS activity workspace also reproduces its previously
recorded bytes and keeps Related, Support and Back. Linux Qt exercises
the large Deck through its real picker, prepared reading, Sources,
toolbar save, reopening and normal close.

The next attribution target is repeated serialization across the
workspace envelope, Deck seal and native Card pool. Measure those
boundaries together so that reuse still proves each original address.
[Shared-packet receipt](../evidence/interactive_workspace_unpack_cost_20261127.json)

### Reuse canonical Deck bytes across workspace and Deck checks

The five-entry BTS workspace encloses a 64,561,969-byte canonical Deck.
The old complete reader serializes that Deck for its workspace address
and then serializes its unsealed body for the native Deck digest.
Across three isolated pairs, the combined cost falls from 2.56 to 1.48 s
when the two readers share the encoding. The native format-36 Card pool
also has a separate physical verification pass. It takes 1.75 s in the
isolated attribution.

For an enclosed Deck @1 with the exact member set, construct its sorted
canonical prefix, seal field and Card-bearing suffix once. The workspace
checksum and the sealed component address receive all three segments. The
native Deck digest receives the prefix and suffix and is checked against
the original declaration. The reader carries only the calculated digest
and sealed length, bound to the same decoded Deck during this admission.
Standalone Deck files compute their own seal. Each native Card runs its
own receiving checks, and the sealed Deck and native components still
contribute their original logical charges.

In two matched pairs on the large Deck, median verification after transport
decoding falls from about 21.63 to 20.34 s. Both readers charge 260,199,209
logical bytes and yield the exact opening panel, second TcTIM occurrence and
its Sources page at offset 40. Synthetic cases coherently reseal each outer
layer around changed input and verify rejection by the corresponding
workspace, address, Deck or Card check. An exact logical budget accepts
and a one-byte smaller budget rejects.

| Public BTS backend round trip, one matched pair | Parent | Candidate |
| --- | ---: | ---: |
| Initial complete opening and preparation | 24.11 s | 22.26 s |
| Save the second TcTIM Sources page | 31.15 s | 30.75 s |
| Independent complete reopen of that save | 26.47 s | 25.13 s |

The paired saves reproduce the same 19,590,956 gzip bytes and recover the
exact Sources page and its two Back steps. Linux Qt checks the same
original through the real picker, prepared reopening, source inspection,
save and normal close. The separate BTS activity control reproduces its
established bytes and confirms Related, Support and Back.
[Layered wire receipt](../evidence/interactive_workspace_layered_wire_20261127.json)

### Share enclosed Card record bytes across the three verification layers

The isolated prototype shares native Card record encodings with the
enclosing Deck and workspace hashes. It reproduces their canonical
lengths and addresses, each record address and each native seal. In three
pairs after decoding, median encoding and integrity work falls from
3.49 to 2.44 s on the five-entry public BTS Deck and from 1.46 to 1.07 s
on the public retained activity workspace.

The complete workspace reader now encodes each eligible format-36
packet once. It checks each physical record address and feeds the same
sealed bytes into the enclosing hashes. Only the calculated native
digests follow that exact decoded Card to the native reader. That reader
checks its expected digest, declared field and packet seals, logical
expansion and component limits before reconstructing the graph. An
unusable encoding takes the independent native verification route and
preserves the earlier workspace and Deck error ordering. Standalone
Card and Deck reads compute their own seals.

| Public original, two matched pairs | Parent verification | Candidate verification | Exact logical workspace bytes |
| --- | ---: | ---: | ---: |
| Five-entry BTS Deck | 20.77 s | 19.76 s | 260,199,209 |
| Retained BTS activity | 12.12 s | 11.93 s | 210,602,345 |

These medians start after transport decoding. Both trials retain the
same rendered panels, positions and logical charges. Native checks
reject a changed record address, a changed field seal, a changed packet
seal and a proof bound to another decoded object. The large source-page
and retained activity journeys keep their original portable bytes.
Resume with the [researcher and receiving checkpoint](../CHECKPOINT.md#resume-after-the-2026-11-29-checkpoint).
[Native wire receipt](../evidence/interactive_workspace_native_wire_20261128.json)

## Increase format capacity after the measured changes

The original BTS envelope is 61.57 MiB decoded against a 64 MiB limit. Decoded
envelope size, independently counted logical work and peak memory are separate
bounds. The earlier reversible reference experiment reduced the same shape from
64.56 to 41.02 MB decoded and from 19.59 to 11.07 MB gzipped. That establishes
size potential. There is a separate receiving problem for index/address
binding, typed tokens, array order, duplicate members, cycles, unreachable
records, logical budgets and support/navigation checks. Develop a versioned
representation with backward readers, then measure cold validation as well as
stored size. Workspace pooling across Card roles is also worth exploring when
the exact-overlap case recurs. [Reference size experiment](interactive_workspace_cost_0160.md#implement-the-record-index-and-recent-save-reopening)

Compression alone could save at most the measured write phase of 1.17–2.57 s
for these two saves. Measure codec changes only against the actual size,
compatibility and memory goals. Additional workers or a Rust helper are later
experiments for a residual, isolated, parallelizable operation with exact same
bytes and predicates. The current evidence puts more useful work inside the
Python verification and composition paths.

## Qualification sequence

1. Establish a fair paired baseline in the same environment and with matching
   producer metadata. Editable metadata can differ inside and outside this
   checkout. Retain exact input checksums, stable measurement actions and
   equivalent navigation evidence. Alternate baseline and candidate on the same
   affinity, collect several pairs and report median and spread. Measure time and
   process-tree RSS during both active and detached reading lifetimes.
2. Qualify the header split independently, then qualify the outer writer.
   Exercise both original format-35 and shared format-36, standalone Card and
   Deck receiving, the first live Deck save, the changed researcher save and the
   near-ceiling BTS case. Keep plain, gzip and zstd where the original entry
   points support them. Cover coherent resealing of changed manifest/view/value
   state, invalid expected digests, duplicate keys, quantity and numeric types,
   budget refusals and the previous destination on failed publication.
3. Verify the interaction separately in a fresh Linux Qt session. Compare
   launch with an original reading, chooser open, save after navigation,
   immediate recent reopen and fresh reopen. Include exact occurrence, page,
   Back, source and query return. Add native-platform receiving when selecting
   a later artifact. Complete broader workload and human observations before
   changing the status of S6.2.

The current-format sequence starts with the header split and the retained-Deck
writer experiment. The on-demand prototype adds a separate decision about
which work belongs in the first usable reading and which belongs in navigation.
Advance each independently when the original-integrity controls and paired
measurements pass. Keep the internal 0.16.0 tag as the inspected baseline.
