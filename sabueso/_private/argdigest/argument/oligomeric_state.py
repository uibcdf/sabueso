from sabueso._private.argdigest._shared import refuse
from sabueso.core.quaternary_properties import _state


def digest_oligomeric_state(oligomeric_state, caller=None):
    """An oligomer name or None to request individual molecule copies."""
    if oligomeric_state is None:
        return None
    if isinstance(oligomeric_state, str):
        state = _state(oligomeric_state)["state"]
        if state is not None:
            return state
    raise refuse(
        "oligomeric_state", oligomeric_state, caller, "expected an oligomer name"
    )
