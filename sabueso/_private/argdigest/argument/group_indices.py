from numbers import Integral

from sabueso._private.argdigest._shared import refuse


def digest_group_indices(group_indices, caller=None):
    """Nonnegative local MolSysMT group indices, retaining order and repeats."""
    # MolSysMT selection outputs can be one-dimensional NumPy arrays.
    if getattr(group_indices, "ndim", None) == 1 and callable(
        getattr(group_indices, "tolist", None)
    ):
        group_indices = group_indices.tolist()
    values = [group_indices] if isinstance(group_indices, Integral) else group_indices
    if (
        isinstance(values, (list, tuple))
        and values
        and all(
            isinstance(i, Integral) and not isinstance(i, bool) and i >= 0
            for i in values
        )
    ):
        return [int(i) for i in values]
    raise refuse(
        "group_indices",
        group_indices,
        caller,
        "expected one or more local group indices",
    )
