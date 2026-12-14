"""Keep BigSolDB measurements and source-derived concentrations separate."""

from math import isfinite

from sabueso.core.errors import ConnectorError
from sabueso.core.quantities import quantity_node
from sabueso.core.source_assertion_store import make_source_assertion

FIELD = "properties.physchem.solubility"


def map_solubility(result):
    """Read each measured mole fraction on its recorded solvent and temperature."""
    subject = "pubchem:" + result["query"]["cid"]
    assertions = []
    seen = set()
    for row in result["record"]:
        number = row.get("row") if isinstance(row, dict) else None
        if type(number) is not int or number < 1 or number in seen:
            raise ConnectorError("Expected distinct, one-based BigSolDB row numbers.")
        seen.add(number)
        raw = row.get("record")
        if (
            not isinstance(raw, dict)
            or raw.get("PubChem_CID") != result["query"]["cid"]
        ):
            raise ConnectorError("A BigSolDB row points to a different PubChem CID.")
        try:
            if not all(
                isinstance(raw[k], str) and raw[k].strip()
                for k in ("SMILES_Solute", "Solvent", "SMILES_Solvent", "Source")
            ):
                raise ValueError("Incomplete native record.")
            if any(
                isinstance(raw[k], bool)
                for k in ("Solubility(mole_fraction)", "Temperature_K")
            ):
                raise ValueError("Invalid numeric column.")
            fraction = float(raw["Solubility(mole_fraction)"])
            kelvin = float(raw["Temperature_K"])
            if not (0 <= fraction <= 1 and isfinite(kelvin) and kelvin > 0):
                raise ValueError("Invalid mole fraction or temperature.")
            value = {
                "value": quantity_node(fraction, "dimensionless"),
                "basis": "solute_mole_fraction",
                "temperature": quantity_node(kelvin, "kelvin"),
                "solvent": raw["Solvent"],
                "solvent_smiles": raw["SMILES_Solvent"],
                "solute_smiles": raw["SMILES_Solute"],
                "form": None,
                "pH": None,
                "method": None,
                "measurement_kind": "experimental",
                "publication_ref": f"doi:{raw['Source']}",
            }
        except (KeyError, ValueError, TypeError, OverflowError) as exc:
            raise ConnectorError("Invalid BigSolDB measurement.") from exc
        assertion = make_source_assertion(
            FIELD,
            value,
            result["source"],
            f"{result['dataset_doi']}/row/{number}",
            result["retrieved_at"],
            subject_ref=subject,
        )
        assertion["source"]["version"] = result["version"]
        assertion["source_metadata"] = {
            "record_path": ["BigSolDBv2.0.csv", number],
            "file_sha256": result["release_sha256"],
            "original": raw,
        }
        assertions.append(assertion)
    return assertions


def map_molar_solubility(measurement):
    """Read the source-derived concentration from the very same original row."""
    metadata = measurement["source_metadata"]
    text = metadata["original"].get("Solubility(mol/L)")
    if text is None or (isinstance(text, str) and not text.strip()):
        return None
    try:
        amount = float(text)
        if isinstance(text, bool) or not isfinite(amount) or amount < 0:
            raise ValueError
    except (ValueError, TypeError, OverflowError) as exc:
        raise ConnectorError("Invalid BigSolDB molar concentration.") from exc
    source = measurement["source"]
    assertion = make_source_assertion(
        "properties.physchem.molar_solubility",
        {
            **measurement["asserted_value"],
            "value": quantity_node(amount, "mole / liter"),
            "basis": "solute_molar_concentration",
            "measurement_kind": "source_derived",
        },
        source["name"],
        source["record_id"],
        measurement["retrieved_at"],
        subject_ref=measurement["subject_ref"],
    )
    assertion["source"]["version"] = source["version"]
    assertion["source_metadata"] = {**metadata, "column": "Solubility(mol/L)"}
    return assertion
