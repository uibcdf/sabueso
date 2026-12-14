import re

from sabueso._private.argdigest._shared import (
    PDB_COMPARISON,
    REFERENCE_COMPARISON,
    refuse,
)


def digest_accession(accession, caller=None):
    if caller in (PDB_COMPARISON, REFERENCE_COMPARISON):
        from sabueso.mappings.uniprot_isoforms import BASE

        if (
            isinstance(accession, str)
            and accession.isascii()
            and re.fullmatch(BASE, accession.upper())
        ):
            return accession.upper()
        raise refuse(
            "accession", accession, caller, "expected one base UniProt accession"
        )
    if isinstance(accession, str) and re.fullmatch(r"[A-Z0-9]+(?:-[0-9]+)?", accession):
        return accession
    raise refuse("accession", accession, caller, "expected a UniProt accession")
