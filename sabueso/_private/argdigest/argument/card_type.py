from difflib import get_close_matches

from sabueso._private.argdigest._shared import refuse


def check_subject_type(value, types, argument, caller):
    if value is None or (isinstance(value, str) and value in types):
        return value
    matches = get_close_matches(value, types, n=1) if isinstance(value, str) else []
    hint = f". Suggested spelling is {matches[0]!r}" if matches else ""
    raise refuse(argument, value, caller, f"expected one of {', '.join(types)}{hint}")


def digest_card_type(card_type, caller=None):
    """An optional exact molecular Card type."""
    from sabueso.core.molecular_properties import CARD_TYPES

    return check_subject_type(card_type, CARD_TYPES, "card_type", caller)
