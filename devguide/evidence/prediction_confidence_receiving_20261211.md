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

## TcTIM on AlphaFold DB

The first request to the individual AlphaFold DB file URLs returned
HTTP 403 on Ixtlilton. EMBL-EBI Dbfetch served both formats for the same
model ID. The prediction API records version 6 and model date 2025-08-01.
The ModelCIF names the same model and date. Its 251-residue sequence
matches the prediction API record exactly. The deposited artifacts in
`validation/prediction-confidence-164-20261211` are unchanged.

| Input | Source | SHA-256 |
| --- | --- | --- |
| AF-P52270-F1 ModelCIF | [EMBL-EBI Dbfetch](https://www.ebi.ac.uk/Tools/dbfetch/dbfetch/afdb/AF-P52270-F1/mmcif) | `5f33a9bc769eed6f07d4e775431d714137fbc7f5a0d1bfcf1609c79683d66c41` |
| AF-P52270-F1 PAE | [EMBL-EBI Dbfetch](https://www.ebi.ac.uk/Tools/dbfetch/dbfetch/afdb/AF-P52270-F1/json) | `ac8e81cf534efe8a4baa8377d4577779daabf01bcb50b3a77b3ab912876874e8` |
| AF-P52270-F1 prediction entry | [AlphaFold DB API](https://alphafold.ebi.ac.uk/api/prediction/P52270) | `f4a42682a479b14597601351fa5cec6402ee8287c7edb86f30f1100deb193917` |

AlphaFold DB data are distributed under CC BY 4.0. Credit Google DeepMind
and EMBL-EBI. [AlphaFold DB terms](https://alphafold.ebi.ac.uk/download)

The local pLDDT values at model and UniProt positions 23–27 are
98.81, 98.75, 98.81, 98.88 and 98.88. The ModelCIF reports a global
pLDDT of 97.32 and the prediction API reports 97.31. The Tile retains
the score from its own ModelCIF. The PAE cells between position 25
and the flanks 23, 24, 26 and 27 are all 1 Å in both orientations.
The monomer reports interface confidence as inapplicable.

## Original chain-pair summary

The AlphaFold 3 workshop published the complete DRAM2 example for
Q9CR48/C0HKE1. The test read the original `seed-14117_sample-0` output
for native model ID `q9cr48_with_c0hke1` from the pinned workshop revision.

| Artifact | Source | SHA-256 |
| --- | --- | --- |
| ModelCIF | [Workshop model](https://github.com/elenikaloudi/AF3_workshop/blob/07dd8069a11fc76b52a57196983602cb1356cb4a/output_dram2_test/C0HKE1_with_Q9CR48/q9cr48_with_c0hke1/seed-14117_sample-0/model.cif) | `b6b45884334bbb24b55536a953bebf2a54d0b8f7f5651540574a0d3c6a03caee` |
| Full confidence | [Workshop PAE](https://github.com/elenikaloudi/AF3_workshop/blob/07dd8069a11fc76b52a57196983602cb1356cb4a/output_dram2_test/C0HKE1_with_Q9CR48/q9cr48_with_c0hke1/seed-14117_sample-0/confidences.json) | `a7a4987135324eb7ef5acfb1957e335fc5adcfa543e3762323ba26b642940506` |
| Summary | [Workshop summary](https://github.com/elenikaloudi/AF3_workshop/blob/07dd8069a11fc76b52a57196983602cb1356cb4a/output_dram2_test/C0HKE1_with_Q9CR48/q9cr48_with_c0hke1/seed-14117_sample-0/summary_confidences.json) | `3989c5aca1aec240c5b17ca90cbd96ef0e6db204a325a392defc43a423526c59` |

The summary omits `chain_ids`. The documented AF3 exporter order follows
the first appearance of each chain on the full confidence token axis.
Sabueso checks the coordinate chains and original atom scores first.
For a summary with no explicit axis, it verifies every cell of the
reported chain-pair minimum PAE against the full matrix, with allowance
for the 0.1 Å and 0.01 Å export precision. A swapped summary fails this
check. A summary supplied without an axis or matching full confidence
can still yield global scores.
[AlphaFold 3 summary exporter](https://github.com/google-deepmind/alphafold3/blob/main/src/alphafold3/model/confidence_types.py)

The Tile returns pTM 0.55 and global ipTM 0.08. It preserves pair ipTM
0.08 in both directions and the separately reported PAE minima of
23.89 Å (A→B) and 24.56 Å (B→A). Reopening the Tile from its stored capture
reproduces the original values and cites the coordinate, full confidence
and summary artifacts.

## Praxis receiving

Praxis used the AF-P69905-F1 v6 Tile from Sabueso `ce542281` in the public
`add_missing_residues` route with an explicitly supplied donor. With
position 25 held out, the pLDDT values across positions 23–27 ranged from
97.0 to 98.81. Both gap-to-anchor and anchor-to-gap blocks had a maximum
PAE of 1 Å. An 8 Å test limit accepted the donor and a 0.1 Å limit rejected
it with `local_pae_above_limit`. The accepted case preserved all 1,065
original receiver coordinates. Recorda retained the input hashes, local
positions and the quantities for each orientation.

The supplied AlphaFold DB donor path passed 264 Praxis tests.

Praxis also passed the direct AlphaFold 3 donor test on the public
AURKA–TPX2 sample. With TPX2 Asp11 held out, it transferred eight heavy
atoms using the original ModelCIF and full confidence JSON. The minimum
atom pLDDT was 91.76 and the two oriented maxima were 1.1 Å and 1.0 Å.
The 8 Å limit accepted and the 0.1 Å limit rejected the donor. Reopening
the accepted H5MSM preserved the 89 original coordinates and matched the
confidence evidence in Recorda. The test used the public MolSysMT reader
fix at `2bbad62257bd58123d620cdd3f9fd18d45f83854`.
The source checkpoint is `e37c4f4b4afa7132f6e634c2d08c750ae42114ed` on the
Praxis branch `checkpoint-af3-residue-donor`. The tests read the pinned
original AURKA–TPX2 files and use Sabueso `2914b5cb` and Recorda `90017534`.
An independent shallow checkout of the Praxis commit passed all six
targeted donor and confidence tests with those providers.
[Praxis checkpoint](https://git.uibcdf.org/MolI/praxis/commit/e37c4f4b4afa7132f6e634c2d08c750ae42114ed) ·
[Praxis receiving report in Sabueso #164](https://git.uibcdf.org/MolI/sabueso/issues/164)
