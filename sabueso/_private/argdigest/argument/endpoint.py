from sabueso._private.argdigest._shared import is_profile_table, optional_label

from .card_type import check_subject_type


def digest_endpoint(endpoint, caller=None, view=None):
    """A named assay selection, or an exact endpoint in the requested view."""
    from sabueso.core.ligand_report import ENDPOINT_GROUPS, ENDPOINT_KINDS

    if caller == "sabueso.tools.db.bindingdb.get_affinities":
        return check_subject_type(
            value=endpoint,
            types=("Ki", "Kd", "IC50", "EC50"),
            argument="endpoint",
            caller=caller,
        )

    if is_profile_table(caller, view):
        return optional_label("endpoint", endpoint, caller)
    choices = (*ENDPOINT_GROUPS, *ENDPOINT_KINDS, "other")
    return check_subject_type(endpoint, choices, "endpoint", caller)
