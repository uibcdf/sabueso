from sabueso._private.argdigest._shared import refuse


def digest_other(other, caller=None):
    """A Card for knowledge comparison, a protein for protein-specific calls."""
    from sabueso.core.card import Card

    if caller == "sabueso.core.card.compare_knowledge":
        if isinstance(other, Card):
            return other
        raise refuse("other", other, caller, "expected a molecular Card")
    if isinstance(other, Card) and other.meta.get("entity_type") in (None, "protein"):
        return other
    raise refuse("other", other, caller, "expected the Card of a protein")
