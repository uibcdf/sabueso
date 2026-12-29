from sabueso._private.argdigest._shared import refuse


def digest_compound_id(compound_id, caller=None):
    if (
        isinstance(compound_id, str)
        and compound_id
        and compound_id.isprintable()
        and not any(c.isspace() for c in compound_id)
    ):
        return compound_id
    raise refuse(
        "compound_id",
        compound_id,
        caller,
        "expected one exact source compound identifier",
    )
