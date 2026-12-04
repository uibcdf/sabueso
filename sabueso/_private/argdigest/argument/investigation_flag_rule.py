def digest_investigation_flag_rule(investigation_flag_rule, caller=None):
    """Select the explicit investigation flag interpretation."""
    from sabueso.core.ligand_investigation import validate_rule

    return validate_rule(investigation_flag_rule)
