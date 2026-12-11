"""Exact confidence reads on original residue and supplied atom/token axes."""

import json
from hashlib import sha256
from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.errors import ArgumentError, ConnectorError
from sabueso.resolver import EntityResolver
from sabueso.tools.db.alphafold import FixtureAlphaFoldClient
from sabueso.tools.db.uniprot import FixtureUniProtClient

DATA = Path("temp_data")


def artifact(path):
    return {"path": path, "sha256": sha256(path.read_bytes()).hexdigest()}


def test_native_alphafold_db_fragment_segment_and_flanks():
    pytest.importorskip("gemmi")
    path = DATA / "alphafold_archive/AF-Q8WZ42-F2-model_v6.cif.gz"
    tile = sab.get_prediction_confidence(
        {
            "provider": "AlphaFold DB",
            "model_id": "AF-Q8WZ42-F2",
            "version": 6,
            "accession": "Q8WZ42",
            "artifacts": {"coordinates": artifact(path)},
        }
    )
    tile = sab.Tile.from_dict(tile.to_dict())
    segment = tile.plddt("A", region=[[2, 3], 1, 4])
    assert segment["axis"] == "residue"
    assert [
        (r["position"], r["reference_position"], r["value"]) for r in segment["items"]
    ] == [
        (1, 201, 38.97),
        (2, 202, 36.69),
        (3, 203, 37.06),
        (4, 204, 40.22),
    ]
    assert tile.fields["global_confidence"]["value"] == {"mean_plddt": 54.59}
    assert tile.pae(path, ("A", "A")) == {"status": "not_stated", "value": None}
    assert tile.interface_confidence(("A", "A")) == {
        "status": "inapplicable",
        "value": None,
    }


def test_alphafold_db_pae_selects_on_model_positions(tmp_path):
    import pyunitwizard as puw

    pytest.importorskip("gemmi")
    native = DATA / "alphafold_archive/AF-Q8WZ42-F2-model_v6.cif.gz"
    # Synthetic asymmetric PAE for an actual 1,400-residue coordinate axis.
    path = tmp_path / "pae.json"
    zero = "[" + ",".join("0" for _ in range(1400)) + "]"
    rows = [zero] * 1400
    rows[0] = "[0,3," + ",".join("0" for _ in range(1398)) + "]"
    path.write_text('[{"predicted_aligned_error":[' + ",".join(rows) + "]}]")
    tile = sab.get_prediction_confidence(
        {
            "provider": "AlphaFold DB",
            "model_id": "AF-Q8WZ42-F2",
            "version": 6,
            "accession": "Q8WZ42",
            "artifacts": {"coordinates": artifact(native), "pae": artifact(path)},
        }
    )
    answer = tile.pae(path, ("A", "A"), aligned_region=[1], predicted_region=[2])
    assert answer["aligned_on"][0]["reference_position"] == 201
    assert answer["predicted_position"][0]["reference_position"] == 202
    assert puw.get_value(answer["value"], to_unit="angstrom").tolist() == [[3]]


def test_card_exposes_original_versioned_confidence_artifacts():
    card, _ = sab.resolve_protein_card(
        "P52270",
        EntityResolver(FixtureUniProtClient(DATA)),
        predicted_structures=True,
        alphafold_client=FixtureAlphaFoldClient(DATA),
    )
    (item,) = card.predicted_structures(include_confidence=True)["items"]
    link = item["confidence_tile"]
    assert (
        link["tile_id"] == "sabueso:tile/prediction_confidence/alphafold:AF-P52270-F1"
    )
    assert (
        link["version"] == 6
        and link["source_assertion_id"] in item["source_assertion_ids"]
    )
    assert link["pae"].endswith("AF-P52270-F1-predicted_aligned_error_v6.json")


@pytest.fixture
def complex_bundle(tmp_path):
    pytest.importorskip("gemmi")
    cif = tmp_path / "model.cif"
    cif.write_text("""data_example
_entry.id example
loop_
_struct_asym.id
_struct_asym.entity_id
A 1
B 2
loop_
_entity_poly.entity_id
_entity_poly.type
1 'polypeptide(L)'
2 'polypeptide(L)'
loop_
_entity_poly_seq.entity_id
_entity_poly_seq.num
_entity_poly_seq.mon_id
1 1 ALA
1 2 PRO
2 1 GLY
loop_
_atom_site.id
_atom_site.label_asym_id
_atom_site.label_seq_id
_atom_site.label_comp_id
_atom_site.B_iso_or_equiv
_atom_site.pdbx_PDB_model_num
_atom_site.Cartn_x
_atom_site.Cartn_y
_atom_site.Cartn_z
1 A 1 ALA 92.5 1 0 1 1
2 A 2 PRO 96.5 1 1 0 2
3 B 1 GLY 87.0 1 1 2 0
""")
    confidence = tmp_path / "confidence.json"
    confidence.write_text(
        json.dumps(
            {
                "sample": "seed-1_sample-0",
                "token_chain_ids": ["A", "A", "B"],
                "atom_chain_ids": ["A", "A", "B"],
                "atom_plddts": [92.5, 96.5, 87.0],
                "pae": [[0, 1, 2], [3, 0, 4], [5, 6, 0]],
            }
        )
    )
    summary = tmp_path / "summary.json"
    summary.write_text(
        json.dumps(
            {
                "sample": "seed-1_sample-0",
                "chain_ids": ["B", "A"],
                "ptm": 0.7,
                "iptm": 0.6,
                "chain_pair_iptm": [[0.8, 0.5], [0.55, 0.9]],
                "chain_pair_pae_min": [[0.2, 5], [2, 0.2]],
            }
        )
    )
    return {
        "provider": "AlphaFold 3",
        "model_id": "example",
        "sample": "seed-1_sample-0",
        "rank": 0,
        "artifacts": {
            "coordinates": artifact(cif),
            "confidence": artifact(confidence),
            "summary": artifact(summary),
        },
    }


def test_oriented_pae_blocks_and_pair_metrics_are_pin_bound(complex_bundle):
    import pyunitwizard as puw

    tile = sab.get_prediction_confidence(complex_bundle)
    pin = tile.pinned_ref()
    tile = sab.Tile.from_dict(tile.to_dict())
    assert tile.pinned_ref() == pin
    file = complex_bundle["artifacts"]["confidence"]["path"]
    assert tile.plddt("A", region=[2])["items"] == [
        {"chain_id": "A", "position": 2, "atom_id": "2", "value": 96.5}
    ]
    ab = tile.pae(file, ("A", "B"), aligned_region=[2])
    ba = tile.pae(file, ("B", "A"))
    assert puw.get_value(ab["value"], to_unit="angstrom").tolist() == [[4]]
    assert puw.get_value(ba["value"], to_unit="angstrom").tolist() == [[5, 6]]
    assert ab["aligned_on"][0]["position"] == 2
    assert ba["predicted_position"][1]["position"] == 2
    answer = tile.interface_confidence(("A", "B"))["value"]
    assert answer["chain_pair_iptm"] == 0.55
    assert puw.get_value(answer["chain_pair_pae_min"], to_unit="angstrom") == 2
    with pytest.raises(ArgumentError, match="operation_budget"):
        tile.pae(file, ("A", "B"), operation_budget=1)
    with pytest.raises(ConnectorError, match="SHA-256"):
        tile.pae(complex_bundle["artifacts"]["summary"]["path"], ("A", "B"))


@pytest.mark.parametrize("case", ["verified", "swapped", "summary_only"])
def test_legacy_af3_summary_axis_uses_the_pinned_full_pae(complex_bundle, case):
    import pyunitwizard as puw

    artifacts = complex_bundle["artifacts"]
    path = artifacts["summary"]["path"]
    summary = json.loads(path.read_text())
    summary.pop("chain_ids")
    summary["chain_pair_pae_min"] = [[0, 2.04], [4.96, 0]]
    if case == "swapped":
        summary["chain_pair_pae_min"] = [[0, 4.96], [2.04, 0]]
    if case == "summary_only":
        artifacts.pop("confidence")
    path.write_text(json.dumps(summary))
    artifacts["summary"] = artifact(path)
    if case == "swapped":
        with pytest.raises(ConnectorError, match="disagree on the chain-pair minima"):
            sab.get_prediction_confidence(complex_bundle)
        return
    tile = sab.Tile.from_dict(sab.get_prediction_confidence(complex_bundle).to_dict())
    ab = tile.interface_confidence(("A", "B"))
    if case == "summary_only":
        assert ab["status"] == "unavailable"
        assert tile.fields["global_confidence"]["value"] == {"ptm": 0.7, "iptm": 0.6}
        return
    ba = tile.interface_confidence(("B", "A"))
    assert ab["axis_basis"] == "af3_summary_token_chain_order@1"
    assert puw.get_value(ab["value"]["chain_pair_pae_min"], to_unit="angstrom") == 2.04
    assert puw.get_value(ba["value"]["chain_pair_pae_min"], to_unit="angstrom") == 4.96
    assert len(tile.fields["interface_confidence"]["source_assertion_ids"]) == 3


def test_af3_retains_matrix_offsets_for_modified_residues_and_ligands(complex_bundle):
    import pyunitwizard as puw

    artifacts = complex_bundle["artifacts"]
    model = artifacts["coordinates"]["path"]
    cif = model.read_text()
    cif = cif.replace("B 2\n", "B 2\nC 3\n", 1)
    cif = cif.replace("1 2 PRO\n", "1 1 TPO\n1 2 PRO\n").replace("1 1 ALA\n", "")
    cif = cif.replace(
        "1 A 1 ALA 92.5 1 0 1 1\n", "1 A 1 TPO 92.5 1 0 1 1\n4 A 1 TPO 92.5 1 1 1 1\n"
    )
    model.write_text(cif + "5 C . LIG 87.0 1 0 0 0\n")
    confidence = artifacts["confidence"]["path"]
    rows = json.loads(confidence.read_text())
    rows.update(
        atom_chain_ids=["A", "A", "A", "B", "C"],
        atom_plddts=[92.4, 92.6, 96.5, 87.0, 87.0],
        token_chain_ids=["A", "A", "A", "B", "C"],
        token_res_ids=[1, 1, 2, 1, 1],
        pae=[[10 * i + j for j in range(5)] for i in range(5)],
    )
    confidence.write_text(json.dumps(rows))
    complex_bundle["artifacts"] = {
        "coordinates": artifact(model),
        "confidence": artifact(confidence),
    }
    tile = sab.get_prediction_confidence(complex_bundle)
    ab = tile.pae(confidence, ("A", "B"))
    ba = tile.pae(confidence, ("B", "A"), predicted_region=[2])
    assert ab["status"] == "partial" and ab["unmapped_tokens"]["aligned_on"] == [0, 1]
    assert ba["status"] == "acquired"
    assert puw.get_value(ab["value"], to_unit="angstrom").tolist() == [[23]]
    assert puw.get_value(ba["value"], to_unit="angstrom").tolist() == [[32]]
    assert tile.pae(confidence, ("A", "C"))["status"] == "unavailable"


@pytest.mark.parametrize("change", ["sample", "plddt", "token_axis"])
def test_same_size_wrong_sample_or_axis_is_refused(complex_bundle, change):
    file = complex_bundle["artifacts"]["confidence"]["path"]
    record = json.loads(file.read_text())
    if change == "sample":
        record["sample"] = "seed-1_sample-1"
    elif change == "plddt":
        record["atom_plddts"][0] += 0.11
    else:
        record["token_chain_ids"] = ["B", "A", "A"]
    file.write_text(json.dumps(record))
    complex_bundle["artifacts"]["confidence"] = artifact(file)
    with pytest.raises(ConnectorError, match="disagree|different sample"):
        sab.get_prediction_confidence(complex_bundle)
