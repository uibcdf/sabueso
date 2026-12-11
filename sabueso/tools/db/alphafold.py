"""AlphaFold DB predicted structures of a UniProt protein (uibcdf/sabueso#57).

A predicted model is not an experimental observation. It has no resolution; it has a
per-residue confidence (pLDDT) summarized by the database, a model version and the
tool that produced it. Sabueso records it as a ``has_predicted_structure``
relationship (``mappings/alphafold.py``), apart from experimental ``has_structure``, so
that views about experimental structures never count models. Sabueso never downloads
coordinates: loading structures belongs to MolSysMT.

``prediction(accession)`` returns ``{accession, retrieved_at, record}``, where
``record`` is the prediction API's model list for the accession. Proteome-only
fragments are not covered by this route. ``OnlineAlphaFoldClient`` queries that API;
``FixtureAlphaFoldClient`` reads ``<directory>/alphafold/<accession>.json``. Both raise
``RecordNotFoundError`` for a missing API/fixture record, without establishing
database-wide absence, and ``ConnectorError`` on failures.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict
from urllib.error import HTTPError, URLError

from sabueso._private.argdigest import arg_digest
from sabueso.core.alphafold_acquisition import note_response, observe
from sabueso.core.errors import ConnectorError, RecordNotFoundError
from sabueso.core.source_acquisition import capture_acquisitions
from sabueso.tools.db._http import stamp, urlopen
from sabueso.tools.db._record import online, source_record

ALPHAFOLD_API = "https://alphafold.ebi.ac.uk/api/prediction"


class OnlineAlphaFoldClient:
    def __init__(self, timeout: float = 30.0) -> None:
        self.timeout = timeout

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
        from sabueso.core.errors import ArgumentError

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
