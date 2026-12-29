"""Select one biological preparation by its declared species."""

from sabueso._private.argdigest._shared import refuse


def digest_assay_species(assay_species, caller=None):
    if assay_species is None:
        return None
    if isinstance(assay_species, str):
        name = assay_species.strip().lower()
        if name in ("human", "rat", "mouse"):
            return name
    raise refuse("assay_species", assay_species, caller, "expected human, rat or mouse")
