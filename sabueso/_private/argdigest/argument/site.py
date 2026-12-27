from .card_type import check_subject_type

CHOICES = ("linked", "not_linked", "unresolved")


def digest_site(site, caller=None):
    """Availability of independent site support for the tested form."""
    return check_subject_type(site, CHOICES, "site", caller)
