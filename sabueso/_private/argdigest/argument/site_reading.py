from sabueso._private.argdigest._shared import detailed_reading


def digest_site_reading(site_reading, caller=None):
    """Detailed reported_sites answers from a single query, including empty cells."""
    from sabueso.core.binding_sites import REPORTED_RULE

    return detailed_reading(
        "site_reading", site_reading, caller, "reported_sites", REPORTED_RULE
    )
