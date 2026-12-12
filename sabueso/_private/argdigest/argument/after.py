from sabueso._private.argdigest._shared import revision_selector


def digest_after(after, caller=None):
    return revision_selector("after", after, caller)
