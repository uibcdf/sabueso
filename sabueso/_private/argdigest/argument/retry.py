from sabueso._private.argdigest._shared import boolean


def digest_retry(retry, caller=None):
    """Include previously attempted records that still lack a verified key."""
    return boolean("retry", retry, caller)
