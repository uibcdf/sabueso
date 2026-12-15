from sabueso._private.argdigest._shared import refuse


def _parameter(value, name, caller):
    if (
        isinstance(value, (tuple, list))
        and len(value) == 2
        and all(type(i) is int for i in value)
        and value[0] > 0
        and value[1] >= 0
    ):
        return tuple(value)
    raise refuse(
        name,
        value,
        caller,
        "expected (positive SABIO-RK entry ID, zero-based parameter index)",
    )


def digest_reference_parameter(reference_parameter, caller=None):
    return _parameter(reference_parameter, "reference_parameter", caller)
