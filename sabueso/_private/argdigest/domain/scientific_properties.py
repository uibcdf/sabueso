from argdigest import Domain

from sabueso.core.molecular_properties import PROPERTIES

domain = Domain(
    name="scientific_properties",
    contains=PROPERTIES.__contains__,
    members=lambda: tuple(PROPERTIES),
    description="canonical scientific property names",
)
