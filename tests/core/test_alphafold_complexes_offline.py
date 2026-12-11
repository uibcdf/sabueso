"""Receive the original AlphaFold DB P48499 prediction and confidence artifacts."""

import gzip
import hashlib
import json
from io import BytesIO
from pathlib import Path

import numpy as np
import pytest
import pyunitwizard as puw

import sabueso as sab
from sabueso.core.errors import ConnectorError, RecordNotFoundError
from sabueso.tools.db import alphafold

DATA = Path("temp_data/alphafold_complex")
MODEL = "AF-0000000066251434"
ORIGINALS = {
    "coordinates": (
        f"{MODEL}-v1.cif.gz",
        "c127c8dc2e86f8e78faf5c32bb537a9859a8cef77ea0b16a5a6c57924fbca521",
    ),
    "pae": (
        f"{MODEL}-v1.pae.json.gz",
        "f52ed20b738ea6e4e57fdde117f0a3c7adead89223e12efb76987c1e4fb8dd87",
    ),
    "plddt": (
        f"{MODEL}-v1.plddt.json",
        "db9b92010347932894dd7ef204bf712643abe759edeb4091cc0a0a04d2e1b9ac",
    ),
}


def test_native_complex_scope_groups_model_and_keeps_chain_statements():
    client = alphafold.FixtureAlphaFoldClient(DATA)
    monomer_only = alphafold.get_prediction_candidates("P48499", client=client)
    assert monomer_only["complexes_status"] == "not_requested"
    with sab.attribution() as run:
        expanded = alphafold.get_prediction_candidates(
            "P48499", include_complexes=True, client=client
        )
    assert (
        run.acquisitions[0]["structural_context"]["access_scope"]["include_complexes"]
        is True
    )
    assert expanded["complexes_status"] == "acquired"
    monomer, dimer = expanded["models"]
    assert monomer["model_id"] == "AF-P48499-F1"
    assert monomer == {
        **monomer_only["models"][0],
        "source_assertions": monomer["source_assertions"],
    }
    assert (dimer["model_id"], dimer["version"], dimer["is_complex"]) == (
        MODEL,
        1,
        True,
    )
    assert dimer["chain_occurrences_status"] == "acquired"
    assert [
        (
            row["chain_id"],
            row["accession"],
            row["reference_start"],
            row["reference_end"],
        )
        for row in dimer["chain_occurrences"]
    ] == [(chain, "P48499", 1, 251) for chain in "AB"]
    assert dimer["composition"] == [
        {
            "identifier_type": "uniprotAccession",
            "identifier": "P48499",
            "stoichiometry": 2,
        }
    ]
    source = json.loads((DATA / "alphafold/P48499-complexes.json").read_bytes())
    assert [row["asserted_value"] for row in dimer["source_assertions"]] == source[1:]
    assert source[1]["cifUrl"] == dimer["artifacts"]["coordinates"]
    assert source[1]["paeDocUrl"] == dimer["artifacts"]["pae"]
    assert source[1]["plddtDocUrl"] == dimer["artifacts"]["plddt"]


def test_expanded_request_distinguishes_empty_scope_and_lookup_failure(monkeypatch):
    calls = []

    def empty(url, **kwargs):
        calls.append(url)
        return BytesIO(b"[]")

    monkeypatch.setattr(alphafold, "urlopen", empty)
    result = alphafold.get_prediction_candidates("P48499", include_complexes=True)
    assert calls == [f"{alphafold.ALPHAFOLD_API}/P48499?include_complexes=true"]
    assert result["complexes_status"] == "absent" and result["models"] == []
    with pytest.raises(RecordNotFoundError):
        alphafold.get_prediction_candidates("P48499")
    with pytest.raises(ConnectorError):
        alphafold.get_prediction_candidates(
            "P48499",
            include_complexes=True,
            client=alphafold.FixtureAlphaFoldClient(DATA, failing={"P48499"}),
        )


def test_chain_inventory_preserves_partial_coverage_and_conflicts(tmp_path):
    read = json.loads((DATA / "alphafold/P48499-complexes.json").read_bytes())
    path = tmp_path / "alphafold/P48499-complexes.json"
    path.parent.mkdir()
    client = alphafold.FixtureAlphaFoldClient(tmp_path)
    original = read[1]
    competing = {**read[2], "chainId": original["chainId"]}
    for rows, status in (
        ([original], "partial"),
        ([original, competing], "conflicting"),
    ):
        path.write_text(json.dumps(rows), encoding="utf-8")
        (model,) = alphafold.get_prediction_candidates(
            "P48499", client=client, include_complexes=True
        )["models"]
        assert model["chain_occurrences_status"] == status
        assert model["composition"][0]["stoichiometry"] == 2
        assert [a["asserted_value"] for a in model["source_assertions"]] == rows


@pytest.fixture
def bundle(tmp_path):
    artifacts = {}
    for role, (filename, digest) in ORIGINALS.items():
        archived = DATA / filename
        raw = (
            gzip.decompress(archived.read_bytes())
            if archived.suffix == ".gz"
            else archived.read_bytes()
        )
        assert hashlib.sha256(raw).hexdigest() == digest
        path = tmp_path / filename.removesuffix(".gz")
        path.write_bytes(raw)
        artifacts[role] = {"path": path, "sha256": digest}
    return {
        "provider": "AlphaFold DB",
        "accession": "P48499",
        "model_id": MODEL,
        "version": 1,
        "artifacts": artifacts,
    }


def test_native_complex_confidence_reopens_with_oriented_axes_and_metrics(
    bundle, tmp_path
):
    original = sab.get_prediction_confidence(bundle)
    store = sab.KnowledgeStore(tmp_path / "lm.sqlite")
    tile = store.load_tile(store.save_tile(original))
    assert tile.pinned_ref() == original.pinned_ref()
    assert tile.get(global_confidence=True) == {"mean_plddt": 96.93, "iptm": 0.94}
    assert tile.get(global_confidence=True, output="source")
    assert [len(tile.plddt(chain)["items"]) for chain in "AB"] == [251, 251]

    path = bundle["artifacts"]["pae"]["path"]
    matrix = np.array(json.loads(path.read_bytes())[0]["predicted_aligned_error"])
    assert matrix.shape == (502, 502)
    for pair, rows, cols, ipsae in (
        (("A", "B"), slice(0, 251), slice(251, 502), 0.903031),
        (("B", "A"), slice(251, 502), slice(0, 251), 0.902318),
    ):
        block = tile.pae(path, pair)
        assert block["status"] == "acquired"
        assert block["source"]["sha256"] == ORIGINALS["pae"][1]
        assert block["orientation"] == ["aligned_on", "predicted_position"]
        for key, chain in zip(block["orientation"], pair, strict=True):
            assert [r["reference_position"] for r in block[key]] == list(range(1, 252))
            assert {r["chain_id"] for r in block[key]} == {chain}
            assert {r["reference_accession"] for r in block[key]} == {"P48499"}
        np.testing.assert_array_equal(
            puw.get_value(block["value"], to_unit="angstrom"), matrix[rows, cols]
        )
        metrics = tile.interface_confidence(pair)
        assert metrics["status"] == "acquired"
        assert metrics["value"]["ipsae"] == ipsae
        assert set(metrics["value"]) == {"ipsae", "pdockq2", "lis"}


@pytest.mark.parametrize("role", ["pae", "plddt"])
def test_native_complex_refuses_relabelled_confidence_axes(bundle, role):
    ref = bundle["artifacts"][role]
    record = json.loads(ref["path"].read_bytes())
    payload = record[0] if role == "pae" else record
    payload["chains"].reverse()
    raw = json.dumps(record).encode()
    ref["path"].write_bytes(raw)
    ref["sha256"] = hashlib.sha256(raw).hexdigest()
    with pytest.raises(ConnectorError, match="chain axes disagree"):
        sab.get_prediction_confidence(bundle)
