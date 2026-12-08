from collections.abc import Mapping
from numbers import Integral

from sabueso._private.argdigest._shared import refuse


def digest_hints(hints, caller=None):
    if hints is None:
        return {}
    if isinstance(hints, Mapping) and hints.keys() <= {"name", "taxon_id"}:
        values = dict(hints)
        name = values.get("name", "")
        taxon = values.get("taxon_id", 1)
        if (
            isinstance(name, str)
            and ("name" not in values or name.strip())
            and isinstance(taxon, Integral)
            and not isinstance(taxon, bool)
            and taxon > 0
        ):
            if "name" in values:
                values["name"] = " ".join(name.split())
            if "taxon_id" in values:
                values["taxon_id"] = int(taxon)
            return values
    raise refuse(
        "hints", hints, caller, "expected a name and/or a positive integer taxon_id"
    )
