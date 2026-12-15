from sabueso._private.argdigest._shared import refuse


def digest_query_ref(query_ref, caller=None):
    if (
        isinstance(query_ref, str)
        and 0 < len(query_ref) <= 512
        and query_ref.isprintable()
        and query_ref.strip() == query_ref
    ):
        return query_ref
    raise refuse(
        "query_ref",
        query_ref,
        caller,
        "expected a nonempty printable reference for the supplied interface",
    )
