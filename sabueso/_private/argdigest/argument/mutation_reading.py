from sabueso._private.argdigest._shared import detailed_reading


def digest_mutation_reading(mutation_reading, caller=None):
    """Detailed site_mutations answers from a single query, including empty cells."""
    from sabueso.core.site_mutations import RULE

    return detailed_reading(
        "mutation_reading", mutation_reading, caller, "site_mutations", RULE
    )
