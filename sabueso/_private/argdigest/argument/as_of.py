from datetime import date

from sabueso._private.argdigest._shared import refuse


def digest_as_of(as_of, caller=None):
    """A calendar day with the precision of the native release dates."""
    if type(as_of) is date:
        return as_of.isoformat()
    if isinstance(as_of, str):
        try:
            day = date.fromisoformat(as_of)
        except ValueError:
            pass
        else:
            if day.isoformat() == as_of:
                return as_of
    raise refuse("as_of", as_of, caller, "expected a calendar date or YYYY-MM-DD")
