"""Solvent names are literal labels in the selected source."""

from sabueso._private.argdigest._shared import refuse


def digest_solvent(solvent, caller=None):
    if solvent is None:
        return None
    if isinstance(solvent, str) and solvent.strip():
        return solvent.strip().casefold()
    raise refuse("solvent", solvent, caller, "expected a nonempty solvent name")
