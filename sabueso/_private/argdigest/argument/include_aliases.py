from sabueso._private.argdigest._shared import boolean


def digest_include_aliases(include_aliases, caller=None):
    """Whether to list declared aliases alongside canonical names."""
    return boolean("include_aliases", include_aliases, caller)
