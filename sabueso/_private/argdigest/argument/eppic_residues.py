from sabueso._private.argdigest._shared import refuse


def digest_eppic_residues(eppic_residues, caller=None):
    if (
        isinstance(eppic_residues, dict)
        and eppic_residues.get("source") == "EPPIC"
        and eppic_residues.get("kind") == "interface_residues"
    ):
        return eppic_residues
    raise refuse(
        "eppic_residues",
        eppic_residues,
        caller,
        "expected the response from eppic.get_interface_residues",
    )
