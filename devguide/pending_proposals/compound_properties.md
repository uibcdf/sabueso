# Physicochemical properties of a small molecule

Review on 2026-12-28 and 2026-12-29 for [Sabueso #23](https://git.uibcdf.org/MolI/sabueso/issues/23).
The [registry](../sources/registry.yaml) now records three of the six
candidates in use and three under evaluation. The
[working example](../../examples/user_journeys/molecule_properties.py)
uses frozen public responses. The original review used public GET
requests. The subsequent implementation retained the August CSV and
checked public SMILES against PubChem.

## What a Card can answer today

| Question | Public reading and limits |
| --- | --- |
| Which compound? | Keep the supplied record, standard InChIKey, representations and source links. Check `pubchem_cid`, `chembl_id` and `chebi_id` independently. A chemical role is an annotation. It cannot establish a measurement. |
| What descriptors are reported? | `molecular_formula`, `molecular_weight`, `tpsa`, `hydrogen_bond_donors`, `hydrogen_bond_acceptors`, `rotatable_bonds` and `aromatic_rings` depend on the retained providers. Keep method-specific counts. Mass and area use PyUnitWizard. |
| How lipophilic? | `logp` preserves each reported method and its citations. [ChEMBL](https://chembl.gitbook.io/chembl-interface-documentation/frequently-asked-questions/drug-and-compound-questions) calculates ALogP for the parent. [PubChem](https://pubchem.ncbi.nlm.nih.gov/docs/glossary) calculates XLogP. The vincristine example retains 3.52 and 2.8 separately. Neither supplies measured logD at a specified pH. |
| How soluble? | `solubility` reads measured solute mole fractions. `molar_solubility` reads the concentration derived by [BigSolDB 2.0](https://zenodo.org/records/15094979) with solvent densities. Both need a supported CID and a snapshot. The original `LogS(mol/L)` is available through the [source reader](../../sabueso/tools/db/bigsoldb.py). Specify the basis before comparing logarithms. |
| Which experimental observations? | [The octanol/water reader](../SOURCE_ACCESS.md#experimental-octanolwater-readings) gives logD by pH, logPN and logPI by species and every reported pKa. [SAMPL7](../SOURCE_ACCESS.md#sampl7-pka) adds pKa means, SEM and strict lower bounds. |
| What about intrinsic and kinetic solubility? | [SAMPL7 estimates and OpenADMET measurements](#solubility-controls) have separate getters. |
| How much compound remained in buffer? | [Chemical stability](#chemical-stability-controls) gives the percentage of the test compound remaining at five hours in a specified buffer. |
| What clearance is reported? | [Liver microsomal CLint](#microsomal-clearance-controls) retains the species, reported units, original limits and blank cells. |
| Which transport and binding results? | [Caco-2 and free fraction controls](#transport-and-free-fraction-controls) cover Papp A to B, efflux ratio and three mouse preparations. |
| Which other assays or annotations? | Use the [compound readers](../SOURCE_ACCESS.md#compound-observations) for an exact ChEMBL molecule or a PubChem CID. |
| What remains open? | Step-specific dissociation constants, degradation rates and metabolic half-lives require separate source work if a question calls for them. |

The [caffeine fixture](../../temp_data/bigsoldb/caffeine_2_0.json) contains
103 rows, 14 distinct solvent labels and nine publication identifiers.
Fifteen rows report water. The inclusive interval 298–298.15 K keeps
rows [26581 at 298.00 K](https://doi.org/10.1016/j.fluid.2017.09.021)
and [30310 at 298.11 K](https://doi.org/10.1021/acs.jced.7b00065)
from different publications.
Keep both temperatures and both statements. The two concentration
readings reuse these observations. The original CSV supplies no pH,
solid form, experimental method or uncertainty for these rows.
An aqueous observation alone cannot establish intrinsic solubility.

## Where to look next

### First control for partition and distribution

The first reader uses the [experimental octanol/water collection](https://zenodo.org/records/13208946).
The deposit describes 225 entries. Its [August CSV](https://zenodo.org/records/13208946/files/LOGD_DATABASE_AUG24.csv?download=1)
contains 297 rows, 114 distinct name strings and 112 distinct literal
SMILES. Thirty-six SMILES have multiple pH strings. Even `7.4` and
`7.40` both occur. These counts measure different things. Keep every
row and numeric and original pH representations. Use 297 as the file
control and leave the meaning of 225 open until verified.

Read `logPN`, `logPI`, `pKa` and `logD` with their own references.
Keep neutral and ionized partition coefficients separate from the
distribution across species at the stated pH. Preserve the reported
method for each endpoint. One logD method and three pKa references are
blank. A pKa beside a logD cannot stand in for the pH of the experiment.
A SMILES match is a candidate for review. Establish the chemical form
and its source relationship before including a row on a Card.

Two items need source review before further interpretation. Row 1 gives
both pH and logD as `7.40`. Row 51 gives `1,13.26` for the logD reference.
Retain both exactly as published. Their intended interpretation has not
been independently established.

### Ionization controls

The [pKa reader](../DECISIONS.md#preserve-reported-pka-occurrences-2026-12-28)
keeps all 297 occurrences. Ibuprofen rows 30 and 139–141 give 4.91
and 5.2 respectively under the same codes `1,6,16`. For trimethoprim
the SMILES and 7.12 match across four rows. Row 63 says `Acid` and
lists `1,6,7,14`. Rows 67–69 say `Base` with an empty reference field.
Preserve the different labels without assigning the dissociating
species or treating repeated values as independent measurements.

For SAMPL7 1.1, joining the three [public tables](#reproduce-the-source-checks)
on the exact challenge ID links all 22 measurements to experimental
IDs 11–32 and the corresponding `_micro000` inputs. The
[logP input](https://github.com/samplchallenges/SAMPL7/blob/1.1/physical_property/logP/README.md)
identifies that challenge form. The pKa species remains unspecified.
The main CSV leaves the type of error unspecified. The
[macrostate table](https://github.com/samplchallenges/SAMPL7/blob/1.1/physical_property/pKa/analysis/macrostate_analysis/pKa_experimental_values.csv)
labels the values and errors as means and SEM. All 20 pairs agree
literally on joining by ID. SM28 (14) and SM33 (19) occur only in
the main measurements, with strict lower bounds `>12` and blank errors.
The [analysis README](https://github.com/samplchallenges/SAMPL7/blob/1.1/physical_property/pKa/analysis/macrostate_analysis/README.md)
mentions 22 measurements, so count the actual data rows. Keep the
numbers in [sirius_data.dat](https://github.com/samplchallenges/SAMPL7/blob/1.1/physical_property/experimental_data/sirius_data.dat)
outside this join. Their role remains unverified. For example, SM26
has 4.93 there and mean 4.91 in both CSVs.

The [method](https://escholarship.org/content/qt3k75582x/qt3k75582x.pdf#page=20)
identifies potentiometric titration with the Sirius T3. Experimental
IDs 16 and 25 (SM30 and SM39) have values extrapolated to zero
methanol. Retain the stated KCl concentration and leave ionic strength
and temperature unspecified. For SM25, SM35–37, SM42 and SM43, the two
SMILES strings differ even after `normalized_smiles`. Repeat this check
by comparing each linked macrostate `Isomeric SMILES` to the corresponding
logP `canonical isomeric SMILES`. Use the first for the pKa mean and
retain the other in the link.

On 2026-12-28 five public input strings were checked with PubChem PUG REST
`compound/smiles/{encoded_smiles}/cids/JSON`. SM26 and SM41 returned
14947392 and 86799056 respectively. SM28, SM33 and SM30 returned zero.
This leaves both bounds without an assigned CID in those checks. The
separate SM26 pKa query also returned CID 14947392. Preserve challenge
IDs, original inequalities and missing errors even where identity is unresolved.

### Chemical stability controls

For [SAMPL7 1.1](https://doi.org/10.5281/zenodo.5637494), join
`Molecule ID` to `SAMPL7 Molecule ID` and use the declared experimental
ID to locate the [author manuscript's Table 1](https://escholarship.org/content/qt3k75582x/qt3k75582x.pdf#page=35).
All 22 percentages for experimental IDs 11–32 agree with the CSV.
SM26 maps to 12 and reports 91.4%. The
[stability section](https://escholarship.org/content/qt3k75582x/qt3k75582x.pdf#page=19)
and [footnote b](https://escholarship.org/content/qt3k75582x/qt3k75582x.pdf#page=38)
identify the relative LC/MS peak area, 100 µM test concentration,
five-hour duration and simulated intestinal fluid without pancreatin.
The CSV labels the column pH 7.4. The protocol gives a buffer range
of 7.40–7.60 and reports room temperature. Keep both pH descriptions.
The [getter](../SOURCE_ACCESS.md#chemical-stability-in-buffer) leaves
numeric temperature and uncertainty unknown.

### Microsomal clearance controls

The [ExpansionRx v1 deposit](https://zenodo.org/records/21504733)
defines three liver microsomal CLint columns in mL/min/kg. The rat column
is specific to the raw dataset. Read the original table pinned below
and count each species independently, including zeroes and blank cells.
The [offline test](../../tests/core/test_microsomal_clearance_offline.py)
checks every data row, its column locators and separate assertion IDs.

| Column | Species | Positive | Zero | Strict upper bound | Strict lower bound | Blank |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| HLM CLint | Human | 4,363 | 179 | 265 | 15 | 2,796 |
| RLM CLint | Rat | 550 | 3 | 49 | 31 | 6,985 |
| MLM CLint | Mouse | 5,537 | 156 | 54 | 58 | 1,813 |

E-0017321 covers both inequality directions and a rat reading in one
row. E-0012213 has a numeric human zero. E-0017007, data row 3667,
reports `< 0.0` for both human and mouse. The cause remains unknown.
Keep those limits available for review under the [selection and review
rules](../DECISIONS.md#read-liver-microsomal-clearance-by-species-2026-12-28).
E-0001829 and E-0014119 have the same deposited structure. Their
human readings are 4.7 and 17.2 mL/min/kg and keep separate support.
The raw data provide no scaling method or matched metabolic half-lives.

### Transport and free fraction controls

The [ExpansionRx checks](../../tests/core/test_expansionrx_offline.py)
account for all 38,090 cells in the five remaining columns of the
[raw study](https://zenodo.org/records/21504733). The last column below
is a subset of upper bounds requiring review.

| Column | Numeric | Upper bounds | Lower bounds | Blank | Strictly below zero |
| --- | ---: | ---: | ---: | ---: | ---: |
| Papp A to B | 3,773 | 33 | 0 | 3,812 | 2 |
| Efflux ratio | 3,777 | 0 | 26 | 3,815 | 0 |
| MPPB | 1,756 | 14 | 0 | 5,848 | 10 |
| MBPB | 1,426 | 4 | 0 | 6,188 | 3 |
| MGMB | 431 | 1 | 0 | 7,186 | 1 |

For E-0014347 the numeric Papp is 25.09 in multiples of 10^-6 cm/s,
the ratio is 0.72 and the unbound percentages are 1.6, 2.82 and 3.3
for mouse plasma, brain and gastrocnemius muscle. See the
[identity and unit rules](../SOURCE_ACCESS.md#transport-and-free-fractions).
Use E-0011933, E-0012921 and E-0011246 for limits and E-0016461
for a reported zero.

### Solubility controls

[SAMPL7 1.1](https://doi.org/10.5281/zenodo.5637494) gives 22 intrinsic
solubility estimates. The [paper, table footnote c](https://escholarship.org/content/qt3k75582x/qt3k75582x.pdf#page=38)
attributes the values to the general solubility equation using melting
point and logP. The release notes mention logP and logD changes for SM41
and SM43 after a [corrigendum](https://doi.org/10.1016/j.ejmech.2021.113894).
Read the released solubility column as printed. No value is recomputed.
SM26 (experimental ID 12) reports 8.65E-02 mol/L. Source-only SM28 and
SM33 remain accessible despite their unresolved PubChem identities.

The stability cross-check also found two differences in the adjacent
intrinsic solubility estimates. Compare the [release CSV](https://github.com/samplchallenges/SAMPL7/blob/1.1/physical_property/experimental_data/Experimental_Properties_of_SAMPL7_Compounds.csv)
with [Table 1 of the author manuscript](https://escholarship.org/content/qt3k75582x/qt3k75582x.pdf#page=35).

| SAMPL7 ID | Experimental ID | Release 1.1 (mol/L) | Manuscript (mol/L) |
| --- | --- | --- | --- |
| SM27 | 13 | 8.71E-02 | 5.43E-02 |
| SM28 | 14 | 1.62E-02 | 1.62E-03 |

The [experimental data README](https://github.com/samplchallenges/SAMPL7/blob/1.1/physical_property/experimental_data/README.md)
attributes the SM28 correction to the corrigendum. The SM27 difference
remains unverified. Keep the reader scoped to the release.

The [ExpansionRx raw CSV](https://zenodo.org/records/21504733) has
7,298 numeric KSOL cells, 121 strict upper bounds, four strict lower
bounds and 195 blanks. E-0010600 reports < 1.56 µM. E-0014104 reports
> 100 µM and was available by exact ID despite a zero CID reply.
Rows 4 and 1211 have identical SMILES and different source IDs. The
former leaves KSOL blank and the latter reports 237 µM. Use both when
reporting coverage for CID 162754873. A CID alone cannot override a
graph mismatch, as illustrated by E-0001321 and CID 138650037.

For the pinned OpenADMET input, index by sorted uppercase letters
excluding H before calling MolSysMT on candidates. This index only
eliminates impossible matches. On 2026-12-28 the index agreed before and
after `normalized_smiles` on every one of the 7,618 OpenADMET and 22
SAMPL7 rows. All normalized successfully. The largest bucket contained
113 records. Only OpenADMET needs the prefilter. To repeat this check,
compare `_letters(text)` and `_letters(normalized_smiles(text))` in
[compound_tables](../../sabueso/core/compound_tables.py) for all native
SMILES including each SAMPL7 `_micro000` input. Check for failed
conversions separately. Exact normalized graphs and independent source
identity checks still govern assignment.

### Existing providers

- [ChEMBL's compound FAQ](https://chembl.gitbook.io/chembl-interface-documentation/frequently-asked-questions/drug-and-compound-questions)
  scopes its ChemAxon properties to releases 26–35. [Release 36](https://chembl.blogspot.com/2025/09/chembl-36-is-out.html)
  removed obsolete properties. None of the 276 [local release 37 records](../../temp_data/chembl/molecules.json)
  has `cx_logd`, `cx_most_apka` or `cx_most_bpka`. Preserve historical
  calculations with release and method. Confirm the parent and salt
  before combining descriptors with the weight of a complete record.
- ChEMBL 37 [assay CHEMBL5347209](https://www.ebi.ac.uk/chembl/api/data/assay/CHEMBL5347209.json)
  and [activity 25555739](https://www.ebi.ac.uk/chembl/api/data/activity/25555739.json)
  report logD = 1.24 for CHEMBL1800159. The pH 7.4 appears in the
  description. Both structured parameter lists are empty. Keep the
  description and leave structured pH unknown until separately verified.
  The [assay](https://www.ebi.ac.uk/chembl/explore/assay/CHEMBL5347209)
  has no relevant protein target. The [compound reader](../SOURCE_ACCESS.md#compound-observations)
  queries exact molecule IDs and retains tested and parent IDs, assay, document,
  relation, original and standardized values, page counts and truncation.
  The existing target reader alone cannot establish coverage.
- [PubChem PUG-View](https://pubchem.ncbi.nlm.nih.gov/docs/pug-view)
  can complement the computed descriptors with annotations. Retain
  the heading, original value, reference number, contributor and
  [per-source terms](https://pubchem.ncbi.nlm.nih.gov/docs/downloads).
  Restrict numeric projections to explicit units and basis. Keep text
  and qualifiers available for inspection. Avoid double counting an
  upstream dataset republished there.

### Complementary controls

| Source and depth of review | What to retain before exposing a getter |
| --- | --- |
| [IUPAC Digitized pKa v2.4a](https://github.com/IUPAC/Dissociation-Constants) · header and documentation | Retain `unique_ID`, original names, structure translation, `pka_type`, dissociation step, species, acidity label, explicit bounds, `T`, `original_T`, cosolvent, pressure, method code, assessment, remarks and reference. Keep pKaH, pKa and pKb distinct. Verify the structures and resolve the code tables. Quality categories remain qualitative. Use a versioned opt-in input subject to CC BY-NC 4.0 and the specified attribution. |
| [SAMPL7 1.1](https://github.com/samplchallenges/SAMPL7/blob/1.1/physical_property/experimental_data/Experimental_Properties_of_SAMPL7_Compounds.csv) · experimental CSV and identifiers | Keep the [ionization controls](#ionization-controls), logP, logD at pH 7.4 and separate error columns. Keep the [exposure time](#chemical-stability-controls) specific to buffer stability. Keep intrinsic solubility and permeability separate. |
| [OpenADMET ExpansionRx](https://zenodo.org/records/21504733) · full raw CSV | 7,618 molecule labels. Kinetic solubility has 121 upper bounds and four lower bounds. LogD has 22 lower bounds. Retain those bounds and incomplete rows. The CSV has no pH column. Bind any protocol separately. Separate human, mouse and rat microsomal clearance and keep the original unit basis. |
| [MixtureSolDB v3](https://zenodo.org/records/18660057) · full CSV and companion tables | Store both solvent identities in order, their initial fractions, mole or mass basis, temperature, solute and article. A pure-water filter must exclude water-containing mixtures. |
| [SangsterLogP](https://www.nature.com/articles/s41597-026-07357-2) · methods and [primary sheet](https://zenodo.org/records/19387552) | Keep observed lipophilicity, curated logP, adjustments and references distinct. A predictor's dispersion cannot supply experimental uncertainty. |

Define stability by its observable. For example,
[CHEMBL923333](https://www.ebi.ac.uk/chembl/api/data/assay/CHEMBL923333.json)
is a human liver microsome assay. Its [activity 2040079](https://www.ebi.ac.uk/chembl/api/data/activity/2040079.json)
reports clearance per gram. A clearance, half-life and percentage
remaining have different dimensions. Retain time, temperature, medium,
biological preparation and normalization basis where supplied.
Chemical degradation also needs the exposure conditions. Missing
conditions narrow comparison even if the numeric result is known.

### Additional source decisions

Reviewed on 2026-12-29. These three entries remain searchable in the
registry at `evaluating`. The review is complete for the current questions.
None requires a new default acquisition. See the [TcTIM screen](../GLOBAL_AUDIT_20261229.md#where-could-additional-measurements-come-from).

- **IUPAC.** The [v2.4 tag](https://github.com/IUPAC/Dissociation-Constants/tree/v2.4)
  describes the v2.4a data. The authors report 24,211 rows and 10,626
  distinct InChIs. This review covered documentation and terms without
  independently counting those rows. Defer a reader until there is a
  permitted, explicit use requiring individual ionization steps. Check
  [the attribution and CC BY-NC 4.0 terms](https://doi.org/10.5281/zenodo.7236452),
  structure translations, method codes and bibliography at that time.
- **MixtureSolDB.** [Version 3](https://zenodo.org/records/18660057)
  has 146,296 binary rows and 28,870 pure endpoints. Across the
  175,166 rows, 91,463 give mass fractions and 83,703 mole fractions.
  Every pair sums to one within 0.00001. The 139 solvent labels need
  both companion tables (14 abbreviations and 133 boiling-point rows).
  There are 810 literal solute SMILES, 803 nonempty CIDs and 522 rows
  without CID. Caffeine has 489 mixture rows and 106 endpoints.
  Revisit for a binary-solvent question with explicit composition.
- **SangsterLogP.** [Version 1](https://zenodo.org/records/19387552)
  has 23,520 entries in the first sheet. Exclude the two comparison
  sheets. There are 7,964 recommended entries, 14,104 method labels,
  9,501 pH entries and 5,025 temperatures. Compare `Lipophilicity`,
  `logP` and `Adj pH` separately. A recommendation flag cannot establish
  measurement conditions. Review the six recommended TcTIM candidates
  first if an experimental logP question warrants integration.

Both Zenodo releases specify CC BY 4.0. The following SHA-256 checks
identify the reviewed files. They remain available at the cited releases.

| File | SHA-256 |
| --- | --- |
| MixtureSolDB.csv | `be72940b1d9ba03eacf142cfb26e774b658617dbf8fefb3cfb96f27c4da5e51d` |
| solvent_abbreviation_legend.csv | `20bf333bc486e1cee0a08906036fd90a72b93da02db196ec9c0ef570288597ec` |
| solvent_boiling_point.csv | `73538595e49b3f4776b703c229bb2d63a92eb96546f2bee83ca13378e3964689` |
| Datasets.xlsx | `a5f998a690ff48d820afe11b23d2522e95ff11764f6d13c773749750f3ea8d42` |

## Reproduce the source checks

Read the complete bytes before parsing CSV. The checks used UTF-8
with BOM handling, one header row and no deduplication. Count distinct
source strings before normalizing. Count inequalities after trimming
leading whitespace. Keep the trailing space in SAMPL7's `logP ` header
in the native record.

| Public file | SHA-256 |
| --- | --- |
| [LOGD_DATABASE_AUG24.csv](https://zenodo.org/records/13208946/files/LOGD_DATABASE_AUG24.csv?download=1) | `59a59269a4c4fd525525bbe2b8026e6d61abad894fcb6ed1b581e98189c2d0b7` |
| [Experimental_Properties_of_SAMPL7_Compounds.csv](https://raw.githubusercontent.com/samplchallenges/SAMPL7/1.1/physical_property/experimental_data/Experimental_Properties_of_SAMPL7_Compounds.csv) | `c45684d72dc095b2d999d98f5035849c80ae3ccf75c083d763e20a1015cb4121` |
| [experimental_ID_and_SAMPL7_molecule_ID_table.csv](https://raw.githubusercontent.com/samplchallenges/SAMPL7/1.1/physical_property/experimental_data/experimental_ID_and_SAMPL7_molecule_ID_table.csv) | `519195d86dd4024f8faf6a0e8fe2275c719cf147c7bcf984b923384b3fd24a49` |
| [molecule_ID_and_SMILES.csv](https://raw.githubusercontent.com/samplchallenges/SAMPL7/1.1/physical_property/logP/molecule_ID_and_SMILES.csv) | `69b568a074fdd6be32e4bc17760e95bedad24610ae9816743a6ee8e82ef4b840` |
| [pKa_experimental_values.csv](https://raw.githubusercontent.com/samplchallenges/SAMPL7/1.1/physical_property/pKa/analysis/macrostate_analysis/pKa_experimental_values.csv) | `afea85a0a5b28cbba0acd152178a841c14db7e0f4dd1de67fed52172e978fcfc` |
| [expansion_data_raw.csv](https://zenodo.org/records/21504733/files/expansion_data_raw.csv?download=1) | `f674ec74cca1146bc386f832a32d4b8d921d3c312f92cb436cc005901c724a3c` |

The Zenodo deposits above declare CC BY 4.0 for the reviewed datasets
except [IUPAC](https://api.datacite.org/dois/10.5281/zenodo.7236452).
Check `rightsList` on each DataCite DOI before fixture admission.
[SAMPL7](https://github.com/samplchallenges/SAMPL7#license) assigns
CC BY 4.0 to its data. Linked publications retain their own terms.

## Acceptance order

1. Implemented the pinned local and online octanol/water readers.
   [Regression controls](../../tests/core/test_partition_distribution_offline.py)
   cover native row identity, matching graph and CID, ambiguous replies,
   unknown methods, file integrity and original rows.
2. Implemented logD selection, separate logPN and logPI readings and
   row-level pKa with explicit unknowns and preserved reference codes.
3. Implemented the [solubility controls](#solubility-controls) with
   separate definitions, original units, missing values and strict bounds.
4. Implemented [chemical stability](#chemical-stability-controls) with
   a separate protocol citation.
5. Implemented the [SAMPL7 pKa controls](#ionization-controls) and
   [microsomal clearance](#microsomal-clearance-controls).
6. Verified [transport and free fractions](#transport-and-free-fraction-controls)
   across the census, getter, shortcuts, stored Cards and direct inputs.
   Added the [ChEMBL and PubChem readers](../SOURCE_ACCESS.md#compound-observations)
   and recorded the [three source decisions](#additional-source-decisions).
7. Pause the expansion here. The [TcTIM audit](../GLOBAL_AUDIT_20261229.md)
   identifies where a concrete scientific question still lacks support.
