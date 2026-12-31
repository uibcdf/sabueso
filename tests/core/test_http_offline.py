"""The shared network access of source clients (#86): one user agent, and retries only
for transient failures."""

from __future__ import annotations

import ast
import io
import zlib
from contextlib import nullcontext
from datetime import timedelta
from email.message import Message
from http.client import IncompleteRead
from pathlib import Path
from urllib.error import HTTPError, URLError

import pytest

from sabueso import RetrievalArchive
from sabueso.core.errors import ResponseTooLargeError
from sabueso.tools.db import _archive, _http, uniprot

DB = Path(_http.__file__).parent


def _http_error(code, retry_after=None):
    headers = Message()
    if retry_after is not None:
        headers["Retry-After"] = retry_after
    return HTTPError("https://example.org", code, "status", headers, None)


def _opener(outcomes, seen):
    def fake(request, timeout):
        seen.append(request)
        outcome = outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    return fake


def test_every_client_reaches_the_network_through_http():
    for path in DB.glob("*.py"):
        if path.name == "_http.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module == "urllib.request":
                names = {alias.name for alias in node.names}
                assert "urlopen" not in names, path.name


def test_requests_name_sabueso(monkeypatch):
    seen = []
    monkeypatch.setattr(_http, "_urlopen", _opener(["ok"], seen))
    assert _http.urlopen("https://example.org/x") == "ok"
    assert seen[0].get_header("User-agent").startswith("Sabueso/")


def test_transient_failures_are_retried_with_backoff(monkeypatch):
    seen, waits = [], []
    outcomes = [_http_error(503), _http_error(429, "3"), "ok"]
    monkeypatch.setattr(_http, "_urlopen", _opener(outcomes, seen))
    assert _http.urlopen("https://example.org/x", sleep=waits.append) == "ok"
    assert len(seen) == 3
    assert waits == [_http.BACKOFF, 3.0]  # Retry-After is honoured


def test_retries_are_bounded(monkeypatch):
    seen = []
    outcomes = [_http_error(502) for _ in range(_http.RETRIES + 1)]
    monkeypatch.setattr(_http, "_urlopen", _opener(outcomes, seen))
    with pytest.raises(HTTPError) as caught:
        _http.urlopen("https://example.org/x", sleep=lambda s: None)
    caught.value.close()
    assert len(seen) == _http.RETRIES + 1


@pytest.mark.parametrize(
    "status",
    [404, 400, None],
    ids=["not-found", "bad-request", "timeout"],
)
def test_other_failures_reach_the_client_at_once(monkeypatch, status):
    error = _http_error(status) if status else URLError(TimeoutError("timed out"))
    seen = []
    monkeypatch.setattr(_http, "_urlopen", _opener([error], seen))
    with pytest.raises(URLError):
        _http.urlopen("https://example.org/x", sleep=lambda s: None)
    if isinstance(error, HTTPError):
        error.close()
    assert len(seen) == 1


def test_a_refused_connection_is_retried(monkeypatch):
    seen = []
    outcomes = [URLError(ConnectionRefusedError("refused")), "ok"]
    monkeypatch.setattr(_http, "_urlopen", _opener(outcomes, seen))
    assert _http.urlopen("https://example.org/x", sleep=lambda s: None) == "ok"


def test_a_server_error_is_retried(monkeypatch):
    # ChEMBL's document endpoint answered 500 once on 2026-10-01, then normally (#97).
    seen = []
    outcomes = [_http_error(500), "ok"]
    monkeypatch.setattr(_http, "_urlopen", _opener(outcomes, seen))
    assert _http.urlopen("https://example.org/x", sleep=lambda s: None) == "ok"
    assert len(seen) == 2


# --- Unreadable answers, and retries recorded (#97) -----------------------------------


def test_an_unreadable_json_answer_is_asked_again(monkeypatch):
    # BindingDB answered a 200 whose body was not JSON, then 17 records (#97).
    seen = []
    outcomes = [_Response(b"<html>busy</html>"), _Response(b'{"records": []}')]
    monkeypatch.setattr(_http, "_urlopen", _opener(outcomes, seen))
    with _http.noting_retries() as noted:
        _http.stamp("BindingDB")
        answer = _http.urlopen(
            "https://example.org/x", sleep=lambda s: None, expect_json=True
        )
    assert answer.read() == b'{"records": []}'
    assert len(seen) == 2
    assert noted == [
        {
            "source": "BindingDB",
            "reason": "unreadable_body",
            "url": "https://example.org/x",
        }
    ]


def test_a_body_unreadable_every_time_reaches_the_client(monkeypatch):
    seen = []
    outcomes = [_Response(b"")] * (_http.RETRIES + 1)
    monkeypatch.setattr(_http, "_urlopen", _opener(outcomes, seen))
    answer = _http.urlopen(
        "https://example.org/x", sleep=lambda s: None, expect_json=True
    )
    assert answer.read() == b""  # the client reads it, and reports its error
    assert len(seen) == _http.RETRIES + 1


def test_without_expect_json_a_text_answer_is_not_asked_again(monkeypatch):
    seen = []
    monkeypatch.setattr(_http, "_urlopen", _opener([_Response(b"Release 97")], seen))
    assert _http.urlopen("https://example.org/version").read() == b"Release 97"
    assert len(seen) == 1


@pytest.mark.parametrize("status,attempts", [(200, 1), (204, _http.RETRIES + 1)])
def test_source_declared_empty_body_opt_in_accepts_only_http_200(
    monkeypatch, status, attempts
):
    seen = []
    monkeypatch.setattr(
        _http, "_urlopen", _opener([_Response(b"", status=status)] * attempts, seen)
    )
    answer = _http.urlopen(
        "https://example.org/x",
        sleep=lambda s: None,
        expect_json=True,
        allow_empty_body=True,
    )
    assert answer.read() == b"" and len(seen) == attempts


def test_retries_are_summarized_per_source_and_reason(monkeypatch):
    outcomes = [_http_error(502), _http_error(502), "ok", _http_error(500), "ok"]
    monkeypatch.setattr(_http, "_urlopen", _opener(outcomes, []))
    with _http.noting_retries() as noted:
        _http.stamp("OMA")
        _http.urlopen("https://example.org/a", sleep=lambda s: None)
        _http.stamp("ChEMBL")
        _http.urlopen("https://example.org/b", sleep=lambda s: None)
    assert _http.retries_summary(noted) == [
        {"source": "ChEMBL", "reason": "HTTP 500", "count": 1},
        {"source": "OMA", "reason": "HTTP 502", "count": 2},
    ]


# --- Many requests to one service (#98) ------------------------------------------------


def test_gather_keeps_the_order_and_each_failure_is_its_own():
    from sabueso.core.errors import ConnectorError, RecordNotFoundError

    def call(item):
        if item == "missing":
            raise RecordNotFoundError("no such record")
        if item == "broken":
            raise ConnectorError("down")
        return item.upper()

    items = ["a", "missing", "b", "broken", "c"]
    answers = _http.gather(
        call, items, workers=3, expected=(RecordNotFoundError, ConnectorError)
    )
    assert [item for item, _ in answers] == items
    assert [a for _, a in answers][::2] == ["A", "B", "C"]
    assert isinstance(answers[1][1], RecordNotFoundError)
    assert isinstance(answers[3][1], ConnectorError)


def test_gather_raises_a_fault_that_is_not_a_source_answer():
    def call(item):
        raise KeyError(item)

    with pytest.raises(KeyError):
        _http.gather(call, ["a", "b"], workers=2, expected=(ValueError,))


def test_pace_spaces_the_start_of_requests():
    now, slept = [0.0], []

    def sleep(seconds):
        slept.append(round(seconds, 6))
        now[0] += seconds

    pace = _http.Pace(5.0, sleep=sleep, clock=lambda: now[0])
    for _ in range(4):
        pace.wait()
    assert slept == [0.2, 0.2, 0.2]


# --- What was downloaded: the retrieval archive (#100) ---------------------------------


class _Response:
    def __init__(self, body, status=200, headers=None):
        self.body, self.status = body, status
        self.headers = Message()
        for k, v in (headers or {}).items():
            self.headers[k] = v

    def read(self, *_):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return None


@pytest.mark.parametrize("status", [429, 500, 502, 503, 504])
def test_reuse_recovers_from_server_errors_and_respects_throttling(
    tmp_path, monkeypatch, status
):
    url = "https://example.org/record"
    archive = RetrievalArchive(tmp_path / "responses.db")
    failure = archive.record("GET", url, None, status, {}, b"original")
    seen = []
    monkeypatch.setattr(_http, "_urlopen", _opener([_Response(b"recovered")], seen))
    with archive.reusing(timedelta(hours=1)):
        if status == 429:
            with pytest.raises(HTTPError) as error:
                _http.urlopen(url)
            with error.value as response:
                assert response.code == 429
            assert not seen
        else:
            for _ in range(2):
                with _http.urlopen(url) as response:
                    assert response.read() == b"recovered"
            assert len(seen) == 1
    with archive.replaying(of={"records": [failure]}):
        with pytest.raises(HTTPError) as error:
            _http.urlopen(url)
        with error.value as response:
            assert response.code == status and response.read() == b"original"


class _SizedResponse(io.BytesIO):
    def __init__(self, body, status=200, length=None):
        super().__init__(body)
        self.status, self.length = status, length
        self.headers = Message()
        self.read_sizes = []

    def read(self, size):
        self.read_sizes.append(size)
        return super().read(size)


def test_json_records_and_returns_the_complete_body_exactly_at_the_limit(
    tmp_path, monkeypatch
):
    payload = b'{"present": true}'
    response = _SizedResponse(payload, length=len(payload))
    monkeypatch.setattr(_http, "_urlopen", _opener([response], []))
    archive = RetrievalArchive(tmp_path / "archive.db")
    with archive.recording(), _http.json_response_budget(len(payload)):
        assert _http.urlopen("https://example.org", expect_json=True).read() == payload
    assert response.closed and response.read_sizes == [len(payload) + 1]
    assert archive.find("GET", "https://example.org", None)["content"] == payload


def test_bounded_json_can_leave_body_validation_to_the_source(monkeypatch):
    complete = _SizedResponse(b"", status=204)
    oversized = _SizedResponse(b"{}")
    monkeypatch.setattr(_http, "_urlopen", _opener([complete, oversized], []))
    with _http.json_response_budget(1):
        answer = _http.urlopen(
            "https://example.org", bounded_json=True, sleep=pytest.fail
        )
        assert answer.status == 204 and answer.read() == b""
        with pytest.raises(ResponseTooLargeError):
            _http.urlopen("https://example.org", bounded_json=True, sleep=pytest.fail)
    assert complete.closed and oversized.closed


@pytest.mark.parametrize("status", [200, 404])
@pytest.mark.parametrize("recording", [False, True])
@pytest.mark.parametrize("has_length", [False, True])
def test_json_refuses_oversize_bodies_before_schema_and_archive(
    tmp_path, monkeypatch, status, recording, has_length
):
    body = b'{"entry": "value"}'
    response = _SizedResponse(body, status, length=len(body) if has_length else None)
    wire = (
        response
        if status == 200
        else HTTPError(
            "https://example.org", status, "missing", response.headers, response
        )
    )
    requests = []
    monkeypatch.setattr(_http, "_urlopen", _opener([wire], requests))
    monkeypatch.setattr(_http, "DEFAULT_JSON_RESPONSE_BYTES", 8)
    archive = RetrievalArchive(tmp_path / "archive.db")
    mode = archive.recording() if recording else nullcontext()
    with mode, _archive.collecting() as archived, _http.observing_requests() as trace:
        with pytest.raises(ResponseTooLargeError) as caught:
            _http.urlopen("https://example.org", expect_json=True, sleep=pytest.fail)
    assert (caught.value.limit, caught.value.status) == (8, status)
    assert response.closed and response.read_sizes == ([] if has_length else [9])
    assert len(requests) == 1 and len(trace) == 1
    assert trace[0]["outcome"] == "failed" and trace[0]["status"] == status
    assert trace[0]["response_budget_bytes"] == 8
    assert "response_sha256" not in trace[0] and "retrieval_ref" not in trace[0]
    assert archived == [] and archive.stats()["records"] == 0


def test_fixed_length_json_premature_eof_is_never_archived(tmp_path, monkeypatch):
    response = _SizedResponse(b"{}", length=3)
    monkeypatch.setattr(_http, "_urlopen", _opener([response], []))
    archive = RetrievalArchive(tmp_path / "archive.db")
    with archive.recording(), _http.json_response_budget(4):
        with pytest.raises(IncompleteRead):
            _http.urlopen("https://example.org", expect_json=True, sleep=pytest.fail)
    assert response.closed and response.read_sizes == [5]
    assert archive.stats()["records"] == 0


@pytest.mark.parametrize("status", [200, 404])
@pytest.mark.parametrize("mode", ["replay", "reuse"])
def test_json_budget_in_archive_preserves_originals_and_explicit_override(
    tmp_path, monkeypatch, status, mode
):
    url = "https://example.org/x"
    body = b'{"exact": true}'
    archive = RetrievalArchive(tmp_path / "archive.db")
    original = archive.record("GET", url, None, status, {}, body)
    monkeypatch.setattr(
        _http, "_urlopen", lambda *args, **kwargs: pytest.fail("network")
    )
    monkeypatch.setattr(_http, "DEFAULT_JSON_RESPONSE_BYTES", len(body) - 1)
    manager = (
        archive.replaying
        if mode == "replay"
        else lambda: archive.reusing(timedelta(days=1))
    )
    with (
        manager(),
        _archive.collecting() as archived,
        _http.observing_requests() as trace,
    ):
        with pytest.raises(ResponseTooLargeError) as caught:
            _http.urlopen(url, expect_json=True)
        assert caught.value.status == status
        assert archived == []
        assert trace[0]["outcome"] == "failed" and trace[0]["route"] == mode
        assert trace[0]["network_attempts"] == 0
        with _http.json_response_budget(len(body)):
            if status == 200:
                with _http.urlopen(url, expect_json=True) as response:
                    assert response.read() == body
            else:
                with pytest.raises(HTTPError) as error:
                    _http.urlopen(url, expect_json=True)
                with error.value as response:
                    assert response.code == status and response.read() == body
        assert [record["ref"] for record in archived] == [original["ref"]]
        with pytest.raises(ResponseTooLargeError):
            _http.urlopen(url, expect_json=True)
    assert archive.stats()["records"] == 1
    assert archive.get(original["ref"])["content"] == body


def test_json_source_getter_keeps_budget_refusal_distinct_from_missing(monkeypatch):
    response = _SizedResponse(b"absent response body", 404)
    error = HTTPError("https://example.org", 404, "missing", response.headers, response)
    monkeypatch.setattr(_http, "_urlopen", _opener([error], []))
    with _http.json_response_budget(8), pytest.raises(ResponseTooLargeError) as caught:
        uniprot.get_entry("P60174")
    [trace] = caught.value.acquisition_trace["records"]
    assert trace["outcome"] == "failed"
    assert trace["network_attempts"] == 1 and trace["received_responses"] == 0
    assert trace["requests"][0]["status"] == 404


def test_budget_refusal_leaves_the_next_pinned_replay_record_in_place(tmp_path):
    url = "https://example.org/x"
    archive = RetrievalArchive(tmp_path / "archive.db")
    first_body, second_body = b'{"first": true}', b"{}"
    first = archive.record("GET", url, None, 200, {}, first_body)
    second = archive.record("GET", url, None, 200, {}, second_body)
    with (
        archive.replaying(of={"records": [first, second]}),
        _http.json_response_budget(2),
    ):
        with pytest.raises(ResponseTooLargeError):
            _http.urlopen(url, expect_json=True)
        with _http.json_response_budget(len(first_body)):
            assert _http.urlopen(url, expect_json=True).read() == first_body
        assert _http.urlopen(url, expect_json=True).read() == second_body


def test_nothing_is_archived_unless_asked(tmp_path, monkeypatch):
    monkeypatch.setattr(_http, "_urlopen", lambda r, timeout: _Response(b"{}"))
    with _http.urlopen("https://example.org/a") as resp:
        assert resp.read() == b"{}"
    assert not list(tmp_path.iterdir())


def test_an_answer_is_archived_once_and_read_back_verified(tmp_path, monkeypatch):
    import sabueso
    from sabueso.core.errors import StorageError
    from sabueso.tools.db import _archive

    monkeypatch.setattr(
        _http,
        "_urlopen",
        lambda r, timeout: _Response(b'{"x": 1}', headers={"X-UniProt-Release": "7"}),
    )
    archive = sabueso.RetrievalArchive(tmp_path / "a.db")
    with archive.recording(), _archive.collecting() as made:
        for _ in range(2):
            with _http.urlopen("https://example.org/a") as resp:
                assert resp.read() == b'{"x": 1}'
                assert resp.headers.get("X-UniProt-Release") == "7"
    assert len(made) == 2
    assert archive.stats()["contents"] == 1  # the same content, stored once
    record = archive.get(made[0]["ref"])
    assert record["content"] == b'{"x": 1}' and record["headers"] == {
        "X-UniProt-Release": "7"
    }
    import sqlite3
    from contextlib import closing

    with closing(sqlite3.connect(tmp_path / "a.db")) as conn, conn:
        conn.execute("UPDATE contents SET body = ?", (zlib.compress(b"tampered"),))
    with pytest.raises(StorageError, match="changed outside Sabueso"):
        archive.get(made[0]["ref"])


def test_a_not_found_is_an_answer_and_is_archived(tmp_path, monkeypatch):
    import sabueso

    def not_found(request, timeout):
        raise HTTPError(
            "https://example.org/b", 404, "no", Message(), io.BytesIO(b"nope")
        )

    monkeypatch.setattr(_http, "_urlopen", not_found)
    archive = sabueso.RetrievalArchive(tmp_path / "a.db")
    with archive.recording():
        with pytest.raises(HTTPError) as caught:
            _http.urlopen("https://example.org/b")
    with caught.value:
        assert caught.value.code == 404 and caught.value.read() == b"nope"
    assert archive.stats()["records"] == 1


def test_requests_made_by_threads_are_archived_too(tmp_path, monkeypatch):
    import sabueso
    from sabueso.tools.db import _archive

    monkeypatch.setattr(
        _http, "_urlopen", lambda r, timeout: _Response(r.full_url.encode())
    )
    archive = sabueso.RetrievalArchive(tmp_path / "a.db")

    def get(i):
        with _http.urlopen(f"https://example.org/{i}") as resp:
            return resp.read()

    with archive.recording(), _archive.collecting() as made:
        answers = _http.gather(get, range(5), workers=3)
    assert [a for _, a in answers][0] == b"https://example.org/0"
    assert len(made) == 5 and archive.stats()["records"] == 5


def test_a_card_lists_the_retries_of_its_build():
    import sabueso
    from sabueso.resolver import EntityResolver, FixtureUniProtClient
    from sabueso.tools.db.uniref import FixtureUniRefClient

    class Unstable(FixtureUniRefClient):
        def clusters(self, accession):
            _http.stamp("UniProt")
            _http._note_retry("https://example.org/uniref", "HTTP 502")
            return super().clusters(accession)

    card, _ = sabueso.resolve(
        "P52270",
        resolver=EntityResolver(FixtureUniProtClient("temp_data")),
        uniref=True,
        uniref_client=Unstable("temp_data"),
    )
    assert card.quality["retries"] == [
        {"source": "UniProt", "reason": "HTTP 502", "count": 1}
    ]
    calm, _ = sabueso.resolve(
        "P52270", resolver=EntityResolver(FixtureUniProtClient("temp_data"))
    )
    assert "retries" not in calm.quality
