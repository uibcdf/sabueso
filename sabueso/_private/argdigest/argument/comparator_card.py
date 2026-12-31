"""An optional second protein Card for a named comparison."""

from .protein_card import digest_protein_card


def digest_comparator_card(comparator_card, caller=None):
    if comparator_card is not None:
        return digest_protein_card(comparator_card, caller)
