# Explore a Card

**Development API:** this page describes the development checkout, after 0.14.0.
The released 0.14.0 package does not provide `card.explore()` yet. The development
explorer offers protein, molecule and disease inspection, source knowledge
coverage and the scientific routes described below. Each question uses retained
input context; a topic's availability does not establish complete source coverage.

For a complete executable example using frozen public inputs, see
{download}`the three-Card walkthrough <../../../examples/user_journeys/card_exploration.py>`.
From the repository root, run its `produce --output <empty-directory> --fixtures
temp_data` command, then `read --output <same-directory>` in a separate process.
It covers TcTIM, benznidazole and a MONDO term, with source tracing, empty-filter
recovery and saved reading. No network access is needed.

Start with a Card you have already resolved or loaded:

```python
explorer = card.explore()
explorer.overview()
```

In a notebook the last expression displays a concise preview; in a terminal use
`print(explorer.overview())`. The opening shows the recorded name when available,
the Card's nature, retained record counts and any stored conflict notice. A protein
opening adds its retained organism, accession, sequence length, function/catalytic
annotations and source attribution, followed by routes into the knowledge. Counts
say how much is retained, not how completely the sources cover your system.
Molecules start with retained chemical identity and representations; diseases start
with ontology definition and scoped terminology. Neither opening calculates new
chemistry or interprets a term as a diagnosis.

For supported protein, molecule and disease overviews, `orientation` gives the
same curated opening fields with exact routes to their original values and
declared sources:

```python
opening = explorer.overview()
orientation = opening.orientation
for field in orientation["fields"]:
    print(field["label"], field["state"], field["value"])
    if field["value_location"] is not None:
        print(explorer.inspect(locator=field["value_location"]).native_payload)
    for source in field["support"]["sources"]:
        if source["location"] is not None:
            print(explorer.inspect(locator=source["location"]).native_payload)
```

The opening includes original source versions when retained. Null, empty, missing
and unrecognized fields or support declarations stay distinct; `False` and zero
remain values. Conflicts and alternatives have their own original quality routes.
The preview defers attribution for long support declarations rather than treating
an unchecked prefix as valid. `orientation` explicitly reads the complete curated
set and returns detached values; this is not a completeness score or independent
validation of source claims. It performs no science or acquisition and reads the
original capture in a saved overview too. Other views and unknown natures return
`None`; all retained content remains reachable through ordinary inspection.

The explorer captures the Card once. Later changes to `card` do not change this
exploration. It works locally: opening, searching and reading support do not
refresh sources. `mode="live"` describes an active local exploration context,
not live source freshness.

## Discover and open content

```python
topics = explorer.topics()
topics
```

Shared topics are **Explore all content**, **Source statements** and
**Knowledge coverage** and **Stored quality records**. Protein Cards also offer
**Protein function**, **Experimental structures**, **Sequence and annotations**,
**Predicted models**, **Sites and contact statements** and **Ligand instances in structures**; molecules offer **Chemical
identity** and **Physicochemical properties**; diseases offer **Disease definition**,
**Disease classification** and **Identity terminology**.
Only available routes appear. Open a topic
from its displayed index, or use its public key:

```python
content = explorer.view("content")
choice = content.filter("label", equals="Knowledge")
knowledge = choice.items()[0].open()
knowledge
```

`Knowledge` is a root label, so you do not need to know the Card's internal paths.
Inspect the displayed labels, then open an item by its current index. `items()`
contains every selected item, including those beyond the ten-item preview:

```python
for item in knowledge.items():
    print(item.label)

assert knowledge.back() is choice
```

Every item binds its original identity and location; its display position is not
an entity identity. `item.back()` returns its selected view, and `item.open().back()`
returns that same view. At the root, `back()` stays at the root.

## Inspect support and conflicts

Open source statements directly:

```python
sources = explorer.view("sources")
if len(sources.items()):
    statement = sources.items()[0]
    statement.open()  # complete original record
    statement.explain()  # original support context
```

For a selected knowledge field, `item.explain()` exposes its retained source
references, selection metadata and stored conflicts when present. A referenced
statement that was not retained is explicitly marked `not_retained`. A relation's
support remains relationship-level support; it is not invented individual lineage
for every qualifier. All original fields remain reachable with `open()` or
`native_payload`, including information absent from the concise columns.

“Original” refers to the values and source records in this captured Card or saved
reading. A source's version and retrieval date describe that retained record;
a statement ID alone does not identify the observation used by an earlier mapping
invocation. Keep the original Card pin when comparing states. Refresh builds a
new Card; combining incompatible records under the same statement ID raises an
error rather than discarding their metadata. Review incompatible observations
in separate Card snapshots.

Identical Europe PMC annotations can retain several actual request/date pairs in
their complete source record; the root request/date is a representative pair.
Read that complete record when reviewing individual acquisition dates.

A conflicting value stays visible alongside its original conflict details.
Stored zero, false, empty text and null remain distinct. A null value by itself
does not mean a source stated that information was absent. The coverage topic
uses the existing knowledge-state classifier for supported natures, as described
below. `explorer.view("quality")` opens the original quality/enrichment records.
Generic unrecognized natures retain literal coverage/quality inspection.

## Search, select and read complete values

```python
matches = explorer.search("triosephosphate")
matches.table()

alphabetical = content.sort("label")
selected = content.filter("label", equals="Knowledge")
```

Search matches literal keys and scalar values with Unicode casefold. It retains
all hits and their original locations; it is not a semantic search. For literal content, display filtering and sorting support `label` and `kind`.
The structural panel below adds its declared scientific columns. They never
change scientific classes, source admission or the underlying result.

Previews abbreviate long values and show at most ten items, with the omitted
count. Complete values are explicit:

```python
complete_rows = selected.rows()  # structured rows, including typed cells
complete_node = (
    selected.native_payload
)  # original result node, before display filtering
```

`rows()` may return substantial data; its cells preserve values, state, reason
and support. Declared quantities are PyUnitWizard quantities, with original units
retained. The original payload keeps the Card's sealed `{value, unit}` encoding.
Unknown extension values remain literal and inspectable. For a convenient known
section field, use `explorer.inspect("names.canonical_name")`; keys that themselves
contain dots are reached through items or exact typed locations.

## Ask about protein function

For a protein, discover the available questions before choosing one:

```python
questions = explorer.questions()
questions
function = explorer.answer("function")
function
```

This opens the same retained fields as `explorer.view("function")`. The panel
separates function description, catalytic activity, pathways and identity context.
Its value cells contain the actual field values; `item.open()` keeps the complete
original field node. It never infers a function from the protein name.

In the public frozen TcTIM Card, the reaction and EC 5.3.1.1 are retained from
UniProt, while a textual function description is not retained. Those are different
facts. Review the actual supporting statement and return to your selected answer:

```python
catalytic = function.filter("label", equals="Catalytic activity")
if len(catalytic.items()):
    annotation = catalytic.items()[0]
    support = annotation.explain()
    support  # readable original source records
    if len(support.items()):
        source_record = support.items()[0].open()
        source_record.native_payload  # original asserted value, version and retrieval
        assert source_record.back() is support
    assert support.back() is catalytic
    assert catalytic.back() is function
```

Missing original records remain explicit in `support.native_payload`; stored
conflicts, selection rules and alternatives remain there too. No source record is
invented for a field without attribution. `function.native_payload["field_gaps"]`
distinguishes absent supported fields from unrecognized retained shapes. The
latter stay reachable with `inspect()`. Field inspection does not classify source
coverage or establish biological absence.

## Read a protein sequence and its source annotations

```python
sequence = explorer.answer("sequence_annotations")
sequence.table()
primary = sequence.filter("label", equals="Primary sequence")
if len(primary.items()):
    complete_sequence = primary.items()[0].cells["value"].value
sequence_mass = sequence.filter("label", equals="Sequence molecular weight")
if len(sequence_mass.items()):
    original_mass = sequence_mass.items()[0].cells["value"].value  # retains its unit
```

Each row is an original sequence or positional-annotation field. Annotation
previews show the source's axis, indexing and endpoint modifiers. A different or
missing axis is not silently mapped to this protein. The full field and its
original source records remain inspectable:

```python
active_fields = sequence.filter("label", equals="Active sites")
if len(active_fields.items()):
    active_field = active_fields.items()[0]
    annotation_rows = active_field.open().filter("label", equals="Annotations")
    if len(annotation_rows.items()):
        annotations = annotation_rows.items()[0].open()
        annotations
        if len(annotations.items()):
            original_annotation = annotations.items()[0].open()
            original_annotation.native_payload
    field_sources = active_field.explain()
    field_sources
    assert field_sources.back() is active_fields
```

Support here belongs to the complete selected annotation field; it does not
invent per-annotation source membership. Stored fragments, unknown location
modifiers, alternative source statements and conflicts remain available. No
alignment, residue correspondence or source query is performed.

## Read retained natural variants and mutagenesis (development)

```python
changes = explorer.answer("sequence_changes")
changes.table()
if changes.items():
    annotation = changes.items()[0]
    original = annotation.open()
    support = annotation.explain()
    destinations = annotation.related()
```

Each row is one retained natural-variant or experimental-mutagenesis annotation.
Positions, numbering modifiers, original residues, substitution alternatives and
explicit missing/deletion flags retain their source values. Unknown flags remain
unknown. Multiple source statements can support one Card occurrence without
establishing a unique correspondence. A structural destination requires the
original annotation's explicit reference and admissible region; following it asks
a separate question. These rows do not predict the effect of a substitution or
join a protein annotation to a genomic variant by position alone.

Agents use the same retained rows and exact typed filters:

```python
selection = explorer.access.select(
    "sequence_changes",
    fields=["start", "original", "alternatives", "missing", "support_state"],
)
page = selection.page(max_bytes=16000)
```

Integer positions, boolean flags, nulls and ordered alternative lists remain
distinct. Human panels and machine requests are retained separately. Save after
opening the destinations and executing the exact requests you need:

```python
from sabueso import read_exploration

changes.save("sequence_changes.json.gz", compression="gzip")
saved_changes = read_exploration("sequence_changes.json.gz")
saved_changes.table()
```

The saved reader preserves original values, source support, questions and back
routes with its frozen interpretation. Unvisited structural questions and
unexecuted agent requests remain `not_saved`; reading does not acquire sources or
calculate a replacement answer. Saving only a machine request does not invent
an observed human panel, and saving only a human panel does not invent an agent
request.

## Explore related proteins and biological associations (development)

```python
explorer = protein_card.explore(related_cards=[other_protein_card])
related = explorer.answer("related_proteins")
associations = explorer.answer("protein_associations")
related.table()
associations.table()
```

Relationship rows preserve the recorded subject, predicate and object, source
channel, qualifiers, conflicts and derivations. Orthology, cluster membership,
disease association, pathway participation, physical interaction and functional
association keep their different meanings. A supplied Card is a comparison input;
its presence does not assert a relationship. `open()`, `explain()` and `related()`
retain complete original records and source/input navigation. Missing destinations
and multiple supplied revisions remain explicit.

```python
comparison = explorer.answer(
    "sequence_differences",
    options={"other_ref": explorer.context["inputs"][1]},
)
original_comparison = comparison.items()[0].open().native_payload
selection = explorer.access.select(
    "associations",
    fields=["predicate", "subject_ref", "object_ref", "channel", "support_state"],
    where={"predicate": "interacts_with"},
)
page = selection.page(max_bytes=16000)
```

The sequence question compares equal integer positions only when both stated
sequences have equal length. It establishes no alignment, residue correspondence
or entity identity. Different lengths, unstated sequences and malformed inputs
remain unavailable. Source-reference binding is shown separately from scientific
or provider-mapping validation; association does not imply causality.

These context sessions can be saved and read independently of current source
clients or scientific calculations:

```python
related.save("protein-context.json.gz", compression="gzip")
saved_context = sabueso.read_exploration("protein-context.json.gz")
saved_context.table()
```

Saved navigation retains observed questions, source routes, actual back context
and the finite compact requests already executed. Unvisited scientific questions
and unexecuted selections remain `not_saved`. Human-only and agent-only histories
keep their original scope. Existing captured display text remains literal, including
an old producer notice; inspect the current `capabilities["save"]` for availability.

## Compare supplied protein knowledge (development)

Ask what two explicitly supplied captures state alike or differently:

```python
explorer = protein_card.explore(related_cards=[other_protein_card])
comparison = explorer.answer(
    "knowledge_differences",
    options={"other_ref": explorer.context["inputs"][1]},
)
comparison.table()
changes = comparison.filter("state", equals="differs")
```

The table preserves both original values, including their types and units. It
compares stored representations; it does not infer physical equivalence or read
free-text meaning. Multiple annotation candidates, conflicts and unplaced values
remain explicit. Open a row for the complete native entry, explain it for source
bindings, or follow its related links to either original capture and its sources.

Without a residue map, positional annotations remain `not_compared`. Supply an
explicit one-to-one `residue_map` in the question options as a mapping or portable
`[[self_position, other_position], ...]` pairs. The exact supplied pairs are retained;
foreign sequence axes, uncertain boundaries and incompletely mapped annotations
are not silently transferred. Alignment and scientific map validation remain
outside Sabueso.

Compact agents select the same cached result:

```python
selection = explorer.access.select(
    "comparative_context",
    options={"mode": "knowledge", "other_ref": explorer.context["inputs"][1]},
    fields=["label", "kind", "state", "support_state"],
    where={"state": "differs"},
)
page = selection.page(max_bytes=16000)
```

This mode explicitly uses `card_knowledge_diff@2`; the default native
`Card.compare_knowledge` still uses @1. Save the executed comparison and its
original source context for independent reading:

```python
from sabueso import read_exploration

comparison.save("knowledge-comparison.json.gz", compression="gzip")
saved = read_exploration("knowledge-comparison.json.gz")
saved.table()
```

The saved file retains typed values, units, exact supplied map pairs, original
source bindings and observed navigation. Unexecuted scientific questions and
compact requests remain `not_saved`. A saved question menu retains its original
catalog without executing its questions. Earlier saved formats keep their own
meaning and do not acquire this comparison implicitly.

## Explore individual annotations in structures

```python
regions = explorer.view("annotated_regions")
regions.table()
active = regions.filter("feature_type", equals="active_site")
if len(active.items()):
    annotation = active.items()[0]
    annotation.open()  # complete original annotation
    annotation.explain()  # this annotation's actual supporting statements
    links = annotation.related()
    structures = links.filter("role", equals="question").items()[0].open()
    structures
```

Each row retains its original axis and bounds, including uncertain or unplaced
annotations. Related links open the original annotation, identity, sequence and
length inputs. A ready question uses the declared positions in the existing
structural inventory; disulfide bonds select their endpoints. Sequence coverage
does not establish coordinate completeness, and no structure is recommended.

Older Cards may retain a position without its native UniProt scope. The question
then explains that missing prerequisite instead of treating the position as a
verified canonical mapping. Foreign axes, uncertain bounds, conflicting revisions
and unsupported compound locations remain explicit. Original source statements
remain separate when their molecule labels, citations or other native context
differ, even if the displayed annotation values match. Inspect the original source
record for those distinctions. A molecule label alone does not identify an isoform
or map its positions onto another sequence. No browsing operation queries
sources or refreshes a Card. A separate refresh can record a new source basis.

The separate `card.ligand_sites()` overlap reader still needs correction for
unplaced/noncanonical annotation axes ([#163](https://github.com/uibcdf/sabueso/issues/163)).
Its overlap class alone cannot establish a compatible sequence scope. The explicit
annotation-to-structure question above refuses those unsupported axes.

Save a followed structural view with `structures.save(path)` to retain the
annotation-to-question-to-result path. Reading it later does not rerun science;
a question whose result was not materialized stays `not_saved`. Use `back()` to
return through the original question and annotation selection.

## Read regional coordinate coverage by chain

For the public TcTIM example, ask about its explicitly identified canonical
positions, then open one structure:

```python
regional = explorer.answer(
    "region_coverage",
    options={"sequence_ref": "uniprot:P52270", "region": [96, 168]},
)
selected = regional.filter("structure_ref", equals="pdb:1SUX")
if len(selected.items()) == 1:
    structure = selected.items()[0]
    detail = structure.open()
    detail  # readable coordinate scope and per-chain gaps
    original_region = detail.regional_reading
    for chain in original_region["chains"]:
        print(chain["chain"], chain["missing_count"])
    assert detail.back() is selected
```

Use your Card's actual canonical accession and positions for another protein.
Contiguous requests display as compact intervals. The regional table separates
**Declared ranges**, read from the original relationship, from **Requested region**,
which describes the retained coordinate result. A source-declared span can remain
readable while coordinate completeness is unknown. Original spans and alternatives
remain available through source inspection; long previews explicitly report their
total and omissions.

`filter()` selects matching retained cells even when the scientific result is
`not_computed`. It keeps that status and reason: selecting a declaration does not
validate its coordinates. Zero displayed matches leave the complete underlying
result and its uncertainty intact; equal labels can still yield multiple distinct
declarations. An unavailable view without retained rows refuses the filter
explicitly. Use `back()` to return to the preceding selection.

Saving a filter under this new policy records an explicit format boundary.
Original files keep their recorded selection, including older no-op behavior;
reading never guesses the original caller's unrecorded intent. A new filter on
reopened data is a separate operation. Native values and compact agent frames
remain unchanged.

When a structural question comes from a model, its original sequence/reference
limitations remain visible after filtering, sorting or switching between summary
and table. The same limitations apply when opening a structure from that answer.
The retained-filter explanation stays visible through display changes; an empty
selection still does not settle the scientific question. Opening another question
or source keeps that destination's own scope.

`regional_reading` summarizes the **original native result**, under named
presentation policy `structure_region_reading@1`. It is available on a focused
regional structure detail; elsewhere it is `None`. Every chain's full recorded
gaps, author numbering, exact structure declaration and original assembly records
have inspectable locations. The text/notebook preview shows up to six chains,
with an explicit omitted count; the property retains every chain.

A zero gap count, an empty complete-chain list and an uncomputed result are
different. Missing or unsupported original mapping inputs leave completeness
unknown. Historical results retain their reported values and original coordinate
basis; a missing old admission record is not filled by a current calculation.
Source-declared numbering does not establish matching sequence revisions.
Assembly composition does not assign chains or contacts to a biological assembly.
Use the selected structure's `related()` links to inspect the original numbering,
assemblies and sources; `back()` restores the regional selection.

Compact agents use the same original values through existing bounded reads:

```python
machine_region = explorer.access.select(
    "structures",
    options={"region": [96, 168]},
    where={"structure_ref": "pdb:1SUX"},
    fields=[],
)
region_page = machine_region.page(limit=1, max_bytes=8192)
if region_page["items"]:
    original_fields = explorer.access.read(region_page["items"][0]["payload_location"])
    original_fields.page(limit=8, max_bytes=8192)
```

The original item contains `complete_chains`, `missing_in_region` and
`author_numbering`; continue its explicit cursor and read the desired field's
location. Large values and mandatory interpretation are deferred atomically when
they exceed the response budget. The optional human summary does not enlarge
machine frames or alter their selection identity. Its lookup handles belong to
that access session; independent readers can use different handles for the same
original values. Saving a regional detail preserves its original request/result,
support and navigation; reopening it computes no new science.

## Follow a structure's original ligands

From the selected public TcTIM/1SUX structure above, open its original ligand
declarations. The preview names components and counts their retained instances:

```python
ligands = structure.related().filter("role", equals="ligand_context").items()[0].open()
ligands  # BTS and SO4 in this exact original declaration
component = ligands.items()[0].open()
instances = component.filter("label", equals="instances").items()[0].open()
instance = instances.items()[0]
instance_detail = instance.open()
instance_detail  # recorded chains, contacts and distance units
instance.explain()  # original relationship-level support
assert instance_detail.back() is instances
```

`CardView.ligand_reading` provides the same current presentation as detached
structured data, with complete component/instance membership, original list
indices, field states and exact locations. It is available on an original ligand
list, component, instance list or instance detail; elsewhere it is `None`.
Original item labels and filters remain unchanged. The preview prepares up to six
entries and reports omissions; the property includes every selected entry in the
same order. `node_entry_count` retains the original node's total, and its
`location` opens that whole original node. An empty filter is distinct from an
empty original list. Component/instance details describe their whole original
node. Other Cards
may retain no instances, or an empty/null/malformed field: inspect those states
before following a location.

Compact agents can use these same original locations with bounded reads:

```python
original_instance = instance_detail.ligand_reading["entries"][0]
contacts = original_instance["contacts"]
if contacts["location"] is not None:
    contact_page = explorer.access.read(contacts["location"]).page(
        limit=1, max_bytes=8192
    )
    # Containers stay compact; follow an item's value_location for its fields.
```

These are all original ligands in this structure declaration, **not ligands
selected by overlap with the regional question**. Component/chain/instance labels
do not establish molecular identity, valid residue mapping or physical assembly
membership. Recorded contact distances retain their original units and mapping
basis; the presentation performs no new scientific calculation. Use the original
source support to assess them. Missing retained data do not establish absence.
Save `instance_detail` to preserve its original path and use `back()` when reading
it later. The current literal presentation also works on independently reopened
original readings, without querying sources or rerunning scientific readers.

If an original ligand list, component identifier or investigation flag is
malformed, a new structural query raises a `SchemaError` before scientific
interpretation. It returns no partial scientific result. Missing/null fields
remain unknown, and a retained empty list keeps its original meaning. Inspect
the original in the **same** captured explorer:

```python
from sabueso.core.errors import SchemaError

try:
    structures = explorer.answer(
        "region_coverage",
        options={"sequence_ref": "uniprot:P52270", "region": [96, 168]},
    )
except SchemaError as error:
    if error.extra.get("reason") not in {
        "malformed_structure_ligand_inputs",
        "malformed_structure_qualifier_inputs",
    }:
        raise
    location = error.extra.get("location")
    if location is not None:  # available under detailed diagnostic capture
        original_field = explorer.inspect(locator=location)
        original_field  # unchanged value; item explain() opens its source support
```

Agents catch the same diagnostic and can use `explorer.access.read(location)`
with their usual page budget. Restricted diagnostics omit captured identities;
they still identify the schema problem without disclosing the original value.
Correct malformed data against its source basis before creating a new explorer.
An older captured explorer continues reading its original data. No inspection
queries a provider or changes the Card.

An unsupported whole qualifier parent also remains inspectable: it no longer
prevents preparing the Card's stored form or capturing a literal explorer. The
glossary reads only mapping-shaped qualifier context; it does not interpret a
string or list as names or extra identifiers. Explicit relationship records and
independent source-stated identities retain their existing meaning. An omitted
glossary entry is not evidence of molecular absence. Inspect the original
relationship and its supporting statements when its qualifier context is unreadable.

## Inspect predicted models separately

Predicted-model exploration accepts AlphaFold's `sequenceStart`/`sequenceEnd`
and legacy `uniprotStart`/`uniprotEnd`. When both are present they must agree;
conflicting, invalid or incomplete intervals remain visible and do not establish
coverage or a structural question. Inspect the model and its support to see every
original declaration. Saved reading keeps its original answer and uncertainty.

```python
models = explorer.answer("predicted_models")
models.table()
if len(models.items()):
    model = models.items()[0]
    model.open()  # original complete model relationship and qualifiers
    model.explain()  # original relationship source records
```

Model declarations retain source versions/tools, pLDDT values/bands where stated,
source range and recorded isoform/sequence-match context. New original mapping
context names its rule, original reference coverage and reasons it could not be
computed. `model.related().filter("role", equals="source")` offers labeled links
to reference checksums, reference length, isoform declarations and model metadata.
Each opens the exact retained statement and returns to its original selection.
New `retained_context_links@2` includes those declared rule inputs; saved `@1`
navigation keeps its original membership. Historical flags without that named
context remain recorded metadata, not direct AlphaFold claims or certified inputs.
Zero metrics, a false sequence
match and unknown values stay distinct. These are source metrics, not experimental
resolution or an inferred ranking. This pane does not calculate current sequence
coverage or align an isoform. A missing consistent canonical UniProt identity is
a prerequisite gap; a model list alone does not establish source completeness.

An AlphaFold prediction-API miss means no record was returned by that route.
Some long human-protein models are distributed separately in proteome archives;
those are not queried automatically. New coverage records retain this explanation,
shown in **Source/request scope** in `explorer.view("coverage")`. Open a row for
its complete original detail. A missing local fixture records unavailable input
on a newly built Card; an existing empty fixture list remains distinct. Neither
checks current database availability. Older saved readings keep their original
scope.

Use the model's contextual question to inspect experimental structures on its
original reference. A ready question uses the same original reference inputs and
either a confirmed whole-reference model or an exactly supported fragment:

```python
if len(models.items()):
    model_links = models.items()[0].related()
    reference_questions = model_links.filter("role", equals="question").items()
    if len(reference_questions):
        model_reference_structures = reference_questions[0].open()
        model_reference_structures
```

This opens the existing region-coverage inventory over the same capture. It does
not establish observed atoms in the predicted model, experimental equivalence or
assembly relevance. For a fragment, the original source must declare this exact
entry, canonical interval, fragment sequence and matching MD5. Its sequence must
equal that reference slice exactly; no alignment or guessed offset is used. The
question includes retained experimental fragments on that interval and labels
this as sequence correspondence, separately from observed atoms. The original
native whole-sequence `sequence_matches` finding remains unchanged.

An unconfirmed fragment, isoform, changed reference or historical model without
its original inputs instead explains the missing prerequisite. Inspect its
original sources before preparing another interpretation. Saved navigation
preserves the original question and result; it never fills a gap by running a
current model reader. Older saved fragment questions keep their original
unavailable decision. New fragment navigation uses exploration format @9; this
does not change the Card schema. Current positive fragment regression inputs are
synthetic; receiving a genuine public partial model remains pending.

## Inspect source sites and contact statements

```python
sites = explorer.answer("retained_sites")
sites.table()
contact_statements = sites.filter("kind", equals="contact_relationship")
if len(contact_statements.items()):
    contact = contact_statements.items()[0]
    contact.open()  # original numbering, residue records and observed_in context
    contact_sources = contact.explain()
    assert contact_sources.back() is contact_statements
```

The public TcTIM input has three functional-site fields and eight ligand/interface
contact relationships. Aggregated contacts are not individual ligand instances.
This source pane does not compute annotated overlaps, physical proximity or a
cavity. It preserves numbering and original per-residue observations; the existing
scientific readers keep their own interpretation/rules. Full instance/overlap and
cross-topic integration remain under development. These source views support the
same `save()`, original independent reading and exact bounded payload access as
other field views.

## Compare ligand contacts with annotated sites

```python
site_comparisons = explorer.answer("ligand_site_comparisons")
site_comparisons.table()
if len(site_comparisons.items()):
    comparison = site_comparisons.items()[0]
    comparison.open()  # complete original native comparison
    comparison_sources = comparison.explain()
    assert comparison_sources.back() is site_comparisons
    comparison_context = comparison.related()
    annotation_context = comparison_context.filter("role", equals="annotation")
    if len(annotation_context.items()):
        annotation_context.items()[0].open()  # exact retained annotation
    comparison_page = explorer.access.read(comparison.payload_location).page(
        limit=2, max_bytes=4096
    )
    assert comparison_page["page"]["max_bytes"] == 4096
```

This route keeps the original contact comparison and explanations over the same
captured protein. Open the full comparison with `explorer.view("ligand_site_comparisons")`
and call `.ligand_investigation()` on it to group retained declarations with
`ligand_investigation_flag@1`.
Pass `investigation_flag_rule="ligand_investigation_flag@2"` for native instance scores.
Back returns to the comparison, and saved investigation readings keep their rule.
One row is a retained protein–ligand contact declaration, not
an individual ligand molecule. **Unknown comparison is not a negative overlap.**
A positive can be partial when other annotations cannot be compared; a negative
requires comparable retained inputs. Missing source scope and sequence revisions
stay explicit. Sequence-number overlap does not establish atomic proximity.

`related()` offers exact original source, annotation and contact records. Where
retained on the focal protein, `structure`, `instance_context` and
`assembly_context` links open original structural context. Instance links use the
same source-declared PDB component and original list indices; repeated labels stay
separate. These links do not identify an aggregated contact with a physical
instance, map it into an assembly or infer stoichiometry. Source/request coverage
has its own `coverage` view.

The complete native view remains in `site_comparisons.native_payload`; each item
has its original payload location and explicit support/explanation locations for
bounded literal `access.read()`. Agents can select this same result directly:

```python
compact_sites = explorer.access.select(
    "ligand_site_comparisons",
    fields=["ligand_ref", "comparison_status", "site_class"],
    where={"comparison_status": "computed"},
    order_by={"column": "ligand_ref"},
)
compact_page = compact_sites.page(limit=4, max_bytes=8192)
assert compact_sites.result_ref == site_comparisons.result_ref
```

`site_class` is the original native classification code; the human `outcome`
column contains its readable finding. Filters are exact textual equalities;
`item_refs` can restrict exact original membership. Display exclusions and counts
are inspectable through the page's `context.context_location`. An empty display
selection does not change the scientific outcome. Fewer columns do not remove
comparison scope, partial/uncomputed annotation indices or source membership.
Large values and mandatory context are deferred together, with explicit locations
and `inspection_required`; byte limits cover the whole canonical JSON page.

Comparison support uses `ligand_site_support_membership@1`: `source_assertions`
retains every original `id` and `state`, with a common `source_store_location`
bound to the exact captured Card. A present member's location appends its
`Record(id)` segment to that store path. Missing members have no destination.
The original complete support, including per-statement locations, is also
available through `support_location`. For example:

```python
if compact_page["items"] and compact_page["items"][0]["value_included"]:
    site_record = compact_page["items"][0]
    site_support = site_record["support"]
    present_sources = [
        s for s in site_support["source_assertions"] if s["state"] == "present"
    ]
    if present_sources:
        source_store = site_support["source_store_location"]
        source_location = {
            **source_store,
            "segments": [
                *source_store["segments"],
                {"type": "Record", "value": present_sources[0]["id"]},
            ],
        }
        original_source_page = explorer.access.read(source_location).page(limit=4)
```

Check `value_included`/`inspection_required` before using deferred item values or
support. A small byte budget may defer a larger atomic record; its complete
support remains reachable through `support_location`.

These comparisons can be saved with their original science, source support and
navigation. Reading uses the original versioned verification recipe; it does not
recalculate with the current scientific readers or query sources.

```python
import sabueso

comparison_receipt = site_comparisons.save("site-comparisons.exploration.json")
original_comparisons = sabueso.read_exploration(
    "site-comparisons.exploration.json",
    expected_digest=comparison_receipt["bundle_digest"],
)
assert original_comparisons.native_payload == site_comparisons.native_payload
```

Machine selections use the same `save()` and reader. Only exact retained requests
can be selected again; another projection or filter is `not_saved`. A restricted
machine request is not substituted for an unrestricted human topic. A question
that was not visited stays `not_saved`. Use `start_new()` for a new interpretation.
Repeated saving without further exploration preserves the same live content;
saving does not recursively explore the support it prepared previously.

Current human exports also retain supported scientific selections already
executed in the observed exploration's actual accesses, including a projection
that was only paged. Another projection, filter or ordering that was never
requested remains `not_saved`. Requests from a separate, unrepresented access
are not silently imported. Older original files keep their narrower retained
scope. Saving the selection explicitly also lets you choose it as the saved root.

Earlier comparison files use format `@3`; current exports choose a supported
format that retains the observed requests and actual access origins. Genuine
earlier readers and source/instance panes retain their original meanings. Integrity checks establish
consistency with the captured inputs, not the authenticity or truth of a source.
Broader assembly/region/model integration and researcher acceptance remain open.

## Inspect individual ligand instances

```python
instances = explorer.answer("structure_ligands")
instances.table()
one_structure = instances.filter("structure_ref", equals="pdb:1SUX")
bts_instances = one_structure.filter("component_id", equals="BTS")
if len(instances.items()):
    instance = instances.items()[0]
    original_instance = instance.open()
    instance_support = instance.explain()
    parent_links = instance.related().filter("role", equals="structure_context")
    original_structure = parent_links.items()[0].open()
    assert original_structure.native_payload["predicate"] == "has_structure"
    assert original_instance.back() is instances
    assert instance_support.back() is instances
```

Each row is one original instance inside a retained structure's ligand declaration.
Its label names the structure, component, instance identifier and original entry
number. Equal component or instance labels do not merge records. The preview shows
recorded chains, `is_bound`, `subject_of_investigation` and up to three contact
records; `open().native_payload` contains the complete original instance. Original
parent declarations and sources remain accessible through `explain()` and `related()`.

The **Original structure declaration** link opens the exact retained relationship
containing that instance. It preserves the original source support, quantities,
conflicts and instance indices, even when another declaration has the same PDB or
component label. The separate **Object** link still addresses a supplied structure
Card; without that Card it reports `context_not_supplied`. Opening the local
parent does not require it or fetch new data. Saved readings preserve their original
navigation: older files without the new link are not backfilled.

Navigation previews show up to ten members, with **questions first**, then other
destinations and source links. The displayed indices refer to the original
`items()[i]`; the complete list keeps its original order. Shown/total counts make
omissions explicit. Use a link view's `filter("role", equals="question")` for all
questions or `filter("role", equals="source")` for all source links.
This preview policy also applies when reopening a newly saved exploration.
Older saved files preserve their original prefix preview; `start_new()` begins
a new live exploration with current presentation.

Saved explorations also retain their original default overview and chemical
preview when reopened and saved again. The explicit `.orientation` and
`.chemical_reading` properties provide current detached readings of supported
original captures. Use `start_new()` to begin a session with current default
presentation; the original file and its scientific results remain unchanged.
An older molecule activity opening can also retain its original saving notice.
Inspect `view.capabilities["save"]` for the current action available on that
captured view. New sessions display current saving guidance; reopening and
resaving an old session preserves its original wording.

## Open a structure's original context

From an experimental structure, open its original ligand, assembly, chain or
author-numbering declarations without supplying a separate structure Card:

```python
structures = explorer.view("structures")
structure = structures.filter("structure_ref", equals="pdb:1SUX").items()[0]
context_links = structure.related()
context_links.table()
ligand_declarations = (
    context_links.filter("role", equals="ligand_context").items()[0].open()
)
assembly_declarations = (
    context_links.filter("role", equals="assembly_context").items()[0].open()
)
chain_declarations = (
    context_links.filter("role", equals="chain_context").items()[0].open()
)
author_numbering = (
    context_links.filter("role", equals="numbering_context").items()[0].open()
)
```

These links address fields of that exact captured `has_structure` relationship.
Its literal record item and its `qualifiers` item offer the same links, including
when reached through an instance's **Original structure declaration**. The
**Object** link remains a separate supplied-Card destination. Neither matching
PDB labels nor matching chain labels establish a join between declarations.

Each link records `declaration_state`: `retained`, `retained_empty`,
`retained_null`, `unrecognized_shape`, `not_retained` or
`unrecognized_parent_shape`. Existing nodes, including empty, null and malformed
values, remain inspectable. Missing fields report `missing_prerequisite`; another
Card does not repair a field missing from this snapshot. A missing field is not
an assertion of absence. Source support remains at relationship level, with its
original records, alternatives and units. The complete typed destination is also
readable through `explorer.access.read(location)` with bounded pages.

This route does not assign a ligand to an assembly, project residues or establish
observed atoms or biological relevance. Multiple declarations sharing one PDB keep
separate inventory items, exact relationship explanations and source support.
Fragments and unknown rows retain their own outcomes. Equal labels do not multiply
or merge group support. Original saved @1 explanations keep their original policy;
new explanations use named @2. Saved navigation also retains its original link
policy; older files never gain new links automatically.

### Ask about this structure's assembly declarations

The **Assembly components and operations for this declaration** question opens
the exact relationship you are inspecting, even when another record has the same
PDB label. Listing the links does not run the question. Opening it reads only the
captured Card; missing generation input remains an explicit gap.

```python
assembly_question = context_links.filter("role", equals="question").items()[0]
assembly_review = assembly_question.open()
assembly_review.table()
assembly_selection = explorer.access.select(
    "assembly_generation",
    options=assembly_review.request["options"],
    fields=["structure_ref", "assembly_id", "component_scope", "declaration_count"],
)
assembly_review.save("structure-assembly-review.json")
original_review = sabueso.read_exploration("structure-assembly-review.json")
original_review.table()
original_question = original_review.back()
original_links = original_question.back()
```

Human and agent requests above share the same captured result and exact structure
declaration. `back()` retraces the selected question and then the full original
links. The saved reading keeps the
original results, request and navigation in exploration format @8 (or @9 when
the same session also retains an exact fragment question). Earlier @6/@7
files keep their original rules and requests. If you save
before opening the question, reopening its link reports `not_saved`; it does not
compute a new answer. Earlier files keep their original links. Counts describe
declared combinations, including repeats; physical molecules, contacts and
biological relevance remain separate scientific questions.

### Open declared components and their original records

Start with a structure retained by your Card. The example selects public TcTIM
entry `pdb:1SUX`; choose the exact entry you want to review. The question prepares
the appropriate native interpretation internally, with the same complete request
available to an agent:

```python
selected_structure = (
    explorer.view("structures").filter("structure_ref", equals="pdb:1SUX").items()[0]
)
structure_questions = selected_structure.related()
assembly_answer = (
    structure_questions.filter("role", equals="question").items()[0].open()
)
generators = assembly_answer.filter("kind", equals="assembly_generator").items()
if generators:
    assembly_links = generators[0].related()
    declared_components = (
        assembly_links.filter("role", equals="components").items()[0].open()
    )
    declared_components.table()
    positions = declared_components.filter("role", equals="component").items()
    if positions:
        selected_component = positions[0].open()
        selected_component.table()
        original_records = selected_component.filter("role", equals="component_record")
        original_records.table()
        if original_records.items():
            original_record = original_records.items()[0].open()
            original_record.table()
        original_sources = selected_component.filter("role", equals="source")
        original_sources.table()
        if original_sources.items():
            original_source = original_sources.items()[0].open()
            original_source.table()
```

Each component is an original declared position. Repeated labels stay separate;
the list shows native keys, polymer/nonpolymer or neighbor context, descriptors
and unresolved states. Native key states remain visible when a long label is
abbreviated, as do repeated-declaration warnings. Rows show a short action next to
the identity state; the shared guide explains what opening a position provides.
Full labels, original link instructions and values remain accessible through
`native_payload`; `items()` and `rows()` retain complete membership and order.
Open a record or source link
to inspect its full retained content, then use `back()` to retrace the selection.
A record being inspectable
does not establish a resolved identity or a distinct physical molecule. Chemical
codes do not repair missing identity, and this route does not infer contacts.

If the selected entry has no retained generation input, the answer describes that
gap and has no generator to open. Another structure's records never fill it. Save
after opening the destinations you want to keep: saved reading reuses those exact
destinations; unvisited component links report `not_saved`. Full original inputs
remain accessible through their typed locations. No provider query is performed.

## Interpret original instance contacts

Contacts keep `position`, structure `seq_id`, chain, UniProt identifier and distance
with its unit separately. For example, the public TcTIM `pdb:2OMA`/PEG instance H
has a recorded contact with `position=118` and `seq_id=117`. Those coordinates must
not be equated. Contact numbering and minimum distances are recorded mapper output;
this pane does not establish its historical alignment or minimum-selection basis.
Source support remains at the containing structure relationship, not per-contact
attribution. The view does not infer affinity, biological relevance, an assembly
or a match to an aggregated PDBe contact statement.

`native_payload["field_gaps"]` distinguishes a missing declaration (`not_retained`),
an explicitly empty list (`retained_empty`) and an unrecognized shape. Its typed
location identifies the original scope; use `explorer.inspect(location)` when the
node exists, passing it as `locator=location`. A missing instance list is not evidence that a ligand is absent.
These original instance views support the same saved reading and bounded literal
agent access; derived overlap/assembly and cross-topic navigation remain open.

Newly built RCSB context records the contact mapping rule `rcsb_ligand_contacts@1`
and its original alignment/neighbour inputs. The instance's `support` and
`explain()` expose that captured basis and unresolved input scope. Unidentified
neighbours stay separate; competing alignment positions remain unplaced rather
than choosing one silently. Older Cards retain their original missing mapping
basis. Migration reports that gap; an explicit source refresh can create a new
revision with new inputs. Reading a saved exploration never performs that refresh.

Fresh RCSB structure captures also retain original nonpolymer entity and instance
identifiers in their supporting source statement, when that scope was requested.
The source link exposes these records through `assembly_component_inputs`, keeping
native instance labels and author chain labels separate. Older Cards retain their
missing context; an explicit refresh records a new source basis. These original
records do not yet reconcile a ligand with a physical assembly or its contacts.

## Explore subunits, assemblies and interfaces

Ask what the retained sources state about quaternary organization:

```python
quaternary = explorer.answer("quaternary_structure")
quaternary.table()
```

The view distinguishes a subunit annotation field, individual biological assembly
records and interface relationships. It shows source stoichiometry, methods and
recorded interface numbering. The opening reports missing, explicitly empty and
unrecognized declarations; these do not establish external source absence. Source
coverage remains available through `explorer.view("coverage")`.

An assembly identifier is local to its structure. Select the structure before
comparing assembly records with that identifier:

```python
assembly_rows = quaternary.filter("kind", equals="assembly")
if assembly_rows.items():
    first_assembly = assembly_rows.items()[0]
    same_structure = assembly_rows.filter(
        "structure_ref", equals=first_assembly.cells["structure_ref"].value
    )
    same_structure.table()
```

Open a record, its sources or its original containing structure directly. `back()`
preserves the return trail. Qualifier conflicts remain visible, including competing
assembly declarations; this pane does not choose one silently.

```python
if assembly_rows.items():
    first_assembly.open()
    first_assembly.explain()
    structure_links = first_assembly.related().filter(
        "role", equals="structure_context"
    )
    original_structure = structure_links.items()[0].open()
    original_structure.native_payload
```

Interfaces can be selected by their source-declared partner. Each interface keeps
its complete original relationship, residue records and numbering. Its
`structure_context` links open the exact retained structure declarations cited by
that interface, when available. A shared structure reference does not project an
interface or a ligand occurrence into a particular biological assembly.

```python
interface_rows = quaternary.filter("kind", equals="interface")
interface_rows.table()
```

For machine processing, `rows()` exposes typed cells, support and exact locations.
The existing literal reader gives bounded pages over an individual original
record. Nested values carry `value_location` for further reads; a complete page of
members need not include every nested value. The scientific interpretation below
has a separate compact selector over its own original inputs and rules.

```python
if assembly_rows.items():
    assembly_page = explorer.access.read(first_assembly.payload_location).page(
        max_bytes=8192
    )
    for cell in assembly_page["items"]:
        if not cell["value_included"]:
            original_child_page = explorer.access.read(cell["value_location"]).page(
                max_bytes=8192
            )
            break
```

Save and reopen the original question, selection, sources and local destinations:

```python
import sabueso

quaternary_receipt = quaternary.save("quaternary-review.json")
original_quaternary = sabueso.read_exploration(
    "quaternary-review.json", expected_digest=quaternary_receipt["bundle_digest"]
)
original_quaternary
```

This is a presentation of source declarations. Computed oligomer/interface
classification, assembly reconciliation and geometry remain separate scientific
questions with their own rules, inputs and explanations.

## Explore assembly components and operations (development)

For a protein Card, start with the scientific view:

```python
assembly_view = explorer.answer("assembly_generation")
assembly_view.table()
```

Each row keeps an original generator or an explicit unavailable source/parent
scope. The table distinguishes operator keys, component references and declared
combinations. Counts include repeated declarations; they do not count distinct
physical molecules. A missing scalar with `count_state="factored"` has complete
exact factors, rather than an unknown or zero count.

```python
assembly_generators = assembly_view.filter("kind", equals="assembly_generator")
if assembly_generators.items():
    assembly_item = assembly_generators.items()[0]
    assembly_detail = assembly_item.open()
    assembly_basis = assembly_item.explain()
    assembly_context = assembly_item.related()
    assert assembly_detail.back() is assembly_generators
```

Detail shows the original expression and a labeled component-binding preview.
Full values remain in `native_payload`. Related context opens sources, original
generator inputs, structure declarations and acquisition/quality records. Matched,
ligand-only, ambiguous and unresolved keys remain distinct; they do not establish
transformed physical copies or assembly contacts.

Agents select the same result through bounded pages:

```python
assembly_selection = explorer.access.select(
    "assembly_generation",
    fields=["structure_ref", "assembly_id", "declaration_count", "count_state"],
    where={"kind": "assembly_generator"},
    order_by={"column": "declaration_count", "descending": True},
)
assembly_page = assembly_selection.page(limit=8, max_bytes=8192)
assert assembly_selection.result_ref == assembly_view.result_ref
```

Projection preserves mandatory interpretation/source membership or complete read
paths when values and their context must be deferred. Human `view`/`answer` and
machine `select` accept the same `options`: `structure_ref`, optional exact
`relationship_id`, `expand_operations`, `expand_occurrences`, `operation_budget`
and explicit `generation_rule`. Omission keeps the original @4 interpretation;
the nonpolymer interpretation below is an explicit choice.
Expansion is off by default. Set a positive budget to choose a ceiling (default
100,000); explicit None removes it deliberately. Reference/scientific validity still apply.
Both interfaces keep the exact effective request and share one native evaluation
per normalized request.

Keep this exploration and reopen its original findings later:

```python
import sabueso

assembly_receipt = assembly_view.save("assembly-review.json")
original_assembly = sabueso.read_exploration(
    "assembly-review.json", expected_digest=assembly_receipt["bundle_digest"]
)
assert original_assembly.native_payload == assembly_view.native_payload
```

You can also make a compact agent request the saved root. Its exact projection,
filter and ordering are retained; current human exports in the same observed
exploration also preserve already executed supported scientific requests:

```python
assembly_selection_receipt = assembly_selection.save("assembly-selection.json")
original_selection = sabueso.read_exploration(
    "assembly-selection.json",
    expected_digest=assembly_selection_receipt["bundle_digest"],
)
assert original_selection.result_ref == assembly_selection.result_ref
```

Reading verifies original inputs, counts, source support, request identities and
navigation using the original rules. It neither runs current scientific readers
nor queries sources. Unretained requests return `not_saved`; use `start_new()`
for a new local interpretation. Export the captured Card with
`explorer.access.export_card(path)` when you want its complete original inputs.

### Inspect native operation and occurrence plans

For protein Cards with original RCSB generation inputs, inspect the declared
operation plans without fetching anything or expanding their combinations:

```python
plans = card.assembly_generation()
for source in plans["sources"]:
    print(source["structure_ref"], source["status"])
    for assembly in source["assemblies"]:
        for generator in assembly["generators"]:
            print(
                generator["status"],
                generator.get("operator_scope"),
                generator.get("component_scope"),
                generator["occurrence_plan"]["declared_occurrence_count"],
                generator.get("plan"),
            )
```

Each declaration keeps its original source, parent and generator occurrence.
Duplicate declarations remain separate, and products apply from right to left.
Large products keep exact group factors instead of allocating every combination.
These counts describe operation tuples. One generator can name several components;
operation counts are not chain or molecule counts.
The current rule also links operator IDs to their original entry records.
`operator_scope` reports resolved, partial or unresolved references, and each
source's `operator_registry` preserves all supporting projections and their
locations. Conflicting descriptions and duplicate records remain explicit.
Names and equal transforms never merge different IDs. Missing references concern
retained input, not a claim that the source has no such operator.
`component_bindings` follows the original component list. A `resolved` reference
has a native polymer instance record; `referenced` has a source ligand-neighbor
reference, and `ambiguous` or `unresolved` keeps conflicting or missing retained
scope visible. The source's `component_registry` retains every original reference
and its location. Author chain labels never substitute for native component IDs.
Repeated labels do not establish distinct molecules. A generator's
`component_scope="partial"` can include useful ligand references while complete
instance records remain unavailable.
Unsupported syntax and missing historical inputs are explicit. A Card created
before these fields were retained can report `not_retained`; this is not a claim
that the source has no assembly. Inspection never acquires or backfills inputs.

Request tuple expansion deliberately when needed:

```python
expanded = card.assembly_generation(expand_operations=True, operation_budget=100_000)
print(expanded["tuple_expansion_state"])
```

The budget separately bounds selected source work, operator rows/descriptor text,
operator candidate checks, reference text and component collections/identifier
text before Card capture. It also bounds
the whole requested tuple expansion and a conservative identifier-text upper bound
before its first tuple. The text estimate can overstate actual output; refusal
labels it explicitly.
A refusal explains how to raise the
positive integer or deliberately pass `operation_budget=None`. Syntax and source
scope validation still apply. Use `structure_ref="pdb:2V5B"` to focus one
structure; an optional exact `relationship_id` requires that reference.

Inspect the component/operation declarations themselves when needed:

```python
declarations = card.assembly_generation(expand_occurrences=True)
for source in declarations["sources"]:
    for assembly in source["assemblies"]:
        for generator in assembly["generators"]:
            for row in generator.get("declared_occurrences", []):
                print(row["asym_id"], row["operator_ids"], row["binding_state"])
```

`occurrence_plan` keeps the exact original context and compact count factors.
Its counts describe declarations, including repeated labels and operations;
they do not count distinct physical molecules. `expand_occurrences` checks the
whole requested count and conservative repeated-identifier text cost before
expansion. Unknown keys remain visible in each returned row. Invalid component
lists or unsupported operations have an unavailable plan and explicit reason,
without delivering a valid prefix. `occurrence_expansion_state` distinguishes
complete delivery from unavailable parts; it does not certify physical membership.
Standalone `operation_tuples` are delivered only with `expand_operations=True`.

`source_location` and each generator's `input_location` work with
`card.access().read(location).page(max_bytes=8192)` to inspect original support
economically. `quality_location` opens the original acquisition context.
These are declarations with operator/component-key references: physical copies, assembly
contacts, geometry and biological relevance are not reconciled by this native
analysis. The human question and agent selection above share these native
findings. Saved exploration retains their original interpretation and supported
navigation; original source exploration keeps its existing inert reading.
Select `generation_rule="rcsb_assembly_generation@1"` to preserve the earlier
syntax-only interpretation, or `generation_rule="rcsb_assembly_generation@2"`
for the earlier operator-only binding, or `generation_rule="rcsb_assembly_generation@3"`
for component-key binding without occurrence plans. The default is now
`rcsb_assembly_generation@4`.

For explicit native inspection of newly retained nonpolymer instance records,
select `generation_rule="rcsb_assembly_generation@5"`:

```python
native_keys = card.assembly_generation(
    structure_ref="pdb:1SUX", generation_rule="rcsb_assembly_generation@5"
)
```

This interpretation requires coherent source entry, entity and instance IDs.
Missing identity context stays incomplete; duplicates and conflicting IDs or
component codes stay ambiguous. Native and author labels remain distinct.
Existing Cards keep unretained input unknown, without acquiring or refreshing it.
The explorer also supports that explicit choice, with the same original inputs
and source support for humans and agents:

```python
nonpolymer_options = {"generation_rule": "rcsb_assembly_generation@5"}
component_review = explorer.answer("assembly_generation", options=nonpolymer_options)
component_review.table()
component_selection = explorer.access.select(
    "assembly_generation",
    options=nonpolymer_options,
    fields=["structure_ref", "component_scope", "reason"],
)
assert component_selection.result_ref == component_review.result_ref
component_selection.page(limit=8, max_bytes=8192)
```

Save and reopen the original interpretation without consulting sources:

```python
component_receipt = component_review.save("component-review.json")
original_components = sabueso.read_exploration(
    "component-review.json", expected_digest=component_receipt["bundle_digest"]
)
assert original_components.native_payload == component_review.native_payload
```

Direct `answer("assembly_generation")` and native calls still default to @4.
The structure-specific question above now prepares explicit @5 internally.
Saving preserves each interpretation separately,
including its exact request, uncertainties and original source locations. Reading
uses frozen original rules; an older file without this interpretation returns
`not_saved` when asked for it. The agent catalog advertises the rule selector and,
for saved sessions containing the new interpretation, the retained rule results.
Native key resolution still does not establish physical copies or assembly contacts.

## Interpret interfaces and compare family sites

For a protein Card, ask which retained interface interpretations are supported:

```python
interface_findings = explorer.answer("quaternary_interpretation")
interface_findings.table()
family_comparisons = interface_findings.filter(
    "kind", equals="interface_family_comparison"
)
family_comparisons.table()
```

Each interface classification and each interface/family-annotation pair remains
separate. The table distinguishes computed, partial and uncomputed interpretations
from coordinate comparability. A self-interface means that the source names this
protein on both sides; it does not validate a biological assembly. Shared sequence
positions are a comparison of source declarations, not a local contact or geometry
calculation. Missing mappings or uncertain coordinates remain explicit. Agreement
of sequence revisions is established only when the original inputs state it.

Open a finding for its complete native result. `explain()` presents its original
statements and destinations for the complete reference inputs and request context.
`related()` navigates to exact interface/structure declarations, the original
family annotation and source records. No browsing operation acquires data:

```python
if interface_findings.items():
    finding = interface_findings.items()[0]
    finding.open()
    finding.explain()
    finding.related()
```

The agent selector shares the same captured scientific result and item identities.
Textual filters, projection, exact item membership and ordering change only the
displayed selection. Scope, actual rule names, reason codes and complete original
source membership remain available with every included result, even when columns
are omitted:

```python
compact_interfaces = explorer.access.select(
    "quaternary_interpretation",
    fields=["kind", "partner_ref", "status", "finding"],
    where={"kind": "interface_family_comparison"},
)
interface_page = compact_interfaces.page(max_bytes=8192)
interface_page["page"]
```

Continue with `page.next_cursor` until `page.complete`. A bounded page may defer
values together with their interpretation/support; `inspection_required` and
typed read destinations make that explicit. Source members marked `not_retained`
have no invented record destination. This describes what the Card retains, not
what an external source does not know.

Save the original question, findings, input statements and navigation to review
them later. Reopening retains the original interpretation; it does not run a
current scientific reader or refresh a source:

```python
interface_receipt = interface_findings.save("interface-review.json")
original_interfaces = sabueso.read_exploration(
    "interface-review.json", expected_digest=interface_receipt["bundle_digest"]
)
original_interfaces.table()
```

To make an exact agent request the saved root, save that selection explicitly.
Saving a human view also retains supported requests already executed in the
observed session's actual accesses, as described above. Reopen the request from
its original context; unrelated accesses do not share an operation history.
Original reading returns the same projection, equality filters, members and
order; an unexecuted request returns `not_saved`:

```python
compact_interface_receipt = compact_interfaces.save("compact-interface-review.json")
original_compact = sabueso.read_exploration(
    "compact-interface-review.json",
    expected_digest=compact_interface_receipt["bundle_digest"],
)
original_compact.explorer.access.select(
    "quaternary_interpretation",
    fields=["kind", "partner_ref", "status", "finding"],
    where={"kind": "interface_family_comparison"},
).page(max_bytes=8192)
```

The original `quaternary_structure` source pane remains saveable. Older files
without this interpretation return `not_saved` for it, without a new calculation.
Use `start_new()` explicitly for a new local interpretation of the captured Card.

## Explore experimental structures

For a protein Card, open the retained inventory:

```python
structures = explorer.view("structures")
structures.table()
selected = structures.filter("structure_ref", equals="pdb:1SUX")
if len(selected.items()):
    structure = selected.items()[0]
    detail = structure.open()
    explanation = structure.explain()
    assert detail.back() is selected
    assert explanation.back() is selected
```

The table separates method, resolution with units, chains, sequence coverage and
coverage class. Rows are retained inventory entries, not independent experiments
or chain counts. Sequence coverage of 1.0 does **not** establish coordinate
completeness. Original source/request states remain visible, including unqueried,
failed and incomplete scope. A missing value stays unknown; no biological absence
is inferred from the preview.

`structure.open().native_payload` contains the complete original entry.
`structure.explain().native_payload` contains the cached original scientific
explanation: its named rules, pinned relationships, source statements and group
context. The explorer does not choose a preferred structure. Filtering to a
nonretained label returns an empty display selection, preserving the original
result, exclusions and source coverage.

New structural explanations begin with readable retained state, effective options
and original named rules. Their items are the original source records for this
structure relationship, so you can open a statement directly:

```python
if len(explanation.items()):
    source_statement = explanation.items()[0].open()
    source_statement
    assert source_statement.back() is explanation
```

These records support the relationship; they do not establish individual
qualifier lineage or directly assert the derived grouping. Missing source records
and qualifier conflicts are explicit. Full group members, sequence context and
scientific detail remain in `explanation.native_payload`. Earlier saved
explanations keep their original item labels/organization; follow the structure's
`related()` source links to inspect original records in those readings.

```python
ordered = structures.sort("resolution", unit="angstrom")
fragments_too = explorer.view("structures", options={"include_fragments": True})
region = explorer.view("structures", options={"region": [[1, 10]]})
```

The region uses the existing reader's captured canonical/UniProt numbering; it
adds original per-chain missing-coordinate detail to the native entry. Fragment
admission and the effective region are scientific options, so they create a new
result. `structures.exclusions` retains original scientific exclusions and reasons.
Sorting keeps unknown resolution last in either direction and preserves original
units. A wrong dimension is an argument error, even for an empty selection.

Region requests use an explicit development workload budget, independently of
scientific options and page byte limits. The default `region_budget=100_000` bounds
both raw input terms and distinct requested positions. An over-budget request is
refused before expansion with instructions for raising or disabling the ceiling;
it is never silently shortened. Humans and agents can make the same deliberate
choice:

```python
region = explorer.view("structures", options={"region": [[1, 10]]}, region_budget=None)
print(region.workload)  # this invocation's original request and budget
selection = explorer.access.select(
    "structures", options={"region": [[1, 10]]}, region_budget=None
)
print(explorer.access.last_workload)  # copy before the next invocation if needed
```

Use a positive integer to set a larger finite budget. `answer("region_coverage",
...)` accepts the same keyword. Removing the ceiling preserves scientific argument
and original coordinate/reference checks. The budget is separate from result
identity: equivalent scientific requests continue to share their cached result
and machine selection. Receiving receipts describe the current invocation; existing
saved formats retain scientific requests/results, without saving these new live
receipts. An original saved result opens under its original predicates; a new
saved lookup receives the explicit budget and returns only an exact retained
request, or `not_saved`.

## Ask about an explicit sequence region

Use the question route when region scope matters. For public TcTIM:

```python
answer = explorer.answer(
    "region_coverage",
    options={"sequence_ref": "uniprot:P52270", "region": [[170, 180]]},
)
answer.table()
answer.request  # question, destination topic and normalized effective options
selected_region = answer.filter("structure_ref", equals="pdb:1SUX")
if len(selected_region.items()):
    region_item = selected_region.items()[0]
    region_item.open()
    region_item.explain()
```

The preview labels the exact sequence axis and requested positions, and separates
sequence coverage from complete chains in the **retained coordinate annotations**.
For this frozen Card, 1SUX has no missing positions in that region on chains A/B;
other entries can have unknown coordinate annotations. This does not compare
isoforms, align sequences or transfer residue numbers between proteins.

The question requires a retained consistent canonical UniProt identity, primary
sequence and length. Missing inputs return `missing_prerequisite`; another
accession, isoform or coordinate axis returns `unsupported`. Invalid positions,
unknown options and regions beyond the stored sequence length raise argument
errors. No question starts acquisition. Opening the region question from
`questions().items()` explains the required options when they have not been supplied.
`answer.request` survives filtering/sorting and is separate from the shared
scientific result: the same normalized region/options reuse the structural panel's
original inventory, explanation and machine result.

## Read compact machine pages

The same captured structural result is available in compact machine pages:

```python
selection = explorer.access.select("structures", fields=["structure_ref", "resolution"])
page = selection.page(limit=2, max_bytes=8192)
```

Column projection does not rerun the scientific reader or change item identity.
Pages state item/value completeness and provide exact locations when data plus
required interpretation do not fit. Resolution uses a field-bound PyUnitWizard
record; it is never a naked unitless number. Each cell identifies its field and
support basis. Its `support_ref` points to the containing item's shared `support`,
which lists the original assertions and explicitly marks any missing members.
This support belongs to the relationship; it does not establish a source for each
individual qualifier. `support_location` opens the complete original support.

If mandatory interpretation or support cannot fit, the item marks
`inspection_required=True`. Its cells keep their scientific states and exact
`value_location`/`interpretation_location`, with `value_included=False`, and the
page reports `values_complete=False`. Follow those locations with
`explorer.access.read(...)` to inspect them in bounded pages. Unknown values and
deferred delivery are different conditions. An item that fits on a fresh page
continues there with the returned cursor.

Select structural rows with typed
equalities and scalar ordering over that same scientific result:

```python
import pyunitwizard as puw

compact = explorer.access.select(
    "structures",
    fields=["structure_ref", "resolution"],
    where={"resolution": puw.quantity(2.0, "angstrom")},
    order_by={"column": "coverage", "descending": True},
)
compact_page = compact.page(limit=2, max_bytes=8192)
```

Multiple equalities combine with AND. `item_refs=[...]` restricts exact members
of this result; `item_refs=[]` selects nothing. Foreign references are errors.
The request metadata, reachable through `compact_page["context"]["context_location"]`,
retains the criteria, underlying/selected counts and display exclusions. Filtering
does not change the original scientific coverage. Missing cells do not match an
equality; sorting places them last in either direction.

Saving a machine selection preserves its original full scientific result and
support, as well as its exact projection/filter/membership/order. Saved `select`
can reopen that exact request; another variant is `not_saved`. A partial machine
selection never stands in for the unrestricted human structures topic.

## Explore a small molecule

For an already loaded molecule Card, start with its chemical identity and then
review a property. These calls do not resolve identifiers or calculate descriptors:

```python
molecule_explorer = molecule.explore()
molecule_explorer.overview()
chemistry = molecule_explorer.answer("chemical_identity")
chemistry
molecule_properties = molecule_explorer.answer("property_context")
molecule_properties.table()
chemistry.chemical_reading
molecule_properties.chemical_reading
```

Chemical representations, formula and retained `same_as` statements remain separate
items with their original support. A shared name or equal representation never
creates a new identity link. In the public benznidazole example:

```python
mass_selection = molecule_properties.filter("label", equals="Molecular weight")
if len(mass_selection.items()):
    mass = mass_selection.items()[0]
    mass.cells["value"].value  # PyUnitWizard quantity, 260.25 dalton in this example
    mass.open()  # complete stored field, with original unit
    mass_support = mass.explain()
    mass_support  # original selected and alternative source statements
    assert mass_support.back() is mass_selection
```

Property previews retain units and show methods when stated in selected support.
The ChEMBL record states ALogP for logP; the molecular-weight assertion does not
state a method. It is not relabeled as an experimental measurement. Source records
retain original asserted text, normalized values, source units, versions and method
metadata. `explain().native_payload` distinguishes selected support from unselected
`alternative_source_assertions`, `stored_alternatives` and conflicts. Alternatives
never replace the selected value or disappear from the explanation. When selection
references themselves are unrecognized, actual field assertions remain explicitly
`unclassified_field_source_assertions`; no selected/alternative role is invented.

For a bounded machine page of the same original property, use its declared
location. This also works on a reopened exploration through its own
`saved.explorer.access`; it does not require reconstructing a Card:

```python
mass_context = next(
    (
        field
        for field in molecule_properties.chemical_reading["properties"]
        if field["label"] == "Molecular weight"
    ),
    None,
)
if mass_context is not None and mass_context["field_location"] is not None:
    compact_mass = molecule_explorer.access.read(mass_context["field_location"])
    compact_mass.page(limit=8, max_bytes=8192)
```

The page keeps the value, unit and source-assertion list as separate fields.
Container values may be referenced instead of inlined; read their returned
locations to inspect them within the same byte limit.

The current compact catalog also offers named `chemical_identity` and
`property_context` entries for molecule captures. Their descriptors point to
original identifiers, names, relationships and physicochemical fields, with
separate routes to all source assertions, selection rules and quality records:

```python
compact_access = molecule_explorer.access
catalog_page = compact_access.catalog().page(limit=16, max_bytes=8192)
property_topic = next(
    row for row in catalog_page["items"] if row["key"] == "property_context"
)
property_descriptor = molecule_explorer.inspect(
    locator=property_topic["location"]
).native_payload
property_route = property_descriptor["routes"]["properties"]
if property_route["location"] is not None:
    compact_access.read(property_route["location"]).page(limit=8, max_bytes=8192)
```

These are literal `read` routes, not scientific `select` operations. A route
distinguishes missing, retained null, retained empty and unrecognized shapes;
an unrecognized container has its own inspection location. The complete stored
property fields keep their source references and units together. The relationship
route contains all stored predicates; inspect each predicate, endpoints and
support before interpreting it as an identity statement. The source-assertion
route contains all assertions, not only selected support for a displayed field.

The same explicit current discovery works through `saved.explorer.access` over
original captures. A previously saved catalog remains its original observation:
reading or resaving it does not append current descriptors. No missing method,
source coverage, chemical identity or unexecuted scientific request is inferred.

Source rows now label **Selected support**, **Alternative statement** or
**Selection role unknown**. These describe the original field selection; they do
not rank source reliability. Alternative statements can agree with the selected
value. The preview shows the retained source method and source unit when stated,
and flags missing source records and unresolved conflicts. Open any row for its
complete original statement:

```python
logp = molecule_properties.filter("label", equals="logP")
if len(logp.items()):
    logp_sources = logp.items()[0].explain()
    logp_sources.table()
    if len(logp_sources.items()):
        logp_sources.items()[0].label
        logp_sources.items()[0].open()
```

Missing or unrecognized selection references produce an unknown method and keep
all original data available for inspection. A missing supporting record is also
distinct from a source record that states no method. When a preview inspects only
four references from a longer selection, it explicitly reports that partial scope;
open `explain()` to inspect the complete support.

## Explore a disease term

For an already loaded disease Card:

```python
disease_explorer = disease.explore()
disease_explorer.overview()
meaning = disease_explorer.answer("meaning")
meaning
parents = disease_explorer.answer("classification")
parents.table()
terminology = disease_explorer.view("identity")
terminology
```

The definition keeps its original references; synonyms keep their ontology scope.
Missing term-status metadata stays missing. Parent rows contain only stored
`subclass_of` relationships whose subject is this exact focal disease. The identity
route separates source-stated equivalent identifiers from related xrefs; neither
list becomes a fabricated parent edge. No parent Card is silently opened or fetched.

Synonym scopes use readable wording such as **exact synonym** and **related
synonym**; their original scope codes remain in the full stored value. Synonym
scope does not establish disease identity. The classification table adds a **Basis**
preview: **Source-supported broader term** means support is retained and no
derivation is recorded. **Derived broader term** names its recorded versioned
rule. Missing support or an incomplete derivation is explicit. These labels do
not independently validate a source claim, invent parent names or change the
stored relationship:

```python
parents.table()
if len(parents.items()):
    parents.items()[0].label
    parents.items()[0].open()
```

For public MONDO:0014221, four parent edges are retained. Inspect one by reference:

```python
parent_selection = parents.filter("object_ref", equals="mondo:MONDO:0002908")
if len(parent_selection.items()):
    parent_edge = parent_selection.items()[0]
    parent_edge.open()  # the actual retained relationship
    parent_support = parent_edge.explain()
    assert parent_support.back() is parent_selection
```

## Follow related context and return

For a retained parent relationship, discover its source and endpoint links:

```python
if len(parent_selection.items()):
    links = parent_selection.items()[0].related()
    links.table()
    objects = links.filter("role", equals="object")
    if len(objects.items()):
        destination = objects.items()[0].open()
        destination
        assert destination.back() is objects
        assert links.back().back() is parent_selection
```

A link has a readable label, `role`, `target_ref` and `availability`. The link view
returns to the relationship detail, then to the exact original selection. A source
link opens the original assertion, including its native metadata; it does not open
a provider website. `links.follow(item_ref)` is an advanced alias for explicitly
opening one of that result's link items.

If the destination Card was not supplied, its outcome is `context_not_supplied`.
`destination.explorer` is `None`, and its focal Card pin/snapshot are null. The
known target reference, available glossary record and original relationship support
remain readable in `native_payload`. No foreign definition or molecule property is
invented. `back()` works normally. Missing source basis or a missing referenced
record in a supplied pin is instead `missing_prerequisite`; neither means a source
stated biological absence.

When you already hold the destination Cards, supply them explicitly with
`card.explore(related_cards=[...])`. Opening a supported link then switches to the
destination's own profile. Its explorer offers that nature's topics and questions,
and subsequent views keep the transition's return path. No source request or Card
refresh occurs. Names, equal sequences, orthology and chemical similarity do not
establish identity; only exact references and retained source-supported identity
links admit a destination.

Several supplied revisions or conflicting identity destinations produce an
`ambiguous` view containing labeled candidate links. Inspect those candidates and
open one explicitly. Sabueso never selects the newest or the first supplied Card.
Choosing a revision for navigation does not reconcile scientific conflicts. All
agreeing/conflicting source identity paths remain available for inspection.

## Understand knowledge coverage

For protein, molecule and disease Cards, this view reuses the existing
`knowledge_state@5` result and its original `knowledge_state_explanation@2`:

```python
coverage = explorer.view("coverage")
coverage.table()
unqueried = coverage.filter("state", equals="not_queried")
if len(unqueried.items()):
    knowledge_gap = unqueried.items()[0]
    explanation_of_gap = knowledge_gap.explain()
    explanation_of_gap.native_payload
    assert explanation_of_gap.back() is unqueried
```

Each row has an area, source, state, count and release. Known, conflicting,
not-stated, unqueried, unavailable and partial states retain the existing reader's
meaning. An unknown count is not zero. These rows describe the classifier's actual
retained scope; an unlisted area does not establish absence or global completeness.
The original unfiltered result remains in `coverage.native_payload`.

The result is cached per captured context. A row's original scoped explanation is
computed on first explicit `explain()` and retained for subsequent navigation; no
source acquisition or new source assertion occurs. The explanation distinguishes
classification inputs from related stored knowledge and does not invent per-request
assertion membership. Filtering/sorting changes only the display. A missing pinned
Card identity returns `missing_prerequisite`; original quality remains inspectable.

The same capture exposes each new panel item's exact retained payload through
`explorer.access.read(item.payload_location)`, including cached coverage rows.
Specialized machine `select()` supports structures and the ligand-site comparisons
described above; broader topic selection/conformance remains pending. No unsupported selector silently falls back.

## Save a supported exploration and reopen it

Supported literal/field views, disease hierarchy, experimental structures,
canonical-region answers, knowledge coverage, ligand-site comparisons and contextual navigation can be
saved. Check `view.capabilities["save"]` for the particular result and retained
support closure. Complete captured data remains readable through inspection.

Fields with many supporting sources keep every source link while sharing their
complete supporting basis. Each source row still opens its exact original record;
use the original field's `explain()` to review all its support. Saving this reading
preserves both routes and the complete captured Card.

For the molecule property selection above, choose an output path you own:

```python
from pathlib import Path
import sabueso

review_path = Path("molecule-review.json")
receipt = mass_selection.save(review_path)
saved = sabueso.read_exploration(review_path, expected_digest=receipt["bundle_digest"])
saved
```

To store the same complete reading in a smaller file, choose compression explicitly:

```python
compressed_receipt = mass_selection.save("molecule-review.json.gz", compression="gzip")
compressed_saved = sabueso.read_exploration(
    "molecule-review.json.gz", expected_digest=compressed_receipt["bundle_digest"]
)
compressed_saved.validation["transport"]
```

Plain JSON remains the default. `compression="zstd"` selects Zstandard where its
optional backend is available. Reading detects content, including files whose
name has no compression suffix; a requested codec is never replaced silently.
The same options work for supported machine selections. The receipt separately
reports encoded/decoded sizes and hashes; your original `bundle_digest` retains
its meaning. Compression preserves all retained content and still performs the
original scientific verification.

Large explorations automatically share repeated stored values while preserving
every view, row, source and return path. This can reduce both file size and
temporary memory during saving; it does not merge molecular entities. Reading
and saving also accept `max_logical_bytes` (256 MiB by default), which counts
the complete JSON content with every repeated occurrence. If this limit is
exceeded, the error explains how to increase it explicitly or deliberately pass
`max_logical_bytes=None`. No content is silently dropped.

Save and read default to 64 MiB each for `max_encoded_bytes` and
`max_decoded_bytes`, including plain JSON. If a reading exceeds a ceiling, the
error names the limit: pass a larger positive integer or deliberately use None.
A rejected read returns no partial result and a failed save preserves an old file.
Zstandard reading additionally accepts `max_window_bytes` (default 8 MiB): raise
it to a supported power of two, or use None for the backend maximum when you
consciously need a larger codec window. Byte/window limits do not bound total
Python-object memory or the cost of original scientific verification.

The default refuses an existing destination. To replace one deliberately, use
`overwrite=True`; a failed write preserves the previous file. Keep the receipt's
digest independently when you want to verify this exact original bundle later.
The file includes the full underlying result, hidden rows and contributing captured
Cards, which can contain more information than the visible table. It does not
package source response archives, article bodies or external runtime sidecars.

```python
saved.validation
if len(saved.items()):
    retained_property = saved.items()[0]
    original_sources = retained_property.explain()
    original_sources
    assert original_sources.back() is saved
```

Saved mode retains values, source records, units, display selection and return
paths. It does not call scientific readers or discover new identity paths.
`validation` distinguishes verified input/support bindings from recorded wording
and scientific truth that hashes cannot establish. Source, missing-context and
ambiguous-revision views remain distinct. The topic catalog marks unretained
variants as `not_saved`; opening one does not compute a replacement with new defaults.

Complete literal data remains inspectable. A newly opened node may lack its saved
explanation/link closure; its capabilities show that gap, and optional operations
return `not_saved`. To begin a new local interpretation explicitly:

```python
new_explorer = saved.explorer.start_new()
assert new_explorer.mode == "live"
assert saved.explorer.mode == "saved"
assert new_explorer.context["snapshot_id"] == saved.context["snapshot_id"]
```

This reuses the original captures without refreshing sources. It leaves saved
results unchanged. Scientific views run only when you explicitly request them.

Literal machine selections use the same file and reader. The reopened root exposes
the original exact selection handle; continuation cursors are freshly local:

```python
literal_access = card.access()
literal_selection = literal_access.read(literal_access.root_location)
literal_receipt = literal_selection.save(Path("literal-reading.json"))
literal_saved = sabueso.read_exploration(
    Path("literal-reading.json"), expected_digest=literal_receipt["bundle_digest"]
)
original_selection_ref = literal_saved.capabilities["root_machine_selection_ref"]
restored_selection = literal_saved.explorer.access.selection(original_selection_ref)
restored_selection.page(limit=2, max_bytes=65536)
```

The `selections` catalog discovers other retained requests. Old session cursors
are rejected. Saving a small machine selection still retains the full underlying
result and captured inputs; the bounded page is a transport view, not the bundle's
storage scope. Supported scientific selectors use their original versioned
readers; unexecuted variants remain `not_saved`.

## Keep a scientific reading without redoing it later

Save the structural view you have been reviewing:

```python
structure_review = card.explore().view("structures").table()
structure_receipt = structure_review.save(Path("structure-review.json"))
saved_structures = sabueso.read_exploration(
    Path("structure-review.json"),
    expected_digest=structure_receipt["bundle_digest"],
)
saved_structures
```

The reopened result retains its original inventory, quantities, exclusions,
conflicts, source scope and return paths. It does not classify the Card again
with the installed reader. Its validation reports the historical rules actually
checked against the original inputs:

```python
saved_structures.validation["verified_scientific_rules"]
if len(saved_structures.items()):
    retained_structure = saved_structures.items()[0]
    retained_structure.open().native_payload
    original_explanation = retained_structure.explain()
    assert original_explanation.back() is saved_structures
```

Knowledge coverage is saved in the same way. The file retains the full underlying
source/area result even when you save a filtered table:

```python
coverage_review = card.explore().view("coverage").filter("source", equals="RCSB PDB")
coverage_receipt = coverage_review.save(Path("coverage-review.json"))
saved_coverage = sabueso.read_exploration(
    Path("coverage-review.json"), expected_digest=coverage_receipt["bundle_digest"]
)
saved_coverage
```

Original `known`, `partial`, `not_queried`, `not_stated` and failed-source states
remain distinct. Historical consistency does not establish source truth. Missing
saved variants return `not_saved`; use `start_new()` explicitly to request a new
local interpretation. Complete support/history bundles can be much larger than
their visible table; bounded machine pages are a separate delivery limit.

An agent can reopen an exact original structural projection through the same API:

```python
technical = card.access().select("structures", fields=["structure_ref", "resolution"])
technical_receipt = technical.save(Path("structural-selection.json"))
technical_saved = sabueso.read_exploration(
    Path("structural-selection.json"),
    expected_digest=technical_receipt["bundle_digest"],
)
original = technical_saved.explorer.access.select(
    "structures", fields=["structure_ref", "resolution"]
)
assert original.selection_ref == technical.selection_ref
original.page(limit=2, max_bytes=8192)
```

Only retained effective options/projections are available in saved mode. Reading
does not compute another region, adopt a newer default or reconstruct old cursors.
The format-@1 literal reader remains supported alongside scientific format @2.

## What comes next

The development explorer includes the structural, chemical, activity/literature,
clinical/disease, variant/isoform and protein-comparison routes described above.
Available questions depend on the Card's nature and retained context. Inspect
`explorer.capabilities` and each view's `capabilities` for supported operations;
unrecognized natures return an explicit unsupported question catalog.

Supported saved sessions retain visited values, original support, navigation and
executed finite requests. Unvisited questions and unexecuted request variants
remain `not_saved`; reopening never supplies missing history or newer science.
Historical files keep their original interpretation and retained scope.

The explorer remains a development feature, absent from published 0.14.0.
Independent researcher, scientific, agent and downstream-consumer review, broader
workload acceptance and final package qualification remain required before the
planned 0.15.0 release. The {doc}`researcher_review` page explains how to take part
with prepared public inputs.

`explorer.access` reads the exact same capture through bounded machine pages;
see {doc}`../../api/core`. Existing scientific methods such as `card.structures()`
remain available through their established APIs; the first structural panel
shares their existing readers rather than introducing a new scientific engine.
