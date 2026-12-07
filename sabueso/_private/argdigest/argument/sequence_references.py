import re
from copy import deepcopy

from sabueso._private.argdigest._shared import refuse


def digest_sequence_references(sequence_references, caller=None):
    """Reference accession, amino acid sequence and source location for comparison."""
    if sequence_references is None:
        return None
    if isinstance(sequence_references, dict) and all(
        isinstance(accession, str)
        and accession
        and isinstance(record, dict)
        and isinstance(record.get("source"), str)
        and record["source"]
        and isinstance(record.get("sequence"), str)
        and re.fullmatch(r"[A-Z]+", record["sequence"])
        and (record.get("record") is None or isinstance(record["record"], str))
        and (record.get("version") is None or type(record["version"]) in (int, str))
        for accession, record in sequence_references.items()
    ):
        return deepcopy(sequence_references)
    raise refuse(
        "sequence_references",
        sequence_references,
        caller,
        "expected source-backed protein sequences keyed by accession",
    )
