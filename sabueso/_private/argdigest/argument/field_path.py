from sabueso._private.argdigest._shared import refuse


def digest_field_path(field_path, caller=None):
    """An annotation path for reading, or a curatable field for writing."""
    if caller == "sabueso.core.card.annotation_support":
        from sabueso.core.annotation_support import validate_path

        return validate_path(field_path)
    if caller == "sabueso.core.card_exploration.inspect":
        if field_path is None:
            return None
        from sabueso._private.argdigest._shared import field_path as check

        if isinstance(field_path, str):
            return check("field_path", field_path, caller)
        raise refuse("field_path", field_path, caller, "expected a dotted field path")
    from sabueso.core.curation import CURATABLE_FIELDS

    if field_path in CURATABLE_FIELDS:
        return field_path
    raise refuse(
        "field_path",
        field_path,
        caller,
        f"expected one of the curatable fields {sorted(CURATABLE_FIELDS)}",
    )
