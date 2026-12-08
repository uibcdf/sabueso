from sabueso._private.argdigest._shared import refuse


def digest_output(output, caller=None):
    """Select values, supporting citations, or detailed answers."""
    if isinstance(output, str) and output in ("value", "source", "both"):
        return output
    raise refuse("output", output, caller, "expected value, source or both")
