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
from sabueso.core.errors import (
    ArgumentError,
    ConnectorError,
    NotArchivedError,
    RecordNotFoundError,
)
from sabueso.tools.db import _http, alphafold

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
        assert metrics["value"]["pdockq2"] == (
            0.900461 if pair == ("A", "B") else 0.900588
        )
        assert set(metrics["value"]) == {"ipsae", "pdockq2", "lis"}
        assert metrics["global_metrics"] == {"iptm": 0.94}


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


@pytest.fixture
def candidate_and_bytes(bundle):
    client = alphafold.FixtureAlphaFoldClient(DATA)
    _, model = alphafold.get_prediction_candidates(
        "P48499", include_complexes=True, client=client
    )["models"]
    payloads = {
        model["artifacts"][role]: artifact["path"].read_bytes()
        for role, artifact in bundle["artifacts"].items()
    }
    return model, payloads


def test_temporary_prediction_bundle_replays_without_network(
    candidate_and_bytes, tmp_path, monkeypatch
):
    model, payloads = candidate_and_bytes
    archive = sab.RetrievalArchive(tmp_path / "afdb.sqlite")
    calls = []

    def open_transport(request, timeout, sleep):
        calls.append(request.full_url)
        return _http.Answer(payloads[request.full_url], 200, {}, "")

    monkeypatch.setattr(_http, "_open", open_transport)
    expected = {role: digest for role, (_, digest) in ORIGINALS.items()}
    with sab.attribution() as run, archive.recording():
        with alphafold.open_prediction_bundle(
            model, accession="P48499", expected_hashes=expected
        ) as opened:
            artifacts = opened["bundle"]["artifacts"]
            assert {role: ref["sha256"] for role, ref in artifacts.items()} == expected
            assert all(
                ref["path"].read_bytes() == payloads[ref["url"]]
                for ref in artifacts.values()
            )
            assert all(
                ref["path"].name == ref["url"].rsplit("/", 1)[1]
                for ref in artifacts.values()
            )
            tile = opened["confidence"]
            assert (
                tile.pae(artifacts["pae"]["path"], ("A", "B"))["status"] == "acquired"
            )
    assert calls == list(payloads)
    assert [record["operation"] for record in run.acquisitions] == [
        "prediction_artifact"
    ] * 3
    assert {archive.find("GET", url, None)["source"] for url in calls} == {
        "AlphaFold DB"
    }
    assert all(not ref["path"].exists() for ref in artifacts.values())

    def no_network(*args):
        pytest.fail("A pinned replay attempted a network request.")

    monkeypatch.setattr(_http, "_open", no_network)
    empty_archive = sab.RetrievalArchive(tmp_path / "empty.sqlite")
    with empty_archive.replaying(), pytest.raises(NotArchivedError):
        with alphafold.open_prediction_bundle(model, accession="P48499"):
            pytest.fail("An uncaptured artifact was exposed in replay.")
    with (
        archive.replaying(),
        alphafold.open_prediction_bundle(
            model, accession="P48499", expected_hashes=expected
        ) as replayed,
    ):
        assert replayed["confidence"].pinned_ref() == tile.pinned_ref()
        assert (
            replayed["bundle"]["artifacts"]["pae"]["path"] != artifacts["pae"]["path"]
        )


def test_bundle_verifies_fixed_version_hashes_and_injected_client(
    candidate_and_bytes,
):
    model, payloads = candidate_and_bytes
    calls = []

    class Client:
        def prediction_artifact(self, url, *, max_encoded_bytes):
            assert max_encoded_bytes == 32 * 1024**2
            calls.append(url)
            return payloads[url]

    client = Client()
    bad_model = {
        **model,
        "artifacts": {
            **model["artifacts"],
            "pae": model["artifacts"]["pae"].replace("_v1.json", "_v2.json"),
        },
    }
    with pytest.raises(ArgumentError, match="model and version"):
        with alphafold.open_prediction_bundle(
            bad_model, accession="P48499", client=client
        ):
            pytest.fail("An unbound artifact was exposed.")
    assert not calls
    with pytest.raises(ConnectorError, match="expected SHA-256"):
        with alphafold.open_prediction_bundle(
            model,
            accession="P48499",
            client=client,
            expected_hashes={"coordinates": "f" * 64},
        ):
            pytest.fail("An unverified artifact was exposed.")
    assert calls == [model["artifacts"]["coordinates"]]
    with alphafold.open_prediction_bundle(
        model, accession="P48499", client=client
    ) as opened:
        assert opened["confidence"].interface_confidence(("B", "A"))[
            "global_metrics"
        ] == {"iptm": 0.94}


def test_source_gzip_bundle_paths_load_and_replay_with_original_hashes(
    tmp_path, monkeypatch
):
    msm = pytest.importorskip("molsysmt")
    accession = "A0A3Q8IMM9"
    model_id = "AF-0000000073991892"
    discovery_url = f"{alphafold.ALPHAFOLD_API}/{accession}?include_complexes=true"
    bodies = {
        discovery_url: (DATA / "alphafold" / f"{accession}-complexes.json").read_bytes()
    }
    bodies.update(
        {
            f"https://alphafold.ebi.ac.uk/files/{path.name.removesuffix('.gz')}": path.read_bytes()
            for path in (DATA / "gzip").glob(f"{model_id}-*")
        }
    )
    expected = {
        "coordinates": "b8b7e7c93d4686e4cd0478f4dcbc8afcc5a3c858862cc98adc9be29c04e2095d",
        "pae": "06d6ce9bc9f2b382281ad774bdc715e4c9002e80d2eb0a103d46f738b6191719",
        "plddt": "ddc05929d959d06eb08d727b6282f398a1feb48112c011ebf349ee4326a2a718",
    }
    archive = sab.RetrievalArchive(tmp_path / "source-gzip.sqlite")

    def source(request, timeout, sleep):
        return _http.Answer(bodies[request.full_url], 200, {}, "")

    def open_and_read():
        reading = alphafold.get_prediction_candidates(accession, include_complexes=True)
        model = next(row for row in reading["models"] if row["model_id"] == model_id)
        with alphafold.open_prediction_bundle(
            model, accession=accession, expected_hashes=expected
        ) as opened:
            artifacts = opened["bundle"]["artifacts"]
            assert {
                role: ref["path"].suffixes[-2:] for role, ref in artifacts.items()
            } == {
                "coordinates": [".cif", ".gz"],
                "pae": [".json", ".gz"],
                "plddt": [".json", ".gz"],
            }
            for role, ref in artifacts.items():
                assert ref["url"] == model["artifacts"][role]
                assert ref["sha256"] == expected[role]
                assert ref["path"].read_bytes() == bodies[ref["url"]]
            system = msm.convert(
                str(artifacts["coordinates"]["path"]), to_form="molsysmt.MolSys"
            )
            assert msm.get(system, n_atoms=True) == 3824
            assert list(msm.get(system, element="chain", chain_id=True)) == ["A", "B"]
            return opened["confidence"].pinned_ref()

    monkeypatch.setattr(_http, "_open", source)
    with archive.recording():
        original_pin = open_and_read()

    def forbid_network(*args):
        pytest.fail("The AlphaFold DB gzip replay attempted a network request.")

    monkeypatch.setattr(_http, "_open", forbid_network)
    with archive.replaying():
        assert open_and_read() == original_pin
