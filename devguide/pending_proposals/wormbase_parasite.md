# Family discovery in WormBase ParaSite

[Sabueso #179](https://git.uibcdf.org/MolI/sabueso/issues/179) is implemented
in development. The [provider API](../sources/DEVELOPMENT_API.md#wormbase-parasite)
retains the returned genome selector in addition to the five fields
from the initial feasibility check.

## Public feasibility check

On 2026-12-15 UTC the [BioMart registry](https://parasite.wormbase.org/biomart/martservice?type=registry)
advertised `parasite_mart`, dataset `wbps_gene`, WBPS19. A form POST with
virtual schema `parasite_mart`, TSV, no header, `uniqueRows="0"` and
`completionStamp="1"` succeeded. Metadata and query GET requests returned
HTTP 500 in this check. Treat those failures separately from empty searches.

The first query used `species_id_1010` with the four values below in order and
`production_name_1010`, `taxonomy_id_1010`, `wbps_gene_id`,
`wbps_peptide_id` and `description` in that order, including empty final
fields. Both responses ended with the `[success]` marker.

| Project selector | Taxon | Gene | Translation |
| --- | --- | --- | --- |
| pakellprjna179523 | 100269 | AHF37_08169 | AHF37_08169 |
| pawestprjna219632 | 34504 | P879_09406 | P879_09406 |
| wubancprjna275548 | 6293 | Wban_06368 | mrna-Wban_06368 |
| wubancprjeb536 | 6293 | WBA_0000883101 | WBA_0000883101-mRNA-1 |

| Filter | Rows | Distinct project/translation pairs | Response SHA-256 |
| --- | ---: | ---: | --- |
| `pfam_pf=PF00121` | 4 | 4 | `00a45e6ddf9ac2f93b65f43a89d229072d0fcf2f6ed4f4a5d1aee464e17d49cd` |
| `interpro_id=IPR000652` | 20 | 4 | `6489cc8e4984fa6fbae3252fc6d4cf7066ebfe185ccbf5868c73b825b6b11b01` |

The two Wuchereria projects share a taxon and have different models.
Two descriptions were empty. One description mentioned a cyclophilin-type
domain. Preserve free text as reported, with any accession subject to a
separate check. A filter hit alone cannot validate biological function.

The [release archive](https://ftp.ebi.ac.uk/pub/databases/wormbase/parasite/releases/WBPS19/species/paragonimus_kellicotti/PRJNA179523/paragonimus_kellicotti.PRJNA179523.WBPS19.protein.fa.gz)
contained 3,042,427 compressed bytes with SHA-256
`5609380b539d4ed37379738d34a06245bb678b54335e9295f912eda1673c069b`.
The [existing FASTA reader](../../docs/content/user/resolving.md) selected
AHF37_08169 from the decompressed archive using the release, project URL,
taxon and archive hash. It verified 253 letters with SHA-256
`cc91c888b6b9f4866a981d6849787b4224451254e245aad1fd83533eb3df8b00`
and left the canonical sequence unset. The full proteome was read in memory.

## Receiving the implemented reader

The WBPS19 genome catalogue contains multiple selectors with the same
BioProject suffix. The provider therefore requests `species_id_key` as
the first column. BioMart refused `species_id_1010` as an attribute
although it accepts that name as a filter. A 200 response can contain a
query error. Transient HTTP 500 and a refused HTTPS connection to
EMBL-EBI preceded successful reads on 2026-12-15 UTC.

| Six-column query | Rows | Response SHA-256 |
| --- | ---: | --- |
| PF00121 | 4 | `e09df7a2cacff91668d96311e305e15d1cc3e2ae14acc77b4a9cb75d14de07e1` |
| IPR000652 | 20 | `3bb88d3e80a5c6ba80ac47ba1c10f8a10e6ecb89451522f81cafa061d9fd0a46` |

Both queries returned the four exact project and translation pairs
above. Each InterPro pair had five occurrences. The selected FASTA
records came from the [release files](https://parasite.wormbase.org/Help/Faq?id=215).
Every header had the expected gene. Replaying the [internal archive](../README.md#shared-development-data)
with the network blocked gave the same Card pins and all three hashes.

| Translation | Length | Selected FASTA SHA-256 |
| --- | ---: | --- |
| AHF37_08169 | 253 | `508d2d8161fecc0a86d3d4bbfa10be0b78af9c674132a5f3da330bab7fe5b54e` |
| P879_09406 | 253 | `0d7acfaebf2ec572cf3e2541d5d95f5abb2ddf1aa4d691d9ac1385f5bbcd5cc3` |
| mrna-Wban_06368 | 247 | `4c95dcd93a9898bd4fb83087e1c7efa36cd467721df81702c40fbc670fcf36e5` |
| WBA_0000883101-mRNA-1 | 481 | `41bc73d833bca88b56e2941ecdec65f5d3ff57dfdc8b2d41be26e359d734d589` |

Review [data usage](https://parasite.wormbase.org/info/about/datausage.html)
and [third-party constraints](https://parasite.wormbase.org/info/about/legal/disclaimer.html)
per genome. The [repository tests](../../tests/tools/test_wormbase_parasite_offline.py)
use synthetic responses only. Biological selection and model evaluation
remain with the consumer.
