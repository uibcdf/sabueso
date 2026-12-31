from sabueso._private.argdigest._shared import refuse

from .ligand_refs import is_ligand_ref
from .pubchem_bioassay import _ligand as pubchem_reason


def digest_ligand(ligand, caller=None):
    """One exact provider record, standard InChIKey or small-molecule Card."""
    from sabueso.core.card import Card
    from sabueso.mappings.molecule_identity import is_standard_inchikey

    if ligand is None or is_ligand_ref(ligand) or pubchem_reason(ligand) is None:
        return ligand
    if isinstance(ligand, str) and ligand.startswith("inchikey:"):
        if is_standard_inchikey(ligand[9:]):
            return ligand
    if isinstance(ligand, Card) and ligand.meta.get("entity_type") == "small_molecule":
        return ligand
    raise refuse(
        "ligand",
        ligand,
        caller,
        "expected a small-molecule Card or an exact reference such as chembl:CHEMBL1161789",
    )
