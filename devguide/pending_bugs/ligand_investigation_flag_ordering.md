---
summary: Grouped ligand investigation flags depend on occurrence order or CCD alias iteration, affecting some saved crossings.
issue: uibcdf/sabueso#192
status: closed
opened: 2026-11-07
closed: 2026-12-05
verification: source_qualified
area: [ligands, source-context]
blocked_by: []
supersedes: []
---

# Order-dependent ligand investigation flags

The approved entity rule is the default for new groupings. The saved readers
keep the original rule and result. [Sabueso Forgejo #125](https://git.uibcdf.org/MolI/sabueso/issues/125)
records the resolution of the historical #192 report and both observed surfaces.

## Reopen the original crossing across hash seeds

The saved verifier first checks the original frozen result. If the saved
wrapper differs, it checks the recorded structure flags against the same
per-component declarations used by the historical calculation. One component
order must be able to explain all structures in a crossing. The check works
backwards from the possible final component, resolving its structures before
considering the next one. Repeated occurrences of the same Card must use the
same result. The verifier then derives the historical list of structures of
interest and compares the complete wrapper and its exact location.

The saved crossing previously rejected under seed 1 now reopens under six
seeds with the same flag, source, view and Back. A resaved copy carries the
same result and can open in a fresh reader. The opposite-order control
reopens across two structures. An impossible mix requiring contradictory CCD
orders is refused. The genuine SDK216 saved-file control also passes.
[Compatibility receipt](../evidence/ligand_saved_crossing_compatibility_20261130.json)

## Permutations and saved readings — 2026-11-30

The [audit](../../devtools/audit_ligand_investigation_flags.py) uses explicitly
synthetic Cards. It runs all 39 ordered sequences of one to three declarations
from `True`, `False` and `None`. Of the 19 input multisets, three change the
crossing flag with order and ten change the ligand-site flag. The original
assertion and its occurrence order remain available. An omitted flag and an
explicit null both yield the grouped null while the assertion retains the
distinction.

A separate synthetic capture links two CCD codes to one molecule anchor by
explicit `same_as` statements. Their flags for the same structure are `True`
and `False`. Across six Python hash seeds, the same Card and assertion either
include or omit the structure from `structures_of_interest`. The crossing
builds a map keyed by structure by iterating the set of linked CCD codes. Each
code can replace the value recorded for the previous one. The site view keeps
the two per-code flags distinct in this control.

The saved crossing verifier reproduces this dependence. A synthetic saved
crossing written with `PYTHONHASHSEED=0` reopens under seed 0. Under seed 1,
Sabueso rejects the same bytes with `Saved original native wrapper location
differs from its original molecule binding.` The genuine SDK205 `multiple-aliases`
control still passes. Prevalence among public Cards and previously saved user
work remains unmeasured.

Four current synthetic site comparison packets preserve their original result
identities and flags on reopening, including positive/negative and
negative/null pairs in both orders. Source navigation returns the exact
retained per-occurrence declarations while current Card construction, live
science and acquisition are blocked. The independent original site fixture
also passes. The site reader uses the frozen `_card_ligand_site_native_v1`
calculation. The activity crossing reader uses `_molecule_activity_history_v1`,
which retains the set-ordered join. [Receiving record](../evidence/ligand_investigation_flag_audit_20261130.json)

### Proposed meaning for new grouped results

Use `True` when at least one retained declaration says true, `False` when
every retained declaration explicitly says false, and `None` otherwise. The
positive value describes the presence of a retained positive declaration.
Retain the original flags, exact source support and occurrence locations, and
show a conflict when both explicit truth values are present. Track unknown
inputs separately. Build a component summary from its declarations and a
molecule–structure summary from the declarations of all CCD codes supported by
the molecule's source-stated identity. That lets `structures_of_interest` use
the same presence test at the molecule–structure scope.

### Try the versioned grouping rule

Pass `investigation_flag_rule="ligand_investigation_flag@1"` to `Card.ligands`,
`Card.explain_ligand`, `Card.compare_ligands`, `Card.ligand_sites` or
`Card.explain_ligand_site`. The rule applies to that direct call and names its
input Card pins. The original trial kept the previous projection as the default.

The optional `investigation_flags` map records the value, conflict status,
number of unknown declarations and original declaration locations per structure.
The rule reads `nonpolymer_entities` and the older `ligands` projection from
the RCSB PDB assertions linked to the exact retained structure relationship.
It scopes structure declarations to the canonical subject captured by the
protein Card. A mapped qualifier that lacks matching retained source support
stays visible with an unknown contribution. Missing, null and unrecognized
values also contribute unknown, with their original state retained. Linked CCD
aliases contribute to the molecule–structure summary. A site summary stays
scoped to its individual CCD code.

[Opt-in receiving receipt](../evidence/ligand_investigation_rule_trial_20261130.json)

### Save the selected site reading

Open the grouped flag reading through the Card Explorer API, then save it with
the usual exploration operation.

```python
view = card.explore().view(
    "ligand_site_comparisons",
    options={"investigation_flag_rule": "ligand_investigation_flag@1"},
)
view.save("ligand-investigation.json.gz", compression="gzip")
```

Read the bundle with `sabueso.read_exploration`. Its original payload maps each
site relationship to its CCD code and per-structure declarations. Pass a
declaration's typed `location` to `view.explorer.inspect(locator=...)` to read its
exact retained source row. Back returns to the original site comparison.
`sabueso.card_exploration@37` wraps the existing site bundle and binds the new
result to its original comparison, capture and navigation. The reader checks
the versioned flag rule over the captured inputs without the live comparison
engine or network access.

Linux Python 3.14 receiving passed eight new cases and 288 adjacent cases.
The saved public P52270 capture and synthetic conflict retain their exact
payloads after resaving. Resealed flag, source-row and Back substitutions,
including a detail from the same original comparison, are refused.

A session that visits only the default site route keeps its original saved
format. Selecting the rule while reading such a file returns `not_saved`.
The opt-in saved route covers site comparisons through the Python Explorer API.

### Save the selected molecule–structure crossing

In the molecule Explorer, answer `measured_targets`, open Related for the target,
and follow **Original native molecule/target crossing and all input occurrences**.
Open the flag reading from that crossing and save it with the normal operation.

```python
reading = crossing.ligand_investigation(
    investigation_flag_rule="ligand_investigation_flag@1",
)
reading.save("ligand-crossing-investigation.json.gz", compression="gzip")
```

`sabueso.read_exploration` reopens the reading. Each item identifies a Deck index,
the exact molecule Card pin, its explicitly linked CCD records, and the grouped
flags and structures of interest. Repeated Cards retain their separate positions.
Read a declaration's typed `location` with
`reading.explorer.access.read(location).page()`. The location belongs to the
retained target protein capture. Back returns to the exact original crossing and
then to its original activity links.

The @38 envelope checks the selected original crossing binding and independently
applies the versioned flag rule to the captured inputs. Older crossing files
return `not_saved` for the optional reading. The
[historical crossing fix](#reopen-the-original-crossing-across-hash-seeds)
preserves the recorded values in those files. This increment required explicit
selection before the 0.16.0 default decision.

The public P52270/BTS fixture reopens with the positive 1SUX declaration and
its original crossing. The synthetic round trip preserves the BTS/SO4 conflict,
the unknown declaration and three ordered occurrences of two exact Cards.

Combining a molecule crossing and a site reading on the linked protein
exposed a separate saved-reader defect in the original routes. The site
result was verified for the protein capture, then its contextual links could
not find that result through the restored shared access. The reader now
populates the shared cache after the per-capture verification. Both default
and opted-in readings pass the same focal-switch round trip.

### Measure the impact on retained public Cards

The [public audit](../../devtools/audit_public_ligand_investigation_flags.py)
compares the default and explicit rule through `Card.ligand_sites()` and
`Card.explain_ligand()` with network access blocked. The frozen cohort has
14 snapshots of P52270 and P60174. The rebuilt cohort uses all 14 primary
RCSB fixtures on the five retained UniProt Cards. The three molecule Cards
use the public CCD fixtures for BTS, PGA and SO4. Each has one CCD identity.

| Cohort | Cards | Grouped site flags compared | Molecule crossings with a member / attempted | Grouped crossing flags compared | Flag changes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Frozen snapshots | 14 | 22 | 19 / 42 | 23 | 0 |
| Rebuilt from public fixtures | 5 | 8 | 3 / 15 | 5 | 0 |

Crossing membership and `structures_of_interest` agree for all 57 attempts.
The audit verifies the typed location of 44 retained declaration rows across
the two cohorts and checks that the Card contents remain byte-identical
under canonical JSON. The receipt includes the Card pins and all 45 input
file digests. Python hash seeds 0 and 5 produce identical receipts.
[Public audit receipt](../evidence/ligand_investigation_public_impact_20261201.json)

The raw check covers 21 RCSB fixture files for 14 PDB entries, including
separately retained fixture variants. None contains both a positive and a
negative score for the same component in one entry. This cohort supplies
compatibility evidence for its retained inputs. The
[ordered synthetic cases](#permutations-and-saved-readings--2026-11-30)
continue to establish the effect of conflicts and missing values.

Before the source retention change, the mapping could collapse a disagreement
before the proposed rule read the Card. In the audit's synthetic control, appending an explicit
`N` validation score to a copy of the positive BTS entity from 1SUX leaves
the historical mapping identical, including the projected `True`. The
fixture stays intact. The receipt records the result before the new source
field was available.

### Retain native validation scores

Fresh RCSB structure captures keep the returned `nonpolymer_entities` value as
literal source input at
`asserted_value.ligand_investigation_inputs.nonpolymer_entities`. The owning
RCSB `relationships.has_structure` SourceAssertion is available through Sources.
Native order, duplicate rows, explicit nulls and missing score fields are
inspectable in the Card and its saved reading. The query already requests these
scores on the primary nonpolymer response. Positions in that response locate the
records when native IDs are absent.

The 1SUX fixture and its synthetic variant both retain the same grouped `True`
for BTS. The synthetic response also retains its injected `N` score alongside
the original `Y`, and its SourceAssertion has its own content identity. The
entity rule at @1 consumes the projected summaries.

Missing input remains absent on historical Cards and after migration. A fresh
structure request records the source response available at that acquisition.

### Group instance validation scores

Pass `investigation_flag_rule="ligand_investigation_flag@2"` to the direct Card
methods `ligand_sites`, `explain_ligand_site`, `ligands`, `explain_ligand` or
`compare_ligands`. A supported `Y` gives a positive value. A supported `Y`
and `N` give a positive value with an explicit conflict. A negative value
requires an explicit `N` at every retained input for the group. Other groups
with retained inputs are unknown.

Each decision input records its source or relationship location, the literal
reported value and the interpreted Boolean or null. Native rows retain their
positions and duplicates. Missing fields, nulls, empty collections and
unrecognized values contribute unknown. These counts describe source rows
and unresolved inputs. The component is the exact CCD label in the bound
RCSB structure assertion. Crossings use the molecule's explicit `same_as`
links to CCD records.

An older entity summary gives an unknown under @2 and remains visible at its
original location. It can coexist with native input from another retained
assertion. For example, one supported `N` and one unresolved historical summary
give an unknown. The original saved formats @37 and @38 bind the entity
rule at @1. The new direct explanations have versions
`ligand_site_explanation@3` and `ligand_deck_explanation@7`.

### Save instance validation score readings

The Python Explorer accepts the instance rule for a site comparison and
for a reading opened from an original molecule–target crossing.

```python
options = {"investigation_flag_rule": "ligand_investigation_flag@2"}
sites = card.explore().view("ligand_site_comparisons", options=options)
sites.save("instance-sites.json.gz", compression="gzip")
crossing.ligand_investigation(**options).save(
    "instance-crossing.json.gz", compression="gzip"
)
```

Format @39 verifies the selected rule against the retained input Cards. It
binds score values, exact source locations and the original comparison or
crossing trail. Repeated molecule Cards retain their individual Deck
positions. Both rule versions can be retained in the same file.

`sabueso.read_exploration` reopens the original reading, and Back returns
to its comparison or crossing. The recorded location opens the exact
score or the smallest retained node for an unknown input. Use
`reading.explorer.access.read(location).page()` for a score on the target
protein in a molecule crossing. A request for a rule absent from the
saved file returns `not_saved`. This increment originally left the default
decision open in [Sabueso #125](https://git.uibcdf.org/MolI/sabueso/issues/125).

Linux receiving passed 33 saved investigation cases and 260 adjacent tests.
The rebuilt public P52270/BTS site reopens its literal `Y` in 1SUX. Synthetic
sites and crossings reopen their positive, negative and null scores at the
exact retained locations, and a mixed file replays both rule versions.

### Compare the instance rule on the retained public cohort

The same offline fixture audit now compares the current default with @2.
All 22 site flags and 23 crossing flags in the 14 frozen Cards become
unknown because the native instance rows were never retained. Fourteen
molecule–target crossings lose entries from the derived structures-of-interest
list. Crossing membership agrees throughout. On
the five Cards rebuilt with the current RCSB mapping, all eight site flags
and five crossing flags agree with the current default. Neither cohort
mutates its input Cards. Hash seeds 0 and 5 give identical receipts.

For the 0.16.0 default decision, @1 gives order-independent grouping from
the retained declarations and matches the previous public cohort audit.
Keep @2 available for explicit instance-level inspection. Any default change
applies to newly calculated groupings. The saved readers continue to replay the
rule and result recorded in the file.
[Instance-rule impact receipt](../evidence/ligand_investigation_instance_impact_20261201.json)

### Use the approved entity rule by default

The five live Card methods for grouped ligand flags default to @1. An
explicit `None` returns the legacy projection. From an original site
comparison or molecule–target crossing, `view.ligand_investigation()`
opens the @1 reading with exact sources and Back. An explicit @2 opens the
instance reading. The existing @37, @38 and @39 save readers use the
rule stored in each file. Original comparison/crossing inputs and versioned
packet projections retain their established interpretation.
[Maintainer decision](../DECISIONS.md#use-the-entity-investigation-rule-for-new-ligand-groupings-2026-12-01)

Python 3.14 receiving passed 228 direct ligand cases and 36 saved investigation
and compatibility cases, including the genuine SDK216 original. The adjacent
packet, classification and live journey selection passed 122 cases. The public
audit again matched across seeds 0 and 5, with equal flags, crossing membership
and structures of interest for the 14 frozen and five rebuilt Cards.

## Explicit 0.15.0 deferral — 2026-11-12

The maintainer chooses to postpone this correction with a visible limitation for
0.15.0. It is no longer a blocker for the functional milestone of that version;
the bug remains open and unfixed. The [decision](../DECISIONS.md#defer-grouped-ligand-investigation-flag-correction-for-0150-2026-11-12)
requires user/release disclosure and reassessment before a later release. No new
aggregation policy, scientific default or historical-reader change is adopted.

The functional audit now reproduces the effect through `Card.explain_ligand()`:
the original `crossing_inputs.structure_flags` is `None` for `[False, None]` but
`False` for `[None, False]`. It also identifies a separate same-family effect in
`Card.ligand_sites()`: `[True, False]` reports `False`, while `[False, True]`
reports `True`. That site path overwrites the previous declaration; the crossing
path retains a positive. These are observations on consistent synthetic source
assertions, not a measured prevalence or impact estimate for public source data.
All original input dictionaries stay unchanged during the calls.

The concrete public-boundary control is retained under #192/#148/#112 in
`recovered_work/checkpoint_recovery_20261106/b7-functional-closeout-1/flag-surface-audit.json`.
The additional site observation is summarized in Forgejo #125. The visible user limitation
describes both surfaces. Inspect original occurrence/source records when the flag
matters; a grouped scalar is not a reconciled declaration or a relevance finding.

## Original report and reproduction

Reported as [Sabueso #192](https://github.com/uibcdf/sabueso/issues/192), linked to
original work #25/#23 and B4/B5 molecule-target context #148. No aggregation
policy changed.

On 2026-11-07 a standalone public bug draft was prepared after checking the owning
issues; #25 is closed and no dedicated duplicate was found. Automatic review
initially rejected publication. The maintainer then explicitly authorized the
destination, action and exact `b5-ligand-flag-issue-draft-1.md` material. Issue #192
was created on 2026-11-07 and its returned body matches that authorized draft.
The new LIVE consumer discloses the original native
limitation and retains its occurrence context; it does not change the policy.

The native `ligands._structure_ligands()` helper groups source ligand occurrences
by component and structure using `previous_flag or current_flag`. For two
occurrences with the same component and structure, `[False, None]` produces
`None`, whereas `[None, False]` produces `False`. The result therefore depends on
input order. The positive controls `[False, True]` and `[True, False]` both produce
`True`.

The observation is reproduced with a minimal synthetic Card, no source clients
and the unchanged native helper. Evidence is retained at
`recovered_work/checkpoint_recovery_20261106/b5-ligand-flag-ordering-observation-1.json`.
Prevalence in public inputs and impact on the complete human/agent journey are
unmeasured. Original per-occurrence flags remain on the captured Card; this
observation concerns the grouped native output.

Before reusing that output in molecule-target browsing, add a permutation
regression and state the grouping policy explicitly, preserving original
occurrences and unknown/negative distinctions. Do not infer identity, efficacy or
experimental independence from the aggregate. Follow up under #192, retaining its
original #25/#23 context. This LIVE increment keeps native code unchanged;
scientific rule/version and historical compatibility remain part of the fix review.
