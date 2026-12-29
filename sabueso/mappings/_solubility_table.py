"""Native CSV rows and concentration statements with their original qualifiers."""

import csv
import io
from math import isfinite

from sabueso.core.errors import ConnectorError
from sabueso.core.quantities import quantity_node
from sabueso.core.source_assertion_store import make_source_assertion


def rows(body, columns, count, key):
    try:
        reader = csv.DictReader(io.StringIO(body.decode("utf-8-sig"), newline=""))
        if reader.fieldnames != list(columns):
            raise ConnectorError("Unexpected solubility table columns.")
        result = list(reader)
    except (UnicodeError, csv.Error) as error:
        raise ConnectorError("Unreadable solubility CSV.") from error
    if (
        len(result) != count
        or any(
            None in row or None in row.values() or not row[key].strip()
            for row in result
        )
        or len({row[key] for row in result}) != count
    ):
        raise ConnectorError(
            "Expected complete solubility rows with distinct source IDs."
        )
    return result


def concentration(text, unit, *, allow_limits=False):
    """Keep the threshold out of the measured value slot."""
    number = text.strip()
    if not number and allow_limits:
        return None
    relation = None
    if allow_limits and number.startswith(("<", ">")):
        relation, number = number[0], number[1:].strip()
    try:
        amount = float(number)
        if not isfinite(amount) or amount < 0:
            raise ValueError
    except ValueError as error:
        raise ConnectorError("Invalid solubility concentration.") from error
    quantity = quantity_node(amount, unit)
    return {
        "value": quantity if relation is None else None,
        "limit": quantity if relation else None,
        "relation": relation,
        "reported_value": text,
        "basis": "solute_molar_concentration",
        "temperature": None,
        "pH": None,
        "solvent": None,
        "form": None,
        "uncertainty": None,
    }


def statement(record, number, column, key, value):
    doi = record["dataset_doi"]
    fact = make_source_assertion(
        f"properties.physchem.{key}",
        value,
        record["source"],
        f"{doi}/row/{number}",
        record["retrieved_at"],
        subject_ref=f"doi:{doi}/row/{number}",
    )
    fact["source"]["version"] = record["version"]
    fact["source_metadata"] = {
        "record_path": [record["file"], number, column],
        "file_sha256": record["release_sha256"],
        "release_files": record["release_files"],
        "original": record["record"][number - 1],
    }
    return fact
