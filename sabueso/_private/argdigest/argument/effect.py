from sabueso._private.argdigest._shared import refuse

EFFECTS = ("inhibition", "inactivation", "activation", "no_effect", "conditional")


def digest_effect(effect, caller=None):
    """An effect explicitly stated in the cited passage."""
    if isinstance(effect, str) and effect in EFFECTS:
        return effect
    raise refuse("effect", effect, caller, f"expected one of {EFFECTS}")
