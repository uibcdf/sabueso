import re

from sabueso._private.argdigest._shared import refuse

CURRENT_ENTRY = object()


def digest_entry_version(entry_version, caller=None):
    """UniProtKB entry number, including decimal text from a stored assertion."""
    if entry_version is CURRENT_ENTRY:
        return CURRENT_ENTRY
    if type(entry_version) is int and entry_version > 0:
        return entry_version
    if isinstance(entry_version, str) and re.fullmatch(r"[1-9][0-9]*", entry_version):
        try:
            return int(entry_version)
        except ValueError:
            pass
    raise refuse(
        "entry_version",
        entry_version,
        caller,
        "expected a positive UniProtKB entry version",
    )
