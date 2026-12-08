from argdigest import AliasTable

from sabueso.core.molecular_properties import PROPERTIES

TABLES = []
for category in ("cards", "tiles"):
    aliases = {}
    for name, definition in PROPERTIES.items():
        if not definition.types_for(category):
            continue
        for alias in definition.aliases:
            if alias in PROPERTIES or alias == "property_category" or alias in aliases:
                raise ValueError(f"Conflicting scientific property alias {alias!r}.")
            aliases[alias] = name
    if aliases:
        TABLES.append(
            AliasTable(
                applies_to="sabueso.core.molecular_query._digest_property_flags",
                when={"property_category": category},
                aliases=aliases,
            )
        )
