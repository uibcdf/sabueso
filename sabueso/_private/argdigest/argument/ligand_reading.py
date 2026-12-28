from sabueso._private.argdigest._shared import detailed_reading


def digest_ligand_reading(ligand_reading, caller=None):
    """Detailed ligand_site_links answers from one read, including empty cells."""
    from sabueso.core.ligand_site_links import KEY, RULE

    return detailed_reading("ligand_reading", ligand_reading, caller, KEY, RULE)
