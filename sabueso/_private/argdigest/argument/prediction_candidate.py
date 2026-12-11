"""Digest an AlphaFold DB candidate selected from the provider's reading."""

import re
from collections.abc import Mapping

from sabueso._private.argdigest._shared import refuse


def digest_prediction_candidate(prediction_candidate, caller=None):
    if isinstance(prediction_candidate, Mapping):
        model_id = prediction_candidate.get("model_id")
        version = prediction_candidate.get("version")
        artifacts = prediction_candidate.get("artifacts")
        if (
            isinstance(model_id, str)
            and re.fullmatch(r"AF-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", model_id)
            and len(model_id) <= 128
            and type(version) is int
            and version > 0
            and isinstance(artifacts, Mapping)
            and "coordinates" in artifacts
        ):
            return prediction_candidate
    raise refuse(
        "prediction_candidate",
        prediction_candidate,
        caller,
        "expected a versioned AlphaFold DB candidate with a ModelCIF link",
    )
