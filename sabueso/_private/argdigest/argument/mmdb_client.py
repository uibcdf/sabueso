from sabueso._private.argdigest._shared import client


def digest_mmdb_client(mmdb_client, caller=None):
    """An NCBI MMDB client, or None for the online default."""
    return client("mmdb_client", mmdb_client, caller)
