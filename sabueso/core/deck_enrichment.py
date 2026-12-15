"""Apply one scoped request to independent Card revisions in Deck order."""

from copy import deepcopy

from sabueso._private.argdigest import arg_digest

from .card_enrichment import _save, _store
from .deck import ENTITY_INVENTORY_KIND, Deck
from .errors import ArgumentError, StorageError
from .source_acquisition import capture_acquisitions


@arg_digest()
def _select(*, card_type=None, member_indices=None, skip_digestion=False):
    return card_type, member_indices


def _selected(deck, options):
    deck.validate_entity_inventory()
    kind, indices = _select(
        card_type=options.pop("card_type", None),
        member_indices=options.pop("member_indices", None),
    )
    if indices and max(indices) >= len(deck.cards):
        raise ArgumentError(
            "Deck member position out of range.", argument="member_indices"
        )
    selected = {}
    for i, card in enumerate(deck.cards):
        if indices is not None and i not in indices:
            continue
        if kind and card.meta.get("entity_type") != kind:
            if indices is not None:
                raise ArgumentError(
                    "Selected Deck position has a different Card type.",
                    argument="member_indices",
                )
            continue
        selected[i] = card
    if not selected:
        raise ArgumentError("No matching Deck members.")
    return selected


def _preview(selected, options):
    plans = {}
    rows = []
    for i, card in selected.items():
        pin = card.pinned_ref()
        if pin not in plans:
            plans[pin] = card.plan_enrichment(**options)
        rows.append({"member_index": i, **deepcopy(plans[pin])})
    return {
        "rule": "deck_enrichment_scope@1",
        "members": rows,
        "distinct_cards": len(plans),
        "sources": list(dict.fromkeys(s for p in plans.values() for s in p["sources"])),
    }


def plan(deck, options):
    return _preview(_selected(deck, options), options)


@capture_acquisitions
def apply(deck, operation, options):
    selected = _selected(deck, options)
    store = _store(options)
    if operation == "enrich":
        _preview(selected, options)
    elif operation == "refresh":
        from .refresh_scope import apply_overrides, restoration_plan

        for card in selected.values():
            if not (card.id or "").startswith(
                ("sabueso:protein:uniprot:", "sabueso:small_molecule:inchikey:")
            ):
                raise ArgumentError(
                    "Select supported UniProt or anchored small-molecule Cards for refresh."
                )
            apply_overrides(restoration_plan(card)[1], options)
    updates = {}
    members = []
    meta = deepcopy(deck.meta)
    inventory = (
        meta["entity_inventory"] if meta.get("kind") == ENTITY_INVENTORY_KIND else None
    )
    for i, card in enumerate(deck.cards):
        if i not in selected:
            members.append(card._detached_copy())
            continue
        pin = card.pinned_ref()
        if pin not in updates:
            replacement = getattr(card, operation)(**options)
            if replacement.id != card.id:
                raise StorageError(
                    "A source change cannot replace a Deck member's identity."
                )
            updates[pin] = (card, replacement)
            members.append(replacement)
        else:
            members.append(updates[pin][1]._detached_copy())
        if inventory:
            position = inventory["member_occurrences"][i]
            if position is not None:
                inventory["rows"][position]["card_ref"] = members[-1].pinned_ref()
    result = Deck(members, meta=meta)
    result._coordinate_reference = deck._coordinate_reference
    result._coordinate_reference_status = deck._coordinate_reference_status
    result._native_query_input = deck._native_query_input
    if store is not None:
        for original, updated in updates.values():
            _save(store, original, updated)
    return result
