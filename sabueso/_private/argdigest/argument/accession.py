import re

from sabueso._private.argdigest._shared import refuse


def digest_accession(accession, caller=None):
    if isinstance(accession, str) and re.fullmatch(r"[A-Z0-9]+(?:-[0-9]+)?", accession):
        return accession
    raise refuse("accession", accession, caller, "expected a UniProt accession")
