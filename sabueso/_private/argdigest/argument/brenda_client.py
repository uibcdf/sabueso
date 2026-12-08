from sabueso._private.argdigest._shared import client


def digest_brenda_client(brenda_client, caller=None):
    """A BRENDA synonym client or the configured default."""
    return client("brenda_client", brenda_client, caller)
