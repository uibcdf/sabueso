from sabueso._private.argdigest._shared import refuse


def digest_property_name(property_name, caller=None):
    """The Card's getter census checks the name against its molecular type."""
    if isinstance(property_name, str) and property_name.strip():
        return property_name
    raise refuse(
        "property_name", property_name, caller, "expected a Card property name"
    )
