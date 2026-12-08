from sabueso._private.argdigest._shared import refuse


def digest_molecular_system(molecular_system, caller=None):
    if molecular_system is None or not isinstance(molecular_system, str):
        return molecular_system
    if molecular_system.strip():
        return molecular_system.strip()
    raise refuse(
        "molecular_system", molecular_system, caller, "expected a molecular input"
    )
