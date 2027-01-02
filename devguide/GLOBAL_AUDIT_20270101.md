# Sabueso development audit, 2027-01-01

[Audited revision](https://git.uibcdf.org/MolI/sabueso/commit/a46307c216fa7f69a486f01ae4660d096ce78bec) · [Development review](https://git.uibcdf.org/MolI/sabueso/issues/23) · [Previous API census](GLOBAL_AUDIT_20261228.md)

## Recommendation for the next development block

Prioritize the reliability of saved scientific answers. The new protein
reading connects a measured form, its source record, a sequence position
and a deposited chain. The Python review materials exposed a regression
in this workflow. A previously saved entry loses all its local placements
when the installed producer version changes. The failure is reproducible
without network access. Fix that boundary before adding further projections.

Keep the Card, Deck and Tile model and the direct getter. Use a single
documented route per research question and keep the full original support
available throughout. The [continuation plan](CONTINUATION_PLAN_20261104.md)
and [roadmap](ROADMAP.md) retain broader goals. The priorities below
are recommendations for the next block.

## 1. A producer change breaks the saved 1TCD example

**Observed failure.** The [shared Python review bundle](README.md#shared-development-data)
was prepared at `0f5f743a`. Its hashes, Card pins and Deck snapshots
passed the supplied loader on the audited checkout. The stored 1TCD
Deck has snapshot `sha256:32e255d5984cfd5a256dfab1cd1c91b8dbc4ee4105687481f858c70d8c27e3ed`.
Both copies match P52270, and the Card supplies His96 and Glu168.
The deposited entry and coordinate file agree on revision 1.4, dated
2024-05-22. The declaration check passed for all four categories.

Run this from the checkout in the development environment. The code uses
the retained inputs, including the original coordinate file.

```python
from devtools.verify_shared_data import shared_data_root
from examples.researcher_review.start import load_inputs

folder = shared_data_root() / "validation/python-review-2026-12-30"
tc, human, ligands, deposit, model, molsys = load_inputs(folder)
query = deposit.query(molecular_system=molsys, coordinate_source=model)
rows = query.proteins.at_positions("active")
print(rows.group_indices(), [row["reason"] for row in rows])
print(query.proteins.site_table(site="active").placements())
print(deposit.cards[0].compare_constructs(deposit.tile()))
```

The first call returned an empty group list with four
`coordinate_declaration_mismatch` reasons. The site table returned four
unmapped placements. The inverse lookup of the four expected indices
returned four unmapped groups. The construct comparison raised
`ArgumentError` about the Tile differing from its source or revision.

| Input | Verified groups | Construct comparison |
| --- | --- | --- |
| Shared Deck with the installed reader | None | Rejected |
| Same Deck with its recorded producer string in an isolated diagnostic | 92, 164, 341, 413 | Verified |
| Fresh Deck and its JSONL round trip with the installed reader | 92, 164, 341, 413 | Groups verified |

**Cause.** Rebuilding the stored Tile from its own source records
changes only `relationships[0].derivation.sabueso_version`, the same
producer field in `derivation_applications[0]` and the resulting pin.
The captured label is `0.17.0+159.gcc0a1b7f`. The installed editable
label is `0.17.0+163.gd21c8605`. The [derivation builder](../sabueso/core/relationship_store.py)
uses the installed label. In an isolated process I substituted the
recorded label in memory for the comparison only. The original Tile
pin then matched exactly, the construct check passed and both forward
projections returned the expected groups. The original Deck pin held
throughout. This experiment establishes the cause for the public case.

**Scope and acceptance.** The [position projection](../sabueso/core/construct_query.py),
[construct reader](../sabueso/core/construct_comparison.py) and
[compound inventory](../sabueso/core/deposited_compounds.py) each
compare a rebuilt pin with the stored pin. The first two failures
were observed directly. The third is a risk to check with an
independently retained ligand-bearing entry. The current
[review test](../tests/core/test_python_researcher_review_offline.py)
prepares its own inputs under the running producer, so it passes.

1. Verify the exact original content and its pin. Reproduce known rule
   versions with their original producer context in a bounded verifier.
   Preserve the stored version and the original citation. Unknown
   rules need explicit handling.
2. Check the shared 1TCD kit, a fresh Deck, a saved ligand-bearing
   entry and one deliberately changed declaration. Require the same
   groups in both directions and retain rejection of altered records,
   foreign coordinates, ambiguous copies and inconsistent revisions.
3. Distinguish a failed reconstruction from a disagreement between
   actual coordinate declarations. Report the specific missing or
   incompatible input in Python and Jupyter.
4. Repeat the supplied task without modifying the original bundle.
   Keep the independent review pending until a participant performs it.

Track the structural regression under [#128](https://git.uibcdf.org/MolI/sabueso/issues/128)
and its effect on the review under [#23](https://git.uibcdf.org/MolI/sabueso/issues/23).

## 2. What works on the same inputs

The protein-wide affinity selection gave one Kd of 10.4 µM for
CHEMBL567076. BTS had two IC50 records of 33 µM, from ChEMBL and
BindingDB, both citing PMID 35189560. The site records cite 1SUX.
The capture gives no BTS Kd or Ki. The common PMID leaves experimental
independence unresolved. The isolated protein and molecular system
without the supporting entry gave two unassigned copies, as expected.

A [typed protein reading](../sabueso/core/protein_reading.py) over the
two supplied TIM Cards, with the supplied ligand Deck, retained 510
distinct TcTIM assay relationships, 493 ChEMBL and 17 BindingDB. The
human Card in this kit has no assay observations. The active positions
reopened as H96 and E168 on P52270 and H96 and E166 on P60174.
No residue map was supplied. The exact BindingDB citation
`SA_BindingDB_P52270_eb7f9c97ec1865a1` reopened with a PyUnitWizard
quantity of 33,000 nM. A second process outside the checkout imported the
JSONL into a new store with the expected digest and recovered the same
snapshot, positions, quantity and citation.

The [TTR check](TTR_LIGANDS_20261229.md#compare-the-deposited-protein-with-the-assay-sequence)
provides a second scientific case. Three of 30 tafamidis Kd records
have a supported variant for the 3TCT comparison. Both deposited
chains differ from the assay sequence at reference position 50.
The remaining 27 require separate support. The source records leave
the assignment of a measured Kd to a deposited copy open.

## 3. Where the API is growing

The 33 commits after the [December 28 review](GLOBAL_AUDIT_20261228.md)
increased the number of canonical properties by 11. The greatest
change in the Python workflow is the set of views over a retained
reading. The metrics count definitions and tracked files, with the
same method as the previous review. They describe navigation and
maintenance costs.

| Measure | December 28 | January 1 |
| --- | ---: | ---: |
| Canonical properties across Cards and Tiles | 97 | 108 |
| Direct property flags | 60 | 71 |
| Protein properties | 46 | 46 |
| Names in `sabueso.__all__` | 62 | 62 |
| Public definitions on Card / Deck / ProteinQueries | 96 / 47 / 43 | 97 / 47 / 45 |
| Public definitions on ProteinReading | Absent | 29 |
| Python files under sabueso | 1,206 | 1,252 |
| Lines in the bioactivities guide | 2,509 | 2,900 |
| Lines in the protein questions guide | Absent | 690 |

The 29 definitions include properties. Nine new protein reading and
position modules account for 2,582 lines. The last 33 commits changed
126 implementation files, 43 test files and 14 user documentation
files. The 174 commits since source tag 0.17.0 cover a wide development
interval. Maintain separate evidence for source changes, researcher
acceptance and a future installed release.

**Observed friction.** The [protein guide](../docs/content/user/protein_questions.md)
introduces a reading with ligand profiles and sites but omits the
canonical sequence needed by the later position and variant views.
The later examples create separate readings. The packet's declared
aspects and the supplemental property answers have distinct scopes.
In the audit, an identity packet carried four supplemental properties.
The packet kept its default ChEMBL constraint while the independent
profile answer contained both ChEMBL and BindingDB. The public
`summary()` shows property names and status but leaves the packet
scope and missing prerequisites to separate inspection.

**Next change.** Give each question a short route with the exact
input, the flags needed for capture, one example result, an explanation
of the unknowns and a path to its original claim. Make prerequisites
discoverable from the reading. Use the existing detailed answers,
tables and citation access. Test the examples from a clean interpreter
with the distributed inputs. Keep the participant tasks unchanged.
For a gap such as missing site support, show the exact request and
the count of eligible records before any acquisition.

## 4. Performance and provenance

The two-protein transfer example wrote 8,567,774 bytes of JSONL.
A single local run took about 6.5 s for capture, 3.5 s to save and
3.5 s to reopen. Three selections on the reopened reading took
0.58–0.59 s each, returning two, one and zero rows. These are
observations on a shared host. Establish a repeated baseline before
setting a budget or deciding to optimize.

The [assay reader](../sabueso/core/reading_assays.py) restores both
roles before selecting either role or a single form. [Citation recovery](../sabueso/core/reading_support.py)
checks each citation against the retained answers. These are candidates
for profiling a larger workload. Measure one form, a full target, repeated
source recovery and incremental ligand updates. Compare the same pins,
units, gaps and statement indices. Include the 3,052-row TTR capture and
a large target under [#19](https://git.uibcdf.org/MolI/sabueso/issues/19).
The current terms report explicitly leaves complete file redistribution,
acquisition traces and extra Deck metadata unassessed. Preserve these
limits when transferring a reading.

## 5. Development order and decisions still open

| Priority | Work | Acceptance |
| --- | --- | --- |
| 1 | Historical entry verification and precise diagnostics | Original 1TCD kit passes with the same pin. Negative controls still fail safely. |
| 2 | Python discovery and documentation | Three complete executable routes with their prerequisites, citations and limits. |
| 3 | Cross-version regression checks | Reopen a fixed earlier capture in a second process and repeat one real downstream use with the consuming team. |
| 4 | Measurement scope and reproducibility | Check one unresolved measurement against its original record. Preserve the distinction between a common article, a declared copy and independent support. |
| 5 | Workload and source access | Obtain repeated measurements before any cache, mirror or storage change. Use the existing large-target controls. |

The first three priorities can proceed remotely. The independent Python
and [Explorer](https://git.uibcdf.org/MolI/sabueso/issues/153) reviews
remain deferred. The account, licensing and provider terms questions
retain their own decisions. A new source needs a named user question
and a missing observation. The public PyUnitWizard 0.29.8 package and
build verification remain due under [#184](https://git.uibcdf.org/MolI/sabueso/issues/184)
for release qualification. Platform checks remain deferred.

## Audit scope

Forgejo showed 49 open issues and zero open pull requests. Seventeen
issues are partial recovery records, #132–#148. The [issue register](ISSUE_TRACKING.md)
distinguishes those from current implementation work. The checkout
matched the fetched main revision. Linux development used editable
Sabueso, MolSysMT `b4428219f`, PyUnitWizard `0185077` and Ackredit
`5dc8fc9` under Python 3.14. The editable distribution label can lag
the checkout.

The selected offline tests covered the Python review, positions, assays,
variants and constructs. All 44 passed. Collection alone found 12,660
offline cases. The property census, fixture delivery, source registry,
Card shape, schema, local governance and development dependency checks
passed. The shared inventory verified 26 bundles and 693 payload files.
The Card shape check reported the documented fixture truncations.
This audit covers automated checks and public inputs. Independent
interpretation, installed artifacts and the complete suite remain
separate qualification activities.
