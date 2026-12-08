from sabueso._private.argdigest._shared import refuse


def digest_bigsoldb_client(bigsoldb_client, caller=None):
    if bigsoldb_client is None or callable(
        getattr(bigsoldb_client, "fetch_solubility", None)
    ):
        return bigsoldb_client
    raise refuse(
        "bigsoldb_client", bigsoldb_client, caller, "expected a BigSolDB client"
    )
