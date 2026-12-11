"""Bounded RCSB Search API pages. Sequence bytes stay outside acquisition queries."""

from copy import deepcopy
from urllib.error import HTTPError

from sabueso.core.errors import (
    ConnectorError,
    NotArchivedError,
    OfflineError,
    RecordNotFoundError,
)
from sabueso.core.snapshot import canonical_json, digest
from sabueso.core.source_acquisition import _terminal, acquisition
from sabueso.mappings.rcsb_search import RULE, SOURCE, page_hits, protein_input
from sabueso.tools.db import _archive, _http
from sabueso.tools.db._record import source_record
from sabueso.tools.source_snapshot import _json

ENDPOINT = "https://search.rcsb.org/rcsbsearch/v2/query"


def _post(sequence, query):
    return canonical_json(
        {
            "query": {
                "type": "terminal",
                "service": "sequence",
                "parameters": {
                    **query["parameters"],
                    "value": sequence,
                },
            },
            "return_type": query["return_type"],
            "request_options": {
                "results_content_type": query["results_content_type"],
                "results_verbosity": query["results_verbosity"],
                "paginate": {"start": query["start"], "rows": query["rows"]},
            },
        }
    ).encode()


def summarize_page(result, query, fixture, requests):
    if isinstance(result, Exception):
        return {"outcome": _terminal(result, fixture, requests)}
    payload = result["record"]
    rows = payload.get("result_set") if isinstance(payload, dict) else None
    count = len(rows) if isinstance(rows, list) else None
    empty = result.get("http_status") == 204 or (
        isinstance(payload, dict)
        and type(payload.get("total_count")) is int
        and payload["total_count"] == 0
        and rows in (None, [])
    )
    return {
        "outcome": "empty" if empty else "received",
        "count": 0 if empty else count,
        "retrieved_at": result.get("retrieved_at"),
        "response_identity": {
            "basis": "decoded_search_page",
            "hash": digest(canonical_json(payload)),
        },
    }


class _SequenceSearch:
    """Keep the raw query local to a single opt-in or archive-only call."""

    def __init__(self, sequence, allow_remote, timeout):
        self.sequence = sequence
        self.allow_remote = allow_remote
        self.timeout = timeout

    @acquisition(SOURCE, "sequence_search", summarize=summarize_page)
    def search_sequence(self, query):
        mode = _archive.active()
        if self.allow_remote is not True and not (mode and mode.name == "replay"):
            raise OfflineError("Remote sequence search requires explicit consent.")
        retrieval = _http.stamp(SOURCE)
        request = _http.request(
            ENDPOINT,
            data=_post(self.sequence, query),
            headers={"Content-Type": "application/json"},
        )
        try:
            with _http.urlopen(
                request, timeout=self.timeout, bounded_json=True
            ) as response:
                raw = response.read()
                status = response.status
            if status == 204 and not raw:
                payload = None
            elif status == 200 and raw:
                payload = _json(raw.decode("utf-8"))
            else:
                raise ConnectorError(
                    "Unexpected RCSB sequence response status or body."
                )
        except HTTPError as exc:
            exc.close()
            raise ConnectorError(f"RCSB sequence search HTTP {exc.code}.") from exc
        except (OSError, ValueError, RecursionError) as exc:
            raise ConnectorError(
                "RCSB sequence response unavailable or unreadable."
            ) from exc
        return {
            "record": payload,
            "retrieved_at": retrieval.value,
            "http_status": status,
        }


def _page(client, query):
    raw = client.search_sequence(deepcopy(query))
    if (
        not isinstance(raw, dict)
        or "record" not in raw
        or raw.get("http_status", 200) not in (200, 204)
        or raw.get("source", SOURCE) != SOURCE
        or raw.get("kind", "sequence_search") != "sequence_search"
    ):
        raise ConnectorError("Expected a successful RCSB search page envelope.")
    if "query" in raw and raw["query"] != query:
        raise ConnectorError("Supplied RCSB page belongs to another request.")
    page = source_record(
        SOURCE,
        "sequence_search",
        query,
        raw.get("retrieved_at"),
        None,
        deepcopy(raw["record"]),
    )
    page["http_status"] = raw.get("http_status", 200)
    return page


def _read_pages(result, client):
    params = result["query"]
    pages, hits = result["pages"], result["hits"]
    seen = set()
    while len(hits) < params["limit"]:
        start = len(hits)
        size = min(params["page_size"], params["limit"] - start)
        query = {
            key: params[key]
            for key in (
                "endpoint",
                "sequence_sha256",
                "parameters",
                "return_type",
                "results_content_type",
                "results_verbosity",
            )
        }
        query.update(start=start, rows=size)
        try:
            page = _page(client, query)
            pages.append(page)
            total, batch = page_hits(page)
        except (ConnectorError, RecordNotFoundError, OSError) as exc:
            result["failed_query"] = query
            result["error"] = type(exc).__name__
            return (
                "archive_miss"
                if isinstance(exc, NotArchivedError)
                else "page_unavailable"
            )
        if result["total_count"] is None:
            result["total_count"] = total
        elif result["total_count"] != total:
            return "total_count_changed"
        repeated = False
        for hit in batch:
            key = hit["identifier"].upper()
            repeated |= key in seen
            seen.add(key)
        hits.extend(batch)
        if repeated:
            return "repeated_identifier"
        if len(hits) == total:
            return None
        if len(batch) < size:
            return "short_page"
    return "limit_reached"


def search(
    value,
    limit,
    page_size,
    identity_cutoff,
    evalue_cutoff,
    allow_remote,
    client,
):
    from sabueso.tools.db.rcsb import OnlineRCSBClient

    sequence, context, unsupported = protein_input(value)
    query = {
        **context,
        "endpoint": ENDPOINT,
        "service": "sequence",
        "return_type": "polymer_entity",
        "results_content_type": ["experimental"],
        "results_verbosity": "verbose",
        "parameters": {
            "sequence_type": "protein",
            "identity_cutoff": identity_cutoff,
            "evalue_cutoff": evalue_cutoff,
        },
        "limit": limit,
        "page_size": page_size,
    }
    result = {
        "rule": RULE,
        "source": SOURCE,
        "query": query,
        "pages": [],
        "hits": [],
        "total_count": None,
        "status": "unsupported",
        "reason": unsupported,
        "complete": False,
        "truncated": None,
        "retrievals": None,
    }
    if unsupported:
        return result
    mode = _archive.active()
    if client is None or isinstance(client, OnlineRCSBClient):
        if allow_remote is not True and not (mode and mode.name == "replay"):
            result.update(
                status="not_queried", reason="remote_sequence_consent_required"
            )
            return result
        client = _SequenceSearch(
            sequence, allow_remote, client.timeout if client else 30.0
        )
    elif not callable(getattr(client, "search_sequence", None)):
        result.update(reason="client_does_not_support_sequence_search")
        return result
    with _archive.collecting() as made:
        reason = _read_pages(result, client)
    if mode:
        result["retrievals"] = _archive.manifest(mode, made)
    has_hits = bool(result["hits"])
    if reason is None:
        result.update(
            status="success" if has_hits else "empty", complete=True, truncated=False
        )
    else:
        partial = has_hits or result["total_count"] is not None
        result.update(
            status="partial" if partial else "unavailable",
            reason=reason,
            truncated=True if partial else None,
        )
    return result
