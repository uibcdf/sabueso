"""Bind a first drawing request to one retained CCD declaration."""

from hashlib import sha256

from sabueso.core.card import make_card_id
from sabueso.core.errors import ArgumentError
from sabueso.core.snapshot import canonical_json
from sabueso.mappings.molecule_identity import anchor_ref, is_standard_inchikey


def retained_request(pin, data):
    """Select one source-backed, literal CCD declaration for this captured molecule."""
    if data["meta"].get("entity_type") != "small_molecule":
        raise ArgumentError("Expected a small-molecule Card")
    assertions = {
        assertion["id"]: assertion for assertion in data["source_assertion_store"]
    }
    declarations = {}
    for link in data["relationship_store"]:
        if link["predicate"] != "same_as":
            continue
        for ref in link.get("source_assertion_ids", ()):
            assertion = assertions.get(ref)
            if assertion is None:
                continue
            source = assertion["source"]
            value = assertion["asserted_value"]
            if (
                source.get("name") == "PDB CCD"
                and source.get("type") == "database"
                and source.get("record_id")
                and assertion["field_path"] == "relationships.same_as"
                and assertion["subject_ref"] == link["subject_ref"]
                and link["subject_ref"] == f"pdb.ligand:{source['record_id']}"
                and isinstance(value, dict)
                and value.get("object_ref") == link["object_ref"]
            ):
                declarations[ref] = assertion
    if len(declarations) != 1:
        raise ArgumentError("Expected one retained CCD identity declaration")
    assertion = next(iter(declarations.values()))
    component = assertion["source"]["record_id"]
    value = assertion["asserted_value"]
    chem_comp = value.get("chem_comp")
    descriptors = value.get("descriptors")
    if (
        not isinstance(chem_comp, dict)
        or chem_comp.get("id") != component
        or chem_comp.get("type") != "non-polymer"
        or not isinstance(descriptors, dict)
    ):
        raise ArgumentError("Expected an exact retained non-polymer CCD component")
    key = descriptors.get("InChIKey")
    if (
        not is_standard_inchikey(key)
        or value["object_ref"] != anchor_ref(key)
        or data["meta"].get("card_id")
        != make_card_id("small_molecule", anchor_ref(key))
    ):
        raise ArgumentError(
            "The declaration does not support the captured Card identity"
        )
    smiles = descriptors.get("SMILES_stereo")
    if not isinstance(smiles, str) or not smiles:
        raise ArgumentError("The retained declaration lacks SMILES_stereo")
    if len(smiles) > 4096:
        raise ArgumentError("The retained SMILES_stereo exceeds the worker limit")

    source_ref = {"card_ref": pin, "assertion": assertion}
    generation = sha256(canonical_json(source_ref).encode("utf-8")).hexdigest()
    document_id = f"ccd-{component.lower()}-{generation}"
    return {
        "card_ref": pin,
        "source_assertion_id": assertion["id"],
        "request": {
            "schemaVersion": 1,
            "kind": "molecular-preparation-request",
            "documentId": document_id,
            "original": {
                "format": "smiles",
                "data": smiles,
                "source": {
                    "owner": "sabueso-source-assertion",
                    "id": assertion["id"],
                    "generation": generation,
                },
            },
            "context": {
                "molecule": {
                    "owner": "PDB-CCD",
                    "id": component,
                    "generation": generation,
                },
                "chemicalState": "retained-SMILES_stereo",
                "structure": "no-physical-structure",
                "preparation": {
                    "owner": "molsyssketcher-rdkit",
                    "id": document_id,
                    "generation": "1",
                },
            },
        },
    }
