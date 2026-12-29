"""Read kinetic solubility from the raw ExpansionRx release, including limits."""

from sabueso.core.errors import ConnectorError

from ._compound_table import Column, concentration, rows, statement

SOURCE = "OpenADMET ExpansionRx"
DOI = "10.5281/zenodo.21504733"
RELEASE = "v1"
FILENAME = "expansion_data_raw.csv"
SHA256 = "f674ec74cca1146bc386f832a32d4b8d921d3c312f92cb436cc005901c724a3c"
ROWS = 7618
ID = "Molecule Name"
COLUMN = "KSOL"
PROPERTY = "kinetic_solubility"
COLUMNS = (
    ID,
    "SMILES",
    "LogD",
    COLUMN,
    "HLM CLint",
    "RLM CLint",
    "MLM CLint",
    "Caco-2 Permeability Papp A>B",
    "Caco-2 Permeability Efflux",
    "MPPB",
    "MBPB",
    "MGMB",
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


READERS = {PROPERTY: Column("solubility", map_reading)}
