# What can Sabueso tell us about TcTIM ligands?

Review on 2026-12-29 for [Sabueso #23](https://git.uibcdf.org/MolI/sabueso/issues/23).

**One of 257 tested identities has an explicit Kd. One has a site link.
They are different compounds.** This is a count of the public P52270
capture, including contacts from **1SUX**, within the sources consulted.
It cannot establish how many ligands or sites exist in the literature.

## Reproduce the capture

From the checkout root, in the development environment, run

```bash
python examples/user_journeys/tctim_ligands.py --initial --coverage
python examples/user_journeys/tctim_ligands.py --coverage
```

The [example](../examples/user_journeys/tctim_ligands.py) builds a
protein Card with fixtures, adds the explicitly requested missing records
to the ligand Deck and compares the same protein to both Decks. Use
`--output DIR` with either call to inspect individual statements in
HTML and TSV. The [regression](../tests/core/test_ligand_report_offline.py)
checks totals against the exported rows. No external query is required.

| Unit counted | Result after supplement |
| --- | --- |
| Tested provider records | 272 of 272 anchored, up from 255 |
| Distinct anchored identities with an assay | 257 |
| Additional site-only identities | 5 |
| Activity rows | 493 ChEMBL and 17 BindingDB |
| Result status | 325 quantified, including two limits, and 185 not determined |
| Tested identities with a site link | 1, represented by two provider records |
| Molecular formula, isomeric SMILES, ChEMBL ID | 257 each |
| Calculated ChEMBL ALogP | 257 |
| Molecular weight | 256 selected values, one conflict for BTS |
| Retained PubChem CID | 257 with unknown coverage |

The denominator for the descriptor counts is the 257 tested identities.
Grouping follows `protein_ligand_site_links@1` and the explicit identity
anchors in the capture. Each tested form and its assay survive grouping.
The four BRENDA modulator roles remain separately inspectable. A name
or a shared article alone cannot assign them to a tested form.

| Endpoint | Rows with equality | Other results | Identities with equality | Of these, linked to a site |
| --- | ---: | --- | ---: | ---: |
| Kd | 1 | none | 1 | 0 |
| Ki | 0 | none | 0 | 0 |
| IC50 | 37 | 1 lower bound | 20 | 1 |
| Inhibition | 285 | 1 lower bound, 185 undetermined | 243 | 0 |

These sets overlap. A reported equality can occur in several records
describing the same experiment. IC50 and percentage inhibition answer
different questions from equilibrium affinity.

- [CHEMBL567076](https://www.ebi.ac.uk/chembl/api/data/activity/3011879.json)
  has Kd 10.4 µM and IC50 6.5 µM for CHEMBL5834. The comparison found
  no site for it. See [PMID 19733070](https://pubmed.ncbi.nlm.nih.gov/19733070/).
- BTS in [1SUX](https://www.rcsb.org/structure/1SUX) links to
  CHEMBL1161789 and BindingDB 50597989. Both IC50 rows give 33 µM
  and cite [PMID 35189560](https://pubmed.ncbi.nlm.nih.gov/35189560/).
  Count one identity. A structural observation alone cannot assign an
  assay mechanism or establish two independent measurements.
- `card.get(molecular_weight=True, output="both")` on the BTS compound
  preserves both alternatives. A value-only display hides why the cell
  is empty. For the 257 PubChem gaps use `plan_enrichment(pubchem_cid=True)`
  on the compound of interest before requesting acquisition.

## Additional public checks

These checks used public IDs with explicit requests. The frozen capture
above remains unchanged. On the two informative forms, `enrich(pubchem_cid=True)`
recovered **5319518** and **162569** respectively. The PUG-View
Experimental Properties request returned HTTP 404 for both. Other
sections, the other 255 compounds and unqueried sources remain open.

[ChEMBL](SOURCE_ACCESS.md#compound-observations) returned five activities
for CHEMBL567076 and two for CHEMBL1161789 in release 37. Only three of
seven belonged to CHEMBL5834. The [Ki for BTS](https://www.ebi.ac.uk/chembl/api/data/activity/1508997.json)
belongs to a different target (CHEMBL2026). Any aggregation that ignored
the target would falsely fill the gap for TcTIM. A preliminary request
to the molecule endpoint returned HTTP 500 or timed out. Querying
activities directly succeeded for both IDs. Every row must match the
tested ID. The extra identity request is only needed on empty results.
The two successful reads and the PUG-View absences repeated from an
archive with sockets blocked.

### Where could additional measurements come from?

A separate diagnostic screen used RDKit 2026.09.2 with default sanitized
SMILES parsing and standard InChIKey generation. For each data table,
deduplicate literal SMILES, generate full keys and intersect with the
257 retained ChEMBL keys. Use the [reviewed files and versions](pending_proposals/compound_properties.md#additional-source-decisions).
This only estimates the payoff of further work. No candidate was added
to a Card or treated as a source assertion of identity.

| Input | Distinct strings | Distinct generated keys | Full-key candidates |
| --- | ---: | ---: | ---: |
| ExpansionRx v1, `SMILES` | 7,617 | 7,617 | 0 |
| MixtureSolDB v3, `SMILES_Solute` | 810 | 809 | 0 |
| SangsterLogP v1, first sheet, `SMILES` | 23,520 | 23,520 | 12 |

For SangsterLogP, taking only the first key block would produce 14
candidate connectivity matches. Keep the two extra matches out.
Eleven of the twelve full-key candidates have an experimental method
code and six carry the recommendation flag. Even those six need a
source-backed form assignment and verification of what was measured.
The twelve candidate workbook IDs are `R38310255`, `R38313282`,
`R38317777`, `R38319736`, `R38320155`, `R38320501`, `R38321111`,
`R38322866`, `R38323445`, `R38329401`, `R38335803` and `R59816180`.
A zero in this screen says nothing about other forms or sources.

## API and maintenance decisions

The [previous review](GLOBAL_AUDIT_20261228.md) counted 97 canonical
properties and 60 direct flags. Repeating the same census now gives
107 and 70, including 30 small-molecule properties. The protein census
stays at 46 and `sabueso.__all__` at 62. Count the union of names from
`sab.list_properties()` and the length of `sab.list_properties(direct=True)`.
These counts measure API size. Scientific coverage needs the denominators
above.

1. **Start with the user's question.** Show the target, endpoint,
   distinct tested identities, forms, missing coverage and linked sites
   together. Retain access to each row, citation, assay and alternative.
   Use the existing ligand table and detailed property answers. The
   example supplies an inspectable baseline without adding another
   public report method.
2. **Prioritize the Kd case.** Check the site coverage of the remaining
   P52270 deposits for CHEMBL567076 with a bounded, explicit plan. Show
   which deposits and forms were checked. Success means a supported
   link or a precise account of the remaining gap.
3. **Stop routine expansion of the property list.** Revisit the six
   recommended Sangster candidates if experimental partition evidence
   becomes a priority. A source reader should preserve qualified raw
   observations even when a common property cannot yet be justified.
   Maintain one table reader per definition and test the shared getter,
   shortcuts, identity checks and original citations together.

The most useful usability test is whether a reader can distinguish the
BTS IC50, the unrelated Ki, the single TcTIM Kd and the conflicting mass
without losing the underlying records. Independent human review remains
pending.
