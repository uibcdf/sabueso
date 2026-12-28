from sabueso._private.argdigest._shared import refuse


def digest_site_reading(site_reading, caller=None):
    """Detailed reported_sites answers from a single query, including empty cells."""
    from sabueso.core.binding_sites import REPORTED_RULE
    from sabueso.core.molecular_properties import PropertyAnswer

    answers = (
        site_reading if isinstance(site_reading, (list, tuple)) else [site_reading]
    )
    if all(
        isinstance(answer, PropertyAnswer)
        and answer.property_name == "reported_sites"
        and (
            not answer.value
            or (answer.selection_rule == REPORTED_RULE and answer.subject_ref)
        )
        for answer in answers
    ):
        return site_reading
    raise refuse(
        "site_reading",
        site_reading,
        caller,
        'expected reported_sites with output="both"',
    )
