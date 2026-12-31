from sabueso._private.argdigest._shared import a_deck, refuse


def digest_target_deck(target_deck, caller=None):
    """An optional search scope of captured protein Cards."""
    if target_deck is None:
        return None
    deck = a_deck("target_deck", target_deck, caller)
    if any(card.meta.get("entity_type") != "protein" for card in deck.cards):
        raise refuse("target_deck", deck, caller, "expected only protein Cards")
    return deck
