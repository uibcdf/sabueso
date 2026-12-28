from .card_type import check_subject_type


def digest_composition(composition, caller=None):
    """The checked scope of a SABIO-RK enzyme composition."""
    return check_subject_type(
        composition,
        ("single_accession", "mixed_complex", "unresolved"),
        "composition",
        caller,
    )
