"""Opt-in SABIO-RK kinetic entries for internal non-commercial research."""

import json
import math
from hashlib import sha256
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode

from smonitor import signal

from sabueso._private.argdigest import arg_digest
from sabueso.core.errors import ConnectorError, RecordNotFoundError
from sabueso.core.snapshot import canonical_json, digest
from sabueso.core.source_acquisition import (
    acquisition,
    capture_acquisitions,
    missing_fixture,
)
from sabueso.mappings.sabio_rk import (
    MAX_PAGES,
    PAGE_SIZE,
    SOURCE,
    compound_query,
    page_total,
    project,
    query_for,
    validate_compound,
)
from sabueso.tools.db import _archive
from sabueso.tools.db._http import Pace, request, stamp, urlopen
from sabueso.tools.db._record import online, source_record

URL = "https://sabiork.h-its.org/export-api/sabio/kinlaw-entry/json"
COMPOUND_URL = "https://sabiork.h-its.org/export-api/sabio/compound/"
MAX_BYTES = 4 * 1024**2
_PACE = Pace(1.0)


def _summarize(result, query, fixture, requests):
    if isinstance(result, Exception):
        return {}
    return {
        "outcome": "received",
        "retrieved_at": result[1],
        "response_identity": {
            "basis": "original_bytes",
            "hash": "sha256:" + sha256(result[0]).hexdigest(),
        },
    }


def _page_query(accession, page):
    query = query_for(accession)
    if type(page) is not int or not 1 <= page <= MAX_PAGES:
        raise ConnectorError("Invalid SABIO-RK page number.")
    if page > 1:
        query["page"] = page
    return query


class OnlineSabioRKClient:
    """Use the current JSON export. Review https://sabiork.h-its.org/ui/terms before use."""

    def __init__(self, timeout=60.0):
        self.timeout = timeout

    @acquisition(SOURCE, "kinetics_page", summarize=_summarize)
    def fetch_page(self, accession, page):
        return self._fetch(URL + "?" + urlencode(_page_query(accession, page)))

    @acquisition(SOURCE, "compound", summarize=_summarize)
    def fetch_compound(self, identifier):
        compound_query(identifier)
        return self._fetch(COMPOUND_URL + identifier, compound=True)

    def _fetch(self, url, *, compound=False):
        mode = _archive.active()
        if mode is None or mode.name != "replay":
            _PACE.wait()
        retrieval = stamp(SOURCE)
        try:
            with urlopen(
                request(url, headers={"Accept": "application/json"}),
                timeout=self.timeout,
                max_response_bytes=MAX_BYTES,
            ) as response:
                media = (
                    (response.headers.get("Content-Type") or "")
                    .partition(";")[0]
                    .strip()
                    .lower()
                )
                if response.status != 200 or media != "application/json":
                    raise ConnectorError(
                        "SABIO-RK did not return a successful JSON response."
                    )
                return response.read(), retrieval.value
        except HTTPError as error:
            error.close()
            if compound and error.code == 404:
                raise RecordNotFoundError("SABIO-RK has no such compound.") from error
            raise ConnectorError(f"SABIO-RK returned HTTP {error.code}.") from error
        except (HTTPException, OSError) as error:
            raise ConnectorError(f"SABIO-RK retrieval failed: {error}") from error


class FixtureSabioRKClient:
    """Read supplied <accession>.json pages and compound-<id>.json records."""

    def __init__(self, directory, *, retrieved_at=None):
        self.directory = Path(directory)
        self.retrieved_at = retrieved_at

    @acquisition(SOURCE, "kinetics_page", fixture=True, summarize=_summarize)
    def fetch_page(self, accession, page):
        _page_query(accession, page)
        path = self.directory / (
            f"{accession}.json" if page == 1 else f"{accession}.{page}.json"
        )
        return self._read(path)

    @acquisition(SOURCE, "compound", fixture=True, summarize=_summarize)
    def fetch_compound(self, identifier):
        compound_query(identifier)
        return self._read(self.directory / f"compound-{identifier}.json")

    def _read(self, path):
        try:
            with path.open("rb") as stream:
                return stream.read(MAX_BYTES + 1), self.retrieved_at
        except OSError as error:
            raise missing_fixture(f"SABIO-RK record unavailable at {path}.") from error


def _object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return obj


def _finite(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("Nonfinite JSON number")
    return number


def _decode(body):
    if not isinstance(body, bytes) or len(body) > MAX_BYTES:
        raise ConnectorError("Invalid or oversized SABIO-RK response.")
    try:
        return json.loads(
            body.decode("utf-8"),
            object_pairs_hook=_object,
            parse_float=_finite,
            parse_constant=_finite,
        )
    except (ValueError, RecursionError) as exc:
        raise ConnectorError("Unreadable SABIO-RK JSON.") from exc


def _received(result):
    if not isinstance(result, tuple) or len(result) != 2:
        raise ConnectorError("Expected SABIO-RK bytes and retrieval time.")
    body, retrieved = result
    if retrieved is not None and not isinstance(retrieved, str):
        raise ConnectorError("Invalid SABIO-RK retrieval time.")
    return _decode(body), retrieved, sha256(body).hexdigest()


@signal(tags=["api", "source"])
@arg_digest()
@capture_acquisitions
def get_compound(identifier, client=None, skip_digestion=False):
    """Read one exact SABIO-RK compound ID as a string, subject to the HITS terms.

    The native descriptors and external links remain separate. This operation
    never follows the links. Cite SABIO-RK and the underlying publications.
    """
    query = compound_query(identifier)
    fetch = getattr(online(client, OnlineSabioRKClient), "fetch_compound", None)
    if not callable(fetch):
        raise ConnectorError(
            "A SABIO-RK compound client must implement fetch_compound()."
        )
    record, retrieved, checksum = _received(fetch(identifier))
    validate_compound(record, identifier)
    return {
        **source_record(SOURCE, "compound", query, retrieved, None, record),
        "sha256": checksum,
        "response_hash": digest(canonical_json([query, checksum, record])),
    }


@signal(tags=["api", "source"])
@arg_digest()
@capture_acquisitions
def get_kinetics(accession, client=None, skip_digestion=False):
    """Read up to 100 SABIO-RK kinetic law entries involving this exact protein.

    Review the HITS terms for internal non-commercial research before
    querying. Cite SABIO-RK and the underlying publications. The original
    JSON pages remain in record. Read entries in source order and check
    truncated. Each measurement describes the entire experimental construct.
    """
    query = query_for(accession)
    fetch = getattr(online(client, OnlineSabioRKClient), "fetch_page", None)
    if not callable(fetch):
        raise ConnectorError("A SABIO-RK client must implement fetch_page().")
    pages = []
    hashes = []
    timestamps = []
    total = None
    for index in range(1, MAX_PAGES + 1):
        page, retrieved, checksum = _received(fetch(accession, index))
        timestamps.append(retrieved)
        total = page_total(page, index, total)
        pages.append(page)
        hashes.append(checksum)
        if index * PAGE_SIZE >= total:
            break
    entries, total = project(pages, accession)
    return {
        **source_record(
            SOURCE,
            "kinetics",
            query,
            retrieved,
            None,
            pages,
            truncated=len(entries) < total,
        ),
        "entries": entries,
        "page_sha256": hashes,
        "page_retrieved_at": timestamps,
        "response_hash": digest(canonical_json([query, hashes, pages])),
    }
