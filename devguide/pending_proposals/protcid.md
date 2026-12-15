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

On 2026-12-15 all four GET requests above timed out from Ixtlilton
after 13 seconds each with zero response bytes. No table, provider
absence claim or changed data terms could be verified. The separate
[PPI3D control](#ppi3d-numbering-control) supplies no ProtCID observation.

## PPI3D numbering control

The [download help](https://bioinformatics.lt/ppi3d/clusters/help)
describes historical assembly labels. On 2026-12-15 we used
[the 1TCD A/B link record](https://bioinformatics.lt/ppi3d/download/interface_links/protein_protein-1tcd-1-1tcd_A-1-1tcd_B-1.pdb)
and the two resources it names. The contact endpoint returned identical
JSON with the advertised `.pdb` suffix and the documented `.json` suffix.
The help example for 1KTZ returned a link record but its `.json` contact
URL returned HTTP 500. A link alone gives no guarantee of a usable response.

**Finding for [Sabueso #10](https://git.uibcdf.org/MolI/sabueso/issues/10).**
In the [original contact table](https://bioinformatics.lt/ppi3d/download/interface_residues_and_contacts/protein_protein-1tcd-1-1tcd_A-1-1tcd_B-1.json),
all 140 contacts have two endpoints. For each side, compare chain, name,
insertion code, `residue_number_in_sequence` and
`residue_number_in_structure` with `interface_residues`. All 280 comparisons
fail with the two numbers in their declared order. Reversing their order in
one table gives 280 matches covering all 41 A and 38 B rows. In the first
A record the residue table states 10 and 12, while the contact states
12 and 10. Across all 79 residue rows, the first number matches the
residue letter at the coordinate position and the second matches the
letter at that index of the retained P52270 sequence.

A label inversion in one table is a hypothesis. These checks establish
internal disagreement. Keep both fields unchanged and leave cross-table
assignment unresolved pending clarification from the provider and an
independent control with insertion codes. Do not treat these observations
as a chain mapping, a canonical sequence projection, a PDBePISA match
or permission to redistribute data. Local geometry and contact comparison
continue under [TopoMT #195](https://git.uibcdf.org/MolI/topomt/issues/195)
and [BindingMT #117](https://git.uibcdf.org/MolI/bindingmt/issues/117).

Recheck the [pinned originals](../README.md#shared-development-data)
without network access. The [check](../../devtools/qualify_ppi3d.py)
rejects changed input hashes before interpretation.

```bash
python devtools/qualify_ppi3d.py local_data/sources/ppi3d-1tcd-2026-12-15
```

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
