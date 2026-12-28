from sabueso._private.argdigest._shared import detailed_reading


def digest_profile_reading(profile_reading, caller=None):
    """Detailed ligand_profiles answers from a single query, including empty cells."""
    from sabueso.core.ligand_profiles import KEY, PARTICIPANT_RULE, RULE

    return detailed_reading(
        "profile_reading", profile_reading, caller, KEY, RULE, PARTICIPANT_RULE
    )
