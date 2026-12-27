from sabueso._private.argdigest._shared import refuse


def digest_mutation_reading(mutation_reading, caller=None):
    """Detailed site_mutations answers from a single query, including empty cells."""
    from sabueso.core.molecular_properties import PropertyAnswer
    from sabueso.core.site_mutations import RULE

    answers = (
        mutation_reading
        if isinstance(mutation_reading, (tuple, list))
        else [mutation_reading]
    )
    if all(
        isinstance(answer, PropertyAnswer)
        and answer.property_name == "site_mutations"
        and (not answer.value or (answer.selection_rule == RULE and answer.subject_ref))
        for answer in answers
    ):
        return mutation_reading
    raise refuse(
        "mutation_reading",
        mutation_reading,
        caller,
        'expected site_mutations with output="both"',
    )
