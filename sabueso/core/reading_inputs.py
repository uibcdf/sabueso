"""Select query roles and preserve an ordered molecular inventory beside the answers."""

from copy import deepcopy

from sabueso._private.argdigest.argument.deck import digest_deck

from .deck import validate_inventory_binding
from .errors import ArgumentError, StorageError
from .snapshot import deck_snapshot_id


def select_roles(query, deck, first, second):
    if deck is None:
        return first, second, None
    if first is not None or second is not None:
        raise ArgumentError("Choose either a Deck or explicit protein Cards.")
    digest_deck(deck)
    deck.validate_entity_inventory()
    roles = {}
    selected = {}
    for role in ("subject", "comparator"):
        identifier = getattr(query, role)
        if identifier is None:
            continue
        indices = [
            i
            for i, c in enumerate(deck.cards)
            if c.id == f"sabueso:protein:{identifier}"
            and c.meta.get("entity_type") == "protein"
        ]
        if not indices:
            raise ArgumentError(f"No protein Card for {role} {identifier} in the Deck.")
        if len({deck.cards[i].pinned_ref() for i in indices}) != 1:
            raise ArgumentError(
                f"Multiple Card states for {role} {identifier}. Select that Card explicitly."
            )
        roles[role] = indices
        selected[role] = deck.cards[indices[0]]
    return selected["subject"], selected.get("comparator"), roles


def capture_groups(
    deck, cards, molecular_system, coordinate_source, group_indices, ligand, ligand_deck
):
    if group_indices is None and molecular_system is None and coordinate_source is None:
        return None
    if deck is None or molecular_system is None or group_indices is None:
        raise ArgumentError(
            "Group capture requires deck, molecular_system and group_indices together."
        )
    if ligand is not None:
        raise ArgumentError(
            "A local group reading requires an unfiltered protein query."
        )
    role_pins = {
        card.pinned_ref(): role for role, card in zip(("subject", "comparator"), cards)
    }
    rows = deck.query(
        molecular_system=molecular_system,
        coordinate_source=coordinate_source,
        ligand_deck=ligand_deck,
    ).proteins.at_groups(group_indices)
    for index, row in enumerate(rows):
        role = role_pins.get(row.get("protein_ref"))
        if row["status"] == "mapped" and role is None:
            row = {
                key: row[key]
                for key in (
                    "group_index",
                    "rule",
                    "protein_ref",
                    "molecule_index",
                    "chain_index",
                    "unmapped_proteins",
                )
            }
            row["status"] = "outside_roles"
            rows[index] = row
        row["role"] = role
    return rows


def inventory(deck, roles, members):
    """Keep all occurrences in their original order, sharing exact pins only."""
    if deck is None:
        return None
    known = {c.pinned_ref(): i for i, c in enumerate(members)}
    indices = []
    for card in deck.cards:
        pin = card.pinned_ref()
        if pin not in known:
            known[pin] = len(members)
            members.append(card)
        indices.append(known[pin])
    return {
        "members": indices,
        "roles": roles,
        "meta": deepcopy(deck.meta),
        "snapshot": deck.snapshot_id(),
    }


def validate_inventory(members, data, entities, start):
    if data is None:
        if len(members) != start:
            raise StorageError("Unexpected Cards in a protein reading.")
        return None
    indices = data["members"]
    if any(
        type(i) is not int or i < 0 or i >= len(members) for i in indices
    ) or not set(range(start, len(members))).issubset(indices):
        raise StorageError("Invalid input Deck member index.")
    pins = [members[i] for i in indices]
    validate_inventory_binding(data["meta"], pins)
    expected = {
        role: [i for i, pin in enumerate(pins) if pin == entity["ref"]]
        for role, entity in entities.items()
    }
    if (
        deck_snapshot_id(data["meta"], pins) != data["snapshot"]
        or expected != data["roles"]
        or not all(expected.values())
    ):
        raise StorageError("The input Deck does not match its snapshot or roles.")
