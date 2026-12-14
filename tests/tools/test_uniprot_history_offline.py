"""Exact UniSave revisions, their original support and disconnected replay (Forgejo #14)."""

import hashlib
import io
import json
import runpy
from datetime import date, datetime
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
from sabueso.tools.db import _archive, _http, uniprot

ROOT = Path("temp_data")
INDEX_URL = "https://rest.uniprot.org/unisave/P52270?format=json"
INDEX_SHA = "bd493e2703f034f34d002322d87a127fac88a9b703dfa5c458a4decec4e5f940"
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


def index_bytes():
    return (ROOT / "unisave" / "P52270.json").read_bytes()


def test_index_preserves_native_order_and_maps_entry_numbers():
    index = uniprot.get_entry_versions("p52270", client=uniprot.FixtureUniProtClient())
    assert index["query"] == {"accession": "P52270"}
    assert index["url"] == INDEX_URL
    assert index["sha256"] == INDEX_SHA == hashlib.sha256(index_bytes()).hexdigest()
    assert index["reported_total"] is None and index["version"] is None
    assert index["versions"] == list(range(1, 122))
    assert index["record"] == json.loads(index_bytes())
    rows = index["record"]["results"]
    for revision in index["history"]:
        row = rows[revision["record_index"]]
        assert row["entryVersion"] == revision["version"]
        assert row["sequenceVersion"] == revision["sequence_version"] == 1
    assert index["history"][0]["revision_date"] == "1996-10-01"
    assert index["history"][-1]["revision_date"] == "2026-11-04"
    (op,) = index["acquisition_trace"]["records"]
    assert op["response_identity"]["hash"] == "sha256:" + INDEX_SHA
    assert op["access"] == "fixture"


def test_release_boundary_reads_exact_flat_files_and_resolves_support_offline():
    example = runpy.run_path("examples/user_journeys/uniprot_history.py")
    before, after = example["by_date"](ROOT)
    assert before["next_revision"] == after["revision"]
    assert before["coverage"] == "between_revisions"
    assert after["coverage"] == "on_revision_date"
    for report, version in ((before, 119), (after, 120)):
        assert report["rule"] == "unisave_entry_as_of@1"
        assert report["revision"]["version"] == version
        assert report["basis"]["date_field"] == "firstReleaseDate"
        assert report["basis"]["index"]["sha256"] == INDEX_SHA
        assert report["basis"]["index"]["count"] == 121
        assert report["entry"]["sha256"] == SHA[version]
        capture = uniprot.UniProtResult(report["entry"])
        sequence = uniprot.get_canonical_sequence(capture)
        assert not sequence["acquisition_trace"]["records"]
        assert sequence["source_assertion"]["source"]["version"] == str(version)
        assert sequence["source_assertion"]["source_metadata"]["sequence_version"] == 1
        assert [op["operation"] for op in report["acquisition_trace"]["records"]] == [
            "entry_versions",
            "entry_version",
        ]


@pytest.mark.parametrize(
    "day,version,coverage",
    [
        ("1996-09-30", None, "before_history"),
        ("1996-10-01", 1, "on_revision_date"),
        ("2024-11-27", 118, "on_revision_date"),
        ("2025-01-01", 118, "within_release_span"),
        ("2026-01-28", 118, "within_release_span"),
        ("2026-01-29", 118, "between_revisions"),
        ("2026-06-09", 118, "between_revisions"),
        ("2026-06-10", 119, "on_revision_date"),
        ("2026-11-04", 121, "on_revision_date"),
        ("2026-12-14", 121, "last_recorded"),
    ],
)
def test_day_selection_alone_never_fetches_a_file(day, version, coverage):
    client = uniprot.FixtureUniProtClient()
    client.fetch_entry_version = client.fetch_entry = refuse
    result = uniprot.get_entry_as_of(
        "P52270", date.fromisoformat(day), client=client, include_entry=version is None
    )
    assert result["query"]["as_of"] == day
    assert result["coverage"] == coverage
    assert result["entry"] is None
    assert result["file_status"] == (
        "not_applicable" if version is None else "not_requested"
    )
    assert (result["revision"] or {}).get("version") == version
    assert (result["next_revision"] or {}).get("version") == (
        None if version == 121 else (version or 0) + 1
    )
    assert len(result["acquisition_trace"]["records"]) == 1


@pytest.mark.parametrize("skip", [True, False])
def test_invalid_selectors_are_refused_before_any_history_access(skip):
    client = uniprot.FixtureUniProtClient()
    client.fetch_entry_versions = refuse
    for day in (
        None,
        True,
        "2026-02-29",
        "20260902",
        "2026-09-02Z",
        datetime(2026, 9, 2),
    ):
        with pytest.raises(ArgumentError):
            uniprot.get_entry_as_of("P52270", day, client=client, skip_digestion=skip)
    with pytest.raises(ArgumentError):
        uniprot.get_entry_as_of(
            "P52270", "2026-09-02", include_entry=1, client=client, skip_digestion=skip
        )
    for accession in ("P52270-1", "P52270.120", "../P52270", "P52270?format=txt"):
        with pytest.raises((ArgumentError, ConnectorError)):
            uniprot.get_entry_as_of(
                accession, "2026-09-02", client=client, skip_digestion=skip
            )


class SuppliedIndex:
    def __init__(self, **extra):
        self.extra = extra

    def fetch_entry_versions(self, identifier):
        assert identifier == "P52270"
        return {"record": index_bytes(), **self.extra}

    fetch_entry_version = fetch_entry = refuse


@pytest.mark.parametrize(
    "change",
    [
        {"record": b'{"results":[]}'},
        {"record": b'{"results":[],"results":[]}'},
        {"record": b'{"results":[NaN]}'},
        {"record": b"\xff"},
        {"record": {}},
        {"source": "UniParc"},
        {"kind": "entry"},
        {"query": {"accession": "P00938"}},
        {"url": URL + "120"},
        {"sha256": "0" * 64},
        {"version": "120", "response_release": "2026_04"},
        {"response_release": []},
        {"truncated": True},
        {"truncated": None},
        {"next": "page2"},
        {"link": "page2"},
        {"total": True},
        {"total": 121.0},
        {"total": 122},
    ],
)
def test_partial_and_inconsistent_indexes_fail_before_file_access(change):
    with pytest.raises(ConnectorError):
        uniprot.get_entry_as_of("P52270", "2026-09-02", client=SuppliedIndex(**change))


@pytest.mark.parametrize(
    "change",
    [
        lambda rows: rows.pop(),
        lambda rows: rows.pop(3),
        lambda rows: rows.append(rows[-1]),
        lambda rows: rows[0].update(entryVersion=True),
        lambda rows: rows[0].update(sequenceVersion=0),
        lambda rows: rows[1].update(sequenceVersion=2),
        lambda rows: rows[2].update(accession="P00938"),
        lambda rows: rows[3].update(firstReleaseDate="31-Feb-2024"),
        lambda rows: rows[3].update(lastReleaseDate="10-Jun-2026"),
        lambda rows: rows[3].update(lastReleaseDate="10-Jun-2024"),
        lambda rows: rows[3].update(lastRelease=rows[3]["firstRelease"]),
        lambda rows: rows[3].update(name=""),
        lambda rows: rows[3].pop("database"),
    ],
)
def test_gaps_changes_of_subject_and_conflicting_dates_fail_before_selection(change):
    data = json.loads(index_bytes())
    change(data["results"])
    client = SuppliedIndex(record=json.dumps(data).encode())
    with pytest.raises(ConnectorError):
        uniprot.get_entry_as_of("P52270", "2026-09-02", client=client)


@pytest.mark.parametrize(
    "field,replacement",
    [
        ("TPIS_TRYCR", "TPIS_HUMAN"),
        ("Reviewed;", "Unreviewed;"),
        ("02-SEP-2026", "01-SEP-2026"),
        ("sequence version 1.", "sequence version 2."),
        ("01-OCT-1996, sequence", "03-SEP-2026, sequence"),
    ],
)
def test_flat_file_must_agree_with_the_selected_row(field, replacement):
    client = Supplied(record=raw().decode().replace(field, replacement))
    client.fetch_entry_versions = SuppliedIndex().fetch_entry_versions
    with pytest.raises(ConnectorError, match="disagrees") as exc:
        uniprot.get_entry_as_of("P52270", "2026-09-02", client=client)
    report = exc.value.revision_selection
    assert report["file_status"] == "failed" and report["entry"] is None
    assert report["revision"]["version"] == 120


def json_response(**headers):
    response = Response(index_bytes())
    response.headers = Message()
    response.headers["Content-Type"] = "application/json"
    response.headers["X-UniProt-Release"] = "2026_04"
    for key, value in headers.items():
        response.headers[key] = value
    return response


def test_archive_preserves_each_index_and_exact_flat_file_in_order(
    tmp_path, monkeypatch
):
    calls = []

    def wire(request, timeout):
        url = request.full_url
        calls.append(url)
        if url == INDEX_URL:
            return json_response(**{"X-Total-Results": "121"})
        return Response(raw(int(url.split("=")[-1])))

    archive = RetrievalArchive(tmp_path / "dates.db")
    monkeypatch.setattr(_http, "_urlopen", wire)
    with _archive.collecting() as made, archive.recording():
        original = [
            uniprot.get_entry_as_of("P52270", day)
            for day in ("2026-09-01", "2026-09-02")
        ]
    assert calls == [INDEX_URL, URL + "119", INDEX_URL, URL + "120"]
    monkeypatch.setattr(_http, "_urlopen", refuse)
    with archive.replaying(of={"records": [_archive.summary(r) for r in made]}):
        for report in original:
            replay = uniprot.get_entry_as_of("P52270", report["query"]["as_of"])
            ops = replay.pop("acquisition_trace")["records"]
            assert len(ops) == 2
            assert all(
                op["access"] == "replay" and op["network_attempts"] == 0 for op in ops
            )
            assert ops[0]["source_version"]["value"] == "2026_04"
            assert ops[1]["source_version"]["value"] == report["entry"]["version"]
            assert replay["basis"]["index"]["reported_total"] == 121
            report.pop("acquisition_trace")
            assert replay == report
    with archive.replaying(), pytest.raises(NotArchivedError) as err:
        uniprot.get_entry_as_of("P52270", "2026-11-04")
    selection = err.value.revision_selection
    assert selection["revision"]["version"] == 121
    assert selection["file_status"] == "not_queried" and selection["entry"] is None


@pytest.mark.parametrize(
    "headers",
    [
        {"X-Total-Results": "120"},
        {"X-Total-Results": "invalid"},
        {"Link": '<https://example.org/>; rel="next"'},
    ],
)
def test_reject_partial_http_index_and_its_replay(monkeypatch, headers, tmp_path):
    archive = RetrievalArchive(tmp_path / "read.db")
    monkeypatch.setattr(_http, "_urlopen", lambda *a, **kw: json_response(**headers))
    with archive.recording(), pytest.raises(ConnectorError):
        uniprot.get_entry_versions("P52270")
    monkeypatch.setattr(_http, "_urlopen", refuse)
    with archive.replaying(), pytest.raises(ConnectorError) as exc:
        uniprot.get_entry_versions("P52270")
    assert not isinstance(exc.value, NotArchivedError)


def test_index_budget_and_missing_inputs(monkeypatch, tmp_path):
    archive = RetrievalArchive(tmp_path / "read.db")
    answer = json_response()
    monkeypatch.setattr(_http, "_urlopen", lambda *a, **kw: answer)
    with pytest.raises(ConnectorError) as err:
        uniprot.get_entry_versions(
            "P52270", client=uniprot.FixtureUniProtClient(tmp_path)
        )
    assert err.value.acquisition_trace["records"][0]["outcome"] == "unavailable"
    monkeypatch.setattr(history, "MAX_BYTES", 100)
    with archive.recording(), pytest.raises(ResponseTooLargeError):
        uniprot.get_entry_versions("P52270")
    assert answer.closed and archive.stats()["records"] == 0
    for client in (SuppliedIndex(), uniprot.FixtureUniProtClient()):
        with pytest.raises(ConnectorError):
            uniprot.get_entry_versions("P52270", client=client)


def test_missing_file_is_distinct_from_missing_history(monkeypatch):
    def wire(req, timeout):
        if req.full_url == INDEX_URL:
            return json_response()
        assert req.full_url == URL + "121"
        raise HTTPError(req.full_url, 404, "missing", {}, None)

    monkeypatch.setattr(_http, "_urlopen", wire)
    missing = uniprot.get_entry_as_of("P52270", "2026-11-04")
    fixture = uniprot.get_entry_as_of(
        "P52270", "2026-11-04", client=uniprot.FixtureUniProtClient()
    )
    assert (
        missing["revision"] == fixture["revision"]
        and missing["revision"]["version"] == 121
    )
    assert missing["file_status"] == "not_found"
    assert fixture["file_status"] == "unavailable"
    assert missing["entry"] is fixture["entry"] is None

    def no_index(req, timeout):
        assert req.full_url == INDEX_URL
        raise HTTPError(req.full_url, 404, "missing", {}, None)

    monkeypatch.setattr(_http, "_urlopen", no_index)
    with pytest.raises(RecordNotFoundError) as err:
        uniprot.get_entry_as_of("P52270", "2026-11-04")
    assert not hasattr(err.value, "revision_selection")


DAYS = {"before": "2026-09-01", "after": "2026-09-02"}


def test_example_compares_values_and_keeps_original_statements_and_locations():
    example = runpy.run_path("examples/user_journeys/uniprot_history.py")
    chains, sequence = example["compare"](ROOT)
    assert chains["rule"] == "unisave_annotation_comparison@1"
    assert chains["query"] == {
        "accession": "P52270",
        "annotation": "pdb_chains",
        "pdb_id": "3Q37",
        **DAYS,
    }
    assert chains["value_changed"] is True and chains["reason"] is None
    assert sequence["value_changed"] is False and sequence["reason"] is None
    assert chains["before"]["value"] == "A/B/C/D=37-92, A/B/C/D=121-251"
    assert chains["after"]["value"] == "A/B/C/D=3-18, A/B/C/D=44-100, A/B/C/D=123-251"
    for report in (chains, sequence):
        assert [op["operation"] for op in report["acquisition_trace"]["records"]] == [
            "entry_versions",
            "entry_version",
            "entry_version",
        ]
        for side, version in (("before", 119), ("after", 120)):
            reading = report[side]
            assert reading["query"]["as_of"] == DAYS[side]
            assert reading["basis"]["index"]["sha256"] == INDEX_SHA
            assert reading["revision"]["version"] == version
            assert reading["status"] == "known" and reading["file_status"] == "verified"
            (statement,) = reading["source_assertions"]
            assert statement["source"]["version"] == str(version)
            assert statement["subject_ref"] == "uniprot:P52270"
            locator = statement["source_metadata"]
            assert locator["document_sha256"] == SHA[version]
            assert locator["url"] == URL + str(version)
            if report is chains:
                assert statement["field_path"] == "relationships.has_structure"
                assert statement["asserted_value"]["object_ref"] == "pdb:3Q37"
                assert statement["asserted_value"]["chains"] == reading["value"]
                assert locator["line"] == 62
                assert locator["original"] == raw(version).decode().splitlines()[61]
            else:
                assert statement == history.map_version_sequence(reading["entry"])
                assert statement["asserted_value"] == reading["value"]
                assert locator["sequence_version"] == 1
    assert (
        sequence["before"]["source_assertions"][0]["id"]
        == sequence["after"]["source_assertions"][0]["id"]
    )


@pytest.mark.parametrize("skip", [True, False])
def test_comparison_requires_two_calendar_days_and_exact_scope_before_access(skip):
    client = uniprot.FixtureUniProtClient()
    client.fetch_entry_versions = client.fetch_entry_version = client.fetch_entry = (
        refuse
    )
    defaults = {"identifier": "P52270", "annotation": "canonical_sequence", **DAYS}
    for change in (
        {"annotation": "pdb_chains"},
        {"annotation": "pdb_chains", "pdb_id": "3Q37:A"},
        {"annotation": "pdb_chains", "pdb_id": "other:3Q37"},
        {"annotation": "sequence"},
        {"annotation": None},
        {"annotation": []},
        {"pdb_id": "3Q37"},
        {"before": "2026-09-03"},
        {"after": "20260902"},
        {"before": date(2026, 9, 3)},
        {"after": datetime(2026, 9, 2)},
        {"after": None},
        {"before": "2026-W36-2"},
        {"before": 119},
        {"before": True},
        {"identifier": "P52270-1"},
    ):
        with pytest.raises((ArgumentError, ConnectorError)):
            uniprot.compare_annotation(
                **{**defaults, **change}, client=client, skip_digestion=skip
            )


@pytest.mark.parametrize("pdb_id", ["1TCD", "pdb_id:1tcd", "pdbid:1TCD", "pdb:1tcd"])
def test_comparison_is_scoped_to_one_pdb_id(pdb_id):
    report = uniprot.compare_annotation(
        "p52270",
        "pdb_chains",
        pdb_id=pdb_id,
        before=date(2026, 9, 1),
        after=date(2026, 9, 2),
        client=uniprot.FixtureUniProtClient(),
    )
    assert report["query"]["pdb_id"] == "1TCD"
    assert report["before"]["value"] == report["after"]["value"] == "A/B=3-251"
    assert report["value_changed"] is False


@pytest.mark.parametrize("after", ["2026-06-10", "2026-09-01"])
def test_same_version_is_read_once_without_sharing_mutable_results(after):
    report = uniprot.compare_annotation(
        "P52270",
        "canonical_sequence",
        before="2026-06-10",
        after=after,
        client=uniprot.FixtureUniProtClient(),
    )
    a, b = report["before"], report["after"]
    assert report["value_changed"] is False
    assert len(report["acquisition_trace"]["records"]) == 2
    assert a["coverage"] == "on_revision_date"
    assert b["coverage"] == (
        "on_revision_date" if after == "2026-06-10" else "between_revisions"
    )
    assert a["entry"] == b["entry"]
    a["entry"]["query"].clear()
    a["basis"]["index"]["query"].clear()
    a["source_assertions"][0]["source"].clear()
    assert b["entry"]["query"]["entry_version"] == 119
    assert b["basis"]["index"]["query"] == {"accession": "P52270"}
    assert b["source_assertions"][0]["source"]["version"] == "119"


class Compared(SuppliedIndex):
    def __init__(self, change):
        super().__init__()
        self.change = change

    def fetch_entry_version(self, identifier, entry_version):
        assert identifier == "P52270"
        document = raw(entry_version).decode()
        return {"record": self.change(document) if entry_version == 120 else document}


@pytest.mark.parametrize(
    "replacement,status,count",
    [
        ("", "not_stated", 0),
        ("DR   PDB; 3Q37; X-ray; 1.65 A; -.", "not_stated", 1),
        ("DR   PDB; 3Q37; X-ray; 1.65 A; ?.", "not_stated", 1),
        ("{row}\nDR   PDB; 3Q37; X-ray; 1.65 A; -.", "ambiguous", 2),
        ("{row}\nDR   PDB; 3Q37; X-ray; 1.65 A; A=1-40.", "ambiguous", 2),
        ("{row}\n{row}", "known", 2),
    ],
)
def test_missing_competing_and_repeated_chain_rows(replacement, status, count):
    def change(document):
        row = next(
            line for line in document.splitlines() if line.startswith("DR   PDB; 3Q37;")
        )
        return document.replace(
            row + "\n", replacement.format(row=row) + "\n" if replacement else ""
        )

    report = uniprot.compare_annotation(
        "P52270", "pdb_chains", pdb_id="3Q37", **DAYS, client=Compared(change)
    )
    assert report["after"]["status"] == status
    assert report["before"]["status"] == "known"
    assert report["after"]["file_status"] == "verified"
    statements = report["after"]["source_assertions"]
    assert [s["source_metadata"]["line"] for s in statements] == list(
        range(62, 62 + count)
    )
    if status == "known":
        assert report["value_changed"] is True
    else:
        assert report["after"]["value"] is report["value_changed"] is None
        assert report["reason"] == "two_known_values_required"


def test_dates_outside_index_never_establish_a_change_even_with_a_last_record():
    client = uniprot.FixtureUniProtClient()
    early = uniprot.compare_annotation(
        "P52270",
        "canonical_sequence",
        before="1990-01-01",
        after=DAYS["after"],
        client=client,
    )
    assert early["before"]["coverage"] == "before_history"
    assert early["before"]["file_status"] == "not_applicable"
    assert early["before"]["source_assertions"] == []
    assert early["after"]["status"] == "known"
    assert early["value_changed"] is None and early["reason"] == "date_outside_history"

    # An older capture ends at version 119. The current service must never
    # complete it or turn the last entry into a claim about a later day.
    data = json.loads(index_bytes())
    data["results"] = data["results"][2:]
    client.fetch_entry_versions = SuppliedIndex(
        record=json.dumps(data).encode()
    ).fetch_entry_versions
    late = uniprot.compare_annotation(
        "P52270",
        "canonical_sequence",
        before="2026-06-10",
        after="2026-09-02",
        client=client,
    )
    assert late["after"]["coverage"] == "last_recorded"
    assert late["before"]["value"] == late["after"]["value"] and late["after"]["value"]
    assert late["value_changed"] is None and late["reason"] == "date_outside_history"


def test_unavailable_and_source_404_are_separate_and_a_missing_file_is_read_once(
    monkeypatch,
):
    missing = uniprot.compare_annotation(
        "P52270",
        "canonical_sequence",
        before=DAYS["after"],
        after="2026-11-04",
        client=uniprot.FixtureUniProtClient(),
    )
    assert missing["before"]["status"] == "known"
    assert missing["after"]["status"] == "unknown"
    assert missing["after"]["file_status"] == "unavailable"
    assert missing["after"]["revision"]["version"] == 121
    assert missing["after"]["source_assertions"] == []
    assert missing["value_changed"] is None

    calls = []

    def wire(req, timeout):
        calls.append(req.full_url)
        if req.full_url == INDEX_URL:
            return json_response()
        raise HTTPError(req.full_url, 404, "missing", {}, None)

    monkeypatch.setattr(_http, "_urlopen", wire)
    unavailable = uniprot.compare_annotation(
        "P52270", "pdb_chains", pdb_id="3Q37", before="2026-06-10", after="2026-09-01"
    )
    assert calls == [INDEX_URL, URL + "119"]
    assert (
        unavailable["before"]["file_status"]
        == unavailable["after"]["file_status"]
        == "not_found"
    )
    assert unavailable["value_changed"] is None
    assert unavailable["reason"] == "two_known_values_required"


def test_bad_second_file_raises_with_its_selection_instead_of_reporting_change():
    client = Compared(lambda text: text.replace("02-SEP-2026", "01-SEP-2026"))
    with pytest.raises(ConnectorError, match="disagrees") as err:
        uniprot.compare_annotation(
            "P52270", "canonical_sequence", client=client, **DAYS
        )
    report = err.value.revision_selection
    assert report["file_status"] == "failed"
    assert report["query"]["as_of"] == DAYS["after"]
    assert report["revision"]["version"] == 120


def test_one_index_and_two_files_replay_with_both_observations(tmp_path, monkeypatch):
    calls = []

    def wire(req, timeout):
        calls.append(req.full_url)
        if req.full_url == INDEX_URL:
            return json_response()
        return Response(raw(int(req.full_url.split("=")[-1])))

    monkeypatch.setattr(_http, "_urlopen", wire)
    archive = RetrievalArchive(tmp_path / "comparison.db")
    with archive.recording():
        original = uniprot.compare_annotation(
            "P52270", "pdb_chains", pdb_id="3Q37", **DAYS
        )
    assert calls == [INDEX_URL, URL + "119", URL + "120"]
    monkeypatch.setattr(_http, "_urlopen", refuse)
    with archive.replaying():
        replay = uniprot.compare_annotation(
            "P52270", "pdb_chains", pdb_id="3Q37", **DAYS
        )
        original.pop("acquisition_trace")
        ops = replay.pop("acquisition_trace")["records"]
        assert replay == original
        assert len(ops) == 3 and all(
            op["access"] == "replay" and op["network_attempts"] == 0 for op in ops
        )
        seq = uniprot.compare_annotation("P52270", "canonical_sequence", **DAYS)
        assert seq["value_changed"] is False
        with pytest.raises(NotArchivedError) as err:
            uniprot.compare_annotation(
                "P52270", "canonical_sequence", before=DAYS["after"], after="2026-11-04"
            )
        assert err.value.revision_selection["file_status"] == "not_queried"
