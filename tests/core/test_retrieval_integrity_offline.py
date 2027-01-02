"""The retained response and its acquisition metadata share one identity (#20)."""

import sqlite3
from contextlib import closing
from datetime import timedelta

import pytest

from sabueso import RetrievalArchive
from sabueso.core.errors import ResponseTooLargeError, StorageError
from sabueso.tools.db import _archive

URL = "https://example.invalid/record"
WHEN = "2026-12-01T00:00:00+00:00"
LATER = "2026-12-02T00:00:00+00:00"


def put(archive, when=WHEN, *, url=URL, body=b"example"):
    return archive.record("GET", url, None, 200, {}, body, retrieved_at=when)


def change(archive, ref, field, value):
    with closing(sqlite3.connect(archive.path)) as conn, conn:
        conn.execute(f"UPDATE retrievals SET {field}=? WHERE ref=?", (value, ref))


@pytest.fixture
def archive(tmp_path):
    return RetrievalArchive(tmp_path / "synthetic.sqlite")


@pytest.mark.parametrize(
    "field,value",
    [
        ("method", "POST"),
        ("url", URL + "/other"),
        ("request_hash", "sha256:different"),
        ("status", 404),
        ("headers", '{"Last-Modified":"another time"}'),
        ("headers", "not JSON"),
        ("retrieved_at", LATER),
    ],
)
def test_record_identity_covers_metadata(archive, field, value):
    ref = put(archive)["ref"]
    change(archive, ref, field, value)
    with pytest.raises(StorageError):
        archive.get(ref)


def test_changing_body_and_its_valid_hash_still_changes_the_record(archive):
    first = put(archive)
    second = put(archive, LATER, body=b"different")
    change(archive, first["ref"], "content_hash", second["content_hash"])
    with pytest.raises(StorageError):
        archive.get(first["ref"])


@pytest.mark.parametrize("budget", [None, 7])
@pytest.mark.parametrize("damage", ["truncated", "invalid", "extra"])
def test_damaged_compressed_response_is_a_storage_error(archive, budget, damage):
    ref = put(archive)["ref"]
    with closing(sqlite3.connect(archive.path)) as conn, conn:
        body = conn.execute("SELECT body FROM contents").fetchone()[0]
        broken = {"truncated": body[:-1], "invalid": b"not zlib", "extra": body + b"x"}
        conn.execute("UPDATE contents SET body=?", (broken[damage],))
    with pytest.raises(StorageError, match="compressed response"):
        archive.get(ref, max_response_bytes=budget)


def test_reuse_checks_even_a_stale_timestamp_before_treating_it_as_a_miss(archive):
    first = put(archive)
    change(archive, first["ref"], "retrieved_at", "2001-01-01T00:00:00+00:00")
    with pytest.raises(StorageError):
        archive.find("GET", URL, None, max_age=timedelta(days=1))


def test_planned_replay_does_not_advance_on_failure_or_oversize(archive):
    first, second = put(archive), put(archive, LATER)
    assert first["content_hash"] == second["content_hash"]
    assert first["ref"] != second["ref"]
    with archive.replaying(of={"records": [first, second]}):
        mode = _archive.active()
        change(archive, first["ref"], "retrieved_at", LATER)
        with pytest.raises(StorageError):
            mode.read_planned("GET", URL, None, 32)
        change(archive, first["ref"], "retrieved_at", WHEN)
        with pytest.raises(ResponseTooLargeError):
            mode.read_planned("GET", URL, None, 1)
        assert mode.read_planned("GET", URL, None, 7)["retrieved_at"] == WHEN
        assert mode.read_planned("GET", URL, None, 7)["retrieved_at"] == LATER


def test_replay_checks_that_the_pinned_record_matches_the_request(archive):
    other = put(archive, url=URL + "/other")
    with archive.replaying(of={"records": [{**other, "url": URL}]}):
        with pytest.raises(StorageError):
            _archive.active().read_planned("GET", URL, None, None)


def test_original_reference_and_separate_attribution_survive(archive):
    ref = put(archive)["ref"]
    assert (
        ref
        == "sabueso:retrieval:sha256:34c44a87c4206bc8adaf28cbbe542cde139c316391ebecb04d101a2013e9c56a"
    )
    change(archive, ref, "source", "UniProt")
    original = archive.get(ref)
    assert original["content"] == b"example" and original["source"] == "UniProt"
