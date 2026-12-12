from sabueso._private.argdigest._shared import refuse


def digest_source_release(source_release, caller=None):
    if source_release is None:
        return None
    if (
        isinstance(source_release, str)
        and source_release.isprintable()
        and source_release.strip()
    ):
        return source_release.strip()
    raise refuse(
        "source_release", source_release, caller, "expected a nonempty single line"
    )
