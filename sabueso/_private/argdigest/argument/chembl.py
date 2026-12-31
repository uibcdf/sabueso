from re import fullmatch

from sabueso._private.argdigest._shared import options, positive_int

from .bindingdb import _endpoint


def _ligand(value):
    if not isinstance(value, str) or not fullmatch(r"chembl:CHEMBL[1-9][0-9]*", value):
        return "an exact ChEMBL molecule reference"


def digest_chembl(chembl, caller=None):
    """ChEMBL bioactivities enrichment: None (off) or limit, ligand_ref and endpoint."""
    return options(
        "chembl",
        chembl,
        caller,
        {"limit": positive_int, "ligand_ref": _ligand, "endpoint": _endpoint},
    )
