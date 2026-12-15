from sabueso._private.argdigest._shared import client


def digest_brenda_client(brenda_client, caller=None):
    """A BRENDA client for synonym lookup, modulator records or both."""
    return client("brenda_client", brenda_client, caller)
