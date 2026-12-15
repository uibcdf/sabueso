---
summary: Assess recurrence of chain interfaces across entries and crystal forms.
issue: https://git.uibcdf.org/MolI/sabueso/issues/10
status: evaluating
opened: 2026-12-14
area: [source-access, interfaces]
---

# ProtCID chain-interface recurrence

**Decision on 2026-12-14.** Keep ProtCID under evaluation. The
[source coverage plan](https://git.uibcdf.org/MolI/sabueso/issues/10)
can use this source to ask how often a chain interface occurs across
crystal forms of homologous proteins. A method call on a single PDB
entry answers a different question. See the
[ProtCID paper](https://doi.org/10.1038/s41467-020-14301-4) and the
[download field definitions](https://dunbrack2.fccc.edu/protcid/Help/HelpDownload.aspx).

## Public control and access

The retained UniProt P52270 entry lists Pfam PF00121 with entry name
`TIM`. The RCSB polymer record for 1TCD also lists PF00121. These two
records guide a group lookup. They establish no ProtCID membership.

From Ixtlilton the [metadata API](https://dunbrack2.fccc.edu/protcid/download/downloadAPI_instructions.html)
returned HTTP 522 for the two trial suffixes `(TIM)` and `(TIM)(TIM)`
under `https://dunbrack2.fccc.edu/downloadapi/api/download/ChainCluster/`.
The help and API instructions also returned 522 to the same local
client. This leaves the homomer spelling, service availability elsewhere
and coverage of 1TCD unresolved. No sequence, uploaded model or remote
calculation was involved. No valid table was obtained.

The [source repository](https://github.com/DunbrackLab/ProtCID) identifies
its software licence. We have not verified separate reuse terms for the
cluster tables. Preserve that distinction for fixtures and distribution.

## Next receiving check

1. Obtain the exact group link from the public entry search or an original
   chain-cluster text download. Record its URL, retrieval date, compression,
   SHA-256 and version if stated. Confirm data terms before distributing it.
2. Keep summary rows and individual interface observations separately.
   Preserve native group and cluster IDs, the original PDB and interface
   IDs, crystal-form identifiers, membership flags and their row locations.
   Keep domain clusters on their own axis.
3. Count distinct PDB entries and distinct crystal forms within the
   selected group and cluster. Retain the provider's summary denominators,
   missing identifiers and duplicate observations. Check a repeated entry,
   several entries in one crystal form and a case outside the cluster.
4. Inspect the 1TCD rows before proposing a cross-source association.
   Require an explicit copy and operator correspondence. A ProtCID PISA
   membership flag alone cannot identify a report in a particular
   PDBePISA capture. Recurrence across homologues cannot establish the
   biological state of an individual entry.
