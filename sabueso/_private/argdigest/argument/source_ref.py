from sabueso._private.argdigest._shared import refuse


def digest_source_ref(source_ref, caller=None):
    if isinstance(source_ref, str) and source_ref.isprintable() and source_ref.strip():
        return source_ref.strip()
    raise refuse("source_ref", source_ref, caller, "expected a nonempty single line")
