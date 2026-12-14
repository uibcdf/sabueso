from sabueso._private.argdigest._shared import refuse


def digest_structure_references(structure_references, caller=None):
    if structure_references is None or isinstance(structure_references, dict):
        return structure_references
    raise refuse(
        "structure_references",
        structure_references,
        caller,
        "expected a detached RefSeq structure report or None",
    )
