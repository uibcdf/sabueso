from sabueso._private.argdigest._shared import refuse


def digest_definitions(definitions, caller=None):
    """Only explicit CCD codes may select optional component files."""
    if definitions is None:
        return frozenset()
    if isinstance(definitions, str):
        definitions = [definitions]
    try:
        codes = tuple(definitions)
    except TypeError:
        codes = ()
    if not codes or any(
        not isinstance(code, str) or not code.isascii() or not code.strip().isalnum()
        for code in codes
    ):
        raise refuse(
            "definitions", definitions, caller, "expected one or more CCD codes or None"
        )
    return frozenset(code.strip().upper() for code in codes)
