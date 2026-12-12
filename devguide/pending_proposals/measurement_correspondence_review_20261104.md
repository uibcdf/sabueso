---
summary: Maintainer decisions on copy scope and summary abstention for six public cases.
issue: uibcdf/sabueso#186
status: closed
closed: 2026-12-11
opened: 2026-11-04
verification: maintainer_decisions_and_six_case_replay
area: [scientific-review, bioactivities, source-scope]
---

# Scientific review: copied activity records and summary meaning

[Sabueso Forgejo #129](https://git.uibcdf.org/MolI/sabueso/issues/129) carries
the scientific review and its target-scope dependency from historical #186/#188.

Diego adopted both rules for new queries on 2026-12-11. The
[review record](#review-record) gives the separate decisions and scope.
The November comparison below reproduces the earlier direct filter with
explicit `bioactivity_target_scope@1` and names each grouping rule.

On 2026-11-05 the two opt-in rules passed the
[technical checkpoint](../evidence/bioactivity_target_scope_checkpoint_20261105.json)
in `c5b8af1`. Both defaults remained unchanged at that time.

## Question and retained inputs

Can a researcher interpret these retained records as direct activity on the focal
protein, and what concentration-band summary is justified? Keep this distinct
from whether several database records represent independent experiments.

The six cases are the complete set of changed molecule summary classes in the
four-input comparison of `measurement_identity@1` and opt-in
`measurement_identity@2`, using `bioactivity_class@4`. They are selected because
the policy changes their answer, not as a representative or unbiased source sample.
Two original retained public Cards and two three-source public fixture rebuilds
are compared at the same exact input pins; original values, units, qualifiers and
individual record classes remain unchanged.

Complete original quantities, source records, declared pointers, assay/document
context, actual group/voter decisions and pinned SourceAssertion references are in
[the casebook](../evidence/measurement_correspondence_review_cases_20261104.json).
Input Card hashes and source provenance are retained in
[the candidate receipt](../evidence/measurement_correspondence_candidate_20261104.json).
The exact four input Cards remain owned under #186 for this review. All data come
from the existing [public fixture set](../../temp_data/NOTICE.md); no source was
queried, no primary protocol was newly reviewed and no private pilot was read.

## Six cases to inspect

All six included records are PubChem BioAssay copies. Their comparison relation is
not stated in the mapped record; the scalar and depositor outcome remain separate.
The individual concentration-band policy reads an unqualified scalar as
a point. The candidate's molecule summary instead abstains when its included group
has no non-copy original voter. These are different interpretation levels.

| Case | Focal input / displayed molecule | Retained copy measurement | Original → candidate summary | Original scope on this Card |
| --- | --- | --- | --- | --- |
| 1 | TcTIM / PubChem CID168270788 | IC50 11 µM; relation unstated; AID1882558 /SID482049346 | weak → inconclusive | Declared ChEMBL assay CHEMBL5138433 exists, but no original molecule row is resolved for this copy |
| 2 | HsTIM / CHEMBL3142429 | Ki 15 µM; relation unstated; AID214625 /SID242581948 | weak → inconclusive | Original ChEMBL activity 906612 is present but excluded as H; the copy is mapped D and included |
| 3 | HsTIM / PubChem CID129627013 | IC50 100 µM; relation unstated; AID1803397 /SID341104385; depositor outcome Inactive | weak → inconclusive | Declared BindingDB assay BindingDB_8411_1 is not resolved on the Card |
| 4 | HsTIM / PubChem CID137241593 | IC50 100 µM; relation unstated; AID1803397 /SID341104384; depositor outcome Inactive | weak → inconclusive | Same unresolved declared assay scope as case 3; original record identity is not established |
| 5 | HsTIM / PubChem CID73187903 | IC50 100 µM; relation unstated; AID1803397 /SID341104383; depositor outcome Inactive | weak → inconclusive | Same unresolved declared assay scope as case 3; original record identity is not established |
| 6 | HsTIM / CHEMBL1161997 | Ki 1000 µM; relation unstated; AID292822 /SID103762083 | inactive → inconclusive | Original ChEMBL activity 1958603 is present but excluded as H; the copy is mapped D and included |

H/D here are the retained/mapped target-assignment codes used by the earlier
filter. This worksheet does not infer experimental target identity from an article
title, an accession match, a scalar or a database name.

## Original direct-only selection finding

Cases 2 and 6 reproduce the earlier target-scope limitation in
[#188](https://github.com/uibcdf/sabueso/issues/188). Under @1 with `include_indirect=False`,
original H records are excluded while their declared copies bypass that exclusion
through the PubChem mapping's D value. Grouping policy changes alone do not
correct which records enter the answer. The new default
target scope @2 requires the resolved original's scope and exposes unresolved
or disagreeing context. Explicit @1 reproduces the earlier filter.
The new wider reading is recorded below.

Case 2's original states Ki = 15000 nM, while its copy states 15 µM without the
relation. Case 6's original states Ki > 1000000 nM and records rabbit assay context;
its copy states 1000 µM without the relation. These are retained source facts,
not a newly established experimental or clinical conclusion. The full records and
exact original support remain inspectable. Source disagreements must be shown,
not silently assigned a winner.

The other four cases do not establish that the original is absent from its
external database. A source's local assay identifier may be unavailable in a
retained mapping; the molecule selector may remain unresolved. These are distinct
from a source failing, never being asked or explicitly stating no measurement.

## Reviewer worksheet

Record your own rationale and cite the retained fields or needed original method;
do not treat a matching output/test as experimental validation.

1. Which cases justify a statement about direct activity on the focal protein?
   What original target/organism/construct context is missing or conflicting?
2. For a copied scalar without its relation, what may the concentration band mean?
   Should it be a clearly qualified record-level band, a supported molecule
   summary, or an uncomputed summary? State the assumptions rather than converting
   a depositor's Inactive outcome into an unstated numeric bound.
3. Distinguish a fully qualified copied measurement from these six inputs. Does
   missing original access alone justify abstaining, or is the actual missing
   qualifier/target context decisive? Keep source reliability and experimental
   independence separate from concentration-band calculation.
4. Do the declared-copy selectors establish the same source result within the
   retained scope? Which unresolved pointers or conflicting contexts require
   further inspection, without merging molecules by similarity?
5. Do record/group counts, per-molecule item sums and original-vote decisions
   communicate their actual scope? Which wording could imply independent
   confirmation, inactivity, efficacy or comparability without support?
6. What should a scientist inspect next for an unresolved/excluded result? Record
   any primary-method access needed, and distinguish that dependency from a
   software selection/explanation defect that can already be corrected.

For each case record: reviewer/name/date, supported conclusions, unsupported
conclusions, missing context, proposed presentation, acceptance/changes requested,
and source/protocol references actually reviewed. Maintainer policy choice,
independent scientific review and uncoached researcher usability acceptance
are separate.

## Review record

On 2026-12-11 Diego Prada Gracia made two maintainer decisions. First,
exclude copies with conflicting or unconfirmed original target assignments
from direct answers and explain why. Second, join declared copies only
through resolved links and abstain when no included original can vote.
The table applies those criteria to each retained case. The source basis
is the [original casebook](../evidence/measurement_correspondence_review_cases_20261104.json)
and the public ChEMBL, BindingDB and PubChem BioAssay fixture records.
There was no new protocol review or separate independent validation.

| Case | Direct answer under target scope @2 | Wider answer with `include_indirect=True` and measurement @2 |
| --- | --- | --- |
| 1 | Exclude SID482049346. Assay CHEMBL5138433 is known but the original row for this molecule is unresolved. | Show IC50 11 µM with no stated relation and individual band `weak`. No confirmed original supplies a vote. Summarize as `inconclusive`. |
| 2 | Exclude SID242581948. The D copy disagrees with H original ChEMBL 906612. | Only the H original votes. Its Ki = 15000 nM gives `weak` within that scope. Keep the copy's 15 µM without adding an equality. |
| 3 | Exclude SID341104385. The declared BindingDB_8411_1 assay is unresolved. | Keep the 100 µM IC50 and individual band `weak` for CID129627013. Depositor Inactive supplies no numeric relation. With no original vote the summary is `inconclusive`. |
| 4 | Exclude SID341104384. No resolved original for CID137241593 in the declared BindingDB assay. | Keep IC50 100 µM, individual band `weak` and the separate Inactive label. A shared assay identifier cannot supply this molecule's missing original. Summarize as `inconclusive`. |
| 5 | Exclude SID341104383. No resolved original for CID73187903 in the declared BindingDB assay. | Keep IC50 100 µM without adding a bound from Inactive. Its individual band is `weak`. Equal numbers on other molecules cannot supply a vote. Summarize as `inconclusive`. |
| 6 | Exclude SID103762083. The D copy disagrees with H original ChEMBL 1958603. | Only the H original votes. Its rabbit assay reports Ki > 1000000 nM, giving `inactive` in that scope. Keep the copy's unqualified 1000 µM separately. No direct claim about HsTIM follows. |

These are concentration bands under `bioactivity_class@4`. Keep source
outcomes, relations and assignment codes distinct. For unresolved copies,
inspect the original activity row, assay assignment, organism, construct
and method before claiming target identity or protocol equivalence.
The abstention also applies to a copy with complete qualifiers if its group
lacks an included original. A copy can still be read as a source statement.
Other groups with original votes can support a molecule summary.

### Same-input comparison under the adopted target filter

The two-source controls use ChEMBL and BindingDB. The three-source controls
add PubChem BioAssay. Each row compares the same included relationships and
molecule keys under the previous and new grouping policies. Distinct groups
count each included group once. A group shared by multiple molecule items
contributes once per item to the sum. Neither count establishes experimental
independence.

| Input | Scope | Records | Distinct groups @1 → @2 | Sum across items @1 → @2 | Changed molecule classes |
| --- | --- | ---: | ---: | ---: | --- |
| TcTIM, two sources | Direct or wider | 510 | 494 → 510 | 494 → 510 | None |
| HsTIM, two sources | Direct | 51 | 44 → 51 | 44 → 51 | None |
| HsTIM, two sources | Wider | 59 | 46 → 59 | 46 → 59 | None |
| TcTIM, three sources | Direct | 995 | 494 → 510 | 498 → 514 | None |
| TcTIM, three sources | Wider | 1002 | 501 → 517 | 505 → 521 | Case 1 |
| HsTIM, three sources | Direct | 77 | 44 → 51 | 44 → 51 | None |
| HsTIM, three sources | Wider | 96 | 47 → 62 | 49 → 62 | Cases 3, 4 and 5 |

The [six-case regression](../../tests/core/test_pubchem_bioassay_offline.py)
checks both readings, exact record support, exclusions, voters and summary
classes. The four changes are all `weak` to `inconclusive`. The original
November comparison excluded the two H originals while admitting their D
copies, accounting for the different result in cases 2 and 6.

### Defaults and compatibility

| Decision | Outcome |
| --- | --- |
| Eligibility | `bioactivity_target_scope@2` by default. Explicit @1 reproduces the earlier record-only filter. All six direct explanations retain `outside_scope` with their source support. |
| Grouping and abstention | `measurement_identity@2` by default. A shared value and publication alone leave records separate as possible correspondence. Copy-only groups have no voters. Explicit @1 retains the earlier grouping and fallback. |
| Compatibility | Preserve original saved requests and packet meanings. Mapping @17 uses target scope @2 with measurement @1. New mapping @18 uses both @2 rules. Pass both @1 selectors to reproduce the earlier pair. |

The [saved exploration regression](../../tests/core/test_bioactivity_target_scope_offline.py)
checks all four policy pairs from both sides of the protein–molecule link.
The verified activity root controls omitted selectors. A changed request
requires a retained answer. This completes the maintainer review under
[Forgejo #129](https://git.uibcdf.org/MolI/sabueso/issues/129).
