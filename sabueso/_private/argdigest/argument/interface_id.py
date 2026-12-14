from sabueso._private.argdigest._shared import positive_int, refuse


def digest_interface_id(interface_id, caller=None):
    # The assembly report preserves PDBePISA's decimal string identifiers.
    if (
        caller == "sabueso.core.tile.interface"
        and isinstance(interface_id, str)
        and interface_id.isascii()
        and interface_id.isdecimal()
        and not interface_id.startswith("0")
        and len(interface_id) <= 9
    ):
        return int(interface_id)
    reason = positive_int(interface_id)
    if reason:
        raise refuse("interface_id", interface_id, caller, reason)
    return interface_id
