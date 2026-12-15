import re

from sabueso._private.argdigest._shared import refuse


def digest_family_id(family_id, caller=None):
    if isinstance(family_id, str) and re.fullmatch(
        r"PF[0-9]{5}|IPR[0-9]{6}", family_id
    ):
        return family_id
    raise refuse(
        "family_id",
        family_id,
        caller,
        "expected a Pfam PFxxxxx or InterPro IPRxxxxxx accession",
    )
