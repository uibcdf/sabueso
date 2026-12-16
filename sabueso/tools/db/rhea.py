"""Explicit Rhea reaction lookup. No participant Card is fetched by this call."""

from hashlib import sha256
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode

from smonitor import signal

from sabueso._private.argdigest import arg_digest
from sabueso.core.errors import ConnectorError
from sabueso.core.source_acquisition import (
    acquisition,
    capture_acquisitions,
    missing_fixture,
)
from sabueso.mappings.rhea import map_reaction, normalize, project, query_for
from sabueso.tools.db._http import request, stamp, urlopen
from sabueso.tools.db._record import online, source_record
from sabueso.tools.source_snapshot import _json

URL = "https://sparql.rhea-db.org/sparql"
MAX_BYTES = 2 * 1024**2


def _summarize(result, query, fixture, requests):
    if isinstance(result, Exception):
        return {}
    return {
        "retrieved_at": result["retrieved_at"],
        "outcome": "received" if result["record"]["results"]["bindings"] else "empty",
        "count": len(result["record"]["results"]["bindings"]),
        "count_basis": "reaction_side_memberships",
        "truncated": False,
        "source_version": {
            "value": result["version"],
            "basis": "release" if result["version"] else "not_stated",
        },
        "response_identity": {
            "basis": "original_bytes",
            "hash": "sha256:" + result["sha256"],
        },
    }


def _read(raw, identifier, retrieved_at, version):
    if len(raw) > MAX_BYTES:
        raise ConnectorError("Rhea response exceeds the byte limit.")
    try:
        native = _json(raw.decode("utf-8"))
    except (UnicodeError, ValueError) as exc:
        raise ConnectorError("Invalid Rhea JSON response.") from exc
    # Validate before crediting a successful acquisition. The public mapping
    # also checks the requested identifier when using an injected client.
    project(native, identifier)
    return {
        "record": native,
        "retrieved_at": retrieved_at,
        "version": version,
        "sha256": sha256(raw).hexdigest(),
    }


class OnlineRheaClient:
    def __init__(self, timeout=30.0):
        self.timeout = timeout

    @acquisition("Rhea", "reaction", summarize=_summarize)
    def reaction(self, identifier):
        url = URL + "?" + urlencode({"query": query_for(identifier), "format": "json"})
        retrieval = stamp("Rhea")
        try:
            with urlopen(
                request(url, headers={"Accept": "application/sparql-results+json"}),
                timeout=self.timeout,
                max_response_bytes=MAX_BYTES,
            ) as response:
                media = (
                    (response.headers.get("Content-Type") or "")
                    .partition(";")[0]
                    .strip()
                    .lower()
                )
                if response.status != 200 or media not in {
                    "application/json",
                    "application/sparql-results+json",
                }:
                    raise ConnectorError(
                        "Rhea did not return a successful JSON response."
                    )
                return _read(
                    response.read(),
                    identifier,
                    retrieval.value,
                    response.headers.get("X-Release"),
                )
        except HTTPError as exc:
            exc.close()
            raise ConnectorError(f"Rhea returned HTTP {exc.code}.") from exc
        except (HTTPException, OSError) as exc:
            raise ConnectorError(f"Rhea retrieval failed: {exc}") from exc


class FixtureRheaClient:
    """Read native JSON responses in rhea/<number>.json."""

    def __init__(self, directory="temp_data", retrieved_at="fixture", version=None):
        self.directory = Path(directory) / "rhea"
        self.retrieved_at = retrieved_at
        self.version = version

    @acquisition("Rhea", "reaction", fixture=True, summarize=_summarize)
    def reaction(self, identifier):
        path = self.directory / (normalize(identifier).split(":")[1] + ".json")
        try:
            with path.open("rb") as stream:
                raw = stream.read(MAX_BYTES + 1)
        except OSError as exc:
            raise missing_fixture(f"Missing Rhea response at {path}.") from exc
        return _read(raw, identifier, self.retrieved_at, self.version)


@signal(tags=["api", "source"])
@arg_digest()
@capture_acquisitions
def get_reaction(identifier: str, client=None, skip_digestion=False):
    """Read one exact Rhea identifier with its sides, coefficients and direction.

    The native SPARQL response is in record. An empty response gives reaction=None.
    Only a unidirectional reaction assigns substrate and product roles. Pass a
    participant's non-null molecule_ref to sabueso.get_card for a separate lookup.
    """
    identifier = normalize(identifier)
    response = online(client, OnlineRheaClient).reaction(identifier)
    reaction, facts = map_reaction(
        response["record"], identifier, response["retrieved_at"], response["version"]
    )
    return {
        **source_record(
            "Rhea",
            "reaction",
            {"identifier": identifier, "sparql": query_for(identifier)},
            response["retrieved_at"],
            response["version"],
            response["record"],
            truncated=False,
        ),
        "reaction": reaction,
        "source_assertions": facts,
        "sha256": response["sha256"],
    }
