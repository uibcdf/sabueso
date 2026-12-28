from re import fullmatch

from sabueso._private.argdigest._shared import refuse


def digest_ligand_ref(ligand_ref, caller=None):
    """One exact site ligand in the source namespace."""
    from sabueso.mappings.molecule_identity import is_standard_inchikey

    if ligand_ref is None:
        return None
    if isinstance(ligand_ref, str) and (
        fullmatch(r"pdb\.ligand:[A-Z0-9]{1,5}|chebi:[1-9][0-9]*", ligand_ref)
        or (ligand_ref.startswith("inchikey:") and is_standard_inchikey(ligand_ref[9:]))
    ):
        return ligand_ref
    raise refuse(
        "ligand_ref",
        ligand_ref,
        caller,
        "expected a site ligand reference such as pdb.ligand:BTS, chebi:30616 or inchikey:<standard key>",
    )
