from .card_type import check_subject_type


def digest_endpoint(endpoint, caller=None):
    """An exact assay endpoint or a named selection of endpoints."""
    from sabueso.core.ligand_report import ENDPOINT_GROUPS, ENDPOINT_KINDS

    choices = (*ENDPOINT_GROUPS, *ENDPOINT_KINDS, "other")
    return check_subject_type(endpoint, choices, "endpoint", caller)
