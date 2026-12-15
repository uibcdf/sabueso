"""Public offline controls for explicitly requested EPPIC sequence clusters."""

import json
from http.client import IncompleteRead

import pytest

from sabueso import RetrievalArchive
from sabueso.core.errors import ConnectorError
from sabueso.mappings.eppic import map_sequences
from sabueso.tools.db import _http, eppic, pdbe_pisa


def test_sequences_are_an_explicit_single_get_and_replay(tmp_path, monkeypatch):
    native = [
        {
            "pdbCode": "1tcd",
            "repChain": "A",
            "memberChains": "A,B",
            "protein": True,
            "hasUniProtRef": False,
            "refUniProtId": None,
            "residueInfos": None,
            "homologs": [],
        }
    ]
    raw = json.dumps(native).encode()
    urls = []

    def download(request, timeout):
        urls.append(request.full_url)
        return _http.Answer(raw, 200, {}, "")

    monkeypatch.setattr(_http, "_urlopen", download)
    archive = RetrievalArchive(tmp_path / "archive.sqlite")
    with archive.recording():
        captured = eppic.get_sequences("1TCD")
    with archive.replaying():
        replay = eppic.get_sequences("1tcd")
    assert urls == [eppic.URL + "sequences/1tcd"]
    assert captured["record"] == replay["record"] == native
    assert replay["acquisition_trace"]["records"][0]["network_attempts"] == 0
    assert map_sequences(replay) == map_sequences(captured)
    (claim,) = map_sequences(captured)
    assert (
        claim["subject_ref"] == "pdb:1TCD"
        and claim["asserted_value"]["residueInfos"] is None
    )
    assert claim["source_metadata"]["response_hash"] == captured["response_hash"]
    directory = tmp_path / "eppic"
    directory.mkdir()
    (directory / "sequences__1tcd.json").write_bytes(raw)
    supplied = eppic.get_sequences("1TCD", client=eppic.FixtureEPPICClient(tmp_path))
    assert supplied["response_hash"] == captured["response_hash"]
    assert supplied["snapshot_receipt"]["document_sha256"]
    supplied["record"][0]["homologs"].append({})
    with pytest.raises(ConnectorError, match="hash"):
        map_sequences(supplied)


@pytest.mark.parametrize("payload", [{}, [None], [{"pdbCode": "1hti"}]])
def test_malformed_cluster_is_not_an_empty_table(payload):
    class Client:
        def component(self, identifier, component):
            return {"record": payload}

    with pytest.raises(ConnectorError):
        eppic.get_sequences("1tcd", client=Client())


@pytest.mark.parametrize("source", ["summary", "detail", "sequences", "residues"])
def test_short_http_body_is_a_source_failure_without_archived_payload(
    tmp_path, monkeypatch, source
):
    class Short(_http.Answer):
        length = 52181

    monkeypatch.setattr(
        _http, "_urlopen", lambda request, timeout: Short(b"{}", 200, {}, "")
    )
    archive = RetrievalArchive(tmp_path / "short.sqlite")
    with archive.recording(), pytest.raises(ConnectorError) as caught:
        if source == "sequences":
            eppic.get_sequences("1TCD")
        elif source == "residues":
            eppic.OnlineEPPICClient().interface_residues("1tcd", 1)
        elif source == "summary":
            pdbe_pisa.get_assembly("1TCD", "1")
        else:
            pdbe_pisa.get_interface("1TCD", "1", 1)
    assert isinstance(caught.value.__cause__, IncompleteRead)
    assert archive.stats()["records"] == 0
