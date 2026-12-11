from sabueso._private.argdigest._shared import refuse


def digest_page_size(page_size, caller=None):
    if type(page_size) is int and 1 <= page_size <= 10_000:
        return page_size
    raise refuse(
        "page_size", page_size, caller, "expected an integer between 1 and 10000"
    )
