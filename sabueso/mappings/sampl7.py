"""SAMPL7 physical property data with exact compound and microstate links."""

from math import isfinite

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
PKA_FILE = "pKa_experimental_values.csv"
PKA_ROWS = 20
PKA_SMILES = "Isomeric SMILES"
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


def stability_protocol(fact=None):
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


def pka_links(record, body):
    """Match by the declared challenge ID. Neither row order nor a graph joins the tables."""
    columns = (ID, "pKa mean", "pKa SEM", "Assay Type", PKA_SMILES)
    data = rows(body, columns, PKA_ROWS, ID)
    by_id = {row[ID]: (i, row) for i, row in enumerate(data, 1)}
    result = []
    for row, link in zip(record["record"], record["links"], strict=True):
        number, match = by_id.pop(row[ID], (None, None))
        if match is None:
            if row["pKa"] != ">12" or row["pKa error"] != "":
                raise ConnectorError("Missing SAMPL7 pKa mean or unexpected limit.")
        elif (
            not match[PKA_SMILES].strip()
            or not match["Assay Type"].strip()
            or (row["pKa"], row["pKa error"]) != (match["pKa mean"], match["pKa SEM"])
        ):
            raise ConnectorError("Inconsistent SAMPL7 pKa and macrostate records.")
        result.append({**link, "pka_row": number, "pka_record": match})
    if by_id:
        raise ConnectorError("Unmatched SAMPL7 pKa record.")
    return result


def lookup_smiles(link):
    """The macrostate file supplies its own representation for measured means."""
    if link.get("pka_record") is not None:
        return link["pka_record"][PKA_SMILES]
    return link["structure"][SMILES]


def map_pka(record, number):
    row = record["record"][number - 1]
    link = record["links"][number - 1]
    macro = link["pka_record"]
    text, error = row["pKa"], row["pKa error"]
    try:
        amount = float(text if macro else text.removeprefix(">"))
        sem = float(error) if macro else None
        if not isfinite(amount) or (sem is not None and (not isfinite(sem) or sem < 0)):
            raise ValueError
    except ValueError as exc:
        raise ConnectorError("Invalid SAMPL7 pKa or SEM.") from exc
    quantity = quantity_node(amount, "dimensionless")
    value = {
        "row": number,
        "compound_id": row[ID],
        "experimental_id": link["identifiers"][EXPERIMENT],
        "smiles": lookup_smiles(link),
        "smiles_source": PKA_FILE if macro else STRUCTURES,
        "endpoint": "pKa",
        "reported_value": text,
        "reported_error": error,
        "value": quantity if macro else None,
        "statistic": "mean" if macro else None,
        "scale": "macroscopic" if macro else None,
        "relation": None if macro else ">",
        "limit": None if macro else quantity,
        "uncertainty": quantity_node(sem, "dimensionless"),
        "uncertainty_kind": "standard_error_of_mean" if macro else None,
        "type": None,
        "reference_codes": None,
        "species": None,
        "step": None,
        "site": None,
        "form": None,
        "temperature": None,
        "ionic_strength": None,
    }
    fact = statement(record, number, "pKa", "pka", value)
    metadata = fact["source_metadata"]
    metadata["link"] = link
    paths = [metadata.pop("record_path"), [FILENAME, number, "pKa error"]]
    if macro:
        metadata["pka_retrieved_at"] = record["pka_retrieved_at"]
        paths.extend(
            [PKA_FILE, link["pka_row"], key] for key in ("pKa mean", "pKa SEM")
        )
    metadata["locators"] = paths
    return fact


def pka_protocol(fact):
    """Francisco et al. distinguish compounds 16 and 25 in their methods."""
    extrapolated = fact["asserted_value"]["experimental_id"] in {"16", "25"}
    protocol = make_source_assertion(
        "properties.physchem.pka.protocol",
        {
            "method": "potentiometric_titration",
            "instrument": "Sirius T3",
            "minimum_titrations": 3,
            "titration_ph_range": [
                quantity_node(x, "dimensionless") for x in (1.8, 12.2)
            ],
            "electrolyte": "KCl",
            "electrolyte_concentration": quantity_node(0.15, "mole / liter"),
            "solvent": "water",
            "measurement_kind": "extrapolated" if extrapolated else "experimental",
            "cosolvent": "methanol" if extrapolated else None,
            "extrapolation": "Yasuda-Shedlovsky" if extrapolated else None,
            "target_cosolvent_fraction": quantity_node(0, "percent")
            if extrapolated
            else None,
        },
        "Literature",
        PAPER,
        None,
        source_type="literature",
        subject_ref=PAPER,
        acquisition=make_acquisition("curation"),
    )
    protocol["source_metadata"] = {
        "locators": [
            "Table 1, footnote j",
            "Determination of Physicochemical Properties",
        ],
        "url": "https://escholarship.org/content/qt3k75582x/qt3k75582x.pdf",
    }
    return protocol


READERS = {
    PROPERTY: Column("solubility", map_reading),
    STABILITY: Column("stability", map_stability, stability_protocol),
    "pka": Column("sampl7_pka", map_pka, pka_protocol),
}
