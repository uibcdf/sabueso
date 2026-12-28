from sabueso._private.argdigest._shared import detailed_reading


def digest_activity_reading(activity_reading, caller=None):
    """Detailed enzyme_activity answers from a single query, including empty cells."""
    from sabueso.core.enzyme_activity import KEY, RULE, WITH_SIGNOR

    return detailed_reading(
        "activity_reading", activity_reading, caller, KEY, RULE, WITH_SIGNOR
    )
