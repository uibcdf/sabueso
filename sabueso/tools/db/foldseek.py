"""Read the public Foldseek catalogue and caller-supplied interface JSON only."""

import json
import math
from hashlib import sha256
from http.client import HTTPException
from urllib.error import HTTPError, URLError

from sabueso._private.argdigest import arg_digest
from sabueso.core.errors import ArgumentError, ConnectorError, StorageError
from sabueso.core.snapshot import canonical_json
from sabueso.core.source_acquisition import acquisition, capture_acquisitions
from sabueso.mappings.foldseek import SOURCE, map_catalog, map_results
from sabueso.tools.db._http import _kept, request, stamp, urlopen
from sabueso.tools.db._record import online, source_record

CATALOG_URL = "https://search.foldseek.com/api/databases"
CATALOG_LIMIT = 1024**2


def _summary(result, query, fixture, requests):
    if isinstance(result, Exception):
        return {}
    body, _, at = result
    return {
        "outcome": "received",
        "count": 1,
        "retrieved_at": at,
        "response_identity": {
            "basis": "original_bytes",
            "hash": "sha256:" + sha256(body).hexdigest(),
        },
    }


class OnlineFoldseekClient:
    """Only the fixed database catalogue is read remotely."""

    def __init__(self, timeout=30.0):
        self.timeout = timeout

    @acquisition(SOURCE, "databases", summarize=_summary)
    def databases(self):
        at = stamp(SOURCE)
        try:
            with urlopen(
                request(CATALOG_URL),
                timeout=self.timeout,
                max_response_bytes=CATALOG_LIMIT,
            ) as response:
                if response.status != 200:
                    raise ConnectorError(
                        f"Foldseek catalogue returned HTTP {response.status}."
                    )
                return response.read(), _kept(response.headers), at.value
        except HTTPError as error:
            error.close()
            raise ConnectorError(
                f"Foldseek catalogue returned HTTP {error.code}."
            ) from error
        except (URLError, OSError, HTTPException) as error:
            raise ConnectorError("Foldseek catalogue unavailable.") from error


class FixtureFoldseekClient:
    """Replay exact catalogue bytes with an optional original retrieval time."""

    def __init__(self, body, retrieved_at=None):
        self.body = body
        self.retrieved_at = retrieved_at

    @acquisition(SOURCE, "databases", fixture=True, summarize=_summary)
    def databases(self):
        if not isinstance(self.body, bytes):
            raise ConnectorError("Expected original catalogue bytes.")
        return self.body, {}, self.retrieved_at


def _unique(pairs):
    row = dict(pairs)
    if len(row) != len(pairs):
        raise ValueError("Duplicate object key.")
    return row


def _finite(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError("Invalid number.")
    return parsed


def _read(body, expected, limit):
    if not isinstance(body, bytes) or len(body) > limit:
        raise ConnectorError("Invalid or oversized Foldseek response.")
    digest = sha256(body).hexdigest()
    if expected is not None and digest != expected:
        raise StorageError("Foldseek response SHA-256 mismatch.")
    try:
        text = body.decode("utf-8")
        native = json.loads(
            text, object_pairs_hook=_unique, parse_constant=_finite, parse_float=_finite
        )
        json.dumps(native, ensure_ascii=False).encode("utf-8")
    except (ValueError, RecursionError) as error:
        raise ConnectorError("Malformed Foldseek JSON.") from error
    if not isinstance(native, dict):
        raise ConnectorError("Expected a Foldseek JSON object.")
    return native, {"text": text, "sha256": digest, "size": len(body)}


def _catalog(body, headers, at, expected):
    native, receipt = _read(body, expected, CATALOG_LIMIT)
    receipt.update(url=CATALOG_URL, headers=_kept(headers), retrieved_at=at)
    result = source_record(
        SOURCE, "interface_databases", {"url": CATALOG_URL}, at, None, native
    )
    result.update(receipt=receipt, **map_catalog(native, receipt))
    result["catalog_sha256"] = sha256(canonical_json(result).encode()).hexdigest()
    return result


@arg_digest()
@capture_acquisitions
def get_interface_databases(*, client=None, expected_sha256=None, skip_digestion=False):
    """Read the catalogue once. Inspect databases for interface rows and availability."""
    return _catalog(*online(client, OnlineFoldseekClient).databases(), expected_sha256)


def _verify(catalog):
    try:
        receipt = catalog["receipt"]
        rebuilt = _catalog(
            receipt["text"].encode("utf-8"),
            receipt["headers"],
            receipt["retrieved_at"],
            receipt["sha256"],
        )
        submitted = {k: v for k, v in catalog.items() if k != "acquisition_trace"}
        if canonical_json(submitted) != canonical_json(rebuilt):
            raise StorageError("Foldseek catalogue differs from its receipt.")
        return rebuilt
    except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
        raise ArgumentError("Invalid Foldseek catalogue receipt.") from error


@arg_digest()
@capture_acquisitions
def get_interface_results(
    result_bytes, *, query_ref, catalog, expected_sha256=None, skip_digestion=False
):
    """Read supplied web result bytes offline, binding the caller's scope explicitly.

    The query reference and database snapshot are caller declarations. Only
    the returned labels and fields are native. No job, ticket or URL is read.
    """
    snapshot = _verify(catalog)
    native, receipt = _read(result_bytes, expected_sha256, 16 * 1024**2)
    query = {
        "query_ref": query_ref,
        "catalog_sha256": snapshot["catalog_sha256"],
        "catalog_payload_sha256": snapshot["receipt"]["sha256"],
        "binding": "caller_supplied",
    }
    identity = sha256(canonical_json([query, receipt["sha256"]]).encode()).hexdigest()
    result = source_record(SOURCE, "interface_results", query, None, None, native)
    result.update(
        receipt=receipt,
        reading_sha256=identity,
        **map_results(native, snapshot, identity),
    )
    return result
