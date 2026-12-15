from sabueso._private.argdigest._shared import refuse


def digest_member_indices(member_indices, caller=None):
    """Distinct zero-based Deck positions, never molecule indices or entity ids."""
    if member_indices is None:
        return None
    values = [member_indices] if type(member_indices) is int else member_indices
    if (
        isinstance(values, (list, tuple))
        and values
        and all(type(i) is int and i >= 0 for i in values)
        and len(set(values)) == len(values)
    ):
        return tuple(values)
    raise refuse(
        "member_indices",
        member_indices,
        caller,
        "expected distinct nonnegative Deck positions",
    )
