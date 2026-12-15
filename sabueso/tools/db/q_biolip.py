"""Read paired Q-BioLiP search results without executing provider scripts."""

import csv
import io
import json
import re
from hashlib import sha256
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode

from smonitor import signal

from sabueso._private.argdigest import arg_digest
from sabueso.core.errors import ConnectorError
from sabueso.core.snapshot import canonical_json, digest
from sabueso.core.source_acquisition import (
    acquisition,
    capture_acquisitions,
    missing_fixture,
)
from sabueso.mappings.q_biolip import COLUMNS, SOURCE, project, query_for
from sabueso.tools.db._http import request, stamp, urlopen
from sabueso.tools.db._record import online, source_record

HOST = "https://yanglab.qd.sdu.edu.cn"
URL = HOST + "/cgi-bin/Q-BioLiP/qbio1.cgi"
_CSV_PATH = r"/Q-BioLiP/tmp/Q-BioLiP_[0-9]{1,10}\.csv"
MAX_BYTES = 16 * 1024**2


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


def _checked(body):
    if not isinstance(body, bytes) or not body or len(body) > MAX_BYTES:
        raise ConnectorError("Invalid or oversized Q-BioLiP response.")
    return body


class OnlineQBioLiPClient:
    """Read one search page and its temporary CSV on the same host."""

    def __init__(self, timeout=45.0):
        self.timeout = timeout

    @acquisition(SOURCE, "fetch", summarize=_summarize)
    def fetch(self, identifier, path=None):
        query = query_for(identifier)
        if path is None:
            target = request(URL, data=urlencode(query).encode("ascii"))
        elif isinstance(path, str) and re.fullmatch(_CSV_PATH, path):
            target = request(HOST + path)
        else:
            raise ConnectorError("Unexpected Q-BioLiP export path.")
        retrieval = stamp(SOURCE)
        try:
            with urlopen(
                target, timeout=self.timeout, max_response_bytes=MAX_BYTES
            ) as response:
                if response.status != 200:
                    raise ConnectorError(
                        f"Unexpected Q-BioLiP response {response.status}."
                    )
                return _checked(response.read()), retrieval.value
        except HTTPError as exc:
            exc.close()
            raise ConnectorError(f"Q-BioLiP returned HTTP {exc.code}.") from exc
        except (HTTPException, OSError) as exc:
            raise ConnectorError(f"Q-BioLiP retrieval failed: {exc}") from exc


class FixtureQBioLiPClient:
    """Use <identifier>.html and <identifier>.csv from the same search."""

    def __init__(self, directory, *, retrieved_at=None):
        self.directory = Path(directory)
        self.retrieved_at = retrieved_at

    @acquisition(SOURCE, "fetch", fixture=True, summarize=_summarize)
    def fetch(self, identifier, path=None):
        query = query_for(identifier)
        name = query.get("PDB_ID") or query["Uniprot_ID"]
        file = self.directory / (name + (".html" if path is None else ".csv"))
        try:
            with file.open("rb") as stream:
                return _checked(stream.read(MAX_BYTES + 1)), self.retrieved_at
        except OSError as exc:
            raise missing_fixture(f"Q-BioLiP response unavailable at {file}.") from exc


def _fetch(client, identifier, path=None):
    fetch = getattr(client, "fetch", None)
    if not callable(fetch):
        raise ConnectorError("A Q-BioLiP client must implement fetch().")
    response = fetch(identifier, path=path)
    if not isinstance(response, tuple) or len(response) != 2:
        raise ConnectorError("Expected Q-BioLiP response bytes and retrieval time.")
    return _checked(response[0]), response[1]


def _object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ConnectorError("Duplicate Q-BioLiP JSON key.")
    return result


def _page(body):
    try:
        text = body.decode("utf-8")
        headers = re.findall(
            r"""<strong>([0-9]{1,8})</strong>\s+records returned with your search\.\s*<a href=["']?("""
            + _CSV_PATH
            + r""")["']?>Click here to download CSV file</a>""",
            text,
        )
        arrays = list(re.finditer(r"\bvar\s+data1\s*=\s*", text))
        if len(headers) != 1 or len(arrays) != 1:
            raise ConnectorError("Missing or ambiguous Q-BioLiP search result.")
        count, path = headers[0]
        rows, end = json.JSONDecoder(object_pairs_hook=_object).raw_decode(
            text, arrays[0].end()
        )
        if (
            not isinstance(rows, list)
            or len(rows) != int(count)
            or not text[end:].lstrip().startswith(";")
        ):
            raise ConnectorError("Incomplete Q-BioLiP result array.")
        return rows, path
    except (ValueError, RecursionError) as exc:
        raise ConnectorError("Unreadable Q-BioLiP search page.") from exc


def _pairs(rows, body):
    try:
        reader = csv.reader(io.StringIO(body.decode("utf-8"), newline=""), strict=True)
        if tuple(next(reader, ())) != COLUMNS:
            raise ConnectorError("Unexpected Q-BioLiP CSV header.")
        return [
            {"page": page, "csv": dict(zip(COLUMNS, fields, strict=True))}
            for page, fields in zip(rows, reader, strict=True)
        ]
    except (csv.Error, ValueError) as exc:
        raise ConnectorError("Unreadable or incomplete Q-BioLiP CSV.") from exc


@signal(tags=["api", "source"])
@arg_digest()
@capture_acquisitions
def get_sites(identifier, client=None, skip_digestion=False):
    """Read Q-BioLiP by PDB ID or base UniProt accession, with both relevance flags.

    Each item of record pairs the displayed row with its CSV export. Sites
    reference the unfiltered record by zero-based row_index. Multiple accessions
    describe the assembly and require separate chain attribution.
    """
    query = query_for(identifier)
    key = query.get("PDB_ID") or query["Uniprot_ID"]
    client = online(client, OnlineQBioLiPClient)
    page, retrieved = _fetch(client, key)
    rows, path = _page(page)
    export, _ = _fetch(client, key, path)
    record = _pairs(rows, export)
    hashes = {"page": sha256(page).hexdigest(), "csv": sha256(export).hexdigest()}
    return {
        **source_record(
            SOURCE, "sites", query, retrieved, None, record, truncated=False
        ),
        "sha256": hashes,
        "response_hash": digest(canonical_json([query, hashes, record])),
        "sites": project(record, query),
    }
