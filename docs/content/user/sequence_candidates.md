# Finding protein candidates from a sequence

This API, delivered in 0.14.0, accepts one raw protein sequence or one FASTA record and
returns current UniProtKB candidates. It compares the full UniParc sequence and
the full current UniProt canonical sequence with your input. Equal sequences can
belong to different entries; every matching entry remains a separate candidate.

```python
from pathlib import Path
from sabueso.tools.sequence import find_protein_candidates

report = find_protein_candidates(
    Path("protein.fasta").read_text(),
    taxon_id=9606,  # optional exact NCBI taxonomy id
    limit=100,
)

print(report["status"], report["candidate_status"])
for match in report["archive_matches"]:
    print(match["uniparc_ref"], match["uniprotkb_accessions_status"])
    print(match["common_taxons"])
for candidate in report["candidates"]:
    print(candidate["accession"], candidate["organism"])
```

Whitespace and case are normalized, and one terminal `*` may be removed. The
original input hash, FASTA header and normalization rule remain in the report.
Headers do not supply organism identity. Multiple FASTA records, gaps, internal
stops and characters outside `ACDEFGHIKLMNPQRSTVWYBXZJUO` are refused before
source access. `taxon_id` filters exact taxonomy ids; names and descendants are
not inferred.

An exact archive match can exist without any current canonical candidate.
For example, the [UniParc record UPI002E8FD3CF](https://www.uniprot.org/uniparc/UPI002E8FD3CF)
matched all 253 input letters in release 2026_04. The search result omitted
the list of UniProtKB references. The report was `complete` with one
`archive_matches` row and `candidate_status="none_in_checked_scope"`.
Keep the archive identifier separate from UniProtKB and prediction identifiers.

| `uniprotkb_accessions_status` | Meaning of `uniprotkb_accessions` |
| --- | --- |
| `omitted` | The search result omitted the key. The report returns `None`. |
| `empty` | The source returned an explicit empty list. |
| `listed` | The source returned one or more references for separate inspection. |

A null or malformed reference list fails validation. Inspect the top-level
status for incomplete or failed searches. `common_taxons` preserves the
archive's native declaration. The exact taxon filter applies to the current
UniProtKB candidate. It never selects an identity from the archive alone.

`candidate_status` is `multiple`, `one` or `none_in_checked_scope`. Separately,
`status` is `complete`, `partial` or `failed`. A single candidate in a partial
report does not establish uniqueness. A complete report covers the returned
canonical reference list under these rules, not every possible biological identity.

The same positive `limit` caps archive search rows and current canonical entry
checks separately. Native reference order is kept; unchecked entries appear as
`not_queried`. Missing continuation pages, inconsistent responses and per-entry
failures remain visible, while successfully checked candidates are retained.
Missing fixtures are unavailable; a failed search is not an empty answer.

Native references such as `P60174.2` retain their declared historical revision.
Their base accession is checked against its current canonical record; old
sequence revisions are not fetched. Isoform references such as `P60174-1` are
retained with `isoform_sequence_not_queried`, without stripping their isoform id.
For a known explicit isoform ID, use the separate native sequence helper in
{doc}`source_annotations`. It retains parent declarations and selected FASTA;
the candidate tool still makes its canonical checks and keeps isoform exclusions.
Redirected responses with another primary accession fail the identity check and
remain explicit; this tool does not follow aliases or infer identity equivalence.

The report includes original search pages, current verification records, separate
source assertions, their complete snapshot hashes and acquisition records under
`exact_sequence_candidates@1`. MD5 is only the archive search key; it is not an
identity proof or a security seal. No candidate is chosen and no card is created.
After reviewing the candidates, you can explicitly resolve a chosen accession
with `sabueso.resolve("P60174")`.

For development without network access, use the public fixtures:

```python
from sabueso.tools.db.uniparc import FixtureUniParcClient
from sabueso.tools.db.uniprot import FixtureUniProtClient

report = find_protein_candidates(
    sequence_text,
    uniparc_client=FixtureUniParcClient("temp_data"),
    uniprot_client=FixtureUniProtClient("temp_data"),
)
```

The HsTIM archive fixture returns historical, canonical and isoform references.
The current fixture checks retain three distinct matches; three other canonical
entries have no local fixture, so the report is partial. Built-in online clients
also support `RetrievalArchive` recording and replay through the shared transport.
UniParc database terms are CC BY 4.0; referenced databases and publications retain
their own rights and are not acquired by this search.

## Find translations by family in WormBase ParaSite

In development, start with a Pfam or InterPro identifier and explicit
BioMart genome projects. You can ask for a family without submitting a
sequence. A single gene may have several translations. Even within one
species, different projects can report different proteins.

```python
import sabueso as sab
from sabueso.tools.db import wormbase_parasite as wb

projects = ["wubancprjna275548", "wubancprjeb536"]
archive = sab.RetrievalArchive("wbps19.sqlite")
with archive.recording():
    family = wb.get_family_records("PF00121", projects=projects, release="WBPS19")

print(family["coverage"])
for candidate in family["translations"]:
    print(candidate["project"], candidate["peptide_id"], candidate["status"])
    for i in candidate["row_indices"]:
        print(family["record"][i])
```

Read the original descriptions before choosing. The two projects above
returned a 247-residue and a 481-residue translation in WBPS19. A family
hit alone does not establish function. Verify any accession mentioned
in a description separately.

```python
with archive.recording():
    protein = wb.get_protein_record(
        family, project="wubancprjna275548", peptide_id="mrna-Wban_06368"
    )
card = sab.get_protein_card_from_fasta(**protein["card_input"])
print(len(card.get(supplied_sequence=True)))  # 247
print(card.get(canonical_sequence=True))  # None
```

The second request downloads that project's compressed protein file.
Keep the family and protein results with the Card for the BioMart
citations and archive verification. The [supplied Card](resolving.md)
records the selected sequence, reference and declared parent digest.
The provider computes the parent digest from the downloaded bytes.
To verify a repeat, pass the saved `protein["archive"]["sha256"]`,
`protein["record_sha256"]` and `protein["sequence_sha256"]` as
`expected_sha256`, `expected_record_sha256` and `expected_sequence_sha256`
to `get_protein_record`. Replace both recording contexts with
`archive.replaying()` to repeat the same requests offline.

An empty project result requires a complete BioMart response. Check
`unsupported_project`, `truncated` and `missing_peptide_indices` before
interpreting missing records. Source or download failures raise an error.
Use a separate archive for each release. Check the
[genome usage and citation guidance](https://parasite.wormbase.org/info/about/datausage.html)
before sharing data.
