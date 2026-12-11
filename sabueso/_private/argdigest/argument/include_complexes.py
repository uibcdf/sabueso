from sabueso._private.argdigest._shared import refuse


def digest_include_complexes(include_complexes, caller=None):
    if type(include_complexes) is bool:
        return include_complexes
    raise refuse("include_complexes", include_complexes, caller, "expected a boolean")
