# Which affinity and which site for human transthyretin?

On 2026-12-29 the second [ligand comparison](GLOBAL_AUDIT_20261229.md)
for [Sabueso #23](https://git.uibcdf.org/MolI/sabueso/issues/23) found
**1,073 tested identities, 99 with a site link**. Among the 111 with
a Kd reported as an equality, 47 had a site link. The link connects
the chemical form to a reported site. It cannot place an experiment
at that site.

## Reproduce the comparison

Use the [shared development inputs](README.md#shared-development-data)
from the checkout root in `MolI_dev@3.14`.

```bash
python devtools/verify_shared_data.py
python examples/user_journeys/ttr_ligands.py "$SABUESO_DATA_ROOT/sources/ttr-ligands-2026-12-29/ttr.sqlite"
```

The [example](../examples/user_journeys/ttr_ligands.py) replays a copy
of 478 successful responses. The archive includes URLs, request and
content digests, timestamps and source references. Its sibling README
records attribution, licences and the replacement of a failed lookup.
The SQLite SHA-256 is
`653b3410330ab5b54e60cdf6a36bea47de1a0239d9fb5b14f7f865971340c10a`.
With sockets blocked, both the protein Card and the 1,446-Card ligand
Deck reopened with identical references. Comparing the tables before
and after saving also reproduced the rows and their explanations.

## What was counted?

[UniProt P02766](https://www.uniprot.org/uniprotkb/P02766/entry)
version 277 listed 462 PDB entries. We requested the
[PDBe-KB aggregate](https://www.ebi.ac.uk/pdbe/graph-api/uniprot/ligand_sites/P02766)
and detailed RCSB records for [3TCT](https://www.rcsb.org/structure/3TCT)
alone. The latter supplied no entry affinity. The Deck includes tested
forms, declared parents and site components.

- [ChEMBL 37](https://www.ebi.ac.uk/chembl/explore/target/CHEMBL3194)
  supplied 3,366 rows. The direct selection retained 2,374. Inspect
  the other 992 mapped assignments with `card.bioactivities(include_indirect=True)`.
- [BindingDB](https://www.bindingdb.org/) returned 690 rows, including
  12 exact repeats. The Card carries 678 distinct relationships.
  The archive retains the original response.
- Of 3,052 direct assay rows, 896 have a site link, 2,138 lack a link
  within this scope and 18 retain only their provider identity. Ten
  monomers had no UniChem match and 138376 had two candidates. Expect
  partial coverage warnings. An additional 152 profiles have site
  observations only.

| Endpoint | Direct rows | Equality rows | Anchored identities with equality | Of these, with site |
| --- | ---: | ---: | ---: | ---: |
| Kd | 322 | 313 | 111 | 47 |
| Ki | 57 | 50 | 24 | 13 |
| IC50 | 664 | 559 | 318 | 39 |
| EC50 | 125 | 69 | 39 | 10 |

The endpoint sets overlap. A single numeric equality excludes ranges,
limits and unknown values. Distinct experiments cannot be counted
from these numbers.

## Follow tafamidis from an assay to a structure

The full key `TXEIIPDJKFWEEC-UHFFFAOYSA-N` joins CCD 3MI, CHEMBL2103837
and BindingDB 50197883. Tafamidis meglumine (CHEMBL2105675) keeps a
different key and has no site link in this reading.

1. Select `ligand_ref="pdb.ligand:3MI"`, `category="assay"` and
   `endpoint="Kd"` in the [profile table](../docs/content/user/bioactivities.md#which-kd-describes-my-ligand).
   The 30 rows give 15 cross-source pairs with the same value, article
   and chemical key, spanning ten PubMed IDs. Keep both source records.
2. Read the descriptions. [PMID 27020050](https://pubmed.ncbi.nlm.nih.gov/27020050/)
   distinguishes the [first site at 9.3 nM](https://www.ebi.ac.uk/chembl/api/data/activity/16761942.json)
   and the [second at 274 nM](https://www.ebi.ac.uk/chembl/api/data/activity/16761939.json).
   Two other rows describe a TTR–amyloid peptide complex
   ([2,800 nM](https://www.ebi.ac.uk/chembl/api/data/activity/19263637.json)
   and [1,050 nM](https://www.ebi.ac.uk/chembl/api/data/activity/19263640.json)).
   These descriptions need human review before pooling any values.
3. Inspect `rows.explain()["assay_context"]`. Three ChEMBL records
   carry V50M while their descriptions use V30M. Keep both labels.
   The other 27 rows have no structured label. Some descriptions
   explicitly mention wild type.
4. Read the three site observations separately. The PDBe-KB aggregate
   covers ten entries and includes Thr138 through 6E6Z alone. Each
   RCSB 3TCT ligand instance (C and D) lists positions 33, 35, 37, 74,
   126, 128, 130, 137 and 139 on the protein axis. Neither source
   assigns the first or second Kd to a particular deposited copy.

## Check the assay sequence

The January 1 replay uses the same archive and the focused Deck.
Run `python -m examples.user_journeys.ttr_variants` from the checkout.
The three labelled Kd records all retain P02766 isoform 1 in the
ChEMBL assay. Each 147-residue sequence differs from the captured
UniProt sequence at residue 50 alone. UniProt VAR_007554 specifies
V to M. Chain PRO_0000035755 covers 21–147. The corresponding chain
label is V30M, which is also present in each original description.

| ChEMBL assay | Activity ID | Description detail |
| --- | ---: | --- |
| CHEMBL4833467 | 23263056 | Isothermal titration calorimetry |
| CHEMBL5375281 | 25666926 | N-terminal hexa-histidine tag and expression in E. coli |
| CHEMBL5549067 | 25987488 | ITC analysis |

The other 27 Kd records comprise 12 ChEMBL rows without a structured
variant and 15 BindingDB rows without this sequence field. The same
check across all 3,052 direct measurements gives 615 V50M and 25 V142I
sequence matches. V142I corresponds to V122I in the chain and to
VAR_007600. The counts refer to individual records. Check tags,
partners and experimental conditions separately.

## Compare the deposited protein with the assay sequence

The [January 2 UTC supplement](README.md#shared-development-data)
contains a separate RCSB entry request and the no-atom PDBML header.
The entry graph matches the original TTR batch response. Both identify
3TCT revision 1.2 dated 2023-09-13. The original batch alone lacks the
header required for construct comparison. Run
`python -m examples.user_journeys.ttr_constructs` with both archives.

| Chain | Construct span | UniProt span | Observed reference interval | 3MI instance |
| --- | --- | --- | --- | --- |
| A | 1–127 | 21–147 | 31–145 | C |
| B | 1–127 | 21–147 | 31–144 | D |

The three labelled Kd records give 200, 260 and 138 nM in the order
of the preceding table. Each provider sequence differs from both
deposited chains only at reference position 50 within the mapped span.
At construct position 30 the deposit has valine and the assay sequence
has methionine. The deposited scheme reports both residues as observed.
The contact records assign nine positions to each ligand instance on
its corresponding protein chain. The sequence check uses the entry
declarations and the scheme. The assignment of an experimental Kd to
a deposited copy would require a separate source statement.

## Compare the assay descriptions

With the selected Kd table, run `kd.review_assays(pubmed=27020050)`
and `kd.review_assays(pubmed=32124607)`. Each returns two ChEMBL
descriptions and two separate BindingDB observations without text.
The [wording comparison](SOURCE_ACCESS.md#reviewing-the-measured-interaction)
marks the site order in the first paper and the peptide ranges 12–28
and 1–42 in the second. All 15 ChEMBL Kd rows for tafamidis have
type B, relationship D and confidence score 9. All their assay
parameter lists are empty. These fields cannot distinguish the
interactions on their own.

On the full capture, the two tables returned matching review fields
for all 3,052 relationship IDs, including after reopening. The 2,374
ChEMBL rows have text. The 678 BindingDB rows have none in this route.
The December 31 replay checked both tables by relationship ID. All
3,052 rows agree on the reported number, unit, source text, result
status and citation. For 534 numeric readings outside the supported
conversions, both tables report `unsupported_unit`. The example checks
each number and unit against the original activity assertion. These
include 45 free energy readings in kcal/mol and 288 activity indices
without a stated unit. The review keeps `reported_value`,
`reported_unit` and `source_readout` with an empty normalized value.

## Read only the tafamidis profiles

With the protein Card already available, the example replays one
UniChem lookup for `bindingdb:50197883`. That record links the tested
form to `chembl:CHEMBL2103837` and `pdb.ligand:3MI`. The original
ChEMBL and CCD requests used batches. This single request supplies
one identity assertion. The full Deck supplies three.

```python
with archive.replaying():
    chosen = sab.ligand_deck(
        card, structure_ligands=None, ligand_refs="bindingdb:50197883"
    )
kd = card.ligand_profile_table(
    ligand_deck=chosen, ligand_ref="pdb.ligand:3MI", category="assay", endpoint="Kd"
)
```

All 30 rows retain the same assay and site statements, citations and
comparison context. The profile indices and coverage describe the
selected Deck. When the full Deck is available, filter it by the
anchored Card ID to preserve its original pin and all three identity
assertions without a new request. The example verifies both routes.
The two 3TCT instances reopen from one source assertion using the
individual ligand asym IDs C and D.

## Identity checks exposed by the replay

Two monomers (408980 and 50301375) returned the same complete UniChem
compound 51144 at different times. The [intake](SOURCE_ACCESS.md#select-a-bindingdb-monomer)
now preserves both requests while mapping that compound once. Altering
the compound under that UCI still raises a conflict.

Conversely, [activity 23262935](https://www.ebi.ac.uk/chembl/api/data/activity/23262935.json)
and BindingDB 13216 share a Kd of 3,100 nM and PMID 34547896. The ChEMBL
form includes water. The BindingDB key agrees with its declared parent
CHEMBL1421. The tested forms remain separate.
