"""Preserve the selected curation as a SourceAssertion about an OpenPLBind record."""

import math
import re

from sabueso.core.quantities import CONCENTRATION_UNIT, quantity_node
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.tools.db.openplbind import (
    KIND,
    RELEASE,
    RELEASE_FILES,
    SOURCE,
    OpenPLBindIntegrityError,
    OpenPLBindJoinError,
    _selected_record,
)

_NUMBER = r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
_PLUS_MINUS = re.compile(rf"{_NUMBER}\s*±\s*({_NUMBER})")
_CONCENTRATION_UNITS = {
    "M": "molar",
    "mM": "millimolar",
    "µM": "micromolar",
    "µmol/L": "micromolar",
    "nM": "nanomolar",
    "nmol/L": "nanomolar",
    "pM": "picomolar",
    "fM": "femtomolar",
    "aM": "attomolar",
}


def _quantity(literal, unit):
    if literal == "":
        return None
    value = float(literal)
    if not math.isfinite(value) or value < 0:
        raise ValueError("Expected a finite nonnegative quantity.")
    return quantity_node(value, unit)


def map_selected_affinity(envelope):
    """Map a qualified local response and preserve its native measurement labels."""
    try:
        if (envelope["source"], envelope["kind"], envelope["version"]) != (
            SOURCE,
            KIND,
            RELEASE,
        ):
            raise ValueError("Unexpected source, kind or release.")
        pdb_id = envelope["query"]["pdb_id"]
        receipts = envelope["snapshot_receipts"]
        for name, (_, digest) in RELEASE_FILES.items():
            if receipts[name]["document_sha256"] != digest:
                raise ValueError(f"Unexpected digest for {name}.")
        manifest = envelope["record"]["training_manifest"]
        structure = envelope["record"]["structure_index"]
        catalog = envelope["record"]["catalog"]
        if (manifest["pdb_id"], structure["pdb_id"], catalog["id"]) != (pdb_id,) * 3:
            raise OpenPLBindJoinError(
                "OpenPLBind row IDs differ from the selected PDB ID."
            )
        _selected_record(pdb_id, manifest, structure, catalog)

        asserted = {
            "pdb_id": pdb_id,
            "ligand_instance": {
                "component_id": structure["component_key"],
                "auth_asym_id": structure["chain_id"],
                "label_asym_id": structure["asym_id"],
                "auth_seq_id": structure["residue_number"],
                "selection_status": structure["selection_status"],
            },
            "reported_measurement": {
                "metric": manifest["source_metric"],
                "qualifier": manifest["source_qualifier"],
                "value": manifest["value"],
                "unit": manifest["unit"],
                "assay_type": manifest["assay_type"],
                "assay_context": manifest["assay_context"],
                "protein_name": manifest["protein_name"],
                "species": manifest["species"],
                "construct": manifest["construct"],
                "mutation": manifest["mutation"],
                "ligand_label": manifest["focal_ligand"],
                "annotation_index": manifest["selected_annotation_index"],
                "annotation_count": manifest["activity_measurement_count"],
                "publication_doi": catalog["doi"],
                "evidence_page": manifest["evidence_page"],
                "evidence_statement": manifest["evidence_statement"],
            },
        }
        unit = _CONCENTRATION_UNITS.get(manifest["unit"].replace("μ", "µ"))
        uncertainty = _PLUS_MINUS.fullmatch(manifest["value"].strip())
        normalized = {
            "metric": manifest["primary_metric"],
            "qualifier": manifest["qualifier"],
            "label_kind": manifest["label_kind"],
            "value": _quantity(manifest["normalized_value_nM"], CONCENTRATION_UNIT),
            "lower": _quantity(manifest["normalized_lower_nM"], CONCENTRATION_UNIT),
            "upper": _quantity(manifest["normalized_upper_nM"], CONCENTRATION_UNIT),
            "reported_uncertainty_half_width": (
                _quantity(uncertainty[1], unit) if uncertainty and unit else None
            ),
        }
    except (KeyError, TypeError, ValueError) as error:
        raise OpenPLBindIntegrityError(
            "Invalid OpenPLBind selected-affinity envelope."
        ) from error

    assertion = make_source_assertion(
        "openplbind.selected_affinity",
        asserted,
        SOURCE,
        pdb_id,
        envelope.get("retrieved_at"),
    )
    assertion["source"]["version"] = RELEASE
    assertion["source_metadata"] = {
        "asset_sha256": {
            name: receipts[name]["document_sha256"] for name in RELEASE_FILES
        },
        "access": "supplied_file",
    }
    return {"source_assertion": assertion, "quantities": normalized}
