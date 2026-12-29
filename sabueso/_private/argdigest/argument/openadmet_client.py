from sabueso._private.argdigest._shared import refuse


def digest_openadmet_client(openadmet_client, caller=None):
    identity = getattr(openadmet_client, "pubchem_client", None)
    if openadmet_client is None or (
        callable(getattr(openadmet_client, "fetch_release", None))
        and (identity is None or callable(getattr(identity, "structure", None)))
    ):
        return openadmet_client
    raise refuse(
        "openadmet_client",
        openadmet_client,
        caller,
        "expected a OpenADMET release client",
    )
