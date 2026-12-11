from sabueso._private.argdigest._shared import refuse


def digest_occurrence(occurrence, caller=None):
    if type(occurrence) is int and occurrence >= 0:
        return occurrence
    raise refuse(
        "occurrence", occurrence, caller, "expected a zero-based occurrence index"
    )
