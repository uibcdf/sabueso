from sabueso._private.argdigest._shared import revision_selector


def digest_before(before, caller=None):
    return revision_selector("before", before, caller)
