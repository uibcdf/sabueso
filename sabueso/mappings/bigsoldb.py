"""Map the original BigSolDB mole fractions without converting concentrations."""

from math import isfinite

from sabueso.core.errors import ConnectorError
from sabueso.core.quantities import quantity_node
from sabueso.core.source_assertion_store import make_source_assertion

FIELD = "properties.physchem.solubility"


def map_solubility(result):
    """Read each measured mole fraction on its recorded solvent and temperature."""
    subject = "pubchem:" + result["query"]["cid"]
    assertions = []
    for row in result["record"]:
        raw = row["record"]
        if raw["PubChem_CID"] != result["query"]["cid"]:
            raise ConnectorError("A BigSolDB row points to a different PubChem CID.")
        try:
            fraction = float(raw["Solubility(mole_fraction)"])
            kelvin = float(raw["Temperature_K"])
            if not (0 <= fraction <= 1 and isfinite(kelvin) and kelvin > 0):
                raise ValueError("Invalid mole fraction or temperature.")
            if not all(
                raw[k] for k in ("SMILES_Solute", "Solvent", "SMILES_Solvent", "Source")
            ):
                raise ValueError("Incomplete native record.")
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
        except (KeyError, ValueError) as exc:
            raise ConnectorError("Invalid BigSolDB measurement.") from exc
        assertion = make_source_assertion(
            FIELD,
            value,
            result["source"],
            f"{result['dataset_doi']}/row/{row['row']}",
            result["retrieved_at"],
            subject_ref=subject,
        )
        assertion["source"]["version"] = result["version"]
        assertion["source_metadata"] = {
            "record_path": ["BigSolDBv2.0.csv", row["row"]],
            "file_sha256": result["release_sha256"],
            "original": raw,
        }
        assertions.append(assertion)
    return assertions
