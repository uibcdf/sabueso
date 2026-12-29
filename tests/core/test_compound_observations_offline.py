"""Synthetic PUG-View and ChEMBL replies for compound-centred source access."""

import io
import json
import socket
from datetime import timedelta
from email.message import Message
from urllib.parse import parse_qs, urlsplit

import ackredit
import pytest
import pyunitwizard as puw

import sabueso as sab
from sabueso.core.errors import ArgumentError, ConnectorError, RecordNotFoundError
from sabueso.tools.db import _http, chembl, pubchem


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("Unexpected network access")

    monkeypatch.setattr(socket.socket, "connect", deny)
    with ackredit.session("Compound source controls"):
        yield


def save(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def pug_record():
    values = [
        {"Number": [2.17], "Unit": "g/100mL"},
        {"StringWithMarkup": [{"String": "1 mg/L at pH 7"}]},
        {"Number": [1, 3], "Unit": "mg/L"},
        {"Number": [-4.41]},
        {"Number": [0.1], "Unit": "M", "Qualifier": "<"},
    ]
    return {
        "Record": {
            "RecordType": "CID",
            "RecordNumber": 99,
            "Section": [
                {"TOCHeading": "Other", "Information": [{"Value": values[0]}]},
                {
                    "TOCHeading": "Experimental Properties",
                    "Section": [
                        {
                            "TOCHeading": "Solubility",
                            "Information": [
                                {"ReferenceNumber": n, "Value": value}
                                for n, value in enumerate(values, 1)
                            ]
                            + [{}],
                        },
                    ],
                },
            ],
            "Reference": [{"ReferenceNumber": 1, "SourceName": "Synthetic"}],
        }
    }


def test_pug_uses_record_paths_and_explicit_values_only(tmp_path):
    raw = pug_record()
    save(tmp_path / "pubchem/experimental_properties/99.json", raw)
    client = pubchem.FixturePubChemClient(tmp_path)
    result = pubchem.get_experimental_properties("0099", client=client)
    assert result["query"]["cid"] == "99"
    assert result["record"] == raw["Record"]
    first, *rest = result["observations"]
    assert len(rest) == 5
    assert first["reference_status"] == "linked"
    assert (
        first["assertion"]["asserted_value"]["reference"]["SourceName"] == "Synthetic"
    )
    assert first["assertion"]["source_metadata"]["record_path"] == [
        "Section",
        1,
        "Section",
        0,
        "Information",
        0,
    ]
    assert puw.get_value(first["quantity"], to_unit="gram/liter") == pytest.approx(21.7)
    assert rest[0]["reference_status"] == "unresolved"
    assert rest[-1]["reference_status"] == "not_stated"
    assert all(x["quantity"] is None for x in rest)
    assert (
        result["acquisition_trace"]["records"][0]["operation"]
        == "experimental_properties"
    )
    with pytest.raises(RecordNotFoundError):
        pubchem.get_experimental_properties(98, client=client)
    with pytest.raises(ArgumentError):
        pubchem.get_experimental_properties(True, client=client, skip_digestion=True)


@pytest.mark.parametrize("bad", ["identity", "repeated", "missing", "shape"])
def test_pug_rejects_wrong_record_or_scope(tmp_path, bad):
    raw = pug_record()
    record = raw["Record"]
    if bad == "identity":
        record["RecordNumber"] = 100
    elif bad == "repeated":
        record["Reference"] *= 2
    elif bad == "missing":
        del record["Section"][1]
    else:
        record["Section"] = "bad"
    save(tmp_path / "pubchem/experimental_properties/99.json", raw)
    with pytest.raises(ConnectorError):
        pubchem.get_experimental_properties(
            99, client=pubchem.FixturePubChemClient(tmp_path)
        )


def activity(i):
    return {
        "activity_id": i,
        "molecule_chembl_id": "CHEMBL99",
        "parent_molecule_chembl_id": "CHEMBL7",
        "target_chembl_id": f"CHEMBL{30 + i}",
        "assay_chembl_id": "CHEMBL12",
        "document_chembl_id": "CHEMBL22",
        "type": "Papp",
        "units": "cm/s",
        "value": "0.0002",
        "relation": "<" if i == 1 else "=",
        "standard_type": "Papp",
        "standard_relation": "=",
        "standard_value": "2",
        "standard_units": "unrecognized",
        "activity_properties": [{"type": "pH"}],
    }


def saved_result():
    return {
        "query": {"molecule_chembl_id": "CHEMBL99", "limit": 2},
        "activities": [activity(1), activity(2)],
        "total_count": 3,
        "truncated": True,
        "assays": {"CHEMBL12": {"assay_chembl_id": "CHEMBL12"}},
        "documents": {},
        "pages": [{"offset": 0, "total_count": 3, "next": "page2"}],
        "version": "test",
    }


def test_exact_tested_form_and_missing_context(tmp_path):
    raw = saved_result()
    save(tmp_path / "chembl/molecule_activities/CHEMBL99.json", raw)
    client = chembl.FixtureChEMBLClient(tmp_path)
    result = chembl.get_molecule_activities("CHEMBL99", limit=2, client=client)
    assert result["truncated"] and result["record"]["total_count"] == 3
    assert result["missing_context"] == {"assays": [], "documents": ["CHEMBL22"]}
    a, b = result["observations"]
    assert a["assertion"]["asserted_value"] == activity(1)
    assert (a["target_id"], b["target_id"]) == ("CHEMBL31", "CHEMBL32")
    assert a["quantity"] is None and a["limit"] is not None
    assert puw.get_value(b["quantity"], to_unit="centimeter/second") == pytest.approx(
        0.0002
    )
    assert b["limit"] is None and b["standard_quantity"] is None
    with pytest.raises(ConnectorError):
        chembl.get_molecule_activities("CHEMBL99", limit=1, client=client)
    with pytest.raises(ArgumentError):
        chembl.get_molecule_activities(
            "CHEMBL99/other", limit=1, client=client, skip_digestion=True
        )


@pytest.mark.parametrize(
    "bad", ["identity", "duplicate", "order", "offset", "cut", "context", "reference"]
)
def test_bad_compound_query_fails_closed(tmp_path, bad):
    raw = saved_result()
    if bad == "identity":
        raw["activities"][0]["molecule_chembl_id"] = "CHEMBL7"
    elif bad == "duplicate":
        raw["activities"][1]["activity_id"] = 1
    elif bad == "order":
        raw["activities"].reverse()
    elif bad == "offset":
        raw["pages"][0]["offset"] = 1
    elif bad == "cut":
        raw["truncated"] = False
    elif bad == "reference":
        raw["activities"][0]["document_chembl_id"] = [22]
    else:
        raw["documents"]["CHEMBL15"] = {"document_chembl_id": "CHEMBL15"}
    save(tmp_path / "chembl/molecule_activities/CHEMBL99.json", raw)
    with pytest.raises(ConnectorError):
        chembl.get_molecule_activities(
            "CHEMBL99", limit=2, client=chembl.FixtureChEMBLClient(tmp_path)
        )


class Response(io.BytesIO):
    status = 200

    def __init__(self, payload):
        super().__init__(json.dumps(payload).encode())
        self.headers = Message()


@pytest.mark.parametrize("returned", ["CHEMBL99", "CHEMBL7"])
def test_empty_page_checks_the_exact_compound(monkeypatch, returned):
    def get(path, params, timeout):
        return {
            "activity.json": {
                "activities": [],
                "page_meta": {"offset": 0, "total_count": 0, "next": None},
            },
            "molecule/CHEMBL99.json": {"molecule_chembl_id": returned},
            "status.json": {"chembl_db_version": "TEST"},
        }[path]

    monkeypatch.setattr(chembl, "_chembl_get", get)
    if returned == "CHEMBL99":
        answer = chembl.get_molecule_activities("CHEMBL99")
        assert answer["observations"] == [] and not answer["truncated"]
    else:
        with pytest.raises(ConnectorError):
            chembl.get_molecule_activities("CHEMBL99")


def test_source_queries_replay_original_pages(tmp_path, monkeypatch):
    offsets = []

    def serve(request, timeout):
        url = urlsplit(request.full_url)
        query = parse_qs(url.query)
        if "/pug_view/" in url.path:
            assert query == {"heading": ["Experimental Properties"]}
            return Response(pug_record())
        if url.path.endswith("activity.json"):
            offset = int(query["offset"][0])
            offsets.append(offset)
            assert query["molecule_chembl_id"] == ["CHEMBL99"]
            assert query["order_by"] == ["activity_id"]
            return Response(
                {
                    "activities": [activity(offset + 1)],
                    "page_meta": {
                        "offset": offset,
                        "total_count": 2,
                        "next": None if offset else "next",
                    },
                }
            )
        return Response(
            {
                "status.json": {"chembl_db_version": "TEST"},
                "assay.json": {"assays": [{"assay_chembl_id": "CHEMBL12"}]},
                "document.json": {"documents": [{"document_chembl_id": "CHEMBL22"}]},
            }[url.path.rsplit("/", 1)[-1]]
        )

    monkeypatch.setattr(chembl, "PAGE_SIZE", 1)
    monkeypatch.setattr(_http, "_urlopen", serve)
    monkeypatch.setattr(_http.time, "sleep", lambda _: None)
    archive = sab.RetrievalArchive(tmp_path / "replay.db")

    def read():
        ch = chembl.get_molecule_activities("CHEMBL99", limit=2)
        pc = pubchem.get_experimental_properties(99)
        assert not ch["truncated"] and not ch["missing_context"]["documents"]
        assert len(ch["acquisition_trace"]["records"][0]["completed_pages"]) == 2
        return [(r["record"], r["observations"]) for r in (ch, pc)]

    with archive.reusing(timedelta(hours=1)):
        original = read()
    with archive.replaying():
        assert read() == original
    assert offsets == [0, 1]
