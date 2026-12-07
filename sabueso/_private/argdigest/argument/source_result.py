from sabueso._private.argdigest._shared import refuse


def digest_source_result(source_result, caller=None):
    if source_result is None:
        return None
    if isinstance(source_result, dict) and all(
        key in source_result for key in ("source", "kind", "query", "record")
    ):
        return source_result
    raise refuse(
        "source_result", source_result, caller, "expected a captured source result"
    )
