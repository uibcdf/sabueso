from sabueso._private.argdigest._shared import refuse


def digest_ligand_scope(ligand_scope, caller=None):
    """Which original records to consider for ligand identities."""
    if isinstance(ligand_scope, str) and ligand_scope in (
        "tested_and_sites",
        "tested",
        "sites",
        "enzyme",
    ):
        return ligand_scope
    raise refuse(
        "ligand_scope",
        ligand_scope,
        caller,
        "expected tested_and_sites, tested, sites or enzyme",
    )
