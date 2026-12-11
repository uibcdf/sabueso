"""AlphaFold DB predicted structures of a UniProt protein (uibcdf/sabueso#57).

A predicted model is not an experimental observation. It has no resolution; it has a
per-residue confidence (pLDDT) summarized by the database, a model version and the
tool that produced it. Sabueso records it as a ``has_predicted_structure``
relationship (``mappings/alphafold.py``), apart from experimental ``has_structure``, so
that views about experimental structures never count models. An explicit bundle
request retrieves the versioned files for temporary use. MolSysMT loads the system.

``prediction(accession)`` returns ``{accession, retrieved_at, record}``, where
``record`` is the prediction API's model list for the accession. Proteome-only
fragments are not covered by this route. ``OnlineAlphaFoldClient`` queries that API;
``FixtureAlphaFoldClient`` reads ``<directory>/alphafold/<accession>.json``. Both raise
``RecordNotFoundError`` for a missing API/fixture record, without establishing
database-wide absence, and ``ConnectorError`` on failures.
"""

from __future__ import annotations

import json
import re
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, Dict
from urllib.error import HTTPError, URLError

from sabueso._private.argdigest import arg_digest
from sabueso._private.argdigest.argument.accession import digest_accession
from sabueso._private.argdigest.argument.expected_hashes import digest_expected_hashes
from sabueso._private.argdigest.argument.max_decoded_bytes import (
    digest_max_decoded_bytes,
)
from sabueso._private.argdigest.argument.max_encoded_bytes import (
    digest_max_encoded_bytes,
)
from sabueso._private.argdigest.argument.prediction_candidate import (
    digest_prediction_candidate,
)
from sabueso.core.alphafold_acquisition import note_response, observe
from sabueso.core.errors import ArgumentError, ConnectorError, RecordNotFoundError
from sabueso.core.prediction_confidence import BYTE_LIMIT, get_prediction_confidence
from sabueso.core.source_acquisition import acquisition, capture_acquisitions
from sabueso.tools.db._http import stamp, urlopen
from sabueso.tools.db._record import online, source_record

ALPHAFOLD_API = "https://alphafold.ebi.ac.uk/api/prediction"
_FILES = "https://alphafold.ebi.ac.uk/files/"
_ARTIFACT_NAMES = {
    "coordinates": "model_v{version}.cif",
    "pae": "predicted_aligned_error_v{version}.json",
    "plddt": "confidence_v{version}.json",
}
_VERSIONED_FILENAME = re.compile(
    r"AF-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*-"
    r"(?:model_v[1-9][0-9]*\.cif|(?:predicted_aligned_error|confidence)_v[1-9][0-9]*\.json)"
)


def _artifact_observation(result, query, fixture, requests):
    if isinstance(result, Exception):
        return {}
    return {
        "outcome": "received",
        "bytes": len(result),
        "retrieved_at": requests[0].get("retrieved_at") or requests[0]["started_at"]
        if requests
        else None,
        "response_identity": {
            "basis": "original_artifact_bytes",
            "hash": "sha256:" + sha256(result).hexdigest(),
        },
    }


class OnlineAlphaFoldClient:
    def __init__(self, timeout: float = 30.0) -> None:
        self.timeout = timeout

    @acquisition("AlphaFold DB", "prediction_artifact", summarize=_artifact_observation)
    def prediction_artifact(self, url: str, *, max_encoded_bytes: int | None) -> bytes:
        """Retrieve one versioned file through the archive-aware HTTP transport."""
        if not url.startswith(_FILES) or not _VERSIONED_FILENAME.fullmatch(
            url.removeprefix(_FILES)
        ):
            raise ArgumentError("Expected a versioned AlphaFold DB artifact URL.")
        stamp("AlphaFold DB")
        try:
            with urlopen(
                url, timeout=self.timeout, max_response_bytes=max_encoded_bytes
            ) as response:
                if getattr(response, "status", 200) != 200:
                    raise ConnectorError(
                        "AlphaFold DB artifact response is incomplete."
                    )
                return response.read()
        except (HTTPError, URLError, OSError, TimeoutError) as exc:
            if isinstance(exc, HTTPError):
                exc.close()
            raise ConnectorError("AlphaFold DB artifact retrieval failed.") from exc

    @observe()
    def prediction(
        self, accession: str, *, include_complexes: bool = False
    ) -> Dict[str, Any]:
        retrieval = stamp("AlphaFold DB")
        scope = "?include_complexes=true" if include_complexes else ""
        try:
            with urlopen(  # nosec - trusted endpoint
                f"{ALPHAFOLD_API}/{accession}{scope}",
                timeout=self.timeout,
                expect_json=True,
            ) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                note_response(data)
        except HTTPError as exc:
            exc.close()
            if exc.code == 404:
                raise RecordNotFoundError(
                    f"AlphaFold prediction API record not found for {accession} "
                    "(HTTP 404). Proteome archives and other distribution routes "
                    "were not checked."
                ) from exc
            raise ConnectorError(
                f"AlphaFold DB request for {accession} failed: HTTP {exc.code}"
            ) from exc
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            raise ConnectorError(
                f"AlphaFold DB request for {accession} failed: {exc}"
            ) from exc
        if include_complexes and not isinstance(data, list):
            raise ConnectorError(
                "AlphaFold DB returned an unexpected prediction envelope."
            )
        if not data and not include_complexes:
            raise RecordNotFoundError(
                f"AlphaFold prediction API returned no usable model list for {accession}. "
                "Proteome archives and other distribution routes were not checked."
            )
        return {"accession": accession, "retrieved_at": retrieval.value, "record": data}


class FixtureAlphaFoldClient:
    def __init__(
        self,
        directory: str | Path = "temp_data",
        retrieved_at: str = "fixture",
        failing: set[str] | None = None,
    ) -> None:
        self.directory = Path(directory)
        self.retrieved_at = retrieved_at
        self.failing = set(failing or ())

    @observe(fixture=True)
    def prediction(
        self, accession: str, *, include_complexes: bool = False
    ) -> Dict[str, Any]:
        if accession in self.failing:
            raise ConnectorError(
                f"AlphaFold DB request for {accession} failed (simulated)"
            )
        suffix = "-complexes" if include_complexes else ""
        path = self.directory / "alphafold" / f"{accession}{suffix}.json"
        if not path.is_file():
            raise RecordNotFoundError(
                f"No AlphaFold fixture record for {accession}. "
                "Database availability was not checked."
            )
        record = json.loads(path.read_text(encoding="utf-8"))
        note_response(record)
        return {
            "accession": accession,
            "retrieved_at": self.retrieved_at,
            "record": record,
        }


# --- Public source access (uibcdf/sabueso#49) -----------------------------------------


@arg_digest()
@capture_acquisitions
def get_prediction(
    identifier: str,
    client: Any = None,
    skip_digestion: bool = False,
    *,
    include_complexes: bool = False,
):
    """Return the original AlphaFold DB prediction rows for a UniProt accession."""
    if getattr(client, "native_format", None) is not None:
        raise ArgumentError(
            "Use alphafold_modelcif.get_modelcif_metadata for explicit native files; this getter accepts prediction-API records.",
            argument="client",
        )
    prediction = online(client, OnlineAlphaFoldClient).prediction
    response = (
        prediction(identifier, include_complexes=True)
        if include_complexes
        else prediction(identifier)
    )
    models = response.get("record")
    if include_complexes and (
        not isinstance(models, list)
        or any(
            not isinstance(row, dict)
            or (
                row.get("latestVersion") is not None
                and type(row["latestVersion"]) is not int
            )
            for row in models
        )
    ):
        raise ConnectorError("AlphaFold DB prediction rows are missing or malformed.")
    models = models or []
    versions = sorted(
        {m.get("latestVersion") for m in models if m.get("latestVersion")}
    )
    return source_record(
        "AlphaFold DB",
        "prediction",
        {
            "accession": identifier,
            **({"include_complexes": True} if include_complexes else {}),
        },
        response.get("retrieved_at"),
        "; ".join(f"v{v}" for v in versions) or None,
        models,
    )


@arg_digest()
def get_prediction_candidates(
    identifier: str,
    *,
    include_complexes: bool = False,
    client: Any = None,
    skip_digestion: bool = False,
):
    """Read versioned model candidates while retaining the original chain rows."""
    from sabueso.mappings.alphafold_candidates import prediction_candidates

    source = get_prediction(
        identifier, client=client, include_complexes=include_complexes
    )
    return prediction_candidates(source)


@contextmanager
@arg_digest()
def open_prediction_bundle(
    prediction_candidate,
    *,
    accession,
    client=None,
    expected_hashes=None,
    max_encoded_bytes=BYTE_LIMIT,
    max_decoded_bytes=BYTE_LIMIT,
    skip_digestion=False,
):
    """Open a temporary, verified bundle and its confidence Tile for one model."""
    candidate = digest_prediction_candidate(prediction_candidate)
    accession = digest_accession(accession)
    expected = digest_expected_hashes(expected_hashes)
    encoded, decoded = (
        digest_max_encoded_bytes(max_encoded_bytes),
        digest_max_decoded_bytes(max_decoded_bytes),
    )
    model_id, version = candidate["model_id"], candidate["version"]
    links = candidate["artifacts"]
    filenames = {
        role: f"{model_id}-{suffix.format(version=version)}"
        for role, suffix in _ARTIFACT_NAMES.items()
        if role in links
    }
    if any(links[role] != _FILES + name for role, name in filenames.items()):
        raise ArgumentError(
            "An artifact link does not match the AlphaFold DB model and version.",
            argument="prediction_candidate",
        )
    if expected.keys() - filenames.keys():
        raise ArgumentError(
            "A supplied digest has no matching prediction artifact.",
            argument="expected_hashes",
        )
    transport = online(client, OnlineAlphaFoldClient)
    with TemporaryDirectory(prefix="sabueso-alphafold-") as directory:
        artifacts = {}
        for role, name in filenames.items():
            url = links[role]
            raw = transport.prediction_artifact(url, max_encoded_bytes=encoded)
            if not isinstance(raw, bytes) or not raw:
                raise ConnectorError(f"AlphaFold DB {role} is missing or malformed.")
            if encoded is not None and len(raw) > encoded:
                raise ConnectorError(f"AlphaFold DB {role} exceeds max_encoded_bytes.")
            digest = sha256(raw).hexdigest()
            if role in expected and expected[role] != digest:
                raise ConnectorError(
                    f"AlphaFold DB {role} does not match its expected SHA-256."
                )
            if raw.startswith(b"\x1f\x8b"):
                name += ".gz"
            path = Path(directory) / name
            path.write_bytes(raw)
            artifacts[role] = {"path": path, "sha256": digest, "url": url}
        bundle = {
            "provider": "AlphaFold DB",
            "model_id": model_id,
            "version": version,
            "accession": accession,
            "artifacts": artifacts,
        }
        tile = get_prediction_confidence(
            bundle, max_encoded_bytes=encoded, max_decoded_bytes=decoded
        )
        yield {"bundle": bundle, "confidence": tile}
