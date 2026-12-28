from sabueso._private.argdigest._shared import refuse


def digest_activity_reading(activity_reading, caller=None):
    """Detailed enzyme_activity answers from a single query, including empty cells."""
    from sabueso.core.enzyme_activity import KEY, RULE, WITH_SIGNOR
    from sabueso.core.molecular_properties import PropertyAnswer

    answers = (
        activity_reading
        if isinstance(activity_reading, (tuple, list))
        else [activity_reading]
    )
    if all(
        isinstance(answer, PropertyAnswer)
        and answer.property_name == KEY
        and (
            not answer.value
            or (answer.selection_rule in (RULE, WITH_SIGNOR) and answer.subject_ref)
        )
        for answer in answers
    ):
        return activity_reading
    raise refuse(
        "activity_reading",
        activity_reading,
        caller,
        'expected enzyme_activity with output="both"',
    )
