from sabueso._private.argdigest._shared import a_deck, refuse


def digest_ligand_deck(ligand_deck, caller=None):
    """An optional Deck supplying only small-molecule identities."""
    if ligand_deck is None:
        return None
    deck = a_deck("ligand_deck", ligand_deck, caller)
    if any(card.meta.get("entity_type") != "small_molecule" for card in deck.cards):
        raise refuse("ligand_deck", deck, caller, "expected only small-molecule Cards")
    return deck
