from sabueso._private.argdigest._shared import is_profile_table

from .card_type import check_subject_type


def digest_category(category, caller=None, view=None):
    """Select a record category of the requested table."""
    if is_profile_table(caller, view):
        from sabueso.core.ligand_profile_table import CATEGORIES
    else:
        from sabueso.core.enzyme_activity import CATEGORIES

    return check_subject_type(category, CATEGORIES, "category", caller)
