# Overview

Sabueso turns what public databases and publications state about a molecular entity into
structured, traceable knowledge. It is the knowledge component of the MOLI platform:
**Sabueso knows; it does not discover.**

## What Sabueso produces in development

- Ask a question directly with `sabueso.get`. Choose `output="both"` to see
  the source, status and molecular binding of each answer.
- A **Card** holds one molecular entity, its resolved values, supporting
  SourceAssertions and relationships to other subjects.
- A **Deck** collects Cards and records each occurrence and its origin.
- A **Tile** represents a reusable subject such as a PDB entry, an assembly,
  a disease or a publication. Multiple Cards can refer to one Tile.
- **Views** answer questions about captured subjects using named rules.
  Examples include oligomer declarations, measured activities and identity audits.

## What Sabueso preserves

- **Every assertion.** Selection chooses a value to show, and never discards the others.
- **Conflicts and alternatives**, where sources disagree or are not comparable.
- **What is not known.** It tells apart what a source does not state, what was not
  asked, and what failed.
- **Identity with care.** Ambiguity is reported, and entries are never merged by
  similarity.
- **Exact states**, which can be cited by a pinned reference and read back unchanged.

## Sources

Proteins come from UniProt, with RCSB PDB, PDBe-KB, InterPro, AlphaFold DB, STRING,
NCBI Taxonomy and NCBI Gene. Small molecules and bioactivities come from ChEMBL,
BindingDB, PubChem, PubChem BioAssay, the PDB Chemical Component Dictionary and UniChem.
The full list, with what is queued, deferred or set aside, is in {doc}`data_sources`.

## Where to go next

- {doc}`quickstart`: a first session.
- {doc}`resolving`: queries, options, ambiguity and profiles.
- {doc}`concepts`: cards, SourceAssertions, conflicts, quantities, tables.
- {doc}`structures`, {doc}`sites_and_interfaces`, {doc}`bioactivities`,
  {doc}`literature_and_curation`: what a protein card knows.
- {doc}`decks`: cohorts, audits and inventories.
- {doc}`storage` and {doc}`upgrading`: keeping and citing knowledge.
