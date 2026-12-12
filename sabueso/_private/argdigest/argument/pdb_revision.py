import re

from sabueso._private.argdigest._shared import refuse


def valid_pdb_revision(value):
    """Keep the two native revision integers separate, including trailing zeroes."""
    return (
        isinstance(value, str)
        and re.fullmatch(r"[1-9][0-9]*\.(?:0|[1-9][0-9]*)", value) is not None
    )


def digest_pdb_revision(pdb_revision, caller=None):
    if valid_pdb_revision(pdb_revision):
        return pdb_revision
    raise refuse(
        "pdb_revision", pdb_revision, caller, "expected a PDB revision such as '1.4'"
    )
