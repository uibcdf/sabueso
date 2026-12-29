"""Bounded acquisition and exact-ID exploration of pinned compound files."""

from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError, URLError

from sabueso.core.errors import ConnectorError, RecordNotFoundError
from sabueso.core.source_acquisition import missing_fixture
from sabueso.mappings._compound_table import Series

from . import _http, _release
from ._record import source_record


def verified(files, name, body):
    _, size, sha = files[name]
    if not isinstance(body, bytes) or len(body) != size:
        raise ConnectorError(f"Unexpected size for {name}.")
    _release.verify_sha256(body, sha, name)
    return body


def summary(table, *, count=None):
    def describe(result, query, fixture, requests):
        if isinstance(result, Exception):
            return {}
        from hashlib import sha256

        files, when = result
        hashes = {name: sha256(body).hexdigest() for name, body in files.items()}
        digest = sha256(
            "".join(f"{name} {hashes[name]}\n" for name in sorted(hashes)).encode()
        ).hexdigest()
        return {
            "outcome": "received",
            "count": table.ROWS if count is None else count,
            "retrieved_at": when,
            "source_version": {"basis": "deposit_doi", "value": table.DOI},
            "response_identity": {
                "basis": "sorted_file_sha256_manifest",
                "hash": "sha256:" + digest,
                "files": hashes,
            },
            "coverage": "complete_tables",
        }

    return describe


class OnlineRelease:
    def __init__(self, timeout=30.0, *, pubchem_client=None):
        from .pubchem import OnlinePubChemClient

        self.timeout = timeout
        self.pubchem_client = (
            OnlinePubChemClient(timeout=timeout)
            if pubchem_client is None
            else pubchem_client
        )

    def _fetch(self, table, files):
        retrieval = _http.stamp(table.SOURCE)
        result = {}
        try:
            for name, (url, size, _) in files.items():
                with _http.urlopen(
                    _http.request(url), timeout=self.timeout, max_response_bytes=size
                ) as response:
                    if response.status != 200:
                        raise ConnectorError(
                            f"Unexpected {table.SOURCE} response {response.status}."
                        )
                    result[name] = verified(files, name, response.read())
        except HTTPError as error:
            error.close()
            raise ConnectorError(
                f"{table.SOURCE} returned HTTP {error.code}."
            ) from error
        except (HTTPException, URLError, OSError) as error:
            raise ConnectorError(f"Failed to read {table.SOURCE}. {error}") from error
        return result, retrieval.value


class SnapshotRelease:
    def __init__(self, directory, *, pubchem_client=None, retrieved_at=None):
        self.directory = Path(directory)
        self.pubchem_client = pubchem_client
        self.retrieved_at = retrieved_at

    def _fetch(self, files):
        result = {}
        for name, (_, size, _) in files.items():
            try:
                with (self.directory / name).open("rb") as stream:
                    result[name] = verified(files, name, stream.read(size + 1))
            except OSError as error:
                raise missing_fixture(f"Missing compound input {name}.") from error
        return result, self.retrieved_at


def fetch_files(client, table, files, operation="fetch_release"):
    fetch = getattr(client, operation, None)
    if not callable(fetch):
        raise ConnectorError(f"{table.SOURCE} clients must implement {operation}().")
    result = fetch()
    if (
        not isinstance(result, tuple)
        or len(result) != 2
        or not isinstance(result[0], dict)
        or result[0].keys() != files.keys()
    ):
        raise ConnectorError(
            f"Expected the complete {table.SOURCE} file set and retrieval time."
        )
    bodies, when = result
    for name, body in bodies.items():
        verified(files, name, body)
    return bodies, when


def manifest(files):
    return {
        name: {"url": url, "bytes": size, "sha256": sha}
        for name, (url, size, sha) in files.items()
    }


def records(client, table, files):
    bodies, when = fetch_files(client, table, files)
    parsed = table.parse(bodies)
    return {
        **source_record(
            table.SOURCE,
            table.PROPERTY,
            {"doi": table.DOI},
            when,
            table.RELEASE,
            parsed.pop("record"),
            truncated=False,
        ),
        **parsed,
        "dataset_doi": table.DOI,
        "release_sha256": table.SHA256,
        "file": table.FILENAME,
        "release_files": manifest(files),
    }


def by_id(table, release, compound_id, *, key=None, selection=None):
    """Return a source-scoped result even where a PubChem assignment is absent."""
    key = key or table.PROPERTY
    column = table.READERS[key]
    for number, row in enumerate(release["record"], 1):
        if row[table.ID] != compound_id:
            continue
        result = {
            **{k: v for k, v in release.items() if k not in {"record", "links"}},
            "kind": key,
            "query": {"doi": table.DOI, "compound_id": compound_id},
            "record": row,
            "row": number,
        }
        facts, coverage, status = column.read(release, [number], selection)
        if isinstance(column, Series):
            return {
                **result,
                "assertions": facts,
                "readings": [column.reading(fact) for fact in facts],
                "coverage": coverage,
                "status": status,
            }
        fact = facts[0] if facts else None
        value, protocol = column.project(fact) if fact else (None, None)
        return {
            **result,
            "assertion": fact,
            **({"protocol_assertion": protocol} if protocol else {}),
            "reading": value,
            "status": status,
        }
    raise RecordNotFoundError(f"No {table.SOURCE} compound {compound_id}.")
