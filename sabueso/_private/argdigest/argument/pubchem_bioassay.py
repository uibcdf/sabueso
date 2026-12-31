from re import fullmatch

from sabueso._private.argdigest._shared import options, positive_int, refuse


def _ligand(value):
    if not isinstance(value, str) or not fullmatch(r"pubchem:[1-9][0-9]*", value):
        return "an exact PubChem CID reference"


def digest_pubchem_bioassay(pubchem_bioassay, caller=None):
    """PubChem BioAssay results: True or False, or limit and ligand_ref (#98)."""
    if isinstance(pubchem_bioassay, bool):
        return pubchem_bioassay
    if isinstance(pubchem_bioassay, dict):
        return options(
            "pubchem_bioassay",
            pubchem_bioassay,
            caller,
            {"limit": positive_int, "ligand_ref": _ligand},
        )
    raise refuse(
        "pubchem_bioassay",
        pubchem_bioassay,
        caller,
        "expected True, False or a dict of options",
    )
