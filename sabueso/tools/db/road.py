"""Exact accession lookup in the versioned ROAD nonredundant site table."""

import csv
import io
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError, URLError

from smonitor import signal

from sabueso._private.argdigest import arg_digest
from sabueso.core.errors import ConnectorError
from sabueso.core.source_acquisition import (
    acquisition,
    capture_acquisitions,
    missing_fixture,
)
from sabueso.mappings import road
from sabueso.tools.db import _archive, _mirror, _release
from sabueso.tools.db._http import request, stamp, urlopen
from sabueso.tools.db._record import online, source_record

URL = (
    f"https://raw.githubusercontent.com/WeiVen-Tee/ROAD-database/{road.REVISION}"
    "/ROAD_DATA/nonredundant_sites_annotated_enriched.csv"
)
MAX_BYTES = 16 * 1024**2


def _verified(body):
    if not isinstance(body, bytes) or len(body) > MAX_BYTES:
        raise ConnectorError("Invalid or oversized ROAD release.")
    _release.verify_sha256(body, road.SHA256, "The ROAD release")
    return body


def _index(body):
    index = {}
    ids = set()
    try:
        reader = csv.reader(io.StringIO(body.decode("utf-8"), newline=""), strict=True)
        if tuple(next(reader, ())) != road.COLUMNS:
            raise ConnectorError("Unexpected ROAD table header.")
        for i, fields in enumerate(reader):
            if len(fields) != len(road.COLUMNS):
                raise ConnectorError("Invalid ROAD row width.")
            row = dict(zip(road.COLUMNS, fields))
            if not row["ID"] or row["ID"] in ids:
                raise ConnectorError("Missing or duplicate ROAD site ID.")
            ids.add(row["ID"])
            index.setdefault(row["uniprot_ac"], []).append((i, tuple(fields)))
    except (csv.Error, UnicodeError) as exc:
        raise ConnectorError("Unreadable ROAD CSV file.") from exc
    if len(ids) != road.N_SITES:
        raise ConnectorError("Incomplete ROAD release.")
    return index


def _summarize(result, query, fixture, requests):
    if isinstance(result, Exception):
        return {}
    return {
        "outcome": "received",
        "retrieved_at": result[1],
        "count": road.N_SITES,
        "response_identity": {
            "basis": "original_bytes",
            "hash": "sha256:" + road.SHA256,
        },
        "source_version": {"value": road.REVISION, "basis": "pinned_git_commit"},
        "coverage": "nonredundant_site_table",
    }


class OnlineROADClient:
    """Fetch the pinned public CSV. An archive always controls its own reads."""

    def __init__(self, timeout=90.0):
        self.timeout = timeout

    def _download(self):
        retrieval = stamp(road.SOURCE)
        try:
            with urlopen(
                request(URL), timeout=self.timeout, max_response_bytes=MAX_BYTES
            ) as response:
                if response.status != 200:
                    raise ConnectorError(f"Unexpected ROAD response {response.status}.")
                return _verified(response.read()), retrieval.value
        except HTTPError as error:
            error.close()
            raise ConnectorError(f"ROAD returned HTTP {error.code}.") from error
        except (HTTPException, URLError, OSError) as error:
            raise ConnectorError(f"ROAD retrieval failed: {error}") from error

    @acquisition(road.SOURCE, "release", summarize=_summarize)
    def fetch_release(self):
        if _archive.active() is not None or _mirror.offline():
            return self._download()
        return _release.remembered(road.SOURCE, ("bytes", road.SHA256), self._download)


class FixtureROADClient:
    """Read the supplied original CSV and check its bytes on every call."""

    def __init__(self, path, *, retrieved_at=None):
        self.path = Path(path)
        self.retrieved_at = retrieved_at

    @acquisition(road.SOURCE, "release", fixture=True, summarize=_summarize)
    def fetch_release(self):
        try:
            with self.path.open("rb") as stream:
                return _verified(stream.read(MAX_BYTES + 1)), self.retrieved_at
        except OSError as exc:
            raise missing_fixture(f"ROAD table unavailable at {self.path}.") from exc


@signal(tags=["api", "source"])
@arg_digest()
@capture_acquisitions
def get_sites(accession, client=None, skip_digestion=False):
    """Read every ROAD site for this literal accession in the nonredundant table.

    The first online lookup reads the complete pinned CSV. Supply a
    FixtureROADClient for offline use. Row indices are zero-based after the
    header. An empty selection applies only to this table and exact accession.
    """
    query = road.query_for(accession)
    fetch = getattr(online(client, OnlineROADClient), "fetch_release", None)
    if not callable(fetch):
        raise ConnectorError("A ROAD client must implement fetch_release().")
    result = fetch()
    if not isinstance(result, tuple) or len(result) != 2:
        raise ConnectorError("Expected ROAD release bytes and retrieval time.")
    body, retrieved = result
    _verified(body)
    index = _release.remembered(
        road.SOURCE, ("index", road.SHA256), lambda: _index(body)
    )
    matches = index.get(accession, ())
    rows = [dict(zip(road.COLUMNS, fields)) for _, fields in matches]
    indices = [i for i, _ in matches]
    return {
        **source_record(
            road.SOURCE, "sites", query, retrieved, road.REVISION, rows, truncated=False
        ),
        "checksum": road.SHA256,
        "row_indices": indices,
        "selection_hash": road.selection_hash(rows, indices),
    }
