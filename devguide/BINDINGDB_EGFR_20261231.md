# One ligand on a heavily studied target

Use the [shared development inputs](README.md#shared-development-data) in
MolI_dev@3.14. The [example](../examples/user_journeys/egfr_bindingdb.py)
checks an exact request against the full target, replays a local mirror,
and builds a TcTIM ligand Deck. Sabueso [#19](https://git.uibcdf.org/MolI/sabueso/issues/19),
[#20](https://git.uibcdf.org/MolI/sabueso/issues/20) and
[#21](https://git.uibcdf.org/MolI/sabueso/issues/21) track this work.

```bash
python devtools/verify_shared_data.py
python -m examples.user_journeys.egfr_bindingdb
```

## Scope and cost

The December 31 UTC archive holds the BindingDB REST response for
P00533, UniProtKB P00533 and one UniChem lookup for source 31 monomer
50029668. The first identity lookup failed. The successful retry gave
DUYJMQONPNNFPI-UHFFFAOYSA-N. The example checks the captured values
offline. The shared notice identifies the providers and reuse terms.

The REST service reads by target and cutoff. Apply the exact monomer
and endpoint locally before the record limit. A first read still takes
the complete target response. The bounded request needs one identity
lookup. Its three archived responses replayed in 2.0 s with peak
process RSS of 134,292 KiB on Ixtlilton. These are observations of one
run in the development environment. The same request recovered all 285
IC50 rows from 32,728 target records. Fifteen exact repetitions share
their original assertions and relationships, leaving 270 Card rows.
Keep the native response for multiplicity.

An earlier unrestricted read passed 8 GiB while copying the full
inventory into each bibliographic use. The acquisition and the
Ackredit capture now retain the inventory once each. Every use
retains its acquisition ID, query and response identity. The full REST
replay retained 32,728 origins and 1,347 publication pointers with
peak RSS of 182,736 KiB. This measures the source read alone. See
[#22](https://git.uibcdf.org/MolI/sabueso/issues/22).

## Compare the mirror with the service

The installed BindingDB 202612 index contains 3,662,242 records.
Its manifest records the published MD5 and the original download URL.
Comparing monomer, endpoint, numeric value and PMID with multiplicity
gives these counts. Keep the original value strings and the separate
source contexts. Agreement on these fields cannot establish experimental
independence.

| Scope | REST | Mirror | Common | REST only | Mirror only |
| --- | ---: | ---: | ---: | ---: | ---: |
| P00533, all retained endpoints | 32,728 | 32,767 | 30,975 | 1,753 | 1,792 |
| P00533, monomer 50029668, IC50 | 285 | 285 | 285 | 0 | 0 |
| P52270, fixture and mirror | 17 | 17 | 17 | 0 | 0 |

In the TcTIM mirror, all 17 records state `data_source=ChEMBL`.
The assay table marks the shared groups as imported from ChEMBL.
The molecular fixture set used without the supplemental Rhea lookup
resolves 15 common keys, one different key and one unresolved pair
(CHEMBL5172018 missing). None of these counts establishes independent
replication or a specific copied experiment.

For the selected IC50 rows the REST response supplies 285 DOIs and
the mirror supplies 160. The remaining 125 REST DOIs have prefix
10.7270. The target comparison includes a 112 versus 112.4 nM pair
for monomer 21, PMID 17416531. The service has no stated release.
Keep precision differences and changes of coverage separate from any
interpretation of their cause.

The TcTIM Card uses the mirror and the retained UniProt and UniChem
fixtures. Its ligand Deck contains 15 molecular Cards. The selected
workflows already replay the required ChEMBL responses from an archive.
Defer a ChEMBL mirror until an identified workload needs a local index
across targets or releases. This comparison measures BindingDB access.
