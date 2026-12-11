from sabueso._private.argdigest._shared import refuse


def digest_include_confidence(include_confidence, caller=None):
    if type(include_confidence) is bool:
        return include_confidence
    raise refuse("include_confidence", include_confidence, caller, "expected a boolean")
