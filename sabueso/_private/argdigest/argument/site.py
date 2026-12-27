from .card_type import check_subject_type

CHOICES = ("linked", "not_linked", "unresolved")


def digest_site(site, caller=None, view=None):
    """A mutation overlap category or the site check for a tested form."""
    if (caller and caller.endswith(".mutation_table")) or (
        caller == "sabueso.core.card.table" and view == "site_mutations"
    ):
        return check_subject_type(site, ("binding", "active", "family"), "site", caller)
    return check_subject_type(site, CHOICES, "site", caller)
