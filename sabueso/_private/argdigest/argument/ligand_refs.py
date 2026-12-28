"""Exact records for a selective ligand Deck."""

from re import fullmatch

from sabueso._private.argdigest._shared import refuse


def is_ligand_ref(value):
    """Whether a record has a supported spelling for a selective ligand Deck."""
    return (
        isinstance(value, str)
        and fullmatch(
            r"(?:chembl:CHEMBL[0-9]+|(?:bindingdb|brenda\.compound|sabio_rk\.compound):[1-9][0-9]*|pdb\.ligand:[A-Z0-9]{1,5})",
            value,
        )
        is not None
    )


def digest_ligand_refs(ligand_refs, caller=None):
    if ligand_refs is None:
        return None
    values = [ligand_refs] if isinstance(ligand_refs, str) else ligand_refs
    if (
        isinstance(values, (list, tuple))
        and values
        and all(is_ligand_ref(item) for item in values)
    ):
        return list(dict.fromkeys(values))
    raise refuse(
        "ligand_refs",
        ligand_refs,
        caller,
        "expected one or more exact ChEMBL, BindingDB, BRENDA, SABIO-RK or PDB CCD references",
    )
