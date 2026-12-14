"""Independent release coverage for the two ends of one cross-reference."""

import io
import runpy
from datetime import date, datetime
from email.message import Message
from pathlib import Path
from urllib.error import HTTPError

import pytest

import sabueso as sab
from sabueso.core.errors import ArgumentError, ConnectorError, NotArchivedError
from sabueso.tools import history
from sabueso.tools.db import _http, rcsb, uniprot

ROOT = Path("temp_data")
DAYS = {"before": "2026-09-01", "after": "2026-09-02"}


def refuse(*args, **kwargs):
    pytest.fail("Unexpected provider request")


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(_http, "_urlopen", refuse)
    monkeypatch.setattr(_http, "RETRIES", 0)


def test_both_histories_keep_native_readings_and_different_coverage():
    example = runpy.run_path("examples/user_journeys/pdb_history.py")
    report = example["compare_both"](ROOT)
    assert report["rule"] == "uniprot_pdb_reference_history@1"
    assert report["query"] == {
        "accession": "P52270",
        "pdb_id": "3Q37",
        "history_revision": "1.3",
        **DAYS,
    }
    assert [op["operation"] for op in report["acquisition_trace"]["records"]] == [
        "entry_versions",
        "entry_version",
        "entry_version",
        "entry_version",
    ]
    separate = {
        "uniprot": uniprot.compare_annotation(
            "P52270",
            "pdb_chains",
            pdb_id="3Q37",
            client=uniprot.FixtureUniProtClient(),
            **DAYS,
        ),
        "pdb": rcsb.compare_annotation(
            "3Q37",
            "reference_segments",
            accession="P52270",
            history_revision="1.3",
            client=rcsb.FixtureRCSBClient(),
            **DAYS,
        ),
    }
    for source, native in separate.items():
        native.pop("acquisition_trace")
        assert report[source] == native
    assert "value_changed" not in report
    assert report["uniprot"]["value_changed"] is True
    assert report["pdb"]["value_changed"] is None
    assert report["pdb"]["reason"] == "date_outside_history"
    for side, version in (("before", 119), ("after", 120)):
        assert report["uniprot"][side]["revision"]["version"] == version
        reading = report["pdb"][side]
        assert reading["coverage"] == "last_recorded"
        assert reading["revision"]["revision_date"] == "2023-09-13"
        assert len(reading["source_assertions"]) == 10
        assert len(reading["value"]) == 8


def test_missing_unisave_fixture_preserves_the_deposited_change():
    report = history.compare_reference(
        "p69905",
        "pdb_id:4hhb",
        before=date(2020, 6, 16),
        after="2020-06-17",
        history_revision="2.0",
        uniprot_client=uniprot.FixtureUniProtClient(),
        rcsb_client=rcsb.FixtureRCSBClient(),
    )
    assert report["query"]["before"] == "2020-06-16"
    assert report["query"]["pdb_id"] == "4HHB"
    assert report["query"]["accession"] == "P69905"
    assert report["uniprot"] == {
        "before": None,
        "after": None,
        "value_changed": None,
        "reason": "history_unavailable",
    }
    assert report["pdb"]["value_changed"] is True
    assert report["acquisition_trace"]["records"][0]["outcome"] == "unavailable"


def test_missing_selected_file_keeps_the_revision_and_same_day_reuses_requests():
    report = history.compare_reference(
        "P52270",
        "3Q37",
        before="2023-09-13",
        after="2023-09-13",
        history_revision="1.3",
        uniprot_client=uniprot.FixtureUniProtClient(),
        rcsb_client=rcsb.FixtureRCSBClient(),
    )
    assert report["uniprot"]["reason"] == "two_known_values_required"
    for side in ("before", "after"):
        assert report["uniprot"][side]["revision"]["version"] == 115
        assert report["uniprot"][side]["file_status"] == "unavailable"
    assert report["pdb"]["value_changed"] is False
    assert len(report["acquisition_trace"]["records"]) == 3


@pytest.mark.parametrize("code", [404, 503])
def test_missing_pdb_history_and_failed_requests_are_distinct(code, monkeypatch):
    def wire(request, timeout):
        raise HTTPError(request.full_url, code, "unavailable", {}, None)

    monkeypatch.setattr(_http, "_urlopen", wire)
    options = dict(uniprot_client=uniprot.FixtureUniProtClient(), **DAYS)
    if code == 503:
        with pytest.raises(ConnectorError, match="503"):
            history.compare_reference("P52270", "3Q37", **options)
        return
    report = history.compare_reference("P52270", "3Q37", **options)
    assert report["uniprot"]["value_changed"] is True
    assert report["pdb"]["reason"] == "history_not_found"
    assert report["pdb"]["value_changed"] is None
    assert len(report["acquisition_trace"]["records"]) == 4


@pytest.mark.parametrize("skip", [False, True])
@pytest.mark.parametrize(
    "invalid",
    [
        {"accession": "P52270-1"},
        {"pdb_id": "3Q37:A"},
        {"pdb_id": None},
        {"before": datetime(2026, 9, 1)},
        {"after": "2026-08-31"},
        {"history_revision": "latest"},
        {"rcsb_client": "rcsb"},
        {"uniprot_client": "url"},
    ],
)
def test_validate_both_queries_before_first_request(skip, invalid):
    query = {"accession": "P52270", "pdb_id": "3Q37", **DAYS, **invalid}
    with pytest.raises(ArgumentError):
        history.compare_reference(**query, skip_digestion=skip)


def test_ordinary_deck_and_sequence_need_no_archive(monkeypatch):
    proteins = uniprot.FixtureUniProtClient()
    deposits = rcsb.FixtureRCSBClient(ROOT / "rcsb_structural_context")
    for client in (proteins, deposits):
        monkeypatch.setattr(client, "fetch_entry_versions", refuse)
        monkeypatch.setattr(client, "fetch_entry_version", refuse)
    deck = sab.get_deck("1TCD", uniprot_client=proteins, rcsb_client=deposits)
    (sequence,) = deck.proteins.canonical_sequence()
    assert len(sequence) == 251
    assert deck.get(canonical_sequence=True) == [sequence, None]


def test_one_recording_replays_both_providers_and_refuses_a_missing_audit(
    tmp_path, monkeypatch
):
    class Response(io.BytesIO):
        status = 200

    base = "https://rest.uniprot.org/unisave/P52270?format="
    pdb_url = (
        "https://files-versioned.rcsb.org/pdb_versioned/data/entries/q3/pdb_00003q37/"
    )
    name = "pdb_00003q37_xyz-no-atom_v1-3.xml.gz"
    payloads = {
        base + "json": ROOT / "unisave/P52270.json",
        base + "txt&versions=119": ROOT / "unisave/P52270.v119.txt",
        base + "txt&versions=120": ROOT / "unisave/P52270.v120.txt",
        pdb_url + name: ROOT / "rcsb_versions" / name,
    }
    calls = []

    def wire(request, timeout):
        url = request.full_url
        calls.append(url)
        response = Response(payloads[url].read_bytes())
        response.headers = Message()
        if url == base + "json":
            response.headers["Content-Type"] = "application/json"
        return response

    def compare(revision):
        return history.compare_reference(
            "P52270", "3Q37", history_revision=revision, **DAYS
        )

    monkeypatch.setattr(_http, "_urlopen", wire)
    archive = sab.RetrievalArchive(tmp_path / "both.sqlite")
    with archive.recording():
        original = compare("1.3")
    assert calls == list(payloads)
    assert len(original.pop("acquisition_trace")["records"]) == 4
    monkeypatch.setattr(_http, "_urlopen", refuse)
    with archive.replaying():
        replay = compare("1.3")
        ops = replay.pop("acquisition_trace")["records"]
        assert replay == original
        assert len(ops) == 4
        assert all(
            op["access"] == "replay" and op["network_attempts"] == 0 for op in ops
        )
        with pytest.raises(NotArchivedError):
            compare("1.2")
