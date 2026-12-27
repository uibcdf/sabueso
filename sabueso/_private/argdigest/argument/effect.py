from sabueso._private.argdigest._shared import refuse

EFFECTS = ("inhibition", "inactivation", "activation", "no_effect", "conditional")


def digest_effect(effect, caller=None, view=None):
    """A mutation topic or an effect explicitly stated in a cited passage."""
    if (caller and caller.endswith(".mutation_table")) or (
        caller == "sabueso.core.card.table" and view == "site_mutations"
    ):
        from sabueso.core.functional_effects import _TOPIC_TERMS

        from .card_type import check_subject_type

        return check_subject_type(effect, tuple(_TOPIC_TERMS), "effect", caller)
    if isinstance(effect, str) and effect in EFFECTS:
        return effect
    raise refuse("effect", effect, caller, f"expected one of {EFFECTS}")
