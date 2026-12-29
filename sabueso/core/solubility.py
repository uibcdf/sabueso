"""Share one condition-independent BigSolDB read per CID within a query."""

from sabueso._private.argdigest import arg_digest

from .errors import ArgumentError, ConnectorError
from .molecular_properties import PROPERTIES
from .quantities import converted, quantity_node

SOLUBILITY_FIELDS = frozenset(
    key
    for key, definition in PROPERTIES.items()
    if definition.client_option == "bigsoldb_client"
)


@arg_digest()
def _digest_conditions(solvent=None, temperature=None):
    return solvent, temperature


def solubility_conditions(keys, solvent, temperature):
    if solvent is None and temperature is None:
        return None
    if SOLUBILITY_FIELDS.isdisjoint(keys):
        raise ArgumentError(
            "Solvent and temperature require solubility or molar_solubility from BigSolDB."
        )
    return _digest_conditions(solvent, temperature)


class SolubilityRows:
    def __init__(self, client):
        self.client = client
        self._by_cid = {}

    def _read(self, cid):
        from sabueso.mappings.bigsoldb import map_solubility
        from sabueso.tools.db.bigsoldb import get_solubility

        if cid not in self._by_cid:
            try:
                result = get_solubility(cid, self.client)
                self._by_cid[cid] = result["coverage"], map_solubility(result)
            except ConnectorError as exc:
                self._by_cid[cid] = str(exc)
                raise
        rows = self._by_cid[cid]
        if isinstance(rows, str):
            raise ConnectorError(rows)
        return rows

    def select(self, cid, filters, *, molar):
        from sabueso.mappings.bigsoldb import map_molar_solubility
        from sabueso.tools.db.bigsoldb import DOI, SHA256, SOURCE, VERSION

        status, rows = self._read(cid)
        solvent, bounds = filters or (None, None)
        scope = {
            "source": SOURCE,
            "release": VERSION,
            "status": status,
            "cid": cid,
            "dataset_doi": DOI,
            "release_sha256": SHA256,
            "source_rows": [
                {
                    "row": fact["source_metadata"]["record_path"][1],
                    "original": fact["source_metadata"]["original"],
                }
                for fact in rows
            ],
        }
        if filters:
            scope["selection"] = {
                "rule": "solubility_conditions@1",
                "solvent": solvent,
                "temperature_bounds": [quantity_node(x, "kelvin") for x in bounds]
                if bounds
                else None,
                "total_rows": len(rows),
            }
        chosen = []
        missing = []
        for row in rows:
            value = row["asserted_value"]
            if solvent is not None and solvent != value["solvent"].strip().casefold():
                continue
            if (
                bounds
                and not bounds[0]
                <= converted(value["temperature"]["value"])
                <= bounds[1]
            ):
                continue
            fact = map_molar_solubility(row) if molar else row
            if fact is None:
                missing.append(row["source_metadata"]["record_path"])
            else:
                chosen.append(fact)
        if filters:
            scope["selection"]["matching_rows"] = len(chosen) + len(missing)
        if missing:
            scope["missing_molar_values"] = missing
        return chosen, scope


def shared_rows(client):
    return None if client is None else SolubilityRows(client)
