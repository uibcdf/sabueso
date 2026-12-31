from re import fullmatch

from sabueso._private.argdigest._shared import options, positive_int, refuse


def _cutoff(value):
    if isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0:
        return None
    return "a positive affinity cutoff in nanomolar"


def _ligand(value):
    if not isinstance(value, str) or not fullmatch(r"bindingdb:[1-9][0-9]*", value):
        return "an exact BindingDB monomer reference"


def _endpoint(value):
    if value not in ("Ki", "Kd", "IC50", "EC50"):
        return "one of Ki, Kd, IC50 or EC50"


def digest_bindingdb(bindingdb, caller=None):
    """BindingDB affinities enrichment: None (off) or options {cutoff} (nanomolar) and
    {limit} (records, #98), {ligand_ref} and {endpoint}."""
    if bindingdb is not None and not isinstance(bindingdb, dict):
        raise refuse(
            "bindingdb", bindingdb, caller, "expected a dict of options, or None"
        )
    return options(
        "bindingdb",
        bindingdb,
        caller,
        {
            "cutoff": _cutoff,
            "limit": positive_int,
            "ligand_ref": _ligand,
            "endpoint": _endpoint,
        },
    )
