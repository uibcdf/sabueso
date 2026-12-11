from sabueso._private.argdigest._shared import boolean


def digest_allow_remote(allow_remote, caller=None):
    return boolean("allow_remote", allow_remote, caller)
