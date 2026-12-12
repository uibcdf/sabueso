import re

from sabueso._private.argdigest._shared import refuse


def digest_pdb_revision(pdb_revision, caller=None):
    """Keep the two native revision integers separate, including trailing zeroes."""
    if isinstance(pdb_revision, str) and re.fullmatch(
        r"[1-9][0-9]*\.(?:0|[1-9][0-9]*)", pdb_revision
    ):
        return pdb_revision
    raise refuse(
        "pdb_revision", pdb_revision, caller, "expected a PDB revision such as '1.4'"
    )
