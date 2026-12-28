"""Native positions and individual reported endpoints in the August 2024 table."""

import csv
import io
from math import isfinite

from sabueso.core.errors import ConnectorError
from sabueso.core.quantities import quantity_node
from sabueso.core.source_assertion_store import make_source_assertion

SOURCE = "Zenodo 13208946"
DOI = "10.5281/zenodo.13208946"
RELEASE = "2024-08-04"
FILENAME = "LOGD_DATABASE_AUG24.csv"
SHA256 = "59a59269a4c4fd525525bbe2b8026e6d61abad894fcb6ed1b581e98189c2d0b7"
ROWS = 297
COLUMNS = (
    "Name",
    "SMILES",
    "type",
    "logPN",
    "ref logPN",
    "method logPN",
    "pKa",
    "ref pKa",
    "logPI",
    "ref logPI",
    "method logPI",
    "pH",
    "logD",
    "ref logD",
    "method logD",
)
ENDPOINTS = {"logd": ("logD",), "partition_coefficients": ("logPN", "logPI")}


def parse(body):
    """Read the original columns literally, including blank methods and references."""
    try:
        reader = csv.DictReader(
            io.StringIO(body.decode("utf-8-sig"), newline=""), strict=True
        )
        if tuple(reader.fieldnames or ()) != COLUMNS:
            raise ConnectorError("Unexpected octanol/water header.")
        records = list(reader)
        if len(records) != ROWS:
            raise ConnectorError("Incomplete octanol/water table.")
        for row in records:
            if None in row or None in row.values() or not row["SMILES"].strip():
                raise ConnectorError("Invalid octanol/water row.")
            for key in ("logPN", "logPI", "logD", "pH"):
                if key == "pH" and not row[key].strip():
                    continue
                if not isfinite(float(row[key])):
                    raise ValueError
    except (csv.Error, UnicodeError, ValueError) as exc:
        raise ConnectorError("Invalid octanol/water release data.") from exc
    return records


def map_reading(record, row_number, endpoint):
    """One statement per endpoint and one-based native row, with its own citation."""
    row = record["record"][row_number - 1]
    field = "logd" if endpoint == "logD" else "partition_coefficients"
    value = {
        "row": row_number,
        "name": row["Name"],
        "smiles": row["SMILES"],
        "type": row["type"],
        "endpoint": endpoint,
        "value": quantity_node(float(row[endpoint]), "dimensionless"),
        "reported_value": row[endpoint],
        "relation": None,
        "phases": ("n-octanol", "water"),
        "method": row["method " + endpoint] or None,
        "reference_codes": row["ref " + endpoint] or None,
        "temperature": None,
        "uncertainty": None,
        "form": None,
    }
    if endpoint == "logD":
        value["reported_ph"] = row["pH"] or None
        value["ph"] = (
            quantity_node(float(row["pH"]), "dimensionless")
            if row["pH"].strip()
            else None
        )
    else:
        value["species"] = "neutral" if endpoint == "logPN" else "ionized"
    fact = make_source_assertion(
        f"properties.physchem.{field}",
        value,
        SOURCE,
        f"{DOI}/row/{row_number}",
        record["retrieved_at"],
        subject_ref=f"doi:{DOI}/row/{row_number}",
    )
    fact["source"]["version"] = RELEASE
    fact["source_metadata"] = {
        "record_path": [FILENAME, row_number, endpoint],
        "file_sha256": SHA256,
        "original": dict(row),
    }
    return fact
