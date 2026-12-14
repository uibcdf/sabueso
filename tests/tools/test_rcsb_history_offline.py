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


SEGMENT_DAYS = {"before": "2020-06-16", "after": "2020-06-17"}
SECOND_SHA = "6d049b35cba4c4ab2db441dc4baeb801056d44873b2f558636373f07bfbd40fa"


def test_original_reference_shift_is_distinct_from_entity_and_author_numbering():
    example = runpy.run_path("examples/user_journeys/pdb_history.py")
    result = example["compare"](ROOT)
    assert result["rule"] == "pdb_reference_segments_comparison@1"
    assert result["query"] == {
        "pdb_id": "4HHB",
        "annotation": "reference_segments",
        "database": "UNP",
        "accession": "P69905",
        "history_revision": "2.0",
        **SEGMENT_DAYS,
    }
    assert result["value_changed"] is True and result["reason"] is None
    ops = result["acquisition_trace"]["records"]
    assert [op["query"]["pdb_revision"] for op in ops] == ["2.0", "1.2"]
    assert all(op["access"] == "fixture" for op in ops)
    for key, version, sha, start in (
        ("before", "1.2", SHA, 1),
        ("after", "2.0", SECOND_SHA, 2),
    ):
        reading = result[key]
        assert reading["revision"]["version"] == version
        assert reading["basis"]["header"]["sha256"] == SECOND_SHA
        assert reading["entry"]["sha256"] == sha
        assert reading["status"] == "known"
        assert [s["pdbx_strand_id"] for s in reading["value"]] == ["A", "C"]
        for span in reading["value"]:
            assert (span["seq_align_beg"], span["seq_align_end"]) == (1, 141)
            assert (
                span["pdbx_auth_seq_align_beg"],
                span["pdbx_auth_seq_align_end"],
            ) == ("1", "141")
            assert (span["db_align_beg"], span["db_align_end"]) == (start, 140 + start)
        facts = reading["source_assertions"]
        assert [f["source_metadata"]["record_path"] for f in facts] == [
            ["struct_ref", 0],
            ["struct_ref_seq", 0],
            ["struct_ref_seq", 2],
        ]
        for fact in facts:
            meta = fact["source_metadata"]
            category, index = meta["record_path"]
            assert fact["subject_ref"] == "pdb:4HHB"
            assert fact["source"]["name"] == "RCSB PDB"
            assert fact["source"]["version"] == meta["entry_revision"] == version
            assert meta["url"] == reading["entry"]["url"]
            assert meta["document_sha256"] == sha
            assert meta["xml_sha256"] == reading["entry"]["xml_sha256"]
            assert fact["asserted_value"] == reading["entry"]["record"][category][index]
            assert fact["asserted_value"]["pdbx_db_accession"] == "P69905"


def test_segment_comparison_keeps_each_accession_and_disjoint_range_separate():
    report = rcsb.compare_annotation(
        "pdb_id:3q37",
        "reference_segments",
        accession="p52270",
        before="2023-09-13",
        after=date(2023, 9, 13),
        history_revision="1.3",
        client=rcsb.FixtureRCSBClient(),
    )
    assert report["value_changed"] is False
    assert len(report["acquisition_trace"]["records"]) == 1
    a, b = report["before"], report["after"]
    assert a["value"] == b["value"]
    assert [
        (s["pdbx_strand_id"], s["db_align_beg"], s["db_align_end"]) for s in a["value"]
    ] == [
        (chain, start, end) for chain in "ABCD" for start, end in ((35, 90), (121, 251))
    ]
    assert [
        fact["source_metadata"]["record_path"] for fact in a["source_assertions"]
    ] == [
        ["struct_ref", 1],
        ["struct_ref", 3],
        *[["struct_ref_seq", index] for index in range(1, 16, 2)],
    ]
    assert all(
        f["asserted_value"]["pdbx_db_accession"] == "P52270"
        for f in a["source_assertions"]
    )
    a["source_assertions"][0]["asserted_value"].clear()
    assert a["entry"]["record"]["struct_ref"][1]["pdbx_db_accession"] == "P52270"
    a["entry"]["record"].clear()
    a["value"].clear()
    assert len(b["value"]) == 8 and b["entry"]["record"]["struct_ref"]
    assert b["source_assertions"][0]["asserted_value"]["pdbx_db_accession"] == "P52270"


@pytest.mark.parametrize("skip", [False, True])
def test_pdb_comparison_refuses_unknown_scope_and_noncalendar_limits_before_acquisition(
    skip,
):
    client = rcsb.FixtureRCSBClient()
    client.fetch_entry_versions = client.fetch_entry_version = refuse
    query = {
        "identifier": "4HHB",
        "accession": "P69905",
        "annotation": "reference_segments",
        **SEGMENT_DAYS,
    }
    for bad in (
        {"before": None},
        {"before": True},
        {"before": 12},
        {"before": datetime(2020, 6, 16)},
        {"before": "2020-06-18"},
        {"after": "20200617"},
        {"after": "2020-02-31"},
        {"accession": "P69905-1"},
        {"accession": "P69905/"},
        {"accession": None},
        {"accession": "HBA_HUMAN"},
        {"identifier": "P69905"},
        {"annotation": "pdb_chains"},
        {"annotation": "canonical_sequence"},
        {"annotation": []},
        {"history_revision": "1.02"},
    ):
        with pytest.raises(ArgumentError):
            rcsb.compare_annotation(
                **{**query, **bad}, client=client, skip_digestion=skip
            )


def test_reference_boundaries_and_missing_header_keep_their_own_status():
    client = rcsb.FixtureRCSBClient()
    for day, coverage, status in (
        ("1980-01-01", "before_history", "not_applicable"),
        ("2009-01-01", "between_revisions", "unavailable"),
        ("2020-06-18", "last_recorded", "verified"),
    ):
        days = sorted((day, "2020-06-17"))
        report = rcsb.compare_annotation(
            "4HHB",
            "reference_segments",
            accession="P69905",
            before=days[0],
            after=days[1],
            history_revision="2.0",
            client=client,
        )
        side = report["before" if day == days[0] else "after"]
        assert side["coverage"] == coverage and side["file_status"] == status
        assert report["value_changed"] is None
        if status == "verified":
            assert (
                side["status"] == "known" and side["value"] == report["before"]["value"]
            )
        else:
            assert side["status"] == "unknown" and side["value"] is None
            assert side["source_assertions"] == []
    missing = rcsb.compare_annotation(
        "4HHB",
        "reference_segments",
        accession="P52270",
        **SEGMENT_DAYS,
        history_revision="2.0",
        client=client,
    )
    assert missing["value_changed"] is None
    assert missing["reason"] == "two_known_values_required"
    assert missing["before"]["status"] == missing["after"]["status"] == "not_stated"


def test_replay_of_unavailable_1tcd_never_uses_the_14_mapping_for_13(
    tmp_path, monkeypatch
):
    tcd = BASE + "tc/pdb_00001tcd/"
    missing = tcd + "pdb_00001tcd_xyz-no-atom_v1-3.xml.gz"
    exact = missing.replace("1-3", "1-4")
    raw = (ROOT / "rcsb_structural_context/rcsb_headers/1TCD.xml.gz").read_bytes()
    calls = []

    def wire(req, timeout):
        calls.append(req.full_url)
        if req.full_url == missing:
            raise HTTPError(missing, 404, "missing", {}, None)
        assert req.full_url == exact
        return Response(raw)

    def compare():
        return rcsb.compare_annotation(
            "1TCD",
            "reference_segments",
            accession="P52270",
            before="2024-01-01",
            after="2024-05-22",
            history_revision="1.4",
        )

    archive = RetrievalArchive(tmp_path / "segments.sqlite")
    monkeypatch.setattr(_http, "_urlopen", wire)
    with archive.recording():
        original = compare()
    assert calls == [exact, missing]
    assert original["value_changed"] is None
    assert original["before"]["revision"]["version"] == "1.3"
    assert original["before"]["file_status"] == "not_found"
    assert (
        original["before"]["entry"] is None
        and original["before"]["source_assertions"] == []
    )
    assert original["after"]["status"] == "known"
    assert [
        (s["seq_align_beg"], s["db_align_beg"]) for s in original["after"]["value"]
    ] == [(1, 3), (1, 3)]
    monkeypatch.setattr(_http, "_urlopen", refuse)
    with archive.replaying():
        replay = compare()
        original.pop("acquisition_trace")
        ops = replay.pop("acquisition_trace")["records"]
        assert original == replay
        assert len(ops) == 2 and all(
            op["access"] == "replay" and op["network_attempts"] == 0 for op in ops
        )
        with pytest.raises(NotArchivedError) as err:
            rcsb.compare_annotation(
                "1TCD",
                "reference_segments",
                accession="P52270",
                before="2015-01-01",
                after="2024-05-22",
                history_revision="1.4",
            )
        assert err.value.revision_selection["file_status"] == "not_queried"


def _reference_xml(ref="1", extra=""):
    return (
        f'<struct_ref id="{ref}"><db_name>UNP</db_name><entity_id>1</entity_id>'
        f"<pdbx_db_accession>P69905</pdbx_db_accession>{extra}</struct_ref>"
    )


def _span_xml(chain="A", align="1", ref="1", extra=""):
    return (
        f'<struct_ref_seq align_id="{align}"><ref_id>{ref}</ref_id>'
        "<pdbx_PDB_id_code>4HHB</pdbx_PDB_id_code><pdbx_db_accession>P69905</pdbx_db_accession>"
        f"<pdbx_strand_id>{chain}</pdbx_strand_id>"
        "<seq_align_beg>1</seq_align_beg><seq_align_end>4</seq_align_end>"
        "<pdbx_auth_seq_align_beg>-1</pdbx_auth_seq_align_beg><pdbx_auth_seq_align_end>2</pdbx_auth_seq_align_end>"
        f"<db_align_beg>2</db_align_beg><db_align_end>5</db_align_end>{extra}</struct_ref_seq>"
    )


def _segment_pair(reference, spans):
    def tables(parent, rows):
        return (
            f"<struct_refCategory>{parent}</struct_refCategory>"
            f"<struct_ref_seqCategory>{rows}</struct_ref_seqCategory>"
        )

    class Pair:
        def fetch_entry_version(self, pdb_id, pdb_revision):
            assert pdb_id == "4HHB"
            if pdb_revision == "1.10":
                return header(FIRST + LAST, extra=tables(reference, spans)), None
            assert pdb_revision == "1.0"
            return header(
                FIRST, extra=tables(_reference_xml(), _span_xml() + _span_xml("B", "2"))
            ), None

    return rcsb.compare_annotation(
        "pdb:4hhb",
        "reference_segments",
        accession="P69905",
        before="2001-01-01",
        after="2010-01-01",
        history_revision="1.10",
        client=Pair(),
    )


def test_reference_ids_and_row_order_are_locators_not_changes():
    rows = _span_xml("B", "9", "5") + _span_xml("A", "8", "5")
    result = _segment_pair(_reference_xml("5"), rows)
    assert result["value_changed"] is False
    assert result["before"]["source_assertions"] != result["after"]["source_assertions"]
    assert result["after"]["value"][0]["pdbx_auth_seq_align_beg"] == "-1"
    assert result["after"]["source_assertions"][1]["asserted_value"]["align_id"] == "9"


@pytest.mark.parametrize(
    "field", ["pdbx_seq_align_beg_ins_code", "pdbx_db_align_end_ins_code"]
)
def test_insertion_codes_on_distinct_axes_survive(field):
    report = _segment_pair(
        _reference_xml(), _span_xml(extra=f"<{field}>a</{field}>") + _span_xml("B", "2")
    )
    assert report["value_changed"] is True
    assert report["after"]["value"][0][field] == "a"


@pytest.mark.parametrize(
    "ref,rows,status",
    [
        (_reference_xml(), "", "incomplete"),
        (_reference_xml() + _reference_xml("2"), _span_xml(), "incomplete"),
        (
            _reference_xml(),
            _span_xml()
            + _span_xml("B", "2").replace("<db_align_end>5</db_align_end>", ""),
            "incomplete",
        ),
        (_reference_xml(), _span_xml("?"), "incomplete"),
        (
            _reference_xml(),
            _span_xml(
                extra="<pdbx_db_align_end_ins_code>?</pdbx_db_align_end_ins_code>"
            ),
            "incomplete",
        ),
        (
            _reference_xml(extra="<pdbx_db_isoform>P69905-2</pdbx_db_isoform>"),
            _span_xml(),
            "not_stated",
        ),
        (_reference_xml().replace("UNP", "PDB"), _span_xml(), "not_stated"),
    ],
)
def test_incomplete_and_foreign_scope_never_equal_an_empty_mapping(ref, rows, status):
    report = _segment_pair(ref, rows)
    assert report["after"]["status"] == status
    assert report["after"]["value"] is report["value_changed"] is None
    assert bool(report["after"]["source_assertions"]) == (status == "incomplete")


@pytest.mark.parametrize(
    "ref,rows",
    [
        (_reference_xml() * 2, _span_xml()),
        (_reference_xml(), _span_xml() * 2),
        (_reference_xml(), _span_xml(ref="2")),
        (_reference_xml(), _span_xml().replace("P69905", "P68871")),
        (_reference_xml(), _span_xml().replace("4HHB", "1TCD")),
        (_reference_xml(), _span_xml().replace("2</db_align_beg>", "6</db_align_beg>")),
        (_reference_xml(), _span_xml().replace("2</db_align_beg>", "x</db_align_beg>")),
        (_reference_xml(), _span_xml(extra="<seq_align_end>4</seq_align_end>")),
    ],
)
def test_inconsistent_or_malformed_alignment_is_a_connector_failure(ref, rows):
    with pytest.raises(ConnectorError):
        _segment_pair(ref, rows)
