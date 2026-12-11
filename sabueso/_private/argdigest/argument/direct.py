from sabueso._private.argdigest._shared import boolean


def digest_direct(direct, caller=None):
    """Limit the census to flags supported by the direct molecular getter."""
    return boolean("direct", direct, caller)
