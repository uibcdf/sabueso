"""A local reading over pinned molecular inputs, alongside an unchanged KnowledgePacket."""

from collections import defaultdict
from copy import deepcopy
from dataclasses import fields, is_dataclass

from sabueso._private.argdigest import arg_digest

from .deck import Deck
from .errors import ArgumentError, StorageError
from .molecular_properties import property_names
from .molecular_query import _properties
from .packets import KnowledgePacket, as_stated, compose_packet
from .tile import Tile

FORMAT = "sabueso.protein_reading@1"
ROLES = ("subject", "comparator")


def _answer_data(value):
    """Keep public answer fields and citations. Quantities use packet notation."""
    if is_dataclass(value):
        return {
            f.name: _answer_data(getattr(value, f.name))
            for f in fields(value)
            if not f.name.startswith("_")
        }
    if isinstance(value, (list, tuple)):
        return [_answer_data(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _answer_data(v) for k, v in value.items()}
    return as_stated(value)


def _read(card, deck, keys, ligand):
    if not keys:
        return {}
    from .effect_properties import REPORTS

    support = deck if not REPORTS.isdisjoint(keys) or "site_effects" in keys else None
    answers = card.get(
        ligand=ligand, ligand_deck=support, output="both", **dict.fromkeys(keys, True)
    )
    if len(keys) == 1:
        answers = {keys[0]: answers}
    return _answer_data(answers)


def _profile_index(rows):
    index = defaultdict(list)
    unresolved = []
    for i, profile in enumerate(rows):
        identity = profile["identity"]
        if identity["status"] == "anchored" and len(identity["anchors"]) == 1:
            index[identity["anchors"][0]].append(i)
        else:
            unresolved.append(i)
    return index, unresolved


def _positions(answers, identifier):
    from .protein_regions import _positions as positions

    index = defaultdict(list)
    for key in (
        "reported_sites",
        "binding_sites",
        "site_mutations",
        "interface_mutations",
    ):
        for i, row in enumerate(answers.get(key, {}).get("value") or []):
            for position in set(positions(row, identifier)):
                index[position].append({"property": key, "item_index": i})
    return index


def _summary(answer):
    value = answer["value"]
    summary = {"status": answer["status"], "reason": answer["reason"]}
    if isinstance(value, list):
        summary["items"] = len(value)
    if answer["property_name"] == "oligomeric_state":
        summary["states"] = [row["state"] for row in value or []]
    return summary


def _comparison(cards, query, answers, mapping):
    """Index the two original answer axes. Absence on one side stays scoped to its capture."""
    diff = cards[0].compare_knowledge(
        cards[1], residue_map=mapping, comparison_rule="card_knowledge_diff@2"
    )
    result = {
        "rule": "protein_property_comparison@1",
        "card_diff": as_stated(diff),
        "properties": {
            name: {role: _summary(answers[role][name]) for role in ROLES}
            for name in answers["subject"]
        },
        "position_pairs": None,
    }
    if "ligand_profiles" in answers["subject"]:
        profiles = {
            role: _profile_index(answers[role]["ligand_profiles"]["value"] or [])
            for role in ROLES
        }
        anchors = sorted(set(profiles["subject"][0]) | set(profiles["comparator"][0]))
        result["ligands"] = {
            "basis": "source_backed_exact_inchikey",
            "profiles": [
                {
                    "anchor": key,
                    **{role: profiles[role][0].get(key, []) for role in ROLES},
                }
                for key in anchors
            ],
            "unresolved": {role: profiles[role][1] for role in ROLES},
        }
    if mapping is not None:
        if None in diff["residue_map"]["sequence_lengths"]:
            raise ArgumentError("A positional comparison requires both sequence axes.")
        indices = {
            role: _positions(answers[role], getattr(query, role)) for role in ROLES
        }
        result["position_pairs"] = [
            {
                role: {"position": pos, "observations": indices[role].get(pos, [])}
                for role, pos in zip(ROLES, pair)
            }
            for pair in diff["residue_map"]["pairs"]
        ]
    return result


@arg_digest()
def _inputs(
    protein_card,
    comparator_card,
    ligand_deck,
    related_tiles,
    residue_map,
    skip_digestion=False,
):
    if comparator_card is None and residue_map is not None:
        raise ArgumentError("A residue map needs a comparator.")
    cards = (
        [protein_card] if comparator_card is None else [protein_card, comparator_card]
    )
    return cards, ligand_deck, related_tiles, residue_map


def capture(query, first, second, ligand, deck, tiles, mapping, flags):
    from .ligand_selection import check, prepare

    cards, deck, tiles, mapping = _inputs(first, second, deck, tiles, mapping)
    keys = (
        _properties("cards", property_names("cards", "protein"), flags) if flags else ()
    )
    check(keys, ligand)
    ligand, deck = prepare(ligand, deck)
    packet = compose_packet(query, *cards)
    answers = {
        role: _read(card, deck, keys, ligand) for role, card in zip(ROLES, cards)
    }
    comparison = (
        _comparison(cards, query, answers, mapping) if len(cards) == 2 else None
    )
    meta = {
        "kind": FORMAT,
        "packet": packet.to_dict(),
        "packet_snapshot": packet.snapshot_id(),
        "properties": list(keys),
        "ligand_ref": ligand,
        "answers": answers,
        "comparison": comparison,
        "attribution": packet.attribution,
        "acquisitions": {
            "proteins": {role: c.acquisition_trace for role, c in zip(ROLES, cards)},
            "ligand_deck": deck.acquisition_traces if deck is not None else [],
        },
        "ligands": None
        if deck is None
        else {"meta": deepcopy(deck.meta), "snapshot": deck.snapshot_id()},
        "tiles": {tile.pinned_ref(): tile.to_dict() for tile in tiles},
        "related_tiles": [tile.pinned_ref() for tile in tiles],
    }
    members = cards + ([] if deck is None else list(deck.cards))
    return ProteinReading(Deck([c._detached_copy() for c in members], meta), packet)


class ProteinReading:
    """Packet and original detailed answers, saved atomically as a named Deck revision."""

    def __init__(self, deck, packet=None):
        data = deck.meta
        if data.get("kind") != FORMAT:
            raise StorageError("Expected a saved protein reading.")
        self._deck = deck
        self._packet = packet or KnowledgePacket(data["packet"])
        if self._packet.snapshot_id() != data["packet_snapshot"]:
            raise StorageError("The protein reading does not match its packet.")
        entities = self._packet.entities
        n = len(entities)
        if n not in (1, 2) or len(deck.cards) < n or set(entities) != set(ROLES[:n]):
            raise StorageError("Missing protein role in a saved reading.")
        for i, role in enumerate(ROLES[:n]):
            if deck.cards[i].pinned_ref() != entities[role]["ref"]:
                raise StorageError("A protein does not match its packet role.")
        ligands = data["ligands"]
        if ligands is None:
            if len(deck.cards) != n:
                raise StorageError("Unexpected Cards in a protein reading.")
        elif Deck(deck.cards[n:], ligands["meta"]).snapshot_id() != ligands["snapshot"]:
            raise StorageError("The ligand Deck does not match its snapshot.")
        for pin in data["related_tiles"]:
            if (
                pin not in data["tiles"]
                or Tile.from_dict(data["tiles"][pin]).pinned_ref() != pin
            ):
                raise StorageError("A related Tile does not match its pin.")

    @property
    def packet(self):
        return deepcopy(self._packet)

    @property
    def answers(self):
        """Detailed property answers in packet notation, by role and property."""
        return deepcopy(self._deck.meta["answers"])

    @property
    def comparison(self):
        """The typed Card comparison and indices into the two original readings."""
        return deepcopy(self._deck.meta["comparison"])

    @property
    def attribution(self):
        """Original packet attribution, separate from the scientific packet hash."""
        return deepcopy(self._deck.meta["attribution"])

    @property
    def acquisitions(self):
        """Input traces available at capture time, separate from the packet."""
        return deepcopy(self._deck.meta["acquisitions"])

    @property
    def proteins(self):
        return {
            role: self._deck.cards[i]._detached_copy()
            for i, role in enumerate(ROLES[: len(self._packet.entities)])
        }

    @property
    def ligand_ref(self):
        """Exact getter selection, or None for all forms."""
        return self._deck.meta["ligand_ref"]

    @property
    def ligand_deck(self):
        data = self._deck.meta["ligands"]
        if data is not None:
            members = self._deck.cards[len(self._packet.entities) :]
            return Deck([c._detached_copy() for c in members], deepcopy(data["meta"]))

    @property
    def tiles(self):
        data = self._deck.meta
        return tuple(
            Tile.from_dict(data["tiles"][pin]) for pin in data["related_tiles"]
        )

    @arg_digest()
    def save(self, store, deck_name, skip_digestion=False):
        """Persist all input pins and results in a single Deck transaction."""
        if store is None:
            raise ArgumentError("A reading requires a KnowledgeStore.")
        return store.save_deck(self._deck, deck_name)
