# Native-source access reference

Living provider-specific qualification and client details, extracted during the
2026-10-08 consolidation (#112). The shared contract is
[SOURCE_ACCESS.md](../SOURCE_ACCESS.md); source adoption/terms remain in the
[registry](registry.yaml), and fixture delivery in [its reviewed inventory](FIXTURE_DELIVERY.md).
Published and development scopes below keep their stated qualification boundaries.

# Provider qualification details

## Foldseek interface search

[Forgejo #183](https://git.uibcdf.org/MolI/sabueso/issues/183) permits a
read-only catalogue and local web responses. On 2026-12-15 at 21:57:45 UTC
the [catalogue](https://search.foldseek.com/api/databases) returned 19 rows.
SHA-256 was `e7209a7df7cf6d2e468f26558037f156188fa8d25efa4b9f94bd2dc0a7596eb6`.
Three complete interface databases were present.

| Path | Version | Default | Clustered in provider name |
| --- | --- | --- | --- |
| pdb_interface | 20250313 | yes | yes |
| humanppi_interface | v0 | yes | unstated |
| afdb_homodimer_interface | v0 | no | yes |

The live catalogue replay with RetrievalArchive made zero network attempts.
The original and replayed catalogue envelopes, excluding the acquisition
trace and digest itself, both yielded SHA-256
`2f74a7b4e7df9e36ea0b140c672f6cf175bbec05eaea91d83ad443eafe733ed1`.
This digest includes the capture time and retained headers. The portable
check for a fresh GET uses the payload digest.

The [server](https://github.com/soedinglab/MMseqs2-App/blob/0e8a08063c96825ae3f676c3cd09ac04c401d89d/backend/server.go#L1323)
and [entry fields](https://github.com/soedinglab/MMseqs2-App/blob/0e8a08063c96825ae3f676c3cd09ac04c401d89d/backend/alignment.go#L144)
at 0e8a0806 describe `interfacesearch` and its nested alignment arrays.
The interface-specific download is a CIF. The [web parser](https://github.com/soedinglab/MMseqs2-App/blob/0e8a08063c96825ae3f676c3cd09ac04c401d89d/frontend/lib/parseResults.js)
supports a cluster prefix, assembly labels and model suffixes with an
interface pair and side. The deployed server can differ. No authorized
original response was available. The [offline tests](../../tests/tools/test_foldseek_offline.py)
use synthetic JSON. A future original response needs independent verification
of headers, identifier patterns, assignment grouping, field directions and
missing values. No remote submission, ticket access or CLI substitution.

Review of the [service](https://search.foldseek.com/interface),
[article](https://doi.org/10.64898/2026.08.24.746585) and public software
did not establish a separate redistribution grant for catalogue or results.
The registry records `NOT-STATED`. Keep authorized originals in their
permitted storage and credit the original database producers separately.

## WormBase ParaSite

The [WBPS19 control](../pending_proposals/wormbase_parasite.md) uses
`OnlineWormBaseParaSiteClient` with the common archive transport.
The fixture client accepts a mapping from `(url, encoded_form_or_None)`
to response bytes. Injected clients implement `fetch(resource, url, form)`
returning bytes, headers and retrieval time. Acquisition records count
received bodies. The reader validates content from all clients.

Require matching dataset release number and label, then consult
`species_id_1010` and the requested family filter. Query only supported
projects with a form POST. The release is a dataset declaration.
Individual rows do not state their own version. Keep separate archives
per release and retain request order for replay. Dataset and filter
metadata have 256 KiB and 2 MiB budgets respectively. The TSV budget
is 8 MiB. Missing completion retains complete lines with truncated scope.
Malformed replies, scope mismatches and over-budget responses fail.

`wormbase_parasite_translations@1` groups exact returned project and
peptide pairs and keeps zero-based row indices. Each native row has a
separate assertion scoped by release, request, reply and position.
Before selection, rebuild the query and projections from the retained
receipts. Reject changed results, incomplete scope, contradictory rows
or missing identity. Only explicit BioProject release paths are supported.
Other layouts retain their rows with `unsupported_archive`.

Use the original gzip up to 32 MiB and expand at most 128 MiB.
Scan all FASTA headers for one exact first token. Require agreement
with any explicit `gene=` token. An absent gene token leaves
`gene_check="not_stated"`. The archive hash covers the received gzip.
Record and normalized sequence hashes follow the supplied FASTA reader.
Those hashes identify received bytes and letters. Independent verification
against a previous capture requires the optional expected pins.

## Existing native controls

Development DISEASES, ClinVar, SKEMPI, SAbDab, MedGen and MONDO disease identity
use an unqueried prerequisite boundary before client construction when their
required upstream identity is missing (#143). Actual native empty/missing/error
outcomes and saved historical pins retain their own scope.
[Source qualification](../archive/source_prerequisites.md) passes at `c45af44`
with 6,143 local-original cases and 15/15 exact-source CI. This does not add
SKEMPI/SAbDab acquisition observation or qualify derived disease grouping (#144).

Development gnomAD observes existing variant/transcript/consequence/pext GraphQL
routes. Requested dataset/genome and client GTEx labels stay separate from unknown
native releases; consequence aliases and transcript versions retain their source
scope. Missing local files are unavailable, while missing Ensembl gene identity
stops as unqueried before client construction (#141). Normal supplied-gene
scientific pins stay fixed. [Scope](../pending_proposals/gnomad_observation.md).

Development OMA observes existing xrefs/protein/ortholog routes under `OMA` and
entry-name resolution under `UniProt`. Native continuation is disclosed without
following additional links; OMA record revisions stay unknown, while UniProt search
batch releases retain their actual header bases and conflicts. Received client rows
remain separate from the enricher's taxon/limit-selected relations and original
mapping quality counts. Missing local files are unavailable; partial name-batch
failure returns no partial science. No strain/name/similarity identity merge, schema
change or new provider query. [Scope and qualification](../pending_proposals/oma_observation.md).

Development FDA OOPD qualifies original detailed-page HTML reading with online,
fixture and bound HTML/gzip/hash/time clients. Every native table/column/required
field validates before mapping. Native nested-table/wrapper-row irregularities
are explicitly handled; no browser repair or field/brand/date pairing is inferred.
The live shared-transport GET receives HTTP 404, retained in its archive; it is not
passing live qualification. Separately received original HTTP-200 pages and their
declared original times qualify supplied-artifact reading and imported-original
zero-network replay. The HTTP-200 search form is rejected as scientific input.
No retries of the failed live route, changed client disguise, linked search,
account, upload or sponsor submission. Page identity is requested URL binding,
not a native echo of cfgridkey or a stable product/designation identifier.

Development TTD receives the officially linked full public tag-value listing in
one GET, validating header/date/release and all four-field blocks before exact
T-plus-five-digit target selection. Original CRLF bytes, blank cross-references,
NOUNIPROTAC, source type labels and repeated/conflicting target occurrences survive.
Its header release is known independently of the unknown target/UniProt revisions.
Online/fixture/bound text/gzip/hash/time clients and zero-network replay retain
original support. NOT-STATED terms do not grant sharing; qualification is local.

Development iPTMnet receives one original public HTML report, independently of its
unavailable REST API. The native accession declaration, every substrate tab/table,
headers and all rows validate before mapping. Hidden source/PMID links and score
labels survive; scripts do not execute and links/other report sections are not
acquired. Online/fixture/bound HTML/gzip/hash/time clients and exact replay retain
full-response identity/time. A changing form nonce outside mapped panels changes
the original response hash; it is never erased or replaced by a scientific revision.

### SABIO-RK compounds

The [export contract](https://sabiork.h-its.org/openapi/export-api.json)
defines `GET /export-api/sabio/compound/{id}`. Request JSON and share the
kinetic reader's pace and 4 MiB per-response limit. Bind the positive
native integer ID to the requested decimal string and check the text,
descriptor arrays, external reference objects and dates. The modification
date belongs to the compound. Leave the database release unknown.

`sabueso.tools.db.sabio_rk.get_compound("27")` returns a source envelope.
The fixture client reads `compound-27.json` from its supplied directory.
Use [synthetic records](../../tests/tools/test_sabio_compounds_offline.py)
for distribution. The [identity checks](../SOURCE_ACCESS.md#select-a-sabio-rk-compound)
keep `pubchem_compound` separate from `pubchem_substance`. The PubChem
leg uses one CID in the existing property table request.

### BRENDA compound structures

The [public SPARQL prototype](https://sparql.dsmz.de/brenda) exposes
`ChemicalCompound` resources. [The reader](../../sabueso/tools/db/brenda.py)
binds one exact URI and requests optional `hasStructure`, with independent
optional `hasInChI` and `hasInChIKey` terms on that structure. Requiring a
key in the query would hide unkeyed alternatives. Retain all four native
variables and order by structure, InChI and key. Validate every binding,
including the possible 101st row. That row signals a cut at 100 and
prevents identification. Empty solutions differ from an unbound structure.
Keep the revision unknown. The [offline controls](../../tests/tools/test_brenda_compounds_offline.py)
cover fixture, bound snapshot, malformed terms, ambiguous responses and replay.

### BRENDA enzyme roles and descriptions

BRENDA `get_modulators` binds one base UniProt accession to an enzyme via
`hasIdentifier`. Only `inhibits` and `activates` qualify. Optional compounds,
labels and references can be missing. A shared reference must have the same
URI on the enzyme and the role. The query validates up to 1,001 ordered
solutions and maps the first 1,000. The extra solution signals truncation,
including a possible cut within a role's references. Record the query and
the entire native response for replay. See the [controls](../../tests/tools/test_brenda_modulators_offline.py).

The separate BRENDA EC query uses fixed `ec label name description`
fields through the officially linked public SPARQL prototype. Independent OPTIONAL
bindings preserve systematic names even if descriptions are missing. No LIMIT,
OFFSET, row repair or protein/organism projection. Every received solution validates
before mapping; coverage refers to received solutions, not database completeness.
Online, fixture, bound JSON/gzip/hash/time and zero-network replay retain native
support. The prototype dataset revision is unknown. The optional synonym route uses
a separate user-supplied BRENDA 2.0.0 JSON release. Its index retains original
synonym, protein and citation rows alongside the declared release and input digest.
The published download requires active licence acceptance.

### Other native controls

ASD's actual download script lists release artifacts but requires a licence
application/login state and prohibits third-party data distribution. No gated
archive is acquired. TTD's explicit provider redirect and linked download script
now yield an original public target cross-reference export, version 10.1.01
(2024.01.10); entry-name/placeholder keys prevent accession inference. The native TTD-ID reader
is now qualified under NOT-STATED terms; ASD is deferred pending authorized native
artifacts and applicable access terms, and redistribution
rights for TTD stay unknown.

Development Pharos reads one exact-accession target through the documented public
GraphQL endpoint, selecting only name/symbol/accession/TDL/family. Native null,
unknown/blank class literals and GraphQL errors remain distinct. Online, fixture,
bound JSON/gzip/hash and one-GET archive replay retain response identity/time.
No term search, inferred target identity, aggregate association or linked acquisition.

Development DepMap reads fixed public 24Q4 article-v1 Model.csv through its
provider-issued Figshare file URL. The online file must match its independently
qualified digest. All 2105 native 47-column CSV rows validate before exact ACH
selection; bound CSV/gzip/hash/time clients preserve caller binding separately from
observed access. Native blanks, quoted/multiline fields and duplicates survive.
The portal catalog's human-verification page is not bypassed; independent public
release access is separately qualified. No dependency matrix, screen/condition
join, essentiality claim or automatic card intake.

Development Interactome3D receives the exact linked `2024_12` human representative
proteins.dat archive in one HTTPS GET through shared transport. All fourteen-column
rows validate before exact native accession selection. Online, fixture, bound
TSV/gzip/hash/time clients and zero-network replay retain the full original response.
The archived route is newly reachable; earlier failed complete/API acquisitions
are historical receipts and are not silently treated as recovered. Source/PDB/
sequence revisions remain unknown; route scope stays explicit. Missing/failed/
malformed acquisition differs from not listed in this representative artifact.
No interactions.dat, complete tables, coordinate tarballs/filename links, modelling,
alignment or automatic card intake is acquired.

Development ProBiS reads the official linked static `nrpdb-2015-07-31.txt` in
one public HTTP GET through shared transport. All 42270 headerless five-column rows
validate before exact PDB.chain selection; fixture and bound TSV/gzip/hash/time
clients plus zero-network replay retain full original export/hash/time. Scientific
version stays unknown: the dated filename alone is not a qualified dataset/PDB/
sequence revision. Failed/malformed/missing acquisition is distinct from not listed
in the received artifact. Prior failed REST alignment/representative routes remain
unqualified and are not retried. No linked acquisition, coordinates, alignment/
scan job, similarity transfer or automatic card intake is added.

Development PDBTM receives one existing native per-entry XML in one GET through
shared transport. Native UTF-8/ISO-8859-1 declarations reproduce original bytes;
source/query binding, namespace/ID, reviewed copyright and all chains/regions
validate before mapping. DTD/entity declarations, unsupported representations and changed
terms fail without external-resource resolution. Online/fixture/bound XML/gzip/
hash/time clients and zero-network replay retain full original XML and copyright.
Missing/error/unsupported responses do not become negative membrane knowledge.
History/site labels are separate from current sequence/PDB revisions; no linked
coordinates, membrane job, transform execution or automatic card intake is acquired.

Development 3did performs one public existing DMI gzip export GET through shared
transport. Complete native block grammar validates before exact lowercase PDB
selection, including unrelated late rows. Original compressed/raw-text identities
remain independent, with online, fixture and bound text/gzip/hash/time clients
and zero-network archive replay. Mutable current route and pattern dates do not
pin scientific/PDB/Pfam/sequence revisions. Failed, unavailable or malformed
acquisition differs from a validated not-listed query. No DDI/interface export,
coordinates, linked publication, motif computation or automatic intake is added.


Development HPO reads one explicit dated public release asset through shared
transport and validates all received six-column rows before exact NCBI Gene
selection. Online, fixture and bound native TSV/gzip clients preserve original
text, raw/decoded hashes, original time and acquisition trace; replay makes zero
network attempts. Dated release-route support remains distinct from unstated
individual gene/ontology/input revisions and current-database completeness.
Missing match, malformed export, unavailable fixture and access failure remain
separate. No linked input/publication or automatic card intake is acquired.


Development `merops.get_assignments(identifier)` reads the complete native
`dnld_list` export once and validates all lines before exact source-prefixed literal
selection. Three-column family/taxonomy declarations remain native; three four-
column rows stay unassigned, and a quoted accession stays exact. Both cases carry
`merops_accession_rows@1` qualifiers and prevent a complete-selection claim.
The full raw response stays unchanged, with every line/hash/time, blank/whitespace
taxonomy and repeated/conflicting occurrences. No quote removal, column repair,
namespace/protein merge, activity, cleavage, sequence or automatic card intake.
Online/fixture/bound TSV/gzip clients preserve source/kind/query/export/revision
binding, original byte SHA and one-GET archive replay. Unsupported errors or late
rows fail; an unmatched selector with unresolved rows remains received/uncertain.
GNU Library GPL is declared without a precise version: local unshared qualification
is separate from unqualified sharing, represented by unknown automated use verdicts
and internal retention. Data and licence support remain local unreleased artifacts.

Sabueso has three public layers:

1. **Source access** (`sabueso.tools.db.<source>`): raw records in a provenance envelope.
2. **Mappings** (`sabueso.mappings`): records become SourceAssertions and relationships.
3. **Cards and decks** (`sabueso.resolve`, `Card`, `Deck`): resolved knowledge.

## One module per source

Development `metalpdb.get_site(identifier)` queries only the explicit native site
through one HTTPS JSON GET. All received rows and metal/ligand/donor parents validate
before mapping. Native `metals`/`pdb` and string classifications differ from help
examples; no field names/types are repaired. Duplicate site/metal/donor occurrences
and conflicting geometry remain independent. Source Coordination Sphere displays
Distance (Å), and three rounded values match JSON donors for 12ca_2; this qualifies
the donor-distance field's angstrom unit. Mapping retains raw support and unit basis.
New explicit donor-unit schemas require separate qualification. Metal chain,
model/assembly/insertion, sequence and scientific revisions remain unstated. Ligand
chains do not fill missing metal context. Source geometry/pattern/coordination,
representative flags and UniProt pointers do not infer function or identity.
Bound JSON/gzip/hash/time and archive replay make no linked acquisitions. No
coordinates, viewer assets, sequence, jobs or automatic card intake occur. Terms
remain NOT-STATED; original factual JSON and declared small unit-table excerpt stay
local unreleased work, separate from publication/software/input rights.


Development `ecod.get_domain(identifier)` reads one existing experimental domain
through the explicit public HTTP `api/v1/domains/<UID>` route, without protocol
fallback. The actual JSON has classification id/name objects; documentation examples
show strings and are not substituted for the observed contract. UID, domain/PDB/
chain, five-level hierarchy, false/manual flags and bound file pointers validate
before mapping. The source range remains literal: author/sequential axes, sequence,
model/assembly and scientific revisions are unstated. API v1 and the distribution
catalog version do not establish a domain revision. Supplied JSON/gzip binds
source/kind/numeric UID and unknown revision, retaining original hash/time. One-GET
archive replay makes zero network attempts. AlphaFold/DPAM domains, broad queries,
full exports, coordinates, FASTA, search and jobs need separate qualification.
Separate data terms remain NOT-STATED; original factual bytes stay local unreleased
work. No protein identity or automatic card enrichment is inferred.


Development `tcdb.get_assignments(identifier)` reads the whole native headerless
`acc2tcid` export once, then selects one exact case-sensitive accession literal.
All rows are validated before selection. Two columns, five/six-component TC codes,
thirteen observed blank accessions, case variants, versioned IDs, duplicate pairs
and multiple assignments remain native. Blank IDs are explicitly unbound; no
namespace, neighbouring ID, family hierarchy, substrate, mechanism, role or
taxonomy is supplied. Original text stays in the envelope; native line/field
occurrences and full-export hash stay in assertions. Supplied TSV/gzip uses the
source-specific headerless loader, not generic TSV header inference. Source/kind/
literal-query/export/revision declarations and optional raw-file SHA bind snapshots;
declarations are not source identity proof. `truncated=False` describes received
export coverage, without a native total/current-database claim. Empty bodies,
headers, malformed late rows and application errors fail rather than become not-
listed. No family, sequence, linked record, search/job or card intake is acquired.
Export-specific data terms remain NOT-STATED; original fixture is local unreleased
work, separate from website-text CC BY-SA/GFDL and input-resource rights.

Development `channelsdb.get_annotations(identifier)` receives one native public
`annotations/pdb/<id>` DTO. Entry function/reaction/name/UniProt pointers and the
independent ChannelsDB/UniProt residue arrays are validated in full before mapping.
Unknown fields stay native; unknown residue groups fail rather than disappear.
Original text (including HTML entities), chain/residue/reference literals and
duplicate/conflicting occurrences survive. IDs have no qualified author/label,
sequence, model or assembly axis and remain unplaced. This annotation endpoint is
separate from channel geometry, preferred assembly and AlphaFill endpoints; no
cross-route join or job occurs. Native DTOs do not echo the PDB ID: online scope is
the requested official URL, supplied scope is a caller declaration, not identity
proof. Online/fixture/bound JSON/gzip clients retain hash/time and one-GET replay.
`truncated=False` covers the full received DTO only; no database-total claim.
Data terms remain `NOT-STATED`, with local unreleased original fixture bytes.

Development `channelsdb.get_channels(identifier)` separately reads
`channels/pdb/<id>` through one public GET, with online/fixture/bound JSON/gzip
clients and original byte hash/time plus acquisition/archive support. Current
[OpenAPI](https://channelsdb2.biodata.ceitec.cz/api/openapi.json) declares twelve
required channel categories and independent Annotations; its item schemas are
opaque. `channelsdb_tunnel_membership_json@1` qualifies the bounded native item
contract from the unchanged original DTO, validating all headers/layer token arrays
and comment/reference rows before either mapper outputs. The source does not echo
PDB identity: official URL or supplied caller declaration binds its context.
Twenty-six native channels, 910 layers and seven separate annotation occurrences
retain original support. ResidueFlow, HetResidues, layer Residues and FlowIndices
are separate literal arrays: no deduplication, token parsing, index resolution,
set repair, same-ID annotation join or cross-category channel/cavity merge occurs.
MOLE/CAVER Auto and Id native types differ; categories do not become Evidence
classes. CAVER HetResidues may contain ordinary residue labels and is not treated
as a chemical classification. Geometry/profile/physical properties remain only
in raw original data; they are neither validated as physical quantities nor mapped
to knowledge here. Native membership has no qualified numbering/chain/model/
assembly/sequence/revision axis, so no canonical location or composition follows.
Separate preferred assembly, entry/residue annotations, coordinates and AlphaFill
routes are unqueried by this reader. No calculation/job, card schema field or
enricher. Empty received groups are different from missing/malformed groups or
failed HTTP 404. Full received DTO coverage does not prove database completeness.
Terms remain NOT-STATED with unknown sharing; fixture bytes stay local unpublished.

Development `gwas_catalog.get_associations(identifier, limit=20, page=0)` receives
one native v2 HAL page for the exact standard mapped-gene symbol. Wire query is
`mapped_gene=<symbol>&extended_geneset=false&page=<index>&size=<limit>`. The reader
checks all row identities/types, literal query membership, native counts and exact
official-host self/first/last/next/prev scope before mapping. It never follows links.
An omitted `_embedded` with zero expected rows is the observed native empty shape;
an omitted/malformed array before the total is a failed response. Page size 1–500
is a local bound; zero-based pages and unknown scientific revisions are explicit.
Online/fixture/source-kind-query-bound JSON/gzip clients keep native bytes/hash,
original time, acquisition and one-GET replay. `truncated` compares received rows
with the full native query total even on last/out-of-range pages. Complete received
coverage is separate from biological absence, stable ordering or revision pinning.
Source statistical/allele/trait/location context remains raw without computation,
unit/assembly guesses or gene-to-protein transfer; no summary-statistics/study/
variant/publication acquisition, job or automatic card enrichment occurs.

Development Monarch receives one exact direct-subject expanded association page,
with explicit native total/cut, caller limit and offset. Query-bound snapshots
preserve the original page/hash/time. The query's direct flag excludes ancestor
matching, without establishing physical binding. PRIDE Archive receives metadata
for an exact source PXD project, with original depositor licence and CV objects;
failed access is not empty. These readers do not follow pages/files/references,
transfer gene/project results onto proteins or label integrated Proteins API inputs
as PRIDE. Both preserve input-specific terms and unknown scientific revisions.

Development `sabueso.tools.db.omnipath.get_interactions` receives one human native
`omnipath` query for an exact base UniProt partner, retaining all returned aggregate
resource/reference annotations. It validates native booleans and exact participant
scope, distinguishing empty arrays from HTTP-200 application errors. Supplied
JSON/gzip binds the declared query and optional original-byte hash. Independent
mapping retains opposing effects, consensus and row occurrences; no strict-evidence
reconstruction, translated organism, direct binding or card enrichment is added.
The academic query filter is not a reuse grant; input-specific rights remain explicit.

Each module holds the source's clients and its public `get_*` functions:
- `uniprot`, `rcsb`, `pdb_ccd`, `pdbe_kb`, `interpro`, `alphafold`;
- `chembl`, `bindingdb`, `pubchem`, `pubchem_bioassay`, `unichem`;
- `stringdb`, `ncbi_taxonomy`, `ncbi_gene`;
- `phi_base`, whose online client works on versioned releases rather than an API
  (`CACHE_POLICY.md`);
- `clinicaltrials`, asked only for the NCT ids another source states (#81);
- `diseases` (DISEASES), whose channel files are versioned downloads, like `phi_base`;
- `open_targets`, GraphQL;
- `orphadata`, one dated XML file indexed in memory;
- `reactome`, the Content Service;
- `clinvar`, NCBI's E-utilities;
- `gnomad`, GraphQL.
Development `aaindex.get_index(identifier)` reads one native AAindex1 index from
the complete official document (online) or `<directory>/aaindex/aaindex1` (fixture).
The complete document is validated before declaring absence. A missing fixture
is unavailable; malformed data is a connector failure. Source version and
structured units remain unknown. Its independent `map_index` describes amino-acid
types; card enrichment is not implemented. Built-in online/fixture index access
retains detached acquisition, document/record hashes and native publication
pointers. Referenced publications are not fetched; custom clients remain unobserved.
Europe PMC additionally exposes `get_annotations(article_ids)` for explicit MED/PMC
articles. It keeps accession-number annotations with source-native locations and
quote fragments. Explicit card intake uses `europepmc={"article_ids": ...}`
(since 0.12.0, #92); the accession search keeps bibliography. Each located occurrence
has its own SourceAssertion, and its fragments remain governed by article terms.
Clients added since #82 name Sabueso over HTTP through `tools/db/_http.py`.
Card building uses the same clients, so there is one way to query each source. The
registry (`sources/registry.yaml`) must list each module as `in_use`, and a test checks
it.
`sabueso.resolver.uniprot_client` and `rcsb_client` are aliases until 1.0.

## Client protocol

Development WikiPathways uses one shared GET for the full native
`findPathwaysByXref.json`. Selection is local after complete validation, with
source-served xref tokens across seven original fields and no species filter.
Acquisition separates received rows, matching pathway occurrences, not-listed
and failure; no independent database total or dataset/sequence revision is stated.
Original bytes/hash/time and source/query-bound supplied JSON/gzip/replay survive.
Provider-unique xref groups and shortened descriptions do not supply GPML-node
occurrence coverage. No retired webservice, SPARQL query, linked pathway/GPML,
publication or automatic card enrichment is invoked.


Development EMA orphan access uses one shared HTTP GET for the complete official
JSON export. It validates all received rows and the native declared total before
exact local EU-number selection; full meta/data and original time/byte hash remain.
The generation timestamp does not become retrieval time or source revision.
Independent original page subjects preserve repeated number/date/status context.
Fixture and source/kind/query-bound JSON/gzip snapshots retain optional original
byte SHA, declared terms/time and a local receipt. Archive replay retains the
original acquisition without new access. No medicine/page/document download,
identity merge or automatic card enrichment follows from a designation query.

Development CIViC reads an explicit monthly accepted-items export in one shared
HTTP GET. The entire native 25-column TSV is validated before exact local profile
selection. The envelope keeps full text, monthly export label, byte SHA and time;
no independent database total or entity/sequence revision is invented. Fixture and
source/kind/query/release-bound TSV/gzip clients preserve original time and declared
terms. Shared archive replay retains original response/time/release without network.
Source CIViC Evidence Items stay independent on complete molecular-profile subjects;
CIViC Assertions, submitted items, publications and clinical inference are separate.

Development DrugCentral `get_target_relations` receives the complete native
20-column compressed TSV in one GET, validates all received rows and locally
matches exact pipe-separated accession tokens. Composite targets remain composite
subjects. Raw activity/units/MOA/source fields, full decoded-text identity and
compressed download SHA survive. Fixture and exact source/kind/query-bound TSV/gzip
snapshots retain optional original-file SHA, caller-declared original time and
local/replay receipts without new acquisition credit. No source-link/SQL/sequence
query or automatic enrichment is added.


Development ClinGen `get_gene_validity` receives the complete public native CSV
with its six-row information/header/separator preamble. Exact HGNC selection is
local, after validating every received row. The envelope retains original text;
acquisition records distinguish selected count from received-export count and
retain the native file-creation label separately from unknown scientific revisions.
A source-specific native CSV/gzip reader preserves the preamble, declared original
time, exact source/kind/query binding and optional original-byte SHA without new
remote credit. Generic first-header CSV intake is unchanged. No linked report,
publication, sequence, dosage/actionability or variant query is added.


Development HPA `get_gene_profile` reads one public `ENSG….json` response through
shared transport. It retains the full native single-gene object, with query format
`single_gene_json_subset`, one received record and an independent categorical
field count. This is limited source coverage even though the body is not locally
cut. Dataset/gene/sequence revisions remain unknown. Fixture and exact source/kind/
query-bound JSON/gzip snapshots retain caller-declared original times and optional
byte hashes without remote access credit. Mapping extracts only literal RNA/protein
categorical summaries; native numeric and assay context stays in the raw envelope.


Development SIGNOR `OnlineSignorClient.relations(identifier, taxon_id)` requests
`getData.php?id=<base-UniProt>&organism=<9606|10090|10116>` through shared transport,
with one read-only GET. `get_relations` returns original UTF-8 headerless TSV, not
synthetic `relations` JSON. The complete table is validated against the documented
28-field order, with only the observed optional empty trailing field accepted.
Literal quotes are retained. Every row must explicitly match the query in a
`protein`/`UNIPROT` participant namespace; names and complex members are not joins.
Native rows can state another taxon, blank context or in-vitro -1 despite a human
request. Requested organism never supplies a missing/other observed species.
The exact `No result found.` body is a native query result declaration; HTTP errors
are failures. No native independent total, release/record/sequence/score revision
is returned. `truncated=False` means Sabueso did not cut received occurrences.
`FixtureSignorClient` reads native `signor/relations__<id>__<organism>.tsv` files.
`SnapshotSignorClient` validates declared source `SIGNOR`, kind `causal_relations`,
query `{"accession": "<id>", "requested_organism": 9606}` and unknown revision.
It reads native TSV/gzip directly because generic TSV snapshots require headers;
no header is inserted and no first row is lost. Optional SHA-256 checks original
bytes before decompression. Metadata stays caller-declared without remote credit.
No pathway expansion or linked publication or sequence query occurs.
The [optional protein enricher](../SOURCE_ACCESS.md#signor-regulatory-relations)
uses this reader for the taxon of the verified UniProt accession.

Development APPRIS uses `gene_annotations(identifier)` on `OnlineApprisClient`,
`FixtureApprisClient` and `SnapshotApprisClient`. `get_gene_annotations` requires
one exact unversioned human ENSG ID, including when digestion is skipped. The only
online route is `https://apprisws.bioinfo.cnio.es/rest/exporter/id/homo_sapiens/<id>?format=json`.
No method/assembly/reference-set/dataset filters are added. Returned rows must all
state the queried gene and qualified ENST references with native text/range fields.
The complete received array is validated before mapping, without grouping repeated
transcripts. `truncated=False` means Sabueso did not cut received rows; no native
independent total, dataset/assembly revision or sequence-axis completeness is stated.
HTTP errors remain failed access; an empty received array is not gene absence.
Supplied JSON/gzip metadata must bind source `APPRIS`, kind `gene_annotations`, query
`{"gene_id": "<id>", "species": "homo_sapiens", "filters": "provider_default"}`
and unknown revision. Optional SHA-256 verifies original document bytes. Original
retrieval times remain separate from receipt declarations and source revisions.
No search, principal selection, linked acquisition, job or card enrichment occurs.

Development `complex_portal.get_complex(identifier)` GETs
`https://www.ebi.ac.uk/intact/complex-ws/complex/<CPX-id>` once. The exact native
primary CPX accession, internal EBI accession and primary cross-reference must agree;
secondary IDs and versioned accession routes are not followed. All participant,
feature, cross-reference and annotation arrays are validated before mapping.
Missing/empty participant arrays are invalid; received array length counts native
occurrences, not unique molecules, stoichiometric copies or complete complex topology.

Every native participant survives independently, including non-protein components,
nested complex/set references, explicit isoforms, zero/unknown stoichiometry and
native type/role terms. The source spelling `stochiometry` and all literal ranges/
links remain unchanged. Feature references can name objects absent from the returned
arrays; no graph closure, repaired endpoint or projected sequence location is claimed.
Native ECO, prediction flag and confidence stars do not establish MOLI Evidence,
a probability or a new experimental class. Complex species need not describe every
participant. Release dates are separate from unknown record/sequence revisions.

Built-in online/fixture/query-bound snapshot clients share transport/archive and
retain full native hashes, original retrieval times and separate local-file receipts.
Snapshots check exact source/kind/CPX query and optional original-byte SHA-256, with
no remote-access claim. HTTP 404/500 and malformed objects are failures; unavailable
fixtures remain distinct. No search, linked IntAct/publication/prediction/sequence/
coordinate query, binary interaction expansion, job or automatic card intake occurs.

Development `cath.get_domain_summary(identifier, release)` reads
`https://www.cathdb.info/version/<release>/api/rest/domain_summary/<domain>?content-type=application/json`
exactly once. The required fixed selector (e.g. `v4_4_0`) is a request declaration;
the response does not state its release or scientific record/sequence revision.
Domain/PDB/chain identity and nine-level hierarchy are checked, alongside independent
ATOM/COMBS lengths, full residue correspondences and ordered COMBS segments.
Discontinuous segments, null PDB locations, native boundary types and insertion
literals survive without an inferred offset. Residue letters exactly reconstruct
COMBS; rows with a stated PDB location reconstruct ATOM. This qualifies the supported
summary format, not every possible future CATH layout. Changed/missing formats fail.

Online, fixture and bound-snapshot clients retain detached acquisition, full native
hashes, dataset bibliography and original-time archive replay. Snapshot source/kind/
query/revision declarations must match exactly, and SHA-256 checks original JSON/gzip
bytes. File declarations never prove remote access. Failed HTTP, including 404,
is failed access rather than absence; empty/missing native domain objects are invalid.
One source-domain assertion retains native GO/EC context without independently
asserting those functions or an experimental class. Other domains, UniProt records,
alignment/coordinate downloads and jobs are unqueried; no card enrichment occurs.

Development `uniprot.get_isoform_sequence(identifier)` requires an explicit isoform
ID and reads the full parent JSON plus one selected FASTA. Missing declaration scope
is `not_stated`; a requested ID absent from explicit declarations is `not_declared`
in this parent observation, without a guessed FASTA query or biological-absence claim.
Only native `Displayed`/`Described` sequences are queried. External/not-described/
unknown sequence statuses retain their parent context and stay unqueried.
All declared IDs/pointers are validated before selection. FASTA must contain exactly
one explicitly identified native isoform sequence; canonical fallback, multiple
records, gaps, stops and repaired whitespace/case are refused. A Displayed sequence
must equal the parent sequence; Described VAR_SEQ pointers stay raw, without variant
reconstruction or inferred offsets. Other isoforms and separate feature/linked-resource
endpoints are unqueried. Built-in clients retain separate parent/FASTA times, hashes, supplied-file
receipts and archive observations, including successful parent access on FASTA failure.
Parent entry/canonical versions and database release do not become isoform sequence
revisions. Direct mapping can supply the sequence to the existing residue reader;
automatic card enrichment and implicit sequence candidate/resolver scope are unchanged.

Development `swissmodel.get_metadata(identifier)` reads
`https://swissmodel.expasy.org/repository/uniprot/<accession>.json` once, without
provider/template/range filters. Native v2 query/reference identity, full target
sequence length/MD5, finite scores and every chain alignment are checked before
mapping all returned rows. Target peptides equal source sequence slices; paired
columns and outer row bounds match native segments. CRC64 stays literal and is
not independently recomputed. PDB/template numbering keeps its native basis.
PDB references, homology models, QMEAN dictionaries, ligand/complex context and
mutable coordinate/ModelCIF pointers survive independently. Native API/query/
creation/release dates are separate from unknown record/model/sequence revisions.
Shared fixture/archive access retains full responses and original retrieval times.
Explicit empty arrays, missing files and failed HTTP remain distinct; HTTP 404
does not declare biological absence. Only an explicit `open_model_bundle`
call retrieves a selected ModelCIF. See [file and search scope](../SOURCE_ACCESS.md#existing-models-and-sequence-search)
for the checks on original files and the independent RCSB sequence service.

Development `amypro.get_entry(identifier)` reads `https://amypro.net/data/amypro.json`
once and validates the full native entry array before exact AmyPro ID selection.
The whole array remains `record`; both entry context and region mappers select from
it. No native total or export revision is stated, so received row count and absence
from this export never establish complete current-database or biological coverage.
Explicit empty regions retain the entry context; missing/malformed dictionaries,
duplicate entry IDs and inconsistent region peptides/bounds fail closed.

Own investigated sequences and native parent UniProt bounds/mutations remain
independent. Every region matches its declared entry peptide, without applying
an offset or fetching current UniProt. Individual `.json` downloads currently
contain Python literals rather than JSON; they are not queried or evaluated.
Built-in online/supplied clients retain shared transport/archive, original times,
native export/entry hashes and detached acquisition. Parent resources/publications
are not fetched. Supplied-file declarations do not prove original remote access.

Development `intact.get_interactions(identifier, limit=200)` queries one PSICQUIC
page with MIQL `id:<accession>`, `format=tab27` and `firstResult=0`. It requires
native `X-PSICQUIC-Count` and exactly `min(total, maxResults)` 42-column rows.
All rows, including fixture rows beyond the caller's cap, must declare the exact
requested `uniprotkb` reference in primary/alternative ID columns. Aliases/xrefs
are not identity. Quoted identifier pipes/colons stay intact; unsupported ID syntax,
changed formats, malformed cells and inconsistent queries/counts fail closed.
Empty text with native count zero is empty; missing count/HTTP errors are failures.
The single-page ceiling of 200 is imposed by Sabueso, not the service.

Unchanged MITAB and service headers stay in the envelope with named
`intact_mitab_page@1` observed/returned/query-total row scope, independently of
unique partners or biological completeness. Supplied body/header declarations
keep separate byte hashes and local read time; original retrieval may be unknown.
Shared archive replay preserves count/service headers and original retrieval.
Service versions and native dates never become record/sequence revisions.
Independent observations preserve negation, proximity and complex expansion
without inferring direct binding. No automatic enrichment, sequence, continuation
or article fetch occurs. UniProt INTERACTION remains a separate indirect route.

Development `alphafill.get_metadata(identifier)` GETs only the existing metadata
record. The AFDB fragment ID is read from the response; native file paths are not
converted into coordinate URLs. Native hits may be an explicit array or null;
missing hits are invalid. All transplant alternatives, compound/analogue labels,
zero-based alignment starts, author/label donor numbering, PAE/clash distances and
optional validation remain intact. The served JSON schema differs from actual
field names and contains misplaced properties; validation checks supported native
fields rather than silently repairing the source. Run date/software is not a
metadata revision. HTTP failures, including 404, never become biological absence.

Development `ligysis.get_result_page(identifier, segment)` GETs one explicitly
selected result page. It retains full HTML and parses exactly six single-line
JSON declarations (`proteinId`, `segmentId`, `chartData`, `seg_ress_dict`,
`segmentReps`, `segStats`) under `ligysis_result_literals@1`. It executes no script
and loads no asset. Missing/duplicate declarations, expressions, changed layout,
wrong query identity, incomplete columns or inconsistent membership fail closed.
`map_sites` uses the whole site table. The additional `map_displayed_residues`
validates native `cc` column order and `newChartData` arrays under
`ligysis_displayed_residue_literals@1`. It checks all row lengths, native binding
membership, UPResNum/MSACol types, AA/SS labels and finite score/range contracts.
Repeated positions, contradictory labels and unknown declared columns retain
independent occurrences. Native `NaN`, zero and an empty displayed table remain
distinct. This is initial-panel coverage only; table literals do not identify the
selected site, and no site is inferred from equal membership. Full sequence,
alignment revision and current canonical placement remain unqualified. The same
raw page/hash/receipt supports each row; no new request or card field is introduced.
`map_residue_correspondences` additionally parses `Pdb2UpDict`/`Up2PdbDict` under
`ligysis_residue_correspondence_literals@1`. The original page contains 491 entries
per direction for two chains of one structure, not all eight result structures.
Each received directed chain dictionary retains its complete native key/value
table, order and original support. Missing opposite parents, empty tables and
non-bijective/contradictory directions survive without inverse reconstruction.
The page query is context only: no chain-to-accession declaration is present in
these literals, and chain/numbering namespaces, insertion codes and scientific
revisions remain unknown. Signed/zero labels are raw, not canonical positions.
No chain is attached to the queried protein and no coordinate remapping occurs.
Native `"NaN"` score strings remain distinct from zero; missing RSA has no physical
quantity. Full source sequence and revision are not supplied, so original residue
numbers never become canonical locations. Other segments, ligand details and
downloads remain unqueried; server paths embedded in the page are not requested.
HTML fixtures have a source-specific `sabueso.ligysis_supplied_html@1` receipt,
original byte SHA-256 and separate read time, with unknown original retrieval time.
The HTML fixture client retains its source-specific receipt and loader.
`SnapshotLigysisClient` uses the common supplied-file reader, binds exact source/
kind/query and unknown revision before I/O, then validates native result literals
or all four structure-mapping tables. Both retain literal UTF-8 HTML without
script execution or linked access. Online clients share transport/archive replay;
supplied clients retain detached acquisition without remote observations.

Development `ligysis.get_structure_mapping(identifier, segment, pdb_id)` uses the
provider's `/get-uniprot-mapping` read-only JSON POST with `pdbId`, `proteinId` and
`segmentId`. It receives native `pdb2up`, `up2pdb`, `chain2acc` and `chains` tables
under `ligysis_structure_mapping_json@1`, retaining the whole original JSON and
transport/archive or supplied-file receipts. Both directions explicitly echo the
structure; protein/segment are caller/transport context only. The provider's current
[implementation](https://github.com/bartongroup/LIGYSIS-web/blob/master/app.py)
documents `chains` as new author to original label asym IDs; that code reference
does not pin the received mapping's software/data revision or independently declare
the chain2acc/residue namespaces. Four directed chain dictionaries, two accession
declarations and eight remappings are kept as 14 separate native assertions in the
original 7t0q response. Opposite directions and chain table parents are not merged,
repaired, inverted or joined to the older unversioned HTML. Missing namespace,
insertion and scientific revisions remain explicit. No coordinates, individual
ligand records, scientific jobs or automatic card enrichment. HTTP errors are
failed access, never no-chain results. Fixture JSON uses the common snapshot loader
with original file SHA-256 and separate local read time; its time declaration is
separate from observed online/replayed acquisition. Terms remain `NOT-STATED`.

Development `eppic.get_interface_residues(identifier, interface_id)` reads the full
native interface context and one selected residue table (two GETs). Exact context
identity and requested interface existence are checked before residue access.
Full context/table records, component times/hashes and supplied-file receipts stay
independent; the two responses are not claimed to be an atomic calculation snapshot.
All native side/serial occurrences survive, including duplicates, negative/zero
serials, unknown regions, null residue labels, entropy sentinels, zero ASA/BSA and
quoted `NaN` fractions. Malformed/missing tables are failures; an explicit array
with zero rows is empty. A later failed detail retains earlier context acquisition.
No native total/header count exists here: reported count is returned array length,
and `truncated=False` means no client cap, not complete sequence/contact coverage.

Mapping retains provider serial numbering and native side-to-chain context, with
square-angstrom ASA/BSA quantities. The provider's code documents ambiguous serial
basis when SEQRES is missing, so no author/insertion, label or UniProt position is
inferred. Zero buried area does not become a declared contact. Region/fraction/entropy
remain native; source record/sequence/calculation revisions are unknown. Residue
tables for other interfaces, assemblies, source sequences, coordinates and jobs
remain unqueried.

Development `eppic.get_annotations(identifier)` uses three independently observed
native response components for one public PDB ID. Entry and interface identities,
assembly cluster parents, unique native IDs and method-specific numeric literals are
validated. The bundle keeps each raw response and component time/hash/fixture receipt; separate
accesses do not establish an atomic snapshot or common calculation revision.
A later failed component raises with successful earlier acquisition receipts; archive
recording can preserve those original bodies. No missing component becomes an empty
list. `truncated=False` describes no client output cap, independently of the native
exhaustive-assembly flag. Interface residues and coordinates are unqueried.

Development `pdb_redo.get_entry` / `get_versions` independently read existing public
files for one PDB entry. Native statistics, original/redo arrays, input revisions and
software/use flags remain intact. Mapping retains explicit refinement stages rather
than calculated improvements or model identity. Pipeline VERSION/TIME remains separate
from unknown record revision. Both sources use shared transport/archive replay and
reviewed source terms; source methods never submit calculations or fetch coordinates.

Development `pdbe_validation.get_global_percentiles(identifier)` reads one
four-character PDB entry's native metric collection. Online/fixture clients validate
exact entry identity, finite numbers and 0–100 percentiles, preserving optional
relative values and all native metric names/context. Missing files are unavailable;
HTTP errors, including 404, are failed access rather than claimed biological absence.
An explicit subject-bound empty metric object is empty. Shared transport/archive
replay retains original retrieval and response identity. Independent mapping keeps
the structure subject, with unknown validation/statistical revisions and no automatic
card enrichment. Separate provider/method publications are not fetched.

Development `mobidb.get_annotations(identifier)` validates one native v1 JSON
export, including exact canonical accession, source sequence, database release,
intervals, native bases and required single-entry count/page headers. Full source
annotation sets, residue arrays and conversion issues are retained; the mapper
excludes affected sets under `mobidb_valid_region_sets@1`. Public body/header fixtures
retain original body hashes and supplied-header receipts. MobiDB's `evidence` field
is native annotation basis, not MOLI Evidence.
`sifts.get_mappings(identifier)` reads one four-character PDB mapping response and
retains every native UniProt reference, chain/entity and endpoint numbering. Missing
release/sequence revision is explicit; no per-residue offset is extrapolated.
Both use observed shared transport/archive replay and declared fixture clients.
`tools.sources.get_catalog()` reads offline generated registry metadata only;
category profiles do not activate sources, bypass terms or imply live health.

Development `alphamissense.get_annotations(identifier, limit=10000)` uses one
validated canonical human descriptor from the existing AlphaFold metadata API,
then its exact declared amino-acid CSV URL. No coordinates or genome/isoform
artifacts are fetched. Discovery and artifact downloads are separately observed;
an unstated artifact creates no score request or credit. Online/fixture clients
retain complete CSV text/hash, capped native rows, source sequence and original
retrieval gaps; shared archive replay keeps each original timestamp. Validate
the entire file before capping rows, preserving score/class literals and missing
values. Parsed row counts and `single_aa_substitution_coverage@1` are derived scope,
not native count headers or biological absence. Artifact revision remains unknown,
independently of the host model version. Mapping retains a distinct source axis
and prediction context; no automatic card enrichment or clinical assertion occurs.

Development UniParc access provides `get_records(checksum, limit=100, client=None)`
with `OnlineUniParcClient` and `FixtureUniParcClient`. Native MD5 is a search key,
not identity. Bounded pagination requires native totals, stable releases and
same-source/query continuation URLs. Original page payloads remain alongside
the capped result subset; missing or invalid later pages retain validated earlier
rows in the failure receipt. Built-in clients record acquisition and support
shared-transport archive replay. Supplied fixture metadata remains a declaration.
`map_sequence_records` preserves the archive's own sequence/reference statements.
The [archive reading](../../docs/content/user/sequence_candidates.md) keeps
an omitted `uniProtKBAccessions` field distinct from an explicit empty array.
Present null, malformed and repeated references still fail validation.
`tools.sequence.find_protein_candidates` additionally validates the full current
UniProt sequence and exact primary accession; it does not invoke entity resolution.
Historical revisions and unqueried isoforms remain explicit. Linked databases and
publications are not fetched; their bibliography/rights gaps remain separate.

Development supplied-file intake uses
`sabueso.tools.source_snapshot.load_source_snapshot`. JSON/JSONL/NDJSON/CSV/TSV/HTML/TXT
and gzip retain original bytes' SHA-256, optional caller-digest verification,
literal cells, declared source/query/version/terms and a separate local read time.
Duplicate JSON keys, non-finite numbers and malformed delimited rows are refused.
Caller metadata never proves original retrieval, access or permission. The loader
adds no credit and never admits a record to a card; consumers validate native
identity and shape. `records_key` can wrap row lists without rewriting native objects.
HTML/TXT remain literal UTF-8 strings, retaining BOM, whitespace and line endings;
there is no parsing, rendering, script execution or linked request. Other encodings
are refused rather than repaired. FDA OOPD and iPTMnet snapshot clients use this
shared reader, add their native-format receipt, then validate exact source/kind/
query, native shape and unknown revision before their public reader qualifies
completeness. Generic file reading alone cannot satisfy these mapping gates.

Development `SnapshotAlphaFillClient`, `SnapshotGlyGenClient`, `SnapshotSIFTSClient`
and `SnapshotLigysisClient` extend native original-file intake to five existing
pathways. Their constructor takes a file path, explicit `source_metadata` and an
optional `expected_sha256`. A private common binding helper rejects foreign source,
kind, exact normalized query or a claimed scientific revision before file I/O.
Each reader fixes its native format (JSON; HTML for LIGYSIS result pages), invokes
the common original-byte/gzip loader, and validates native identity and shape.
Original retrieval time remains declared or unknown, separate from local read time;
metadata and assertion support stay detached. Caller terms do not override registry
rights. Native content validation still distinguishes malformed/missing records
from explicit empty results. This recovers the old per-source snapshot utility
without adding a generic `source_options` card dispatcher, automatic enrichment,
current residue projection, scientific job, linked acquisition or new provider.

GlyGen development `get_protein` uses the provider's GET protein-detail route without
pagination. Exact native canonical accession and source sequence/length must match
the query; glycosylation/phosphorylation rows must equal their separate native totals.
All other detail sections stay raw and unqualified. Independent modification maps
preserve native categories, peptide/residue distinctions and source/publication
pointers; declared providers are not separately accessed. Location is normalized
only for one positive site within the source sequence. Ranges, missing/sentinel and
out-of-axis numbering remain native metadata without individual residue placement.
Introduction history and API version are not record/sequence revisions. Missing
tables, inconsistent counts, unreadable responses and HTTP errors are failures;
explicit empty tables are received protein records with zero mapped annotations.
Fixtures and archive replay retain original times/hashes and add no fresh remote
credit. No guessed curation/experimental status or current-UniProt projection.

DisProt development direct access exposes `get_records` with online, fixture and
explicit `SnapshotDisProtClient` implementations. The supplied client requires
exact DisProt/records/accession metadata. Built-in calls retain detached acquisition,
wire/archive or supplied-file identity, unknown global version, native publication
pointers and returned/stated region counts. The native search can return a default
subset; `truncated` remains explicit. A missing API route is failure, not absence.
Only structural-state `IDPO:0000002` is mapped to disorder assertions on DisProt's
own identified sequence. A shared UniProt accession does not establish sequence
coordinate equivalence. No automatic card enrichment or linked publication fetch
is provided; article rights remain distinct from database terms.

- Two interchangeable clients per source:
  - `Online<Source>Client(timeout=30.0)` queries the service;
  - `Fixture<Source>Client(directory="temp_data", retrieved_at="fixture", failing=None)`
    reads saved responses from `<directory>/<source>/...`.
  - `failing` simulates a failing source for the given ids.
- Methods are named after what they return:
  - `fetch_entry`, `fetch_structure`, `search`;
  - `bioactivities`, `assay_activities`, `molecules`, `ligands`, `assays`;
  - `components`, `compound`, `compound_by_source`;
  - `site_residues`, `ligand_sites`, `interface_residues`;
  - `partners`, `prediction`, `taxa`, `gene`, and `version` where a source states its
    release. Each returns the record together with `retrieved_at`, and with
  the source release when the source states one.
- Errors:
  - `RecordNotFoundError`: the source answered and holds no such record;
  - `ConnectorError`: it could not answer (HTTP error, timeout, malformed response).

  Never a bare `urllib` exception, and never "not found" for a failure.
- Every request has a timeout.

## Public functions

`get_*(identifier | identifiers, ..., client=None)` returns
`{source, kind, query, retrieved_at, version, record}` (`tools/db/_record.py`):

- `record` is raw, as the source gave it;
- `version` is the original source-record version, or None when unstated; an entry
  version or service version is not a database release;
- arguments go through ArgDigest: `identifier`, `identifiers`, `client`, `limit`,
  `name`, `organism`, `include_subtaxa`, `species`, `required_score`;
- the functions are listed in `tests/core/test_argument_contracts_offline.py`, and
  their envelopes are tested in `tests/core/test_source_access_offline.py`.

## Required acquisition traceability (#108, moli#36)

Traceability is mandatory and automatic for supported boundaries. The first slice
released in 0.12.0 covers the built-in online and fixture clients for UniProt entry
and search, Europe PMC mentions and explicit article annotations, and RCSB
single/batch structure lookup. Since 0.13.0, Sabueso also observes ChEMBL
bioactivities, assay activities, molecules, indications and disease indications.
It also observes PubChem compound properties, structure matches and BioAssay target
rows with their summary/compound batches.
BindingDB REST, fixture and installed-mirror affinity queries are also observed.
PDB CCD component batches and UniChem InChIKey/source-id lookups are observed too.
PDBe-KB ligand-site and interface-residue aggregates are also observed.
AlphaFold DB model-list queries are observed with native per-model versions.
InterPro family-site residue queries are observed with native header/fixture releases.
`resolve_molecule_card` retains card/resolution traces; `ligand_deck` exposes detached
`Deck.acquisition_trace`, with its native snapshot, result card pins and input protein
pin. Ordinary deck operations and payload-only readers create no runtime trace.
Other sources and custom clients are explicitly `not_observed`; this is incomplete pipeline
coverage. New sources must declare their observation coverage and test its gaps.

Development NCBI Taxonomy observation covers built-in online/fixture `taxa` and
public `get_taxon`, including the existing taxonomy enrichment during card/packet
intake. It records normalized taxon IDs, batches, decoded response hashes,
completed IDs, source omissions, unavailable fixture IDs and unanswered failure
scope under `ncbi_taxonomy_observation@1`. Completed batches remain creditable
before a later request fails. Empty requests receive no resource-access credit.
Fixture omissions retain the original client `missing` return but appear as
unavailable in operation metadata, rather than implying biological absence.
The fixture client additionally declares these IDs as `unavailable` outside its
native record. Public `get_taxon` and card enrichment treat an unavailable
organism fixture as a connector failure; its knowledge state is `unavailable`.
Explicit empty source answers retain not-found behavior. Available taxon records
and partially available ancestor records keep their original scientific content.
Archive reuse/replay preserves original source times, page identities and retrieval
references; saved scientific readers add no trace or credit. The Datasets `v2`
route is not a taxonomy revision. Unknown record versions and underlying
taxonomic-publication metadata remain explicit gaps. Resource bibliography
identifies [NCBI Taxonomy](https://www.ncbi.nlm.nih.gov/taxonomy), verified
2026-10-08, without claiming a complete scientific bibliography or data-use grant.

Development MONDO observation covers built-in `term` and `equivalent` index queries,
`get_term`, `resolve_disease_card` and the same accesses during normal card builds.
The runtime event retains the raw/normalized query, native `MONDO:equivalentTo`
statements or definition reference forms, exact OBO byte hash, header data-version,
declared asset tag/URL/checksum and verification basis. Header versions are distinct
from GitHub tags; missing versions and pre-existing cache origins remain unknown.

An index retains its original download receipt for its existing process-cache lifetime.
Subsequent local queries use `access: memory`; a new release-selector request combined
with an old index is `mixed`. Current HTTP requests/network counts stay separate from
the index's original receipt. Archive reuse/replay preserves the original file/hash/
time/reference. Fixture reads retain `fixture_subset` scope; an empty equivalence
lookup does not establish global absence, and a missing term in that subset remains
`unavailable`. Download/checksum failures get no completed credit. Non-OBO or
invalid UTF-8 documents are connector failures rather than absent terms. Missing
fixture files are declared unavailable connector failures.

Runtime `retrieved_at` names the original file response or supplied fixture time.
The online client's scientific timestamp now keeps that same original response
time across memory/archive reuse. Pre-existing indexes without a receipt report an
unknown original time in the trace and retain the legacy client-clock fallback in
the source result, with an explicit `client_time_basis`. This corrects release-time
and invalid-document integrity while changing no scientific mapping, identity rule,
card field/schema or default persistence. Direct disease resolution retains final card pins,
including unsupported/failed/unresolved outcomes.

Development Open Targets observation covers built-in `associations` and `targets`,
and Orphadata covers `associations` and `genes`, including public envelopes and
card/deck enrichments. Open Targets retains each GraphQL page/query/hash, native
metadata version (`graphql_meta_data_version`), returned order/count and total.
Its protein enricher requires UniProt's upstream Ensembl gene cross-reference;
missing identity is unqueried before client construction, with unknown counts and
no source credit (#142). This differs from a queried target that omits the protein.
Historical stored classifications are not changed by reading.
Source-row and deck-member limits differ. Completed pages survive a later failure
as partial intake; malformed/error pages receive no completed credit. Explicit null
entities are evaluated absence; missing fields are connector failures. Changed
versions/counts across pages prevent scientific merges. Scores are never recomputed.

Orphadata retains XML byte identity, original index/download receipt and header
date (`xml_header_date`). Memory/archive reuse keeps original scientific/runtime
time; bare indexes explicitly lack their receipt/time and retain a scoped query-clock
fallback. Published checksum availability remains unknown. Absence concerns indexed
SwissProt association rows, not all genes or inherited disease classification.
Fixtures remain subsets. Validation pointers do not establish publication access.
Malformed/unrelated XML and missing files are failed/unavailable connector outcomes
(#124). The public parser and valid mappings stay unchanged.

`disease_targets` and `disease_drugs` retain detached build traces with original
disease input/support pins, deck/member pins, executing package/times, rule/limit,
source statuses, exclusions and built count. Existing cards create no new MONDO
access; custom clients remain unobserved. Empty/error decks retain scoped outcomes;
escaping exceptions carry failed traces. Scientific readers remain inert.
Development DISEASES observation retains each selected channel's native rows,
publication date, file-byte identity, original index receipt and filtered scope.
The process cache carries that exact receipt; current header checks are distinct
from the original scientific retrieval. Older disk/bare indexes have unknown
origins/times and an explicit client query-clock fallback. Channel scores, sources
and text-mining URL pointers remain separate, without fetching cited studies.

ClinVar `variants` and MedGen `concepts` observe EInfo/ESearch/ESummary queries,
native page hashes/order/counts, completed subsets, archive reuse/replay and
terminal outcomes. ClinVar's `dbbuild` is a database build; its variant accession
versions are separate native context. Counts/caps are per queried gene, including
overlapping UIDs. MedGen's `lastupdate` is a database update time, not a release or
record revision. Only native concept-to-UID statements establish identity.
Ambiguous or capped MedGen searches are refused; missing native result fields and
incomplete summaries fail rather than establish absence. Missing fixtures are
unavailable and mixed ClinVar fixture versions are refused (#125). Iterable inputs
are consumed once. Transport keys are omitted from recorded URLs, retry context
and archive request identity while still sent to NCBI; rotating a key does not
change an archived scientific query. Raw source responses remain native data.
Complete underlying study/submission/terminology bibliography remains #108 work.

The corresponding public envelopes add `acquisition_trace` outside the unchanged raw
`record`. `resolve`, `resolve_protein_card`, `EntityResolver.resolve` and
`refresh_card` attach independent runtime copies to `Card.acquisition_trace` and
`EntityResolution.acquisition_trace`, including resolutions returning no card.
`knowledge_packet` retains its observed intake in `KnowledgePacket.acquisition_trace`,
with the packet snapshot and card pins. Composition from existing cards does not
claim new intake. Exceptions escaping these wrappers retain `acquisition_trace`.
Direct client methods keep their original returns; a `sabueso.attribution()`
collector exposes their events in `run.acquisitions`, separately from completed
packet `run.records`.

The provisional local formats are `sabueso.acquisition_trace@1` and
`sabueso.source_acquisition@1`. A trace has an operation identity independent of
the scientific object, declared coverage, result status and original source events.
Successful card returns name the final card pin, including refresh history. Each
source event records source, operation, query, original executing package version,
start/finish times, original retrieval time and a source version with an explicit
basis (`entry_version`, `database_release`, `service_version`, `entry_revision`,
`per_entry_revision`, `model_version`, `per_model_version`, `response_header_release`,
`fixture_declared_release`, `not_stated`).
Decoded response identity uses canonical JSON (`response_identity.hash`); observed
HTTP bodies additionally retain their raw `response_sha256` and archive reference
where available. These are different identities. No whole raw response is copied
into the runtime trace. RCSB entries retain their
source-stated revision and primary-citation metadata.

Observed access is `network`, `fixture`, `reuse`, `replay`, `memory`, `mixed` or explicitly
unobserved/not reached. Request records retain method, URL, request-body hash,
HTTP status, retry reasons and actual network-attempt counts. Archive reuse/replay
keeps original retrieval identities and times with zero new network attempts.
Outcomes distinguish `received`, `empty`, `not_found`, `unavailable`, `not_queried`,
`failed`, `partial` and `unobserved`. A missing fixture cannot establish source absence.
An unasked source has no event or usage credit. A partial failed annotation batch
retains completed transport records without claiming completed source access.

Completed access, including evaluated-empty/not-found answers and local replay,
contributes contextual resource use and bibliography to the enclosing application's
Ackredit capture. Failed/unqueried/unavailable access stays in the host trace with
`provider.status: not_attempted`. Provider or pin-recording failures emit SMonitor
diagnostics and explicit gaps, preserving the original scientific return/exception.
They never establish complete provenance. References do not establish reuse rights.

Applications save original JSON traces beside scientific objects. Card/packet
serialization, hashes, schemas and knowledge-store formats remain unchanged;
payload-only saved readers have `acquisition_trace is None` and add no credit.
There is no implicit journal, project destination or Recorda integration. MOLI
owns future ProjectRecord routing/correlation and recording reliability policy.
RCSB logical batches own all chunks and fallback requests. Their `entries` preserve
per-entry outcomes, native revision metadata and primary citations; `completed_ids`
bounds successful-access credit, including empty and partial received entries.
Unknown entry revisions remain unstated, not an invented database release.
Identical primary metadata reuses a reference; different stated forms retain
separate identities without overwriting earlier citations. Missing citation fields
are explicit gaps. See `docs/content/user/attribution.md` for verified metadata sources.

InterPro observes `site_residues`, the existing protein-scoped family-site query,
not the complete domain/family catalog. `InterPro-Version` is a response-header
release; fixture `version` is a fixture-declared release. Missing releases remain
unknown, and no member/signature version or independently consulted UniProt release
is inferred. Archive reuse/replay preserves the original header, retrieval time
and decoded/wire identities, with no network attempts.

Returned signature keys, native accession/name/member-database forms, location
records and declared fragments retain source scope. Counts measure signature
records, not mapped family sites or validated protein identity. Invalid signature
records remain unobserved or partial, with actual received-subset credit. Signature
receipt does not validate downstream mapping. Source-provided sequence positions
do not imply a local alignment, InterProScan execution or member-database access.

Empty objects/bodies and HTTP 204 preserve the existing evaluated-empty contract;
HTTP 404 remains not-found. Neither proves whether the source knows the accession
or simply states no sites. Missing fixtures are unavailable, offline access is
unqueried, and failures keep their original exceptions. Unexpected decoded envelopes
do not establish completed annotation credit. Resource-description bibliography is
verified separately; member/signature/site citations and rights are not supplied
by this operation. Scientific mapping, payloads, schema and inert saved readers
remain unchanged. `test_interpro_acquisition_offline.py` runs unchanged in installed
public-provider and future staged gates.

Chemical identity access remains source-scoped: CCD's `components` event materializes
its normalized identifier batch once, including generator inputs, and retains each
requested component's `received`, `empty`, `unavailable` or failed/unqueried outcome.
Successful network omissions are evaluated-empty; missing fixture files are local
unavailability. `completed_ids` bounds completed access, including evaluated-empty
network entries but never unavailable/failed ones. Received subsets survive later
GraphQL/fixture processing failures as partial while the original exception escapes.

UniChem's `compound` and `compound_by_source` events retain POST/query identities,
native compound/source-record forms and the existing first-returned-compound
selection basis. Linked source ids/names/records do not establish direct access to
those providers. A decoded empty answer or declared empty source fixture is distinct
from a missing file. Both resources keep source versions explicitly unstated; CCD
release status/dates and UniChem compound ids do not become database release versions.
CCD/RCSB-distribution and UniChem resource descriptions are verified separately.
Original identity policies, mappings, raw returns/exceptions and card/deck schemas
are unchanged. `test_chemical_identity_acquisition_offline.py` covers this slice,
also copied unchanged into public-provider and future staged receiving gates.

PDBe-KB observes `ligand_sites` and `interface_residues` as separate protein-scoped
aggregate queries. Native response/wire/archive identities, original retrieval times,
retries, evaluated-empty/HTTP-not-found answers, fixture unavailability and failures
remain distinct. Decoded unexpected envelopes retain their receipt and original
processing failure without completed-data credit. Versions remain `not_stated`;
neither a PDB identifier nor the query's UniProt accession is a release version.

Each returned group keeps its zero-based original response index, native accession,
name/type, numbering kinds, residue-record count and decoded identity. Listed PDB ids,
all mapped PDB ids and interacting PDB/entity/chain forms remain separate. The count
is returned aggregate groups, not mapped relationships or validated identities.
An omitted/null aggregate `data` field has an explicitly unknown count; a returned
empty record/list remains empty under the existing source-client contract.
These are PDBe-KB statements, not additional access to UniProt, PDB entries, PISA
or annotation providers. The verified PDBe-KB resource description does not replace
underlying structure/method/provider citations; their missing metadata is explicit.
No runtime bibliography lookup is added. Existing maps, raw returns/exceptions,
card/refresh pins and saved-reader behavior remain unchanged. See
`tests/core/test_pdbe_kb_acquisition_offline.py`, also copied unchanged into installed
public-provider and future staged gates.

The separate `modelcif_prediction` event receives an explicitly supplied native
ModelCIF file. It retains complete original encoded/decoded byte identities,
extraction identity, named excluded atom-site tables and caller-declared terms;
it does not claim online source access or other models/distributions. Literal
native citation columns stay in the record, with unnormalized bibliography and
unqueried publications stated explicitly. Model revision remains unknown when
unstated; source/reference identity is checked independently of filename and
API fields. Optional Gemmi is requested only for parsing, and the getter has
explicit byte budgets/overrides. See the
[native Card intake contract](../pending_proposals/alphafold_archive_fragment_control.md#native-metadata-intake-continuation--2026-11-05).

AlphaFold DB's existing `prediction` event retains each native model-list index and both
`entryId`/`modelEntityId` forms; its reference choice names the existing mapping's
basis, without inventing equivalence between different identifiers. Native
`latestVersion`, including zero when stated, is retained per record. Missing latest
versions remain unknown even when `allVersions` lists historical versions; those
older models were not queried. Repeated ids keep separate indexed versions. Model,
sequence and creation dates are not global database versions or experimental revisions.

New events also retain `structural_context.access_scope`: prediction API versus
fixture, other distributions unqueried and global absence unestablished. A 404
means that this API record was not found; it does not evaluate proteome-only
fragments. New not-found enrichment records preserve that explanation and text/
HTML coverage displays it. Fixture misses describe supplied-input availability.
Public client error classes and acquisition outcomes stay unchanged. For a new
Card, a missing fixture input takes the existing enrichment-failure path and is
`unavailable`; a retained empty fixture list stays distinct. Original requests
and historical saved scope remain unchanged. See
[the source-scope correction](../pending_bugs/alphafold_prediction_api_scope.md).

The [genuine archive control](../pending_proposals/alphafold_archive_fragment_control.md)
retains one original public ModelCIF member/header and its UniProt reference.
Its independently checked metadata and CRC64/reference correspondence do not
declare a new native getter or Card enricher: automatic access still uses the
prediction API. Reviewed input-file counts include this separate offline control,
not proof that `get_prediction` can read archive formats. No source-model MD5 is
fabricated and no implicit coordinate/archive fallback is added.

The trace retains native tool/provider, accession/range/checksum and artifact URL
metadata without copying sequences or downloading coordinates, confidence files or
MSAs. Listed providers/UniProt were not separately consulted, and a declared
generation tool does not claim a local prediction execution. The three verified
resource/background citations follow the database's recommendation; they do not
prove each returned model's method or replace missing provider/model-specific citations.

Requests, original response/wire/archive identities and times, retries, evaluated
empty lists, HTTP absence, fixture unavailability, offline unqueried access and
original failures stay distinct. Unexpected non-list envelopes are unobserved,
preserving original client returns/exceptions without completed-model credit.
Partially invalid lists retain received subsets and incomplete context; original
public processing failures still escape with their trace. Counts measure returned
records, not mapped relationships or validated identities. Card maps/schemas,
experimental/predicted separation, refresh pins and inert saved reads remain fixed.
`tests/core/test_alphafold_acquisition_offline.py` exercises the slice unchanged
in installed public-provider CI and future staged gates.

Regression tests are in `tests/core/test_source_acquisition_offline.py` and
`tests/core/test_rcsb_acquisition_offline.py`; the public
installed-consumer workflow is `examples/ackredit_pilot/`.

ChEMBL's adapter (since 0.13.0) retains normalized logical queries, all transport
requests, pagination/chunks, caps, decoded page identities and original document
citation forms. A failure after received content pages is `partial`, with those
pages in `completed_pages`; the original exception still escapes. Completed subsets
receive contextual credit without claiming the whole operation succeeded. Missing
fixture datasets are `unavailable`, even where the original fixture API returns an
empty mapping. An empty logical identifier batch is `not_queried`.
The database release is the client's reported ChEMBL version. Its origin distinguishes
status responses, fixtures and the existing client cache; it is explicitly not
verified independently for each page. Cached release metadata must not be read as
proof that every reused page belongs to that release. Native document metadata is
preserved without DOI enrichment; missing authors and indication bibliography stay
explicit gaps. `tests/core/test_chembl_acquisition_offline.py` covers this boundary.

In development, indication observation also retains native reference pointers under
`chembl_indication_references@1`. `indication_reference_context` binds every occurrence
to its received page/query/decoded hash and indication/molecule/disease row; fixture
reads instead bind to the original decoded client result. Overlapping disease query
pages retain separate occurrences even when the returned row is deduplicated.
Completed pages survive a later-page or release-lookup failure. Source release and
retrieval bases retain their existing scope, not a verified reference-target version.
Native grouped identifiers stay grouped. Valid HTTP(S) pointers are incomplete web
citations; identifier-only forms are `other`, with their original form in the note.
Content-based IDs preserve alternative forms and avoid replacing fuller host citations.
Their role is `source_cited_reference`, with target access explicitly
`not_queried_by_this_operation`; no linked-source resource access is credited.
Absent/malformed forms and missing target metadata remain explicit bibliography gaps.
No extra requests, publication enrichment, permission inference or schema changes
are made. `tests/core/test_indication_bibliography_offline.py` covers the slice.

PubChem's adapter (since 0.13.0) observes built-in online and fixture `compound`,
`structure` and BioAssay `assays` operations. Compound properties and structure
matches declare `source_version: {value: null, basis: not_stated}`. BioAssay retains
native `Version`, `Revision` (including zero) and `LastDataChange` per received assay
summary; these are assay revisions, never a global database release or proof of the
version of every CSV row/compound property. Incomplete revision pairs remain unknown.

Decoded response identities and transport records preserve POST-body identities,
CSV rows for the requested target, summary/property chunks, row-order rules and
caps. A later batch failure retains received pages and their PubMed pointers as
`partial`, with the terminal outcome and original exception; its count explicitly
means received target rows before completion. Received empty rows, HTTP absence,
rejected structure input, unavailable fixtures and unqueried offline access remain
distinct. Rejected input is not credited as completed source-data access. No raw
scientific return or exception is changed.

PubChem's verified resource description is separate from measurement PubMed pointers.
Missing pointer metadata and depositor bibliography remain explicit.
Pointer citations use content-based identities, so an incomplete source pointer
cannot replace a fuller host citation under the same PubMed publication identifier.
Its original publication id remains in the trace and bibliography-gap record.
`SourceName` and `SourceID` do not imply direct access to that depositor. Full native summary
forms remain on observed response pages. Stored readers add no credit. Coverage is
tested by `tests/core/test_pubchem_acquisition_offline.py`, also copied unchanged
into installed-provider and future staged-artifact gates. Cards and schema are unchanged.

BindingDB's adapter (since 0.13.0) retains accession/cutoff/limit, the applied
`bindingdb_record_order@1`, totals/caps, native response identities, retries and
original DOI/PubMed pointer forms. Successful REST and fixture responses state no
global version. The cutoff is recorded as `{value, unit}` in `cutoff_scope`, with
its application basis: submitted to REST, applied to the mirror index, or not
reapplied by the existing fixture client. Fixture selection behavior is unchanged.

`MirrorBindingDBClient.ligands` is observed as `access: mirror` without HTTP
requests or network attempts. Its release comes from the installed manifest, which
is retained with its original URL, checksum, installation time and a content hash.
This is client-manifest metadata, not live REST/version proof or independent index
integrity verification. `retrieved_at` retains the client's installation-time basis;
`started_at`/`finished_at` identify the current query. Mirror installation/update and
client-constructor failures remain outside this query boundary.

Decoded empty answers, absent fixtures, offline-unqueried queries and failures
remain distinct. HTTP errors preserve BindingDB's native `ConnectorError`; a 404
is not reinterpreted as record absence. Received data that fails local processing
is `partial`, retaining the response identity and count basis before completion.
Corrupt mirror reads retain known manifest metadata but get no completed-access
credit. Saved readers add no credit. Card payloads, source mappings and schema are
unchanged.

Publication pointers use content-based citation identities, preserving differing
source forms and fuller host references. Missing title/authors/year remain explicit;
no DOI enrichment is performed. The verified BindingDB resource description is a
separate citation. REST measurement origins remain unknown; the mirror's declared
`data_source` is preserved without claiming that imported providers were consulted.
The source-local parser fix (#114) treats an exactly empty HTTP 200 body, a JSON
empty string and decoded empty affinity lists as evaluated-empty access. Only this
client opts into an empty body in the shared JSON transport; other clients keep
their unreadable-body retries. Whitespace-only bodies, malformed JSON, unexpected
nonempty payloads and HTTP errors remain failures. Original wire hashes, archive
identities and retrieval times are retained, including replay and saved fixtures.
The official REST documentation declares an empty string; a public no-match probe
on 2026-10-04 returned HTTP 200 with the native empty affinities array. Compatibility
tests exercise the documented string forms synthetically, not as a claimed live outage.
See `tests/core/test_bindingdb_acquisition_offline.py`, also run unchanged in
installed-provider CI and future staged gates.

## Deprecated (removed before 1.0)

Each warns with `DeprecatedUsageWarning` (`SABUESO-W-DEPRECATED-001`, also a
`FutureWarning`) and still works:

- `fetch_uniprot_json`, `fetch_chembl_json`, `fetch_pubchem_json` and
  `tools.db.pdb.fetch_pdb_json`: use `get_*`;
- `create_protein_card_online`, `create_molecule_card_online` and
  `create_compound_card_online`: use `sabueso.resolve`, which takes `pubchem:<cid>`
  since #50.

`create_*_card_from_json` and `create_*_card_from_file` stay, for offline work and tests.

## Enriching cards (#86)

A source that adds knowledge to cards declares an enricher in `sabueso/enrichers/`
(`devguide/SOURCE_ARCHITECTURE.md`). The declaration has:
- the option and source name;
- the registry id;
- the knowledge areas it answers;
- the organisms it covers;
- `requests`, `fetch` and `map`.

The runner applies what every source needs: coverage (`not_applicable`), `not_found`
and `error` per request, and a fixed order. The knowledge-state rows and the migration
map are derived from the declarations.

To add one:
1. Write the client, the `get_*` function and the mapping, as above.
2. Write the enricher, and register it in `ENRICHERS` in the order it runs.
   `stage` places it among the bespoke enrichments; new sources use the default,
   `after_bioactivity`.
3. Add the option and its client to `resolve_protein_card`, with their digesters.
4. Add fixtures, and a card in the card-shape builder.

`tests/core/test_enrichers_offline.py` checks the wiring: the parameters, the
digesters, the registry entry `in_use`, and the derived rows.

RCSB structures, the ChEMBL/BindingDB/PubChem BioAssay group and NCBI Gene stay
bespoke, for the reasons in the architecture document.

Before designing a client, survey the server's own programmatic access: batch queries
(RCSB GraphQL `entries`), per-target queries (PubChem `assay/target/accession`), bulk
release files, usage policies and throttling headers. Test them live, and check that a
faster route keeps a stated identity (#98).

Every client uses the shared services in `sabueso/tools/db/`:
- `_http.urlopen`, never `urllib.request.urlopen`, for the user agent and the retries
  (a test checks it). A request that reads JSON passes `expect_json=True`, so that an
  unreadable 200 answer is asked again (#97). Leave it out where an empty or non-JSON
  body is an answer (InterPro's empty body, Reactome's plain-text version);
- `_http.gather`, for a service answered one record per request, with the pace its
  online client states (`workers`, `per_second`); saved answers need none (#98);
- `_release`, for a source published as whole releases;
- `_keys`, for a source that takes a personal key. A client that needs one calls
  `_keys.required(...)` when asked, and the runner records `not_queried` if the key is
  missing. A key never goes into a record, a message or a cache.

## Boundaries

- **MolSysMT.** Sabueso retrieves knowledge records, not coordinate files.
- **Licensing (#29).** Returning a record to the caller is fine. Storing or
  redistributing it depends on each source's terms.

## Possible future problems

- **Caching.** Sources have rate limits, and no client caches on its own. Reuse goes
  through the retrieval archive the user asks for (`reusing(max_age)`, #100), which
  records what it served and when; what may be kept follows each source's terms (#29).
- **Envelope drift.** The `record` of a source changes when the source changes its API.
  Mappings absorb that; direct users of `get_*` see it. The envelope is stable, the
  record is not.

## Explicit abstract acquisition

Europe PMC `get_abstract(identifier)` uses the same query, core service
and bounded retrieval as `get_article`. Its operation is `abstract`.
The projection adds the original `abstractText` only when present.
It distinguishes omitted, null, blank and populated text. A separate
fixture path `europepmc/abstracts/` keeps metadata-only projections
out of the reader. A completed search with no results returns an empty
record set. Unavailable fixtures and transport failures remain errors.

The receipt includes the projection digest and a per-record text state,
length and UTF-8 digest for strings. No abstract is copied into the
bibliography or runtime credit. Publication terms apply to raw and
projected text. No full-text URL is followed. For the
[public check](../CHECKPOINT.md#explicit-europe-pmc-abstracts),
replay the original core response to reproduce the projection.

## Explicit article metadata acquisition (since 0.13.0, #92/#108)

Europe PMC `get_article(identifier)` explicitly queries REST search with `resultType=core`
using EXT_ID + SRC:MED, PMCID or DOI. The returned projection includes native identifiers,
title, full returned author records, journal/date/pages, licence/open-access declarations
and native URL/reference forms. It excludes `abstractText` and never follows a full-text
URL. Official endpoint semantics: <https://europepmc.org/RestfulWebService>.
Multiple matching records and a capped/incomplete answer remain visible; fragment
binding refuses absence, ambiguity and missing source-stated publication identity.

Queries retain service-version basis (not article revision), wire/decoded/archive
identities, original times, retries, explicit empty/HTTP-absence/failed/unavailable/
unqueried outcomes, received subsets and original per-result/portable references.
The bibliographic projection's exact field set is `core.article_metadata.FIELDS`.
Unknown native author/year/journal/page fields remain citation gaps; no secondary
lookup or inferred alias fills them. Saved raw core answers may contain abstracts;
existing `PUBLICATION-TERMS` raw retention stays unchanged. Metadata is explicit
support for supplied-fragment intake, not an automatic card enrichment or new article
coverage claim. No enricher/bulk/knowledge-packet request is added.

## ClinicalTrials.gov observation and native references (development, #108/#127)

Built-in `studies` and `study_references` preserve logical/normalized NCT queries,
version and page requests, decoded identities, native entries, continuation tokens,
original retrieval times and archive reuse. The rule
`clinicaltrials_registry_observation@1` distinguishes the API protocol version,
registry-reported data timestamp and native study update date. The timestamp is
client-reported, not independently verified for each page; update dates are neither
publication years nor content revisions. All continuations, including after an empty
page, must finish before reporting missing ids. Equal duplicate records retain all
observed occurrences; contradictory same-NCT records fail rather than choose a value.
Malformed envelopes, unrelated identities and repeated tokens also fail. Completed
page/version scope survives later failures as `partial`; no failed request invents
a missing study. Empty batches are `not_queried`; evaluated empty responses differ
from unavailable fixture files or identifiers outside a frozen subset. Fixture
negative answers require an explicit `missing` declaration.

`get_study_references(identifiers, client=None)` returns the usual source envelope
with `kind: study_references` and `record: {studies, missing}`. It asks for native
identification, last-update and reference modules separately from existing clinical
fields. Native PMID, reference type/free citation, retractions, see-also and IPD
links are retained, with their exact page/entry/hash occurrence. Registry records
use `source_registry_record`; declared pointers use `source_cited_reference`.
Free citations are not parsed into invented title, author, year or DOI fields.
References without metadata and absent/malformed modules retain explicit gaps.
No linked publication or dataset is fetched. The caller may explicitly pass a
native PMID to Europe PMC `get_article`; that separate acquisition contributes its
own source/version and complete returned personal/collective authors (#128).
Citation or registry terms do not license linked articles or participant data.
Clinical SourceAssertions, mappings and frozen schema 0.3.12 remain unchanged.
`test_clinicaltrials_acquisition_offline.py` exercises both operations, public
registry/article fixtures, workflow capture and inert saved bibliography readers.
