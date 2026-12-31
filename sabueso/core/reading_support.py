"""Local recovery of the exact statements and current terms of a protein reading."""

from copy import deepcopy

from .errors import StorageError
from .reading_values import encode
from .tile import Tile


def _sources(cells):
    for answer in cells:
        yield from answer["sources"]
        for alt in answer["alternatives"]:
            yield from alt["sources"]


def _citations(data):
    for role in data["answers"].values():
        yield from _sources(role.values())
    for group in data.get("groups") or ():
        yield from _sources(
            row
            for row in group.values()
            if isinstance(row, dict) and "property_name" in row
        )


def recover(deck, cards, citation):
    encoded, _ = encode(citation)
    if encoded not in _citations(deck.meta):
        raise StorageError("The citation was not recorded in this reading.")
    pin = citation.capture_ref
    assertion = None
    if pin in deck.meta["tiles"]:
        tile = deck.tile(pin)
        assertion = next(
            (a for a in tile.source_assertions if a["id"] == citation.assertion_id),
            None,
        )
    elif pin in cards:
        assertion = cards[pin].source_assertion_store.get(citation.assertion_id)
    if (
        not assertion
        or assertion["source"]["name"] != citation.name
        or assertion["source"]["record_id"] != citation.record_id
    ):
        raise StorageError("No matching source record at the cited pin.")
    return deepcopy(assertion)


def terms(deck, cards, packet, use):
    """Keep packet support, molecular knowledge and original statements distinct."""
    from .packet_terms import SUPPORTED_MAPPINGS, _with_loader
    from .terms import assertion_label, report_items

    mapping = packet.to_dict()["aspect_mapping"]
    scope = (
        _with_loader(packet, use, cards.__getitem__)
        if mapping in SUPPORTED_MAPPINGS
        else {"status": "unsupported_mapping", "aspect_mapping": mapping}
    )

    def items(rows):
        return [
            {
                "kind": "source_assertion",
                "id": row["id"],
                "sources": [assertion_label(row)],
            }
            for row in rows
        ]

    groups = [
        (pin, items(card.source_assertion_store.to_list()))
        for pin, card in cards.items()
    ]
    groups.extend(
        (pin, items(Tile.from_dict(data).source_assertions))
        for pin, data in deck.meta["tiles"].items()
    )
    return {
        "rule": "protein_reading_terms@1",
        "use": use,
        "packet": scope,
        "cards": deck.terms(use),
        "statements": report_items(groups, use),
        "unassessed": [
            "acquisition_traces",
            "additional_deck_metadata",
            "redistribution_of_the_complete_file",
        ],
        "terms_basis": "current_packaged_registry_with_review_dates",
    }
