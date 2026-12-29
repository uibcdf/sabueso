"""SAMPL7 physical property data with exact compound and microstate links."""

from sabueso.core.errors import ConnectorError

from ._solubility_table import concentration, rows, statement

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
ID = "Molecule ID"
COLUMNS = (
    ID,
    "mp (°C)",
    "% Stability aq. buffer pH 7.4",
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


def map_reading(record, number):
    row = record["record"][number - 1]
    link = record["links"][number - 1]
    value = concentration(row[COLUMN], "mole / liter")
    # The paper's table footnote c states the method. Do not recalculate
    # these values from the logP column, which changed in release 1.1.
    value.update(
        row=number,
        compound_id=row[ID],
        experimental_id=link["identifiers"][EXPERIMENT],
        microstate_id=link["structure"][MICRO],
        solute_smiles=link["structure"][SMILES],
        solubility_type="intrinsic",
        measurement_kind="source_derived",
        reported_unit="mol/L",
        method="general_solubility_equation",
        method_source="doi:10.1016/j.ejmech.2021.113399",
    )
    fact = statement(record, number, COLUMN, PROPERTY, value)
    fact["source_metadata"]["link"] = link
    return fact
