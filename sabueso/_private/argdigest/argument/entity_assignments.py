from copy import deepcopy

from sabueso._private.argdigest._shared import refuse


def digest_entity_assignments(entity_assignments, caller=None):
    """Explicit source references for independent identifications of native entities."""
    if entity_assignments is None:
        return None
    if isinstance(entity_assignments, dict) and all(
        type(key) is int
        and key >= 0
        and isinstance(item, dict)
        and all(
            isinstance(item.get(name), str) and item[name].strip()
            for name in ("identifier", "source", "record", "locator")
        )
        for key, item in entity_assignments.items()
    ):
        return deepcopy(entity_assignments)
    raise refuse(
        "entity_assignments",
        entity_assignments,
        caller,
        "expected source-backed assignments keyed by entity index",
    )
