import re

from sabueso._private.argdigest._shared import refuse


def digest_pubmed(pubmed, caller=None):
    """Select one positive PubMed ID, with an optional pubmed: prefix."""
    if pubmed is None:
        return None
    if isinstance(pubmed, str) or type(pubmed) is int:
        value = str(pubmed).strip().removeprefix("pubmed:")
        if re.fullmatch(r"[1-9][0-9]*", value):
            return value
    raise refuse("pubmed", pubmed, caller, "expected one positive PubMed ID")
