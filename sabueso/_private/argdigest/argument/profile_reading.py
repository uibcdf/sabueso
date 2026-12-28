from sabueso._private.argdigest._shared import refuse


def digest_profile_reading(profile_reading, caller=None):
    """Detailed ligand_profiles answers from a single query, including empty cells."""
    from sabueso.core.ligand_profiles import KEY, PARTICIPANT_RULE, RULE
    from sabueso.core.molecular_properties import PropertyAnswer

    answers = (
        profile_reading
        if isinstance(profile_reading, (tuple, list))
        else [profile_reading]
    )
    if all(
        isinstance(answer, PropertyAnswer)
        and answer.property_name == KEY
        and (
            not answer.value
            or (
                answer.selection_rule in (RULE, PARTICIPANT_RULE) and answer.subject_ref
            )
        )
        for answer in answers
    ):
        return profile_reading
    raise refuse(
        "profile_reading",
        profile_reading,
        caller,
        'expected ligand_profiles with output="both"',
    )
