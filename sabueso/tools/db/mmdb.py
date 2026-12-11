"""Explicit NCBI Protein to MMDB links and Structure summaries."""

import hashlib
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode

from sabueso._private.argdigest import arg_digest
from sabueso.core.errors import ConnectorError
from sabueso.core.source_acquisition import (
    acquisition,
    capture_acquisitions,
    missing_fixture,
)
from sabueso.mappings.mmdb import (
    LINK_LIMIT,
    SOURCE,
    check_request,
    link_ids,
    summary_rows,
)
from sabueso.tools.db import _keys
from sabueso.tools.db._http import json_response_budget, stamp, urlopen
from sabueso.tools.db._record import online, source_record
from sabueso.tools.db.refseq import exact_accession
from sabueso.tools.source_snapshot import _json

_BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
_MAX_BYTES = 8 * 1024**2


def _decode(raw, retrieved_at):
    if len(raw) > _MAX_BYTES:
        raise ConnectorError("MMDB response exceeded the size limit.")
    try:
        payload = _json(raw.decode("utf-8"))
    except (ValueError, RecursionError) as error:
        raise ConnectorError("Unreadable MMDB JSON.") from error
    return payload, retrieved_at, hashlib.sha256(raw).hexdigest()


def _summary(result, query, fixture, requests):
    if isinstance(result, Exception):
        return {}
    payload, retrieved_at, sha = result
    receipt = {
        "retrieved_at": retrieved_at,
        "response_identity": {"basis": "original_json", "hash": f"sha256:{sha}"},
    }
    try:
        rows = (
            link_ids(payload, query["identifier"])
            if "identifier" in query
            else summary_rows(payload, query["identifiers"])
        )
    except ConnectorError:
        return receipt | {"outcome": "failed"}
    return receipt | {"outcome": "received" if rows else "empty", "count": len(rows)}


class OnlineMMDBClient:
    def __init__(self, timeout=30.0, api_key=None):
        self.timeout = timeout
        self._api_key = api_key

    def _fetch(self, operation, params):
        key = _keys.key("ncbi", self._api_key)
        if key:
            params["api_key"] = key
        retrieved = stamp(SOURCE)
        try:
            with (
                json_response_budget(_MAX_BYTES),
                urlopen(
                    f"{_BASE}{operation}.fcgi?{urlencode(params)}",
                    timeout=self.timeout,
                    expect_json=True,
                ) as response,
            ):
                return _decode(response.read(), retrieved.value)
        except (HTTPError, URLError, OSError) as error:
            if isinstance(error, HTTPError):
                error.close()
            raise ConnectorError("NCBI MMDB retrieval failed.") from (
                None if key else error
            )

    @acquisition(SOURCE, "protein_structure", summarize=_summary)
    def links(self, identifier):
        return self._fetch(
            "elink",
            dict(
                dbfrom="protein",
                db="structure",
                id=exact_accession(identifier),
                linkname="protein_structure",
                idtype="acc",
                retmode="json",
            ),
        )

    @acquisition(SOURCE, "structure_summary", summarize=_summary)
    def summaries(self, identifiers):
        check_request(identifiers)
        return self._fetch(
            "esummary", dict(db="structure", id=",".join(identifiers), retmode="json")
        )


class FixtureMMDBClient:
    def __init__(self, directory="temp_data", retrieved_at="fixture"):
        self.directory = Path(directory) / "mmdb"
        self.retrieved_at = retrieved_at

    def _read(self, stem):
        try:
            with (self.directory / f"{stem}.json").open("rb") as stream:
                return _decode(stream.read(_MAX_BYTES + 1), self.retrieved_at)
        except OSError as error:
            raise missing_fixture("The MMDB fixture is unavailable.") from error

    @acquisition(SOURCE, "protein_structure", fixture=True, summarize=_summary)
    def links(self, identifier):
        return self._read(exact_accession(identifier))

    @acquisition(SOURCE, "structure_summary", fixture=True, summarize=_summary)
    def summaries(self, identifiers):
        check_request(identifiers)
        return self._read("_".join(identifiers))


@arg_digest()
@capture_acquisitions
def get_structure_links(identifier, *, client=None, skip_digestion=False):
    """Return the original ELink answer for a versioned RefSeq protein."""
    accession = exact_accession(identifier)
    payload, retrieved_at, sha = online(client, OnlineMMDBClient).links(accession)
    ids = link_ids(payload, accession)
    return source_record(
        SOURCE,
        "protein_structure",
        {"accession": accession, "linkname": "protein_structure"},
        retrieved_at,
        None,
        payload,
        truncated=len(ids) >= LINK_LIMIT,
    ) | {"record_sha256": sha}


@arg_digest()
@capture_acquisitions
def get_summaries(identifiers, *, client=None, skip_digestion=False):
    """Return original ESummary records for up to 100 distinct MMDB UIDs."""
    check_request(identifiers)
    payload, retrieved_at, sha = online(client, OnlineMMDBClient).summaries(identifiers)
    summary_rows(payload, identifiers)
    return source_record(
        SOURCE, "structure_summary", {"uids": identifiers}, retrieved_at, None, payload
    ) | {"record_sha256": sha}
