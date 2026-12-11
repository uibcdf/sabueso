# Prediction confidence receiving for #164

The inputs were retrieved from revision-pinned public examples. SHA-256
identifies each byte stream used by the Tile. The co-published files were
received together. Versions and ranks come from the original published
artifact names and the capture manifest.

| Input | Source | SHA-256 |
| --- | --- | --- |
| AlphaFold DB AF-P69905-F1 v6 ModelCIF | [Republished control](https://github.com/mbaffour/protein-structure-viewer/blob/6b92f9a1d52b44c22ec7f091ef826b3b7307d1c7/tests/fixtures/alphafold-db/AF-P69905-F1-model_v6.cif) | `eb7adbdd79775b0d694bacfa4b29872e05f4e56af26af880960d755c3036e230` |
| AlphaFold DB AF-P69905-F1 v6 PAE | [Republished control](https://github.com/mbaffour/protein-structure-viewer/blob/6b92f9a1d52b44c22ec7f091ef826b3b7307d1c7/tests/fixtures/alphafold-db/AF-P69905-F1-predicted_aligned_error_v6.json) | `9d6bfee2b49f0391f3be41fdc617bfb70e0b976660d48b422b69b96c2b92fa85` |
| AlphaFold Server AURKA–TPX2 rank 0 ModelCIF | [ipSAE example](https://github.com/DunbrackLab/IPSAE/blob/6174cf9e71cb1bd660cc805856a18c4871a6dec3/Example/fold_aurka_0_tpx2_0_model_0.cif) | `65d7aa6d739bad7dda4fa4ed48b2e95c7af2014ed43faa4300342c35725bd6ad` |
| AlphaFold Server AURKA–TPX2 rank 0 confidence JSON | [ipSAE example](https://github.com/DunbrackLab/IPSAE/blob/6174cf9e71cb1bd660cc805856a18c4871a6dec3/Example/fold_aurka_0_tpx2_0_full_data_0.json) | `419dba4195671c4f710f12441a1bce09211adbb4196ed788c8146c2a6f06ed49` |

The AF-P69905-F1 v6 Tile reports global pLDDT 98.06. PAE for alignment
positions 12–13 and predicted positions 1–2 on chain A is
`[[3, 2], [3, 2]]` Å. Interface confidence is inapplicable for this monomer.

The AlphaFold Server model has native ID `302abb5ba72b8f03`. In the published
files, the same atom-order pLDDT arrays in the CIF and JSON differ by up to
0.10 score points. The native confidence axis contains 372 tokens. Two
modified residues have several tokens each. The reader retains these
offsets and leaves the individual modified-residue and ligand atom tokens
unbound. The region across modified residues returns `partial` and lists
the omitted indices.
[AlphaFold 3 tokenization, Supplementary Information §2.6](https://www.nature.com/articles/s41586-024-07487-w#Sec29)

Direct indexing of the original JSON reproduced the two requested blocks
after the modified residues. Alignment on A170–171 for B11–12 gives
`[[2.7, 2.7], [2.7, 2.7]]` Å. Alignment on B11–12 for A170–171 gives
`[[2.6, 3.0], [2.9, 3.4]]` Å. The example publishes the CIF and full
confidence JSON. Chain-pair summary scores remain unstated for this
example.

The direct AlphaFold DB artifact links for AF-P52270-F1 v6 returned
HTTP 403 on Ixtlilton. The published Praxis link and the AF-P69905-F1
control cover the API and format. The exact TcTIM artifact check remains
pending. [Sabueso #164](https://git.uibcdf.org/MolI/sabueso/issues/164)

## Praxis receiving

Praxis used the AF-P69905-F1 v6 Tile from Sabueso `ce542281` in the public
`add_missing_residues` route with an explicitly supplied donor. With
position 25 held out, the pLDDT values across positions 23–27 ranged from
97.0 to 98.81. Both gap-to-anchor and anchor-to-gap blocks had a maximum
PAE of 1 Å. An 8 Å test limit accepted the donor and a 0.1 Å limit rejected
it with `local_pae_above_limit`. The accepted case preserved all 1,065
original receiver coordinates. Recorda retained the input hashes, local
positions and the quantities for each orientation.

The receiving suite passed 264 Praxis tests. It qualifies the supplied
AlphaFold DB donor path. The direct AlphaFold 3 donor route in Praxis
and the original chain-pair summary check in Sabueso remain pending.
[Praxis receiving report in Sabueso #164](https://git.uibcdf.org/MolI/sabueso/issues/164)
