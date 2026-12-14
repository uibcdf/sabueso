import re

from sabueso._private.argdigest._shared import (
    REFERENCE_COMPARISON,
    UNISAVE_COMPARISON,
    refuse,
)


def digest_pdb_id(pdb_id, caller=None):
    """An explicitly selected four-character PDB identifier."""
    if caller in (UNISAVE_COMPARISON, REFERENCE_COMPARISON):
        if pdb_id is None and caller == UNISAVE_COMPARISON:
            return None
        from sabueso.core.errors import ArgumentError
        from sabueso.tools.db.rcsb import pdb_accession

        try:
            return pdb_accession(pdb_id)
        except ArgumentError:
            raise refuse(
                "pdb_id", pdb_id, caller, "expected a classic PDB accession"
            ) from None
    if isinstance(pdb_id, str) and re.fullmatch(r"[1-9][A-Za-z0-9]{3}", pdb_id):
        return pdb_id.lower()
    raise refuse("pdb_id", pdb_id, caller, "expected a four-character PDB identifier")
