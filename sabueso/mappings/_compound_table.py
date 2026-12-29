"""Native compound rows, their assertions and the separately cited protocol."""

import csv
import io
from collections.abc import Callable
from dataclasses import dataclass
from math import isfinite

from sabueso.core.errors import ConnectorError
from sabueso.core.quantities import is_quantity_node, quantity_node, to_quantity
from sabueso.core.source_assertion_store import make_source_assertion


@dataclass(frozen=True)
class Column:
    """A release column can have a separately curated publication method."""

    family: str
    assertion: Callable
    protocol: Callable | None = None

    def read(self, record, numbers, selection):
        facts, missing = [], []
        for number in numbers:
            fact = self.assertion(record, number)
            if fact is None:
                missing.append(number)
            else:
                facts.append(fact)
        coverage = {"missing_value_rows": missing} if missing else {}
        return facts, coverage, _status(facts, missing)

    def project(self, fact):
        protocol = self.protocol(fact) if self.protocol else None
        return reading(fact, protocol), protocol


def _status(facts, gaps):
    if not facts:
        return "not_stated"
    return "partial" if gaps else "known"


@dataclass(frozen=True)
class Series:
    """Several independently cited columns answer one property on each row."""

    family: str
    select: Callable
    reading: Callable

    def read(self, record, numbers, selection):
        facts, coverage = self.select(record, numbers, selection)
        gaps = coverage["missing_cells"] or coverage["review_item_indices"]
        return facts, coverage, _status(facts, gaps)

    def project(self, fact):
        return self.reading(fact), None


def reading(fact, protocol=None):
    """Project a detached value without attributing protocol details to the CSV."""
    item = dict(fact["asserted_value"])
    if protocol:
        conditions = {
            **protocol["asserted_value"],
            "method_source": protocol["subject_ref"],
        }
        if item.keys() & conditions.keys():
            raise ConnectorError(
                "Protocol fields must not replace the original observation."
            )
        item.update(conditions)
    return {key: _typed(value) for key, value in item.items()}


def _typed(value):
    if is_quantity_node(value):
        return to_quantity(value)
    if isinstance(value, list):
        return [_typed(v) for v in value]
    return value


def rows(body, columns, count, key):
    try:
        reader = csv.DictReader(io.StringIO(body.decode("utf-8-sig"), newline=""))
        if reader.fieldnames != list(columns):
            raise ConnectorError("Unexpected compound table columns.")
        result = list(reader)
    except (UnicodeError, csv.Error) as error:
        raise ConnectorError("Unreadable compound CSV.") from error
    if (
        len(result) != count
        or any(
            None in row or None in row.values() or not row[key].strip()
            for row in result
        )
        or len({row[key] for row in result}) != count
    ):
        raise ConnectorError(
            "Expected complete compound rows with distinct source IDs."
        )
    return result


def nonnegative_measurement(text, unit, *, allow_limits=False):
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
        raise ConnectorError("Invalid nonnegative measurement or limit.") from error
    quantity = quantity_node(amount, unit)
    return {
        "value": quantity if relation is None else None,
        "limit": quantity if relation else None,
        "relation": relation,
        "reported_value": text,
    }


def concentration(text, unit, *, allow_limits=False):
    value = nonnegative_measurement(text, unit, allow_limits=allow_limits)
    if value is None:
        return None
    return {
        **value,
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
