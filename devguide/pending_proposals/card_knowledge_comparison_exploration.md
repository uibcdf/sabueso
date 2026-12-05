---
summary: Explicit typed comparison of captured protein knowledge and caller-supplied residue maps.
issue: uibcdf/sabueso#148
status: open
opened: 2026-11-09
verification: measured
area: [public-api, human-exploration, scientific-views]
blocked_by: []
---

# Captured knowledge comparison

This B6 increment implements LIVE `knowledge_differences` and the compact-agent
`comparative_context` mode `knowledge`. Both require an exact explicitly supplied
protein capture. They share one cached `card_knowledge_diff@2` result over inert
capture facades. No Card is reconstructed and no source, alignment or geometry
calculation is requested. MolSysMT remains the alignment/modeling owner.

## Native meaning and compatibility

`Card.compare_knowledge(..., comparison_rule="card_knowledge_diff@2")` explicitly
selects typed stored-representation comparison. The published/default
`card_knowledge_diff@1` is the current native default. Source inspection of tag
0.14.0 and synthetic controls show that @1
uses Python scalar equality and selects the first list identity candidate. Real
source prevalence and clean installed-release impact remain unverified. The concrete
defect report is [published in #193](https://github.com/uibcdf/sabueso/issues/193),
separate from #148's already published preceding saved-profile report.
[Sabueso Forgejo #127](https://git.uibcdf.org/MolI/sabueso/issues/127) carries the
default-adoption decision and the measured compatibility review below.

The new rule retains booleans, integers and floats distinctly, including nested
values. Quantity values retain their declared units; this is comparison of stored
representations, not a new physical-equivalence policy. Original fields, selected
and other field assertions, missing/misbound references, conflicts and both input
pins stay visible. List item-level source attribution is not reconstructed.

Each matched item keeps its original index and complete payload. Multiple items
sharing a comparison identity remain ambiguous; none is chosen by order. Free text
is not compared. Relationship object-reference sets keep full original records,
direction, channels, qualifiers, derivations and separately retained sources.
Knowledge-state groups keep every original row, including repeated area/source
scopes; unmatched fields never establish source-stated absence.

### Default compatibility review, 2026-12-05

The retained 0.17.0 TcTIM/HsTIM workspace reopened at the third Deck
occurrence with the original Card pins and stored `card_knowledge_diff@2`
result. The read ran with Card construction, current comparison and HTTP
acquisition disabled. Recomputing `@2` on those exact captured Cards changed
only the three producer version stamps in the rule and its two state inputs.
The saved reader returned the original stamps. Three genuine SDK243 readers
also passed for typed zero/false, ambiguous candidates and the supplied public
map. [Exact inputs and receipt](../evidence/knowledge_comparison_default_review_20261205.json)

Both rules returned the same comparison state for all 34 field paths and
the same object-reference partitions for all nine relationship predicates.
This held with the original unmapped inputs and with the existing explicit
four-pair test map. For `sequence.molecular_weight`, `@1` returned the two
scalars and `@2` stored each value with its dalton unit and one selected
source. For knowledge state, `@1` returned 23 differing area/source groups
with scalar states. `@2` returned those 23 and 37 additional groups because
it compares the complete retained rows. Callers must account for the
quantity objects and row lists when migrating their result readers.

The native API and the Python examples in the quickstart and journeys
currently rely on the implicit `@1` default. Proposed adoption would make
`@2` the default for new native comparisons, document the changed result
shape, and retain explicit `comparison_rule="card_knowledge_diff@1"` as the
compatibility route for callers that need the previous shape. The Explorer
readers resolve the rule carried by each saved result independently. The
maintainer decision on native adoption is open in [Sabueso #127](https://git.uibcdf.org/MolI/sabueso/issues/127).

## Caller maps

The native API accepts `{self_position: other_position}`. Portable exploration
options also accept `[[self_position, other_position], ...]` and canonicalize those
pairs without loss. Both endpoints must be positive integers, one-to-one and within
stated sequence lengths when available. Empty and omitted maps remain different.
The exact pairs and both input pins are recorded, not merely a pair count.

Positional comparison requires source-declared canonical sequence axes and complete
coverage of each annotation. Foreign/unstated axes, unsupported indexing, uncertain
boundaries, unplaced values and incomplete maps remain explicit. Large source
intervals are checked against map coverage before expansion. Mapping removes only
sequence coordinates for content comparison; structure context and other metadata
remain original. A supplied map does not validate biological correspondence or
entity identity. Sabueso never aligns or transfers positions implicitly.

## Shared human and agent projection

`protein_knowledge_comparison_exploration@1` and `protein_knowledge_projection@1`
retain separate field, predicate, knowledge-state and supplied-map row grains.
Human rows show both original values, comparison state and source support. Existing
typed column filters, stable ordering, exact item membership, bounded pages and
atomic value/support/meaning deferral apply to the new result. State keys derive
from exact native paths, never rendered labels; equal labels do not merge rows.

`open()` retains the complete native entry; `explain()` retains original support
and interpretation; `related()` reaches exact supplied captures and selected or
other field assertions. Incoming questions and actual back edges remain intact.
The original native result is shared rather than recomputed by each access route.

## Independent saving and receiving

Public human/source/compact saving uses logical `sabueso.card_exploration@35` and
shared @36. `knowledge_comparison_exploration_binding@1` freezes native @2,
`knowledge_state@5`, source declarations/item identities, typed selection, literal
catalogs and presentation/navigation. It checks original input/source/row bindings
without current comparison engines, Card reconstruction or acquisition.
`knowledge_comparison_access_origins@1` preserves actual runtime instances and
aliases, including equal focal values. Only generated rule constructors receive
producer labels; source-owned lookalikes stay literal. All earlier originals,
frozen resources and meanings remain fixed.

Retain all actual observed views and finite executed normalized requests, with
distinct human-only and machine-only scope. An observed new question menu has
its own frozen catalog even when no science was executed. Earlier formats never
gain that question. Unexecuted requests/topics remain `not_saved`. Older co-retained
protein/variant/sequence profiles use their owning predicates. A nonempty public
bioactivity crossing validates the exact incoming knowledge question/catalog
before applying the unchanged bioactivity meaning.

Current @35/@36 also admits an actual displayed sequence-source context through
its registered scientific ancestry, without requiring an observed new menu or
comparison. The [sequence display correction](../pending_bugs/sequence_context_display_saved.md)
keeps the original scientific parent predicate and separately binds the literal
filter/sort/presentation operation. Shared header admission retains one bounded
ancestry witness. Earlier format verifiers and original meanings stay fixed.

An actual current protein route catalog also selects @35/@36, with complete
frozen SDK243 descriptions and registered metadata/captured nature binding.
Explicit historical session formats retain their original receiver even when
literal menu values coincide. The [current target-menu correction](../pending_bugs/current_protein_catalog_saved.md)
preserves molecular source/back context without applying a pre-B6 destination
menu or executing the newly advertised topics.

The common [scientific request-retention correction](../pending_bugs/assembly_machine_request_retention.md)
also uses @35/@36 when an already executed supported request needs an owned
machine-view/access-origin witness. Existing profile preparation runs first and
keeps its established transport when it already covers the request. The fallback
does not rerun science; older structure/site/quaternary/assembly results retain
their frozen predicates, and explicit historical files keep their original scope.
Native empty status/reason remains part of the machine wrapper's original state.

Prepare implicit literal support for the saved root and its originating trail,
together with executed scientific rows; retain every other observed view without
recursively materializing its unexecuted literal support. Capabilities remain
explicit when an unretained closure is needed. Production byte defaults stay
fixed. Complete archived public graphs use an explicitly declared 2 GiB logical
test allowance, while ordinary public save/read controls use defaults. Coverage
states the exact retained inputs as `not_evaluated`, without claiming global
knowledge completeness or adding members to original wires.

The [saved receipt](../evidence/knowledge_comparison_saved_checkpoint_20261110.json)
owns selected source, copied and separate local installed diagnostic qualification,
exact scopes/resources and earlier red/stopped epochs. This does not supply a
full-suite/candidate/public/OS-matrix gate, broader historical scope or B6/B7
scientific, uncoached researcher/agent, workload or actual-consumer acceptance.
The B2 default-adoption decision is tracked in #127. B8 delivery remains deferred.

## Clean SDK243 original captured

The [genuine original receipt](../evidence/knowledge_comparison_live_original_20261110.json)
owns the 37 complete public/synthetic cases, unchanged clean producer, all actual
source/view/access graphs and finite human/compact operations. Four bounded batches
use one prepared input set; byte-preserving assembly and SDK-free complete checking
precede immutable packaging. Every case uses one shared native comparison during
observation, with acquisition, Card reconstruction and assertion creation blocked.
All 412 selected source cases and all 42 copied original cases outside checkout
pass on their recorded scope. Source-owned packaging/version lookalikes and equal
focal actual access instances stay distinct. Both installed routes include the
complete original module and capsule; their actual hosted/installed runs remain open.

Independent receiving now preserves those bytes/outcomes and actual catalog/access
instances through the separately versioned reader above. Complete original,
coherent alteration, finite-request, transport, copied and local diagnostic controls
retain their explicit scope; broader acceptance and candidate gates remain open.
