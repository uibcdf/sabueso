"""Check chemical representations before joining reported measurements."""

from depdigest import dep_digest

from sabueso.tools.db import pdb_ccd, pubchem
from sabueso.tools.deck.entity_inventory import _ligand_chemistry

from .errors import ConnectorError
from .molecular_properties import PropertyAnswer, solubility

CHEMICAL_RULE = "pubchem_isomeric_graph_ordinary_hydrogen@1"


@dep_digest("rdkit")
def normalized_smiles(text):
    from rdkit import Chem

    parser = Chem.SmilesParserParams()
    parser.removeHs = False
    molecule = Chem.MolFromSmiles(text, parser)
    if molecule is None or not molecule.GetNumAtoms():
        return None
    removal = Chem.RemoveHsParameters()
    removal.removeIsotopes = False
    removal.removeAndTrackIsotopes = False
    removal.removeHydrides = False
    removal.removeDefiningBondStereo = False
    removal.removeWithWedgedBond = False
    removal.removeWithQuery = False
    for atom in molecule.GetAtoms():
        atom.SetAtomMapNum(0)
    return Chem.MolToSmiles(Chem.RemoveHs(molecule, removal), isomericSmiles=True)


def native_smiles(scope, system, index):
    msm = scope.msm
    (atoms,) = msm.get(system, element="molecule", selection=[index], atom_index=True)
    if not atoms:
        return None, {}, "missing_atom_membership"
    structures = [0] if msm.get(system, n_structures=True) else "all"
    chemistry, incomplete = _ligand_chemistry(
        system, msm, atoms, structure_indices=structures
    )
    if (
        incomplete
        or set(chemistry["bond_order_origins"]) - {"explicit"}
        or chemistry["field_status"]["formal_charge"] != "present"
    ):
        return None, chemistry, "insufficient_chemical_state"
    try:
        ligand = msm.convert(system, selection=atoms, to_form="rdkit.Mol")
        smiles = msm.convert(ligand, to_form="string:smiles").removeprefix("smiles:")
    except (ValueError, TypeError, RuntimeError, NotImplementedError) as exc:
        return (
            None,
            chemistry,
            f"chemical_representation_unavailable:{type(exc).__name__}",
        )
    return smiles, chemistry, None


def ccd_structure(read, declaration):
    """Read the Chemical Component Dictionary's depiction of a deposited code."""
    code = declaration["component_id"]
    record = read(pdb_ccd.get_components, (code,))
    if isinstance(record, PropertyAnswer):
        return record, {}
    component = (record["record"]["components"] or {}).get(code) or {}
    metadata = component.get("chem_comp") or {}
    recorded_formula = " ".join((metadata.get("formula") or "").split())
    deposit_formula = " ".join((declaration["formula"] or "").split())
    text = (component.get("rcsb_chem_comp_descriptor") or {}).get("SMILES_stereo")
    if (
        metadata.get("id") != code
        or not text
        or (
            recorded_formula and deposit_formula and recorded_formula != deposit_formula
        )
    ):
        return PropertyAnswer(
            status="unassigned", reason="deposited_component_structure_unverified"
        ), {"ccd": record}
    return text, {"ccd": record}


def compound_reading(read, normalized, bigsoldb_client, *, cid=None):
    binding = {"rule": CHEMICAL_RULE, "normalized_smiles": normalized}
    if cid is None:
        match = read(pubchem.get_structure_match, normalized)
        if isinstance(match, PropertyAnswer):
            return match, binding
        binding["structure_match"] = match
        cids = tuple(dict.fromkeys(str(cid) for cid in match["record"]["cids"]))
        if len(cids) != 1 or match["record"]["fault"]:
            return PropertyAnswer(
                status="ambiguous" if len(cids) > 1 else "unassigned",
                reason="compound_structure_match_not_unique",
            ), binding
        (cid,) = cids
    capture = read(pubchem.get_compound, cid)
    if isinstance(capture, PropertyAnswer):
        return capture, binding
    card = pubchem.create_compound_card_from_json(
        capture["record"], capture["retrieved_at"]
    )
    identifier = card.get("identifiers.pubchem") or {}
    structure = card.get("identifiers.smiles") or {}
    if identifier.get("value") != cid:
        raise ConnectorError("PubChem compound did not declare the requested CID.")
    reference = structure.get("value")
    binding.update(
        cid=cid,
        source_smiles=reference,
        source_ref=card.pinned_ref(),
        source_assertion_ids=structure.get("source_assertion_ids") or [],
        compound=capture,
    )
    if normalized is not None and (
        not reference
        or not binding["source_assertion_ids"]
        or normalized != normalized_smiles(reference)
    ):
        return PropertyAnswer(
            status="unassigned", reason="source_chemical_representation_not_verified"
        ), binding
    return solubility(
        card, card.pinned_ref(), cite=True, client=bigsoldb_client
    ), binding
