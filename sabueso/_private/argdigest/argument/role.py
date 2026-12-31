from sabueso._private.argdigest._shared import refuse


def digest_role(role, caller=None):
    """An exact role in a protein reading."""
    if isinstance(role, str) and role in ("subject", "comparator"):
        return role
    raise refuse("role", role, caller, "expected subject or comparator")
