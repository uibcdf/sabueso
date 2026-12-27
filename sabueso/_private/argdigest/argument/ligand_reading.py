from sabueso._private.argdigest._shared import refuse


def digest_ligand_reading(ligand_reading, caller=None):
    """Detailed ligand_site_links answers from one read, including empty cells."""
    from sabueso.core.ligand_site_links import KEY, RULE
    from sabueso.core.molecular_properties import PropertyAnswer

    answers = (
        ligand_reading
        if isinstance(ligand_reading, (tuple, list))
        else [ligand_reading]
    )
    if all(
        isinstance(answer, PropertyAnswer)
        and answer.property_name == KEY
        and (not answer.value or (answer.selection_rule == RULE and answer.subject_ref))
        for answer in answers
    ):
        return ligand_reading
    raise refuse(
        "ligand_reading",
        ligand_reading,
        caller,
        'expected ligand_site_links with output="both"',
    )
