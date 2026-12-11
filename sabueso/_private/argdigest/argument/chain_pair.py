from sabueso._private.argdigest._shared import refuse
from sabueso._private.argdigest.argument.chain_id import digest_chain_id


def digest_chain_pair(chain_pair, caller=None):
    if isinstance(chain_pair, (list, tuple)) and len(chain_pair) == 2:
        return tuple(digest_chain_id(chain, caller=caller) for chain in chain_pair)
    raise refuse(
        "chain_pair",
        chain_pair,
        caller,
        "expected two ordered coordinate label asym IDs",
    )
