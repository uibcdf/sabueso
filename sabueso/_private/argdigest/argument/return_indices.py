from sabueso._private.argdigest._shared import refuse


def digest_return_indices(return_indices, caller=None):
    """Whether to return the selected native molecule indices."""
    if type(return_indices) is bool:
        return return_indices
    raise refuse("return_indices", return_indices, caller, "expected a Boolean")
