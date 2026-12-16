import re

from sabueso._private.argdigest._shared import refuse


def digest_ligand_instance(ligand_instance, caller=None):
    """A deposited component code and its case-sensitive label asym ID."""
    if (
        isinstance(ligand_instance, (list, tuple))
        and len(ligand_instance) == 2
        and all(
            isinstance(item, str) and re.fullmatch("[a-zA-Z0-9]+", item)
            for item in ligand_instance
        )
    ):
        code, label = ligand_instance
        return code.upper(), label
    raise refuse(
        "ligand_instance",
        ligand_instance,
        caller,
        'expected a pair (CCD code, label asym ID), such as ("BTS", "J")',
    )
