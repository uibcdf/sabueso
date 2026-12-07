from sabueso._private.argdigest._shared import refuse


def digest_deck_input(deck_input, caller=None):
    from sabueso.tools.db._rcsb_entry import EntryResult

    if isinstance(deck_input, (str, EntryResult)):
        return deck_input
    from sys import modules

    provider = modules.get("molsysmt.native")
    if provider is not None and isinstance(deck_input, provider.MolSys):
        return deck_input
    raise refuse(
        "deck_input",
        deck_input,
        caller,
        "expected a PDB query, captured RCSB entry or native MolSys",
    )
