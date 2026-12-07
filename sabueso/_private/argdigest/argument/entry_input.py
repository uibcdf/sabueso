from sabueso._private.argdigest._shared import refuse


def digest_entry_input(entry_input, caller=None):
    from sabueso.tools.db._rcsb_entry import EntryResult

    if isinstance(entry_input, (str, EntryResult)):
        return entry_input
    raise refuse(
        "entry_input",
        entry_input,
        caller,
        "expected a PDB query or captured RCSB entry",
    )
