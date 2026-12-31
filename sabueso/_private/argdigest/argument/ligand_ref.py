from re import fullmatch

from sabueso._private.argdigest._shared import is_profile_table, refuse

from .ligand_refs import is_ligand_ref


def digest_ligand_ref(ligand_ref, caller=None, view=None):
    """One exact ligand record or standard InChIKey reference."""
    from sabueso.mappings.molecule_identity import is_standard_inchikey

    if ligand_ref is None:
        return None
    from . import bindingdb, chembl, pubchem_bioassay

    source = {
        "sabueso.tools.db.bindingdb.get_affinities": bindingdb,
        "sabueso.tools.db.chembl.get_bioactivities": chembl,
        "sabueso.tools.db.chembl.get_target_assay_records": chembl,
        "sabueso.tools.db.pubchem_bioassay.get_assays": pubchem_bioassay,
    }.get(caller)
    if source is not None:
        _ligand = source._ligand

        if reason := _ligand(ligand_ref):
            raise refuse("ligand_ref", ligand_ref, caller, reason)
        return ligand_ref
    profile = is_profile_table(caller, view)
    if profile and is_ligand_ref(ligand_ref):
        return ligand_ref
    if isinstance(ligand_ref, str) and (
        fullmatch(r"pdb\.ligand:[A-Z0-9]{1,5}|chebi:[1-9][0-9]*", ligand_ref)
        or (ligand_ref.startswith("inchikey:") and is_standard_inchikey(ligand_ref[9:]))
    ):
        return ligand_ref
    raise refuse(
        "ligand_ref",
        ligand_ref,
        caller,
        "expected a profile reference such as chembl:CHEMBL1161789, sabio_rk.compound:27 or inchikey:<standard key>"
        if profile
        else "expected a site ligand reference such as pdb.ligand:BTS, chebi:30616 or inchikey:<standard key>",
    )
