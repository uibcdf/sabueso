# Family discovery in WormBase ParaSite

[Sabueso #179](https://git.uibcdf.org/MolI/sabueso/issues/179) is a provider
proposal. The supplied-record reader already covers the selected FASTA step.
Discovery and archive acquisition remain to be implemented.

## Public feasibility check

On 2026-12-15 UTC the [BioMart registry](https://parasite.wormbase.org/biomart/martservice?type=registry)
advertised `parasite_mart`, dataset `wbps_gene`, WBPS19. A form POST with
virtual schema `parasite_mart`, TSV, no header, `uniqueRows="0"` and
`completionStamp="1"` succeeded. Metadata and query GET requests returned
HTTP 500 in this check. Treat those failures separately from empty searches.

Use filter `species_id_1010` with the four values below in order. Keep
`production_name_1010`, `taxonomy_id_1010`, `wbps_gene_id`,
`wbps_peptide_id` and `description` in that order, including empty final
fields. Retain every native row and check the final `[success]` marker.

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

## Proposed public operations

1. `wormbase_parasite.get_family_records(family_id, *, projects, release, client=None)`
   should check the release against the live dataset, require explicit
   projects, bind the family namespace to the filter and preserve query,
   headers, response checksum, native rows, order and coverage. Expose
   distinct translations with all contributing row indices. No automatic
   choice. A release mismatch requires a compatible archive or replay.
2. `wormbase_parasite.get_protein_record(result, *, project, peptide_id, client=None)`
   should check the exact selected row and obtain the matching [release
   protein file](https://parasite.wormbase.org/Help/Faq?id=215). Verify
   compressed and expanded size limits, exact token uniqueness, the original
   FASTA record hash and the normalized sequence hash. Return the selected
   bytes and support for `sab.get_protein_card_from_fasta`. Keep every
   distinct translation, including multiple translations for a gene.
3. Qualify provider terms and attribution before publishing fixtures.
   Add acquisition, fixture and online clients, bounded replay, registry,
   argument validation and tests for missing completion, stale releases,
   repeated rows, ambiguity, empty fields, failed downloads and wrong hashes.
   Keep biological selection and model evaluation with the consumer.
