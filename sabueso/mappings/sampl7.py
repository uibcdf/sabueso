"""SAMPL7 physical property data with exact compound and microstate links."""

from sabueso.core.errors import ConnectorError
from sabueso.core.quantities import quantity_node
from sabueso.core.source_assertion_store import make_acquisition, make_source_assertion

from ._compound_table import Column, concentration, rows, statement

SOURCE = "SAMPL7"
DOI = "10.5281/zenodo.5637494"
RELEASE = "1.1"
FILENAME = "Experimental_Properties_of_SAMPL7_Compounds.csv"
SHA256 = "c45684d72dc095b2d999d98f5035849c80ae3ccf75c083d763e20a1015cb4121"
IDS = "experimental_ID_and_SAMPL7_molecule_ID_table.csv"
STRUCTURES = "molecule_ID_and_SMILES.csv"
ROWS = 22
COLUMN = "Intrinsic solubility (mol/L)"
PROPERTY = "intrinsic_solubility"
STABILITY = "chemical_stability"
STABILITY_COLUMN = "% Stability aq. buffer pH 7.4"
PAPER = "doi:10.1016/j.ejmech.2021.113399"
ID = "Molecule ID"
COLUMNS = (
    ID,
    "mp (°C)",
    STABILITY_COLUMN,
    COLUMN,
    "logP ",
    "logP error",
    "logD7.4",
    "logD7.4 error",
    "PAMPA Pe (cm/s)",
    "PAMPA % retention",
    "PAMPA logPapp",
    "PAMPA logPapp error",
    "pKa",
    "pKa error",
)
CHALLENGE = "SAMPL7 Molecule ID"
EXPERIMENT = "Experimental Molecule ID"
MICRO = "microstate ID"
SMILES = "canonical isomeric SMILES"


def parse(files):
    records = rows(files[FILENAME], COLUMNS, ROWS, ID)
    ids = rows(files[IDS], (CHALLENGE, EXPERIMENT), ROWS, CHALLENGE)
    structures = rows(files[STRUCTURES], (MICRO, SMILES), ROWS, MICRO)
    by_id = {r[CHALLENGE]: (i, r) for i, r in enumerate(ids, 1)}
    by_micro = {r[MICRO]: (i, r) for i, r in enumerate(structures, 1)}
    if {r[EXPERIMENT] for r in ids} != {str(i) for i in range(11, 33)}:
        raise ConnectorError("Unexpected SAMPL7 experimental identifiers.")
    links = []
    for row in records:
        try:
            id_row, match = by_id[row[ID]]
            structure_row, structure = by_micro[row[ID] + "_micro000"]
        except KeyError as error:
            raise ConnectorError("Missing exact SAMPL7 identifier link.") from error
        if not structure[SMILES].strip():
            raise ConnectorError("Missing SAMPL7 challenge structure.")
        links.append(
            {
                "id_row": id_row,
                "structure_row": structure_row,
                "identifiers": match,
                "structure": structure,
            }
        )
    return {"record": records, "links": links}


def _linked_statement(record, number, column, key, value):
    row = record["record"][number - 1]
    link = record["links"][number - 1]
    value.update(
        row=number,
        compound_id=row[ID],
        experimental_id=link["identifiers"][EXPERIMENT],
        microstate_id=link["structure"][MICRO],
        solute_smiles=link["structure"][SMILES],
    )
    fact = statement(record, number, column, key, value)
    fact["source_metadata"]["link"] = link
    return fact


def map_reading(record, number):
    value = concentration(record["record"][number - 1][COLUMN], "mole / liter")
    # The paper's table footnote c states the method. Do not recalculate
    # these values from the logP column, which changed in release 1.1.
    value.update(
        solubility_type="intrinsic",
        measurement_kind="source_derived",
        reported_unit="mol/L",
        method="general_solubility_equation",
        method_source=PAPER,
    )
    return _linked_statement(record, number, COLUMN, PROPERTY, value)


def map_stability(record, number):
    """Preserve the original percentage and the nominal pH in the column name."""
    text = record["record"][number - 1][STABILITY_COLUMN]
    try:
        percent = float(text)
        if not 0 <= percent <= 100:
            raise ValueError
    except ValueError as error:
        raise ConnectorError("Invalid SAMPL7 stability percentage.") from error
    value = {
        "value": quantity_node(percent, "percent"),
        "reported_value": text,
        "reported_unit": "%",
        "ph": quantity_node(7.4, "dimensionless"),
        "reported_ph": "7.4",
        "uncertainty": None,
    }
    return _linked_statement(record, number, STABILITY_COLUMN, STABILITY, value)


def stability_protocol():
    """Reviewed method for Table 1 compounds 11–32, linked by the SAMPL7 ID file."""
    fact = make_source_assertion(
        "properties.physchem.chemical_stability.protocol",
        {
            "endpoint": "compound_remaining",
            "measurement_kind": "experimental",
            "method": "relative_lc_ms_peak_area",
            "duration": quantity_node(5, "hour"),
            "test_concentration": quantity_node(100, "micromolar"),
            "medium": "BICCA simulated intestinal fluid",
            "pancreatin": False,
            "buffer_ph_range": [quantity_node(x, "dimensionless") for x in (7.4, 7.6)],
            "reported_buffer_ph_range": "7.40–7.60",
            "temperature": None,
            "reported_temperature": "room temperature",
        },
        "Literature",
        PAPER,
        None,
        source_type="literature",
        subject_ref=PAPER,
        acquisition=make_acquisition("curation"),
    )
    fact["source_metadata"] = {
        "locators": ["Table 1, footnote b", "Stability Studies"],
        "url": "https://escholarship.org/content/qt3k75582x/qt3k75582x.pdf",
    }
    return fact


READERS = {
    PROPERTY: Column("solubility", map_reading),
    STABILITY: Column("stability", map_stability, stability_protocol),
}
