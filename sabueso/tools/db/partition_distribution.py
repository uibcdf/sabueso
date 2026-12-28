"""Experimental octanol/water table deposited by Bertsch and colleagues."""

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
from sabueso.mappings.partition_distribution import (
    DOI,
    FILENAME,
    RELEASE,
    ROWS,
    SHA256,
    SOURCE,
    parse,
)
from sabueso.tools.db import _release
from sabueso.tools.db._http import request, stamp, urlopen
from sabueso.tools.db._record import online, source_record

URL = f"https://zenodo.org/records/13208946/files/{FILENAME}?download=1"
SIZE = 38074


def _verified(body):
    if not isinstance(body, bytes) or len(body) != SIZE:
        raise ConnectorError("Unexpected size for the octanol/water release.")
    _release.verify_sha256(body, SHA256, "The octanol/water release")
    return body


def _summarize(result, query, fixture, requests):
    if isinstance(result, Exception):
        return {}
    return {
        "outcome": "received",
        "retrieved_at": result[1],
        "count": ROWS,
        "response_identity": {"basis": "original_bytes", "hash": "sha256:" + SHA256},
        "source_version": {"value": DOI, "basis": "deposit_doi"},
        "coverage": "complete_deposit",
    }


class SnapshotPartitionClient:
    """Read the exact CSV locally. Supply a PubChem client for identity checks."""

    def __init__(self, path, *, pubchem_client=None, retrieved_at=None):
        self.path = Path(path)
        self.pubchem_client = pubchem_client
        self.retrieved_at = retrieved_at

    @acquisition(SOURCE, "release", fixture=True, summarize=_summarize)
    def fetch_release(self):
        try:
            with self.path.open("rb") as stream:
                return _verified(stream.read(SIZE + 1)), self.retrieved_at
        except OSError as error:
            raise missing_fixture(
                f"Octanol/water release unavailable at {self.path}."
            ) from error


class OnlinePartitionClient:
    """Download the release. Identity checks use only matching public table SMILES."""

    def __init__(self, timeout=30.0, *, pubchem_client=None):
        from .pubchem import OnlinePubChemClient

        self.timeout = timeout
        self.pubchem_client = (
            OnlinePubChemClient(timeout=timeout)
            if pubchem_client is None
            else pubchem_client
        )

    @acquisition(SOURCE, "release", summarize=_summarize)
    def fetch_release(self):
        retrieval = stamp(SOURCE)
        try:
            with urlopen(
                request(URL), timeout=self.timeout, max_response_bytes=SIZE
            ) as response:
                if response.status != 200:
                    raise ConnectorError(
                        f"Unexpected Zenodo response {response.status}."
                    )
                return _verified(response.read()), retrieval.value
        except HTTPError as error:
            error.close()
            raise ConnectorError(f"Zenodo returned HTTP {error.code}.") from error
        except (HTTPException, URLError, OSError) as error:
            raise ConnectorError(
                f"Octanol/water release retrieval failed. {error}"
            ) from error


@signal(tags=["api", "source"])
@arg_digest()
@capture_acquisitions
def get_records(client=None, skip_digestion=False):
    """Read the full pinned CSV in source order. No compound lookups are made."""
    fetch = getattr(online(client, OnlinePartitionClient), "fetch_release", None)
    if not callable(fetch):
        raise ConnectorError("A partition client must implement fetch_release().")
    result = fetch()
    if not isinstance(result, tuple) or len(result) != 2:
        raise ConnectorError("Expected release bytes and retrieval time.")
    body, when = result
    rows = parse(_verified(body))
    return {
        **source_record(
            SOURCE,
            "partition_distribution",
            {"doi": DOI},
            when,
            RELEASE,
            rows,
            truncated=False,
        ),
        "dataset_doi": DOI,
        "release_sha256": SHA256,
        "file": FILENAME,
    }
