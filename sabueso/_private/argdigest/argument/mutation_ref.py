import re

from sabueso._private.argdigest._shared import refuse


def digest_mutation_ref(mutation_ref, caller=None):
    """One exact UniProt change assertion on the protein Card."""
    if mutation_ref is None or (
        isinstance(mutation_ref, str)
        and re.fullmatch(r"SA_UniProt_[A-Za-z0-9]+_[0-9a-f]{16}", mutation_ref)
    ):
        return mutation_ref
    raise refuse(
        "mutation_ref",
        mutation_ref,
        caller,
        "expected one UniProt feature assertion id",
    )
