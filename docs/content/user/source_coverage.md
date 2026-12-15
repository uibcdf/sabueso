# Source coverage

Development FDA OOPD now reads original public detailed-page artifacts on
requested page subjects. Designation and approval tables, procedural dates, blank
exclusivity fields, N/A and sponsor qualifiers stay independent. The HTML does not
echo cfgridkey; the requested URL or supplied declaration binds a page, not a stable
designation, product or protein ID. No target/modality defaults, clinical conclusion,
search completeness or automatic card enrichment. The later shared-transport live
check receives HTTP 404; native supplied-artifact reading is qualified separately
from restored automated access.

Development TTD retains original target listing declarations on exact source IDs;
entry names/placeholders and type labels do not infer protein identity or a clinical
finding. Data terms remain NOT-STATED with unknown sharing. Development iPTMnet
reads all original HTML substrate-group rows and hidden references under database
CC BY-NC-SA 4.0, without canonical residue projection or confidence recalculation.

The [SABIO-RK lookup](bioactivities.md#which-kinetic-parameters-were-measured-for-each-construct)
reads kinetic entries that explicitly list the requested UniProt accession.
The assay can involve a mixed complex, a tagged form or a mutant. Check
composition and construct description before comparing activity. Queries
are explicit and subject to the [HITS terms](https://sabiork.h-its.org/ui/terms).

The [Q-BioLiP lookup](bioactivities.md#which-assembly-sites-does-q-biolip-report)
covers interactions returned by one PDB or UniProt search, including
both relevance flags. Multi-accession sites remain at assembly scope.
An empty search and a failed page or export have distinct outcomes.

The [ROAD lookup](bioactivities.md#which-ligand-instances-and-residues-does-road-report)
reads the versioned nonredundant table. A site belongs to one ligand
instance. The source class describes geometry. ROAD membership cannot
establish activity, biological relevance or a complete inventory.

Development BRENDA reads source EC-class names and descriptions, preserving
native RDF terms and every received solution on an independent EC subject.
This does not establish an individual protein's catalytic activity or kinetics.
The [enzyme modulator query](bioactivities.md#which-inhibitors-or-activators-does-brenda-report)
uses only inhibitor and activator records linked to the exact UniProt accession.
ASD is deferred pending authorized access. TTD has a scoped native listing reader. Its unknown
use/sharing conditions are recorded in the source catalog.

Development Pharos/TCRD reads exact native target identity and five selected fields,
including the provider TDL literal, without calculated ranking or aggregate
association coverage. Development DepMap reads exact-model descriptive context
from full 24Q4-v1 Model.csv, not gene dependency or essentiality matrices. Both
preserve original source support and independent revision/terms scope; the selected
DepMap article states CC BY 4.0, while a separate Pharos output grant is unstated.

Development WikiPathways access preserves the complete received native bulk JSON
before exact namespaced-token selection across seven original xref fields. Counts
of received rows and matching pathway occurrences are separate; no independent
registry total or species filter is stated. Provider-unique groups and shortened
descriptions do not supply GPML-node coverage or roles. A not-listed reference,
unavailable file and failed request stay distinct. Pathway date labels, scientific
revision gaps and original bytes/time survive; no linked acquisition or card intake.
 for scientific journeys

Development EMA orphan access retains independent original designation pages for
an exact EU number. Complete native export totals, repeated pages/dates, procedural
status and product references stay source-scoped. It does not infer marketing
authorisation, efficacy, modality or biological identity. EMA attribution, original
bytes/time and bound snapshot/replay are preserved; linked documents are separate.

Development CIViC supplies independent native accepted items on complete molecular
profiles for an explicit monthly release. Combined variants/therapies, discrepant
directions, significance, levels/ratings, source support and flags stay literal.
No protein identity projection or clinical interpretation follows. CC0 content,
original response/time/byte SHA and bound snapshot/replay scope are preserved.


Development DrugCentral supplies independent native drug-target observations with
full raw activity/MOA/source context and original composite-target scope. It does
not infer potency, molecule identity, clinical effects or automatic card enrichment.
Data retains [DrugCentral CC BY-SA 4.0](https://drugcentral.org/privacy), original
provider attribution, modification notices and applicable share-alike.

Choose sources according to the question. This table covers the protein/comparator,
molecule/activity and disease/related-entity workflows; the full resource list is
in {doc}`data_sources`. A connector, a cross-reference and direct source access
have different meanings.

| Source | Knowledge used in these journeys | Scope to inspect |
| --- | --- | --- |
| SWISS-MODEL Repository (development) | All returned PDB/homology-model occurrences, source sequence and chain alignments | Full unfiltered metadata, native score dictionaries and mutable download pointers; MD5 hashes the target sequence. Explicit model selection checks the original ModelCIF and SHA-256. No current UniProt projection. CC BY-SA 4.0 data terms. |
| AmyPro (development) | Native amyloid entry categories and declared regions on an investigated sequence | Exact AmyPro ID, full received export and independent parent bounds/mutation/publication pointers; no current UniProt projection or inferred experimental class. Export/sequence revision and data reuse are unstated. |
| UniProt | Protein identity, sequence, function, features, references and stated cross-references; development explicit parent-declared isoform FASTA | Isoform/construct scope, distinct names/IDs and independent parent/canonical/isoform revisions. Explicit sequence access does not change canonical candidate or card-enrichment scope; a cross-reference does not mean the linked resource was queried. |
| NCBI Taxonomy | Source-stated organism ranks and ancestor IDs | Development online/fixture batch observation retains source omissions, unanswered failures and unavailable local inputs separately. API route version is not a taxonomy record revision; unknown revisions and underlying taxonomic bibliography remain explicit. |
| RCSB PDB | Experimental entries, constructs, chains, assemblies, ligands and primary citations | Requested entries and revisions. Opt-in sequence search returns separate polymer entity hits. Assembly reads preserve copies, operators and ligand scope. |
| ChEMBL | Target activities, molecule identity/properties, phases and indications | Target assignment, assay/type/relation/units, duplicate measurements, caps, source-reported release and partial results. |
| BindingDB | Target affinity measurements and publication pointers | Experimental context, source identity joins, query cutoffs, copies and source/REST version gaps. |
| PDB CCD / UniChem | Chemical components and explicit cross-source molecular identity | Standard InChIKey, unanchored records, linked-provider scope; linked resources are not additional direct access. |
| MONDO | Disease identity, stated equivalents and hierarchy | Related ids are not necessarily equivalents; unresolved EFO terms remain unresolved. |
| Open Targets / Orphanet | Disease-associated targets/genes | Source-specific scores, association types and gene/product identity; associations are not proof of mechanism or efficacy. |
| ClinicalTrials.gov | Registered studies explicitly cited by ChEMBL indications | NCT ids, registry status and limits; intervention names are not molecular identity, and registry entries are not clinical outcome proof. |

## Knowledge and execution coverage

Development ClinGen receives a full native gene-validity export and retains
independent exact-HGNC declarations with classification, inheritance, SOP, expert
panel, report and date. All 3702 received fixture rows are validated before selection.
Legacy report namespaces and unknown timezone survive; file/classification dates
are not scientific revisions. Not listed differs from explicit No Known Disease
Relationship and failed/unavailable access. CC0 curated-content terms stay separate
from linked publications. No strongest-class ranking, protein/variant interpretation,
dosage/actionability query, linked report acquisition or card enrichment is added.

Development HPA supplies a complete received single-gene JSON subset and
independent native RNA/protein summary categories. The public TPI1 fixture has
22 categories. Native nulls differ from missing fields; gene references do not
merge protein/isoform identity. Raw quantitative fields remain in the envelope
without normalized projection. This is not a full tissue/assay export. Scientific
revisions are unstated; source CC BY 4.0 and third-party rights remain explicit.
No automatic card intake, sequence placement, linked acquisition or job is added.

Development SIGNOR retains all received headerless causal occurrences for an
explicit UniProt/organism request. Query participant roles and native taxonomy
remain separate; complexes/families, direct/indirect flags, effects, mechanisms,
residue motifs, score literals and publication context survive without expansion
or physical binding/experimental classifications. Revisions and independent totals
are unstated. A native no-result declaration differs from failed/unavailable access.
No linked articles, sequences, networks or calculation jobs are queried.

Development APPRIS reads one exact human ENSG gene through its provider-default
exporter. All received native occurrences survive, including repeated/conflicting
transcript names, coordinates and principal labels. No principal isoform, assembly,
protein identity, residue projection or completeness is inferred. Source scores,
notes and method flags stay literal; no linked support or additional filters are
queried. Dataset/assembly/record/sequence revisions remain unstated. Received empty
rows, unavailable fixtures and failed access remain distinct.

Development Complex Portal observes one explicitly selected CPX declaration and
its full native participant array. Participants include non-protein components;
occurrence counts do not establish stoichiometric copies or unique entities.
Prediction flags, ECO codes, confidence stars and feature/reference scope remain
native; no new experimental class, graph closure or binary interaction is inferred.
Source release dates do not supply complex/sequence revisions. Supplied files
retain query binding and local hash receipts without proving remote access;
search, secondary IDs, linked support and sequence/coordinate queries are unqueried.

Development CATH access observes one explicit domain summary on a required fixed
release route. Independent ATOM/COMBS sequences and structural residue/segment
correspondences stay native. Response release/revisions are unstated; the requested
route is not an observed source version. Original GO/EC context stays attached,
without a protein identity merge or canonical projection. Supplied snapshots retain
caller declarations and hashes without proving remote access; linked records,
coordinates, sequence scans and jobs remain unqueried.

`Card.knowledge_state()` describes scientific knowledge/coverage on a protein
card. Acquisition traces describe observed requests and their outcomes. Inspect
both, together with enrichment reports and deck membership/exclusions. `not_stated`,
`not_queried`, `unavailable`, `partial` and conflicting knowledge need different
interpretations; none automatically establishes a biological negative.

Sabueso 0.14.0 observes declared operations across 35 source families, including
UniProt, RCSB, Europe PMC, ChEMBL, PubChem/BioAssay, BindingDB, CCD, UniChem,
PDBe-KB, AlphaFold DB, InterPro, the bounded disease/clinical routes and NCBI
Taxonomy. Coverage is per declared operation; additional built-ins, custom clients,
arbitrary derived operations and complete bibliography remain explicit gaps.
Disease-deck metadata records scientific outcomes separately from original runtime
traceability. See {doc}`attribution` for exact scopes and original sidecars.

Development main adds observed GTEx tissue access, bringing declared source-family
coverage to 36. Its requested dataset label remains separate from unknown native
revision and whole-dataset completeness. Development UniRef now observes existing
cluster/member pages, revisions, limits and partial failures within the same
`UniProt` source family. Development OMA now observes xrefs/protein/ortholog access
and separately attributes name resolution to UniProt, bringing declared coverage
to 37 source families. Received/client rows precede card taxon/limit selection;
continuation and unknown native OMA revisions stay explicit. Development gnomAD
now observes variant/transcript/consequence/pext GraphQL access, bringing declared
coverage to 38. Dataset/genome request labels differ from unknown native releases;
partial batches, fixture availability and unqueried upstream gene prerequisites
remain explicit. Derived comparative operation observation stays open. These extensions are outside
published 0.14.0 and do not qualify whole-dataset or full consumer acceptance.
Online UniRef members allow at most 100 logical pages and reject repeated request
URLs. Exhaustion or cycles fail without installing partial card knowledge; the
5,000-member ceiling remains successful explicit truncation. Completed-page
observations do not establish global absence or whole-cluster completeness.

The access and journey extensions below are delivered in 0.14.0. Their individual
native input, licence, live-health and card-integration limits remain unchanged.

Development direct IntAct access observes one bounded native MITAB 2.7 page with
its query-total/result scope, body identity and service headers. Independent
interaction observations retain negation, complex expansion, methods and participant
namespaces. It does not extend automatic card enrichment or establish direct binding,
unique partner coverage, linked article acquisition or participant sequence placement.

The disease journey in {doc}`journeys` uses development rules `@2` to retain native
target/drug membership assertions and exact MONDO/member identity pins. Earlier
rules `@1` have metadata-only membership with explicit missing support. Its exported
runtime bibliography covers observed sources only. Development MONDO term/equivalence
queries retain index/release origins and citations. Development Open Targets/Orphanet
queries retain page/file versions, original times and reuse, scoped empty/failure
outcomes and resource citations; disease builders retain original input/support and
final deck/member pins. Development DISEASES, ClinVar and MedGen queries now
retain their own original file/page/version/identity receipts. Access is never
reconstructed or credited from nearby card statements. Native source versions in scientific
support do not prove that access was observed. Target selection limits can count
attempted candidates rather than successfully built cards; inspect both.

Development ChEMBL indication references now enter portable workflow attribution
with exact native row/page occurrence scope. Trial-registry, label and classification
pointers retain grouped identifiers and missing metadata. Their role is
`source_cited_reference`; linked targets are not consulted by that operation.
Development ClinicalTrials.gov study/reference queries now retain native NCT,
page/version/reuse/empty/failure scope. Explicit reference lookup preserves registry
PMID and link declarations; a separate Europe PMC lookup can add source-stated article
metadata to the workflow. Complete bibliography across other source families remains
pending. The scientific clinical enrichment route in the table is a separate scope.

Always inspect requested limits, source totals, truncation, unavailable records and
the query's actual scope before interpreting a count or empty collection. The
offline comparison uses frozen public subsets; it does not establish current
online availability. Fixture absence is not absence from an external database.

Development AAindex1 access is an explicit amino-acid reference query, separate
from these card journeys. Built-in online/fixture clients retain native scale
values, missing markers, publication pointers and observed download/record hashes.
Unstated release/units/terms remain unknown; no protein enrichment or positional
prediction occurs. See {doc}`protein_notebooks` for the direct API.

Development MobiDB access retains a complete native v1 source export, with explicit
sequence/release, annotation bases, series and representation issues. Independent
disorder and modification assertions retain their original axis and labels.
SIFTS access retains source-declared structure/UniProt segment correspondences,
original chain/numbering namespaces and unstated revision gaps. Neither performs
automatic card enrichment or sequence projection. The packaged source catalog
groups maintained adoption decisions without querying resources or activating
profiles. See {doc}`source_annotations`.

Development PDBe validation access retains native entry-wide raw metrics and
archive-wide/comparable-entry percentiles, with independent PDB-subject assertions.
Missing metrics and unknown validation/statistical revisions stay explicit. No
quality classification or automatic structure selection is performed. See
{doc}`source_annotations`.

Development UniParc lookup returns explicit raw/FASTA candidates, separately from
automatic card resolution. It validates archive and current canonical sequences,
keeps native historical references and unqueried isoforms, and reports per-entry
failures and independent row/check limits. Multiple entries can share a sequence;
a partial single match is not proven unique. See {doc}`sequence_candidates`.

Development AlphaMissense access reads precomputed canonical human substitutions
on their explicit source sequence axis. It validates the full declared CSV before
result caps, keeps native score/class literals and missing values, and distinguishes
computed grid coverage from returned scope. Host versions are separate from unknown
prediction revisions. No clinical assertion or card enrichment is added. See
{doc}`variant_predictions`.

Development EPPIC access preserves native interface/assembly method interpretations,
chain operators, area quantities and alternative/unit-cell scope. Explicit selected
interface residue access additionally retains side/serial context, ASA/BSA quantities,
zero/NaN distinctions and native region/entropy, without inferred contact membership
or numbering projection. PDB-REDO access
preserves deposited/baseline/restrained/final refinement stages and separately
requested input/software versions. Neither selects or replaces a structure, runs
new calculations or projects to current UniProt coordinates. See {doc}`source_annotations`.

Development GlyGen access keeps glycosylation and phosphorylation assertions on
its explicitly stated sequence, preserving native categories, glycan/kinase context
and provider/publication pointers. Table totals are checked; uncertain ranges and
missing numbering stay unplaced. No curated/experimental class or current-UniProt
equivalence is inferred. Direct iPTMnet now has a scoped original HTML report reader; its REST access
failure remains independent. See {doc}`source_annotations`.

Development AlphaFill metadata preserves the actual AFDB fragment and all native
transplant alternatives, with explicit angstrom RMSD/clash metrics and model-subject
predictions. LIGYSIS preserves one explicitly selected segment's full result HTML,
native sites/membership, provider scores/clusters and percent RSA. Unknown sequence
revisions and original donor/provider numbering prevent canonical residue placement.
These accesses fetch existing metadata/pages, with no coordinate downloads or jobs.
Changed LIGYSIS page format fails instead of silently changing scope.
See {doc}`source_annotations`.

## Reuse and citations

Use {doc}`terms` to inspect allowed use and obligations. Original literature
citations and resource-description citations remain distinct; bibliography does
not license downloaded content. Unknown versions or incomplete citations should
remain explicit. Exact stored references identify what you used, and original
runtime records identify the observed execution; preserve both for another reader.
