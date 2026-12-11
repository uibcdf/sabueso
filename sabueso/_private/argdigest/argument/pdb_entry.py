from sabueso._private.argdigest._shared import refuse


def digest_pdb_entry(pdb_entry, caller=None):
    from sabueso.core.tile import Tile

    if (
        pdb_entry is None
        or isinstance(pdb_entry, Tile)
        and pdb_entry.kind == "pdb_entry"
    ):
        return pdb_entry
    raise refuse("pdb_entry", pdb_entry, caller, "expected a captured PDB entry Tile")
