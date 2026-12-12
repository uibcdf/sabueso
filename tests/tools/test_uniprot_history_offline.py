"""Exact UniSave revisions, their original support and disconnected replay (Forgejo #14)."""

import hashlib
import io
import runpy
from email.message import Message
from pathlib import Path
from urllib.error import HTTPError

import pytest

from sabueso import RetrievalArchive
from sabueso.core.errors import (
    ArgumentError,
    ConnectorError,
    NotArchivedError,
    RecordNotFoundError,
    ResponseTooLargeError,
)
from sabueso.mappings import uniprot_history as history
from sabueso.tools.db import _http, uniprot

ROOT = Path("temp_data")
URL = "https://rest.uniprot.org/unisave/P52270?format=txt&versions="
SHA = {
    119: "a033bf3b9d69520550b28c4efbc9d2c12e90d55b05e4cbe0c2d4fe1f6383558e",
    120: "7f42fd52c47a27945a1f2b8c71767884e8638bbb188f852b5b176346b1d11400",
}


def raw(version=120):
    return (ROOT / "unisave" / f"P52270.v{version}.txt").read_bytes()


def refuse(*args, **kwargs):
    pytest.fail("Unexpected access to the current record or a remote provider")


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(_http, "_urlopen", refuse)
    monkeypatch.setattr(_http, "RETRIES", 0)


@pytest.mark.parametrize(
    "version,entry_date", [(119, "2026-06-10"), (120, "2026-09-02")]
)
def test_native_entry_and_canonical_sequence_keep_distinct_versions(
    version, entry_date
):
    client = uniprot.FixtureUniProtClient(retrieved_at="2026-12-12")
    capture = uniprot.explore_entry("p52270", entry_version=str(version), client=client)
    first = capture.original
    assert first["record"].encode() == raw(version)
    assert first["url"] == URL + str(version)
    assert first["sha256"] == SHA[version] == hashlib.sha256(raw(version)).hexdigest()
    assert first["query"] == {"accession": "P52270", "entry_version": version}
    assert capture.coverage == {
        "scope": "unisave_entry_version",
        "status": "received",
        "version": str(version),
        "sequence_version": 1,
    }
    assert capture.section("entry_date") == entry_date
    assert capture.section("sequence_date") == "1996-10-01"
    assert "lines" in capture.sections()
    assert capture.section("lines")["AC"] == ["AC   P52270;"]
    assert len(capture.section("pdb_references")) == 7
    for pdb in capture.section("pdb_references"):
        assert first["record"].splitlines()[pdb["line"] - 1] == pdb["original"]
    first.clear()
    capture.section("sequence").clear()
    client.failing.add("P52270")
    local = uniprot.get_canonical_sequence(capture, client=client)
    assert not local["acquisition_trace"]["records"]
    direct = uniprot.get_canonical_sequence(
        "P52270",
        entry_version=version,
        client=uniprot.FixtureUniProtClient(retrieved_at="2026-12-12"),
    )
    assert direct["record"] == local["record"] == capture.section("sequence")
    assert local["record"]["length"] == 251
    assert local["record"]["crc64"] == "03010B66586C186D"
    assert (
        local["source_assertion"]
        == direct["source_assertion"]
        == history.map_version_sequence(capture.original)
    )
    sa = local["source_assertion"]
    assert sa["source"]["version"] == str(version)
    assert sa["subject_ref"] == "uniprot:P52270"
    assert sa["source_metadata"]["document_sha256"] == SHA[version]
    assert sa["source_metadata"]["sequence_version"] == 1
    assert sa["retrieved_at"] == "2026-12-12"
    (op,) = capture.acquisition_trace["records"]
    assert op["access"] == "fixture" and op["network_attempts"] == 0
    assert op["source_version"]["value"] == str(version)
    assert op["response_identity"]["hash"] == "sha256:" + SHA[version]
    assert op["sequence_version"] == 1
    with pytest.raises(ArgumentError):
        uniprot.get_canonical_sequence(capture, entry_version=version)


class Supplied:
    def __init__(self, **extra):
        self.extra = extra

    def fetch_entry_version(self, identifier, entry_version):
        assert (identifier, entry_version) == ("P52270", 120)
        return {"record": raw().decode(), "retrieved_at": None, **self.extra}

    fetch_entry = refuse


@pytest.mark.parametrize("skip", [True, False])
def test_unknown_version_and_invalid_scope_never_select_the_current_record(skip):
    class NoAccess:
        fetch_entry_version = fetch_entry = refuse

    for value in (
        None,
        False,
        True,
        0,
        -1,
        1.0,
        "01",
        "+1",
        "1.0",
        "1,2",
        "latest",
        "١",
        [],
        {},
    ):
        with pytest.raises(ArgumentError):
            uniprot.get_entry_version(
                "P52270", value, client=NoAccess(), skip_digestion=skip
            )
        for fn in (uniprot.explore_entry, uniprot.get_canonical_sequence):
            with pytest.raises(ArgumentError):
                fn(
                    "P52270",
                    entry_version=value,
                    client=NoAccess(),
                    skip_digestion=skip,
                )
    for value in (
        "../P52270",
        "P52270?x",
        "P52270-2",
        "P52270.120",
        "P52270/P60174",
        "TPIS_TRYCR",
        True,
        None,
        [],
    ):
        with pytest.raises((ConnectorError, ArgumentError)):
            uniprot.get_entry_version(
                value, 120, client=NoAccess(), skip_digestion=skip
            )


@pytest.mark.parametrize(
    "change",
    [
        lambda s: s.replace("P52270;", "P60174; P52270;"),
        lambda s: s.replace("version 120.", "version 119."),
        lambda s: s.replace("sequence version 1.", "unknown."),
        lambda s: s.replace("02-SEP", "31-SEP"),
        lambda s: s.replace("251 AA.", "252 AA."),
        lambda s: s.replace("251 AA;", "250 AA;"),
        lambda s: s.replace("MASKP", "TASKP"),
        lambda s: s.replace("03010B66586C186D", "0000000000000000"),
        lambda s: s.replace(
            "DR   PDB; 4HHP; X-ray; 1.50 A; A/B=1-251.", "DR   PDB; 4HHP."
        ),
        lambda s: s + s,
        lambda s: s[:-3],
        lambda s: s + "other",
        lambda s: "",
        lambda s: None,
    ],
)
def test_invalid_native_binding_is_never_an_empty_answer(change):
    with pytest.raises(ConnectorError):
        uniprot.get_entry_version(
            "P52270", 120, client=Supplied(record=change(raw().decode()))
        )


@pytest.mark.parametrize(
    "change",
    [
        {"truncated": True},
        {"truncated": None},
        {"query": {"accession": "P52270", "entry_version": 119}},
        {"source": "UniParc"},
        {"kind": "entry"},
        {"sha256": "f" * 64},
        {"url": URL + "119"},
        {"version": 119},
    ],
)
def test_custom_metadata_and_reopened_mapping_require_original_binding(change):
    original = uniprot.get_entry_version("P52270", 120, client=Supplied())
    assert original["acquisition_trace"]["records"] == []
    with pytest.raises(ConnectorError):
        uniprot.get_entry_version("P52270", 120, client=Supplied(**change))
    with pytest.raises(ConnectorError):
        history.map_version_sequence({**original, **change})


def test_replaced_document_and_wrong_echoed_sequence_version_are_rejected():
    doc = uniprot.get_entry_version("P52270", 120, client=Supplied())
    doc["record"] = doc["record"].replace("1.65 A", "1.85 A")
    with pytest.raises(ConnectorError):
        history.map_version_sequence(doc)
    with pytest.raises(ConnectorError):
        uniprot.get_entry_version("P52270", 120, client=Supplied(sequence_version=True))


class Response(io.BytesIO):
    status = 200
    headers = Message()
    headers["Content-Type"] = "text/plain"
    headers["X-UniProt-Release"] = "2026_04"


def test_archive_keys_original_releases_and_strict_replay(tmp_path, monkeypatch):
    calls = []

    def wire(request, timeout):
        calls.append(request.full_url)
        return Response(raw(int(request.full_url.split("=")[-1])))

    monkeypatch.setattr(_http, "_urlopen", wire)
    archive = RetrievalArchive(tmp_path / "read.db")
    with archive.recording():
        original = [
            uniprot.explore_entry("P52270", entry_version=v) for v in (119, 120)
        ]
    assert calls == [URL + "119", URL + "120"]
    monkeypatch.setattr(_http, "_urlopen", refuse)
    with archive.replaying():
        for entry in reversed(original):
            replay = uniprot.explore_entry(
                "P52270", entry_version=entry.original["version"]
            )
            assert replay.original == entry.original
            assert replay.original["response_release"] == "2026_04"
            (op,) = replay.acquisition_trace["records"]
            assert op["access"] == "replay" and op["network_attempts"] == 0
            assert op["retrieved_at"] == entry.original["retrieved_at"]
            assert op["source_version"]["value"] == entry.original["version"]
            assert (
                op["response_identity"]["hash"] == "sha256:" + entry.original["sha256"]
            )
        with pytest.raises(NotArchivedError) as error:
            uniprot.get_entry_version("P52270", 121)
        assert error.value.acquisition_trace["records"][0]["outcome"] == "not_queried"
        monkeypatch.setattr(history, "MAX_BYTES", 100)
        with pytest.raises(ResponseTooLargeError):
            uniprot.get_entry_version("P52270", 120)


def test_budget_closes_input_before_archiving(monkeypatch, tmp_path):
    archive = RetrievalArchive(tmp_path / "read.db")
    answer = Response(raw())
    monkeypatch.setattr(_http, "_urlopen", lambda *args, **kwargs: answer)
    monkeypatch.setattr(history, "MAX_BYTES", 100)
    with archive.recording(), pytest.raises(ResponseTooLargeError):
        uniprot.get_entry_version("P52270", 120)
    assert answer.closed and archive.stats()["records"] == 0
    with pytest.raises(ConnectorError):
        uniprot.get_entry_version("P52270", 120, client=uniprot.FixtureUniProtClient())


@pytest.mark.parametrize(
    "code,error,outcome",
    [(404, RecordNotFoundError, "not_found"), (500, ConnectorError, "failed")],
)
def test_failure_unavailable_and_absent(monkeypatch, tmp_path, code, error, outcome):
    def fail(req, timeout):
        raise HTTPError(req.full_url, code, "failed", {}, None)

    monkeypatch.setattr(_http, "_urlopen", fail)
    with pytest.raises(error) as exc:
        uniprot.get_entry_version("P52270", 120)
    assert exc.value.acquisition_trace["records"][0]["outcome"] == outcome
    with pytest.raises(ConnectorError) as missing:
        uniprot.get_entry_version(
            "P52270", 120, client=uniprot.FixtureUniProtClient(tmp_path)
        )
    assert missing.value.acquisition_trace["records"][0]["outcome"] == "unavailable"


def test_example_uses_only_the_version_recorded_in_the_card(tmp_path):
    example = runpy.run_path("examples/user_journeys/uniprot_history.py")
    first, last = example["walkthrough"](ROOT, tmp_path)
    assert first["chains"] == "A/B/C/D=37-92, A/B/C/D=121-251"
    assert last["chains"] == "A/B/C/D=3-18, A/B/C/D=44-100, A/B/C/D=123-251"
