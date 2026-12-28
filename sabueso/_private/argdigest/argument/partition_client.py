from sabueso._private.argdigest._shared import refuse


def digest_partition_client(partition_client, caller=None):
    identity = getattr(partition_client, "pubchem_client", None)
    if partition_client is None or (
        callable(getattr(partition_client, "fetch_release", None))
        and (identity is None or callable(getattr(identity, "structure", None)))
    ):
        return partition_client
    raise refuse(
        "partition_client",
        partition_client,
        caller,
        "expected an octanol/water release client",
    )
