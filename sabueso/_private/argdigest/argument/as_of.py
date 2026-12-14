from sabueso._private.argdigest._shared import calendar_day


def digest_as_of(as_of, caller=None):
    return calendar_day("as_of", as_of, caller)
