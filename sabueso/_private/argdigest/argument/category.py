from .card_type import check_subject_type


def digest_category(category, caller=None):
    """Select an enzyme activity record category."""
    from sabueso.core.enzyme_activity import CATEGORIES

    return check_subject_type(category, CATEGORIES, "category", caller)
