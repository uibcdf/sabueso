from sabueso._private.argdigest._shared import boolean


def digest_include_entry(include_entry, caller=None):
    return boolean("include_entry", include_entry, caller)
