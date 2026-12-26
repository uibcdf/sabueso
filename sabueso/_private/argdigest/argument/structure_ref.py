import re

from sabueso._private.argdigest._shared import refuse


def digest_structure_ref(structure_ref, caller=None):
    """Normalize a public PDB query to the stored reference, e.g. ``pdb:1SUX``."""
    if structure_ref is None:
        return None
    from sabueso.resolver.entity_resolver import PDB_QUERY_NAMESPACES

    if isinstance(structure_ref, str):
        prefix, _, code = structure_ref.strip().partition(":")
        if prefix.lower() in PDB_QUERY_NAMESPACES and re.fullmatch(
            r"[A-Za-z0-9]{4}", code
        ):
            return f"pdb:{code.upper()}"
    raise refuse(
        "structure_ref",
        structure_ref,
        caller,
        'expected None or "pdb_id:<four-character id>" (aliases "pdb:" and "pdbid:")',
    )
