from sabueso._private.argdigest._shared import refuse


def digest_catalog(catalog, caller=None):
    if isinstance(catalog, dict) and isinstance(catalog.get("receipt"), dict):
        return catalog
    raise refuse(
        "catalog",
        catalog,
        caller,
        "expected the original interface database catalogue envelope",
    )
