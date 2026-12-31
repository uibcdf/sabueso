# Test fixtures: sources, versions and licences

## Human TIM component identities

`tim_comparison/pdb_ccd/{BR,CA,DXX,IPA,K,NA,PO4}.json` contains the
seven original [RCSB PDB REST chemical component](https://data.rcsb.org/rest/v1/core/chemcomp/DXX)
responses retrieved on 2026-12-31 UTC. Replace the final code in the URL
with the file stem. Component revisions are in `chem_comp.pdbx_modified_date`.
Credit RCSB PDB and the wwPDB Chemical Component Dictionary, CC0 1.0
under the [RCSB usage policy](https://www.rcsb.org/pages/usage-policy).
The [delivery inventory](../devguide/sources/fixture_delivery.json) records
the SHA-256 of each original.
Keep these additional records separate from the earlier partial capture.

## TcTIM activity properties

`assay_context/CHEMBL5834.json` contains the 493 activity IDs and their
complete `activity_properties` lists from the [ChEMBL 37 target response](https://www.ebi.ac.uk/chembl/api/data/activity.json?target_chembl_id=CHEMBL5834&order_by=activity_id&limit=1000)
on 2026-12-29 UTC. Credit ChEMBL, EMBL-EBI. This projection is distributed
under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
All other projected fields matched the earlier fixture. The example
checks the SHA-256 of the complete new target record after restoring the
lists. File SHA-256 `dcaa9323d4bfacb3ebe38796153b78e2ffa3f604d6bc29e3f9f53ae5c60987c2`.

## Intrinsic and kinetic solubility

All five original CSVs were downloaded unchanged on 2026-12-29 UTC.
The data are distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

- Teresa Danielle Bergazin and colleagues, [SAMPL7 1.1](https://doi.org/10.5281/zenodo.5637494),
  [data licence](https://github.com/samplchallenges/SAMPL7#license).
  The [measurements and identifiers](https://github.com/samplchallenges/SAMPL7/tree/1.1/physical_property/experimental_data)
  and the [logP challenge input](https://github.com/samplchallenges/SAMPL7/blob/1.1/physical_property/logP/molecule_ID_and_SMILES.csv)
  provide the source rows and correspondence. The [macrostate table](https://github.com/samplchallenges/SAMPL7/blob/1.1/physical_property/pKa/analysis/macrostate_analysis/pKa_experimental_values.csv)
  declares the 20 pKa means, their standard errors and assay SMILES.
  See [Francisco et al.](https://doi.org/10.1016/j.ejmech.2021.113399)
  for the general solubility equation, stability and titration methods.
- Jon Ainsley and colleagues, [OpenADMET-ExpansionRx blind challenge data v1](https://zenodo.org/records/21504733).
  The [raw table](https://zenodo.org/records/21504733/files/expansion_data_raw.csv?download=1)
  retains strict inequality signs. The deposit states the unit of KSOL.

[PubChem](https://pubchem.ncbi.nlm.nih.gov/), National Library of Medicine,
provided the original PUG REST compound property responses and SMILES
identifier lists on 2026-12-29 UTC. The file `structures.json` packages
the decoded lists with their exact public query strings. The five CID
responses retain their original bytes. These computed properties and
identifier lists follow the [NLM policy](https://www.ncbi.nlm.nih.gov/home/about/policies/).

| File | Bytes | SHA-256 |
| --- | --- | --- |
| `solubility/Experimental_Properties_of_SAMPL7_Compounds.csv` | 2100 | `c45684d72dc095b2d999d98f5035849c80ae3ccf75c083d763e20a1015cb4121` |
| `solubility/expansion_data_raw.csv` | 686791 | `f674ec74cca1146bc386f832a32d4b8d921d3c312f92cb436cc005901c724a3c` |
| `solubility/experimental_ID_and_SAMPL7_molecule_ID_table.csv` | 241 | `519195d86dd4024f8faf6a0e8fe2275c719cf147c7bcf984b923384b3fd24a49` |
| `solubility/molecule_ID_and_SMILES.csv` | 1137 | `69b568a074fdd6be32e4bc17760e95bedad24610ae9816743a6ee8e82ef4b840` |
| `solubility/pKa_experimental_values.csv` | 2251 | `afea85a0a5b28cbba0acd152178a841c14db7e0f4dd1de67fed52172e978fcfc` |
| `solubility/pubchem/138650037.json` | 946 | `d1c832a2fdaa2f55d9c760a32176be1f4798d79363fcef6bd0dd67898b0196fc` |
| `solubility/pubchem/14947392.json` | 640 | `4ea6042a65d8221369418ce1ce495c0cff2d7f19ca7586125e207da089592a7f` |
| `solubility/pubchem/162754873.json` | 934 | `fcdab384269aaa5d62869475741a5b7c2beb3a93b1e7b40e7439d45da9849723` |
| `solubility/pubchem/162755169.json` | 683 | `b6ed750bc6cf6d2d6901d8336adc003adcc8931e6dcea2fb80a1b650d5b5705a` |
| `solubility/pubchem/97618792.json` | 632 | `74d47b88db08e8f0ae923934295ce0495eae9cc1d6e012a3e64b91993f40fadf` |
| `solubility/pubchem/structures.json` | 1495 | `e24a5a17366e2b929c6595a000dae5af033d9387798ef9c3cd42c41bf8a45336` |

## Trimethoprim pKa control

The [PubChem compound record](https://pubchem.ncbi.nlm.nih.gov/compound/5578)
and two PUG REST identifier lists were retrieved on 2026-12-29 UTC
(December 28 in Mexico City). The property response retains its original
bytes. `structures.json` wraps the decoded responses for the literal
and normalized SMILES from the [August CSV](#experimental-octanolwater-readings-and-compound-identities).
Credit PubChem, National Library of Medicine. These computed properties and
identifiers follow the [NLM policy](https://www.ncbi.nlm.nih.gov/home/about/policies/).
The pKa and acid/base labels come from the attributed CSV below.

| File | Bytes | SHA-256 |
| --- | --- | --- |
| `ionization/pubchem/5578.json` | 656 | `b511437ea8af18dff8d950f1275d43a364551f1a5b84bc9dba2eabbc3d13981b` |
| `ionization/pubchem/structures.json` | 447 | `3ba3358353f42dafcb4a7c98ae13189701c7e0990fccaf07b2dd1ced42b58b28` |

## Experimental octanol/water readings and compound identities

Esteban Bertsch, Sebastian Suñer, Silvana Pinheiro and William J. Zamora,
[Experimental n-octanol/water Partition/Distribution Coefficients Database for Small Molecules](https://doi.org/10.5281/zenodo.13208946),
Zenodo, 2024-08-04. The CSV is unchanged and distributed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The deposit requests
citation of [Bertsch et al., ChemPhysChem 24, e202300548 (2023)](https://doi.org/10.1002/cphc.202300548).
All files here were retrieved on 2026-12-28 UTC.

[PubChem](https://pubchem.ncbi.nlm.nih.gov/), National Library of Medicine,
provided the PUG REST compound property responses for CIDs 243 and 3672 and
the SMILES identifier lists. The two property responses retain their original
bytes. `structures.json` packages four decoded identifier lists, keyed by the
original and normalized SMILES of each compound. These computed properties
and identifier lists follow the [NLM policy](https://www.ncbi.nlm.nih.gov/home/about/policies/).
Other depositors' terms can apply to other records.

| File | Bytes | SHA-256 |
| --- | --- | --- |
| `partition_distribution/LOGD_DATABASE_AUG24.csv` | 38074 | `59a59269a4c4fd525525bbe2b8026e6d61abad894fcb6ed1b581e98189c2d0b7` |
| `partition_distribution/pubchem/243.json` | 554 | `f8d8dc980936191f205a015178290fe4db9712e2395ecc48fc88eb7f990b8a81` |
| `partition_distribution/pubchem/3672.json` | 619 | `fc9ed5fe9cd6bcfc47d1ed7b96feb70e9f96b939ac3d4114ebf8c05cd9801dad` |
| `partition_distribution/pubchem/structures.json` | 725 | `6ad858ee40626d78fd4711a46ac142c5d9fbfbbc7ebff66d5e499d2b018ba00d` |

## RCSB entry measurements

The [RCSB GraphQL API](https://data.rcsb.org/graphql) returned the two
revision 1.4 entries on 2026-12-28 at 02:52:36 UTC. The fixture files hold
the complete decoded `data.entry` projections of Sabueso's single-entry
query in compact UTF-8 JSON with a final newline. Credit RCSB PDB,
wwPDB and the depositors under the [RCSB API policy](https://www.rcsb.org/pages/usage-policy).
The BTS annotation in [1SUX](https://www.rcsb.org/structure/1SUX)
credits [BindingDB](https://www.bindingdb.org/rwd/bind/info.jsp).
The annotation in [1TCD](https://www.rcsb.org/structure/1TCD) is null.
Earlier projections, the archive headers and the coordinates stay unchanged.

On 2026-12-29 UTC the same API returned the seven PDB entries listed
by UniProt P52270 in one batch. The five additional files below retain
each complete decoded entry with sorted keys, compact UTF-8 encoding
and a final newline. Each of these five has a null binding-affinity
field. 1TCD, 2V5B and 3Q37 have null nonpolymer lists. The two prior
files remain in use. Their component sets and entry revisions agree
with the new responses. Preserve the older incomplete fixture directory
for testing missing entry responses.

| File | Bytes | SHA-256 |
| --- | --- | --- |
| `rcsb_affinity/rcsb/1SUX.json` | 27543 | `ce3e2a36ebc428632cb9b5927123d9d27165fbe1ba8203cfe5014094b4891682` |
| `rcsb_affinity/rcsb/1TCD.json` | 17758 | `f4db2ecdc2f47f170258ac6090c01432c17b49c309b72c788993c2d28c44c413` |
| `rcsb_affinity/rcsb/1CI1.json` | 22707 | `2c58206de19e4cd0914441504221fedc6f75f9ea66ceffc854377d97ef2ac343` |
| `rcsb_affinity/rcsb/2OMA.json` | 32505 | `8d5b7f5e9ce9d8b4286eced3ca5c48ad5bb5ae6fa5704d5a4ab8bd065d0836d5` |
| `rcsb_affinity/rcsb/2V5B.json` | 11146 | `7bc56b89f8a257a347f87a52f6aad6fc44e461791c7d8c9cc4279c5a2ae383e0` |
| `rcsb_affinity/rcsb/3Q37.json` | 30088 | `2062187b42a868713b4125e0fe7c2b17138f3039047b31129149c6d6949d53eb` |
| `rcsb_affinity/rcsb/4HHP.json` | 19956 | `713e34f654b2c6dca75ca7f131e033816fbcce453d3cd49e44c7d9117d48c2a9` |

## UniProt reference for SIGNOR activity statements

`signor/uniprot/P31749.json` is the original public
[UniProtKB P31749 response](https://rest.uniprot.org/uniprotkb/P31749.json)
obtained on 2026-12-28 UTC, entry version 275 and sequence version 2.
Credit the UniProt Consortium under [CC BY 4.0](https://www.uniprot.org/help/license).
The 234233 bytes have SHA-256
`e65f4adc4e265658bfc3b1987102667de5dc5e92b951e72a34992009d8b1bd34`.
This reference supplies the accession and taxon for the independently
captured SIGNOR rows listed below.

## Rhea reactions and ChEBI participant records

The public responses in `rhea/` were obtained on 2026-12-16 UTC.
Numbered files contain original [Rhea SPARQL](https://sparql.rhea-db.org/sparql)
responses for the respective reaction IDs, release 2026_04, using the
[participant query](../sabueso/mappings/rhea.py). Credit Rhea, SIB Swiss
Institute of Bioinformatics, [Bansal et al.](https://doi.org/10.1093/nar/gkab1016),
[CC BY 4.0](https://www.rhea-db.org/help/license-disclaimer).
The two `chebi-` files are original single-accession POST responses from
[ChEBI 2.0](https://www.ebi.ac.uk/chebi/backend/api/public/compounds/),
EMBL-EBI, [CC BY 4.0](https://www.ebi.ac.uk/chebi/about). Their
identifiers refer to the charged forms stated in the Rhea record.

| File | Bytes | SHA-256 |
| --- | --- | --- |
| `10136.json` | 8418 | `c28fdfad1a7b8da94542abbc21aea478939a82abaa6f6693893605d6055b0ae7` |
| `10192.json` | 14708 | `62240fd4a3a613a9aaa9d48b8e95378aedae31bba88d4123d226bd41598a23cc` |
| `17989.json` | 10268 | `e17535ccea99291e8d050fd98c22d72cc626d356038071e1f5373530247c0731` |
| `18585.json` | 4438 | `643ac27e413af9d2675709faaaa66ca6828397afd85b6ffcd0768a6288388598` |
| `18586.json` | 4472 | `9a08bedc82c33af7e6c50d2c6fe0a91c7ab776bdf2d0bb9b9eeef8687272b83f` |
| `18587.json` | 4472 | `46fa128af6a7c512378ba1226f746e102ae8c484172646374cd45267ed601376` |
| `18588.json` | 4500 | `aa494013f2c64df80387af914ba4592bff64e37da310b34035b963e24c4c85ee` |
| `chebi-57642.json` | 4322 | `ea9f0b9ef75602d8b46635288a4403956d5424a791da2175a02e30e5803f7a02` |
| `chebi-59776.json` | 2370 | `70290f2c7cd500ffb3abb0d7767088a1e14a651c4890aeb0f910ae3d8f51118c` |

### TcTIM comparison with conjugate acids and tested forms

Two **projected** responses downloaded on 2026-12-16 UTC supplement
the original Rhea controls. Each uses the fields retained by its source
client, reserialized as a Sabueso fixture. The older molecule inventories
remain unchanged.

- `rhea/chebi/compounds.json` contains the ChEBI 2.0 results for
  [CHEBI:29052](https://www.ebi.ac.uk/chebi/CHEBI:29052) and
  [CHEBI:16108](https://www.ebi.ac.uk/chebi/CHEBI:16108). The projection
  keeps outgoing relations. Credit ChEBI, EMBL-EBI,
  [CC BY 4.0](https://www.ebi.ac.uk/chebi/about).
- `rhea/chembl/molecules.json` contains
  [CHEMBL5172018](https://www.ebi.ac.uk/chembl/api/data/molecule/CHEMBL5172018.json)
  from ChEMBL 37. The projection omits the molfile. Credit ChEMBL,
  EMBL-EBI, [source terms](https://chembl.gitbook.io/chembl-interface-documentation/about).
  This data file remains under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).

| File | Bytes | SHA-256 |
| --- | --- | --- |
| `rhea/chebi/compounds.json` | 7562 | `efdfcf59f3b6b782c0a98f7c4b8f3587878d99a3ab98fdcc1b7311a0913a3776` |
| `rhea/chembl/molecules.json` | 1060 | `2bb228ffcc45484cffd20ea11a1ca75c92b649b3bb94e4a074802a5bf305fc1d` |

## Versioned PDBML

The three `rcsb_versions/` files preserve the original gzip responses
from the RCSB PDB mirror of the [wwPDB versioned archive](https://www.wwpdb.org/ftp/pdb-versioned-ftp-site).
Credit RCSB PDB, wwPDB and the depositors of [3Q37](https://doi.org/10.2210/pdb3Q37/pdb)
and [4HHB](https://doi.org/10.2210/pdb4HHB/pdb). The coordinate-free
PDBML data are [CC0 1.0](https://www.wwpdb.org/about/usage-policies).

| Original | Retrieved UTC | Bytes | SHA-256 |
| --- | --- | --- | --- |
| [`rcsb_versions/pdb_00003q37_xyz-no-atom_v1-3.xml.gz`](https://files-versioned.rcsb.org/pdb_versioned/data/entries/q3/pdb_00003q37/pdb_00003q37_xyz-no-atom_v1-3.xml.gz) | 2026-12-12 16:32:41 | 46586 | `d549515401f2605176f01c0600da500099da925eacedcca4fdda93f3a17ae9df` |
| [`rcsb_versions/pdb_00004hhb_xyz-no-atom_v1-2.xml.gz`](https://files-versioned.rcsb.org/pdb_versioned/data/entries/hh/pdb_00004hhb/pdb_00004hhb_xyz-no-atom_v1-2.xml.gz) | 2026-12-12 16:32:41 | 101959 | `6fcae18a2c1dc2b185f260204b840be842b0f243f38358c911734b88578bace6` |
| [`rcsb_versions/pdb_00004hhb_xyz-no-atom_v2-0.xml.gz`](https://files-versioned.rcsb.org/pdb_versioned/data/entries/hh/pdb_00004hhb/pdb_00004hhb_xyz-no-atom_v2-0.xml.gz) | 2026-12-14 17:30:40 | 102706 | `6d049b35cba4c4ab2db441dc4baeb801056d44873b2f558636373f07bfbd40fa` |

The `unisave/` files contain the unmodified public index and two UniProtKB
flat files for P52270. Credit the UniProt Consortium under
[CC BY 4.0](https://rest.uniprot.org/help/license). All three responses reported
service release `2026_04`. Both flat files state sequence version 1.

| Original | Retrieved UTC | Bytes | SHA-256 |
| --- | --- | --- | --- |
| [`unisave/P52270.json`](https://rest.uniprot.org/unisave/P52270?format=json) | 2026-12-14 14:47:26 | 27554 | `bd493e2703f034f34d002322d87a127fac88a9b703dfa5c458a4decec4e5f940` |
| [`unisave/P52270.v119.txt`](https://rest.uniprot.org/unisave/P52270?format=txt&versions=119) | 2026-12-12 03:55:19 | 8646 | `a033bf3b9d69520550b28c4efbc9d2c12e90d55b05e4cbe0c2d4fe1f6383558e` |
| [`unisave/P52270.v120.txt`](https://rest.uniprot.org/unisave/P52270?format=txt&versions=120) | 2026-12-12 03:55:05 | 8661 | `7f42fd52c47a27945a1f2b8c71767884e8638bbb188f852b5b176346b1d11400` |

`pubchem/2519.json` and the caffeine entry in `pubchem/structures.json`
preserve [PubChem PUG REST](https://pubchem.ncbi.nlm.nih.gov/docs/pug-rest)
answers for CID 2519 and the SMILES
`Cn1c(=O)c2c(ncn2C)n(C)c1=O`. They were received on 2026-12-08
UTC. The 590-byte compound response has SHA-256
`1475cc7acd3e735389c4c25e1420eaa75834066b468b73c0b3d5196e4a102661`.
The SMILES search used the PUG REST GET query parameter and captured
the original CID list. NCBI/NLM, [US public domain](https://www.ncbi.nlm.nih.gov/home/about/policies/).

`uniprot_search/tctim_exact_20261208.json` is the raw 200 JSON response
for `(protein_name:"Triosephosphate isomerase, glycosomal") AND (organism_id:5693)`
from UniProtKB on 2026-12-08T20:13:28Z. The response reported release
`2026_04`, one total result and no continuation. The 17,573-byte
response has SHA-256 `b3ed81f84d19110a35148f0fe4e26bbc241766b705a7963d80560b5ad3553f7d`.
[UniProt CC BY 4.0 terms](https://www.uniprot.org/help/license).

`bigsoldb/caffeine_2_0.json` retains all 103 original rows whose PubChem
CID is 2519 in the BigSolDB 2.0 CSV, with one-based data row numbers.
The CSV was retrieved on 2026-12-07 UTC and verified against the MD5 at
[the Zenodo deposit](https://zenodo.org/records/15094979). The fixture
identifies that CSV by SHA-256. Credit Krasnov et al., BigSolDB 2.0
(doi:10.5281/zenodo.15094979, doi:10.1038/s41597-025-05559-8).
The dataset is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

`rcsb_1klg/uniprot/P01903.json` is the original public UniProtKB entry
captured on 2026-12-06 UTC. It supplies the resolved human chain A Card
for the `1KLG` Explorer journey alongside the existing `P60174` Card
for chain C. The capture is under
[UniProt CC BY 4.0 terms](https://www.uniprot.org/help/license). The journey
uses the existing `rcsb/1KLG.json` GraphQL fixture with partial deposited
inventory and an unspecified archive revision.

This directory contains **frozen public database responses** and compatibility
records built from them. Published fixtures are redistributed with Sabueso so its
offline tests are reproducible. Development artifacts explicitly marked local and
unreleased below have not been qualified for public redistribution; their exact
file set and applicable terms require review before a public repository checkpoint.
Public acquisition alone does not qualify redistribution. Each source's data keeps
its own terms below.

Sabueso's code is MIT licensed (`LICENSE`). That licence does **not** apply to these
files: each keeps the licence of the source it came from, listed below. A repository
holding both is a collection of separately licensed works.

These files are not included in the Python distribution (the wheel and sdist ship only
the `sabueso` package). Published fixtures are distributed with the git repository;
the local unreleased qualification artifacts are a separate delivery scope.

Where a fixture was trimmed to the fields the tests need, or wrapped in a small envelope
recording the release and retrieval time, it is a modified copy. It is redistributed
under the source's licence, and the modification is stated here and in the client that
wrote it (`sabueso/tools/db/`, `sabueso/resolver/`).

## Deposited entity inventories and RCSB resource exploration

`rcsb_structural_context/rcsb_headers/1TCD.xml.gz` and
`rcsb_headers/4HHB.xml.gz` retain the public RCSB PDBML headers acquired
on 2026-12-06 UTC at revisions 1.4 and 4.3. The files retain their original
gzip bytes. `rcsb_structural_context/rcsb_core/` retains the original REST
responses enumerated for 1TCD from the RCSB Data API. `rcsb/4HHB.json`
contains the decoded GraphQL entry re-encoded as JSON. `pdb_ccd/HEM.json`
is the original RCSB chemical component response. These RCSB inputs are
distributed under the [RCSB usage policy](https://www.rcsb.org/pages/usage-policy)
and CC0-1.0. `rcsb_headers/uniprot/` contains the original UniProtKB JSON
for P68871 and P69905 under [UniProt's CC BY 4.0 terms](https://www.uniprot.org/help/license).
See the [fixture delivery manifest](../devguide/sources/fixture_delivery.json)
for original digests and sizes.

The additional 2026-12-27 UTC captures retain the original RCSB PDB
[4HHB BinaryCIF](https://models.rcsb.org/4hhb.bcif.gz) in
`coordinates/4hhb.bcif.gz` and the [G3P component](https://data.rcsb.org/rest/v1/core/chemcomp/G3P)
in `pdb_ccd/G3P.json`. The wwPDB Chemical Component Dictionary definitions
[HEM](https://files.rcsb.org/ligands/download/HEM.cif) and
[G3P](https://files.rcsb.org/ligands/download/G3P.cif) retain their original
CIF bytes in `pdb_ccd/`. All four follow the same RCSB usage policy and CC0-1.0.

## Deposited ligand limits

The public captures in `rcsb_ligand_limits/` were read on 2026-12-27 UTC
from RCSB PDB and the wwPDB Chemical Component Dictionary. The
[RCSB usage policy](https://www.rcsb.org/pages/usage-policy) applies
(CC0 1.0). Credit RCSB PDB, wwPDB and the depositors of
[4W55](https://doi.org/10.2210/pdb4W55/pdb) and
[1U19](https://doi.org/10.2210/pdb1U19/pdb).

| Directory | Public inputs and representation |
| --- | --- |
| `coordinates/` | Original [4w55.bcif.gz](https://models.rcsb.org/4w55.bcif.gz) and [1u19.bcif.gz](https://models.rcsb.org/1u19.bcif.gz) models |
| `rcsb_headers/` | Original [4W55](https://files.rcsb.org/download/4w55-noatom.xml.gz) and [1U19](https://files.rcsb.org/download/1u19-noatom.xml.gz) coordinate-free PDBML files, named by accession with suffix `.xml.gz` |
| `rcsb/` | `4W55.json` (1.6) and `1U19.json` (2.2), decoded `data.entry` objects from Sabueso's structure query to [RCSB GraphQL](https://data.rcsb.org/graphql), re-encoded as JSON |
| `pdb_ccd/` | Original RCSB REST responses for [3H0](https://data.rcsb.org/rest/v1/core/chemcomp/3H0), [EPE](https://data.rcsb.org/rest/v1/core/chemcomp/EPE), [RET](https://data.rcsb.org/rest/v1/core/chemcomp/RET) and [PLM](https://data.rcsb.org/rest/v1/core/chemcomp/PLM) in `<code>.json`, and original CCD [3H0.cif](https://files.rcsb.org/ligands/download/3H0.cif) and [PLM.cif](https://files.rcsb.org/ligands/download/PLM.cif) |

On the same date we retained the original RCSB REST responses for
[SO4](https://data.rcsb.org/rest/v1/core/chemcomp/SO4) and
[POV](https://data.rcsb.org/rest/v1/core/chemcomp/POV) as
`rcsb_ligand_limits/pdb_ccd/{SO4,POV}.json`, together with
[SO4.cif](https://files.rcsb.org/ligands/download/SO4.cif) in that
directory. They follow the same CC0 1.0 terms. The new SO4 record
includes the CCD revision date and formal charge. Earlier sulfate
captures remain unchanged.

The [delivery manifest](../devguide/sources/fixture_delivery.json)
records each file's size and SHA-256. The controls preserve the alternate
sites, external covalent links and incomplete atom inventories as deposited.

## Bounded public CCD charge context

`pdb_ccd_charge/wire/SO4.graphql.json` and `wire/SO4.request.json` retain the
unchanged complete response and exact request bytes from one RCSB GraphQL SO4
query on 2026-11-11 UTC. `pdb_ccd_charge/pdb_ccd/SO4.json` is decoded
`data.chem_comps[0]`, re-encoded as JSON; it is not the original wire.
`pdb_ccd_charge/capture.json` records exact UTC retrieval, hashes, representations
and scope. No native entry version was requested or inferred. The query includes
`chem_comp.pdbx_formal_charge`; a missing field is never filled from a dictionary
default or inferred from SMILES/InChI.

Source API data are **CC0-1.0** under the [RCSB usage policy](https://www.rcsb.org/pages/usage-policy),
checked 2026-11-11; credit RCSB PDB and the wwPDB Chemical Component Dictionary.
Authored request/capture metadata follow repository MIT. This direct bounded
fixture preparation claims no Sabueso acquisition trace. Existing CCD fixtures
and all historical Card/source originals remain unchanged.

## Reviewed recovery inputs

The reviewed recovery file inventory is
[`devguide/sources/fixture_delivery.json`](../devguide/sources/fixture_delivery.json).
It records 190 repository-delivery inputs and 37 protected local-only originals,
with exact byte identities and file-specific decisions. `.gitignore` protects
the local input directories; `python tools/fixture_delivery.py --check` rejects
their inclusion in the Git index and checks the reviewed repository inputs.
Local originals retain their native content and notices. Their native regression
modules require pytest's explicit `--local-source-inputs` option; ordinary public
CI does not require or distribute those originals. Input-specific PRIDE and
OmniPath decisions do not license other records from those resources. DisProt's
original response remains local pending embedded-quotation rights qualification.
See [fixture delivery](../devguide/sources/FIXTURE_DELIVERY.md) for both test scopes.

## Local unreleased MEROPS qualification artifacts

The development `merops/` files below are held locally for reader qualification;
public fixture/repository redistribution is **not qualified**. This local recovery
has not been committed, pushed or packaged. MEROPS declares its complete database
content the Library under GNU Library GPL, with no stated version. The
[historical Library GPL](https://www.gnu.org/licenses/old-licenses/lgpl-2.0.txt)
section 0 distinguishes running a tool from distributing database-derived content;
[GNU GPL 3 section 2](https://www.gnu.org/licenses/gpl-3.0.txt), incorporated by the
currently linked LGPL, distinguishes unshared work from conveying it. These support
local unshared qualification; they do not select a provider version or qualify a
public derived dataset. Keep data and source notices separate from Sabueso's MIT code.

- `merops/accession_assignments.tsv`: full unchanged public
  [dnld_list export](https://ftp.ebi.ac.uk/pub/databases/merops/current_release/dnld_list.txt),
  2914699 bytes, SHA-256
  `9758b658cd7d5f043311d5babf439590baf88b97623ad2a5d42e7e6827abc711`.
  Original public 2026-10-06 probe, exact time unknown (`null`); live GET on
  2026-10-07 matches every byte. All 116744 CRLF lines remain, including three
  displaced four-column rows and the literal quoted accession at line 108853.
  Export/assignment/sequence revisions are unstated. No data modification.
- `merops/availability.html`: unchanged public
  [provider statement](https://www.ebi.ac.uk/merops/about/availability.shtml),
  received 2026-10-07, 7930 bytes, SHA-256
  `caf8b691977e408f0814fd52dcc96c199aed93b7c9b12a7b0244d87e3e1ffacc`.
  Includes source copyright and whole-database Library declaration; no modification.
- `merops/GNU-LIBRARY-GPL-2.0.txt`: unchanged GNU historical licence text,
  25270 bytes, SHA-256
  `cc535c21133c895b56b374c8a1dc1eb948d99003ed2b47372069456b62f42b24`.
- `merops/GNU-LGPL-3.0.txt`: unchanged
  [GNU LGPL text](https://www.gnu.org/licenses/lgpl-3.0.txt), 7652 bytes, SHA-256
  `e3a994d82e644b03a792a930f574002658412f62407f5fee083f2555c5f23118`.
- `merops/GNU-GPL-3.0.txt`: unchanged incorporated GNU GPL text,
  35149 bytes, SHA-256
  `3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986`.
  GNU licence support files were received 2026-10-07. Their verbatim-copy permission
  applies to licence documents, not to arbitrary MEROPS data redistribution.

Credit MEROPS, EMBL-EBI and original contributing data providers. The normalized
`GNU-LIBRARY-GPL-UNVERSIONED` declaration preserves the stated licence; automated
use verdicts stay unknown, with internal retention and unknown sharing. Underlying
input rights and publication/software grants remain separate. See
[follow-up 10](../devguide/archive/local_work_2026-07/followup_10_source_integration.md).

## Contents

| Fixture | Source | Version | Retrieved | Licence and attribution |
| --- | --- | --- | --- | --- |
| `assay_context/CHEMBL5834.json` | [TcTIM activity properties](#tctim-activity-properties) | ChEMBL 37 | 2026-12-29 UTC | **CC BY-SA 3.0**, ChEMBL, EMBL-EBI |
| `solubility/expansion_data_raw.csv` | [OpenADMET ExpansionRx](#intrinsic-and-kinetic-solubility) | v1 | 2026-12-29 UTC | CC BY 4.0, Ainsley and colleagues |
| `solubility/Experimental_Properties_of_SAMPL7_Compounds.csv`, `solubility/experimental_ID_and_SAMPL7_molecule_ID_table.csv`, `solubility/molecule_ID_and_SMILES.csv` | [SAMPL7](#intrinsic-and-kinetic-solubility) | 1.1 | 2026-12-29 UTC | CC BY 4.0, Bergazin and colleagues |
| `solubility/pKa_experimental_values.csv` | [SAMPL7 macrostate analysis](#intrinsic-and-kinetic-solubility) | 1.1 | 2026-12-29 UTC | CC BY 4.0, Bergazin and colleagues |
| `solubility/pubchem/*.json` | [Compound identities](#intrinsic-and-kinetic-solubility) | PubChem PUG REST | 2026-12-29 UTC | NLM public domain policy for identifiers and calculated properties |
| `ionization/pubchem/5578.json`, `ionization/pubchem/structures.json` | [Trimethoprim pKa control](#trimethoprim-pka-control) | PubChem PUG REST | 2026-12-29 UTC | NLM public domain policy for identifiers and calculated properties |
| `partition_distribution/LOGD_DATABASE_AUG24.csv` | [Experimental octanol/water readings](#experimental-octanolwater-readings-and-compound-identities) | 2024-08-04 | 2026-12-28 UTC | CC BY 4.0, Bertsch and colleagues |
| `partition_distribution/pubchem/243.json`, `partition_distribution/pubchem/3672.json`, `partition_distribution/pubchem/structures.json` | [Compound identities](#experimental-octanolwater-readings-and-compound-identities) | PubChem PUG REST | 2026-12-28 UTC | NLM public domain policy for identifiers and calculated properties |
| `rcsb_affinity/rcsb/1CI1.json`, `rcsb_affinity/rcsb/2OMA.json`, `rcsb_affinity/rcsb/2V5B.json`, `rcsb_affinity/rcsb/3Q37.json`, `rcsb_affinity/rcsb/4HHP.json` | [P52270 entry components](#rcsb-entry-measurements) | 1.4, 1.2, 1.5, 1.3, 1.2 respectively | 2026-12-29 UTC | CC0 1.0 for RCSB API data, credit RCSB PDB, wwPDB and depositors |
| `rcsb_affinity/rcsb/1SUX.json`, `rcsb_affinity/rcsb/1TCD.json` | [RCSB entry measurements](#rcsb-entry-measurements) | 1.4 for both | 2026-12-28 UTC | CC0 1.0 for RCSB API data, credit RCSB PDB, wwPDB, depositors and BindingDB for the BTS annotation |
| `signor/uniprot/P31749.json` | [UniProt reference for SIGNOR activity statements](#uniprot-reference-for-signor-activity-statements) | Entry 275, sequence 2 | 2026-12-28 UTC | CC BY 4.0, UniProt Consortium |
| `rcsb_ligand_limits/rcsb/4W55.json`, `rcsb_ligand_limits/rcsb/1U19.json` | [Deposited ligand limits](#deposited-ligand-limits), RCSB GraphQL entries | 4W55 1.6, 1U19 2.2 | 2026-12-27 UTC | CC0 1.0, RCSB PDB, wwPDB and depositors |
| `rcsb_ligand_limits/pdb_ccd/3H0.json`, `rcsb_ligand_limits/pdb_ccd/EPE.json`, `rcsb_ligand_limits/pdb_ccd/RET.json`, `rcsb_ligand_limits/pdb_ccd/PLM.json`, `rcsb_ligand_limits/pdb_ccd/SO4.json`, `rcsb_ligand_limits/pdb_ccd/POV.json` | [Deposited ligand limits](#deposited-ligand-limits), original RCSB component records | Individual revisions in the responses | 2026-12-27 UTC | CC0 1.0, RCSB PDB and wwPDB CCD |
| `rhea/1*.json` | Original [Rhea reactions](#rhea-reactions-and-chebi-participant-records) | 2026_04 | 2026-12-16 UTC | CC BY 4.0, Rhea, SIB Swiss Institute of Bioinformatics |
| `rhea/chebi-*.json`, `rhea/chebi/compounds.json` | ChEBI participants and [conjugate acid projections](#tctim-comparison-with-conjugate-acids-and-tested-forms) | ChEBI 2.0 API | 2026-12-16 UTC | CC BY 4.0, ChEBI, EMBL-EBI |
| `rhea/chembl/molecules.json` | [ChEMBL tested-form projection](#tctim-comparison-with-conjugate-acids-and-tested-forms) | ChEMBL 37 | 2026-12-16 UTC | **CC BY-SA 3.0**, ChEMBL, EMBL-EBI |
| `unisave/P52270.json` | Original [UniSave index](https://rest.uniprot.org/unisave/P52270?format=json) with 121 entry versions. | 2026_04 | 2026-12-14 UTC | [CC BY 4.0](https://rest.uniprot.org/help/license). Credit UniProt Consortium. |
| `refseq_context/refseq/NP_010335.1.xml` | NCBI Protein EFetch XML for [NP_010335.1](https://www.ncbi.nlm.nih.gov/protein/NP_010335.1). | NP_010335.1 | 2026-12-11 UTC | NCBI-authored RefSeq record under the [NCBI data policy](https://www.ncbi.nlm.nih.gov/home/about/policies/). Credit NCBI and NLM. |
| `refseq_context/mmdb/NP_010335.1.json`, `refseq_context/mmdb/102190_21871_21870_16586_3383_3124_2976_2490.json` | Original [NCBI MMDB](https://www.ncbi.nlm.nih.gov/structure/) ELink and ESummary records for eight PDB links. | E-utilities JSON 0.3 | 2026-12-11 UTC | [NCBI data policy](https://www.ncbi.nlm.nih.gov/home/about/policies/) and [CC0 PDB metadata](https://www.rcsb.org/pages/usage-policy). Credit NCBI, NLM and wwPDB. |
| `refseq_context/uniprot/refseq/NP_010335.1.json` | [UniProtKB](https://rest.uniprot.org/uniprotkb/search?query=xref%3Arefseq-NP_010335.1&format=json&size=100&fields=accession%2Cxref_refseq%2Cxref_alphafolddb) results re-encoded with the query, total and release headers. | 2026_04 | 2026-12-11 UTC | [CC BY 4.0](https://www.uniprot.org/help/license). Credit UniProt Consortium. |
| `refseq_context/alphafold/P00942-complexes.json` | Original [AlphaFold DB](https://alphafold.ebi.ac.uk/api/prediction/P00942?include_complexes=true) metadata with complexes. | AF-P00942-F1 v6 and AF-0000000066251772 v1 | 2026-12-11 UTC | [CC BY 4.0](https://alphafold.ebi.ac.uk/faq). Credit AlphaFold DB, Google DeepMind, EMBL-EBI and the NVIDIA complex dataset. |
| `refseq_context/refseq/XP_628120.1.xml` | Original NCBI Protein EFetch XML for the [exact RefSeq record](https://www.ncbi.nlm.nih.gov/protein/XP_628120.1) (Forgejo #168). | XP_628120.1 | 2026-12-11 UTC | NCBI-authored RefSeq record under the [NCBI data policy](https://www.ncbi.nlm.nih.gov/home/about/policies/). Credit NCBI and NLM. |
| `refseq_context/mmdb/XP_628120.1.json`, `refseq_context/mmdb/78490.json` | Original NCBI [ELink](https://eutils.ncbi.nlm.nih.gov/entrez/eutils/elink.fcgi?dbfrom=protein&db=structure&id=XP_628120.1&linkname=protein_structure&idtype=acc&retmode=json) and [ESummary](https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=structure&id=78490&retmode=json) responses for an MMDB reference. | E-utilities JSON 0.3, source release unstated | 2026-12-11 UTC | NCBI metadata under the [NCBI data policy](https://www.ncbi.nlm.nih.gov/home/about/policies/), PDB metadata under [CC0](https://www.rcsb.org/pages/usage-policy). Credit NCBI, NLM and wwPDB. |
| `refseq_context/uniprot/refseq/XP_628120.1.json`, `refseq_context/uniprot/refseq/NP_000356.1.json` | [UniProtKB](https://rest.uniprot.org/uniprotkb/search?query=xref%3Arefseq-NP_000356.1&format=json&size=100&fields=accession%2Cxref_refseq%2Cxref_alphafolddb) search results re-encoded with query, total and release headers. | 2026_04 | 2026-12-11 UTC | [CC BY 4.0](https://www.uniprot.org/help/license). Credit UniProt Consortium. |
| `refseq_context/rcsb/3KRS.json`, `refseq_context/rcsb_headers/3KRS.xml.gz` | RCSB GraphQL entry decoded and re-encoded, and the original coordinate-free wwPDB header (Forgejo #168). | 3KRS revision 1.3 (2023-09-06) | 2026-12-11 UTC | [CC0 1.0](https://www.rcsb.org/pages/usage-policy). Credit RCSB PDB and wwPDB. |
| `refseq_context/uniprot/Q5CSE7.json` | Original inactive [UniProtKB REST record](https://rest.uniprot.org/uniprotkb/Q5CSE7.json) (Forgejo #168). | DELETED; entry version unstated | 2026-12-11 UTC | [CC BY 4.0](https://www.uniprot.org/help/license). Credit UniProt Consortium. |
| `rcsb_structural_context/rcsb/3QST.json`, `rcsb_structural_context/rcsb_headers/3QST.xml.gz` | RCSB GraphQL entry decoded and re-encoded, and original coordinate-free wwPDB archive header | 3QST revision 1.2 (2024-02-21) | 2026-12-11 UTC | [CC0 1.0](https://www.rcsb.org/pages/usage-policy). Credit RCSB PDB and wwPDB. |
| `rcsb_structural_context/uniprot/A2FT29.json` | Original [UniProtKB REST record](https://rest.uniprot.org/uniprotkb/A2FT29.json) | Entry version 102, sequence version 1 | 2026-12-11 UTC | [CC BY 4.0](https://www.uniprot.org/help/license). Credit UniProt Consortium. |
| `rcsb_structural_context/rcsb/1MSS.json`, `rcsb_structural_context/rcsb/1TPD.json`, `rcsb_structural_context/rcsb/2JK2.json`, `rcsb_structural_context/rcsb_headers/1MSS.xml.gz`, `rcsb_structural_context/rcsb_headers/1TPD.xml.gz`, `rcsb_structural_context/rcsb_headers/2JK2.xml.gz` | RCSB GraphQL entries decoded and re-encoded, and original coordinate-free wwPDB archive headers for deposited construct differences and scoped assembly comparisons (Forgejo #165 and #166). | 1MSS 1.6 and 1TPD 1.5 (2024-02-14), 2JK2 1.3 (2023-12-13) | 2026-12-11 UTC | [CC0 1.0](https://www.rcsb.org/pages/usage-policy). Credit RCSB PDB and wwPDB. |
| `rcsb_structural_context/uniprot/P04789.json` | Original [UniProtKB REST record](https://rest.uniprot.org/uniprotkb/P04789.json) | Entry version 160, sequence version 2 | 2026-12-11 UTC | [CC BY 4.0](https://www.uniprot.org/help/license). Credit UniProt Consortium. |

The 2V5B BinaryCIF coordinates in `rcsb_nonpolymer_instances/coordinates/2v5b.bcif.gz`
and coordinate-free PDBML header in `rcsb_nonpolymer_instances/rcsb_headers/2V5B.xml.gz`
are original archive bytes downloaded on 2026-12-10 UTC. Both belong to entry
revision 1.5 (2024-10-23) and accompany the existing GraphQL capture below.
Credit RCSB PDB and wwPDB. [BinaryCIF](https://models.rcsb.org/2v5b.bcif.gz) ·
[PDBML](https://files.rcsb.org/download/2v5b-noatom.xml.gz) ·
[RCSB usage policy, CC0 1.0](https://www.rcsb.org/pages/usage-policy).

`tests/core/data/disease_association_live_sdk227.tar.gz` is a derived compatibility
capsule captured on 2026-11-08 (local date) from clean Sabueso `0e17f85` / SDK227,
before independent disease association saved reading. It preserves public MONDO,
frozen HsTIM UniProt/DISEASES/Open Targets/Orphanet/ClinVar, and Chagas/benznidazole
ChEMBL/ClinicalTrials.gov input and source bytes, complete observed human/agent
navigation and explicitly labelled synthetic uncertainty controls. Source data keep
their existing terms and attributions below, including ChEMBL **CC BY-SA 3.0** and
**Source: National Library of Medicine** for registry data. Authored code and
synthetic controls follow repository MIT. Embedded `fixtures/NOTICE.md` retains
original releases, retrieval dates and licences; `NOTICE.md` states the modification
scope. No private/pilot material or new remote acquisition is included. This is an
original observational reference, not an admitted saved exploration or scientific
acceptance. See the [fixture README](../tests/core/data/README.md#original-disease-association-live-observations-sdk227)
and [receipt](../devguide/evidence/disease_association_live_original_20261108.json).

`tests/core/data/clinical_live_sdk224.tar.gz` is a derived compatibility capsule,
captured on 2026-11-08 from clean Sabueso `66989a4` / SDK224 before independent
clinical saved reading. It retains original public ChEMBL_37 molecule/indication
and ClinicalTrials.gov study fixture bytes, full native/source/query/navigation
observations and explicitly labelled synthetic missing-ledger/registry-subject
controls. ChEMBL content and derived data retain **CC BY-SA 3.0**; registry data
retain **Source: National Library of Medicine** and the existing US government-work
declaration below. Authored code/metadata retain repository MIT. Its embedded
`fixtures/NOTICE.md` preserves original retrieval dates and terms; this capture
makes no new remote acquisition or live-service claim. The failure case uses a
fixture-client simulation. See the complete source, hashes,
modification scope and limits in
[the fixture README](../tests/core/data/README.md#original-clinical-live-observations-sdk224)
and [receipt](../devguide/evidence/clinical_live_original_20261108.json).

`tests/core/data/bioactivity_default_legacy_v1.json.gz` is a derived compatibility
capture produced on 2026-11-04 with exact Sabueso source
`129020182555787d3cab58cc110e7a707fc5e553` / SDK `0.14.0+162.g1290201`, before
default adoption of activity class @4 and packet mapping @15. It contains the
existing public `schema_0.3.9__P52270.json` Card and genuine full/index
`packet_aspects@14` outputs with activity class @3. Original module hashes and
producer identity are embedded; no online access, new source assertion or private
pilot content is included. This is not a newly published package or a raw provider
response. Each part retains the source licences declared for the frozen Card below.
Preserve SHA-256 `f816d19d582dc0da113627995ffede51ce84b420a8331b1b71543f1e019fbeec`;
do not regenerate it to satisfy a later reader.

| Files | Source | Version / release | Retrieved | Licence |
| --- | --- | --- | --- | --- |
| `rcsb_1klg/uniprot/P01903.json`, `rcsb_headers/uniprot/P68871.json`, `rcsb_headers/uniprot/P69905.json` | Original UniProtKB entries supporting molecular Cards in the 1KLG and 4HHB fixture journeys | Native entry versions retained in each response | 2026-12-06 UTC | [CC BY 4.0](https://www.uniprot.org/help/license), credit UniProt Consortium |
| `rcsb_structural_context/rcsb_core/entry/1TCD.json`, `rcsb_structural_context/rcsb_core/assembly/1TCD/1.json`, `rcsb_structural_context/rcsb_core/polymer_entity/1TCD/1.json`, `rcsb_structural_context/rcsb_core/polymer_entity_instance/1TCD/A.json`, `rcsb_structural_context/rcsb_core/polymer_entity_instance/1TCD/B.json` | Original RCSB Data API core REST responses enumerated for the 1TCD entry | Entry revision 1.4 | 2026-12-06 UTC | CC0 1.0 under the [RCSB usage policy](https://www.rcsb.org/pages/usage-policy), credit RCSB PDB and wwPDB |
| `alphafold_archive/AF-Q8WZ42-F2-model_v6.cif.gz`, `alphafold_archive/AF-Q8WZ42-F2-model_v6.tar-header.bin`, `alphafold_archive/modelcif_metadata.json`, `alphafold_archive/capture.json`; `alphafold_archive/uniprot/Q8WZ42.json` | Public titin fragment AF-Q8WZ42-F2, original ModelCIF/gzip and exact512-byte TAR header from the [human archive](https://ftp.ebi.ac.uk/pub/databases/alphafold/v6/UP000005640_9606_HUMAN_v6.tar); literal tag projection preserves CIF nulls and sequence wraps. Original [UniProt Q8WZ42](https://rest.uniprot.org/uniprotkb/Q8WZ42.json) reference is unmodified. Capture records byte offsets, strong ETag, individual range headers/hashes and original-body hashes; authored metadata follows MIT. No generated API record or coordinate calculation. | Distribution v6, not a global generation/release claim; native reference sequence date2012-04-18. UniProt release2026_04, entry223, sequence4. Model interval1–1400 versus reference201–1600 remains explicit. | 2026-11-05 UTC;19sparse requests,4,595,292response bytes; compressed member269,404bytes, SHA-256 `74da31b7a0153ef2c90dc8f60fe07edaa83ba50049bf06e6f4eb113ece1963ef`. One UniProt request486,890bytes, SHA-256 `28cb420c5f120679947abde3186939a33e07ea232ae4dbc1300268d871c14dec`. No bulk archive download. | Native AlphaFold data CC BY4.0 under the [official download terms](https://alphafold.ebi.ac.uk/download); credit Google DeepMind/EMBL-EBI, Jumper et al. and the database publications linked there. UniProt data CC BY4.0 under its [official licence](https://rest.uniprot.org/help/license); credit UniProt Consortium. Reconfirmed2026-11-05; source and authored-metadata rights remain separate. |
| `rcsb_assembly_generation/wire/*.graphql.json`, `rcsb_assembly_generation/wire/*.request.json`, `rcsb_assembly_generation/rcsb/*.json`, `rcsb_assembly_generation/capture.json` | RCSB PDB / wwPDB factual entries 1SUX, 2V5B and 1HTI, with original assembly generators and operator identity descriptors (#173). `wire` holds unchanged complete response and exact request bytes; `rcsb` holds decoded `data.entry` re-encoded as JSON, not original wire bytes. `capture.json` distinguishes representations and records hashes, exact UTC retrievals, bounded scope and acquisition traces; metadata/request authorship follows repository MIT. No matrix/translation coordinates or private/pilot data. | Native entry revisions: 1SUX 1.4 (2023-08-23), 2V5B 1.5 (2024-10-23), 1HTI 1.3 (2024-02-07); no independent dataset release inferred | 2026-10-29 UTC; three requests, 59,354 complete response bytes | Source data CC0 1.0 under the recorded [RCSB usage policy](https://www.rcsb.org/pages/usage-policy); credit RCSB Protein Data Bank and wwPDB. Earlier fixtures remain unchanged. |
| `rcsb_nonpolymer_instances/wire/*.graphql.json`, `rcsb_nonpolymer_instances/wire/*.request.json`, `rcsb_nonpolymer_instances/rcsb/*.json`, `rcsb_nonpolymer_instances/capture.json` | RCSB PDB / wwPDB public test entries 1SUX, 2V5B and 1HTI with original nonpolymer entity/instance identifiers through a dedicated GraphQL alias (#173). Exact complete wire/request bytes and decoded/re-encoded entries are distinguished; capture metadata records scope, hashes, UTC times, revisions and actual acquisition traces. Metadata/request authorship follows repository MIT. No matrices, private or pilot inputs. | Native entry revisions: 1SUX 1.4 (2023-08-23), 2V5B 1.5 (2024-10-23), 1HTI 1.3 (2024-02-07); not an independent dataset release | 2026-11-03 UTC; three attempts, 61,728 complete response bytes | Source API data CC0 1.0 under the [RCSB usage policy](https://www.rcsb.org/pages/usage-policy), verified 2026-11-03; credit RCSB PDB and wwPDB. Earlier fixtures unchanged. |
| `rcsb_structural_context/wire/1TCD.*.json`, `rcsb_structural_context/rcsb/1TCD.json`, `rcsb_structural_context/coordinates/1tcd.bcif.gz`, `rcsb_structural_context/capture.json` | Public TcTIM/1TCD structural context (#173): unchanged full GraphQL request/response, decoded/re-encoded entry, and unchanged public BinaryCIF distributed with MolSysMT source `71fbe4f46`. Native IDs, generator/operation declarations and file-versus-Card scope stay distinct. Capture metadata records hashes, the initial logging failure/custom-observer gap and separate successful native archive replay; no trace is relabelled as a fresh query. | RCSB and coordinate entry revision 1.4, 2024-05-22; UniProt/reference revision equality is not inferred | RCSB capture 2026-11-05 UTC: two network attempts, one retained complete 17,414-byte response. Coordinate original download time unknown; unchanged 70,169-byte local copy on 2026-11-05 | Factual API and PDB archive data CC0 1.0 under the [RCSB usage policy](https://www.rcsb.org/pages/usage-policy), checked 2026-11-05. Credit RCSB PDB and wwPDB. Authored requests/metadata follow repository MIT. Historical inputs remain unchanged. |
| `rcsb_structural_context/rcsb/1SUX.json`, `rcsb_structural_context/rcsb/6TIM.json`, `rcsb_structural_context/rcsb_headers/1SUX.xml.gz`, `rcsb_structural_context/rcsb_headers/6TIM.xml.gz`, `rcsb_structural_context/coordinates/1sux.bcif.gz`, `rcsb_structural_context/coordinates/6tim.bcif.gz` | Public RCSB GraphQL entry objects (decoded and re-encoded) with original coordinate-free PDBML and BinaryCIF archive files. 1SUX retains the alternate sites and 6TIM the deposited UniProt mapping for the cross-organism control (Forgejo #160 and #161). | 1SUX 1.4, 2023-08-23 and 6TIM 1.3, 2024-03-13 | 2026-12-10 UTC (2026-12-09 Mexico City) | CC0 1.0 under the [RCSB usage policy](https://www.rcsb.org/pages/usage-policy). Credit RCSB PDB and wwPDB. |
| `ttd/P2-01-TTD_uniprot_all.txt` | Unchanged original public TTD target cross-reference listing; all 4298 four-field blocks | Native header 10.1.01 (2024.01.10); individual target/UniProt revisions unstated | 2026-10-07 | Separate data grant NOT-STATED; original factual export local unreleased; article/software/input rights separate |
| `iptmnet/entry__P60174.html`, `iptmnet/entry__Q15796.html` | Unchanged native public iPTMnet report pages with all substrate groups, source scores and hidden source/PMID links | Dataset/record/sequence/scoring-rule revisions unstated | 2026-10-07 | Provider database CC BY-NC-SA 4.0; credit iPTMnet/UD/PIR/Georgetown; original contributing source/publication rights separate |
| `fda_orphan/page__476815.html`, `fda_orphan/page__106597.html`, `fda_orphan/search_form.html` | Unchanged original public OOPD detailed pages and search form; designation/approval tables independent, returned form is not scientific data | Dataset/record revisions unstated; procedural dates are native literals | 2026-10-08 UTC (2026-10-07 local) | FDA website public-domain policy unless otherwise noted; independent contributing-source and other rights remain separate; credit requested |
| `brenda/enzyme_class__5.3.1.1.json`, `brenda/enzyme_class__2.7.1.1.json`, `brenda/enzyme_class__7.99.99.99999.json` | BRENDA / DSMZ public SPARQL prototype; unchanged exact-EC descriptions and empty solution response | Prototype dataset/individual EC revisions unstated | 2026-10-07 | CC BY 4.0 for BRENDA data; credit BRENDA/DSMZ and Hauenstein et al. (2026), doi:10.1093/nar/gkaf1113 |
| `brenda/modulators__P52270.json`, `brenda/modulators__P69905.json`, `brenda/modulators__Q9JMH6.json`, `brenda/modulators__Q9P2T1.json` | [BRENDA / DSMZ SPARQL](https://sparql.dsmz.de/brenda) original JSON responses to `sabueso.mappings.brenda.modulator_query` for the indicated accessions | Prototype revision unstated | 2026-12-14 (Mexico City) | [CC BY 4.0](https://brenda-enzymes.org/license.php), BRENDA Enzyme Database, DSMZ Digital Diversity and Hauenstein et al. (2026), doi:10.1093/nar/gkaf1113 |
| `brenda/compound__80996.json`, `brenda/compound__107236.json`, `brenda/compound__1690.json`, `brenda/compound__64951.json` | [BRENDA / DSMZ SPARQL](https://sparql.dsmz.de/brenda) unchanged JSON returned by `sabueso.mappings.brenda.compound_query` for each compound ID, including structures with unbound descriptors | Prototype revision unstated | 2026-12-28 UTC | [CC BY 4.0](https://brenda-enzymes.org/license.php), BRENDA Enzyme Database, DSMZ Digital Diversity and Hauenstein et al. (2026), doi:10.1093/nar/gkaf1113 |
| `pharos/target__P60174.json`, `pharos/target__P31749.json`, `pharos/target__P00000.json` | Pharos/TCRD public GraphQL target metadata; unchanged exact-target and native-null responses | Individual target/TDL-rule revisions unstated | 2026-10-07 | Separate data grant NOT-STATED; original factual fixtures local unreleased; article/software and contributing-source rights separate |
| `depmap/24Q4__figshare_27993248__v1.json`; `depmap/24Q4__Model.csv`; `depmap/24Q4__README.txt` | Unchanged native DepMap/Broad public publication, complete 2105-row Model.csv and README | 24Q4, article 27993248 v1; individual model/ontology revisions unstated | 2026-10-07 | CC BY 4.0 for this selected public article; credit DepMap/Broad, release DOI, portal and program |
| `metalpdb/site__12ca_2.json`; `metalpdb/donor_distance_table__12ca_2.html` | Unchanged public [MetalPDB site JSON](https://metalpdb.cerm.unifi.it/api?query=site:12ca_2): 849 bytes, SHA-256 `4fbde4d64312472953cd7fc7eafe2da327a7fa1b67881bf56a9eddc45f8e68c4`. The HTML is an explicitly extracted single donor table from the [public Coordination Sphere](https://metalpdb.cerm.unifi.it/pdbSearchResult?id=12ca_2), 10906 bytes, SHA-256 `e389920434736f4ae6e813d94c71d12d4dd90692529890a0c641435d9b4fc283`, declaring Distance (Å) and matching three rounded API distances. The full original page stays outside fixtures; extraction is a modification, without semantic editing. | Site/structure/sequence revisions unstated; native counts/geometry/representative flags are independent | JSON: original public probe 2026-10-06, exact time unrecorded (`null`); fresh byte-identical JSON and unit-table qualification 2026-10-07 | [Official API/help](https://metalpdb.cerm.unifi.it/api_help), reviewed 2026-10-07. Separate data grant NOT-STATED; credit MetalPDB and CERM/University of Florence; retain native site/PDB/metal/ligand/donor context and API URL. JSON and the declared small HTML excerpt remain local unreleased recovery. Publication/software/input rights remain separate; no blanket redistribution permission inferred. |
| `ecod/domain__80374.json` | Unchanged public [ECOD UID 80374 JSON](http://prodata.swmed.edu/ecod/api/v1/domains/80374): e1iepA1, original PDB/chain/UniProt pointer, opaque range, id/name hierarchy, false/manual flags and unacquired file pointers. 617 bytes; SHA-256 `8768342d13ff78fe8f1f3a1328c0108f96a733eb85e1ac979a699cec912f2c5e`. | Domain/classification/sequence revisions unstated; API v1 and distribution catalog v295.2 are separate | 2026-10-07; original probe exact time unrecorded (`null`) | [Official documentation](http://prodata.swmed.edu/ecod/documentation), reviewed 2026-10-07. Separate data grant NOT-STATED; credit ECOD/Grishin Laboratory and retain native UID/domain/structure/classification/API URL. Original factual bytes remain local unreleased recovery. Publication/software and underlying PDB/Pfam/UniProt rights remain separate; no redistribution permission inferred. |
| `tcdb/accession_assignments.tsv` | Unchanged public [TCDB accession-to-system headerless export](https://tcdb.org/cgi-bin/projectv/public/acc2tcid.py): all 24956 two-column rows, thirteen blank accessions, case variants, versioned identifiers, repeated pairs and two six-component TC codes. 486702 bytes; SHA-256 `c59e2b2c5293e0f33e75bcc0bf89e0eb6988be54fb7f2121935749bda3feef8a`. | Export/assignment/sequence revisions unstated; website dates are separate | 2026-10-06 original probe; exact time unrecorded (`null`); byte-identical public export qualified 2026-10-07 | [Official FAQ](https://tcdb.org/faq.php), reviewed 2026-10-07, states website-text CC BY-SA 3.0/GFDL; separate export grant remains NOT-STATED. Credit TCDB/Saier Laboratory and retain native identifiers/export URL. Original factual export stays local unreleased recovery; no blanket redistribution or input-resource grant is asserted. |
| `channelsdb/annotations__1tqn.json` | Unmodified public [ChannelsDB PDB annotations DTO](https://channelsdb2.biodata.ceitec.cz/api/annotations/pdb/1tqn): one entry with 43 reaction literals, zero ChannelsDB-group residues and 22 independent UniProt-group residue comments. 13127 bytes; SHA-256 `9279b3cf4e1329addc20ffd861e18969f65698daf860d310ebb7d11d89d64c5c`. | Annotation/input sequence/model/assembly revisions and numbering axes unstated; API version 1.0.0 is separate | 2026-10-07; exact original probe retrieval time unrecorded (`null`) | [Official documentation](https://channelsdb2.biodata.ceitec.cz/documentation.html), reviewed 2026-10-07. Separate data grant `NOT-STATED`; frontend Apache, article CC BY and UniProt/publication rights remain separate. Credit ChannelsDB contributors, doi:10.1093/nar/gkad1012, and retain native references. Original bytes remain local unreleased recovery; no redistribution permission is inferred. |
| `channelsdb/channels__1tqn.json` | Full unmodified [public existing PDB channel DTO](https://channelsdb2.biodata.ceitec.cz/api/channels/pdb/1tqn): twelve channel categories, 26 native channels, 910 layers and seven independent comments/references. 751462 bytes; SHA-256 `f279ce91ee43ec6df7854923b8c46b723c31c2ebca204ae0309c3923ba5dd7f7`. Native geometry/properties remain raw and unqualified; no coordinate download or calculation. | Channel/input/sequence/model/assembly/numbering revisions unstated; API 1.0.0 and HTTP dates are separate | 2026-10-08T08:55:00+00:00, observed HTTP 200; byte-identical to the earlier original probe, whose exact retrieval time remains unknown | [Official documentation](https://channelsdb2.biodata.ceitec.cz/documentation.html), reviewed 2026-10-08. Data grant remains NOT-STATED; software/article/input rights stay separate. Credit ChannelsDB contributors, doi:10.1093/nar/gkad1012, and retain native input/reference labels. Local unpublished recovery; unknown sharing permission. |
| `gwas_catalog/associations__HBB__size2__page0.json`; `gwas_catalog/associations__TPI1__size2__page0.json` | Unchanged public native GWAS Catalog v2 HAL pages for exact standard mapped-gene filters, page 0, size 2. HBB contains two factual association/study/variant/trait records from PMID 39024449 of native total 279: 2485 bytes, SHA-256 `14f63516b1a620e3e41ddbd681acf507bc88f5685229103ece6c61a172b05786`. TPI1 declares zero elements: 198 bytes, SHA-256 `4dde3abd2cc12114cc229c93e6acb95e07d1467d2ebee03b3c18376ae1df92b7`. | Dataset/association/assembly/sequence revisions unstated; API v2 is separate | Public probes acquired 2026-10-06; exact first retrieval times unrecorded (`null`); terms reviewed 2026-10-07 | [Catalog data terms](https://www.ebi.ac.uk/gwas/docs/about/) apply [EMBL-EBI Services Terms of Use](https://www.ebi.ac.uk/about/terms-of-use/): no restrictions added by EMBL-EBI beyond original-owner rights, with scientific attribution. Credit NHGRI-EBI GWAS Catalog and Verma et al., PMID 39024449, DOI 10.1126/science.adj1182. These small factual API records are unchanged; no article text, supplementary file, summary-statistics dataset or participant data is included. Original-owner rights remain applicable; neither summary-statistics CC0 nor software Apache is assigned to these curated records. |
| `pride/project__PXD013616.json` | Unchanged public [PRIDE Archive native project JSON](https://www.ebi.ac.uk/pride/ws/archive/v2/projects/PXD013616), complete metadata for PXD013616 with original depositor protocols, CV objects, publications and administrative counts. 8484 bytes; SHA-256 `b5ff728947d5e0e394633022e26ba57622ccbfad2d6e9da46b8a60add6c2de71`. | Project/sequence revisions unstated; route v2, API 3.0 and submission/publication dates are separate | 2026-10-07; exact first retrieval time unrecorded (`null`) | Native project `license` and [official project page](https://www.ebi.ac.uk/pride/archive/projects/PXD013616) declare Creative Commons Public Domain CC0. Credit PRIDE Archive and original depositors/publications, including the native DOI 10.1126/sciadv.aay4697. No modification. This per-project grant does not cover arbitrary PRIDE projects, linked publications or Proteins API input providers; no linked files or article are acquired. |
| `monarch/associations__HGNC_12009__limit2__offset0.json` | Unchanged public Monarch v3 expanded page for `subject=HGNC:12009`, `direct=true`, `limit=2`, `offset=0`: two original BioGRID associations, native total 232. 5205 bytes; SHA-256 `0456c3b120f0922eab4a0508f4169ac253ba973a5191bce625da65cc2607e858`. | KG/association/entity revisions unstated; API 0.1.0 is separate | 2026-10-07; exact first download time unrecorded (`null`) | BioGRID inputs have an explicit [MIT data/download-files grant](https://downloads.thebiogrid.org/BioGRID). Credit BioGRID/Mike Tyers Lab, original contributors, Stark et al. (2006) and Monarch. The unchanged original grant/copyright/disclaimer is retained in `monarch/BioGRID-LICENSE.txt` (1094 bytes, SHA-256 `39a74f854f2d9370b8d349ca329cb6bd37390b8b47b6b5edd5825276721a1391`, native Windows-1252). [Monarch's BioGRID ingest documentation](https://monarch-app.monarchinitiative.org/Sources/biogrid/) separately lists BSD-3-Clause; `monarch/Monarch-software-LICENSE.txt` preserves the original software notice (1519 bytes, SHA-256 `a768a54062e03d696719c37f2c505609e2a965248ad3e2667d33c3c16c1c5f57`), without treating it as a blanket KG grant. Native labels, ECO and publication pointers keep independent origin; linked content is not acquired. No modification. |
| `omnipath/interactions__P60174.json` | Unchanged native human OmniPath interaction array for `partners=P60174`, `datasets=omnipath`, `organisms=9606`, `fields=sources,references`, `format=json`, `license=academic`. One P29466-to-P60174 occurrence; 288 bytes; SHA-256 `6f5a542228162871e4645e3f7897eba1bc660fb4c9ffc7bf75d9f852030d4e6a`. | Dataset/interaction/support revisions unstated | 2026-10-06; exact first retrieval time unrecorded (`null`) | This row declares only SPIKE/SPIKE_LC support. [OmniPath native licence metadata](https://omnipathdb.org/resources?format=json) names CC BY 4.0 for both; the [provider's SPIKE description](https://omnipathdb.org/info) also declares CC BY 4.0. Credit OmniPath, SPIKE and original contributors, retaining native reference 17959595. No modification. This grant does not license other OmniPath rows, linked publications, original inputs with separate rights or software. The academic query filter is not a reuse grant. |
| `wikipathways/findPathwaysByXref.json` | Unchanged official [findPathwaysByXref JSON](https://www.wikipathways.org/json/findPathwaysByXref.json), all 2218 native pathway rows and 14 original fields; 12084935 bytes, SHA-256 `09da862b2d2dc08c98c0a0d98640892c076668d5ad251ee373502dcf89bbce22` | Native pathway date labels retained; dataset/GPML/entity/sequence revisions unstated | 2026-10-06; exact first download timestamp unrecorded (`null`) | [WikiPathways CC0 content terms](https://www.wikipathways.org/terms.html), reviewed by direct public GET 2026-10-06. Retain WikiPathways, native pathway authors and contributor attribution; linked publications and external resources have independent rights and are not acquired. |
| `ema_orphan/designations.json` | Unchanged official [orphan-designation JSON](https://www.ema.europa.eu/en/documents/report/medicines-output-orphan_designations-json-report_en.json), all 3310 native page occurrences; 2070548 bytes, SHA-256 `8a83500533765c0d43a63b58581ef9c51d2df6f709fdc1d61c6f0ac74a80fd54` | Native declared total 3310 and generation timestamp 2026-10-06T18:05:23Z; dataset/record/product/sequence revisions unstated | 2026-10-06; exact first retrieval time unrecorded (`null`), separate from file generation | [Official EMA reproduction grant](https://www.ema.europa.eu/en/about-us/about-website/legal-notice), reviewed by direct public GET 2026-10-06. EMA-owned content may be reproduced for commercial/noncommercial use with EMA acknowledgement in every copy. Credit European Medicines Agency, original JSON URL and October 2026 access. Third-party content/logo/linked-document rights remain separate. |
| `civic/01-Oct-2026-AcceptedClinicalEvidenceSummaries.tsv` | Unchanged public [monthly accepted-items TSV](https://civicdb.org/downloads/01-Oct-2026/01-Oct-2026-AcceptedClinicalEvidenceSummaries.tsv), all 4940 native 25-column rows; 4154685 bytes, SHA-256 `a618939c33c7cc9cc530be5f0a51fc330b29ad46b3f9a5bebeddcd871375e086` | Explicit monthly export 01-Oct-2026; entity/sequence revisions unstated; review dates retained literally | 2026-10-06; exact first retrieval time unrecorded (`null`) | [CIViC content CC0 1.0](https://docs.civicdb.org/en/latest/about/faq.html#how-is-civic-licensed), reviewed 2026-10-06. Credit CIViC contributors and Griffith et al. (2017), doi:10.1038/ng.3774; retain native citations. Application MIT and linked publications retain separate rights. |
| `drugcentral/target_relations.tsv.gz` | Unchanged public native [drug-target interaction export](https://unmtid-dbs.net/download/drug.target.interaction.tsv.gz), linked by the [official download page](https://drugcentral.org/download). 956583 compressed bytes; SHA-256 `1908684983a79a067a44da952e1f6fd26b0f34cc36560cd9be0f0843bbfee1e1`. Decompressed original TSV: 5472138 bytes, SHA-256 `d3be9317010da11f90b2213063f4cb8a95dc4173404338d97f8a3b6070088596`, 22364 independent 20-column rows. | Export/target/drug/sequence revisions unstated; website 2027 and full database dump date do not supply them | 2026-10-06; exact first retrieval time unrecorded (`null`) | [Official resource licence](https://drugcentral.org/privacy), reviewed 2026-10-06, links [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Credit DrugCentral and Ursu et al. (2017), doi:10.1093/nar/gkw993; retain attribution/share-alike and indicate changes if modified. This compressed fixture is unchanged. Underlying data/publication rights remain separate; linked sources are not acquired. |
| `clingen/gene_validity.csv` | ClinGen unchanged gene-disease validity CSV with native preamble/header and all 3702 curations; 1129673 bytes, SHA-256 `979e814b2371a13133ab11ef14b613c58f11967928634b2af128df0632865016` | Native file label 2026-10-06; dataset/gene/sequence revisions unstated; independent classification dates/SOP retained | 2026-10-06; exact original retrieval time unrecorded | [ClinGen CC0 1.0 curated content](https://clinicalgenome.org/docs/terms-of-use/); source/access-date and original-panel attribution requested; linked report/publication/input rights separate |
| `hpa/profile__ENSG00000111669.json` | Human Protein Atlas unchanged single-gene JSON subset for TPI1; 9394 bytes, SHA-256 `62b81e47662b8c4d74a51cb41c4ba68803cf339150a34441f49ae37f9b85401a`; full native response retained, 22 categorical declarations mapped | Dataset/gene/sequence revisions unstated; website release is not assigned | 2026-10-06; exact original retrieval time unrecorded | [HPA CC BY 4.0](https://www.proteinatlas.org/about/licence) for copyrightable parts, with third-party input rights retained; credit HPA, the specific gene/data URL and appropriate primary publication |
| `signor/relations__P60174__9606.tsv` | SIGNOR unchanged native `getData.php?id=P60174&organism=9606`; 1272 bytes, SHA-256 `bf6a5d23113c3576e33cddd9367826cd953becd9ad158b06bc1497115d503537`; 3 rows | Export/relation/sequence/score revisions unstated; requested organism separate from native taxonomy | 2026-10-06; exact original time unrecorded | [SIGNOR CC BY 4.0](https://signor.uniroma2.it/documentation/); attribute source, link licence and indicate changes; linked publication/input rights separate |
| `signor/relations__P31749__9606.tsv` | SIGNOR unchanged native `getData.php?id=P31749&organism=9606`; 197038 bytes, SHA-256 `33fba2855ea54311e73773181e33992286d164da674806916ac1c6d242db556f`; 456 rows | Export/relation/sequence/score revisions unstated; requested organism separate from native taxonomy | 2026-10-06; exact original time unrecorded | [SIGNOR CC BY 4.0](https://signor.uniroma2.it/documentation/); attribute source, link licence and indicate changes; linked publication/input rights separate |
| `signor/relations__P31749__10090.tsv` | SIGNOR unchanged native `getData.php?id=P31749&organism=10090`; 16 bytes, SHA-256 `998dddbd7011f78f68ca8d7b6e4ba910c10b98d60a2e1e39ace8bfc3de0cce4c`; 0 rows; literal `No result found.` | Export/relation/sequence/score revisions unstated; requested organism separate from native taxonomy | 2026-10-06; exact original time unrecorded | [SIGNOR CC BY 4.0](https://signor.uniroma2.it/documentation/); attribute source, link licence and indicate changes; linked publication/input rights separate |
| `appris/annotations__ENSG00000111669.json` | APPRIS unchanged default human gene JSON exporter; 252247 bytes, SHA-256 `e9b7a1f300e76ac359bfc845af03b28f043c9c5b6db14b41a670dd6794de5a95` | Dataset/assembly/record/sequence revisions not stated | 2026-10-06; original exact time unrecorded | [APPRIS CC BY-NC-SA 4.0](https://appris.bioinfo.cnio.es/partials/license.html); noncommercial, attribution, licence link and share-alike obligations; linked input/publication terms separate |
| `complex_portal/complex__CPX-2158.json` | Complex Portal full native public JSON at `/intact/complex-ws/complex/CPX-2158`; 30432 unchanged bytes, SHA-256 `bd960ad715608e19a1c2f0e57e4c651172365617e8f8d2c79cc45636aa76dca3`; original retrieval timestamp was not recorded | Record/participant sequence revisions not stated; native release dates remain separate | 2026-10-06 | [Complex Portal CC0 1.0 data grant](https://raw.githubusercontent.com/Complex-Portal/complex-portal-documentation/master/about/license_privacy.md), including webservice data; provider attribution encouraged; software/publication rights separate |
| `complex_portal/complex__CPX-3055.json` | Complex Portal full native public JSON at `/intact/complex-ws/complex/CPX-3055`; 20074 unchanged bytes, SHA-256 `2e04fc10a879a4b6ac87992e870c47756d27038b95791c338038b477efe8722c`; original retrieval timestamp was not recorded | Record/participant sequence revisions not stated; native release dates remain separate | 2026-10-06 | [Complex Portal CC0 1.0 data grant](https://raw.githubusercontent.com/Complex-Portal/complex-portal-documentation/master/about/license_privacy.md), including webservice data; provider attribution encouraged; software/publication rights separate |
| `complex_portal/complex__CPX-14819.json` | Complex Portal full native public JSON at `/intact/complex-ws/complex/CPX-14819`; 6819 unchanged bytes, SHA-256 `c2784febffa50c9d10fea56f0af0e4d163e2e34a6def5715394623957fcb9214`; original retrieval timestamp was not recorded | Record/participant sequence revisions not stated; native release dates remain separate | 2026-10-06 | [Complex Portal CC0 1.0 data grant](https://raw.githubusercontent.com/Complex-Portal/complex-portal-documentation/master/about/license_privacy.md), including webservice data; provider attribution encouraged; software/publication rights separate |
| `cath/v4_4_0/domain_summary__1htiA00.json` | CATH native full domain summary for `1htiA00`, requested route `v4_4_0`; unchanged public response, 15056 bytes, SHA-256 `f476ec51fe7bba6e1251604c3a8ef05b4bc6b953f5960fef72fba9e19da2189f`. [API documentation](https://github.com/UCLOrengoGroup/cath-api-docs); original retrieval timestamp was not recorded | Response release/record/sequence revisions not stated; route is a request declaration | 2026-10-06 | [CATH CC BY 4.0](https://www.cathdb.info/); attribution required, indicate modifications; parent resource/publication rights remain separate |
| `cath/v4_4_0/domain_summary__1cukA01.json` | CATH native full domain summary for `1cukA01`, requested route `v4_4_0`; unchanged public response, 6626 bytes, SHA-256 `b2824b38a5b930a258f65e71c11d5b285c14aa152c322b4f18b039fe678dc909`. [API documentation](https://github.com/UCLOrengoGroup/cath-api-docs); original retrieval timestamp was not recorded | Response release/record/sequence revisions not stated; route is a request declaration | 2026-10-06 | [CATH CC BY 4.0](https://www.cathdb.info/); attribution required, indicate modifications; parent resource/publication rights remain separate |
| `cath/v4_4_0/domain_summary__3g06A01.json` | CATH native full domain summary for `3g06A01`, requested route `v4_4_0`; unchanged public response, 18549 bytes, SHA-256 `47764bbed4d5639efd56ab4b4f1f739ff98dd317d89a85617d07270a05046b5f`. [API documentation](https://github.com/UCLOrengoGroup/cath-api-docs); original retrieval timestamp was not recorded | Response release/record/sequence revisions not stated; route is a request declaration | 2026-10-06 | [CATH CC BY 4.0](https://www.cathdb.info/); attribution required, indicate modifications; parent resource/publication rights remain separate |
| `cath/v4_4_0/domain_summary__3a85A01.json` | CATH native full domain summary for `3a85A01`, requested route `v4_4_0`; unchanged public response, 9023 bytes, SHA-256 `89529bcf1891e06c758d167681873baa54dd3de3987edf7bffadc90d8836ccb5`. [API documentation](https://github.com/UCLOrengoGroup/cath-api-docs); original retrieval timestamp was not recorded | Response release/record/sequence revisions not stated; route is a request declaration | 2026-10-06 | [CATH CC BY 4.0](https://www.cathdb.info/); attribution required, indicate modifications; parent resource/publication rights remain separate |
| `uniprot_isoforms/P60174.json`; `uniprot_isoforms/P60174-1.fasta`; `uniprot_isoforms/P60174-3.fasta`; `uniprot_isoforms/P60174-4.fasta` | Full unmodified public UniProt parent JSON and selected native isoform FASTA responses. Parent 86279 bytes/SHA-256 `25b200a9f5f22f24d68d7f64445b447770b1875126829b1de2f9e7e01cc6acdd`; FASTA -1: 349 bytes/`4f2e6a59a3fd7c780ca6686dfbbeb67cb2d2812b0f1ccffe7043d27b98c65375`; -3: 386 bytes/`ecb73ad7021fcbc244ad4b42a79354439818dbad69ea56e78ae3a831bf0810dc`; -4: 265 bytes/`79ca8380928aed003ef40f9e29ffb567ea5b5b5db442ea63edbb011d0edd66df`. Native names 1/2/3 correspond to IDs -1/-3/-4 and lengths 249/286/167. | Parent entry version 212/canonical sequence version 4; isoform sequence revisions unstated. Original service release 2026_03 remains separate, with no fixture header declaration or fabricated isoform revision. | 2026-10-06; exact original client retrieval times unrecorded (`null`) | [UniProt CC BY 4.0](https://rest.uniprot.org/help/license), reviewed 2026-10-06; credit UniProtKB and UniProt Consortium. [Official FASTA format](https://www.uniprot.org/help/fasta-headers) and [alternative-product declarations](https://web.expasy.org/docs/userman.html#CC_line). Original bytes remain unmodified; parent/FASTA are independent observations. |
| `swissmodel/metadata__P60174.json` | Full unmodified public [SWISS-MODEL Repository v2 metadata response](https://swissmodel.expasy.org/repository/uniprot/P60174.json), unfiltered: 30 occurrences (29 PDB, one SWISSMODEL), 57 paired alignments and full 249-residue target sequence. 79925 bytes; SHA-256 `71ef900ff67d4b25c3fa3295165ce6c527aae666bf63a000c0f09da5e97e710a`. | Metadata/model/sequence revision unstated; API 2.0, native query time and creation/PDB-release dates stay separate | 2026-10-06; exact original client retrieval time unrecorded (`null`), native query date `2026-10-06T20:01:04.880Z` is retained separately | [Official data terms](https://swissmodel.expasy.org/docs/terms_of_use), reviewed 2026-10-06: CC BY-SA 4.0, source credit, licence link, change indication and share-alike for adaptations. Credit SWISS-MODEL Repository, Bienert et al. (2017), doi:10.1093/nar/gkw1132 and Waterhouse et al. (2018), doi:10.1093/nar/gky427. Parent PDB/UniProt inputs and publication rights remain separate. |
| `amypro/entries.json` | Full unmodified public [AmyPro JSON export](https://amypro.net/data/amypro.json): 125 entries, 156 declared regions and investigated sequences, native categories/prion strings, mutations, parent bounds and publication pointers. 115711 bytes; SHA-256 `9b7d31b89406499611cbd6d349eaaaa8cdd4d065c3fc964c5bbfd51379770cdd`. Individual Python-literal `.json` downloads are not used. | Export/entry/sequence revision unstated; site/footer and HTTP file dates are not assigned as record revisions | 2026-10-06; exact original client retrieval time unrecorded (`null`) | [Official help/download](https://amypro.net/#/help), reviewed 2026-10-06. Separate data grant remains `NOT-STATED`; the resource paper's CC BY-NC 4.0 is not assigned to database exports. Credit AmyPro and Varadi et al., doi:10.1093/nar/gkx950. Original bytes remain local unreleased recovery; no redistribution permission is inferred. |
| `eppic/interface_residues__1hti__1.json` | Full unmodified native public EPPIC `interfaceResidues/1hti/1` GET response: 496 per-side rows (248 per side), including zero areas, 44 quoted `NaN` fractions and all native serial/type/region/entropy fields. 78142 bytes; SHA-256 `b21afdcf1aca5e0974eecc2dc3297808a4f59ed37aba56db5e40e9459b174c61`. Parent context is the separately declared `interfaces__1hti.json` fixture. | Record/sequence/calculation revisions unstated; source serials do not establish canonical or author/label numbering | 2026-10-06; exact original client retrieval time unrecorded (`null`) | Same reviewed EPPIC public-resource terms as the annotation fixtures: separate prediction-data licence remains `NOT-STATED`; GPL software, served API software and paper licences are not assigned to response data. Credit EPPIC/Bliven et al., doi:10.1371/journal.pcbi.1006104. Original bytes remain local unreleased recovery; no new redistribution permission is asserted. |
| `intact/interactions__P60174.mitab`; `intact/interactions__P60174.headers.json` | Full unmodified public native PSICQUIC `id:P60174` MITAB 2.7 response, all 80 rows and 42 columns. Body 898329 bytes; SHA-256 `48b43fc580ad3ba7af9a2446ca6041168768938cca29bb5017c7924cad914762`. Sidecar represents four observed count/service header values and the exact request declaration; it is not an HTTP wire-byte copy. | Record/participant sequence revision unstated; implementation 1.5.3 and specification 1.4 remain separate context | 2026-10-06; exact original client retrieval time unrecorded (`null`) | [Official IntAct/IMEx licence](https://www.imexconsortium.org/about/#licence), reviewed 2026-10-06: CC BY 4.0 for MITAB and service data. Credit IntAct, EMBL-EBI and contributing curation teams; preserve native publication pointers. Software and linked article rights are separate. |
| `alphafill/metadata__P60174.json` | Full unmodified public native AlphaFill metadata GET response for model `AF-P60174-F1`: 55 template hits and 86 transplants, original alignment/donor numbering, clash distances, PAE and validation. 207002 bytes; SHA-256 `129911c1a03216cc15ae03479f2bdb3fb8604712c7ad3a4e866464c1e49bd58c`. | Current metadata revision unknown; native run software 2.1.1/date 2023-12-22 and input-file literal remain separate | 2026-10-06; exact original client retrieval time unrecorded (`null`) | [AlphaFill Usage Policy](https://alphafill.eu/license), reviewed 2026-10-06: free commercial/non-commercial use and original-file redistribution, modified parent attribution and applicable parent AlphaFold terms. Credit AlphaFill/AlphaFold and Hekkelman et al. (2023), doi:10.1038/s41592-022-01685-y. Classified as `FREE-WITH-ACKNOWLEDGEMENT`; BSD software licence is separate. |
| `ligysis/result__P60174__1.html` | Full unmodified public native LIGYSIS result page for HsTIM segment 1, containing two sites and their original score/membership/count/identity literals; page assets are not downloaded or executed. 96597 bytes; SHA-256 `3ccb0df740fe353b1f2a12f1362459e0296e6cfacda1736ca8a4e23479d6aacc`. | Result/source sequence revisions unknown; no website copyright year or article date is assigned as a revision | 2026-10-06; exact original client retrieval time unrecorded (`null`) | [Official about/access page](https://www.compbio.dundee.ac.uk/ligysis/about), reviewed 2026-10-06. Separate dataset redistribution licence not established (`NOT-STATED`); linked [MIT code licence](https://github.com/bartongroup/LIGYSIS-web/blob/master/LICENSE) and article CC BY are not assigned to data. Credit LIGYSIS/Barton Group and Utgés et al., doi:10.1093/nar/gkaf411. |
| `ligysis/mapping__P60174__1__7t0q.json` | Full unmodified original public read-only POST response from [LIGYSIS structure mapping](https://www.compbio.dundee.ac.uk/ligysis/get-uniprot-mapping), requested with `pdbId=7t0q`, `proteinId=P60174`, `segmentId=1`. Four directed residue dictionaries, two chain-to-accession declarations and eight remappings; no coordinates or jobs. 9185 bytes; SHA-256 `31cecd5b839f7c513fb2d330dfa618abc86b99d1756a8ab0ee37580e961be836`. | Mapping/structure/sequence revisions not stated; provider code SHA and HTTP date are not scientific revisions | 2026-10-08T07:06:36+00:00; observed public HTTP 200 | [Official access/credit page](https://www.compbio.dundee.ac.uk/ligysis/about), reviewed 2026-10-08. Dataset sharing permission remains unknown (`NOT-STATED`); linked MIT applies to code. Credit LIGYSIS/Barton Group and Utgés et al., doi:10.1093/nar/gkaf411. Local unpublished qualification only. |
| `glygen/protein__P60174.json` | Unmodified full public native GlyGen protein detail GET response for HsTIM; includes source sequence P60174-1, three glycosylation rows and thirteen phosphorylation rows with native categories, isoform correspondence comments and original support pointers. SHA-256 `81c1dc5ea38978d8c507ea86886005baebf2b035253a7a19adccf7c2ae28f481`; 432627 bytes. Other response sections remain raw and unqualified. | Protein/source sequence revision unknown; native history says introduced in release 1.8.25, which is not a current record revision | 2026-10-06; exact original client retrieval time unrecorded (`null`) | [GlyGen licence](https://www.glygen.org/license.html), reviewed 2026-10-06, applies CC BY 4.0 to database sets; [official licence page source](https://github.com/glygener/glygen-frontend/blob/master/src/pages/License.js). Credit GlyGen and original annotation providers. Contributing-source terms and publication rights remain separate. |
| `eppic/entry__1hti.json`; `eppic/interfaces__1hti.json`; `eppic/assemblies__1hti.json` | Unmodified public native EPPIC REST v3 response bytes for 1HTI: exact entry/run context, nine interfaces and three assemblies (including unit-cell ID 0). Entry SHA-256 `948a1fde23a6b81cc2646a7952d07b8f3e15c08a60a6371faf68a4972defdd69`; interfaces `681ab10013e975c2e33073861a51d13b7c1e0a314ccbf9405fe822613558ce2d`; assemblies `e293ee5a35165c7178811d49f1b0632aa71505ef56f7ea655ddd85aad1d203c0`. | Prediction-record revision unknown; native run parameters state EPPIC version/build `NA`, UniProt `2026_01`, separately from entry releaseDate | 2026-10-06; exact original client retrieval times unrecorded (`null`) | Official [public data download route](https://www.eppic-web.org/downloads), reviewed 2026-10-06. Separate prediction-data reuse licence not established (`NOT-STATED`). GPL software and Apache 2.0 served API documentation are not assigned as prediction-data licences. Credit EPPIC and Bliven et al. (2018), doi:10.1371/journal.pcbi.1006104. |
| `pdb_redo/entry__1cbs.json`; `pdb_redo/versions__1cbs.json` | Unmodified native public PDB-REDO databank data.json and versions.json bytes. Full properties, original/redo residue-angle arrays, input revisions, all software versions and used flags retained. Entry SHA-256 `b61c728e49ac0ffdde336360f229b3b8940da1b1737ac8e584d1d79db34a6cbf`; versions `9fd8a90154eefc30316c3b6585aa63964aada47e74df30ec927480721d6e30ad`. | Databank record revision unknown; native pipeline 8.22, creation date 2026-09-02 and input revisions retained separately | 2026-10-06; exact original client retrieval times unrecorded (`null`) | Official [PDB-REDO Usage Policy](https://pdb-redo.eu/license), reviewed 2026-10-06: commercial/non-commercial use and redistribution of original files; modified files require parent attribution. Credit PDB-REDO and original structure authors; parent PDB terms apply where applicable. Classified as `FREE-WITH-ACKNOWLEDGEMENT`, without assigning a Creative Commons licence. |
| `pdbe_validation/global_percentiles__1hti.json`; `pdbe_validation/global_percentiles__1cbs.json` | Unmodified native PDBe `/api/validation/global-percentiles/entry/<pdb_id>` JSON response bytes. 1HTI retains three metrics; 1CBS retains five. Raw values, archive-wide and comparable-entry percentiles remain literal. SHA-256: 1HTI `e2a53971c2e5b2d228cd648726d5f418959a5e79dc623b36c9d8321499bb2c3d`; 1CBS `fb6374c0276e3b5aa1c09233cdaad644801241f1f014d6ef9bacf09dcfd49607`. | Validation/statistical revision not stated; current documented API service 2.10.9 is not a data revision | 2026-10-06; exact original client retrieval time unrecorded (`null`) | [EMBL-EBI Terms of Use](https://www.ebi.ac.uk/about/terms-of-use/), reviewed 2026-10-06; original-owner rights remain applicable. Separate API-response reuse licence not established. [wwPDB CC0](https://www.wwpdb.org/about/usage-policies) explicitly covers archive data files; this is not assigned as a separate API-response licence, and PDBe-KB terms are not borrowed. |
| `mobidb/annotations__P60174.json`; `mobidb/annotations__P37840.json`; `mobidb/annotations__P60174.headers.json`; `mobidb/annotations__P37840.headers.json` | Unmodified native MobiDB v1 single-protein JSON export body bytes. All annotation sets, complete source sequences, provenance, series/measurement semantics, native coverage and representation issues retained. Headers are JSON representations of the observed HTTP header values, not wire-byte copies. P60174 body SHA-256 `ff827772f4e6f05d057eb005d5791168a660172f0b0fa072d9af623b54410456`, header representation SHA-256 `822eb16f0a73d384ef0487309c4d359dc320d6f5e5f817633b6afb4b05584016`; P37840 body SHA-256 `2bb758834ea0bf2c5c7582e261027f5990d9ff76c1538a0854ce5984b209b5ea`, header representation SHA-256 `75598114b2315aa1f4a0a08f3189cfceeaa15e150923a2bf390f00d77a294cc6`. | Database 7.0, release 2026_07; API v1, retained separately | 2026-10-06; exact original client retrieval time unrecorded (`null`); native HTTP Date remains header context | CC BY 4.0 under [MobiDB License & policy](https://mobidb.org/about#license), reviewed 2026-10-06. Preserve provider/method/aggregation provenance. Native annotation basis is not MOLI Evidence; original PTM experimental basis is not retained by the provider. |
| `sifts/mappings__1hti.json` | Unmodified native PDBe SIFTS UniProt segment response for public 1HTI; both P60174 chain mappings, entity/internal/author numbering and insertion fields retained. SHA-256 `c89e616ce17f23da172b5dd044e071a166e9db22a7639a7beb6cfd1566470a78`. | Release and referenced sequence revisions not stated | 2026-10-06; exact original client retrieval time unrecorded (`null`) | [EMBL-EBI Terms of Use](https://www.ebi.ac.uk/about/terms-of-use/), linked by the official SIFTS resource, reviewed 2026-10-06. No separate SIFTS-wide licence established; original-owner rights remain applicable. No PDBe-KB licence is assigned by inference. |
| `alphamissense/alphafold/P60174.json`; `alphamissense/AF-P60174-F1-aa-substitutions.csv` | Unmodified native AlphaFold DB discovery response and its declared canonical HsTIM AlphaMissense artifact. Discovery retains one canonical and two isoform descriptors; only the canonical artifact is fetched. CSV keeps all 4731 native substitutions and original CRLF bytes. Discovery SHA-256 `f2ec3d0776b465f5264a4ebc9bc041b33da224e61dae8979e93ca34aef70b15e`; CSV SHA-256 `d5831f6d4971e3440a51c665de67443ad79b8ff9910788e419a0899c963a8796`. | Host model v6; AlphaMissense prediction-artifact revision not stated. Host version/date is not the score version. | 2026-10-06; exact original retrieval time unrecorded (`null`) | CC BY 4.0 for predictions, stated in the [official AlphaMissense README](https://github.com/google-deepmind/alphamissense#alphamissense-predictions-license); credit DeepMind and Cheng et al., Science (2023), doi:10.1126/science.adg7492. Host metadata follows AlphaFold DB CC BY 4.0. No source-code or article fragments copied. |
| `uniparc/search__BCE4A7FC8BCF0133FB4675828B77BA95.json`, `uniparc/search__1083FEF796B0D0E01493589D64C5A193.json` | UniProt Consortium, [UniParc](https://www.uniprot.org/help/uniparc) public checksum search pages for UPI002E8FD3CF and UPI001D5D8D4B. Native results, selected headers and original wire SHA-256 retained in the decoded fixture envelope. | 2026_04 | 2026-12-15 UTC | [CC BY 4.0](https://rest.uniprot.org/help/license) |
| `uniparc/A0A8T0DDY8.json` | UniProt Consortium, original [UniProtKB A0A8T0DDY8](https://rest.uniprot.org/uniprotkb/A0A8T0DDY8.json) response for the current reference control. | 2026_04, entry 12, sequence 1 | 2026-12-15 UTC | [CC BY 4.0](https://rest.uniprot.org/help/license) |
| `uniparc/search__A8D44FC2C980A7677A3B54788D0FA323.json` | UniParc (UniProt Consortium), native MD5 search for the public HsTIM sequence. Untrimmed response body retained in an explicit query/count/release wrapper and original page receipt. Original body SHA-256 `5ce9fffb29818f15d00df60948f0d5788c5b5656d84e39c577beea2db8cef186`; wrapper SHA-256 `2c3ba4abdcae3b299a9b623403ace4c186001c353d681b11851874ed8086ddd6`. Nine returned UniProtKB references include historical revisions and an isoform; 457 is the native count of all cross-references, not UniProt candidates. | header release `2026_03`, not a sequence revision; native entry dates retained | 2026-10-06; exact original retrieval time not recorded (`null`); retained server `Date` is not independent retrieval proof | CC BY 4.0 under the official [UniProt licence](https://rest.uniprot.org/help/license); credit UniParc / UniProt Consortium. Other referenced databases retain their own rights. |
| `disprot/records__P37840.json` | DisProt, native `https://disprot.org/api/search?acc=P37840` response for alpha-synuclein (DP00070); entry identity, full native sequence, counts and all 22 returned regions kept. Unrelated fields, publication quotations and HTML references omitted; native region coordinates/revisions/reference ids unchanged. The response declares 40 regions, so this default subset is incomplete. Original response SHA-256 `051e7280c99230903d26f8a55f01d0805ab7bde57c36036cd90204c97c625a49`; trimmed fixture SHA-256 `37ba18b6ca95cc53b8c8305a43bdc09e5290d38c4e4b0fb388e8f30714f579af` | global release not stated; native region revisions retained, not global versions | 2026-10-06 | CC BY 4.0, as stated on [DisProt](https://disprot.org/); credit DisProt. Linked article rights remain separate; no article text retained |
| `P00938.json`, `P35372.json`, `P52270.json`, `P52789.json`, `P60174.json`, `P60175.json`, `Q6FHP9.json`, `V9HWK1.json`, `A0A140VJM9.json` | UniProtKB (UniProt Consortium) | release 2026_03 | 2026-09-23 | CC BY 4.0 |
| `P00648.json` | UniProtKB (UniProt Consortium), barnase of *Bacillus amyloliquefaciens*, a public test system for interface mutations | release 2026_03 (entry version 146) | 2026-09-29 | CC BY 4.0 |
| `Q9Y2T5.json` | UniProtKB (UniProt Consortium), human GPR52, a public test system for GPCR numbering (GPCRdb) | entry version 170 | 2026-09-30 | CC BY 4.0 |
| `Q4DV43.json` | UniProtKB (UniProt Consortium), the TIM of *T. cruzi* strain CL Brener (TrEMBL), TcTIM's genome-strain entry, a public test system (#103) | entry version 97 | 2026-10-01 | CC BY 4.0 |
| `O75716.json` | UniProtKB (UniProt Consortium), human STK16, a public test system for kinase pockets (KLIFS) | entry version 221 | 2026-09-30 | CC BY 4.0 |
| `mondo/mondo.obo` | MONDO (Monarch Initiative), release v2026-09-01: the file's header and the whole stanzas of 63 terms: those equivalent to the diseases on the HsTIM and benznidazole fixtures, plus type 2 diabetes mellitus and its parent, and an obsolete term and its replacement; unchanged | v2026-09-01 | 2026-09-29 | CC BY 4.0 |
| `medgen/concepts.json` | MedGen (NCBI), the record UID of each MedGen concept id naming a condition in the ClinVar fixture (esearch by concept id, then esummary), and the database's last update; only the ids are kept | last update 2026/09/28 23:56 | 2026-09-29 | US public domain (NLM policy) |
| `skempi/skempi_v2.csv` | SKEMPI 2.0 (Jankauskaitė et al. 2019), the 105 rows of the barnase–barstar complexes (1BRS, 1B2S, 1B2U, 1B3S, 1X1W, 1X1X), header kept; a subset of the whole file, rows unchanged | 2.0 (CSV of 2018-06-06) | 2026-09-29 | CC BY 4.0 |
| `Q4D3W2.json`, `Q4QGX0.json` | UniProtKB (UniProt Consortium), a *T. cruzi* and an *L. major* entry with PHI-base records | release 2026_03 | 2026-09-27 | CC BY 4.0 |
| `phi_base/*.json` | PHI-base 5 (Zenodo record 21196331), the curation sessions naming Q4D3W2, H2DQH1 and Q4QGX0, as split by `sabueso.tools.db.phi_base.split_release` | 5.6 | 2026-09-27 | CC BY 4.0 (cite PHI-base; Urban et al., Nucleic Acids Res. 2025) |
| `uniprot_search/TIM__5693.json` | UniProt Consortium, complete public UniProtKB search for `(protein_name:"TIM") AND (organism_id:5693)`, one result P52270. Used in Sabueso #159. | release 2026_04 | 2026-12-08 | [CC BY 4.0](https://rest.uniprot.org/help/license) |
| `uniprot_search/*.json` | UniProtKB search responses; refreshed with lineage and gene-locus cross-references, and the Trichomonas vaginalis search added, on 2026-09-25 (same release, same results) | release 2026_03 | 2026-09-23 | CC BY 4.0 |
| `uniprot_search/tctim_exact_20261208.json` | Original UniProtKB response for the exact TcTIM name and taxon 5693 | release 2026_04 | 2026-12-08 | CC BY 4.0 |
| `alphafold/*.json` | AlphaFold DB (Google DeepMind and EMBL-EBI), prediction API responses | model version 6 | 2026-09-25 | CC BY 4.0 |
| `alphafold_complex/alphafold/A0A3Q8IMM9-complexes.json`, `alphafold_complex/gzip/AF-0000000073991892-model_v1.cif.gz`, `alphafold_complex/gzip/AF-0000000073991892-predicted_aligned_error_v1.json.gz`, `alphafold_complex/gzip/AF-0000000073991892-confidence_v1.json.gz` | Original expanded AlphaFold DB API body and native gzip bodies of the three versioned artifact URLs (Forgejo #169). The fixture extension describes the bytes from the provider. | `AF-0000000073991892` v1 | 2026-12-11 | [CC BY 4.0](https://alphafold.ebi.ac.uk/faq). Credit AlphaFold DB, Google DeepMind, EMBL-EBI and the NVIDIA complex dataset. |
| `alphafold_complex/alphafold/P48499.json`, `alphafold_complex/alphafold/P48499-complexes.json`, `alphafold_complex/AF-0000000066251434-v1.cif.gz`, `alphafold_complex/AF-0000000066251434-v1.pae.json.gz`, `alphafold_complex/AF-0000000066251434-v1.plddt.json` | Original default and expanded prediction API bodies and the original ModelCIF, PAE and pLDDT from the [complex entry](https://alphafold.ebi.ac.uk/entry/AF-0000000066251434). Repository gzip wrapping preserves the source bytes on decoding. | `AF-P48499-F1` v6 and `AF-0000000066251434` v1 | 2026-12-11 | [CC BY 4.0](https://alphafold.ebi.ac.uk/faq). Credit AlphaFold DB, DeepMind and EMBL-EBI and the NVIDIA complex dataset. |
| `ncbi_taxonomy/*.json` | NCBI Taxonomy (NCBI/NLM), Datasets API taxon records, trimmed to id, name, rank, lineage and BLAST name | Datasets API 18.37.0 | 2026-09-25 | US public domain (NLM policy) |
| `ncbi_gene/*.xml` | NCBI Gene (NCBI/NLM), Entrez E-utilities `efetch` gene records (XML), as returned | E-utilities | 2026-09-26 | US public domain (NLM policy) |
| `bindingdb/*.json` | BindingDB, REST `getLigandsByUniprots` responses for P52270 and P60174 | — | 2026-09-25 | **CC BY-SA 3.0** handling retained for rows of unstated origin. The original review recorded CC BY 3.0 for curation. [BindingDB](https://www.bindingdb.org/rwd/bind/info.jsp) now lists CC BY 4.0 for its curation and CC BY-SA 3.0 for ChEMBL imports. |
| `pubchem_bioassay/*.json` | PubChem BioAssay (NCBI/NLM): assays linked to P52270 and P60174, their summaries, concise tables and the InChIKeys of their compounds | — | 2026-09-25 | US public domain (NLM policy); deposited data keeps its depositor's terms: these assays were deposited by ChEMBL (**CC BY-SA 3.0**) and BindingDB |
| `rcsb/*.json` | RCSB PDB (wwPDB archive), GraphQL entry data; assemblies added and 3Q37 retrieved 2026-09-24; all refetched with mutations, tags, unobserved residues, refinement and dates, and 2OMA, 2VOM, 4HHP and 4UNK added, 2026-09-25; refetched with author numbering, and 2V5B and 1WYI added, 2026-09-26 (1KLG kept from 2026-09-25: RCSB answered it only partially that day); all refetched with the program that assigned each instance feature (`provenance_source`), 2026-09-27, each answered completely, 1KLG included; 1BRS (barnase–barstar) added 2026-09-29; 2BUJ (STK16) and 6LI0 (GPR52, with OPM's and PDBTM's membrane segments) added 2026-09-30 | — | 2026-09-23 | CC0 1.0 |
| `tim_comparison/pdb_ccd/*.json` | [Human TIM component identities](#human-tim-component-identities), seven original RCSB REST responses | Individual CCD revisions in the responses | 2026-12-31 UTC | CC0 1.0, RCSB PDB and wwPDB CCD |
| `pdb_ccd/BTS.json`, `pdb_ccd/PGA.json`, `pdb_ccd/SO4.json` | wwPDB Chemical Component Dictionary, served by RCSB PDB | — | 2026-09-23 | CC0 1.0 |
| `pdb_ccd/HEM.json` | wwPDB Chemical Component Dictionary, original RCSB chemical component response in the deposited entity inventory control above. | — | 2026-12-06 UTC | CC0 1.0 |
| `coordinates/4hhb.bcif.gz`, `pdb_ccd/G3P.json`, `pdb_ccd/HEM.cif`, `pdb_ccd/G3P.cif` | Original RCSB PDB coordinates, component response and wwPDB CCD files for the deposited ligand controls above | 4HHB 4.3, HEM 2026-11-20, G3P 2024-09-27 | 2026-12-27 UTC | CC0 1.0 |
| `pdb_ccd/GOL.json`, `pdb_ccd/HEX.json`, `pdb_ccd/PEG.json`, `pdb_ccd/PGE.json` | wwPDB Chemical Component Dictionary, [RCSB GraphQL](https://data.rcsb.org/graphql) public components decoded and re-encoded by `OnlineCCDClient` for the TcTIM ligand inventory. Hashes in [fixture delivery](../devguide/sources/fixture_delivery.json). | No component version returned | 2026-12-15 UTC | [CC0 1.0](https://www.rcsb.org/pages/usage-policy). Credit wwPDB and RCSB PDB. |
| `pdbe_pisa/assembly__1TCD__1.json` and `pdbe_pisa/interface__1TCD__1__1.json` | Original [PDBePISA assembly](https://www.ebi.ac.uk/pdbe/api/pisa/assembly/1tcd/1) and [interface](https://www.ebi.ac.uk/pdbe/api/pisa/interface/1tcd/1/1) responses. SHA-256 `eb82c009f47f81f9bf97cdee4a3551918f1596de6cf952e1d690a61c37b95fec` and `d30caa5ecc20ad75c4f5af2d830c2407c685b06f9e0e72b45004bd27eef9d6c5`. | PISA 2.0 in assembly response | 2026-12-08 | [CC BY 4.0, PDBe-KB and CCP4](https://github.com/PDBe-KB/pdbe-pisa-json#license) |
| `pdbe_pisa/assembly__5ZFX__1.json`, `pdbe_pisa/assembly__5ZFX__2.json`, `pdbe_pisa/interface__5ZFX__1__1.json`, `pdbe_pisa/interface__5ZFX__2__1.json`, `pdbe_pisa/assembly__1TPD__2.json` | Original PDBePISA responses for 5ZFX [assembly 1](https://www.ebi.ac.uk/pdbe/api/pisa/assembly/5zfx/1) and [assembly 2](https://www.ebi.ac.uk/pdbe/api/pisa/assembly/5zfx/2), their individual interfaces [1/1](https://www.ebi.ac.uk/pdbe/api/pisa/interface/5zfx/1/1) and [2/1](https://www.ebi.ac.uk/pdbe/api/pisa/interface/5zfx/2/1), and [1TPD assembly 2](https://www.ebi.ac.uk/pdbe/api/pisa/assembly/1tpd/2). SHA-256 values in the [delivery inventory](../devguide/sources/fixture_delivery.json). | PISA 2.0 in assembly responses | 2026-12-15 UTC | [CC BY 4.0, PDBe-KB and CCP4](https://github.com/PDBe-KB/pdbe-pisa-json#license) |
| `rcsb_structural_context/rcsb/5ZFX.json` | RCSB GraphQL entry decoded and re-encoded for the public multi-assembly comparison. | 5ZFX revision 1.1 (2023-11-22) | 2026-12-15 UTC | [CC0 1.0](https://www.rcsb.org/pages/usage-policy). Credit RCSB PDB and wwPDB. |
| `rcsb_structural_context/rcsb/1MO0.json`, `rcsb_structural_context/rcsb_headers/1MO0.xml.gz`, `rcsb_structural_context/rcsb_headers/5ZFX.xml.gz`, `rcsb_structural_context/coordinates/1mo0.bcif.gz`, `rcsb_structural_context/coordinates/5zfx.bcif.gz` | Decoded and re-encoded RCSB GraphQL entry, original wwPDB no-atom PDBML headers and original RCSB BinaryCIF coordinates for the [1MO0](https://www.rcsb.org/structure/1MO0) and [5ZFX](https://www.rcsb.org/structure/5ZFX) reference controls. SHA-256 values in the [delivery inventory](../devguide/sources/fixture_delivery.json). | 1MO0 revision 1.4 (2024-04-03), 5ZFX revision 1.1 (2023-11-22) | 2026-12-15 UTC | [CC0 1.0](https://www.rcsb.org/pages/usage-policy). Credit RCSB PDB and wwPDB. |
| `rcsb_structural_context/uniprot/Q10657.json`, `rcsb_structural_context/uniprot/A0A074Z863.json` | UniProt Consortium, original UniProtKB [Q10657](https://rest.uniprot.org/uniprotkb/Q10657.json) and [A0A074Z863](https://rest.uniprot.org/uniprotkb/A0A074Z863.json) records for the partial and full reference controls. | Entry/sequence versions 162/2 and 42/1 respectively | 2026-12-15 UTC | [CC BY 4.0](https://rest.uniprot.org/help/license) |
| `pdb_ccd_charge/capture.json`, `pdb_ccd_charge/pdb_ccd/*.json`, `pdb_ccd_charge/wire/*.json` | Public SO4 CCD formal-charge declaration: unchanged complete GraphQL wire/request, separately decoded component and capture hashes; direct fixture preparation without a Sabueso acquisition trace | Native release not retained | 2026-11-11 UTC | Source API data CC0 1.0 under the RCSB usage policy above; authored request/capture metadata MIT. Credit RCSB PDB and wwPDB CCD. |
| `pdbe_kb/*.json` | PDBe-KB (EMBL-EBI), ligand binding sites (2026-09-23) and interface residues (2026-09-24) | — | 2026-09-23 | CC BY 4.0 |
| `interpro/*.json` | InterPro (EMBL-EBI), site residues from the CDD member database | InterPro 110.0 | 2026-09-23 | see note below |
| `string/*.json` | STRING; HsTIM's 50 most confident partners at score ≥ 700, of 78, marked `truncated` 2026-09-29 (refetched: same rows) | 12.0 | 2026-09-23 | CC BY 4.0 |
| `chembl/*.json`, `CHEMBL90555.json` | ChEMBL (EMBL-EBI); CHEMBL90555 added to `chembl/molecules.json` 2026-09-24; `chembl/indications.json` (benznidazole, CHEMBL110) added 2026-09-28 | ChEMBL_37 (released 2026-05-01) | 2026-09-23 | **CC BY-SA 3.0** |
| `diseases/*.tsv`, `diseases/versions.json` | DISEASES (Jensen lab), the filtered rows of HsTIM's Ensembl protein ENSP00000229270 per channel | files of 2026-09-18 (knowledge, experiments) and 2026-09-20 (text mining) | 2026-09-28 | CC BY 4.0 |
| `open_targets/ENSG00000111669.json` | Open Targets Platform, HsTIM's gene (TPI1): its target record and first 20 of 483 associated diseases | data 26.09 | 2026-09-28 | CC0 1.0 |
| `open_targets/diseases/MONDO_0014221.json` | Open Targets Platform, triosephosphate isomerase deficiency: its first 20 of 252 associated targets, in Open Targets' order | data 26.09 | 2026-09-29 | CC0 1.0 |
| `orphadata/en_product6.xml` | Orphadata Science (Orphanet, INSERM), the disorders naming HsTIM (P60174); "Orphadata Science: Free access data from Orphanet. © INSERM 1999." | file of 2026-06-23 | 2026-09-28 | CC BY 4.0 |
| `reactome/P60174.json` | Reactome, HsTIM's pathways, reactions and pathway ancestors | release 97 | 2026-09-28 | CC0 1.0 |
| `clinvar/VCV000012470.2.xml.gz` | [ClinVar, NCBI](https://www.ncbi.nlm.nih.gov/clinvar/variation/12470/), single-allele EFetch VCV XML, lossless gzip, XML SHA-256 `94169d3077e4077029f2429d488901392d5d0363221bcd51da7f2d2c6ddf0e7b` | VCV000012470.2 | 2026-12-15 | US public domain (NLM policy) |
| `clinvar/7167.json` | ClinVar (NCBI), 21 of the 249 variation summaries of TPI1 (GeneID 7167), chosen to cover each kind of record | Build260924-0125.1 | 2026-09-29 | Freely available; credit ClinVar |
| `gnomad/ENSG00000111669.json` | gnomAD (Broad Institute), 18 of the 1,668 variants of TPI1: protein changes on the canonical transcript, on isoform P60174-3's (inside and outside its own segment) and on a transcript UniProt does not state (12-6869106-A-G, added 2026-09-30), and non-coding ones; the gene's transcripts gnomAD annotates (added 2026-09-30) | dataset gnomad_r4 | 2026-09-29, 2026-09-30 | CC0 1.0 |
| `uniref/*.json` | UniProt's UniRef: the clusters of P52270 and the 7 members of UniRef90_P52270 | release 2026_03 | 2026-10-01 | CC BY 4.0 |
| `oma/*.json` | OMA (Dessimoz lab): the cross-references OMA states for P60174 and P52270, 7 of P60174's 3,090 orthologs, and UniProt's accessions for their Swiss-Prot entry names (`entry_names.json`, UniProt search); the OMA protein P52270 is mapped to (`protein_TRYCC03899.json`, added 2026-10-01) | OMA REST API 1.11 | 2026-10-01 | CC BY 4.0 (OMA; UniProt) |
| `sabdab/rcsb_pdb_annotations.json` | SAbDab (Oxford Protein Informatics Group), SAbDab2's annotations of the PDB (`api/rcsb-pdb-annotations`), the 9 antibody instances of 1YY9, 10BT, 9IJR, 9IJS and 9MQI | API 2.1.4 | 2026-09-30 | CC BY 4.0 |
| `gpcrdb/*.json` | GPCRdb, GPR52 (gpr52_human): its receptor entry, its residues with segments and generic numbers, and its seven structures | REST services | 2026-09-30 | CC BY 4.0 |
| `klifs/*.json` | KLIFS (Kooistra lab), STK16 (MPSK1, kinase 280): five entries of the kinase list (AKT1, EGFR, JAK1, JAK1-b, MPSK1), its information, its two structures (2BUJ chains A and B) and chain B's pocket residues | api_v2 | 2026-09-30 | no formal licence; the FAQ states the data is free and open for academia and industry |
| `gnomad/consequences.json` | gnomAD (Broad Institute), the consequence on every transcript of the six TPI1 fixture changes the isoform map would place (variant query) | dataset gnomad_r4 | 2026-10-01 | CC0 1.0 |
| `gnomad/pext_ENSG00000111669.json` | gnomAD (Broad Institute), the pext of TPI1 (GRCh38): 12 coding regions, each with its mean and its value in 49 GTEx v10 tissues, and the gene's transcripts with their exons | gnomad_r4 pext (GTEx v10) | 2026-10-01 | CC0 1.0 (gnomAD; computed from GTEx) |
| `gtex/tissue_site_detail_gtex_v10.json` | GTEx Portal API v2 (`dataset/tissueSiteDetail`, gtex_v10): the 54 tissues of GTEx v10, each with its id, name, tissue site and the ontology term GTEx states (UBERON, or EFO for a cell line); only those fields kept | gtex_v10 | 2026-10-01 | GTEx open-access data, free to use with acknowledgement of the GTEx Portal |
| `gnomad/ENST00000396705.json` | gnomAD (Broad Institute), the same variants as stated on TPI1's canonical transcript (version 10), 9 of its 1,404 | dataset gnomad_r4 | 2026-09-30 | CC0 1.0 |
| `clinicaltrials/studies.json` | ClinicalTrials.gov (NLM), the 16 studies ChEMBL's benznidazole indications cite | API v2 data of 2026-09-25 | 2026-09-28 | US government work; Source: National Library of Medicine |
| `clinicaltrials/references.json` | ClinicalTrials.gov API v2 `studies`, `filter.ids=NCT00123916`, native NCT/title/update and complete `referencesModule` projection, `pageSize=50`; the returned page has no continuation token. Original wire SHA-256 `c6e970a8df25c7d56892afc6eb118e573d981231d1cb27282bdbcca3cd0ead21`. Wrapped with the independently received native version metadata; that timestamp does not verify this page's release coherence. No linked publications/websites/participant data fetched by the registry query | API 2.0.5; `dataTimestamp=2026-10-05T09:00:05`; native study update 2020-03-03 is not a publication year | 2026-10-06 | Registry source terms: Source: National Library of Medicine. Citation/link declarations do not grant rights to linked articles or participant datasets |
| `europepmc/articles/pubmed__18585495.json` | Europe PMC REST `search`, `query=EXT_ID:18585495 AND SRC:MED`, `resultType=core`; native identifiers, title, all nine returned author entries, journal/pages/dates and declared links. Bibliographic projection only, abstract and unrelated fields omitted; no full-text endpoint or declared link consulted. Wire SHA-256 `941bf5f0fd76ea5c6a8ef61caea29cdaf3db600144c7070803a28f20a8f98482` | service 6.9, not article revision | 2026-10-06 | EMBL-EBI service terms, attribution expected; native article licence not stated; no article text retained |
| `europepmc/articles/pubmed__26323937.json` | Europe PMC REST `search`, `query=EXT_ID:26323937 AND SRC:MED`, `resultType=core`; native identifiers, title, all 22 returned author entries, journal/pages/dates and declared links. Bibliographic projection only, abstract and unrelated fields omitted; no full-text endpoint or declared link consulted. Wire SHA-256 `1ae9ef653c92f2bd11ab598129e61c70b30848594b9db0e60d35afd5cbe06d9a` | service 6.9, not article revision | 2026-10-06 | EMBL-EBI service terms, attribution expected; native article licence not stated; no article text retained |
| `europepmc/articles/pubmed__19753491.json` | Europe PMC REST `search`, `query=EXT_ID:19753491 AND SRC:MED`, `resultType=core`; native identifiers, title, all nine returned author entries, journal/pages/dates and declared links. Bibliographic projection only, abstract and unrelated fields omitted; no full-text endpoint or declared link consulted. Wire SHA-256 `6bcb3c63e4c4aae44d730317983dbc7d72f4eb8d6aa8419b2f6c4bd018dda7a9` | service 6.9, not article revision | 2026-10-06 | EMBL-EBI service terms, attribution expected; native article licence not stated; no article text retained |
| `unichem/*.json` | UniChem (EMBL-EBI); vincristine added 2026-09-24; lookups of the BindingDB monomers of the TIM fixtures by source id (`source31__<monomer>.json`) added 2026-09-25 | — | 2026-09-23 | see note below |
| `5978.json`, `66414.json` | PubChem (NCBI/NLM) | — | earlier | US public domain (NLM policy) |
| `europepmc/articles/pubmed__40832834.json` | Europe PMC REST `search`, `query=EXT_ID:40832834 AND SRC:MED`, `resultType=core`; selected native identifiers, title, all six authors (including declared ORCID/affiliation), journal, publication dates/pages, licence and full-text URL declarations. Abstract and unrelated core fields omitted; no full-text endpoint or URL consulted. Original wire SHA-256 `5b07a339c9135436a00abab958251418603da76173286f01585d992b0f0bdd48` | service 6.9, not article revision | 2026-10-04 | EMBL-EBI service terms, attribution expected; native article licence literal `cc by` retained without inferring a version or fragment permission. Bibliographic projection only; independent full-text licence verification for the existing annotation fixture is recorded below |
| `europepmc/P60174.json` | Europe PMC (EMBL-EBI) REST search `ACCESSION_ID:P60174 AND ACCESSION_TYPE:uniprot`: 25 of the 354 articles whose text states HsTIM's accession (the 24 newest and a preprint), ids and bibliographic data only (#92) | service 6.9 | 2026-09-29 | EMBL-EBI terms of use (no restrictions of its own; attribution); no article text is kept |
| `europepmc/annotations/PMC_PMC12400196.json` | Europe PMC Annotations API `annotationsByArticleIds`, `articleIds=PMC:PMC12400196`, `type=Accession Numbers`; complete seven-annotation response, including a located P60174 mention in a figure. Kontellas et al., *Triosephosphate isomerase from Fasciola hepatica: high-resolution crystal structure as a drug target*, DOI [10.1107/S2053230X25006454](https://doi.org/10.1107/S2053230X25006454), [PMC12400196](https://europepmc.org/articles/PMC12400196) | no release stated | 2026-10-02 | Article **CC BY 4.0**, verified in its full-text XML `license_ref`; annotation provider Europe PMC under EMBL-EBI terms, attribution expected. Only API text fragments are stored, not the full article |
| `europepmc/annotations/MED_18562316.json` | Europe PMC Annotations API, `articleIds=MED:18562316`, `type=Accession Numbers`; answered with an empty annotations list (#92). This does not establish that the article contains no accession | no release stated | 2026-10-02 | EMBL-EBI terms of use, attribution expected; no article text is kept |
| `chebi/compounds.json` | ChEBI 2.0 (EMBL-EBI) API, 7 entries: vincristine and ligands of the TIM fixtures, with the fields Sabueso reads (structure, classes, roles, definition, stars) (#83) | — | 2026-09-30 | CC BY 4.0 |
| `pubchem/titles__66414_3717450_2244.json` | Full unchanged public [PubChem PUG-REST property response](https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/66414,3717450,2244/property/Title,MolecularWeight,MolecularFormula,XLogP,TPSA,HBondDonorCount,HBondAcceptorCount,RotatableBondCount,InChI,InChIKey,SMILES,ConnectivitySMILES/JSON), including native summary-page titles and existing compound properties. 2202 bytes; SHA-256 `546d7d0dfda191b17b90986531817b9a71541c593d3039c7f72c577816a95f1a`. | Source record revision unstated; retrieval is not a release | 2026-10-08T13:28:41.378512+00:00 | US public domain ([NLM policy](https://www.ncbi.nlm.nih.gov/home/about/policies/)); deposited data retains its depositor terms. PubChem/National Library of Medicine attribution. |
| `pubchem/structures.json`, `pubchem/3717450.json` | PubChem (NCBI/NLM) PUG REST: structure lookups (vincristine's SMILES, its SMILES without stereocentres, its InChI, a structure PubChem does not hold, an unreadable SMILES), and the property table of CID 3717450 (vincristine with undefined stereochemistry) (#93) | — | 2026-09-29 | US public domain (NLM policy) |
| `pubchem/2519.json` and the caffeine entry in `pubchem/structures.json` | PubChem (NCBI/NLM) property table and SMILES lookup for caffeine | Source revision unstated | 2026-12-08 | US public domain (NLM policy) |
| `bigsoldb/caffeine_2_0.json` | Original BigSolDB CSV rows for caffeine CID 2519 with their original row numbers | 2.0 | 2026-12-07 | CC BY 4.0 |
| `2NZT.json` | RCSB PDB entry | — | earlier | CC0 1.0 |
| `frozen_packets/*.json` | Historical `packet_aspects@5` literature index, generated with Sabueso's packet code at commit `0ec1423e8291f2eaab701ba942cd78266f3fd431` from the existing published `schema_0.3.10__P60174.json` card, before implementing `packet_aspects@6`; a derived compatibility artifact, not a raw provider response or a newly published package | `knowledge_packet@3`, `packet_aspects@5` | 2026-10-02 | Each part keeps its source's licence, as declared for the frozen card below |
| `frozen_cards/*.json` | Sabueso cards built from the fixtures above by a published release, kept to test that later versions still read them (#42). `schema_0.3.0__P52270.json`: the published conda package `sabueso=0.1.1` (uibcdf channel; card schema 0.3.0). `schema_0.3.1__P52270.json`: the release 0.2.0 candidate, built as its conda package and installed in a clean environment (card schema 0.3.1). Both were run on the UniProt, RCSB PDB and ChEMBL fixtures. `schema_0.3.2__P52270.json`: the release 0.3.0 candidate, built and installed the same way (card schema 0.3.2), run on the UniProt, RCSB PDB, ChEMBL, PDBe-KB and AlphaFold DB fixtures, with curated statements under a placeholder DOI (`doi:10.0000/frozen-card`) that claim nothing about the literature. `schema_0.3.3__P60174.json`: the release 0.3.1 candidate, built and installed the same way (card schema 0.3.3), run on the HsTIM UniProt, RCSB PDB, ChEMBL, PDBe-KB and AlphaFold DB fixtures, so that it holds AlphaFold models of isoforms. `schema_0.3.4__P52270.json`: the release 0.4.0 candidate, built and installed the same way (card schema 0.3.4), run on the TcTIM UniProt, RCSB PDB (every entry UniProt lists, with mutations, constructs and observed residues), ChEMBL (first 25 records), PDBe-KB, InterPro, AlphaFold DB, NCBI Taxonomy, BindingDB and UniChem fixtures. PubChem BioAssay is left out to keep the card small: its copies pull in every ChEMBL record they point to. `schema_0.3.5__P60174.json`: the release 0.5.0 candidate, built and installed the same way (card schema 0.3.5), run on the HsTIM UniProt, RCSB PDB (1HTI, 1WYI, 2VOM, 4UNK: author numbering, an author-defined tetramer, two mutants), ChEMBL (first 25 records), PDBe-KB, InterPro, AlphaFold DB, NCBI Taxonomy, BindingDB and UniChem fixtures. `schema_0.3.6__P60174.json`: the release 0.6.0 candidate, built and installed the same way (card schema 0.3.6), run on the same fixtures plus STRING, DISEASES (three channels), Open Targets, Orphadata, Reactome, ClinVar and gnomAD: isoforms, secondary structure, disease associations, pathways, and clinical and population variants placed in UniProt numbering. `schema_0.3.7__P60174.json`: the release 0.7.0 candidate, built and installed the same way (card schema 0.3.7), run on the same fixtures plus MedGen, MONDO (disease identity and hierarchy) and Europe PMC (text-mined accession mentions): every SourceAssertion states how it entered. `schema_0.3.8__P60174.json`: the release 0.8.0 candidate, built and installed the same way (card schema 0.3.8), run on the same fixtures plus gnomAD's pext and canonical-transcript answers, OMA's orthologs, and KLIFS, GPCRdb and SAbDab (not found for TPI1). `schema_0.3.9__P52270.json`: the release 0.9.0 candidate, built and installed the same way (card schema 0.3.9), run on the TcTIM fixtures of `schema_0.3.4__P52270.json` plus UniRef (its clusters, and the members of UniRef90_P52270, among them CL Brener's Q4DV43) and OMA (which maps P52270 to CL Brener's entry, so its orthologs are not joined). `schema_0.3.10__P60174.json`: the release 0.10.0 candidate, built and installed the same way (card schema 0.3.10), run on the fixtures of `schema_0.3.8__P60174.json` plus GTEx's tissue terms for the pext's 49 tissues; it also holds UniProt's Ensembl transcripts per isoform | — | 2026-09-24 | each part keeps its source's licence; the ChEMBL part is **CC BY-SA 3.0** |
| `frozen_cards/schema_0.3.11__P60174.json` | Sabueso 0.12.0 preliminary local Conda candidate from commit `01d5bf2474ac9765f162d88b3ab52c7d25714124`, archive SHA-256 `5cd6b0fb3a16a4da37d6d875f9b4a1e57282cb7de71b0e1e49007405030e86a7`, installed normally in a clean Python 3.14.7 prefix. Generated from the existing public UniProt P60174, RCSB 1HTI/1KLG/4UNK and Europe PMC PMC12400196 annotation fixtures above; retains located protein and derived structure mentions, source assertions and sealed quantities. Candidate compatibility record, not a published release claim; source/archive/writer checks are in `devtools/conda-build/receipts/sabueso_0.12.0_local_schema_freeze_2026-10-03.json` | card schema 0.3.11, frozen for candidate 0.12.0 | 2026-10-03 (generation; existing source retrieval dates above) | Each part keeps its source licence: UniProt and article fragments CC BY 4.0, RCSB CC0 1.0; Europe PMC attribution/EMBL-EBI terms |
| `frozen_cards/schema_0.3.12__P60174.json` | Sabueso 0.13.0 preliminary local Conda candidate from commit `c236e4f30db6c15e09e76ae0892ea2f71802665d`, archive SHA-256 `6f461bd1ca13ebfeda60cd724ec6b5af9fa5c46348e3fae82d36afac6dc3840c`, installed normally in an independent Python 3.14.7 prefix with public dependencies. Existing public UniProt P60174, RCSB 1HTI/1KLG/4UNK, Europe PMC PMC12400196 annotation and PMID 40832834 article-metadata fixtures; includes explicitly synthetic repository-authored text (`Synthetic schema example: UniProt:P60174`), not an article quotation or scientific finding, with unknown stored fragment rights. Retains original literal extraction/bibliographic support and sealed quantities. Source/archive/writer qualification: `devtools/conda-build/receipts/sabueso_0.13.0_local_schema_freeze_2026-10-05.json` | card schema 0.3.12, frozen for candidate 0.13.0 | 2026-10-05 (generation; existing source retrieval dates above) | Source parts retain UniProt CC BY 4.0, RCSB CC0 1.0 and Europe PMC attribution/EMBL-EBI terms; synthetic repository text follows MIT |
| `frozen_cards/schema_0.3.13__P60174.json` | Sabueso 0.14.0 preliminary local Conda candidate from commit `5fbd3edead997222bde702dba1c80d733a87c7fa`, archive SHA-256 `1e2f5e2bc1ec145428477e5838111f9e24f4fc606c465712eec028a809e1a8e7`, installed normally in an independent Python 3.14.8 prefix with the exact public minimum dependencies. Generated from existing public UniProt P60174 and RCSB 1HTI/1KLG/4UNK fixtures; stored retrieval dates remain 2026-09-23 and 2026-09-27 respectively, separate from generation. Retains native UniProt annotations, structures, original assertions and sealed quantities. Writer/source/archive qualification: `devtools/conda-build/receipts/sabueso_0.14.0_local_schema_freeze_2026-10-09.json`; card SHA-256 `f44dc762f25f1c280707e083f8718ef5390a98540bcd1fd2a306a7f7de38cd15`. This is candidate compatibility evidence, not stable publication. | card schema 0.3.13, frozen for candidate 0.14.0 | 2026-10-09 (generation; original retrieval dates above) | Source parts retain UniProt CC BY 4.0 and RCSB CC0 1.0; derived code follows MIT. Credit UniProt Consortium and RCSB/wwPDB; no protected original or private/pilot content. |
| `frozen_cards/schema_0.3.14__P60174.json` | Sabueso 0.16.0 preliminary local Conda candidate `463df2cbb28123a9cc077a64e147a781a20fd231`, archive SHA-256 `1dd3c95ec924b7701d836ccc14a7ff6d49cde46df9372587e5e06c6554a778cb`, installed in a clean Linux x86-64 Python 3.14.10 prefix. Generated from the existing public UniProt P60174 and RCSB 1HTI/1KLG/4UNK fixtures. They retain their original retrieval dates. Card SHA-256 `cf3fdd9e6de927cbe77f7d28f415659cc165cddaa17f88aeaa869b1a29382177`. Writer checks are in `devtools/conda-build/receipts/sabueso_0.16.0_local_schema_freeze_2026-12-02.json`. | Card schema 0.3.14, frozen for Sabueso 0.16.0 | 2026-12-02 (generation) | UniProt Consortium CC BY 4.0 and RCSB/wwPDB CC0 1.0. Derived code follows MIT. |

Modifications: the ChEMBL activity and molecule fixtures keep only the fields the clients
request and drop the `molfile` block; the UniChem fixtures keep the compound's InChIKey,
UCI and source list. The RCSB entries hold the fields the structure query requests, including per-instance
ligand neighbours. The rest are verbatim responses, re-serialised as indented, key-sorted
JSON.

## Attribution

### Native open article for located source review

`europepmc/fulltext/PMC12400196.xml` is the complete, unchanged public Europe PMC
`https://www.ebi.ac.uk/europepmc/webservices/rest/PMC12400196/fullTextXML` response,
retrieved on 2026-10-14. Georgios Kontellas et al., *Triosephosphate isomerase from
Fasciola hepatica: high-resolution crystal structure as a drug target*, Acta
Crystallographica F 81 (2025), 381–387, DOI
[10.1107/S2053230X25006454](https://doi.org/10.1107/S2053230X25006454), PMID 40832834.
Its native `license_ref` explicitly states
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). No article revision is
inferred from retrieval time or service metadata. Europe PMC/EMBL-EBI attribution
and the article's own licence remain separate. The digest and public delivery
decision are recorded in `devguide/sources/fixture_delivery.json`.

Source-review examples identify selected XML fragments and prepare agent-authored
review drafts with original locators and short quotations; they do not alter this
native response or transfer findings between the organisms named in the article.

- **UniProtKB** — © UniProt Consortium, https://www.uniprot.org/terms, distributed under
  CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).
- **RCSB PDB / wwPDB** — data files of the PDB archive are released under CC0 1.0
  (https://creativecommons.org/publicdomain/zero/1.0/). No attribution is required;
  crediting the depositors of each structure is good practice.
- **PDBe-KB** — PDBe-KB consortium, https://www.ebi.ac.uk/pdbe/pdbe-kb, CC BY 4.0, free for
  academic and commercial use. PDBe-KB asks users to cite the PDBe-KB consortium paper.
- **InterPro** — EMBL-EBI, https://www.ebi.ac.uk/interpro/. InterPro data is CC0 1.0, but
  InterPro notes that member-database signature collections may carry their own terms.
  The site residues in these fixtures come from **CDD** (NCBI), a U.S. government work
  under NLM policy, like PubChem.
- **STRING** — https://string-db.org, CC BY 4.0.
- **MONDO** — Mondo Disease Ontology, Monarch Initiative, https://mondo.monarchinitiative.org/,
  CC BY 4.0. Cite Mondo and the release (v2026-09-01).
- **SKEMPI 2.0** — https://life.bsc.es/pid/skempi2/, CC BY 4.0 (its terms of download and
  use). Cite: Jankauskaitė J, Jiménez-García B, Dapkūnas J, Fernández-Recio J, Moal IH
  (2019) SKEMPI 2.0: an updated benchmark of changes in protein–protein binding energy,
  kinetics and thermodynamics upon mutation. Bioinformatics 35, 462–469.
- **AlphaFold DB** — Google DeepMind and EMBL-EBI, https://alphafold.ebi.ac.uk, CC BY 4.0.
  Cite Jumper et al., Nature 2021 (AlphaFold) and the AlphaFold DB paper (Varadi et al.).
- **ChEMBL** — EMBL-EBI, https://www.ebi.ac.uk/chembl/, CC BY-SA 3.0 Unported
  (https://creativecommons.org/licenses/by-sa/3.0/).
- **UniChem** — EMBL-EBI, https://www.ebi.ac.uk/unichem/. EMBL-EBI adds no restrictions
  of its own beyond those of the original data owners, so the rights of the resources a
  UniChem record points to still apply. The fixtures hold cross-reference identifiers
  (for example a DrugBank accession), not the content of those resources.
- **PubChem** — NCBI/NLM. Works produced by the U.S. government are not subject to
  copyright in the United States; individual depositor contributions may have their own
  terms.

## ChEMBL share-alike

ChEMBL is the only source here with a share-alike clause. What it means in practice:

- The ChEMBL fixtures, including the trimmed copies, are redistributed **under CC BY-SA
  3.0**, with the attribution above. They are not relicensed as MIT.
- Sabueso's code is an independent work that reads these files. It is not an adaptation of
  ChEMBL data, so it stays MIT. The repository is a collection of separately licensed
  works, which CC BY-SA 3.0 allows.
- Anything that *is* an adaptation of ChEMBL data, such as a derived dataset built from
  these records, would have to be shared under CC BY-SA 3.0.
- Isolated factual values quoted in tests and reports (an IC50, a ChEMBL id, a compound
  name) are used to document measured behaviour.

This is a good-faith reading, not legal advice. Before a release that redistributes
larger ChEMBL extracts, or a dataset derived from them, confirm the scope with ChEMBL's
current licence statement.

## Adding a fixture

Add a row above with the source, its version or release, the retrieval date and the
licence. If the source is not already listed, check its licence and attribution first,
and record any restriction in `devguide/LICENSING_AND_COMPLIANCE.md`. Keep fixtures
trimmed to what the tests need.

## APPRIS native human gene exporter (development recovery)

`appris/annotations__ENSG00000111669.json` is the unchanged public default JSON
response from `https://apprisws.bioinfo.cnio.es/rest/exporter/id/homo_sapiens/ENSG00000111669?format=json`,
received on 2026-10-06 (exact original retrieval timestamp unrecorded): 252247 bytes,
SHA-256 `e9b7a1f300e76ac359bfc845af03b28f043c9c5b6db14b41a670dd6794de5a95`.
It contains 1010 native occurrences, 60 principal-isoform rows and 21 distinct
transcript references, including repeated/conflicting declarations. Native
genomic coordinates, source labels and note/score/flag strings are unmodified;
assembly/dataset/record/sequence revisions are not stated by these rows.
APPRIS's [official statement](https://appris.bioinfo.cnio.es/partials/license.html)
declares CC BY-NC-SA 4.0: credit APPRIS, link the licence, indicate adaptations,
retain noncommercial use and share-alike obligations. Linked method inputs and
publications retain independent terms; none are fetched with this fixture.

## SIGNOR native causal tables (development recovery)

The three `signor/relations__*.tsv` files are unchanged public responses requested
on 2026-10-06. The original exact retrieval timestamps were not recorded. Native
responses have no header and use the documented 28-field order plus an empty
trailing field. P60174 has three rows; its first native interaction is retained,
including regulator SRC, target TPI1 and the original publication/causal context.
P31749 with requested organism 9606 has 456 rows and native taxonomy literals
9606, 10090, 10116, 9534, -1 and blank; none are reassigned to the requested organism.
P31749 with requested organism 10090 returns exactly `No result found.` (16 bytes),
a source query declaration, not gene or biological absence and not HTTP failure.
Scores, residue/sequence strings, DIRECT flags, sentences and modification/complex
context remain source-served literals. Unknown scientific revisions stay explicit.

[SIGNOR's official documentation](https://signor.uniroma2.it/documentation/), read
2026-10-06, declares CC BY 4.0. Credit SIGNOR and contributing curators, link the
licence and indicate adaptations. Linked publications/input resources retain
independent rights and are not acquired with these responses. The curation manual
and SIGNOR 3.0 score documentation describe their own historical method scope;
neither establishes the current export's score model/version or sequence revision.

## HPA native single-gene summary (development recovery)

The public TPI1 response is retained unchanged from
`https://www.proteinatlas.org/ENSG00000111669.json`. This documented route supplies
only a subset of search data. Its RNA/protein categorical summaries do not supply
isoform-resolved assays or establish a measured protein identity. The reader keeps
all native quantitative/context fields; categorical mapping does not project
nTPM, nCPM, pTPM, intensity, concentration, scores or prognostic values.

Credit Human Protein Atlas, the specific gene/data URL and appropriate primary
publications; tissue context includes Uhlen et al. (2015),
doi:10.1126/science.1260419. HPA states CC BY 4.0 for copyrightable database parts
and requires respect for third-party input rights. No images, source code or
publication excerpts are included. The original exact retrieval time and native
dataset/gene/sequence revisions remain unknown.

## ClinGen native gene-disease validity export (development recovery)

The public `https://search.clinicalgenome.org/kb/gene-validity/download` CSV is
retained unchanged, including its native six-row preamble/header/separators and
all 3702 curations. `FILE CREATED: 2026-10-06` is a source file label, not an
observed retrieval time or scientific dataset/sequence revision. Classifications,
mode of inheritance, SOP, expert panel, report namespace and date remain native.
Legacy CGGCIEX report dates may omit timezone; UTC is not filled in.

ClinGen's curated content is dedicated under CC0 1.0. Credit ClinGen, source access
date when actually known and the original panels as requested. The report pointers
are not acquired; publications and external input resources retain separate rights.
No clinical recommendation, strongest classification, protein/isoform or variant
interpretation is inferred. An unlisted gene is distinct from a listed No Known
Disease Relationship declaration and an unavailable/failed response.

## HPO native gene-phenotype release (local unreleased qualification)

`hpo/v2026-09-01/genes_to_phenotype.txt` is the complete unchanged public
[HPO release asset](https://github.com/obophenotype/human-phenotype-ontology/releases/download/v2026-09-01/genes_to_phenotype.txt),
read 2026-10-07 via the download linked by the official JAX website. It contains
333983 six-column rows, 20821704 bytes, SHA-256
`507a17bff9c49e6329fbd88b1f91734fa7e9fdea5c06304044c0892eb6ab248c`.
The first exact acquisition time was not recorded and remains unknown; the dated
release is known from the official redirect, independently of HTTP dates.
No row is rewritten or removed. Credit the Human Phenotype Ontology Consortium
and retain `v2026-09-01`; the supported dataset description is https://hpo.jax.org/.

`hpo/license.component.html` is unchanged public data-licence support from the
[official website source](https://github.com/TheJacksonLaboratory/hpo-web/blob/a85f0fa92835a9f6a37881b89b6260ca3b9f4960/src/app/static/resources/license/license.component.html),
read 2026-10-07, 1764 bytes, SHA-256 **cdd288c39f224b07642e59c1b4cd3f81d9f4210cbd4dbf18428dd2749be6c8cd**. The old website route
returns 404; this source is a data statement, not the web software licence.
The HPO Consortium requires acknowledgment/citation, version/date for public
files and unchanged content/logical relationships, and requests website credit/logo.
OMIM/Orphanet and other inputs remain separately scoped. A native disease namespace
is not per-occurrence contributor/publication attribution. These original files
remain local unreleased qualification artifacts; no public derivative collection
or blanket redistribution/commercial-use grant is claimed. Source terms retain
`HPO-CONSORTIUM` with unknown automated-use/sharing and internal retention.

## 3did domain-motif native export (local unreleased qualification)

`3did/3did_dmi_flat.gz` is the complete unchanged public native gzip linked from
[3did's download page](https://3did.irbbarcelona.org/download.php), read 2026-10-07
from https://3did.irbbarcelona.org/download/current/3did_dmi_flat.gz after its
public download access recovered. Original gzip: 149724 bytes, SHA-256
`ef3d339e7643efb3ae2ed1857ecbbc3c350d3cf08ff9ef79daea4c667907bdfb`.
Decoded native text: 826632 bytes, SHA-256
`85fd69fb419b994eb4c506c466e469a22af3bc16af7b042da64f2c58637c93aa`.
All 1657 pairs and 17478 structural occurrences remain unchanged. The first
probe's exact acquisition time is unknown; native scientific/PDB/Pfam/sequence
revisions are unstated, and pattern dates/current-route labels do not replace them.

Credit 3did and the Structural Bioinformatics and Network Biology Group at IRB
Barcelona; retain native Pfam/PLoS_CB_2010 labels and exact structural-instance
support. The provider's public download/about statements do not specify a separate
export-data grant. Terms remain NOT-STATED, with software/publication and input
rights separate. This original factual gzip remains local unreleased qualification
material; no public fixture or derivative-collection distribution grant is claimed.
No coordinates, source publications, DDI contacts or HMM profile data are included.
## PDBTM native XML (local unreleased qualification)

`pdbtm/1c3w.xml` is the complete unchanged public native response from
https://pdbtm.unitmp.org/api/v1/entry/1c3w.xml, first probed 2026-10-06 and
independently matched 2026-10-07. It is **6866 bytes**, SHA-256
`37ae24e30f12457eb91fb9198c5a7a6643e46e33efa0c039048784ff5b7ac55e`, with its
original ISO-8859-1 declaration and entire COPYRIGHT statement retained. Exact
first retrieval time is unrecorded; fixtures keep `retrieved_at=None`. A live
development receipt records 2026-10-07T20:09:18+00:00 separately from this fixture.
All three chain occurrences and 45 region declarations are preserved, together
with history, raw scores, biological/membrane matrices and original sequence text.

The embedded statement identifies PDBTM/Institute of Enzymology, Budapest and
conditions nonprofit-institution use on unchanged content and retained copyright;
use by and for commercial entities requires an agreement. `PDBTM-CONDITIONAL`
records this conditional statement with unknown automated use/sharing and internal
retention. This original remains local unreleased qualification, not a publicly
redistributable fixture or MIT-licensed data. Public derivative collections,
commercial use and input-resource rights require separate qualification. Each
mapped occurrence carries the entire unchanged XML/copyright; XML character
decoding does not rewrite the file. Matrices/raw scores remain uninterpreted, with
units/axes unqualified; no coordinates, transform execution or canonical mapping.

## ProBiS native reference-chain catalog (local unreleased qualification)

`probis/nrpdb-2015-07-31.txt` is the entire unchanged public artifact linked from
[ProBiS-Database](http://probis.cmm.ki.si/?what=database), received from
[the native catalog URL](http://probis.cmm.ki.si/download/nrpdb-2015-07-31.txt)
on 2026-10-07. Its **1003440 bytes**, **42270 headerless five-column rows** have
SHA-256 `2a4f3dd8f3f186f482541c51f177899cbf3c174cc21838dd6a9b185646c12c0a`.
The first probe's exact time is unrecorded; fixture time stays `None`. Independently
matched live receipt: **2026-10-07T20:36:55+00:00**. The dated filename is an
artifact label, not a qualified dataset/PDB/sequence revision.

All padding, gaps, repeated chains and unknown column meanings remain unchanged.
Three `5a2q.h` and five `2ww9.L` occurrences are preserved; `1ytb.A` listing does
not repair a documented `1ytb.B` alignment example. No separate data grant is
qualified (NOT-STATED); software/article licences and input rights remain separate.
This original factual artifact is local unreleased qualification, with automated
sharing unknown; no public fixture or derivative-collection grant is claimed.

## Interactome3D native protein metadata (local unreleased qualification)

`interactome3d/human__2024_12__representative__proteins.dat` is the entire unchanged
public artifact linked from the provider's [archived directory](https://interactome3d.irbbarcelona.org/downloadset.php?path=representative&queryid=human&release=2024_12).
[Native file](https://interactome3d.irbbarcelona.org/data/previous_releases/2024_12/human/representative/proteins.dat)
received 2026-10-07: **1618274 bytes**, **18000** fourteen-column rows, SHA-256
`bb1671bedacab71e528a18c1d7f662046fe61d299b70da791f1b61325098d83d`.
First probe exact time is unrecorded; fixture `retrieved_at=None`. Independent live
match: **2026-10-07T20:51:35+00:00**. The selected archive label is separate from
unstated native export/PDB/sequence revisions.

The unchanged table retains 10636 Structure and 7364 Model occurrences, including
251 whitespace-chain rows and multiple representative structures/models per accession.
Native [help](https://interactome3d.irbbarcelona.org/help.php) qualifies identity/
coverage as percentages; scores and endpoints remain distinct. The provider/about
page does not qualify a separate data grant (NOT-STATED). Attribution retains
Interactome3D/IRB Barcelona, artifact scope, original row/hash; software/articles
and input rights are separate. This original factual artifact stays local unreleased,
with automated sharing unknown; no public fixture/derivative redistribution grant.

## Pharos target metadata (2026-10-07, local unreleased qualification)

`pharos/target__P60174.json`, `pharos/target__P31749.json` and
`pharos/target__P00000.json`
are unchanged public responses from the provider-documented
https://pharos-api.ncats.io/graphql endpoint. Query: `SabuesoTarget($accession:
String!) { target(q: {uniprot: $accession}) { name sym uniprot tdl fam } }`.
They preserve native five-field targets and explicit null respectively; no search
or aggregate source is acquired. Provider/NIH IDG attribution and contributing
source rights remain separate. A separate data grant is NOT-STATED; article/code
licences are not assigned to outputs. Keep original factual fixtures local and
unreleased pending applicable sharing qualification.

## DepMap 24Q4 public release (2026-10-07)

`depmap/24Q4__Model.csv`, `depmap/24Q4__README.txt` and
`depmap/24Q4__figshare_27993248__v1.json` are unchanged public provider artifacts.
Metadata: https://api.figshare.com/v2/articles/27993248/versions/1;
release DOI: https://doi.org/10.25452/figshare.plus.27993248.v1.
Model.csv: https://ndownloader.figshare.com/files/51065297, 645696 bytes,
SHA-256 `b7a0c1385e6cef30132b56aff61f1261d11e3f490490b355c430d32ee0dbdcfa`,
MD5 `675210d17675f3517b0ce39a3c274f16` (matches provider metadata).
README: https://ndownloader.figshare.com/files/51065795,
SHA-256 `f744a5cf5c112e01276e772679157aac8e85cdc4a8f6d3b86d808e3bfd332891`.
The native article declares CC BY 4.0. Credit DepMap, Broad Institute (2024),
DepMap 24Q4 Public, article version 1, the DepMap portal and program. These are
public model descriptions, not private or pilot data. This selected publication's
licence is not extended to other releases or collaborator files.

## BRENDA EC-class descriptions (2026-10-07)

The public prototype linked by [BRENDA](https://brenda-enzymes.org/download.php)
uses [the DSMZ endpoint](https://sparql.dsmz.de/brenda) and its D3O schema.
These three original JSON responses select `ec label name description` for
one exact EC URI, with independent OPTIONAL systematic-name and description
bindings, without LIMIT or OFFSET. Queries and RDF terms are reproduced by
`sabueso.mappings.brenda.response_query`; this is descriptive class context,
not kinetic measurements or a protein assignment. EC 5.3.1.1 has a native empty
description; 2.7.1.1 has a nonempty description; 7.99.99.99999 has zero solutions.
The no-match probe is not an assigned biological class or an absence assertion.

Original SHA-256 hashes respectively:
`9c1b4c3cc16247040a01d6112c420a7e06cae0342498a4e3e1af7120424eff30`,
`e87e87600b3e42395afa8b9c045462667494faa34dee53543ba2be88e4903b30`,
`c638f070fbc8317157ddd05f2ae6a46f59e7ab1228044324a60f7cedd3db835b`.
[Provider data and online-use terms](https://brenda-enzymes.org/license.php)
state CC BY 4.0. Credit BRENDA, DSMZ Digital Diversity and
[Hauenstein et al. (2026)](https://doi.org/10.1093/nar/gkaf1113).
SOAP registration and bulk-file active acceptance are separate unused routes.
The main website's release is not a native prototype dataset revision.

## FDA OOPD detailed pages (2026-10-08 UTC, 2026-10-07 local)

Original public [page 476815](https://www.accessdata.fda.gov/scripts/opdlisting/oopd/detailedIndex.cfm?cfgridkey=476815)
and [page 106597](https://www.accessdata.fda.gov/scripts/opdlisting/oopd/detailedIndex.cfm?cfgridkey=106597)
are preserved without edits, including original CRLF and nested HTML tables:

- `fda_orphan/page__476815.html`: 30002 bytes, SHA-256
  `549798ff1dada54a7d34d52876d13962136392ef903db59dda2fda2a196e08f4`;
  one designation and one empty native approval table.
- `fda_orphan/page__106597.html`: 36357 bytes, SHA-256
  `3afd99f87e17caeaf2d91469c76c2db7b61e16ae93060f8f6c3d121ce9998d23`;
  one designation and three separate marketing-approval tables.
- `fda_orphan/search_form.html`: unchanged [public search form](https://www.accessdata.fda.gov/scripts/opdlisting/oopd/index.cfm),
  34331 bytes, SHA-256
  `6bbe6fe07e08d5361d16d0eff3ce03f3f0895308cdf263fe1b6539e4fd645b65`.
  An HTTP-200 form returned instead of requested data must fail reader qualification.

Native acquisitions occurred at 05:25:35 UTC for the detailed pages and 05:23:39 UTC
for the form. Scientific dataset/record revisions are unstated. Native procedural
dates, N/A, blank exclusivity fields, repeated product-name strings and sponsor
address qualifiers remain original. The page locator is not a stable designation,
product or protein identifier and is not echoed by the HTML.

The explicitly linked [FDA website policy](https://www.fda.gov/about-fda/about-website/website-policies)
states public-domain reuse unless otherwise noted; independent contributing-source
and other rights remain separate. Credit to U.S. Food and Drug Administration /
Office of Orphan Products Development is requested. Retain the source URL and
acquisition date. This is not an openFDA CC0 grant or current clinical advice.

## TTD target listing (2026-10-07, local unreleased qualification)

The [official download component](https://ttd.idrblab.cn/full-data-download)
explicitly links the original public
[`P2-01-TTD_uniprot_all.txt`](https://ttd.idrblab.cn/files/download/P2-01-TTD_uniprot_all.txt).
The full unchanged file is 525950 bytes, SHA-256
`74b2dbb4c03e14b01d02b54bdce45507da0da1e457859e1669cdf76b39feb22e`.
Its native header states version 10.1.01 (2024.01.10); 4298 target blocks have
TARGETID/UNIPROID/TARGNAME/TARGTYPE fields, including 613 NOUNIPROTAC values.
UNIPROID is not uniformly an accession; native entry names, inconsistencies and
placeholders are not repaired. Native TARGTYPE is source context, not a derived
clinical or druggability finding. The source footer reserves rights and no
separate data grant is qualified. NOT-STATED keeps automated use/sharing unknown;
original factual qualification stays local unreleased. Article/software rights
are not assigned to this export. Credit TTD, IDRB/Zhejiang University and
BIDD/National University of Singapore, retaining the full native header and URL.

## iPTMnet native report pages (2026-10-07)

Original public [P60174](https://research.bioinformatics.udel.edu/iptmnet/entry/P60174/)
and provider-linked sample [Q15796](https://research.bioinformatics.udel.edu/iptmnet/entry/Q15796/)
reports are unchanged HTML, including full source group tabs and hidden
score/publication/source content. Bytes/SHA-256 respectively:
95748 / `13c3f90770bff2cbc34463508d453758fe518ebf9069491d229a7a623d6a9f90`,
166093 / `82833fa0fa7a1a6da2a9a7821c79eb8592211b7b86056cc53ad5584f1c681300`.
P60174 has 72 rows (62/7/3 by group); Q15796 has 60 (42/15/3), including an
unplaced modification and native score0. Rows retain source aggregate support;
no canonical placement, independent enzyme/source/PMID pairing or curated/
inferred classification is reconstructed. Dataset and sequence revisions stay
unknown. Other report sections are raw received support, not separately mapped.

The [official provider licence](https://research.bioinformatics.udel.edu/iptmnet/license)
states database CC BY-NC-SA 4.0, separate from software/article rights. Credit
iPTMnet, University of Delaware / Protein Information Resource and Georgetown
University. Retain licence, native URL and contributing source/publication pointers;
noncommercial and share-alike conditions apply and no endorsement is implied.
Original provider bytes are unchanged; parser projections are Sabueso's extraction.
Independent contributing-source rights remain separate. No scripts execute and no
linked content is acquired. The REST API's earlier failures remain independent.

The derived compatibility fixture
`tests/core/data/shared_values_v12_writer_replay.json.gz` replays the archived
Sabueso SDK184 writer against five complete retained public statements from the
AlphaFold Q8WZ42-F2 / UniProt Q8WZ42 inputs above (2026-11-06 UTC; no new source
query). AlphaFold and UniProt data retain their CC BY 4.0 terms and credit to
Google DeepMind/EMBL-EBI and the UniProt Consortium; authored wrapper/test material
follows repository MIT. The capsule is an explicitly labelled archived-writer
replay, not a pre-reader artifact. It uses a deliberately reduced Card and is not
a whole-Card workload benchmark; original upstream responses remain unchanged.

`tests/core/data/display_filter_noop_sdk187.json.gz` is an actual clean SDK187
saved exploration captured before the #191 display-filter correction (2026-11-06
UTC; source `6bdac1ff328b5cf327ac873f33f13977ae3d00a8`). It uses the existing public
frozen TcTIM Card `schema_0.3.9__P52270.json`, whose input SHA256 is
`797e77018947dcd5ee606e59fe83df79541c8274a2411466467cc5ffccaf3d0b`.
Retained AlphaFold DB, BindingDB, ChEMBL, InterPro, NCBI Taxonomy, PDBe-KB,
RCSB PDB and UniProt data retain the source-specific licences and attributions
declared above; authored wrapper/test material follows repository MIT. No new
provider request or private input is included. The original file preserves the
actual seven-row no-op membership and missing display operation; it must not be
regenerated under the corrected filter. Its gzip SHA256 is
`d806c3802dbfab562f1951baa62fef3aa9f9c9f5bb58ad27d97d165401d54225`.

## Variant and isoform tissue-context LIVE original

`tests/core/data/variant_tissue_context_live_sdk230.tar.gz` was captured on 2026-11-08 (exact UTC time in its manifest) from clean Sabueso SDK230,
commit `c5b573b15f61619ff0a3f52ba3c3275807fcd8ba`, before independent
variant saved reading. It contains two public HsTIM journeys over the existing
UniProt, gnomAD and GTEx fixtures above, plus 31 explicitly labelled synthetic
controls. Original responses, assertions, provenance and source terms remain
retained. UniProt keeps CC BY 4.0 attribution; gnomAD core and pext retain their
recorded CC0 1.0 scope. The Genotype-Tissue Expression (GTEx) Project, GTEx Portal
(https://gtexportal.org/), is acknowledged for original tissue metadata. Source
annotations are not relicensed as MIT; authored code and synthetic controls use
the repository LICENSE. The internal `fixtures/NOTICE.md` preserves the earlier
source notice snapshot; internal `NOTICE.md` states this capsule's exact scope.
No private or pilot data is included. This is a finite genuine LIVE original,
not an admitted saved exploration, scientific validation or source authentication.
Encoded/member bytes, actual instances and finite requests belong to the fixture
README and original receipt. Preserve these bytes for independent receiving.
