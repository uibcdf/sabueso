from sabueso._private.argdigest._shared import refuse


def digest_sequence_or_card(sequence_or_card, caller=None):
    from sabueso.core.card import Card

    if isinstance(sequence_or_card, Card) or (
        isinstance(sequence_or_card, str) and sequence_or_card.strip()
    ):
        return sequence_or_card
    raise refuse(
        "sequence_or_card", None, caller, "expected a protein sequence or exact Card"
    )
