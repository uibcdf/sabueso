from sabueso._private.argdigest._shared import positive_int, refuse


def digest_position(position, caller=None, view=None):
    if position is None and (
        (caller and caller.endswith((".site_table", ".mutation_table")))
        or (
            caller == "sabueso.core.card.table"
            and view in {"site_mutations", "reported_sites"}
        )
    ):
        return None
    reason = positive_int(position)
    if reason:
        raise refuse("position", position, caller, reason)
    return position
