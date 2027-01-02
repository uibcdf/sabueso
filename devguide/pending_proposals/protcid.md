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

## TIM chain-cluster replay

On 2026-12-31 UTC the [TIM download](https://dunbrack2.fccc.edu/downloadapi/api/download/ChainCluster/%28TIM%29)
returned HTTP 200. The [API instructions](https://dunbrack2.fccc.edu/protcid/download/downloadAPI_instructions.html)
use one family name for a homomer. The gzip file contains 19,210 bytes
and expands to 136,727 bytes. Its SHA-256 is
`6854d7caa31cee8e819f9c842997c79b84ead4623832d1abe6b064a975b6853c`.
The file declares no revision. The [database page](https://dunbrack2.fccc.edu/ProtCID/default.aspx)
reported an update on 2026-12-23. Pin this particular download by hash.

The [local check](../../devtools/qualify_protcid.py) retains the native
rows and physical line numbers. The 75 summaries for supergroup 105522
end at `MediumSurfaceArea`. The 864 observations also have `Name` and
`Species`. All observations have supergroup `(TIM)`. Ten carry the
more specific group `(TIM);(TIM)`.

```bash
python devtools/qualify_protcid.py "$SABUESO_DATA_ROOT/sources/protcid-tim-2026-12-31/tim.txt.gz"
```

Under `protcid_tim_recurrence@1`, count distinct `PdbID` and `CfGroupID`
within each cluster. All 75 counts agree with the summaries, including
the distinct entries marked by each membership flag. The observations
cover 253 entries and 139 form IDs. The family denominators are 265
and 143. Cluster 1 contains 321 observations, 320 entry/interface pairs,
231 entries and 129 form IDs. The 71 literal `CrystForm` labels would
undercount these forms. Lines 217 and 220 both identify 4IOT interface 1
with form ID 23 and different labels. Retain both rows.

| 1TCD line | Cluster | Interface | Form ID | InASU | InPDB | InPisa | Entries | Forms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 250 | 1 | 1 | 19 | 1 | 1 | 1 | 231 | 129 |
| 672 | 25 | 7 | 19 | 0 | 0 | 0 | 6 | 3 |

The flags describe the particular interface observation. A match to a
PDBePISA report still requires a verified copy and operator mapping.
The [shared capture](../README.md#shared-development-data) is for internal
evaluation. The public download pages and software licence leave the
terms for redistributing the table unresolved. Keep the source under
evaluation in [#10](https://git.uibcdf.org/MolI/sabueso/issues/10).

Run `python -m devtools.qualify_tim_interface` to inspect both
recurrence observations alongside the 1TCD assembly, PDBePISA and
EPPIC correspondence and protein annotations. This local check
verifies the entry identifier and leaves the operator link unassigned.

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
python devtools/qualify_ppi3d.py "$SABUESO_DATA_ROOT/sources/ppi3d-1tcd-2026-12-15"
```

## Receiving criteria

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
