"""Read existing SWISS-MODEL Repository catalogues and selected ModelCIF files."""

from __future__ import annotations

import re
from collections import Counter
from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError

from smonitor import signal

from sabueso._private.argdigest import arg_digest
from sabueso._private.argdigest.argument.expected_sha256 import digest_expected_sha256
from sabueso._private.argdigest.argument.occurrence import digest_occurrence
from sabueso.core import exploration_transport as transport
from sabueso.core.errors import (
    ArgumentError,
    ConnectorError,
    RecordNotFoundError,
    StorageError,
)
from sabueso.core.snapshot import canonical_json, digest
from sabueso.core.source_acquisition import (
    _terminal,
    acquisition,
    capture_acquisitions,
    missing_fixture,
)
from sabueso.mappings.swissmodel import (
    accession,
    map_structures,
    model_declarations,
    validate_metadata,
)
from sabueso.tools.db import _archive
from sabueso.tools.db._http import stamp, urlopen
from sabueso.tools.db._record import online, source_record
from sabueso.tools.source_snapshot import _json, load_source_snapshot

SOURCE = "SWISS-MODEL Repository"
URL = "https://swissmodel.expasy.org/repository/uniprot/"


def _summarize(result, query, fixture, requests):
    if isinstance(result, Exception):
        return {"outcome": _terminal(result, fixture, requests)}
    payload = result["record"]
    rows = payload["result"]["structures"]
    out = {
        "outcome": "received" if rows else "empty",
        "count": len(rows),
        "retrieved_at": result.get("retrieved_at"),
        "source_version": {
            "value": None,
            "basis": "metadata_and_source_sequence_revisions_not_stated",
        },
        "response_identity": {
            "basis": "decoded_native_metadata",
            "hash": digest(canonical_json(payload)),
        },
        "native_api_version": payload["api_version"],
        "native_query_date": payload["query_date"],
        "provider_counts": dict(Counter(row["provider"] for row in rows)),
        "completeness_scope": "full_received_structure_array; no_native_total_or_current_database_coverage_claim",
        "truncated": False,
    }
    if "snapshot_receipt" in result:
        out.update(
            access="supplied_file",
            snapshot_receipt=deepcopy(result["snapshot_receipt"]),
        )
    return out


class ModelHashMismatchError(ConnectorError):
    """Original bytes differ from the supplied model pin."""


class EmptyCatalogueError(RecordNotFoundError):
    """The native structure array is explicitly empty."""


def _summarize_model(result, query, fixture, requests):
    if isinstance(result, Exception):
        return {"outcome": _terminal(result, fixture, requests)}
    return {
        "outcome": "received",
        "retrieved_at": result["retrieved_at"],
        "bytes": len(result["content"]),
        "response_identity": {
            "basis": "original_artifact_bytes",
            "hash": "sha256:" + sha256(result["content"]).hexdigest(),
        },
    }


_MODEL_URL = re.compile(
    re.escape(URL)
    + r"([A-Z0-9]+)\.cif\?range=[0-9]+-[0-9]+&template=[A-Za-z0-9]+\.[0-9]+\.[A-Za-z0-9]+&provider=swissmodel"
)


def _check_url(url):
    if not isinstance(url, str) or not _MODEL_URL.fullmatch(url):
        raise ConnectorError("Expected a SWISS-MODEL Repository ModelCIF link.")


class OnlineSwissModelClient:
    def __init__(self, timeout=30.0):
        self.timeout = timeout

    @acquisition(SOURCE, "metadata", summarize=_summarize)
    def metadata(self, identifier):
        identifier = accession(identifier)
        retrieval = stamp(SOURCE)
        try:
            with urlopen(
                URL + identifier + ".json", timeout=self.timeout, expect_json=True
            ) as response:
                payload = _json(response.read().decode("utf-8"))
        except (HTTPError, URLError, OSError, ValueError, UnicodeError) as error:
            if isinstance(error, HTTPError):
                error.close()
            raise ConnectorError(
                f"SWISS-MODEL metadata access failed: {error}"
            ) from error
        validate_metadata(payload, identifier)
        return {"record": payload, "retrieved_at": retrieval.value, "version": None}

    @acquisition(SOURCE, "modelcif", summarize=_summarize_model)
    def modelcif(self, url, *, max_encoded_bytes):
        _check_url(url)
        retrieval = stamp(SOURCE)
        try:
            with urlopen(
                url, timeout=self.timeout, max_response_bytes=max_encoded_bytes
            ) as response:
                if getattr(response, "status", 200) != 200:
                    raise ConnectorError("Incomplete SWISS-MODEL ModelCIF response.")
                return {
                    "content": response.read(),
                    "retrieved_at": retrieval.value,
                    "last_modified": response.headers.get("Last-Modified"),
                }
        except HTTPError as error:
            error.close()
            if error.code in (404, 410):
                raise RecordNotFoundError(
                    "SWISS-MODEL ModelCIF is unavailable."
                ) from error
            raise ConnectorError(
                f"SWISS-MODEL ModelCIF failed with HTTP {error.code}."
            ) from error
        except OSError as error:
            raise ConnectorError("SWISS-MODEL ModelCIF retrieval failed.") from error


class FixtureSwissModelClient:
    def __init__(self, directory="temp_data", retrieved_at=None):
        self.directory = Path(directory) / "swissmodel"
        self.retrieved_at = retrieved_at

    @acquisition(SOURCE, "metadata", fixture=True, summarize=_summarize)
    def metadata(self, identifier):
        identifier = accession(identifier)
        path = self.directory / f"metadata__{identifier}.json"
        if not path.is_file():
            raise missing_fixture(
                f"SWISS-MODEL metadata fixture is unavailable: {path}"
            )
        result = load_source_snapshot(
            path,
            source_metadata={
                "source": SOURCE,
                "kind": "metadata",
                "query": {"accession": identifier},
                "retrieved_at": self.retrieved_at,
            },
        )
        validate_metadata(result["record"], identifier)
        return result

    @acquisition(SOURCE, "modelcif", fixture=True, summarize=_summarize_model)
    def modelcif(self, url, *, max_encoded_bytes):
        _check_url(url)
        path = self.directory / f"modelcif__{sha256(url.encode()).hexdigest()}.cif"
        try:
            with path.open("rb") as stream:
                content = (
                    stream.read()
                    if max_encoded_bytes is None
                    else stream.read(max_encoded_bytes + 1)
                )
        except FileNotFoundError as exc:
            raise missing_fixture(
                f"SWISS-MODEL fixture is unavailable: {path}"
            ) from exc
        except OSError as exc:
            raise ConnectorError("SWISS-MODEL fixture read failed.") from exc
        return {"content": content, "retrieved_at": self.retrieved_at}


@signal(tags=["api", "source"])
@arg_digest()
@capture_acquisitions
def get_metadata(identifier, client=None, skip_digestion=False):
    """Get the full unfiltered metadata for one base UniProt accession.

    Preserve all native providers, target sequence and chain alignments. No model
    is selected, rebuilt or downloaded, and no current UniProt sequence is queried.
    Native returned URLs may change; their presence is not coordinate acquisition.
    """
    identifier = accession(identifier)
    result = online(client, OnlineSwissModelClient).metadata(identifier)
    if not isinstance(result, dict) or result.get("version") is not None:
        raise ConnectorError("SWISS-MODEL client response/revision is unsupported.")
    payload = validate_metadata(result.get("record"), identifier)
    envelope = source_record(
        SOURCE,
        "metadata",
        {"accession": identifier},
        result.get("retrieved_at"),
        None,
        deepcopy(payload),
        truncated=False,
    )
    if "snapshot_receipt" in result:
        envelope["snapshot_receipt"] = deepcopy(result["snapshot_receipt"])
    return envelope


@capture_acquisitions
def _receive(metadata, index, expected, client, encoded, decoded, directory):
    assertions = map_structures(metadata)
    if not assertions:
        raise EmptyCatalogueError("SWISS-MODEL catalogue has no occurrences.")
    if index >= len(assertions):
        raise ArgumentError(
            "Occurrence is outside the unfiltered catalogue.", argument="occurrence"
        )
    assertion = assertions[index]
    row = assertion["asserted_value"]["native_structure"]
    identifier = accession(metadata["query"]["accession"])
    if row["provider"] != "SWISSMODEL":
        raise ArgumentError("Select a SWISSMODEL occurrence.", argument="occurrence")
    url = row.get("modelcif")
    if not url:
        raise RecordNotFoundError("No ModelCIF link for this occurrence.")
    _check_url(url)
    if (
        url
        != f"{URL}{identifier}.cif?range={row['from']}-{row['to']}&template={row['template']}&provider=swissmodel"
    ):
        raise ConnectorError("ModelCIF link disagrees with the selected occurrence.")
    with _archive.collecting() as made:
        result = online(client, OnlineSwissModelClient).modelcif(
            url, max_encoded_bytes=encoded
        )
    raw = result.get("content") if isinstance(result, dict) else None
    if not isinstance(raw, bytes) or not raw:
        raise ConnectorError("SWISS-MODEL client returned no ModelCIF bytes.")
    if encoded is not None and len(raw) > encoded:
        raise ConnectorError("ModelCIF exceeds max_encoded_bytes.")
    fingerprint = sha256(raw).hexdigest()
    if expected is not None and expected != fingerprint:
        raise ModelHashMismatchError("ModelCIF differs from expected SHA-256.")
    if raw.startswith(b"\x28\xb5\x2f\xfd"):
        raise ConnectorError("Unsupported ModelCIF compression.")
    try:
        body, receipt = transport.read(
            BytesIO(raw),
            encoded_limit=encoded,
            decoded_limit=decoded,
            window_limit=None,
        )
        model = model_declarations(
            body.decode("utf-8"),
            assertion,
            identifier,
            fingerprint,
            result.get("retrieved_at"),
        )
    except (StorageError, ArgumentError, UnicodeError) as error:
        raise ConnectorError(
            "Unreadable ModelCIF or exceeded max_decoded_bytes."
        ) from error
    name = "model.cif.gz" if receipt["compression"] == "gzip" else "model.cif"
    path = Path(directory) / name
    path.write_bytes(raw)
    return {
        "rule": "swissmodel_repository_bundle@1",
        "provider": row["provider"],
        "accession": identifier,
        "occurrence": index,
        "sequence_sha256": assertion["source_metadata"]["sequence"]["sha256"],
        "structure": deepcopy(row),
        "assertion": assertion,
        "modelcif_assertion": model,
        "model_id": model["asserted_value"]["entry_id"],
        "revision": model["asserted_value"]["pdbx_audit_revision_history"] or None,
        "artifacts": {
            "coordinates": {
                "path": path,
                "sha256": fingerprint,
                "url": url,
                "bytes": len(raw),
                "retrieved_at": result.get("retrieved_at"),
                "last_modified": result.get("last_modified"),
            }
        },
        "retrievals": _archive.manifest(_archive.active(), made)
        if _archive.active()
        else None,
    }


@contextmanager
@arg_digest()
def open_model_bundle(
    metadata,
    *,
    occurrence,
    expected_sha256=None,
    client=None,
    max_encoded_bytes=transport.BYTE_LIMIT,
    max_decoded_bytes=transport.BYTE_LIMIT,
    skip_digestion=False,
):
    """Open one existing ModelCIF by zero-based index in get_metadata's full array.

    The path lives only inside the context. Pin the original bytes with expected_sha256.
    Read native scores and alignments in structure, including absent and null values.
    """
    index = digest_occurrence(occurrence)
    expected = digest_expected_sha256(expected_sha256)
    encoded = transport.byte_budget("max_encoded_bytes", max_encoded_bytes)
    decoded = transport.byte_budget("max_decoded_bytes", max_decoded_bytes)
    with TemporaryDirectory(prefix="sabueso-swissmodel-") as directory:
        yield _receive(metadata, index, expected, client, encoded, decoded, directory)
