from sabueso._private.argdigest._shared import refuse


def digest_result_bytes(result_bytes, caller=None):
    if isinstance(result_bytes, bytes) and 0 < len(result_bytes) <= 16 * 1024**2:
        return result_bytes
    raise refuse(
        "result_bytes",
        result_bytes,
        caller,
        "expected original interface JSON bytes up to 16 MiB",
    )
