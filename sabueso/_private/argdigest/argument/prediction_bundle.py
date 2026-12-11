"""Digest the explicit manifest of one prediction output."""

import re
from collections.abc import Mapping

from sabueso._private.argdigest._shared import refuse
from sabueso._private.argdigest.argument.expected_sha256 import digest_expected_sha256
from sabueso._private.argdigest.argument.path import digest_path


def digest_prediction_bundle(prediction_bundle, caller=None):
    def invalid():
        return refuse(
            "prediction_bundle",
            prediction_bundle,
            caller,
            "expected a model identity and explicit artifact paths with SHA-256 digests",
        )

    if not isinstance(prediction_bundle, Mapping):
        raise invalid()
    provider = prediction_bundle.get("provider")
    model_id = prediction_bundle.get("model_id")
    if (
        provider not in ("AlphaFold DB", "AlphaFold 3")
        or not isinstance(model_id, str)
        or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", model_id)
    ):
        raise invalid()
    version = prediction_bundle.get("version")
    sample = prediction_bundle.get("sample")
    rank = prediction_bundle.get("rank")
    accession = prediction_bundle.get("accession")
    if provider == "AlphaFold DB":
        if (
            not isinstance(accession, str)
            or not re.fullmatch(r"[A-Z0-9]+(?:-[0-9]+)?", accession)
            or sample is not None
            or rank is not None
            or (version is not None and (type(version) is not int or version < 1))
        ):
            raise invalid()
        allowed = {"coordinates", "pae", "plddt"}
    else:
        if (
            not isinstance(sample, str)
            or not sample
            or accession is not None
            or (version is not None and not isinstance(version, str))
            or (rank is not None and (type(rank) is not int or rank < 0))
        ):
            raise invalid()
        allowed = {"coordinates", "confidence", "summary"}
    artifacts = prediction_bundle.get("artifacts")
    if (
        not isinstance(artifacts, Mapping)
        or not artifacts.keys() <= allowed
        or "coordinates" not in artifacts
    ):
        raise invalid()
    result = {}
    for role, record in artifacts.items():
        if not isinstance(record, Mapping) or not record.get("sha256"):
            raise invalid()
        url = record.get("url")
        if url is not None and (
            not isinstance(url, str) or not url.startswith("https://")
        ):
            raise invalid()
        result[role] = {
            "path": digest_path(record.get("path"), caller=caller),
            "sha256": digest_expected_sha256(record["sha256"], caller=caller),
            "url": url,
        }
    return {
        "provider": provider,
        "model_id": model_id,
        "accession": accession,
        "version": version,
        "sample": sample,
        "rank": rank,
        "artifacts": result,
    }
