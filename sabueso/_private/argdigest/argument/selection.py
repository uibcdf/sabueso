"""Molecule selectors at the find_molecules boundary."""

from numbers import Integral

from sabueso._private.argdigest._shared import refuse


def digest_selection(selection, caller=None):
    """Validate a selector without resolving identities or parsing MolSysMT syntax."""
    from sabueso.core.card import Card

    if selection is None:
        return None
    if getattr(selection, "ndim", None) == 1 and hasattr(selection, "tolist"):
        selection = selection.tolist()
    items = selection if isinstance(selection, (list, tuple)) else [selection]
    if not items:
        raise refuse(
            "selection", selection, caller, "expected a nonempty selection or None"
        )
    for item in items:
        if isinstance(item, str) and item.strip():
            continue
        if isinstance(item, Integral) and not isinstance(item, bool) and item >= 0:
            continue
        if isinstance(item, Card) and item.meta.get("entity_type") in (
            "protein",
            "small_molecule",
        ):
            continue
        raise refuse(
            "selection",
            selection,
            caller,
            "expected a protein or small-molecule Card, a selector string or a nonnegative molecule index",
        )
    return selection
