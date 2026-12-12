"""The wwPDB directory, original headers and native audit rows have distinct scopes."""

import gzip
import hashlib
import io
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
from sabueso.tools.db import _http, _rcsb_entry, _rcsb_history, rcsb

ROOT = Path("temp_data")
BASE = "https://files-versioned.rcsb.org/pdb_versioned/data/entries/"
DIRECTORY = BASE + "hh/pdb_00004hhb/"
NAME = "pdb_00004hhb_xyz-no-atom_v1-2.xml.gz"
RAW = (ROOT / "rcsb_versions" / NAME).read_bytes()
SHA = "6fcae18a2c1dc2b185f260204b840be842b0f243f38358c911734b88578bace6"
RECENT = (ROOT / "rcsb_headers/4HHB.xml.gz").read_bytes()
INDEX = (
    b"<html><h1>Index of /pdb_versioned/data/entries/hh/pdb_00004hhb/</h1><pre>"
    b'<a href="../">../</a><a href="pdb_00004hhb_xyz_v1-1.cif.gz">cif</a>'
    b'<a href="pdb_00004hhb_xyz-no-atom_v1-10.xml.gz">1.10</a>'
    b'<a href="pdb_00004hhb_xyz-no-atom_v1-2.xml.gz">1.2</a></pre></html>'
)


def refuse(*args, **kwargs):
    pytest.fail("Unexpected network call")


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(_http, "_urlopen", refuse)
    monkeypatch.setattr(_http, "RETRIES", 0)


class Supplied:
    def __init__(self, raw=RAW, index=INDEX):
        self.raw, self.index = raw, index

    def fetch_entry_version(self, pdb_id, pdb_revision):
        return self.raw, None

    def fetch_entry_versions(self, pdb_id):
        return self.index, None


@pytest.mark.parametrize(
    "identifier", ["4hhb", "pdb_id:4HHB", "pdb:4hhb", "pdbid:4HHB"]
)
def test_older_major_reads_its_own_native_categories_and_pin(identifier):
    original = rcsb.get_entry_version(
        identifier, "1.2", rcsb.FixtureRCSBClient(), expected_sha256=SHA.upper()
    )
    assert original["sha256"] == SHA == hashlib.sha256(RAW).hexdigest()
    assert original["xml_sha256"] == hashlib.sha256(gzip.decompress(RAW)).hexdigest()
    assert original["query"] == {"pdb_id": "4HHB", "pdb_revision": "1.2"}
    assert original["url"] == DIRECTORY + NAME
    assert original["version"] == "1.2"
    assert original["record"]["entry"] == [{"id": "4HHB"}]
    assert "atom_site" not in original["record"]
    assert [row["version"] for row in original["history"]] == ["1.0", "1.1", "1.2"]
    assert original["history"][-1] == {
        "ordinal": 3,
        "version": "1.2",
        "revision_date": "2011-07-13",
    }
    assert (
        original["record"]["pdbx_audit_revision_group"][-1]["revision_ordinal"] == "3"
    )
    (op,) = original["acquisition_trace"]["records"]
    assert op["access"] == "fixture" and op["network_attempts"] == 0
    assert op["response_identity"]["hash"] == "sha256:" + SHA
    assert op["query"] == original["query"]
    assert op["retrieved_at"] == original["retrieved_at"] == "fixture"


def test_listing_separates_observed_filenames_from_verified_history(tmp_path):
    folder = tmp_path / "rcsb_versions"
    folder.mkdir()
    (folder / "pdb_00004hhb.html").write_bytes(INDEX)
    client = rcsb.FixtureRCSBClient(tmp_path)
    result = rcsb.get_entry_versions("4HHB", client=client)
    assert result["url"] == DIRECTORY
    assert result["record"].encode() == INDEX
    assert result["versions"] == ["1.2", "1.10"]
    assert result["version"] is None
    assert result["sha256"] == hashlib.sha256(INDEX).hexdigest()
    with pytest.raises(ConnectorError) as error:
        rcsb.get_entry_version("4HHB", "1.2", client=client)
    assert error.value.acquisition_trace["records"][0]["outcome"] == "unavailable"


@pytest.mark.parametrize(
    "index",
    [
        b"",
        b"<html>access denied</html>",
        b"\xff",
        INDEX[:-8],
        INDEX.replace(b"4hhb/", b"1tcd/"),
        INDEX.replace(b"4hhb_", b"1tcd_"),
        INDEX.replace(b"v1-10", b"v1-2"),
        INDEX.replace(b"v1-10", b"v1-02"),
        INDEX.replace(b"_xyz-no-atom", b"_xyz-ext-atom"),
        INDEX.replace(b'href="pdb_', b'href="https://example.invalid/pdb_'),
    ],
)
def test_inconsistent_directory_never_claims_a_list(index):
    with pytest.raises(ConnectorError):
        rcsb.get_entry_versions("4HHB", client=Supplied(index=index))


@pytest.mark.parametrize(
    "revision",
    [None, True, 1, 1.2, "1", "1.0.0", "0.1", "1.02", "1.2/", "latest", "1.２"],
)
@pytest.mark.parametrize("skip", [True, False])
def test_explicit_pair_even_without_digestion(revision, skip):
    with pytest.raises(ArgumentError):
        rcsb.get_entry_version("4HHB", revision, skip_digestion=skip)


@pytest.mark.parametrize("skip", [True, False])
def test_safe_addresses_and_pins_even_without_digestion(skip):
    with pytest.raises(ArgumentError):
        rcsb.get_entry_version(
            "4HHB", "1.2", expected_sha256="bad", skip_digestion=skip
        )
    with pytest.raises(ArgumentError):
        rcsb.get_entry_versions("4HHB/../", skip_digestion=skip)


def test_historical_row_never_substitutes_for_the_requested_final_revision():
    newer = rcsb.get_entry_version("4HHB", "4.3", client=Supplied(RECENT))
    assert newer["history"][2]["version"] == "1.2"
    assert newer["history"][-1]["version"] == "4.3"
    assert newer["retrieved_at"] is None and not newer["acquisition_trace"]["records"]
    with pytest.raises(ConnectorError, match="final"):
        rcsb.get_entry_version("4HHB", "1.2", client=Supplied(RECENT))
    with pytest.raises(ConnectorError):
        rcsb.get_entry_version("3Q37", "1.2", client=Supplied())


def test_distinguish_gzip_from_xml_and_check_pin_before_returning():
    repacked = gzip.compress(gzip.decompress(RAW), mtime=1)
    response = rcsb.get_entry_version("4HHB", "1.2", client=Supplied(repacked))
    assert response["sha256"] != SHA
    assert response["xml_sha256"] == hashlib.sha256(gzip.decompress(RAW)).hexdigest()
    with pytest.raises(ConnectorError, match="SHA-256"):
        rcsb.get_entry_version(
            "4HHB", "1.2", client=Supplied(repacked), expected_sha256=SHA
        )


def model(ordinal, major, minor, when, scope="Structure model"):
    return (
        f'<pdbx_audit_revision_history ordinal="{ordinal}" data_content_type="{scope}">'
        f"<major_revision>{major}</major_revision><minor_revision>{minor}</minor_revision>"
        f"<revision_date>{when}</revision_date></pdbx_audit_revision_history>"
    )


FIRST = model(1, 1, 0, "2001-01-01")
LAST = model(2, 1, 10, "2010-01-01")


def header(rows, entry="4HHB", block="4HHB-noatom", extra=""):
    return gzip.compress(
        (
            f'<datablock datablockName="{block}"><entryCategory><entry id="{entry}"/></entryCategory>'
            f"<pdbx_audit_revision_historyCategory>{rows}</pdbx_audit_revision_historyCategory>"
            f"{extra}</datablock>"
        ).encode(),
        mtime=0,
    )


def test_sort_model_ordinals_numerically_without_reordering_other_native_rows():
    other = model(11, 2, 1, "2025-01-01", "Structure factors")
    raw = header(model(10, 2, 0, "2011-01-01") + LAST + other + FIRST)
    answer = rcsb.get_entry_version("4HHB", "2.0", client=Supplied(raw))
    assert [item["version"] for item in answer["history"]] == ["1.0", "1.10", "2.0"]
    native = answer["record"]["pdbx_audit_revision_history"]
    assert [item["ordinal"] for item in native] == ["10", "2", "11", "1"]


@pytest.mark.parametrize(
    "raw",
    [
        None,
        b"",
        RAW[:-2],
        b"not gzip",
        RAW + RAW,
        header(FIRST, entry="1TCD"),
        header(FIRST, block="1TCD-noatom"),
        header(FIRST, extra="<atom_siteCategory/>"),
        header(FIRST, extra="<entryCategory/>"),
        header(""),
        header(model(1, 1, 0, "2001-02-29")),
        header(model(1, 0, 0, "2001-01-01")),
        header(model(1, 1, "00", "2001-01-01")),
        header(model(1, 1, 0, "2001-01-01", "Structure factors")),
        header(FIRST + model(2, 1, 1, "2001-01-01", "?")),
    ],
    ids=[
        "missing",
        "empty",
        "truncated",
        "not-gzip",
        "two-blocks",
        "wrong-entry",
        "wrong-block",
        "atoms",
        "duplicate-category",
        "no-history",
        "invalid-date",
        "zero-major",
        "invalid-minor",
        "other-scope",
        "unknown-scope",
    ],
)
def test_refuse_unverifiable_content(raw):
    with pytest.raises(ConnectorError):
        rcsb.get_entry_version("4HHB", "1.0", client=Supplied(raw))


@pytest.mark.parametrize(
    "previous",
    [
        model(2, 1, 9, "2001-01-01"),
        model(1, 1, 10, "2001-01-01"),
        model(1, 1, 9, "2019-01-01"),
    ],
    ids=["duplicate-ordinal", "duplicate-version", "dates-reversed"],
)
def test_reject_inconsistent_history_even_when_last_version_matches(previous):
    with pytest.raises(ConnectorError, match="revision metadata"):
        rcsb.get_entry_version("4HHB", "1.10", client=Supplied(header(previous + LAST)))


class Response(io.BytesIO):
    status = 200
    headers = Message()


def test_record_and_replay_separate_header_directory_and_unavailable_minor(
    tmp_path, monkeypatch
):
    urls = []

    def wire(request, timeout):
        urls.append(request.full_url)
        if request.full_url == DIRECTORY:
            return Response(INDEX)
        if request.full_url == DIRECTORY + NAME:
            return Response(RAW)
        raise HTTPError(request.full_url, 404, "missing", {}, None)

    def read():
        index = rcsb.get_entry_versions("4HHB")
        entry = rcsb.get_entry_version("4HHB", "1.2", expected_sha256=SHA)
        with pytest.raises(RecordNotFoundError) as missing:
            rcsb.get_entry_version("4HHB", "1.1")
        return index, entry, missing.value

    monkeypatch.setattr(_http, "_urlopen", wire)
    archive = RetrievalArchive(tmp_path / "archive.sqlite")
    with archive.recording():
        saved = read()
    assert urls == [DIRECTORY, DIRECTORY + NAME, DIRECTORY + NAME.replace("1-2", "1-1")]
    monkeypatch.setattr(_http, "_urlopen", refuse)
    with archive.replaying():
        index, entry, missing = read()
        for result, original in zip([index, entry], saved):
            (op,) = result.pop("acquisition_trace")["records"]
            original.pop("acquisition_trace")
            assert result == original
            assert op["access"] == "replay" and op["network_attempts"] == 0
            assert op["retrieved_at"] == result["retrieved_at"]
        assert missing.acquisition_trace["records"][0]["outcome"] == "not_found"
        with pytest.raises(NotArchivedError):
            rcsb.get_entry_version("4HHB", "2.0")
        monkeypatch.setattr(_rcsb_entry, "HEADER_BYTES", 20)
        with pytest.raises(ResponseTooLargeError):
            rcsb.get_entry_version("4HHB", "1.2")


def test_limits_on_received_and_expanded_bytes(tmp_path, monkeypatch):
    archive = RetrievalArchive(tmp_path / "archive.sqlite")
    monkeypatch.setattr(_http, "_urlopen", lambda *a, **kw: Response(RAW))
    monkeypatch.setattr(_rcsb_entry, "HEADER_EXPANDED_BYTES", 100)
    with pytest.raises(ConnectorError, match="Decoded"):
        rcsb.get_entry_version("4HHB", "1.2", client=Supplied())
    monkeypatch.setattr(_rcsb_entry, "HEADER_BYTES", 100)
    monkeypatch.setattr(_rcsb_history, "INDEX_BYTES", 100)
    with archive.recording():
        with pytest.raises(ResponseTooLargeError):
            rcsb.get_entry_version("4HHB", "1.2")
        with pytest.raises(ResponseTooLargeError):
            rcsb.get_entry_versions("4HHB")
    assert archive.stats()["records"] == 0


@pytest.mark.parametrize("code", [206, 403, 503])
def test_partial_and_failed_requests_are_not_missing(monkeypatch, code):
    def wire(request, timeout):
        if code == 206:
            response = Response(RAW)
            response.status = 206
            return response
        raise HTTPError(request.full_url, code, "unavailable", {}, None)

    monkeypatch.setattr(_http, "_urlopen", wire)
    with pytest.raises(ConnectorError):
        rcsb.get_entry_version("4HHB", "1.2")


def test_example_keeps_independent_source_dates_and_all_native_references():
    example = runpy.run_path("examples/user_journeys/pdb_history.py")
    annotations, header = example["walkthrough"](ROOT)
    assert annotations[0] != annotations[1]
    assert header["history"][-1]["revision_date"] == "2023-09-13"
    assert {row["pdbx_db_accession"] for row in header["record"]["struct_ref"]} == {
        "P52270",
        "P04789",
    }


@pytest.mark.parametrize(
    "day,version,following,coverage",
    [
        ("1984-07-16", None, "1.0", "before_history"),
        ("1984-07-17", "1.0", "1.1", "on_revision_date"),
        ("2011-07-12", "1.1", "1.2", "between_revisions"),
        (date(2011, 7, 13), "1.2", "2.0", "on_revision_date"),
        ("2020-06-16", "1.2", "2.0", "between_revisions"),
        ("2020-06-17", "2.0", "3.0", "on_revision_date"),
        ("2026-08-12", "4.3", None, "on_revision_date"),
        ("2026-08-13", "4.3", None, "last_recorded"),
    ],
)
def test_as_of_uses_native_days_and_one_named_header(day, version, following, coverage):
    class Audit:
        def fetch_entry_version(self, pdb_id, pdb_revision):
            assert (pdb_id, pdb_revision) == ("4HHB", "4.3")
            return RECENT, "2026-12-12"

    result = rcsb.get_entry_as_of(
        "pdb:4hhb", day, history_revision="4.3", include_entry=False, client=Audit()
    )
    assert result["rule"] == "pdb_revision_as_of@1"
    assert result["query"]["as_of"] == str(day)
    assert result["basis"]["directory"] is None
    audit = result["basis"]["header"]
    assert audit["retrieved_at"] == "2026-12-12"
    assert audit["sha256"] == hashlib.sha256(RECENT).hexdigest()
    assert "record" not in audit
    assert result["coverage"] == coverage
    assert (result["revision"] or {}).get("version") == version
    assert (result["next_revision"] or {}).get("version") == following
    assert result["file_status"] == ("not_requested" if version else "not_applicable")
    assert result["entry"] is None


def test_as_of_selects_last_same_day_model_row_and_reuses_the_header():
    raw = header(
        LAST
        + model(3, 2, 0, "2010-01-01")
        + FIRST
        + model(4, 3, 0, "2011-01-01", "Structure factors")
    )
    calls = []

    class Audit:
        def fetch_entry_version(self, pdb_id, pdb_revision):
            calls.append((pdb_id, pdb_revision))
            return raw, None

    result = rcsb.get_entry_as_of(
        "4HHB", "2010-01-01", history_revision="2.0", client=Audit()
    )
    assert calls == [("4HHB", "2.0")]
    assert result["revision"]["ordinal"] == 3
    assert result["next_revision"] is None
    assert result["file_status"] == "verified"
    result["entry"]["history"][-1].clear()
    result["revision"].clear()
    assert result["basis"]["header"]["history"][-1]["version"] == "2.0"


@pytest.mark.parametrize("skip", [True, False])
@pytest.mark.parametrize(
    "bad",
    [
        {"as_of": None},
        {"as_of": True},
        {"as_of": "2023-02-29"},
        {"as_of": "20240101"},
        {"as_of": "2024-01-01T00:00:00Z"},
        {"as_of": datetime(2024, 1, 1)},
        {"include_entry": 1},
        {"history_revision": 1.4},
        {"history_revision": "1.4/"},
        {"identifier": "uniprot:P52270"},
    ],
)
def test_date_selection_validates_before_any_request(skip, bad):
    query = {"identifier": "1TCD", "as_of": "2024-01-01", **bad}
    with pytest.raises(ArgumentError):
        rcsb.get_entry_as_of(**query, skip_digestion=skip)


def test_as_of_preserves_an_unavailable_fixture_and_distinguishes_a_replay_gap(
    tmp_path,
):
    report = rcsb.get_entry_as_of(
        "4HHB", "2009-01-01", history_revision="1.2", client=rcsb.FixtureRCSBClient()
    )
    assert report["revision"]["version"] == "1.1"
    assert report["entry"] is None and report["file_status"] == "unavailable"
    assert [op["outcome"] for op in report["acquisition_trace"]["records"]] == [
        "received",
        "unavailable",
    ]
    with (
        RetrievalArchive(tmp_path / "empty.sqlite").replaying(),
        pytest.raises(NotArchivedError),
    ):
        rcsb.get_entry_as_of("4HHB", "2009-01-01")


def test_as_of_binds_the_whole_selected_audit_prefix():
    class Conflicting:
        def fetch_entry_version(self, pdb_id, pdb_revision):
            if pdb_revision == "2.0":
                return header(FIRST + LAST + model(3, 2, 0, "2020-01-01")), None
            assert pdb_revision == "1.10"
            return header(model(1, 1, 0, "2002-01-01") + LAST), None

    with pytest.raises(ConnectorError, match="disagrees") as error:
        rcsb.get_entry_as_of(
            "4HHB", "2019-01-01", history_revision="2.0", client=Conflicting()
        )
    assert error.value.revision_selection["entry"] is None
    assert error.value.revision_selection["file_status"] == "failed"


def test_as_of_refuses_directory_versions_absent_from_the_history():
    index = INDEX.replace(b"1-10", b"4-3").replace(b"1-2", b"3-9")
    with pytest.raises(ConnectorError, match="directory lists revisions"):
        rcsb.get_entry_as_of("4HHB", "2024-01-01", client=Supplied(RECENT, index))


def test_as_of_records_and_replays_missing_and_retained_headers(tmp_path, monkeypatch):
    tcd = BASE + "tc/pdb_00001tcd/"
    tcd_name = "pdb_00001tcd_xyz-no-atom_v1-4.xml.gz"
    tcd_raw = (ROOT / "rcsb_structural_context/rcsb_headers/1TCD.xml.gz").read_bytes()
    bodies = {
        tcd: INDEX.replace(b"hh/pdb_00004hhb/", b"tc/pdb_00001tcd/")
        .replace(b"4hhb_", b"1tcd_")
        .replace(b"1-10", b"1-4"),
        tcd + tcd_name: tcd_raw,
        DIRECTORY: INDEX.replace(b"1-10", b"4-3"),
        DIRECTORY + NAME.replace("1-2", "4-3"): RECENT,
        DIRECTORY + NAME: RAW,
    }
    missing = tcd + tcd_name.replace("1-4", "1-3")
    calls = []

    def wire(request, timeout):
        url = request.full_url
        calls.append(url)
        if url == missing:
            raise HTTPError(url, 404, "missing", {}, None)
        return Response(bodies[url])

    def ask(route):
        first = rcsb.get_entry_as_of("pdb_id:1TCD", "2024-01-01")
        second = rcsb.get_entry_as_of("4HHB", "2015-01-01")
        assert first["revision"] == {
            "ordinal": 4,
            "version": "1.3",
            "revision_date": "2023-08-09",
        }
        assert first["next_revision"]["version"] == "1.4"
        assert first["file_status"] == "not_found" and first["entry"] is None
        assert second["revision"]["version"] == "1.2"
        assert second["file_status"] == "verified"
        assert second["basis"]["header"]["version"] == "4.3"
        assert second["entry"]["sha256"] == SHA
        assert second["entry"]["history"][-1] == second["revision"]
        for result in (first, second):
            ops = result.pop("acquisition_trace")["records"]
            assert len(ops) == 3 and all(op["access"] == route for op in ops)
            assert ops[-1]["outcome"] == (
                "not_found" if result is first else "received"
            )
            if route == "replay":
                assert not any(op["network_attempts"] for op in ops)
        return first, second

    monkeypatch.setattr(_http, "_urlopen", wire)
    archive = RetrievalArchive(tmp_path / "dates.sqlite")
    with archive.recording():
        recorded = ask("network")
    assert calls == [
        tcd,
        tcd + tcd_name,
        missing,
        DIRECTORY,
        DIRECTORY + NAME.replace("1-2", "4-3"),
        DIRECTORY + NAME,
    ]
    monkeypatch.setattr(_http, "_urlopen", refuse)
    with archive.replaying():
        assert ask("replay") == recorded
        with pytest.raises(NotArchivedError) as error:
            rcsb.get_entry_as_of("1TCD", "2012-01-01")
        assert error.value.revision_selection["revision"]["version"] == "1.2"
        assert error.value.revision_selection["file_status"] == "not_queried"


def test_as_of_never_hides_a_failed_selected_request(monkeypatch):
    def wire(request, timeout):
        if request.full_url == DIRECTORY + NAME:
            return Response(RAW)
        raise HTTPError(request.full_url, 503, "service unavailable", {}, None)

    monkeypatch.setattr(_http, "_urlopen", wire)
    with pytest.raises(ConnectorError, match="503") as error:
        rcsb.get_entry_as_of("4HHB", "2009-01-01", history_revision="1.2")
    assert error.value.revision_selection["file_status"] == "failed"
    assert error.value.revision_selection["revision"]["version"] == "1.1"
