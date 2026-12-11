from sabueso._private.argdigest._shared import refuse


def digest_chain_id(chain_id, caller=None):
    if (
        isinstance(chain_id, str)
        and chain_id
        and not any(c.isspace() for c in chain_id)
    ):
        return chain_id
    raise refuse("chain_id", chain_id, caller, "expected one coordinate label asym ID")
