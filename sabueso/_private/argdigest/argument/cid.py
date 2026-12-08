from numbers import Integral

from sabueso._private.argdigest._shared import refuse


def digest_cid(cid, caller=None):
    """A positive numeric PubChem Compound ID, returned as text."""
    if isinstance(cid, Integral) and not isinstance(cid, bool) and cid > 0:
        return str(cid)
    if isinstance(cid, str) and cid.isascii() and cid.isdecimal() and cid.lstrip("0"):
        return cid.lstrip("0")
    raise refuse("cid", cid, caller, "expected a positive PubChem Compound ID")
