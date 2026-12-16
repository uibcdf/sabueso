"""Explicit Europe PMC abstract acquisition from synthetic responses."""

import io
import json
import socket
from email.message import Message
from urllib.parse import parse_qs, urlparse

import ackredit
import pytest

import sabueso as sab
from sabueso.core.article_metadata import fixture_name
from sabueso.core.errors import ArgumentError, ConnectorError
from sabueso.core.snapshot import canonical_json, digest
from sabueso.tools.db import _http, europepmc

REF = "pubmed:123"
TEXT = "  α. <p>Synthetic publication text.</p>\n"
NATIVE = dict(
    id="123",
    source="MED",
    pmid="123",
    doi="10.1234/synthetic",
    pmcid="PMC234",
    title="A synthetic article",
    isOpenAccess="Y",
    abstractText=TEXT,
)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("Unexpected network connection")

    monkeypatch.setattr(socket.socket, "connect", deny)
    with ackredit.session("abstract acquisition"):
        yield


def fixture(root, articles, *, identifier=REF, total=None):
    path = root / "europepmc" / "abstracts" / fixture_name(identifier)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            dict(
                version="6.9",
                hitCount=len(articles) if total is None else total,
                resultList={"result": articles},
            )
        ),
        encoding="utf-8",
    )
    return europepmc.FixtureEuropePMCClient(root)


@pytest.mark.parametrize("ref", [REF, "pmc:PMC234", "doi:10.1234/SYNTHETIC"])
def test_native_text_separate_from_credit_and_claims(tmp_path, ref):
    client = fixture(tmp_path, [NATIVE], identifier=ref)
    with sab.attribution() as run:
        result = europepmc.get_abstract(ref, client=client)
    (event,) = run.acquisitions
    assert not run.literature
    assert result["acquisition_trace"]["records"] == [event]
    assert result["record"]["articles"] == [NATIVE]
    assert result["query"] == {"identifier": ref}
    assert result["kind"] == event["operation"] == "abstract"
    assert event["count"] == 1 and event["outcome"] == "received"
    assert event["article_context"]["projection_sha256"] == digest(
        canonical_json(result["record"])
    )
    assert event["entries"][0]["abstract_identity"] == {
        "state": "available",
        "sha256": digest(TEXT),
        "characters": len(TEXT),
    }
    assert "license" not in result["record"]["articles"][0]
    assert (
        "source_assertions" not in result
        and "Synthetic publication text" not in str(event)
    )
    assert "abstractText" not in event["entries"][0]["article"]
    assert event["provider"]["status"] == "available"
    assert any(r.get("doi") == NATIVE["doi"] for r in event["bibliography"])


@pytest.mark.parametrize(
    ("fields", "state"),
    [
        ({}, "abstract_omitted"),
        ({"abstractText": None}, "abstract_null"),
        ({"abstractText": ""}, "abstract_empty"),
        ({"abstractText": "  "}, "abstract_empty"),
    ],
)
def test_native_text_state_and_declared_licence(tmp_path, fields, state):
    article = dict(NATIVE, license="declared as supplied")
    del article["abstractText"]
    article.update(fields)
    result = europepmc.get_abstract(REF, client=fixture(tmp_path, [article]))
    assert result["record"]["articles"] == [article]
    (event,) = result["acquisition_trace"]["records"]
    identity = event["entries"][0]["abstract_identity"]
    assert identity["state"] == state
    assert ("sha256" in identity) == isinstance(fields.get("abstractText"), str)


@pytest.mark.parametrize(
    ("rows", "total", "outcome"),
    [
        ([NATIVE], 2, "partial"),
        ([NATIVE, dict(NATIVE, abstractText="Other")], 2, "received"),
        ([], 0, "empty"),
    ],
)
def test_all_matches_no_automatic_selection(tmp_path, rows, total, outcome):
    result = europepmc.get_abstract(REF, client=fixture(tmp_path, rows, total=total))
    assert result["record"]["articles"] == rows
    assert result["record"]["total_count"] == total
    assert result["truncated"] is (total > len(rows))
    assert result["acquisition_trace"]["records"][0]["outcome"] == outcome


@pytest.mark.parametrize(
    "changes",
    [
        {"abstractText": [1]},
        {"pmid": "992"},
        {"id": "992"},
        {"pmid": "992", "id": "992"},
        {"source": "PMC", "id": "PMC235"},
    ],
)
def test_corrupt_or_contradictory_native_record_is_a_failed_read(tmp_path, changes):
    with pytest.raises(ConnectorError) as caught:
        europepmc.get_abstract(REF, client=fixture(tmp_path, [dict(NATIVE, **changes)]))
    (event,) = caught.value.acquisition_trace["records"]
    assert event["outcome"] == "failed" and event["error"]["type"] == "ConnectorError"
    assert event["count"] == 0 and event["entries"][0]["outcome"] == "unobserved"
    assert "Synthetic publication text" not in str(event)


def test_missing_abstract_fixture_cannot_fall_back_to_metadata(tmp_path):
    folder = tmp_path / "europepmc" / "articles"
    folder.mkdir(parents=True)
    (folder / fixture_name(REF)).write_text("{}", encoding="utf-8")
    client = europepmc.FixtureEuropePMCClient(tmp_path)
    with pytest.raises(ConnectorError) as caught:
        europepmc.get_abstract(REF, client=client)
    assert caught.value.acquisition_trace["records"][0]["outcome"] == "unavailable"
    with pytest.raises(ArgumentError):
        europepmc.get_abstract("1SUX", client=client)


def test_one_core_response_metadata_stays_text_free_and_archive_replays(
    tmp_path, monkeypatch
):
    requests = []

    def respond(request, timeout):
        requests.append(request.full_url)
        body = {"hitCount": 1, "version": "6.9", "resultList": {"result": [NATIVE]}}
        data = io.BytesIO(json.dumps(body).encode())
        data.status = 200
        data.headers = Message()
        return data

    monkeypatch.setattr(_http, "_urlopen", respond)
    monkeypatch.setattr(_http, "_wait", lambda *a: 0)
    archive = sab.RetrievalArchive(tmp_path / "responses.sqlite")
    with archive.recording():
        reading = europepmc.get_abstract(REF)
    with archive.replaying():
        same = europepmc.get_abstract(REF)
        metadata = europepmc.get_article(REF)
    assert reading["record"] == same["record"]
    assert same["acquisition_trace"]["records"][0]["access"] == "replay"
    assert reading["acquisition_trace"]["records"][0]["access"] == "network"
    assert "Synthetic publication text" not in str(metadata)
    assert "abstractText" not in metadata["record"]["articles"][0]
    assert len(requests) == 1
    assert parse_qs(urlparse(requests[0]).query)["resultType"] == ["core"]
