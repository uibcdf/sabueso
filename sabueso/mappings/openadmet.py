"""Read the reported ExpansionRx measurements from the complete raw table."""

from decimal import Decimal
from functools import partial

from sabueso.core.errors import ConnectorError
from sabueso.core.quantities import quantity_node

from ._compound_table import (
    Column,
    Series,
    concentration,
    nonnegative_measurement,
    reading,
    rows,
    statement,
)

SOURCE = "OpenADMET ExpansionRx"
DOI = "10.5281/zenodo.21504733"
RELEASE = "v1"
FILENAME = "expansion_data_raw.csv"
SHA256 = "f674ec74cca1146bc386f832a32d4b8d921d3c312f92cb436cc005901c724a3c"
ROWS = 7618
ID = "Molecule Name"
COLUMN = "KSOL"
PROPERTY = "kinetic_solubility"
CLEARANCE = "microsomal_clearance"
ASSAYS = {"human": "HLM CLint", "rat": "RLM CLint", "mouse": "MLM CLint"}
PAPP = "Caco-2 Permeability Papp A>B"
EFFLUX = "Caco-2 Permeability Efflux"
MATRICES = {"MPPB": "plasma", "MBPB": "brain", "MGMB": "gastrocnemius_muscle"}
ENDPOINTS = {
    "caco2_permeability": (PAPP,),
    "caco2_efflux_ratio": (EFFLUX,),
    "fraction_unbound": tuple(MATRICES),
}
COLUMNS = (
    ID,
    "SMILES",
    "LogD",
    COLUMN,
    *ASSAYS.values(),
    PAPP,
    EFFLUX,
    *MATRICES,
)


def parse(files):
    records = rows(files[FILENAME], COLUMNS, ROWS, ID)
    if any(not row["SMILES"].strip() for row in records):
        raise ConnectorError("Missing ExpansionRx structure.")
    return {"record": records}


def map_reading(record, number):
    row = record["record"][number - 1]
    value = concentration(row[COLUMN], "micromolar", allow_limits=True)
    if value is None:
        return None
    # The release description supplies the unit. The raw header only says KSOL.
    value.update(
        row=number,
        compound_id=row[ID],
        solute_smiles=row["SMILES"],
        solubility_type="kinetic",
        measurement_kind="experimental",
        reported_unit="uM",
        unit_source=f"doi:{DOI}",
        method=None,
    )
    return statement(record, number, COLUMN, PROPERTY, value)


def _clearance(record, number, species):
    row = record["record"][number - 1]
    column = ASSAYS[species]
    value = nonnegative_measurement(row[column], "mL/min/kg", allow_limits=True)
    if value is None:
        return None
    value.update(
        row=number,
        compound_id=row[ID],
        smiles=row["SMILES"],
        endpoint=column,
        species=species,
        preparation="liver_microsomes",
        measurement_kind="experimental",
        reported_unit="mL/min/kg",
        unit_source=f"doi:{DOI}",
        normalization="per_kilogram",
        scaling_method=None,
        method=None,
        temperature=None,
        pH=None,
        duration=None,
        uncertainty=None,
    )
    return statement(record, number, column, CLEARANCE, value)


def _needs_review(fact):
    value = fact["asserted_value"]
    return value["relation"] == "<" and value["limit"]["value"] == 0


def _project(fact, *, rule):
    """Keep a questionable upper bound visible without changing its assertion."""
    item = reading(fact)
    if _needs_review(fact):
        item["review"] = {
            "rule": rule,
            "reason": "strict_upper_bound_at_zero",
        }
    return item


def select_clearance(record, numbers, assay_species):
    """Read every requested source cell in row and column order."""
    species = [assay_species] if assay_species is not None else list(ASSAYS)
    facts, missing, review = [], [], []
    for number in numbers:
        for name in species:
            fact = _clearance(record, number, name)
            if fact is None:
                missing.append({"row": number, "column": ASSAYS[name], "species": name})
                continue
            if _needs_review(fact):
                review.append(len(facts))
            facts.append(fact)
    return facts, {
        "selection": {
            "rule": "microsomal_clearance_species@1",
            "assay_species": assay_species,
            "columns": [ASSAYS[name] for name in species],
        },
        "missing_cells": missing,
        "review_item_indices": review,
    }


def _observation(record, number, key, column):
    row = record["record"][number - 1]
    unit = "percent" if column in MATRICES else "dimensionless"
    if column == PAPP:
        unit = "centimeter / second"
    value = nonnegative_measurement(row[column], unit, allow_limits=True)
    if value is None:
        return None
    field = "limit" if value["relation"] else "value"
    amount = value[field]["value"]
    if column == PAPP:
        # The deposit gives Papp in multiples of 10^-6 cm/s.
        value[field] = quantity_node(float(Decimal(str(amount)).scaleb(-6)), unit)
        value.update(reported_unit="10^-6 cm/s", direction="A>B", system="Caco-2")
    elif column == EFFLUX:
        value.update(reported_unit="ratio", system="Caco-2")
    else:
        if amount > 100:
            raise ConnectorError("ExpansionRx percentage exceeds 100.")
        value.update(
            reported_unit="% Unbound",
            species="mouse",
            matrix=MATRICES[column],
            basis="unbound",
        )
    value.update(
        row=number,
        compound_id=row[ID],
        smiles=row["SMILES"],
        endpoint=column,
        measurement_kind="experimental",
        unit_source=f"doi:{DOI}",
        method=None,
        pH=None,
        temperature=None,
        uncertainty=None,
    )
    return statement(record, number, column, key, value)


def _select(record, numbers, selection, *, key):
    facts, missing, review = [], [], []
    for number in numbers:
        for column in ENDPOINTS[key]:
            fact = _observation(record, number, key, column)
            if fact is None:
                missing.append({"row": number, "column": column})
                continue
            if _needs_review(fact):
                review.append(len(facts))
            facts.append(fact)
    return facts, {"missing_cells": missing, "review_item_indices": review}


READERS = {
    PROPERTY: Column("solubility", map_reading),
    CLEARANCE: Series(
        "clearance",
        select_clearance,
        partial(_project, rule="openadmet_clearance_limit@1"),
    ),
    **{
        key: Series(
            "expansion",
            partial(_select, key=key),
            partial(_project, rule="openadmet_nonnegative_limit@1"),
        )
        for key in ENDPOINTS
    },
}
