from sabueso._private.argdigest._shared import refuse


def digest_sampl7_client(sampl7_client, caller=None):
    identity = getattr(sampl7_client, "pubchem_client", None)
    if sampl7_client is None or (
        callable(getattr(sampl7_client, "fetch_release", None))
        and (identity is None or callable(getattr(identity, "structure", None)))
    ):
        return sampl7_client
    raise refuse(
        "sampl7_client", sampl7_client, caller, "expected a SAMPL7 release client"
    )
