"""BRENDA compound identity is conditional on the whole native structure set."""

import io
import json
import socket
from copy import deepcopy
from email.message import Message
from pathlib import Path
from unittest.mock import Mock
from urllib.parse import parse_qs, urlparse

import pytest

import sabueso as sab
from sabueso.core.errors import ArgumentError, ConnectorError
from sabueso.mappings.brenda import (
    COMPOUND_LIMIT,
    compound_query,
    map_compound_identity,
    supports_compound_identity,
)
from sabueso.tools.db import _http, brenda

NATIVE = Path("temp_data/brenda/compound__80996.json").read_bytes()
SHA = "e211623b7484b45016c0bd0362a88550b9de213cee9c753f32e361c3f9a67828"
KEY = "XBNHRNFODJOFRU-UHFFFAOYSA-N"
REF = "brenda.compound:80996"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def block(*args, **kwargs):
        pytest.fail("Unexpected network access")

    monkeypatch.setattr(socket.socket, "connect", block)


def read(payload, **metadata):
    client = Mock()
    client.compound.return_value = dict(record=payload, **metadata)
    return brenda.get_compound("80996", client=client)


def test_original_structure_and_checked_snapshot(tmp_path):
    path = tmp_path / "original.json"
    path.write_bytes(NATIVE)
    metadata = {
        "source": "BRENDA",
        "kind": "compound",
        "query": compound_query("80996"),
    }
    client = brenda.SnapshotBrendaClient(
        path, source_metadata=metadata, expected_sha256=SHA
    )
    source = brenda.get_compound("80996", client=client)
    assert source["snapshot_receipt"]["document_sha256"] == SHA
    assert source["version"] is None and source["truncated"] is False
    assert source["record"] == json.loads(NATIVE)
    mapping, key, reason = map_compound_identity(source)
    assert key == KEY and reason is None
    assert mapping["fields"]["identifiers.inchikey"] == KEY
    assert mapping["fields"]["identifiers.inchi"].startswith("InChI=1S/")
    fact = mapping["source_assertions"][-1]
    assert fact["source_metadata"]["structure_id"] == "127532"
    assert fact["source_metadata"]["rule"] == "brenda_compound_identity@1"
    assert fact["asserted_value"]["record"] == source["record"]
    assert supports_compound_identity(fact, REF, "inchikey:" + KEY)
    altered = deepcopy(fact)
    altered["source_metadata"]["structure_id"] = "1"
    assert not supports_compound_identity(altered, REF, "inchikey:" + KEY)
    assert not supports_compound_identity(
        fact, "brenda.compound:1690", "inchikey:" + KEY
    )
    with pytest.raises(ConnectorError):
        brenda.get_compound("1690", client=client)
    path.write_bytes(NATIVE + b" ")
    with pytest.raises(ConnectorError):
        brenda.get_compound("80996", client=client)


@pytest.mark.parametrize("bad", ["0", "01", "BTS", "80996> }", "../80996", 80996, None])
@pytest.mark.parametrize("skip", [False, True])
def test_only_an_exact_id_can_reach_a_client(bad, skip):
    client = Mock()
    with pytest.raises((ArgumentError, ConnectorError)):
        brenda.get_compound(bad, client=client, skip_digestion=skip)
    client.compound.assert_not_called()


@pytest.mark.parametrize(
    "field,bad",
    [
        ("source", "Other"),
        ("kind", "modulators"),
        ("truncated", True),
        ("version", "2026"),
        ("query", compound_query("1690")),
    ],
)
def test_wrong_envelope_cannot_be_resealed(field, bad):
    envelope = read(json.loads(NATIVE))
    envelope[field] = bad
    with pytest.raises(ConnectorError):
        map_compound_identity(envelope)
    with pytest.raises(ConnectorError):
        read(envelope["record"], **{field: bad})


@pytest.mark.parametrize(
    "field,bad",
    [
        (
            "compound",
            {"type": "uri", "value": "https://purl.dsmz.de/brenda/compound/1690"},
        ),
        (
            "structure",
            {"type": "uri", "value": "https://purl.dsmz.de/brenda/compound/80996"},
        ),
        ("key", {"type": "uri", "value": KEY}),
        ("inchi", None),
        ("alien", {}),
    ],
)
def test_mismatched_identity_or_malformed_binding_in_last_row(field, bad):
    payload = json.loads(NATIVE)
    rows = payload["results"]["bindings"]
    rows.append(dict(rows[0], **{field: bad}))
    with pytest.raises(ConnectorError):
        read(payload)


def test_unbound_and_inconsistent_descriptors_never_pick_the_first_key():
    payload = json.loads(NATIVE)
    row = payload["results"]["bindings"][0]
    nonstandard = dict(
        row, key={"type": "literal", "value": "InChIKey=" + KEY.replace("SA-", "NA-")}
    )
    for rows, expected in [
        ([], "not_found"),
        ([{"compound": row["compound"]}], "no_structure"),
        ([{k: v for k, v in row.items() if k != "key"}], "incomplete_descriptors"),
        ([nonstandard], "nonstandard_descriptors"),
        (
            [dict(row, inchi={"type": "literal", "value": "InChI=1/CH4/h1H4"})],
            "nonstandard_descriptors",
        ),
        ([row, nonstandard], "conflicting_descriptors"),
        (
            [row, dict(row, inchi={"type": "literal", "value": "InChI=1S/CH4/h1H4"})],
            "conflicting_descriptors",
        ),
        ([row] * (COMPOUND_LIMIT + 1), "truncated"),
    ]:
        payload["results"]["bindings"] = rows
        envelope = read(payload)
        assert map_compound_identity(envelope) == (None, None, expected)
        assert envelope["record"] == payload
    payload["results"]["bindings"] = [row] * COMPOUND_LIMIT
    assert map_compound_identity(read(payload))[1] == KEY
    payload["results"]["bindings"] += [row, row]
    with pytest.raises(ConnectorError):
        read(payload)
    payload["results"]["bindings"] = [
        {k: v for k, v in row.items() if k != "structure"}
    ]
    with pytest.raises(ConnectorError):
        read(payload)


def test_exact_query_recording_and_replay(monkeypatch, tmp_path):
    calls = []

    def wire(request, **kwargs):
        calls.append(request.full_url)
        response = io.BytesIO(NATIVE)
        response.status = 200
        response.headers = Message()
        return response

    monkeypatch.setattr(_http, "_urlopen", wire)
    archive = sab.RetrievalArchive(tmp_path / "compounds.sqlite")
    with archive.recording():
        first = brenda.get_compound("80996")
    with archive.replaying():
        replay = brenda.get_compound("80996")
    assert len(calls) == 1
    assert parse_qs(urlparse(calls[0]).query) == {
        "query": [compound_query("80996")["sparql"]],
        "format": ["json"],
    }
    assert first["download_sha256"] == replay["download_sha256"] == SHA
    assert map_compound_identity(first) == map_compound_identity(replay)
    (trace,) = replay["acquisition_trace"]["records"]
    assert trace["operation"] == "compound" and trace["count"] == 1
    assert trace["network_attempts"] == 0
    assert trace["query"] == {"compound_id": "80996"}
    damaged = deepcopy(first["record"])
    damaged["results"]["bindings"][0]["key"]["value"] = "InChIKey=" + KEY[:-1] + "M"
    native = map_compound_identity(first)[0]["source_assertions"][-1]
    native["asserted_value"]["record"] = damaged
    assert not supports_compound_identity(native, REF, "inchikey:" + KEY)
