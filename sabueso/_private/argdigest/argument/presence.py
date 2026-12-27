from .card_type import check_subject_type

CHOICES = ("verified", "contact", "unverified", "not_checked")


def digest_presence(presence, caller=None):
    """Scope of a deposited copy check on the selected molecules."""
    return check_subject_type(presence, CHOICES, "presence", caller)
