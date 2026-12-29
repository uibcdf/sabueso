"""Index attributed compound measurements without inferring conditions from text."""

from copy import deepcopy
from math import isfinite

from sabueso.core.errors import ConnectorError
from sabueso.core.quantities import CHEMBL_UNITS, quantity_node, to_quantity
from sabueso.core.source_assertion_store import make_source_assertion


def _quantity(value, unit):
    if isinstance(value, bool) or not isinstance(value, (float, int, str)):
        return None
    if not isinstance(unit, str) or unit not in _UNITS:
        return None
    try:
        number = float(value)
    except (ValueError, OverflowError):
        return None
    if not isfinite(number):
        return None
    scale, spelling = _UNITS[unit]
    return (
        to_quantity(quantity_node(number * scale, spelling))
        if isfinite(number * scale)
        else None
    )


_UNITS = {
    **{name: (1, spelling) for name, spelling in CHEMBL_UNITS.items()},
    "g/100mL": (10, "gram / liter"),
    "g/L": (1, "gram / liter"),
    "mg/L": (1, "milligram / liter"),
    "mg/mL": (1, "milligram / milliliter"),
    "cm/s": (1, "centimeter / second"),
    "mL/min/kg": (1, "milliliter / minute / kilogram"),
}


def _measurement(row, prefix=""):
    relation = row.get(prefix + "relation")
    amount = _quantity(row.get(prefix + "value"), row.get(prefix + "units"))
    return {
        prefix + "type": row.get(prefix + "type"),
        prefix + "relation": relation,
        prefix + "quantity": amount if relation == "=" else None,
        prefix + "limit": amount if relation in ("<", ">", "<=", ">=") else None,
    }


def validate_tested_rows(rows, identifier, previous=0):
    """Check the requested order and references before acquiring any context."""
    for row in rows:
        if not isinstance(row, dict) or row.get("molecule_chembl_id") != identifier:
            raise ConnectorError("ChEMBL activity belongs to another tested molecule.")
        if any(
            row.get(field) is not None and not isinstance(row[field], str)
            for field in ("assay_chembl_id", "document_chembl_id", "target_chembl_id")
        ):
            raise ConnectorError("Malformed ChEMBL activity references.")
        key = row.get("activity_id")
        if type(key) is not int or key <= previous:
            raise ConnectorError("Missing, repeated or unordered ChEMBL activity ID.")
        previous = key


def activity_index(response, identifier):
    """Keep tested and parent IDs separate, with a locator for each activity."""
    rows = response["activities"]
    validate_tested_rows(rows, identifier)
    observations = []
    for pos, row in enumerate(rows):
        key = row["activity_id"]
        fact = make_source_assertion(
            "properties.experimental.activity",
            deepcopy(row),
            "ChEMBL",
            str(key),
            response.get("retrieved_at"),
            subject_ref=f"chembl:{identifier}",
        )
        fact["source"]["version"] = response.get("version")
        fact["source_metadata"] = {"record_path": ["activities", pos]}
        observations.append(
            {
                "activity_id": key,
                "target_id": row.get("target_chembl_id"),
                "target_name": row.get("target_pref_name"),
                "target_organism": row.get("target_organism"),
                "assay_id": row.get("assay_chembl_id"),
                "document_id": row.get("document_chembl_id"),
                **_measurement(row),
                **_measurement(row, "standard_"),
                "assertion": fact,
            }
        )
    return observations


def experimental_index(record, cid, retrieved_at):
    """Preserve the PUG-View hierarchy, contributors, qualifiers and reference gaps."""
    if (
        not isinstance(record, dict)
        or record.get("RecordType") != "CID"
        or str(record.get("RecordNumber")) != cid
    ):
        raise ConnectorError("Unexpected PUG-View compound identity.")
    refs = {}
    for ref in _objects(record, "Reference"):
        key = ref.get("ReferenceNumber")
        if type(key) is not int or key <= 0 or key in refs:
            raise ConnectorError("Invalid PUG-View reference number.")
        refs[key] = ref

    result = []
    found = False

    def visit(parent, path, headings):
        nonlocal found
        for i, section in enumerate(_objects(parent, "Section")):
            name = section.get("TOCHeading")
            if not isinstance(name, str) or not name.strip():
                raise ConnectorError("Missing PUG-View heading.")
            labels = [*headings, name]
            location = [*path, "Section", i]
            if "Experimental Properties" in labels:
                found = True
                for j, info in enumerate(_objects(section, "Information")):
                    ref = info.get("ReferenceNumber")
                    if ref is not None and (type(ref) is not int or ref <= 0):
                        raise ConnectorError("Invalid PUG-View information reference.")
                    locator = [*location, "Information", j]
                    source = refs.get(ref)
                    fact = make_source_assertion(
                        "properties.experimental.annotation",
                        {
                            "headings": labels,
                            "information": deepcopy(info),
                            "reference": deepcopy(source),
                        },
                        "PubChem",
                        f"CID:{cid}/" + "/".join(map(str, locator)),
                        retrieved_at,
                        subject_ref=f"pubchem:{cid}",
                    )
                    fact["source_metadata"] = {"record_path": locator}
                    value = info.get("Value", {})
                    if not isinstance(value, dict):
                        raise ConnectorError("Invalid PUG-View value.")
                    numbers = value.get("Number")
                    amount = None
                    if (
                        isinstance(numbers, list)
                        and len(numbers) == 1
                        and not value.get("Qualifier")
                        and not info.get("Qualifier")
                        and not value.get("StringWithMarkup")
                    ):
                        amount = _quantity(numbers[0], value.get("Unit"))
                    result.append(
                        {
                            "heading": name,
                            "reference_number": ref,
                            "reference_status": "not_stated"
                            if ref is None
                            else "linked"
                            if source
                            else "unresolved",
                            "quantity": amount,
                            "assertion": fact,
                        }
                    )
            visit(section, location, labels)

    visit(record, [], [])
    if not found:
        raise ConnectorError(
            "Missing Experimental Properties section in PUG-View response."
        )
    return result


def _objects(record, key):
    items = record.get(key, [])
    if not isinstance(items, list) or any(not isinstance(x, dict) for x in items):
        raise ConnectorError(f"Invalid PUG-View {key} list.")
    return items
